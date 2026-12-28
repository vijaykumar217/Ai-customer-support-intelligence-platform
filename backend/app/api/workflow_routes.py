
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.auth_dependencies import require_roles
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.approval import ApprovalRequestResponse
from backend.app.schemas.resolution import ResolutionActionResponse
from backend.app.schemas.resolution_proposal import (
    ResolutionProposalResponse,
)


router = APIRouter(
    prefix="/workflows",
    tags=["Human-in-the-Loop Workflows"],
)

staff_user = require_roles("support_agent", "admin")


class ResolutionWorkflowRequest(BaseModel):
    ticket_id: int = Field(gt=0)
    customer_message: str = Field(min_length=1)


class ResolutionWorkflowResponse(BaseModel):
    proposal: ResolutionProposalResponse
    resolution_action: ResolutionActionResponse | None
    approval_request: ApprovalRequestResponse | None


@router.post(
    "/resolution",
    response_model=ResolutionWorkflowResponse,
    status_code=status.HTTP_201_CREATED,
)
async def process_resolution_request(
    request_data: ResolutionWorkflowRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    workflow = request.app.state.resolution_workflow

    try:
        return await workflow.process_resolution_request(
            db=db,
            ticket_id=request_data.ticket_id,
            customer_message=request_data.customer_message,
        )

    except ValueError as exc:
        message = str(exc)

        error_status = (
            status.HTTP_404_NOT_FOUND
            if "not found" in message.lower()
            else status.HTTP_400_BAD_REQUEST
        )

        raise HTTPException(
            status_code=error_status,
            detail=message,
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to generate the resolution proposal.",
        ) from exc
