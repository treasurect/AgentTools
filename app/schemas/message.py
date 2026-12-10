from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    turn_id: str
    session_id: str
    role: str
    content: dict
    message_type: str
    sequence: int
    status: str
    error_message: str | None
    created_at: datetime
    updated_at: datetime
