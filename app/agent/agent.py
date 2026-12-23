from sqlalchemy.ext.asyncio import AsyncSession

from app.tools.tool_registry import ToolRegistry
from app.agent._base import BaseAgent
from app.services.chat_service import ChatService


class Agent(BaseAgent):
    def __init__(self, llm, tool_registry: ToolRegistry):
        self.llm = llm
        self.tool_registry = tool_registry

    async def chat(
        self,
        db: AsyncSession,
        project_id: str,
        messages: list[dict],
        session_id: str | None = None,
        model_id: str | None = None,
        token: str = "",
        options: dict | None = None,
    ):
        service = ChatService(db, self.llm, self.tool_registry, token=token, options=options)
        return await service.chat(project_id, messages, session_id, model_id)

    async def chat_stream(
        self,
        db: AsyncSession,
        project_id: str,
        messages: list[dict],
        session_id: str | None = None,
        model_id: str | None = None,
        token: str = "",
        options: dict | None = None,
    ):
        service = ChatService(db, self.llm, self.tool_registry, token=token,options=options)
        async for event in service.chat_stream(project_id, messages, session_id, model_id):
            yield event
