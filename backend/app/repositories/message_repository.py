
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.message import Message
from backend.app.schemas.message import MessageCreate


def create_message(
    db: Session,
    message_data: MessageCreate,
) -> Message:
    message = Message(**message_data.model_dump())
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def get_message_by_id(
    db: Session,
    message_id: int,
) -> Message | None:
    return db.get(Message, message_id)


def get_messages_by_conversation(
    db: Session,
    conversation_id: int,
) -> list[Message]:
    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at, Message.id)
    )

    return list(db.scalars(statement).all())
