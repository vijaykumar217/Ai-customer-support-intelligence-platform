
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.api.auth_dependencies import require_roles
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.approval import (
    ApprovalDecision,
    ApprovalExecutionResponse,
    ApprovalRequestCreate,
    ApprovalRequestResponse,
)
from backend.app.services import approval_service


router = APIRouter(
    prefix="/approvals",
    tags=["Human Approvals"],
)

staff_user = require_roles("support_agent", "admin")


def handle_service_error(exc: ValueError) -> HTTPException:
    message = str(exc)

    error_status = (
        status.HTTP_404_NOT_FOUND
        if "not found" in message.lower()
        else status.HTTP_400_BAD_REQUEST
    )

    return HTTPException(
        status_code=error_status,
        detail=message,
    )


@router.post(
    "/",
    response_model=ApprovalRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_approval_request(
    request_data: ApprovalRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return approval_service.create_approval_request(
            db,
            request_data.action_id,
        )
    except ValueError as exc:
        raise handle_service_error(exc) from exc


@router.get(
    "/",
    response_model=list[ApprovalRequestResponse],
)
def get_approval_requests(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    return approval_service.get_approval_requests(
        db,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{approval_id}",
    response_model=ApprovalRequestResponse,
)
def get_approval_request(
    approval_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return approval_service.get_approval_request(
            db,
            approval_id,
        )
    except ValueError as exc:
        raise handle_service_error(exc) from exc


@router.post(
    "/{approval_id}/approve",
    response_model=ApprovalExecutionResponse,
)
def approve_request(
    approval_id: int,
    decision: ApprovalDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return approval_service.approve_request(
            db,
            approval_id,
            current_user.full_name,
            decision.review_comment,
        )
    except ValueError as exc:
        raise handle_service_error(exc) from exc


@router.post(
    "/{approval_id}/reject",
    response_model=ApprovalRequestResponse,
)
def reject_request(
    approval_id: int,
    decision: ApprovalDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return approval_service.reject_request(
            db,
            approval_id,
            current_user.full_name,
            decision.review_comment,
        )
    except ValueError as exc:
        raise handle_service_error(exc) from exc
