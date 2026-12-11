from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from pythoncore.id import new_id
from app.models.session import AgentSession


class SessionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        project_id: str,
        title: str = "新会话",
        model_id: str | None = None,
        metadata: dict | None = None,
    ) -> AgentSession:
        session = AgentSession(
            id=new_id(),
            project_id=project_id,
            title=title,
            model_id=model_id,
            extra_metadata=metadata,
        )
        self.db.add(session)
        await self.db.flush()
        return session

    async def get_by_id(self, session_id: str, include_deleted: bool = False) -> AgentSession | None:
        stmt = select(AgentSession).where(AgentSession.id == session_id)
        if not include_deleted:
            stmt = stmt.where(AgentSession.deleted_at.is_(None))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_project(
        self,
        project_id: str,
        include_deleted: bool = False,
    ) -> list[AgentSession]:
        stmt = (
            select(AgentSession)
            .where(AgentSession.project_id == project_id)
            .order_by(AgentSession.last_active_at.desc(), AgentSession.updated_at.desc())
        )
        if not include_deleted:
            stmt = stmt.where(AgentSession.deleted_at.is_(None))
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def lock_by_id(self, session_id: str) -> AgentSession | None:
        stmt = select(AgentSession).where(
            AgentSession.id == session_id,
            AgentSession.deleted_at.is_(None),
        ).with_for_update()
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, session_id: str, **values) -> bool:
        values["updated_at"] = func.now()
        stmt = (
            update(AgentSession)
            .where(AgentSession.id == session_id, AgentSession.deleted_at.is_(None))
            .values(**values)
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def touch(self, session_id: str) -> None:
        stmt = (
            update(AgentSession)
            .where(AgentSession.id == session_id, AgentSession.deleted_at.is_(None))
            .values(last_active_at=datetime.utcnow(), updated_at=func.now())
        )
        await self.db.execute(stmt)

    async def soft_delete(self, session_id: str) -> bool:
        stmt = (
            update(AgentSession)
            .where(AgentSession.id == session_id, AgentSession.deleted_at.is_(None))
            .values(deleted_at=datetime.utcnow())
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def update_summary(
        self,
        session_id: str,
        summary: str,
        summary_upto_turn_id: str,
        expected_upto_turn_id: str | None,
    ) -> bool:
        stmt = (
            update(AgentSession)
            .where(
                AgentSession.id == session_id,
                AgentSession.deleted_at.is_(None),
                AgentSession.summary_upto_turn_id == expected_upto_turn_id,
            )
            .values(
                summary=summary,
                summary_upto_turn_id=summary_upto_turn_id,
                updated_at=func.now(),
            )
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0
