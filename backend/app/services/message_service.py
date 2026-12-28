
from sqlalchemy.orm import Session

from backend.app.repositories import (
    conversation_repository,
    message_repository,
)
from backend.app.schemas.message import MessageCreate


def create_message(
    db: Session,
    message_data: MessageCreate,
):
    conversation = conversation_repository.get_conversation_by_id(
        db,
        message_data.conversation_id,
    )

    if conversation is None:
        raise ValueError("Conversation not found.")

    if conversation.status != "active":
        raise ValueError("Cannot add messages to a closed conversation.")

    return message_repository.create_message(db, message_data)


def get_message(db: Session, message_id: int):
    if message_id < 1:
        raise ValueError("message_id must be greater than zero.")

    message = message_repository.get_message_by_id(db, message_id)

    if message is None:
        raise ValueError("Message not found.")

    return message


def get_messages_by_conversation(
    db: Session,
    conversation_id: int,
):
    if conversation_id < 1:
        raise ValueError("conversation_id must be greater than zero.")

    conversation = conversation_repository.get_conversation_by_id(
        db,
        conversation_id,
    )

    if conversation is None:
        raise ValueError("Conversation not found.")

    return message_repository.get_messages_by_conversation(
        db,
        conversation_id,
    )
