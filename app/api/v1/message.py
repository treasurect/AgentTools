from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db._database import get_db
from app.api.token import get_bearer_token
from app.schemas.message import MessageResponse
from app.schemas.turn import TurnResponse
from app.services.message_service import MessageService

router = APIRouter(prefix="/api/agent", tags=["messages"])


@router.get("/sessions/{session_id}/turns", response_model=list[TurnResponse])
async def list_turns(
    request: Request,
    session_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    get_bearer_token(request)
    return await MessageService(db).list_turns(session_id, limit=limit, offset=offset)


@router.get("/sessions/{session_id}/turns/{turn_id}/messages", response_model=list[MessageResponse])
async def list_turn_messages(request: Request, session_id: str, turn_id: str, db: AsyncSession = Depends(get_db)):
    get_bearer_token(request)
    return await MessageService(db).list_messages_by_turn(session_id, turn_id)


@router.get("/sessions/{session_id}/messages", response_model=list[MessageResponse])
async def list_session_messages(
    request: Request,
    session_id: str,
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    get_bearer_token(request)
    return await MessageService(db).list_messages_by_session(session_id, limit=limit, offset=offset)
