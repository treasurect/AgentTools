from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db._database import get_db
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.project_service import ProjectService

router = APIRouter(prefix="/api/agent/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse)
async def create_project(payload: ProjectCreate, db: AsyncSession = Depends(get_db)):
    return await ProjectService(db).create(payload)


@router.get("", response_model=list[ProjectResponse])
async def list_projects(owner_id: str | None = None, db: AsyncSession = Depends(get_db)):
    return await ProjectService(db).list_projects(owner_id)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    return await ProjectService(db).get(project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, payload: ProjectUpdate, db: AsyncSession = Depends(get_db)):
    return await ProjectService(db).update(project_id, payload)


@router.delete("/{project_id}")
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    await ProjectService(db).delete(project_id)
    return {"code": 200, "msg": "删除成功"}
