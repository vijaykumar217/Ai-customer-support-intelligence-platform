
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.auth_dependencies import (
    get_current_user,
)
from backend.app.api.authorization import (
    ensure_conversation_access,
    ensure_message_access,
)
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.message import (
    MessageCreate,
    MessageResponse,
)
from backend.app.services import message_service


router = APIRouter(
    prefix="/messages",
    tags=["Messages"],
)


@router.post(
    "/",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_message(
    message_data: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_conversation_access(
        db,
        current_user,
        message_data.conversation_id,
    )

    if current_user.role == "customer":
        if message_data.sender_type != "customer":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers can only send customer messages.",
            )
    else:
        if message_data.sender_type != "agent":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Staff can only send agent messages through this endpoint.",
            )

    return message_service.create_message(
        db,
        message_data,
    )


@router.get(
    "/conversation/{conversation_id}",
    response_model=list[MessageResponse],
)
def get_messages_by_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_conversation_access(
        db,
        current_user,
        conversation_id,
    )

    return message_service.get_messages_by_conversation(
        db,
        conversation_id,
    )


@router.get(
    "/{message_id}",
    response_model=MessageResponse,
)
def get_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_message_access(
        db,
        current_user,
        message_id,
    )

    return message_service.get_message(db, message_id)
