
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.api.auth_dependencies import require_roles
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.resolution import (
    ResolutionActionCreate,
    ResolutionActionResponse,
)
from backend.app.services import resolution_service


router = APIRouter(
    prefix="/resolutions",
    tags=["Resolution Actions"],
)

staff_user = require_roles("support_agent", "admin")


@router.post(
    "/",
    response_model=ResolutionActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_resolution_action(
    action_data: ResolutionActionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return resolution_service.create_resolution_action(
            db=db,
            ticket_id=action_data.ticket_id,
            action_type=action_data.action_type,
            description=action_data.description,
            input_data=action_data.input_data,
        )
    except ValueError as exc:
        error_status = (
            status.HTTP_404_NOT_FOUND
            if "not found" in str(exc).lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(
            status_code=error_status,
            detail=str(exc),
        ) from exc


@router.get(
    "/",
    response_model=list[ResolutionActionResponse],
)
def get_resolution_actions(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    return resolution_service.get_resolution_actions(
        db,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/ticket/{ticket_id}",
    response_model=list[ResolutionActionResponse],
)
def get_resolution_actions_by_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return resolution_service.get_resolution_actions_by_ticket(
            db,
            ticket_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/{action_id}/execute",
    response_model=ResolutionActionResponse,
)
def execute_resolution_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return resolution_service.execute_resolution_action(
            db,
            action_id,
        )
    except ValueError as exc:
        error_status = (
            status.HTTP_404_NOT_FOUND
            if "not found" in str(exc).lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(
            status_code=error_status,
            detail=str(exc),
        ) from exc


@router.post(
    "/{action_id}/retry",
    response_model=ResolutionActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def retry_resolution_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return resolution_service.create_retry_resolution_action(
            db,
            action_id,
        )
    except ValueError as exc:
        error_status = (
            status.HTTP_404_NOT_FOUND
            if "not found" in str(exc).lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(
            status_code=error_status,
            detail=str(exc),
        ) from exc


@router.get(
    "/{action_id}",
    response_model=ResolutionActionResponse,
)
def get_resolution_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return resolution_service.get_resolution_action(
            db,
            action_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
