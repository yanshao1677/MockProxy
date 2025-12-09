# app/main.py
import asyncio
import gc  # <--- 1. 引入垃圾回收模块
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.database import init_db, engine

# 导入所有路由模块
from app.api import gateway, auth, project, interface, mock_data 

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- 启动阶段 ---
    print("正在初始化数据库...")
    await init_db()
    
    yield  # 服务运行中...
    
    # --- 关闭阶段 (关键修改) ---
    print("正在关闭数据库连接...")
    
    # 1. 释放连接池
    await engine.dispose()
    
    # 2. 【关键】给底层的 aiomysql 一点时间去真正关闭 socket
    # Windows 上如果没有这行 sleep，连接还没断开事件循环就关了，导致挂起
    await asyncio.sleep(0.1)
    
    # 3. 【关键】强制进行垃圾回收
    # 强行清理掉那些悬挂的资源对象
    gc.collect()
    
    print("数据库连接已关闭，服务已停止")

app = FastAPI(title="Mock Server", lifespan=lifespan)

# --- 配置 CORS ---
# 允许所有来源，防止前端跨域报错
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 注册路由 ---
app.include_router(auth.router)
app.include_router(project.router)
app.include_router(interface.router)
app.include_router(mock_data.router)

# 注意：gateway 是万能路由，必须放在最后
app.include_router(gateway.router) 

@app.get("/")
def read_root():
    return {"message": "Mock Server is running"}