from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field


class TextMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["TEXT"]
    text: str = Field(min_length=1)


class ImageMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["IMAGE_URL"]
    imageUrl: str = Field(min_length=1)


AgentChatMessage = Annotated[
    Union[TextMessage, ImageMessage],
    Field(discriminator="type"),
]


class AgentChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1, max_length=36)
    session_id: str | None = Field(default=None, max_length=36)
    messages: list[AgentChatMessage] = Field(min_length=1)
    model_id: str | None = Field(default=None, max_length=128)
    options: dict | None


class AgentChatResponse(BaseModel):
    project_id: str
    session_id: str
    turn_id: str
    content: str
