from datetime import datetime

from sqlalchemy import (BigInteger,DateTime,Integer,String,func)
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.db._database import Base


class AiConversation(Base):
    __tablename__ = "ai_conversation"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False, default="新对话")

    summary: Mapped[str | None] = mapped_column(MEDIUMTEXT, nullable=True)

    summary_upto_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    summary_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    summary_updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), )