
from unittest.mock import MagicMock, patch

import pytest

from backend.app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate,
)
from backend.app.services import conversation_service


@patch("backend.app.services.conversation_service.ticket_repository")
@patch("backend.app.services.conversation_service.conversation_repository")
def test_create_conversation_rejects_nonexistent_ticket(
    mock_conversation_repository,
    mock_ticket_repository,
):
    db = MagicMock()
    mock_ticket_repository.get_ticket_by_id.return_value = None

    conversation_data = ConversationCreate(ticket_id=999)

    with pytest.raises(ValueError, match="Ticket not found"):
        conversation_service.create_conversation(db, conversation_data)

    mock_conversation_repository.create_conversation.assert_not_called()


def test_get_conversation_rejects_invalid_id():
    db = MagicMock()

    with pytest.raises(ValueError, match="greater than zero"):
        conversation_service.get_conversation(db, 0)


@patch("backend.app.services.conversation_service.conversation_repository")
def test_get_conversation_not_found(mock_repository):
    db = MagicMock()
    mock_repository.get_conversation_by_id.return_value = None

    with pytest.raises(ValueError, match="Conversation not found"):
        conversation_service.get_conversation(db, 999)


def test_get_conversations_by_ticket_rejects_invalid_id():
    db = MagicMock()

    with pytest.raises(ValueError, match="greater than zero"):
        conversation_service.get_conversations_by_ticket(db, 0)


@patch("backend.app.services.conversation_service.ticket_repository")
def test_get_conversations_by_ticket_rejects_nonexistent_ticket(
    mock_ticket_repository,
):
    db = MagicMock()
    mock_ticket_repository.get_ticket_by_id.return_value = None

    with pytest.raises(ValueError, match="Ticket not found"):
        conversation_service.get_conversations_by_ticket(db, 999)


@patch("backend.app.services.conversation_service.conversation_repository")
def test_update_conversation_not_found(mock_repository):
    db = MagicMock()
    mock_repository.get_conversation_by_id.return_value = None

    conversation_data = ConversationUpdate(status="closed")

    with pytest.raises(ValueError, match="Conversation not found"):
        conversation_service.update_conversation(
            db,
            999,
            conversation_data,
        )

    mock_repository.update_conversation.assert_not_called()
