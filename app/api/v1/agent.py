import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.agent.agent import Agent

from app.db._database import get_db
from app.api.token import get_bearer_token
from app.schemas.agent import AgentChatRequest, AgentChatResponse

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/chat", response_model=AgentChatResponse)
async def chat(
    request: Request,
    payload: AgentChatRequest,
    db: AsyncSession = Depends(get_db),
):
    token = get_bearer_token(request)
    messages = [message.model_dump() for message in payload.messages]
    options = payload.options
    result = await request.app.state.agent.chat(
        db,
        payload.project_id,
        messages,
        payload.session_id,
        payload.model_id,
        token,
        options
    )
    return result


@router.post("/chatStream")
async def chat_stream(
    request: Request,
    payload: AgentChatRequest,
    db: AsyncSession = Depends(get_db),
):
    token = get_bearer_token(request)
    messages = [message.model_dump() for message in payload.messages]
    options = payload.options

    async def event_stream():
        async for event in request.app.state.agent.chat_stream(
            db,
            payload.project_id,
            messages,
            payload.session_id,
            payload.model_id,
            token,
            options
        ):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            if event.get("type") == "DONE":
                yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
