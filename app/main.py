from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.agent.agent import Agent
from app.agent.llm_client import LLMClient
from app.api.v1 import agent_router, message_router, project_router, session_router
from pythoncore.exception_handlers import register_exception_handlers
from app.tools import tool_loader 


@asynccontextmanager
async def lifespan(app: FastAPI):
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
app.include_router(message_router)
app.include_router(agent_router)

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
