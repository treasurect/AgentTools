from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db._database import get_db
from app.api.token import get_bearer_token
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.project_service import ProjectService

router = APIRouter(prefix="/api/agent/projects", tags=["projects"])


@router.post("/create", response_model=ProjectResponse)
async def create_project(request: Request, payload: ProjectCreate, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    return await ProjectService(db).create(payload)


@router.get("/list", response_model=list[ProjectResponse])
async def list_projects(
    request: Request,
    owner_id: str = Query(min_length=1, max_length=36),
    db: AsyncSession = Depends(get_db),
):
    get_bearer_token(request)
    return await ProjectService(db).list_projects(owner_id)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(request: Request, project_id: str, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    return await ProjectService(db).get(project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(request: Request, project_id: str, payload: ProjectUpdate, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    return await ProjectService(db).update(project_id, payload)


@router.delete("/{project_id}")
async def delete_project(request: Request, project_id: str, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    await ProjectService(db).delete(project_id)
    return {"code": 200, "msg": "删除成功"}
