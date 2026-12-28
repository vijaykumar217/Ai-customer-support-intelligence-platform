
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.auth_dependencies import (
    get_current_user,
    require_roles,
)
from backend.app.api.authorization import ensure_ticket_access, ensure_conversation_access
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.conversation import (
    ConversationCreate,
    ConversationResponse,
    ConversationUpdate,
)
from backend.app.services import conversation_service


router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


staff_user = require_roles("support_agent", "admin")


@router.post(
    "/",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    conversation_data: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_ticket_access(
        db,
        current_user,
        conversation_data.ticket_id,
    )

    try:
        return conversation_service.create_conversation(
            db,
            conversation_data,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/ticket/{ticket_id}",
    response_model=list[ConversationResponse],
)
def get_conversations_by_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_ticket_access(db, current_user, ticket_id)

    try:
        return conversation_service.get_conversations_by_ticket(
            db,
            ticket_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse,
)
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_conversation_access(
        db,
        current_user,
        conversation_id,
    )

    try:
        return conversation_service.get_conversation(
            db,
            conversation_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse,
)
def update_conversation(
    conversation_id: int,
    conversation_data: ConversationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return conversation_service.update_conversation(
            db,
            conversation_id,
            conversation_data,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
