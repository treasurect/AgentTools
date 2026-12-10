from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Message(Base):
    __tablename__ = "message"
    __table_args__ = (
        UniqueConstraint("turn_id", "sequence", name="uk_message_turn_sequence"),
        ForeignKeyConstraint(
            ["turn_id", "session_id"],
            ["turn.id", "turn.session_id"],
            ondelete="RESTRICT",
            name="fk_message_turn_session",
        ),
        Index("idx_message_session_created", "session_id", "created_at"),
        Index("idx_message_turn_sequence", "turn_id", "sequence"),
        Index("idx_message_type", "message_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    turn_id: Mapped[str] = mapped_column(String(36), nullable=False)
    session_id: Mapped[str] = mapped_column(String(36), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[dict] = mapped_column(JSON, nullable=False)
    message_type: Mapped[str] = mapped_column(String(30), nullable=False, default="text")
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
