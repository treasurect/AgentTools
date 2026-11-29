from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.db._database import get_db
from app.agent.llm_client import LLMClient
from app.agent.agent import Agent
from pythoncore.login import login
from app.tools import tool_loader


@asynccontextmanager
async def lifespan(app: FastAPI):
    await login()

    registry = tool_loader.load_tools()
    llm = LLMClient()

    app.state.agent = Agent(llm, registry)
    print("Agent service started")
    yield
    print("Agent service stopped")


app = FastAPI(lifespan=lifespan)


class AgentRequest(BaseModel):
    message: str
    conversation_id: int | None = None
    model_id: str | None = None


@app.post("/api/agent/chat")
async def chat(request: AgentRequest, db: AsyncSession = Depends(get_db)):
    agent = app.state.agent
    result = await agent.chat(db, request.message, request.conversation_id, request.model_id)
    return {
        "code": 200,
        "msg": "获取成功",
        "data": result
    }


@app.post("/api/agent/chatStream")
async def chat_stream(request: AgentRequest, db: AsyncSession = Depends(get_db)):
    agent = app.state.agent
    stream = agent.chat_stream(db, request.message, request.conversation_id, request.model_id)
    return StreamingResponse(stream, media_type="text/event-stream")
