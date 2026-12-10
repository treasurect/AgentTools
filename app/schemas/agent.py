from pydantic import BaseModel, Field


class AgentChatRequest(BaseModel):
    project_id: str = Field(min_length=1, max_length=36)
    session_id: str | None = Field(default=None, max_length=36)
    message: str = Field(min_length=1)
    model_id: str | None = Field(default=None, max_length=128)


class AgentChatResponse(BaseModel):
    project_id: str
    session_id: str
    turn_id: str
    content: str
