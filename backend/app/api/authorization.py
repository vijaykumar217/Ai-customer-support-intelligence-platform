
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.user import User
from backend.app.models.support_ticket import SupportTicket
from backend.app.models.conversation import Conversation
from backend.app.models.message import Message
from backend.app.models.resolution_action import ResolutionAction


def _not_found():
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Resource not found.",
    )


def ensure_ticket_access(
    db: Session,
    user: User,
    ticket_id: int,
) -> SupportTicket:
    ticket = db.get(SupportTicket, ticket_id)

    if ticket is None:
        raise _not_found()

    if user.role == "customer":
        if user.customer_id is None or ticket.customer_id != user.customer_id:
            raise _not_found()

    return ticket


def ensure_conversation_access(
    db: Session,
    user: User,
    conversation_id: int,
) -> Conversation:
    conversation = db.get(Conversation, conversation_id)

    if conversation is None:
        raise _not_found()

    ensure_ticket_access(db, user, conversation.ticket_id)

    return conversation


def ensure_message_access(
    db: Session,
    user: User,
    message_id: int,
) -> Message:
    message = db.get(Message, message_id)

    if message is None:
        raise _not_found()

    ensure_conversation_access(db, user, message.conversation_id)

    return message


def ensure_resolution_action_access(
    db: Session,
    user: User,
    action_id: int,
) -> ResolutionAction:
    action = db.get(ResolutionAction, action_id)

    if action is None:
        raise _not_found()

    ensure_ticket_access(db, user, action.ticket_id)

    return action
