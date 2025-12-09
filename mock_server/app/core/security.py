# app/core/security.py
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta,timezone
from typing import Optional
# jose 是 Python 处理 JWT (JSON Web Tokens) 的标准库
# JWTError 用于捕获 Token 过期、签名无效等错误
from jose import jwt, JWTError
# passlib 是 Python 的密码哈希库，CryptContext 是其核心上下文管理器
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
# OAuth2PasswordBearer 是 FastAPI 内置的安全工具，用于从请求头提取 Token
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.all_models import User

# ==============================================================================
# 1. 基础配置
# ==============================================================================

# 加载 .env 文件中的环境变量
load_dotenv()

# 【重要】SECRET_KEY 是用于给 Token 签名的密钥。
# 如果 .env 文件里没配，为了防报错，给一个默认的不安全字符串（仅限本地调试）
SECRET_KEY = os.getenv("SECRET_KEY", "unsafe-default-key-please-change-in-env")

# 签名算法，HS256 是最常用的对称加密算法
ALGORITHM = "HS256"

# Token 过期时间设置
# 之前默认是 15 分钟太短，导致频繁掉线。
# 现在设置为 7 天 (60分钟 * 24小时 * 7天)，提升开发体验。
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7

# ==============================================================================
# 2. 密码加密工具
# ==============================================================================

# 创建密码哈希上下文
# schemes=["bcrypt"]: 指定使用 bcrypt 算法（目前最安全的哈希算法之一，抗彩虹表攻击）
# deprecated="auto": 自动处理旧版本的哈希兼容性
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 定义 OAuth2 模式
# tokenUrl="/auth/login": 告诉 Swagger UI (自动文档) 登录接口在哪里。
# 当你在文档点击 "Authorize" 时，它会向这个地址发送用户名密码获取 Token。
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码是否正确。
    :param plain_password: 用户输入的明文密码 (如 "123456")
    :param hashed_password: 数据库里存的哈希值 (如 "$2b$12$...")
    :return: True (匹配) / False (不匹配)
    """
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """
    将明文密码转换为哈希值。
    我们在注册时调用此函数，存入数据库的是这个哈希值，而不是明文。
    """
    return pwd_context.hash(password)

# ==============================================================================
# 3. Token 生成与解析
# ==============================================================================

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    生成 JWT Access Token。
    :param data: 需要封装进 Token 的信息 (Payload)，通常包含用户名、用户ID
    :param expires_delta: 自定义过期时间
    """
    to_encode = data.copy()
    
    # 确定过期时间,没传则默认 7 天
    # aware datetime (带 UTC 时区信息)，更加标准和安全
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # 将过期时间 'exp' 写入 Payload
    # JWT 标准规定 'exp' 字段用于记录过期时间戳，客户端和服务端都认这个字段
    to_encode.update({"exp": expire})
    
    # 使用 SECRET_KEY 和指定算法生成加密的 Token 字符串
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)) -> User:
    """
    【核心依赖函数】获取当前登录用户。
    这是保护 API 接口的守门员。
    
    FastAPI 的 Depends 机制会自动：
    1. 从请求头 Authorization: Bearer <token> 中提取 token。
    2. 如果没有 token，直接抛出 401 错误。
    3. 如果有 token，调用此函数进行验证。
    """
    
    # 定义一个标准的 401 未认证异常
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # 1. 解析 Token
        # 如果 Token 过期、被篡改、或格式错误，jwt.decode 会自动抛出异常
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        # 2. 从 Payload 中提取用户信息
        # "sub" (Subject) 是 JWT 标准字段，我们在登录时把 username 存进去了
        username: str = payload.get("sub")
        
        if username is None:
            raise credentials_exception
            
    except JWTError:
        # 捕获所有 JWT 相关错误 (如 Signature has expired, Invalid signature 等)
        raise credentials_exception
    
    # 3. 验证通过后，去数据库查询用户是否存在
    # 这一步是为了防止：Token 还没过期，但用户已经被管理员删除了的情况
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalars().first()
    
    if user is None:
        raise credentials_exception
        
    # 4. 返回用户对象
    # 这样后续的 API (如 create_project) 就能通过 current_user: User = Depends(get_current_user) 直接拿到用户信息
    return user