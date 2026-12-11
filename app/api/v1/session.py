from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db._database import get_db
from app.api.token import get_bearer_token
from app.schemas.session import SessionCreate, SessionResponse, SessionUpdate
from app.services.session_service import SessionService

router = APIRouter(prefix="/api/agent/sessions", tags=["sessions"])


@router.post("/create", response_model=SessionResponse)
async def create_session(request: Request, project_id: str, payload: SessionCreate, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    return await SessionService(db).create(project_id, payload)


@router.get("/list", response_model=list[SessionResponse])
async def list_sessions(request: Request, project_id: str, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    return await SessionService(db).list_by_project(project_id)


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(request: Request, session_id: str, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    return await SessionService(db).get(session_id)


@router.patch("/{session_id}", response_model=SessionResponse)
async def update_session(request: Request, session_id: str, payload: SessionUpdate, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    return await SessionService(db).update(session_id, payload)


@router.delete("/{session_id}")
async def delete_session(request: Request, session_id: str, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    await SessionService(db).delete(session_id)
    return {"code": 200, "msg": "删除成功"}
