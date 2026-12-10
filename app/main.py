from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.agent.agent import Agent
from app.agent.llm_client import LLMClient
from app.api.v1 import agent_router, history_router, project_router, session_router
from app.core.exception_handlers import register_exception_handlers
from app.tools import tool_loader
from pythoncore.token_manager import TokenManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    await TokenManager.init()

    registry = tool_loader.load_tools()
    llm = LLMClient()
    app.state.agent = Agent(llm, registry)
    print("Agent service started")
    yield
    print("Agent service stopped")


app = FastAPI(lifespan=lifespan)
register_exception_handlers(app)
app.include_router(project_router)
app.include_router(session_router)
app.include_router(history_router)
app.include_router(agent_router)
