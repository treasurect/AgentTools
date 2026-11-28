import asyncio

from sqlalchemy import text
from app.core.database import AsyncSessionLocal


async def main():
    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SELECT 1"))
        print("数据库连接成功：", result.scalar())


if __name__ == "__main__":
    asyncio.run(main())