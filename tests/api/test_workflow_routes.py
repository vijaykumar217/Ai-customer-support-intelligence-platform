
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.api.auth_dependencies import get_current_user


@pytest.fixture
def workflow_client(monkeypatch):
    workflow = MagicMock()
    workflow.process_resolution_request = AsyncMock()

    monkeypatch.setattr(
        app.state,
        "resolution_workflow",
        workflow,
        raising=False,
    )

    def override_get_db():
        yield MagicMock()

    previous_auth_override = app.dependency_overrides.get(
        get_current_user
    )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        role="support_agent",
        full_name="Test Support Agent",
    )

    client = TestClient(app)

    yield client, workflow

    app.dependency_overrides.pop(get_db, None)

    if previous_auth_override is None:
        app.dependency_overrides.pop(get_current_user, None)
    else:
        app.dependency_overrides[get_current_user] = previous_auth_override


def test_resolution_workflow_endpoint_success(workflow_client):
    client, workflow = workflow_client

    proposal = {
        "should_propose": True,
        "action_type": "update_ticket",
        "description": "Increase ticket priority.",
        "input_data": {"priority": "high"},
    }

    action = SimpleNamespace(
        id=10,
        ticket_id=1,
        action_type="update_ticket",
        description="Increase ticket priority.",
        status="pending_approval",
        input_data={"priority": "high"},
        result_data=None,
        retry_of_action_id=None,
        created_at="2026-12-22T10:00:00",
        executed_at=None,
    )

    approval = SimpleNamespace(
        id=20,
        action_id=10,
        status="pending",
        reviewer=None,
        review_comment=None,
        requested_at="2026-12-22T10:00:00",
        reviewed_at=None,
    )

    workflow.process_resolution_request.return_value = {
        "proposal": proposal,
        "resolution_action": action,
        "approval_request": approval,
    }

    response = client.post(
        "/api/v1/workflows/resolution",
        json={
            "ticket_id": 1,
            "customer_message": "This issue is urgent.",
        },
    )

    assert response.status_code == 201
    assert response.json()["proposal"]["should_propose"] is True
    assert response.json()["resolution_action"]["id"] == 10
    assert response.json()["approval_request"]["id"] == 20


def test_resolution_workflow_endpoint_no_proposal(workflow_client):
    client, workflow = workflow_client

    workflow.process_resolution_request.return_value = {
        "proposal": {
            "should_propose": False,
            "action_type": None,
            "description": "",
            "input_data": {},
        },
        "resolution_action": None,
        "approval_request": None,
    }

    response = client.post(
        "/api/v1/workflows/resolution",
        json={
            "ticket_id": 1,
            "customer_message": "I have a general question.",
        },
    )

    assert response.status_code == 201
    assert response.json()["resolution_action"] is None
    assert response.json()["approval_request"] is None


def test_resolution_workflow_endpoint_rejects_invalid_ticket_id(
    workflow_client,
):
    client, workflow = workflow_client

    response = client.post(
        "/api/v1/workflows/resolution",
        json={
            "ticket_id": 0,
            "customer_message": "Please help.",
        },
    )

    assert response.status_code == 422
    workflow.process_resolution_request.assert_not_called()
