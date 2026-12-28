from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.api.auth_dependencies import get_current_user
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models import Customer, SupportTicket


@pytest.fixture
def customer_ticket_client(db_session):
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

    customer_user = SimpleNamespace(
        id=1001,
        role="customer",
        customer_id=customer_a.id,
        full_name="Customer A",
        is_active=True,
    )

    def override_get_db():
        yield db_session

    previous_db_override = app.dependency_overrides.get(get_db)
    previous_auth_override = app.dependency_overrides.get(
        get_current_user
    )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: customer_user

    try:
        with TestClient(app) as client:
            yield client, customer_a, customer_b, ticket_a, ticket_b
    finally:
        if previous_db_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_db_override

        if previous_auth_override is None:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = previous_auth_override


def test_customer_can_access_own_ticket(customer_ticket_client):
    client, customer_a, _, ticket_a, _ = customer_ticket_client

    response = client.get(f"/api/v1/tickets/{ticket_a.id}")

    assert response.status_code == 200
    assert response.json()["customer_id"] == customer_a.id


def test_customer_cannot_access_another_customers_ticket(
    customer_ticket_client,
):
    client, _, _, _, ticket_b = customer_ticket_client

    response = client.get(f"/api/v1/tickets/{ticket_b.id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Resource not found."


def test_customer_ticket_list_contains_only_own_tickets(
    customer_ticket_client,
):
    client, customer_a, _, ticket_a, _ = customer_ticket_client

    response = client.get("/api/v1/tickets/")

    assert response.status_code == 200

    tickets = response.json()

    assert len(tickets) == 1
    assert tickets[0]["id"] == ticket_a.id
    assert tickets[0]["customer_id"] == customer_a.id


def test_customer_cannot_list_another_customers_tickets(
    customer_ticket_client,
):
    client, _, customer_b, _, _ = customer_ticket_client

    response = client.get(
        f"/api/v1/tickets/customer/{customer_b.id}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Resource not found."
