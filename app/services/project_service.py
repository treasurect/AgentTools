from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.repositories.project_repository import ProjectRepository
from app.repositories.session_repository import SessionRepository
from app.schemas.project import ProjectCreate, ProjectUpdate


def resolve_owner_id(owner_id: str | None) -> str:
    if owner_id:
        return owner_id
    try:
        from pythoncore.token_manager import TokenManager

        user_id = TokenManager.get_user_id()
        if user_id is not None:
            return str(user_id)
    except Exception:
        pass
    return "anonymous"


class ProjectService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.project_repo = ProjectRepository(db)
        self.session_repo = SessionRepository(db)

    async def create(self, payload: ProjectCreate):
        owner_id = resolve_owner_id(payload.owner_id)
        project = await self.project_repo.create(
            name=payload.name,
            owner_id=owner_id,
            description=payload.description,
        )
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def list_projects(self, owner_id: str | None = None):
        owner_id = resolve_owner_id(owner_id)
        return await self.project_repo.list_by_owner(owner_id)

    async def get(self, project_id: str):
        project = await self.project_repo.get_by_id(project_id)
        if project is None:
            raise NotFoundError("项目不存在")
        return project

    async def update(self, project_id: str, payload: ProjectUpdate):
        await self.get(project_id)
        values = payload.model_dump(exclude_unset=True)
        if not values:
            return await self.get(project_id)
        await self.project_repo.update(project_id, **values)
        await self.db.commit()
        return await self.get(project_id)

    async def delete(self, project_id: str):
        await self.get(project_id)
        sessions = await self.session_repo.get_by_project(project_id)
        for session in sessions:
            await self.session_repo.soft_delete(session.id)
        await self.project_repo.soft_delete(project_id)
        await self.db.commit()
