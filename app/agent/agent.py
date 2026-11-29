from sqlalchemy.ext.asyncio import AsyncSession

from pythoncore.core.token_manager import TokenManager
from app.tools.tool_registry import ToolRegistry
from app.agent._base import BaseAgent
from app.agent.ai_chat_model import AiChatModel


class Agent(BaseAgent):
    def __init__(self, llm, tool_registry: ToolRegistry):
        self.llm = llm
        self.tool_registry = tool_registry
        self.chat_model = AiChatModel(llm, tool_registry)

    async def chat(self, db: AsyncSession, message: str, conversation_id: int | None = None,
                   model_id: str | None = None):
        uid = TokenManager.get_user_id()
        return await self.chat_model.chat(db, uid, message, conversation_id, model_id)

    async def chat_stream(self, db: AsyncSession, message: str, conversation_id: int | None = None,
                          model_id: str | None = None):
        uid = TokenManager.get_user_id()
        async for event in self.chat_model.chat_stream(db, uid, message, conversation_id, model_id):
            yield event
