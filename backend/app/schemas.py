from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    title: str = "New conversation"


class ConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageCreate(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str = Field(min_length=1)


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnalysisCreate(BaseModel):
    conversation_id: int | None = None
    module: str
    input_type: str
    input_summary: str | None = None
    findings: list[Any] = Field(default_factory=list)
    evidence: list[Any] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    execution_metadata: dict[str, Any] = Field(default_factory=dict)


class AnalysisOut(BaseModel):
    id: int
    conversation_id: int | None
    module: str
    input_type: str
    input_summary: str | None
    status: str
    findings: list[Any]
    evidence: list[Any]
    limitations: list[str]
    result_text: str | None
    execution_metadata: dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
