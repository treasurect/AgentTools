from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class SessionCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    model_id: str | None = Field(default=None, max_length=128)
    metadata: dict | None = None


class SessionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    model_id: str | None = Field(default=None, max_length=128)
    status: str | None = Field(default=None, pattern="^(active|archived)$")
    metadata: dict | None = None


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    title: str
    summary: str | None
    summary_upto_turn_id: str | None
    model_id: str | None
    status: str
    metadata: dict | None = Field(
        default=None,
        validation_alias=AliasChoices("extra_metadata", "metadata"),
        serialization_alias="metadata",
    )
    created_at: datetime
    updated_at: datetime
    last_active_at: datetime | None
    deleted_at: datetime | None
