from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession


class BaseAgent(ABC):

    @abstractmethod
    async def chat(
        self,
        db: AsyncSession,
        project_id: str,
        messages: list[dict],
        session_id: str | None = None,
        model_id: str | None = None,
        token: str = "",
    ) -> dict:
        pass

    @abstractmethod
    async def chat_stream(
        self,
        db: AsyncSession,
        project_id: str,
        messages: list[dict],
        session_id: str | None = None,
        model_id: str | None = None,
        token: str = "",
    ):
        pass
