# app/models/all_models.py

from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey, Enum, JSON, DateTime,Float
from sqlalchemy.orm import relationship, DeclarativeBase
from sqlalchemy.sql import func
import enum

# 定义基类
class Base(DeclarativeBase):
    pass

# --- 枚举类型定义 ---
class HttpMethod(str, enum.Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"

class MockStrategy(str, enum.Enum):
    SELECTED = "selected"     # 始终返回被选中的那一条
    SEQUENTIAL = "sequential" # 轮询返回 (第一次A, 第二次B...)

# --- 表结构定义 ---

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    email = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关联：一个用户有多个项目
    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    
    # 核心：路由前缀，例如 "mall" -> 访问 /mock/mall/...
    url_prefix = Column(String(50), unique=True, index=True, nullable=False)
    
    # 核心：代理目标，例如 "http://127.0.0.1:8080"
    # 如果为空，且没有匹配 mock，则返回 404
    proxy_target = Column(String(255), nullable=True)
    
    owner = relationship("User", back_populates="projects")
    interfaces = relationship("Interface", back_populates="project", cascade="all, delete-orphan")

class Interface(Base):
    """
    接口定义表 (路由规则)
    """
    __tablename__ = "interfaces"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    path = Column(String(255), nullable=False) # 例如 "/user/login"
    method = Column(Enum(HttpMethod), nullable=False, default=HttpMethod.GET)
    description = Column(String(255), nullable=True)
    
    # 开关：是否启用 Mock。
    # True = 优先走 MockData; False = 强制走 Project 的 proxy_target
    is_mock_enabled = Column(Boolean, default=True)
    
    # Mock 策略：固定返回某一个，还是轮询
    mock_strategy = Column(Enum(MockStrategy), default=MockStrategy.SELECTED)
    
    project = relationship("Project", back_populates="interfaces")
    mock_data_list = relationship("MockData", back_populates="interface", cascade="all, delete-orphan")

class MockData(Base):
    """
    具体的 Mock 响应数据
    """
    __tablename__ = "mock_data"
    
    id = Column(Integer, primary_key=True, index=True)
    interface_id = Column(Integer, ForeignKey("interfaces.id"), nullable=False)
    
    name = Column(String(100), nullable=False) # 场景名：例如 "登录成功", "密码错误"
    
    response_body = Column(JSON, nullable=True) # 返回的 JSON 数据
    status_code = Column(Integer, default=200)
    response_headers = Column(JSON, nullable=True) # 自定义 Headers
    
    # 排序权重 (用于顺序返回策略)
    sort_order = Column(Integer, default=0)
    
    # 是否为当前选中 (用于 selected 策略)
    is_active = Column(Boolean, default=False)

    is_stream = Column(Boolean, default=False)
    stream_delay = Column(Float, default=0.5)
    
    interface = relationship("Interface", back_populates="mock_data_list")