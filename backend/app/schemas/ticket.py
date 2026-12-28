
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TicketCreate(BaseModel):
    """Schema for creating a support ticket."""

    customer_id: int = Field(gt=0)
    subject: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1)
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    category: str | None = Field(default=None, max_length=100)


class TicketUpdate(BaseModel):
    """Schema for partially updating a support ticket."""

    subject: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, min_length=1)
    status: Literal["open", "in_progress", "resolved", "closed"] | None = None
    priority: Literal["low", "medium", "high", "urgent"] | None = None
    category: str | None = Field(default=None, max_length=100)


class TicketResponse(BaseModel):
    """Schema for returning support ticket information."""

    id: int
    customer_id: int
    subject: str
    description: str
    status: str
    priority: str
    category: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
