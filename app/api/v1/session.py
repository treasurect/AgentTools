from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db._database import get_db
from app.schemas.session import SessionCreate, SessionResponse, SessionUpdate
from app.services.session_service import SessionService

router = APIRouter(prefix="/api/agent", tags=["sessions"])


@router.post("/projects/{project_id}/sessions", response_model=SessionResponse)
async def create_session(project_id: str, payload: SessionCreate, db: AsyncSession = Depends(get_db)):
    return await SessionService(db).create(project_id, payload)


@router.get("/projects/{project_id}/sessions", response_model=list[SessionResponse])
async def list_sessions(project_id: str, db: AsyncSession = Depends(get_db)):
    return await SessionService(db).list_by_project(project_id)


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str, db: AsyncSession = Depends(get_db)):
    return await SessionService(db).get(session_id)


@router.patch("/sessions/{session_id}", response_model=SessionResponse)
async def update_session(session_id: str, payload: SessionUpdate, db: AsyncSession = Depends(get_db)):
    return await SessionService(db).update(session_id, payload)


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, db: AsyncSession = Depends(get_db)):
    await SessionService(db).delete(session_id)
    return {"code": 200, "msg": "删除成功"}
