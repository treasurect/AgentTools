from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.token_manager import TokenManager
from app.tools.tool_registry import ToolRegistry

from app.agent.base import BaseAgent
from app.services.chat_service import ChatService


class Agent(BaseAgent):
    def __init__(self, llm, tool_registry: ToolRegistry):
        self.llm = llm
        self.tool_registry = tool_registry
        self.chat_service = ChatService(llm, tool_registry)

    async def run(self, message: str) -> str:
        async with AsyncSessionLocal() as db:
            result = await self.chat(db, TokenManager.get_user_id(), message)
            return result["content"]

    async def chat(self, db: AsyncSession, user_id: int, message: str, conversation_id: int | None = None, model_id: str | None = None):
        return await self.chat_service.chat(db, user_id, message, conversation_id, model_id)

    async def chat_stream(self, db: AsyncSession, user_id: int, message: str, conversation_id: int | None = None, model_id: str | None = None):
        async for event in self.chat_service.chat_stream(db, user_id, message, conversation_id, model_id):
            yield event
