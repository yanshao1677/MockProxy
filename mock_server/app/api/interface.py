# app/api/interface.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional

from app.core.database import get_db
from app.models.all_models import Interface, Project, User, HttpMethod, MockStrategy
from app.core.security import get_current_user

router = APIRouter(prefix="/interfaces", tags=["Interfaces"])

# --- Pydantic 模型 ---
class InterfaceCreate(BaseModel):
    project_id: int
    path: str          
    method: HttpMethod 
    description: Optional[str] = None
    is_mock_enabled: bool = True
    mock_strategy: MockStrategy = MockStrategy.SELECTED

class InterfaceUpdate(BaseModel):
    path: Optional[str] = None
    method: Optional[HttpMethod] = None # 【修改点】允许修改 Method
    description: Optional[str] = None
    is_mock_enabled: Optional[bool] = None
    mock_strategy: Optional[MockStrategy] = None

class InterfaceOut(BaseModel):
    id: int
    project_id: int
    path: str
    method: str
    description: Optional[str]
    is_mock_enabled: bool
    mock_strategy: str

    class Config:
        from_attributes = True

# --- 辅助函数 ---
async def check_project_permission(db: AsyncSession, project_id: int, user_id: int):
    result = await db.execute(select(Project).where(Project.id == project_id, Project.user_id == user_id))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or permission denied")
    return project

# --- API 实现 ---

@router.post("", response_model=InterfaceOut)
async def create_interface(
    item: InterfaceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
 	# 1. 鉴权：确认项目属于当前用户
    await check_project_permission(db, item.project_id, current_user.id)
    
	 # 2. 处理 Path 格式 (确保以 / 开头)
    clean_path = f"/{item.path.strip('/')}"

	# 3. 检查是否重复 (同一个项目下，Method + Path 必须唯一)
    check = await db.execute(
        select(Interface).where(
            Interface.project_id == item.project_id,
            Interface.path == clean_path,
            Interface.method == item.method
        )
    )
    if check.scalars().first():
        raise HTTPException(status_code=400, detail="Interface already exists in this project")

	# 4. 创建
    new_interface = Interface(
        project_id=item.project_id,
        path=clean_path,
        method=item.method,
        description=item.description,
        is_mock_enabled=item.is_mock_enabled,
        mock_strategy=item.mock_strategy
    )
    db.add(new_interface)
    await db.commit()
    await db.refresh(new_interface)
    return new_interface

@router.get("/project/{project_id}", response_model=List[InterfaceOut])
async def list_interfaces_by_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 鉴权
    await check_project_permission(db, project_id, current_user.id)
    # 查询列表
    result = await db.execute(select(Interface).where(Interface.project_id == project_id))
    return result.scalars().all()

@router.put("/{interface_id}", response_model=InterfaceOut)
async def update_interface(
    interface_id: int,
    item: InterfaceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. 查 Interface
    result = await db.execute(select(Interface).where(Interface.id == interface_id))
    db_interface = result.scalars().first()
    if not db_interface:
        raise HTTPException(status_code=404, detail="Interface not found")
        
    # 2. 鉴权
    await check_project_permission(db, db_interface.project_id, current_user.id)
    
    # 3. 处理 Path 格式
    new_path = db_interface.path
    if item.path:
        new_path = f"/{item.path.strip('/')}"

    # 4. 【修改点】查重逻辑：如果修改了 Path 或 Method，必须检查是否冲突
    new_method = item.method or db_interface.method
    
    if (new_path != db_interface.path) or (new_method != db_interface.method):
        check = await db.execute(
            select(Interface).where(
                Interface.project_id == db_interface.project_id,
                Interface.path == new_path,
                Interface.method == new_method,
                Interface.id != interface_id # 排除自己
            )
        )
        if check.scalars().first():
            raise HTTPException(status_code=400, detail="Interface conflict: Method + Path already exists")

    # 5. 更新字段
    for key, value in item.dict(exclude_unset=True).items():
        if key == 'path':
            value = new_path
        setattr(db_interface, key, value)
        
    await db.commit()
    await db.refresh(db_interface)
    return db_interface

@router.delete("/{interface_id}")
async def delete_interface(
    interface_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Interface).where(Interface.id == interface_id))
    db_interface = result.scalars().first()
    if not db_interface:
        raise HTTPException(status_code=404, detail="Interface not found")
        
    await check_project_permission(db, db_interface.project_id, current_user.id)
    
    await db.delete(db_interface)
    await db.commit()
    return {"message": "Interface deleted"}