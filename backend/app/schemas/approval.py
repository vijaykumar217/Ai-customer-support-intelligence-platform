
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ApprovalRequestCreate(BaseModel):
    """Schema for creating an approval request."""

    action_id: int = Field(gt=0)


class ApprovalDecision(BaseModel):
    """Schema for approving or rejecting an action."""

    review_comment: str | None = None


class ApprovalRequestResponse(BaseModel):
    """Schema for returning approval request information."""

    id: int
    action_id: int
    status: Literal["pending", "approved", "rejected"]
    reviewer: str | None
    review_comment: str | None
    requested_at: datetime
    reviewed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ApprovalExecutionResponse(BaseModel):
    """Response containing approval and execution outcomes."""

    approval: ApprovalRequestResponse
    execution_status: Literal["executed", "failed"]
    execution_error: str | None = None
