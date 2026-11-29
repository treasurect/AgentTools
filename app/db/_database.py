import os
from urllib.parse import quote_plus

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

# 数据库连接配置
DB_USER = os.getenv("DB_USER", "treasure")
DB_PASSWORD = os.getenv("DB_PWD","")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "restart_ai")

DATABASE_URL = (
    f"mysql+aiomysql://"
    f"{quote_plus(DB_USER)}:"
    f"{quote_plus(DB_PASSWORD)}@"
    f"{DB_HOST}:"
    f"{DB_PORT}/"
    f"{DB_NAME}"
    f"?charset=utf8mb4"
)


# ORM 基类
class Base(DeclarativeBase):
    pass


# 异步数据库引擎
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

# Session 工厂
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# FastAPI 依赖注入
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
