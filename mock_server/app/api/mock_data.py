# app/api/mock_data.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from pydantic import BaseModel
# 关键修改：引入 Union, List
from typing import List, Optional, Any, Dict, Union 

from app.core.database import get_db
from app.models.all_models import MockData, Interface, Project
from app.core.security import get_current_user

router = APIRouter(prefix="/mock_data", tags=["Mock Data"])

# --- Pydantic 模型 ---

class MockDataCreate(BaseModel):
    interface_id: int
    name: str
    
    # 关键修改：允许 Dict 或者 List
    response_body: Union[Dict[str, Any], List[Any]] 
    
    status_code: int = 200
    response_headers: Optional[Dict[str, str]] = None
    is_active: bool = False
    
    # 新增流式字段
    is_stream: bool = False
    stream_delay: float = 0.5

class MockDataUpdate(BaseModel):
    name: Optional[str] = None
    
    # 关键修改：允许 Dict 或者 List
    response_body: Optional[Union[Dict[str, Any], List[Any]]] = None
    
    status_code: Optional[int] = None
    response_headers: Optional[Dict[str, str]] = None
    is_active: Optional[bool] = None
    
    # 新增流式字段
    is_stream: Optional[bool] = None
    stream_delay: Optional[float] = None

class MockDataOut(BaseModel):
    id: int
    interface_id: int
    name: str
    # 关键修改：允许 Dict 或者 List
    response_body: Optional[Union[Dict[str, Any], List[Any]]]
    status_code: int
    is_active: bool
    is_stream: bool       # 返回给前端
    stream_delay: float   # 返回给前端
    
    class Config:
        from_attributes = True

# --- 辅助函数 ---
async def check_interface_permission(db: AsyncSession, interface_id: int, user_id: int):
    query = (
        select(Interface)
        .join(Project, Interface.project_id == Project.id)
        .where(Interface.id == interface_id, Project.user_id == user_id)
    )
    result = await db.execute(query)
    interface = result.scalars().first()
    if not interface:
        raise HTTPException(status_code=404, detail="Interface not found or permission denied")
    return interface

# --- API 实现 ---

@router.post("", response_model=MockDataOut)
async def create_mock_data(
    item: MockDataCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    await check_interface_permission(db, item.interface_id, current_user.id)
    
    if item.is_active:
        await db.execute(
            update(MockData)
            .where(MockData.interface_id == item.interface_id)
            .values(is_active=False)
        )
    
    new_mock = MockData(
        interface_id=item.interface_id,
        name=item.name,
        response_body=item.response_body,
        status_code=item.status_code,
        response_headers=item.response_headers,
        is_active=item.is_active,
        # 写入新字段
        is_stream=item.is_stream,
        stream_delay=item.stream_delay
    )
    db.add(new_mock)
    await db.commit()
    await db.refresh(new_mock)
    return new_mock

@router.get("/interface/{interface_id}", response_model=List[MockDataOut])
async def list_mock_data(
    interface_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    await check_interface_permission(db, interface_id, current_user.id)
    result = await db.execute(select(MockData).where(MockData.interface_id == interface_id))
    return result.scalars().all()

@router.put("/{mock_id}", response_model=MockDataOut)
async def update_mock_data(
    mock_id: int,
    item: MockDataUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    result = await db.execute(select(MockData).where(MockData.id == mock_id))
    db_mock = result.scalars().first()
    if not db_mock:
        raise HTTPException(status_code=404, detail="Mock data not found")
        
    await check_interface_permission(db, db_mock.interface_id, current_user.id)
    
    if item.is_active is True:
        await db.execute(
            update(MockData)
            .where(MockData.interface_id == db_mock.interface_id)
            .values(is_active=False)
        )
    
    for key, value in item.dict(exclude_unset=True).items():
        setattr(db_mock, key, value)
        
    await db.commit()
    await db.refresh(db_mock)
    return db_mock

@router.delete("/{mock_id}")
async def delete_mock_data(
    mock_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    result = await db.execute(select(MockData).where(MockData.id == mock_id))
    db_mock = result.scalars().first()
    if not db_mock:
        raise HTTPException(404, "Not found")
        
    await check_interface_permission(db, db_mock.interface_id, current_user.id)
    
    await db.delete(db_mock)
    await db.commit()
    return {"message": "Deleted"}