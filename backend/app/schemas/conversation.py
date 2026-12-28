
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    ticket_id: int = Field(gt=0)
    channel: Literal["web", "email", "chat", "phone"] = "web"


class ConversationUpdate(BaseModel):
    status: Literal["active", "closed"]


class ConversationResponse(BaseModel):
    id: int
    ticket_id: int
    channel: str
    status: str
    started_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
