from contextlib import asynccontextmanager
import time
from datetime import datetime, timezone

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.agent.agent import Agent
from app.agent.llm_client import LLMClient
from app.api.v1 import agent_router, health_router, message_router, project_router, session_router
from pythoncore.exception_handlers import register_exception_handlers
from app.tools import tool_loader 


@asynccontextmanager
async def lifespan(app: FastAPI):
    registry = tool_loader.load_tools()
    llm = LLMClient()
    app.state.agent = Agent(llm, registry)
    app.state.started_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    app.state.started_monotonic = time.monotonic()
    print("Agent service started")
    yield
    print("Agent service stopped")


app = FastAPI(lifespan=lifespan)
register_exception_handlers(app)
app.include_router(project_router)
app.include_router(session_router)
app.include_router(message_router)
app.include_router(agent_router)
app.include_router(health_router)

app.add_middleware(CORSMiddleware,
    allow_origins=[
        "https://www.treasurect.site",
        "https://treasurect.site",
    ],
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
