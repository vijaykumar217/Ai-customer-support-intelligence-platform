
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend.app.services import approval_service


def make_action(status="proposed"):
    return SimpleNamespace(
        id=1,
        status=status,
    )


def make_approval(status="pending"):
    return SimpleNamespace(
        id=1,
        action_id=1,
        status=status,
        reviewer=None,
        review_comment=None,
        reviewed_at=None,
    )


def mock_update_approval(db, approval, update_data):
    for field, value in update_data.items():
        setattr(approval, field, value)

    return approval


def test_create_approval_request_success(monkeypatch):
    db = MagicMock()
    action = make_action()
    approval = make_approval()

    monkeypatch.setattr(
        approval_service.resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    monkeypatch.setattr(
        approval_service.approval_repository,
        "get_approval_requests_by_action",
        lambda db, action_id: [],
    )

    monkeypatch.setattr(
        approval_service.approval_repository,
        "create_approval_request",
        lambda db, action_id: approval,
    )

    result = approval_service.create_approval_request(db, 1)

    assert result is approval
    assert action.status == "pending_approval"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(approval)


def test_create_approval_request_rejects_non_proposed_action(
    monkeypatch,
):
    db = MagicMock()
    action = make_action(status="approved")

    monkeypatch.setattr(
        approval_service.resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    with pytest.raises(ValueError, match="Only proposed actions"):
        approval_service.create_approval_request(db, 1)

    db.rollback.assert_called_once()


def test_create_approval_request_rejects_duplicate_pending_request(
    monkeypatch,
):
    db = MagicMock()
    action = make_action()
    existing_approval = make_approval()

    monkeypatch.setattr(
        approval_service.resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    monkeypatch.setattr(
        approval_service.approval_repository,
        "get_approval_requests_by_action",
        lambda db, action_id: [existing_approval],
    )

    with pytest.raises(ValueError, match="already pending"):
        approval_service.create_approval_request(db, 1)

    db.rollback.assert_called_once()


def test_approve_request_success(monkeypatch):
    db = MagicMock()
    approval = make_approval()
    action = make_action(status="pending_approval")

    execute_calls = []

    monkeypatch.setattr(
        approval_service,
        "get_approval_request_for_update",
        lambda db, approval_id: approval,
    )

    monkeypatch.setattr(
        approval_service.resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    monkeypatch.setattr(
        approval_service.resolution_service,
        "execute_resolution_action",
        lambda db, action_id: execute_calls.append(action_id),
    )

    monkeypatch.setattr(
        approval_service.approval_repository,
        "update_approval_request",
        mock_update_approval,
    )

    result = approval_service.approve_request(
        db,
        1,
        "Admin",
        "Verified and approved.",
    )

    assert result["approval"] is approval
    assert result["approval"].status == "approved"
    assert result["approval"].reviewer == "Admin"
    assert result["approval"].review_comment == "Verified and approved."
    assert result["approval"].reviewed_at is not None

    assert result["execution_status"] == "executed"
    assert result["execution_error"] is None

    assert action.status == "approved"
    assert execute_calls == [action.id]

    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(approval)


def test_reject_request_success(monkeypatch):
    db = MagicMock()
    approval = make_approval()
    action = make_action(status="pending_approval")

    monkeypatch.setattr(
        approval_service,
        "get_approval_request_for_update",
        lambda db, approval_id: approval,
    )

    monkeypatch.setattr(
        approval_service.resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    monkeypatch.setattr(
        approval_service.approval_repository,
        "update_approval_request",
        mock_update_approval,
    )

    result = approval_service.reject_request(
        db,
        1,
        "Admin",
        "Insufficient evidence.",
    )

    assert result.status == "rejected"
    assert result.reviewer == "Admin"
    assert result.review_comment == "Insufficient evidence."
    assert result.reviewed_at is not None
    assert action.status == "rejected"

    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(approval)


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_review_rejects_already_processed_request(decision):
    db = MagicMock()
    approval = make_approval(status="approved")

    if decision == "reject":
        approval.status = "rejected"

    with pytest.raises(ValueError, match="Only pending"):
        if decision == "approve":
            approval_service.approve_request(db, 1, "Admin")
        else:
            approval_service.reject_request(db, 1, "Admin")

    db.rollback.assert_called_once()


@pytest.mark.parametrize("reviewer", ["", "   "])
def test_approve_request_rejects_empty_reviewer(
    monkeypatch,
    reviewer,
):
    db = MagicMock()
    approval = make_approval()

    monkeypatch.setattr(
        approval_service,
        "get_approval_request_for_update",
        lambda db, approval_id: approval,
    )

    with pytest.raises(ValueError, match="Reviewer cannot be empty"):
        approval_service.approve_request(
            db,
            1,
            reviewer,
        )

    db.rollback.assert_called_once()


@pytest.mark.parametrize("reviewer", ["", "   "])
def test_reject_request_rejects_empty_reviewer(
    monkeypatch,
    reviewer,
):
    db = MagicMock()
    approval = make_approval()

    monkeypatch.setattr(
        approval_service,
        "get_approval_request_for_update",
        lambda db, approval_id: approval,
    )

    with pytest.raises(ValueError, match="Reviewer cannot be empty"):
        approval_service.reject_request(
            db,
            1,
            reviewer,
        )

    db.rollback.assert_called_once()


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_review_rejects_action_not_awaiting_approval(
    monkeypatch,
    decision,
):
    db = MagicMock()
    approval = make_approval(status="pending")
    action = make_action(status="proposed")

    monkeypatch.setattr(
        approval_service,
        "get_approval_request_for_update",
        lambda db, approval_id: approval,
    )

    monkeypatch.setattr(
        approval_service.resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    with pytest.raises(
        ValueError,
        match="resolution action is not awaiting approval",
    ):
        if decision == "approve":
            approval_service.approve_request(db, 1, "Admin")
        else:
            approval_service.reject_request(db, 1, "Admin")

    db.rollback.assert_called_once()


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_review_rejects_missing_approval_request(
    monkeypatch,
    decision,
):
    db = MagicMock()

    monkeypatch.setattr(
        approval_service.approval_repository,
        "get_approval_request_for_update",
        lambda db, approval_id: None,
    )

    with pytest.raises(
        ValueError,
        match="Approval request not found",
    ):
        if decision == "approve":
            approval_service.approve_request(db, 999999, "Admin")
        else:
            approval_service.reject_request(db, 999999, "Admin")

    db.rollback.assert_called_once()


def test_approve_request_preserves_approval_when_execution_fails(
    monkeypatch,
):
    db = MagicMock()
    approval = make_approval()
    action = make_action(status="pending_approval")

    def fail_execution(db, action_id):
        action.status = "failed"
        raise ValueError("Unsupported resolution action type")

    monkeypatch.setattr(
        approval_service,
        "get_approval_request_for_update",
        lambda db, approval_id: approval,
    )

    monkeypatch.setattr(
        approval_service.resolution_service,
        "get_resolution_action_for_update",
        lambda db, action_id: action,
    )

    monkeypatch.setattr(
        approval_service.resolution_service,
        "execute_resolution_action",
        fail_execution,
    )

    monkeypatch.setattr(
        approval_service.approval_repository,
        "update_approval_request",
        mock_update_approval,
    )

    result = approval_service.approve_request(
        db,
        1,
        "Admin",
        "Verified and approved.",
    )

    assert result["approval"] is approval
    assert result["approval"].status == "approved"
    assert result["approval"].reviewer == "Admin"

    assert result["execution_status"] == "failed"
    assert result["execution_error"] == (
        "Unsupported resolution action type"
    )

    assert action.status == "failed"

    db.commit.assert_called_once()
    db.rollback.assert_not_called()
    db.refresh.assert_called_once_with(approval)
