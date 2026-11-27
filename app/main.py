import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from app.llm.client import LLMClient
from app.agent.agent import Agent
from app.login.login import login
from app.tools import tool_loader

@asynccontextmanager
async def lifespan(app:FastAPI):
    await login()

    registry = tool_loader.load_tools()
    llm = LLMClient()

    app.state.agent = Agent(llm, registry)
    print("Agent service started")
    yield
    print("Agent service stopped")

app = FastAPI(lifespan=lifespan)

class AgentRequest(BaseModel):
    message:str

@app.get("/")
async def root():
    return {"message": "Hello Agent"}

@app.post("/api/agent/chat")
async def chat(request: AgentRequest):
    agent = app.state.agent
    result = await agent.run(request.message)
    return {
        "code": 200,
        "msg": "获取成功",
        "data": result
    }


async def main():
    await login()

    registry = tool_loader.load_tools()

    llm = LLMClient()
    agent = Agent(llm, registry)
    result = await agent.run("青岛，今天的天气怎么样。8乘以10等于多少。找一下用户id是5的用户名是什么？")
    json_str = json.dumps(result, ensure_ascii=False, indent=2)
    print(f"agent result -> {json_str}")


if __name__ == "__main__":
    asyncio.run(main())
