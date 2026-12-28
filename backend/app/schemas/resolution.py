
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ResolutionActionCreate(BaseModel):
    """Schema for creating an AI-proposed resolution action."""

    ticket_id: int = Field(gt=0)
    action_type: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1)
    input_data: dict[str, Any] = Field(default_factory=dict)


class ResolutionActionResponse(BaseModel):
    """Schema for returning resolution action information."""

    id: int
    ticket_id: int
    action_type: str
    description: str
    status: Literal[
        "proposed",
        "pending_approval",
        "approved",
        "rejected",
        "executed",
        "failed",
    ]
    input_data: dict[str, Any]
    result_data: dict[str, Any] | None
    retry_of_action_id: int | None = None
    created_at: datetime
    executed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
