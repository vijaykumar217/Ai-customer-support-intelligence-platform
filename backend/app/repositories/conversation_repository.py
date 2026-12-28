
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.conversation import Conversation
from backend.app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate,
)


def create_conversation(
    db: Session,
    conversation_data: ConversationCreate,
) -> Conversation:
    conversation = Conversation(**conversation_data.model_dump())
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversation_by_id(
    db: Session,
    conversation_id: int,
) -> Conversation | None:
    return db.get(Conversation, conversation_id)


def get_conversations_by_ticket(
    db: Session,
    ticket_id: int,
) -> list[Conversation]:
    statement = (
        select(Conversation)
        .where(Conversation.ticket_id == ticket_id)
        .order_by(Conversation.id)
    )
    return list(db.scalars(statement).all())


def update_conversation(
    db: Session,
    conversation: Conversation,
    conversation_data: ConversationUpdate,
) -> Conversation:
    update_data = conversation_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(conversation, field, value)

    db.commit()
    db.refresh(conversation)
    return conversation
