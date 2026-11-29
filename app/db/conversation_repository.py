from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.conversation_dto import AiConversation
from app.db.message_dto import AiMessage


class ConversationRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, user_id: int, title: str = "新对话"):
        conversation = AiConversation(
            user_id=user_id,
            title=title,
            summary_upto_message_id=0,
            summary_tokens=0,
        )
        self.db.add(conversation)
        await self.db.flush()
        return conversation

    async def get_by_id(self, conversation_id: int, user_id: int):
        stmt = select(AiConversation).where(
            AiConversation.id == conversation_id,
            AiConversation.user_id == user_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_list(self, user_id: int):
        stmt = (
            select(AiConversation)
            .where(AiConversation.user_id == user_id)
            .order_by(AiConversation.updated_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def update_title(
        self,
        conversation_id: int,
        user_id: int,
        title: str,
    ):
        stmt = (
            update(AiConversation)
            .where(
                AiConversation.id == conversation_id,
                AiConversation.user_id == user_id,
            )
            .values(title=title)
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def touch(self, conversation_id: int):
        stmt = (
            update(AiConversation)
            .where(AiConversation.id == conversation_id)
            .values(updated_at=func.now())
        )
        await self.db.execute(stmt)

    async def delete(self, conversation_id: int, user_id: int):
        conversation = await self.get_by_id(conversation_id, user_id)
        if conversation is None:
            return False

        # 先删除消息，再删除会话
        await self.db.execute(
            delete(AiMessage).where(
                AiMessage.conversation_id == conversation_id
            )
        )
        await self.db.delete(conversation)
        return True

    async def update_summary(
        self,
        conversation_id: int,
        summary: str,
        summary_tokens: int,
        summary_upto_message_id: int,
        expected_upto_message_id: int | None,
    ):
        """
        使用旧摘要游标进行条件更新，避免并发摘要覆盖。
        """
        stmt = update(AiConversation).where(
            AiConversation.id == conversation_id,
            AiConversation.summary_upto_message_id
            == expected_upto_message_id,
        ).values(
            summary=summary,
            summary_tokens=summary_tokens,
            summary_upto_message_id=summary_upto_message_id,
            summary_updated_at=func.now(),
        )

        result = await self.db.execute(stmt)
        return result.rowcount > 0
