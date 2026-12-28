
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend.app.services import resolution_service


def make_action(
    status="approved",
    action_type="update_ticket",
    input_data=None,
):
    return SimpleNamespace(
        id=1,
        ticket_id=10,
        status=status,
        action_type=action_type,
        input_data=(
            {"status": "resolved"}
            if input_data is None
            else input_data
        ),
        result_data=None,
        executed_at=None,
    )


def make_ticket():
    return SimpleNamespace(
        id=10,
        status="open",
        priority="medium",
        subject="Test ticket",
        description="Test description",
        category="general",
    )


def mock_get_action(monkeypatch, action):
    monkeypatch.setattr(
        resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )


def test_execute_resolution_action_success(monkeypatch):
    db = MagicMock()
    action = make_action()
    ticket = make_ticket()

    mock_get_action(monkeypatch, action)

    monkeypatch.setattr(
        resolution_service.ticket_repository,
        "get_ticket_for_update",
        lambda db, ticket_id: ticket,
    )

    result = resolution_service.execute_resolution_action(db, 1)

    assert result is action
    assert ticket.status == "resolved"
    assert action.status == "executed"
    assert action.result_data["success"] is True
    assert action.result_data["operation"] == "update_ticket"
    assert action.result_data["updated_fields"] == ["status"]
    assert action.executed_at is not None

    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(action)


def test_execute_resolution_action_rejects_unapproved_action(
    monkeypatch,
):
    db = MagicMock()
    action = make_action(status="proposed")

    mock_get_action(monkeypatch, action)

    with pytest.raises(
        ValueError,
        match="Only approved resolution actions",
    ):
        resolution_service.execute_resolution_action(db, 1)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_execute_resolution_action_rejects_unsupported_type(
    monkeypatch,
):
    db = MagicMock()
    action = make_action(action_type="send_email")

    mock_get_action(monkeypatch, action)

    with pytest.raises(
        ValueError,
        match="Unsupported resolution action type",
    ):
        resolution_service.execute_resolution_action(db, 1)

    assert action.status == "failed"
    assert action.result_data["success"] is False
    db.rollback.assert_called_once()
    db.commit.assert_called_once()


def test_execute_resolution_action_rejects_empty_update_data(
    monkeypatch,
):
    db = MagicMock()
    action = make_action(input_data={})
    ticket = make_ticket()

    mock_get_action(monkeypatch, action)

    monkeypatch.setattr(
        resolution_service.ticket_repository,
        "get_ticket_for_update",
        lambda db, ticket_id: ticket,
    )

    with pytest.raises(
        ValueError,
        match="Ticket update data cannot be empty",
    ):
        resolution_service.execute_resolution_action(db, 1)

    assert ticket.status == "open"
    assert action.status == "failed"
    assert action.result_data["success"] is False

    db.rollback.assert_called_once()
    db.commit.assert_called_once()


def test_execute_resolution_action_rejects_missing_action(
    monkeypatch,
):
    db = MagicMock()

    def raise_missing_action(db, action_id):
        raise ValueError("Resolution action not found.")

    monkeypatch.setattr(
        resolution_service,
        "get_resolution_action_for_update",
        raise_missing_action,
    )

    with pytest.raises(
        ValueError,
        match="Resolution action not found",
    ):
        resolution_service.execute_resolution_action(db, 999999)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_execute_resolution_action_rejects_missing_ticket(
    monkeypatch,
):
    db = MagicMock()
    action = make_action()

    mock_get_action(monkeypatch, action)

    monkeypatch.setattr(
        resolution_service.ticket_repository,
        "get_ticket_for_update",
        lambda db, ticket_id: None,
    )

    with pytest.raises(
        ValueError,
        match="Support ticket not found",
    ):
        resolution_service.execute_resolution_action(db, 1)

    assert action.status == "failed"
    assert action.result_data["success"] is False

    db.rollback.assert_called_once()
    db.commit.assert_called_once()


def test_execute_resolution_action_prevents_duplicate_execution(
    monkeypatch,
):
    db = MagicMock()
    action = make_action(status="executed")

    mock_get_action(monkeypatch, action)

    with pytest.raises(
        ValueError,
        match="Only approved resolution actions",
    ):
        resolution_service.execute_resolution_action(db, 1)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()


@pytest.mark.parametrize(
    "input_data",
    [
        {"status": "pending"},
        {"priority": "critical"},
        {"subject": ""},
        {"description": ""},
    ],
)
def test_execute_resolution_action_rejects_invalid_ticket_data(
    monkeypatch,
    input_data,
):
    db = MagicMock()
    action = make_action(input_data=input_data)
    ticket = make_ticket()

    mock_get_action(monkeypatch, action)

    monkeypatch.setattr(
        resolution_service.ticket_repository,
        "get_ticket_for_update",
        lambda db, ticket_id: ticket,
    )

    with pytest.raises(ValueError):
        resolution_service.execute_resolution_action(db, 1)

    assert ticket.status == "open"
    assert action.status == "failed"
    assert action.result_data["success"] is False
    assert action.result_data["error"]
    assert action.result_data["error_type"]

    db.rollback.assert_called_once()
    db.commit.assert_called_once()


def test_execute_resolution_action_rolls_back_on_commit_failure(
    monkeypatch,
):
    db = MagicMock()
    action = make_action()
    ticket = make_ticket()

    mock_get_action(monkeypatch, action)

    monkeypatch.setattr(
        resolution_service.ticket_repository,
        "get_ticket_for_update",
        lambda db, ticket_id: ticket,
    )

    def restore_action_after_rollback():
        action.status = "approved"
        action.result_data = None
        action.executed_at = None
        ticket.status = "open"

    db.rollback.side_effect = restore_action_after_rollback
    db.commit.side_effect = [
        RuntimeError("Database commit failed"),
        None,
    ]

    with pytest.raises(
        RuntimeError,
        match="Database commit failed",
    ):
        resolution_service.execute_resolution_action(db, 1)

    assert ticket.status == "open"
    assert action.status == "failed"
    assert action.result_data["success"] is False
    assert action.result_data["error"]
    assert action.result_data["error_type"]

    db.rollback.assert_called_once()
    assert db.commit.call_count == 2


def test_execute_resolution_action_records_validation_failure(
    monkeypatch,
):
    db = MagicMock()
    action = make_action(
        input_data={"status": "invalid_status"}
    )
    ticket = make_ticket()

    mock_get_action(monkeypatch, action)

    monkeypatch.setattr(
        resolution_service.ticket_repository,
        "get_ticket_for_update",
        lambda db, ticket_id: ticket,
    )

    with pytest.raises(ValueError):
        resolution_service.execute_resolution_action(db, 1)

    assert ticket.status == "open"
    assert action.status == "failed"
    assert action.result_data["success"] is False
    assert action.result_data["error"]
    assert action.result_data["error_type"]

    db.rollback.assert_called_once()
    db.commit.assert_called_once()
