
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class MessageCreate(BaseModel):
    conversation_id: int = Field(gt=0)
    sender_type: Literal["customer", "agent", "system"]
    content: str = Field(min_length=1)
    message_metadata: dict[str, Any] = Field(default_factory=dict)


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender_type: str
    content: str
    message_metadata: dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
