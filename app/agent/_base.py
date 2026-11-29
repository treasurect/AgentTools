from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession


class BaseAgent(ABC):

    @abstractmethod
    async def chat(self, db: AsyncSession, message: str, conversation_id: int | None = None, model_id: str | None = None) -> dict:
        pass

    @abstractmethod
    async def chat_stream(self, db: AsyncSession, message: str, conversation_id: int | None = None, model_id: str | None = None):
        pass
