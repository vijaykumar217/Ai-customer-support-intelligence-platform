
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend.app.services import resolution_service


def make_action(status="failed"):
    return SimpleNamespace(
        id=10,
        ticket_id=5,
        action_type="update_ticket",
        description="Update ticket priority",
        input_data={"priority": "high"},
        status=status,
    )


def test_create_retry_resolution_action_success(monkeypatch):
    db = MagicMock()
    failed_action = make_action()

    retry_action = SimpleNamespace(
        id=11,
        ticket_id=5,
        retry_of_action_id=10,
        status="proposed",
    )

    monkeypatch.setattr(
        resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: failed_action,
    )

    monkeypatch.setattr(
    resolution_service.resolution_repository,
    "get_retry_action_by_parent",
    lambda db, parent_action_id: None,
    )

    monkeypatch.setattr(
        resolution_service.resolution_repository,
        "get_retry_count",
        lambda db, original_action_id: 0,
    )

    def mock_create(db, action_data):
        assert action_data == {
            "ticket_id": 5,
            "action_type": "update_ticket",
            "description": "Update ticket priority",
            "input_data": {"priority": "high"},
            "retry_of_action_id": 10,
            "status": "proposed",
        }
        return retry_action

    monkeypatch.setattr(
        resolution_service.resolution_repository,
        "create_resolution_action",
        mock_create,
    )

    result = resolution_service.create_retry_resolution_action(
        db,
        10,
    )

    assert result is retry_action
    assert failed_action.status == "failed"


@pytest.mark.parametrize(
    "status",
    [
        "proposed",
        "pending_approval",
        "approved",
        "rejected",
        "executed",
    ],
)
def test_create_retry_rejects_non_failed_action(status, monkeypatch):
    db = MagicMock()
    action = make_action(status=status)

    monkeypatch.setattr(
        resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    with pytest.raises(
        ValueError,
        match="Only failed resolution actions can be retried",
    ):
        resolution_service.create_retry_resolution_action(
            db,
            10,
        )


def test_create_retry_rejects_missing_action(monkeypatch):
    db = MagicMock()

    def get_missing_action(db, action_id):
        raise ValueError("Resolution action not found.")

    monkeypatch.setattr(
        resolution_service,
        "get_resolution_action_for_update",
        get_missing_action,
    )

    with pytest.raises(
        ValueError,
        match="Resolution action not found",
    ):
        resolution_service.create_retry_resolution_action(
            db,
            999,
        )

def test_create_retry_rejects_when_max_retries_reached(monkeypatch):
    db = MagicMock()
    failed_action = make_action()

    monkeypatch.setattr(
        resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: failed_action,
    )

    monkeypatch.setattr(
    resolution_service.resolution_repository,
    "get_retry_action_by_parent",
    lambda db, parent_action_id: None,
    )

    monkeypatch.setattr(
        resolution_service.resolution_repository,
        "get_retry_count",
        lambda db, original_action_id: 3,
    )

    with pytest.raises(
        ValueError,
        match="Maximum of 3 retries allowed",
    ):
        resolution_service.create_retry_resolution_action(
            db,
            10,
        )


def test_execute_resolution_action_marks_unsupported_action_failed(
    monkeypatch,
):
    db = MagicMock()
    action = make_action(status="approved")
    action.action_type = "unsupported_action"

    monkeypatch.setattr(
        resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    with pytest.raises(
        ValueError,
        match="Unsupported resolution action type",
    ):
        resolution_service.execute_resolution_action(db, 10)

    assert action.status == "failed"
    assert action.result_data["success"] is False
    assert action.result_data["error_type"] == "ValueError"
    assert action.executed_at is not None

    db.rollback.assert_called_once()
    db.commit.assert_called_once()


def test_execute_resolution_action_marks_missing_ticket_failed(
    monkeypatch,
):
    db = MagicMock()
    action = make_action(status="approved")

    monkeypatch.setattr(
        resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    monkeypatch.setattr(
        resolution_service.ticket_repository,
        "get_ticket_for_update",
        lambda db, ticket_id: None,
    )

    with pytest.raises(
        ValueError,
        match="Support ticket not found",
    ):
        resolution_service.execute_resolution_action(db, 10)

    assert action.status == "failed"
    assert action.result_data["success"] is False
    assert action.executed_at is not None

    db.rollback.assert_called_once()
    db.commit.assert_called_once()
