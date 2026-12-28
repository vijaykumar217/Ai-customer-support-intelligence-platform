
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.api.auth_dependencies import get_current_user
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models import Customer, SupportTicket
from backend.app.models.conversation import Conversation
from backend.app.models.message import Message


@pytest.fixture
def conversation_message_client(db_session):
    customer_a = Customer(
        name="Customer A",
        email=f"customer-a-{uuid4().hex}@example.com",
    )
    customer_b = Customer(
        name="Customer B",
        email=f"customer-b-{uuid4().hex}@example.com",
    )

    db_session.add_all([customer_a, customer_b])
    db_session.flush()

    ticket_a = SupportTicket(
        customer_id=customer_a.id,
        subject="Customer A ticket",
        description="Issue belonging to customer A.",
        status="open",
        priority="medium",
    )
    ticket_b = SupportTicket(
        customer_id=customer_b.id,
        subject="Customer B ticket",
        description="Issue belonging to customer B.",
        status="open",
        priority="high",
    )

    db_session.add_all([ticket_a, ticket_b])
    db_session.flush()

    conversation_a = Conversation(
        ticket_id=ticket_a.id,
        channel="web",
        status="active",
    )
    conversation_b = Conversation(
        ticket_id=ticket_b.id,
        channel="web",
        status="active",
    )

    db_session.add_all([conversation_a, conversation_b])
    db_session.flush()

    message_a = Message(
        conversation_id=conversation_a.id,
        sender_type="customer",
        content="Customer A message",
        message_metadata={},
    )
    message_b = Message(
        conversation_id=conversation_b.id,
        sender_type="customer",
        content="Customer B message",
        message_metadata={},
    )

    db_session.add_all([message_a, message_b])
    db_session.flush()

    customer_user = SimpleNamespace(
        id=1001,
        role="customer",
        customer_id=customer_a.id,
        full_name="Customer A",
        is_active=True,
    )

    def override_get_db():
        yield db_session

    previous_db = app.dependency_overrides.get(get_db)
    previous_auth = app.dependency_overrides.get(get_current_user)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: customer_user

    try:
        with TestClient(app) as client:
            yield (
                client,
                customer_a,
                ticket_a,
                ticket_b,
                conversation_a,
                conversation_b,
                message_a,
                message_b,
            )
    finally:
        if previous_db is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_db

        if previous_auth is None:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = previous_auth


def test_customer_can_view_own_conversation(
    conversation_message_client,
):
    client, _, _, _, conversation_a, _, _, _ = (
        conversation_message_client
    )

    response = client.get(
        f"/api/v1/conversations/{conversation_a.id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == conversation_a.id


def test_customer_cannot_create_conversation_for_another_ticket(
    conversation_message_client,
):
    client, _, _, ticket_b, _, _, _, _ = (
        conversation_message_client
    )

    response = client.post(
        "/api/v1/conversations/",
        json={"ticket_id": ticket_b.id, "channel": "web"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Resource not found."


def test_customer_cannot_view_another_customers_conversation(
    conversation_message_client,
):
    client, _, _, _, _, conversation_b, _, _ = (
        conversation_message_client
    )

    response = client.get(
        f"/api/v1/conversations/{conversation_b.id}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Resource not found."


def test_customer_cannot_update_conversation(
    conversation_message_client,
):
    client, _, _, _, conversation_a, _, _, _ = (
        conversation_message_client
    )

    response = client.patch(
        f"/api/v1/conversations/{conversation_a.id}",
        json={"status": "closed"},
    )

    assert response.status_code == 403


def test_customer_cannot_send_agent_message(
    conversation_message_client,
):
    client, _, _, _, conversation_a, _, _, _ = (
        conversation_message_client
    )

    response = client.post(
        "/api/v1/messages/",
        json={
            "conversation_id": conversation_a.id,
            "sender_type": "agent",
            "content": "Unauthorized agent message",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Customers can only send customer messages."
    )


def test_customer_cannot_send_system_message(
    conversation_message_client,
):
    client, _, _, _, conversation_a, _, _, _ = (
        conversation_message_client
    )

    response = client.post(
        "/api/v1/messages/",
        json={
            "conversation_id": conversation_a.id,
            "sender_type": "system",
            "content": "Unauthorized system message",
        },
    )

    assert response.status_code == 403


def test_customer_cannot_view_another_customers_messages(
    conversation_message_client,
):
    client, _, _, _, _, conversation_b, _, _ = (
        conversation_message_client
    )

    response = client.get(
        f"/api/v1/messages/conversation/{conversation_b.id}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Resource not found."


def test_staff_cannot_send_customer_message(
    conversation_message_client,
):
    client, _, _, _, conversation_a, _, _, _ = (
        conversation_message_client
    )

    staff_user = SimpleNamespace(
        id=2001,
        role="support_agent",
        customer_id=None,
        full_name="Test Support Agent",
        is_active=True,
    )

    app.dependency_overrides[get_current_user] = lambda: staff_user

    response = client.post(
        "/api/v1/messages/",
        json={
            "conversation_id": conversation_a.id,
            "sender_type": "customer",
            "content": "Unauthorized customer message",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Staff can only send agent messages through this endpoint."
    )


def test_staff_cannot_send_system_message(
    conversation_message_client,
):
    client, _, _, _, conversation_a, _, _, _ = (
        conversation_message_client
    )

    staff_user = SimpleNamespace(
        id=2001,
        role="support_agent",
        customer_id=None,
        full_name="Test Support Agent",
        is_active=True,
    )

    app.dependency_overrides[get_current_user] = lambda: staff_user

    response = client.post(
        "/api/v1/messages/",
        json={
            "conversation_id": conversation_a.id,
            "sender_type": "system",
            "content": "Unauthorized system message",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Staff can only send agent messages through this endpoint."
    )
