# app/core/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.models.all_models import Base

# 请修改为你的 MySQL 账号密码
# 格式: mysql+aiomysql://user:password@host:port/dbname
SQLALCHEMY_DATABASE_URL = "mysql+aiomysql://user:pwd@localhost:3306/mock_db"

engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    echo=True, # 调试模式，会打印 SQL，生产环境关闭
)

# 创建异步 Session 工厂
AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

# 获取 DB 的依赖函数 (Dependency)
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

# 初始化数据库表工具函数
async def init_db():
    async with engine.begin() as conn:
        # 慎用：这会删除所有表重建，开发初期可以用，后期要用 Alembic 迁移
        # await conn.run_sync(Base.metadata.drop_all) 
        await conn.run_sync(Base.metadata.create_all)