import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal, get_db
from app.core.token_manager import TokenManager
from app.llm.client import LLMClient
from app.agent.agent import Agent
from app.login.login import login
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

@app.get("/")
async def root():
    return {"message": "Hello Agent"}

@app.post("/api/agent/chat")
async def chat(request: AgentRequest, db: AsyncSession = Depends(get_db)):
    agent = app.state.agent
    result = await agent.chat(
        db,
        TokenManager.get_user_id(),
        request.message,
        request.conversation_id,
        request.model_id,
    )
    return {
        "code": 200,
        "msg": "获取成功",
        "data": result
    }

@app.post("/api/agent/chatStream")
async def chat_stream(request: AgentRequest, db: AsyncSession = Depends(get_db)):
    agent = app.state.agent
    stream = agent.chat_stream(
        db,
        TokenManager.get_user_id(),
        request.message,
        request.conversation_id,
        request.model_id,
    )
    return StreamingResponse(stream, media_type="text/event-stream")


async def main():
    await login()

    registry = tool_loader.load_tools()
    llm = LLMClient()
    agent = Agent(llm, registry)

    async with AsyncSessionLocal() as db:
        result = await agent.chat(
            db,
            TokenManager.get_user_id(),
            "青岛，今天的天气怎么样。8乘以10等于多少。找一下用户id是5的用户名是什么？",
        )
        json_str = json.dumps(result, ensure_ascii=False, indent=2)
        print(f"agent result -> {json_str}")


if __name__ == "__main__":
    asyncio.run(main())
