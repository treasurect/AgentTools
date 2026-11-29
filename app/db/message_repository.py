from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.message_dto import AiMessage


class MessageRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
            self,
            conversation_id: int,
            role: str,
            content: str,
            status: str = "completed",
            extra: dict | None = None,
    ):
        message = AiMessage(
            conversation_id=conversation_id,
            role=role,
            content=content,
            status=status,
            extra=extra,
        )
        self.db.add(message)
        await self.db.flush()
        return message

    async def get_by_id(self, message_id: int):
        stmt = select(AiMessage).where(AiMessage.id == message_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_history(self,conversation_id: int,limit: int = 20,):
        """
        获取最近 N 条消息，返回结果按时间正序排列。
        """
        stmt = (
            select(AiMessage)
            .where(AiMessage.conversation_id == conversation_id)
            .order_by(AiMessage.id.desc())
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        messages = result.scalars().all()

        return list(reversed(messages))

    async def get_after_id(self,conversation_id: int,message_id: int,):
        """
        获取指定消息之后的所有消息。
        用于摘要构建。
        """
        stmt = (
            select(AiMessage)
            .where(
                AiMessage.conversation_id == conversation_id,
                AiMessage.id > message_id,
            )
            .order_by(AiMessage.id.asc())
        )

        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def update_status(self,message_id: int,status: str,):
        stmt = (
            update(AiMessage)
            .where(AiMessage.id == message_id)
            .values(status=status)
        )

        result = await self.db.execute(stmt)
        return result.rowcount > 0
