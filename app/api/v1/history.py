from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db._database import get_db
from app.schemas.message import MessageResponse
from app.schemas.turn import TurnResponse
from app.services.history_service import HistoryService

router = APIRouter(prefix="/api/agent/sessions", tags=["history"])


@router.get("/{session_id}/turns", response_model=list[TurnResponse])
async def list_turns(
    session_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await HistoryService(db).list_turns(session_id, limit=limit, offset=offset)


@router.get("/{session_id}/turns/{turn_id}/messages", response_model=list[MessageResponse])
async def list_turn_messages(session_id: str, turn_id: str, db: AsyncSession = Depends(get_db)):
    return await HistoryService(db).list_messages_by_turn(session_id, turn_id)


@router.get("/{session_id}/messages", response_model=list[MessageResponse])
async def list_session_messages(
    session_id: str,
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await HistoryService(db).list_messages_by_session(session_id, limit=limit, offset=offset)
