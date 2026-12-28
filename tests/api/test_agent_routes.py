
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app.api.authorization import ensure_conversation_access
from backend.app.api.auth_dependencies import get_current_user
from backend.app.database.session import get_db
from backend.app.main import app


@pytest.fixture
def agent_client(monkeypatch):
    agent = MagicMock()
    agent.process_message = AsyncMock()

    db = MagicMock()
    user = SimpleNamespace(
        id=1,
        role="support_agent",
        full_name="Test Support Agent",
        customer_id=None,
    )

    access_check = MagicMock()

    monkeypatch.setattr(
        app.state,
        "customer_support_agent",
        agent,
        raising=False,
    )

    monkeypatch.setattr(
        "backend.app.api.agent_routes.ensure_conversation_access",
        access_check,
    )

    def override_get_db():
        yield db

    previous_db_override = app.dependency_overrides.get(get_db)
    previous_auth_override = app.dependency_overrides.get(
        get_current_user
    )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: user

    client = TestClient(app)

    yield client, agent, db, user, access_check

    if previous_db_override is None:
        app.dependency_overrides.pop(get_db, None)
    else:
        app.dependency_overrides[get_db] = previous_db_override

    if previous_auth_override is None:
        app.dependency_overrides.pop(get_current_user, None)
    else:
        app.dependency_overrides[get_current_user] = previous_auth_override


def test_agent_endpoint_success(agent_client):
    client, agent, db, user, access_check = agent_client

    customer_message = SimpleNamespace(
        id=1,
        conversation_id=10,
        sender_type="customer",
        content="I cannot access my account.",
        message_metadata={},
        created_at="2026-12-24T10:00:00",
    )

    agent_message = SimpleNamespace(
        id=2,
        conversation_id=10,
        sender_type="agent",
        content="I can help you with that.",
        message_metadata={},
        created_at="2026-12-24T10:00:01",
    )

    agent.process_message.return_value = {
        "conversation_id": 10,
        "customer_message": customer_message,
        "agent_message": agent_message,
        "answer": "I can help you with that.",
        "has_context": True,
        "sources": [],
        "resolution_action": None,
        "approval_request": None,
        "tools_used": [],
    }

    response = client.post(
        "/api/v1/agent/messages",
        json={
            "conversation_id": 10,
            "content": "I cannot access my account.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["conversation_id"] == 10
    assert data["answer"] == "I can help you with that."
    assert data["customer_message"]["sender_type"] == "customer"
    assert data["agent_message"]["sender_type"] == "agent"

    access_check.assert_called_once_with(db, user, 10)

    agent.process_message.assert_awaited_once_with(
        db=db,
        conversation_id=10,
        content="I cannot access my account.",
    )


def test_agent_endpoint_rejects_inaccessible_conversation(
    agent_client,
):
    client, agent, db, user, access_check = agent_client

    access_check.side_effect = HTTPException(
        status_code=404,
        detail="Resource not found.",
    )

    response = client.post(
        "/api/v1/agent/messages",
        json={
            "conversation_id": 999,
            "content": "Please help me.",
        },
    )

    assert response.status_code == 404
    agent.process_message.assert_not_called()


def test_agent_endpoint_handles_closed_conversation(agent_client):
    client, agent, db, user, access_check = agent_client

    agent.process_message.side_effect = ValueError(
        "Cannot process messages in a closed conversation."
    )

    response = client.post(
        "/api/v1/agent/messages",
        json={
            "conversation_id": 10,
            "content": "Please help me.",
        },
    )

    assert response.status_code == 400
    assert "closed conversation" in response.json()["detail"]
    agent.process_message.assert_awaited_once()


def test_agent_endpoint_rejects_invalid_request(agent_client):
    client, agent, db, user, access_check = agent_client

    response = client.post(
        "/api/v1/agent/messages",
        json={
            "conversation_id": 0,
            "content": "",
        },
    )

    assert response.status_code == 422
    access_check.assert_not_called()
    agent.process_message.assert_not_called()
