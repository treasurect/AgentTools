from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from pythoncore.id import new_id
from app.models.message import Message


class MessageRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        turn_id: str,
        session_id: str,
        role: str,
        content: dict,
        message_type: str,
        sequence: int,
        status: str = "completed",
        error_message: str | None = None,
    ) -> Message:
        message = Message(
            id=new_id(),
            turn_id=turn_id,
            session_id=session_id,
            role=role,
            content=content,
            message_type=message_type,
            sequence=sequence,
            status=status,
            error_message=error_message,
        )
        self.db.add(message)
        await self.db.flush()
        return message

    async def get_by_id(self, message_id: str) -> Message | None:
        stmt = select(Message).where(Message.id == message_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_turn(self, turn_id: str) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.turn_id == turn_id)
            .order_by(Message.sequence.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_session(
        self,
        session_id: str,
        limit: int = 200,
        offset: int = 0,
    ) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.created_at.asc(), Message.sequence.asc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_turns(self, turn_ids: list[str]) -> list[Message]:
        if not turn_ids:
            return []
        stmt = (
            select(Message)
            .where(Message.turn_id.in_(turn_ids))
            .order_by(Message.turn_id.asc(), Message.sequence.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update(self, message_id: str, **values) -> bool:
        stmt = update(Message).where(Message.id == message_id).values(**values)
        result = await self.db.execute(stmt)
        return result.rowcount > 0
