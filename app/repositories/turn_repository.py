from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from pythoncore.id import new_id
from app.models.turn import Turn


class TurnRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, session_id: str, turn_index: int, model_id: str | None = None) -> Turn:
        turn = Turn(
            id=new_id(),
            session_id=session_id,
            turn_index=turn_index,
            status="running",
            model_id=model_id,
            started_at=datetime.utcnow(),
        )
        self.db.add(turn)
        await self.db.flush()
        return turn

    async def get_by_id(self, turn_id: str) -> Turn | None:
        stmt = select(Turn).where(Turn.id == turn_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_session(
        self,
        session_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Turn]:
        stmt = (
            select(Turn)
            .where(Turn.session_id == session_id)
            .order_by(Turn.turn_index.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_completed_after(
        self,
        session_id: str,
        after_turn_id: str | None = None,
        limit: int = 10,
    ) -> list[Turn]:
        stmt = (
            select(Turn)
            .where(Turn.session_id == session_id, Turn.status == "completed")
            .order_by(Turn.turn_index.asc())
            .limit(limit)
        )
        if after_turn_id is not None:
            stmt = stmt.where(Turn.id != after_turn_id, Turn.turn_index > (
                select(Turn.turn_index).where(Turn.id == after_turn_id).scalar_subquery()
            ))
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_next_turn_index(self, session_id: str) -> int:
        stmt = select(func.max(Turn.turn_index)).where(Turn.session_id == session_id)
        result = await self.db.execute(stmt)
        current = result.scalar()
        return int(current or 0) + 1

    async def update(self, turn_id: str, **values) -> bool:
        values["updated_at"] = func.now()
        stmt = update(Turn).where(Turn.id == turn_id).values(**values)
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def mark_failed(self, turn_id: str, error_message: str) -> None:
        await self.update(
            turn_id,
            status="failed",
            error_message=error_message,
            completed_at=datetime.utcnow(),
        )
