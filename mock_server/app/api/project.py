# app/api/project.py
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
import time

from app.core.database import get_db
from app.models.all_models import Project, User, Interface, MockData # 引入所有模型
from app.core.security import get_current_user

router = APIRouter(prefix="/projects", tags=["Projects"])

# --- Pydantic 模型 (用于请求和响应) ---
class ProjectCreate(BaseModel):
    name: str
    url_prefix: str
    proxy_target: Optional[str] = None
    description: Optional[str] = None

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    url_prefix: Optional[str] = None # 允许修改前缀
    proxy_target: Optional[str] = None
    description: Optional[str] = None

class ProjectOut(BaseModel):
    id: int
    name: str
    url_prefix: str
    proxy_target: Optional[str]
    description: Optional[str]
    
    class Config:
        from_attributes = True # 允许从 ORM 对象读取数据

# --- 2. 新增：导出数据模型 (用于文档生成，可选) ---
class ProjectExportData(BaseModel):
    project: dict
    interfaces: List[dict]        

# --- 接口实现 ---
# 1. 创建接口
@router.post("", response_model=ProjectOut)
async def create_project(
    item: ProjectCreate, 
    db: AsyncSession = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # 1. 检查 url_prefix 是否全局唯一 (防止冲突)
    # 注意：这里我们加上 user_id 条件，区分不同用户的 prefix 不能重复
    check = await db.execute(
        select(Project).where(
            Project.url_prefix == item.url_prefix, 
            Project.user_id == current_user.id # 关键：只查自己的
        )
    )
    if check.scalars().first():
        raise HTTPException(status_code=400, detail="You already have a project with this prefix")

    # 2. 创建项目
    new_project = Project(
        name=item.name,
        url_prefix=item.url_prefix,
        proxy_target=item.proxy_target,
        description=item.description,
        user_id=current_user.id # 绑定当前登录用户
    )
    db.add(new_project)
    await db.commit()
    await db.refresh(new_project)
    return new_project

# 2. 获取列表接口
@router.get("", response_model=List[ProjectOut])
async def list_my_projects(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 只查询属于当前用户的项目
    result = await db.execute(select(Project).where(Project.user_id == current_user.id))
    return result.scalars().all()

# --- 新增/修改：更新项目接口 ---
@router.put("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: int,
    item: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. 查找项目并鉴权
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 2. 如果修改了前缀，需要检查是否和其他项目冲突
    if item.url_prefix and item.url_prefix != project.url_prefix:
        check = await db.execute(
            select(Project).where(
                Project.url_prefix == item.url_prefix,
                Project.user_id == current_user.id,
                Project.id != project_id # 排除自己
            )
        )
        if check.scalars().first():
            raise HTTPException(status_code=400, detail="Prefix already used by another project")

    # 3. 更新字段
    for key, value in item.dict(exclude_unset=True).items():
        setattr(project, key, value)

    await db.commit()
    await db.refresh(project)
    return project    

@router.delete("/{project_id}")
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 查找项目，并确保是自己的项目
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    await db.delete(project)
    await db.commit()
    return {"message": "Project deleted successfully"}


# --- 辅助函数：处理前缀冲突 ---
async def generate_unique_prefix(db: AsyncSession, user_id: int, base_prefix: str) -> str:
    """
    检查前缀是否存在，如果存在则自动追加 _copy_时间戳
    """
    check = await db.execute(
        select(Project).where(Project.url_prefix == base_prefix, Project.user_id == user_id)
    )
    if not check.scalars().first():
        return base_prefix
    
    # 冲突了，生成新前缀
    return f"{base_prefix}_copy_{int(time.time())}"

# --- 1. 复制项目 (Clone) ---
@router.post("/{project_id}/copy", response_model=ProjectOut)
async def copy_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. 查源项目
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    src_project = result.scalars().first()
    if not src_project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 2. 查源接口和Mock数据 (手动级联查询)
    # 获取所有接口
    interfaces_res = await db.execute(select(Interface).where(Interface.project_id == src_project.id))
    src_interfaces = interfaces_res.scalars().all()

    # 3. 创建新项目 (处理前缀冲突)
    new_prefix = await generate_unique_prefix(db, current_user.id, src_project.url_prefix)
    new_name = f"{src_project.name} (副本)"
    
    new_project = Project(
        name=new_name,
        url_prefix=new_prefix,
        proxy_target=src_project.proxy_target,
        description=src_project.description,
        user_id=current_user.id
    )
    db.add(new_project)
    await db.flush() # flush 以获取 new_project.id

    # 4. 复制接口和数据
    for src_face in src_interfaces:
        new_face = Interface(
            project_id=new_project.id,
            path=src_face.path,
            method=src_face.method,
            description=src_face.description,
            is_mock_enabled=src_face.is_mock_enabled,
            mock_strategy=src_face.mock_strategy
        )
        db.add(new_face)
        await db.flush() # 获取 new_face.id

        # 查该接口下的 Mock 数据
        mock_res = await db.execute(select(MockData).where(MockData.interface_id == src_face.id))
        src_mocks = mock_res.scalars().all()
        
        for src_mock in src_mocks:
            new_mock = MockData(
                interface_id=new_face.id,
                name=src_mock.name,
                response_body=src_mock.response_body,
                status_code=src_mock.status_code,
                response_headers=src_mock.response_headers,
                sort_order=src_mock.sort_order,
                is_active=src_mock.is_active,
                is_stream=src_mock.is_stream,
                stream_delay=src_mock.stream_delay
            )
            db.add(new_mock)

    await db.commit()
    await db.refresh(new_project)
    return new_project

# --- 2. 导出项目 (Export JSON) ---
@router.get("/{project_id}/export")
async def export_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 查项目
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 构建导出数据结构
    export_data = {
        "project": {
            "name": project.name,
            "url_prefix": project.url_prefix,
            "proxy_target": project.proxy_target,
            "description": project.description
        },
        "interfaces": []
    }

    # 查接口
    interfaces_res = await db.execute(select(Interface).where(Interface.project_id == project.id))
    interfaces = interfaces_res.scalars().all()

    for face in interfaces:
        face_data = {
            "path": face.path,
            "method": face.method,
            "description": face.description,
            "is_mock_enabled": face.is_mock_enabled,
            "mock_strategy": face.mock_strategy,
            "mock_data_list": []
        }
        
        # 查 Mock 数据
        mocks_res = await db.execute(select(MockData).where(MockData.interface_id == face.id))
        mocks = mocks_res.scalars().all()
        
        for mock in mocks:
            mock_data = {
                "name": mock.name,
                "response_body": mock.response_body,
                "status_code": mock.status_code,
                "response_headers": mock.response_headers,
                "is_active": mock.is_active,
                "is_stream": mock.is_stream,
                "stream_delay": mock.stream_delay
            }
            face_data["mock_data_list"].append(mock_data)
        
        export_data["interfaces"].append(face_data)

    return export_data

# --- 3. 导入项目 (Import JSON) ---
@router.post("/import")
async def import_project(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        content = await file.read()
        data = json.loads(content)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON file")

    # 校验基本结构
    if "project" not in data or "interfaces" not in data:
        raise HTTPException(status_code=400, detail="Invalid MockProxy Project format")

    proj_data = data["project"]
    
    # 处理前缀冲突
    new_prefix = await generate_unique_prefix(db, current_user.id, proj_data.get("url_prefix"))
    
    # 创建项目
    new_project = Project(
        name=proj_data.get("name", "Imported Project"),
        url_prefix=new_prefix,
        proxy_target=proj_data.get("proxy_target"),
        description=proj_data.get("description"),
        user_id=current_user.id
    )
    db.add(new_project)
    await db.flush()

    # 循环创建接口和数据
    for face_data in data.get("interfaces", []):
        new_face = Interface(
            project_id=new_project.id,
            path=face_data.get("path"),
            method=face_data.get("method"),
            description=face_data.get("description"),
            is_mock_enabled=face_data.get("is_mock_enabled", True),
            mock_strategy=face_data.get("mock_strategy", "selected")
        )
        db.add(new_face)
        await db.flush()

        for mock_data in face_data.get("mock_data_list", []):
            new_mock = MockData(
                interface_id=new_face.id,
                name=mock_data.get("name"),
                response_body=mock_data.get("response_body"),
                status_code=mock_data.get("status_code", 200),
                response_headers=mock_data.get("response_headers"),
                is_active=mock_data.get("is_active", False),
                is_stream=mock_data.get("is_stream", False),
                stream_delay=mock_data.get("stream_delay", 0.5)
            )
            db.add(new_mock)

    await db.commit()
    return {"message": "Import successful", "project_id": new_project.id}    