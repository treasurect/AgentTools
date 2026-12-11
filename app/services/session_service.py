from sqlalchemy.ext.asyncio import AsyncSession

from pythoncore.exceptions import NotFoundError
from app.repositories.project_repository import ProjectRepository
from app.repositories.session_repository import SessionRepository
from app.schemas.session import SessionCreate, SessionUpdate


class SessionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.project_repo = ProjectRepository(db)
        self.session_repo = SessionRepository(db)

    async def _get_project(self, project_id: str):
        project = await self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError("项目不存在")
        return project

    async def create(self, project_id: str, payload: SessionCreate):
        await self._get_project(project_id)
        session = await self.session_repo.create(
            project_id=project_id,
            title=payload.title or "新会话",
            model_id=payload.model_id,
            metadata=payload.metadata,
        )
        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def list_by_project(self, project_id: str):
        await self._get_project(project_id)
        return await self.session_repo.get_by_project(project_id)

    async def get(self, session_id: str):
        session = await self.session_repo.get_by_id(session_id)
        if session is None:
            raise NotFoundError("会话不存在")
        return session

    async def update(self, session_id: str, payload: SessionUpdate):
        await self.get(session_id)
        values = payload.model_dump(exclude_unset=True)
        if "metadata" in values:
            values["extra_metadata"] = values.pop("metadata")
        if not values:
            return await self.get(session_id)
        await self.session_repo.update(session_id, **values)
        await self.db.commit()
        return await self.get(session_id)

    async def delete(self, session_id: str):
        await self.get(session_id)
        await self.session_repo.soft_delete(session_id)
        await self.db.commit()
