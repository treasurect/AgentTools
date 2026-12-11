from sqlalchemy.ext.asyncio import AsyncSession

from pythoncore.exceptions import NotFoundError
from app.repositories.message_repository import MessageRepository
from app.repositories.session_repository import SessionRepository
from app.repositories.turn_repository import TurnRepository


class MessageService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.session_repo = SessionRepository(db)
        self.turn_repo = TurnRepository(db)
        self.message_repo = MessageRepository(db)

    async def list_turns(self, session_id: str, limit: int = 20, offset: int = 0):
        session = await self.session_repo.get_by_id(session_id)
        if session is None:
            raise NotFoundError("会话不存在")
        return await self.turn_repo.get_by_session(session_id, limit=limit, offset=offset)

    async def list_messages_by_session(self, session_id: str, limit: int = 200, offset: int = 0):
        session = await self.session_repo.get_by_id(session_id)
        if session is None:
            raise NotFoundError("会话不存在")
        return await self.message_repo.get_by_session(session_id, limit=limit, offset=offset)

    async def list_messages_by_turn(self, session_id: str, turn_id: str):
        session = await self.session_repo.get_by_id(session_id)
        if session is None:
            raise NotFoundError("会话不存在")
        turn = await self.turn_repo.get_by_id(turn_id)
        if turn is None or turn.session_id != session_id:
            raise NotFoundError("Turn 不存在")
        return await self.message_repo.get_by_turn(turn_id)
