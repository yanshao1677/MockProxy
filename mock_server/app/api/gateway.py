# app/api/gateway.py

import asyncio
import json
import httpx
from typing import Optional

from fastapi import APIRouter, Request, Response, Depends
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask 
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.all_models import Project, Interface, MockData, User

router = APIRouter()

# ==============================================================================
# 1. 数据库查询辅助函数
# ==============================================================================

async def get_project_by_user_and_prefix(db: AsyncSession, username: str, prefix: str) -> Optional[Project]:
    """
    【多租户核心逻辑】
    根据用户名和项目前缀查找项目。
    这实现了不同用户可以使用相同的 URL 前缀（如 /mock/userA/mall 和 /mock/userB/mall）。
    """
    # 1. 先验证用户是否存在
    user_res = await db.execute(select(User).where(User.username == username))
    user = user_res.scalars().first()
    if not user:
        return None
        
    # 2. 再查该用户下是否有对应前缀的项目
    result = await db.execute(select(Project).where(Project.user_id == user.id, Project.url_prefix == prefix))
    return result.scalars().first()

async def get_interface(db: AsyncSession, project_id: int, path: str, method: str) -> Optional[Interface]:
    """
    根据项目ID、请求路径、HTTP方法查找接口定义。
    """
    # 数据库中存储的路径通常以 '/' 开头，这里做一下格式化以防万一
    target_path = f"/{path}" 
    result = await db.execute(
        select(Interface).where(
            Interface.project_id == project_id,
            Interface.path == target_path,
            Interface.method == method
        )
    )
    return result.scalars().first()

async def get_active_mock_data(db: AsyncSession, interface_id: int) -> Optional[MockData]:
    """
    查找当前接口下，状态为“激活 (is_active=True)” 的 Mock 数据配置。
    """
    result = await db.execute(select(MockData).where(MockData.interface_id == interface_id, MockData.is_active == True))
    return result.scalars().first()

# ==============================================================================
# 2. Mock 流式处理辅助函数
# ==============================================================================

async def mock_stream_generator(data_list: list, delay: float):
    """
    【Mock 模式生成器】
    模拟 SSE (Server-Sent Events) 流式返回。
    
    :param data_list: 数据列表，每一项将作为一个 chunk 推送
    :param delay: 推送间隔时间（秒），用于模拟打字机效果或网络延迟
    """
    for chunk in data_list:
        # 模拟延时
        if delay > 0:
            await asyncio.sleep(delay)
        
        # 按照 SSE 标准格式推送数据: data: <json>\n\n
        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
    
    # 注意：这里移除了 [DONE] 标记，循环结束后 HTTP 连接会自动断开，符合标准行为

# ==============================================================================
# 3. 核心网关逻辑
# ==============================================================================

@router.api_route("/mock/{username}/{prefix}/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def gateway(username: str, prefix: str, path: str, request: Request, db: AsyncSession = Depends(get_db)):
    """
    【万能网关入口】
    拦截所有发送到 /mock/... 的请求，并根据配置决定是 Mock 返回还是 Proxy 转发。
    
    :param username: URL中的用户名（多租户隔离）
    :param prefix: 项目路由前缀
    :param path: 剩余的接口路径
    """
    
    # 1. 查找项目
    project = await get_project_by_user_and_prefix(db, username, prefix)
    if not project:
        return Response(content=f"Project '{prefix}' not found for user '{username}'", status_code=404)

    # 2. 查找接口
    interface = await get_interface(db, project.id, path, request.method)

    # 3. 决策：Mock 还是 Proxy？
    should_mock = False
    # 只有当接口存在且开启了 Mock 开关时，才走 Mock 逻辑
    if interface and interface.is_mock_enabled:
        should_mock = True

    # --------------------------------------------------------------------------
    # 分支 A: Mock 模式
    # --------------------------------------------------------------------------
    if should_mock:
        mock_data = await get_active_mock_data(db, interface.id)
        if not mock_data:
            return Response(content="Mock Data Not Found", status_code=404)
        
        # 判断是否开启流式 Mock
        is_stream = getattr(mock_data, 'is_stream', False)
        
        if is_stream:
            # --- 场景 1: Mock 流式返回 (SSE) ---
            data_source = mock_data.response_body
            # 容错处理：流式模式要求 Response Body 必须是数组
            if not isinstance(data_source, list):
                data_source = [data_source]
            
            delay = getattr(mock_data, 'stream_delay', 0.5)

            # 使用 StreamingResponse 返回生成器
            return StreamingResponse(
                mock_stream_generator(data_source, delay),
                media_type="text/event-stream"
            )
        else:
            # --- 场景 2: Mock 普通 JSON 返回 ---
            content_str = json.dumps(mock_data.response_body, ensure_ascii=False) if mock_data.response_body else ""
            headers = mock_data.response_headers if mock_data.response_headers else {}
            
            return Response(
                content=content_str, 
                status_code=mock_data.status_code, 
                media_type="application/json", 
                headers=headers
            )

    # --------------------------------------------------------------------------
    # 分支 B: Proxy 模式 (高稳定性流式转发版)
    # --------------------------------------------------------------------------
    if not project.proxy_target:
        return Response(content="No Proxy Target configured", status_code=404)

    # 1. 拼接目标 URL
    # 例如: proxy_target="http://api.xx.com", path="user/login" -> "http://api.xx.com/user/login"
    base_url = project.proxy_target.rstrip("/")
    target_url = f"{base_url}/{path}"
    # 别忘了带上 URL 里的查询参数 (?id=1&name=xx)
    if request.query_params:
        target_url += f"?{request.query_params}"

    # 2. 准备请求体和 Headers
    req_body = await request.body()
    proxy_headers = dict(request.headers)
    
    # 【关键步骤】清洗 Headers
    # 必须移除 'host': 否则目标服务器会以为你发错了域名，拒绝服务
    # 必须移除 'content-length': 否则 httpx 重新计算长度时会产生冲突
    for k in ['host', 'content-length']:
        proxy_headers.pop(k, None)

    # 3. 初始化 HTTP 客户端
    # 这里每次请求创建一个新的 Client 是为了配合 BackgroundTask 实现完美的资源回收
    client = httpx.AsyncClient()
    
    try:
        # 构建请求对象
        proxy_req = client.build_request(
            request.method,
            target_url,
            headers=proxy_headers,
            content=req_body,
            timeout=60.0 # 设置较长的超时时间，防止 AI 流式请求生成太慢导致断开
        )
        
        # 【关键步骤】发起流式请求 (stream=True)
        # 这会建立连接但不会立即读取 Response Body，实现了“管道”效果
        upstream_resp = await client.send(proxy_req, stream=True)
        
    except httpx.RequestError as e:
        # 如果连接建立失败，必须手动关闭 client
        await client.aclose()
        return Response(content=f"Proxy Gateway Error: {str(e)}", status_code=502)

    # 4. 处理响应头 (解决乱码问题的核心)
    resp_headers = dict(upstream_resp.headers)
    
    # 剔除 Hop-by-hop Headers (逐跳首部)
    # 这些 Header 只在当前连接有效，不能转发给前端，否则会导致协议错误
    headers_to_remove = ['content-encoding', 'transfer-encoding', 'content-length', 'connection', 'keep-alive']
    for k in headers_to_remove:
        resp_headers.pop(k, None)

    # 5. 定义资源回收回调任务
    # 当 StreamingResponse 数据发送完毕（或连接中断）后，FastAPI 会自动执行此函数
    async def cleanup_proxy():
        await upstream_resp.aclose() # 关闭上游的数据流连接
        await client.aclose()        # 关闭 HTTP 客户端，释放 Socket

    # 6. 返回流式响应
    return StreamingResponse(
        # 直接透传上游的二进制流迭代器，无需在内存中缓冲整个响应
        upstream_resp.aiter_bytes(),
        
        status_code=upstream_resp.status_code,
        
        # 【解决乱码】透传上游的 content-type (如 "application/json; charset=utf-8")
        # 这样浏览器就能正确识别编码，不会显示乱码
        media_type=upstream_resp.headers.get("content-type"), 
        
        headers=resp_headers,
        
        # 【资源管理】绑定后台任务，确保连接一定会被关闭
        background=BackgroundTask(cleanup_proxy)
    )