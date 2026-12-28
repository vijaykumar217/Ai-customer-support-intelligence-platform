
from sqlalchemy.orm import Session

from backend.app.repositories import (
    conversation_repository,
    ticket_repository,
)
from backend.app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate,
)


def create_conversation(
    db: Session,
    conversation_data: ConversationCreate,
):
    ticket = ticket_repository.get_ticket_by_id(
        db,
        conversation_data.ticket_id,
    )

    if ticket is None:
        raise ValueError("Ticket not found.")

    return conversation_repository.create_conversation(
        db,
        conversation_data,
    )


def get_conversation(db: Session, conversation_id: int):
    if conversation_id < 1:
        raise ValueError("conversation_id must be greater than zero.")

    conversation = conversation_repository.get_conversation_by_id(
        db,
        conversation_id,
    )

    if conversation is None:
        raise ValueError("Conversation not found.")

    return conversation


def get_conversations_by_ticket(db: Session, ticket_id: int):
    if ticket_id < 1:
        raise ValueError("ticket_id must be greater than zero.")

    ticket = ticket_repository.get_ticket_by_id(db, ticket_id)

    if ticket is None:
        raise ValueError("Ticket not found.")

    return conversation_repository.get_conversations_by_ticket(
        db,
        ticket_id,
    )


def update_conversation(
    db: Session,
    conversation_id: int,
    conversation_data: ConversationUpdate,
):
    conversation = get_conversation(db, conversation_id)

    return conversation_repository.update_conversation(
        db,
        conversation,
        conversation_data,
    )
