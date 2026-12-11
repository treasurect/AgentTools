from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from pythoncore.id import new_id
from app.models.project import Project


class ProjectRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, name: str, owner_id: str, description: str | None = None) -> Project:
        project = Project(id=new_id(), name=name, owner_id=owner_id, description=description)
        self.db.add(project)
        await self.db.flush()
        return project

    async def get_by_id(self, project_id: str, include_deleted: bool = False) -> Project | None:
        stmt = select(Project).where(Project.id == project_id)
        if not include_deleted:
            stmt = stmt.where(Project.deleted_at.is_(None))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_owner(self, owner_id: str, include_deleted: bool = False) -> list[Project]:
        stmt = (
            select(Project)
            .where(Project.owner_id == owner_id)
            .order_by(Project.updated_at.desc())
        )
        if not include_deleted:
            stmt = stmt.where(Project.deleted_at.is_(None))
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update(self, project_id: str, **values) -> bool:
        values["updated_at"] = func.now()
        stmt = update(Project).where(Project.id == project_id, Project.deleted_at.is_(None)).values(**values)
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def soft_delete(self, project_id: str) -> bool:
        stmt = (
            update(Project)
            .where(Project.id == project_id, Project.deleted_at.is_(None))
            .values(deleted_at=datetime.utcnow())
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0
