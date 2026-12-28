
from unittest.mock import MagicMock, patch

import pytest

from backend.app.schemas.message import MessageCreate
from backend.app.services import message_service


@patch("backend.app.services.message_service.conversation_repository")
@patch("backend.app.services.message_service.message_repository")
def test_create_message_rejects_nonexistent_conversation(
    mock_message_repository,
    mock_conversation_repository,
):
    db = MagicMock()
    mock_conversation_repository.get_conversation_by_id.return_value = None

    message_data = MessageCreate(
        conversation_id=999,
        sender_type="customer",
        content="Hello",
    )

    with pytest.raises(ValueError, match="Conversation not found"):
        message_service.create_message(db, message_data)

    mock_message_repository.create_message.assert_not_called()


@patch("backend.app.services.message_service.conversation_repository")
@patch("backend.app.services.message_service.message_repository")
def test_create_message_rejects_closed_conversation(
    mock_message_repository,
    mock_conversation_repository,
):
    db = MagicMock()
    conversation = MagicMock()
    conversation.status = "closed"

    mock_conversation_repository.get_conversation_by_id.return_value = (
        conversation
    )

    message_data = MessageCreate(
        conversation_id=2,
        sender_type="customer",
        content="Hello",
    )

    with pytest.raises(ValueError, match="closed conversation"):
        message_service.create_message(db, message_data)

    mock_message_repository.create_message.assert_not_called()


def test_get_message_rejects_invalid_id():
    db = MagicMock()

    with pytest.raises(ValueError, match="greater than zero"):
        message_service.get_message(db, 0)


@patch("backend.app.services.message_service.message_repository")
def test_get_message_not_found(mock_repository):
    db = MagicMock()
    mock_repository.get_message_by_id.return_value = None

    with pytest.raises(ValueError, match="Message not found"):
        message_service.get_message(db, 999)


def test_get_messages_by_conversation_rejects_invalid_id():
    db = MagicMock()

    with pytest.raises(ValueError, match="greater than zero"):
        message_service.get_messages_by_conversation(db, 0)


@patch("backend.app.services.message_service.conversation_repository")
@patch("backend.app.services.message_service.message_repository")
def test_get_messages_by_conversation_rejects_nonexistent_conversation(
    mock_message_repository,
    mock_conversation_repository,
):
    db = MagicMock()
    mock_conversation_repository.get_conversation_by_id.return_value = None

    with pytest.raises(ValueError, match="Conversation not found"):
        message_service.get_messages_by_conversation(db, 999)

    mock_message_repository.get_messages_by_conversation.assert_not_called()
