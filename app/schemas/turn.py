from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TurnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    turn_index: int
    status: str
    model_id: str | None
    input_tokens: int
    output_tokens: int
    total_tokens: int
    important_info: dict | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
