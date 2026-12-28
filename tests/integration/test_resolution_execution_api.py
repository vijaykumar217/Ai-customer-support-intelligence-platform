
from fastapi.testclient import TestClient

from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models import Customer, ResolutionAction, SupportTicket
from types import SimpleNamespace
import pytest
from backend.app.api.auth_dependencies import get_current_user

@pytest.fixture(autouse=True)
def authenticated_staff_user():
    previous = app.dependency_overrides.get(get_current_user)

    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        role="support_agent",
        full_name="Test Support Agent",
    )

    yield

    if previous is None:
        app.dependency_overrides.pop(get_current_user, None)
    else:
        app.dependency_overrides[get_current_user] = previous

def test_execution_endpoint_rejects_missing_action(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/resolutions/999999/execute"
            )

        assert response.status_code == 404
        assert response.json()["detail"] == (
            "Resolution action not found."
        )

    finally:
        app.dependency_overrides.clear()


def test_execute_approved_resolution_action_api(db_session):
    customer = Customer(
        name="Execution API Customer",
        email="execution.api@example.com",
    )

    ticket = SupportTicket(
        subject="Account access issue",
        description="Customer cannot access their account.",
        status="open",
        priority="medium",
        customer=customer,
    )

    action = ResolutionAction(
        action_type="update_ticket",
        description="Resolve the customer's ticket.",
        status="approved",
        input_data={"status": "resolved"},
        ticket=ticket,
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(action)

    action_id = action.id
    ticket_id = ticket.id

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/resolutions/{action_id}/execute"
            )

        assert response.status_code == 200

        response_data = response.json()

        assert response_data["id"] == action_id
        assert response_data["status"] == "executed"
        assert response_data["result_data"]["success"] is True
        assert response_data["executed_at"] is not None

        db_session.refresh(ticket)
        db_session.refresh(action)

        assert ticket.id == ticket_id
        assert ticket.status == "resolved"
        assert action.status == "executed"

    finally:
        app.dependency_overrides.clear()

def test_execute_unapproved_resolution_action_api(db_session):
    customer = Customer(
        name="Unapproved API Customer",
        email="unapproved.api@example.com",
    )

    ticket = SupportTicket(
        subject="Pending account issue",
        description="Awaiting approval.",
        customer=customer,
    )

    action = ResolutionAction(
        action_type="update_ticket",
        description="Attempt to resolve without approval.",
        status="proposed",
        input_data={"status": "resolved"},
        ticket=ticket,
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(action)

    action_id = action.id

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/resolutions/{action_id}/execute"
            )

        assert response.status_code == 400
        assert response.json()["detail"] == (
            "Only approved resolution actions can be executed."
        )

        db_session.refresh(ticket)
        db_session.refresh(action)

        assert ticket.status == "open"
        assert action.status == "proposed"

    finally:
        app.dependency_overrides.clear()

def test_execute_resolution_action_twice_api(db_session):
    customer = Customer(
        name="Duplicate Execution Customer",
        email="duplicate.execution@example.com",
    )

    ticket = SupportTicket(
        subject="Duplicate execution test",
        description="Testing repeated execution.",
        customer=customer,
    )

    action = ResolutionAction(
        action_type="update_ticket",
        description="Resolve ticket once.",
        status="approved",
        input_data={"status": "resolved"},
        ticket=ticket,
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(action)

    action_id = action.id

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            first_response = client.post(
                f"/api/v1/resolutions/{action_id}/execute"
            )

            second_response = client.post(
                f"/api/v1/resolutions/{action_id}/execute"
            )

        assert first_response.status_code == 200
        assert first_response.json()["status"] == "executed"

        assert second_response.status_code == 400
        assert second_response.json()["detail"] == (
            "Only approved resolution actions can be executed."
        )

        db_session.refresh(action)
        db_session.refresh(ticket)

        assert action.status == "executed"
        assert ticket.status == "resolved"

    finally:
        app.dependency_overrides.clear()


def test_retry_failed_resolution_action_api(db_session):
    customer = Customer(
        name="Retry API Customer",
        email="retry.api@example.com",
    )

    ticket = SupportTicket(
        subject="Failed resolution",
        description="Testing retry creation.",
        customer=customer,
    )

    failed_action = ResolutionAction(
        action_type="update_ticket",
        description="Resolve the customer's ticket.",
        status="failed",
        input_data={"status": "resolved"},
        result_data={"success": False, "error": "Previous failure"},
        ticket=ticket,
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(failed_action)

    original_action_id = failed_action.id

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/resolutions/{original_action_id}/retry"
            )

        assert response.status_code == 201

        response_data = response.json()

        assert response_data["id"] != original_action_id
        assert response_data["ticket_id"] == ticket.id
        assert response_data["action_type"] == "update_ticket"
        assert response_data["description"] == (
            "Resolve the customer's ticket."
        )
        assert response_data["input_data"] == {
            "status": "resolved"
        }
        assert response_data["retry_of_action_id"] == original_action_id
        assert response_data["status"] == "proposed"

        db_session.refresh(failed_action)

        assert failed_action.status == "failed"

    finally:
        app.dependency_overrides.clear()


def test_retry_non_failed_resolution_action_api(db_session):
    customer = Customer(
        name="Non Failed Retry Customer",
        email="nonfailed.retry@example.com",
    )

    ticket = SupportTicket(
        subject="Non-failed resolution",
        description="Testing invalid retry.",
        customer=customer,
    )

    action = ResolutionAction(
        action_type="update_ticket",
        description="Already proposed action.",
        status="proposed",
        input_data={"status": "resolved"},
        ticket=ticket,
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(action)

    action_id = action.id

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/resolutions/{action_id}/retry"
            )

        assert response.status_code == 400
        assert response.json()["detail"] == (
            "Only failed resolution actions can be retried."
        )

        db_session.refresh(action)
        assert action.status == "proposed"

    finally:
        app.dependency_overrides.clear()


def test_retry_missing_resolution_action_api(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/resolutions/999999/retry"
            )

        assert response.status_code == 404
        assert response.json()["detail"] == (
            "Resolution action not found."
        )

    finally:
        app.dependency_overrides.clear()


def test_retry_resolution_action_approval_and_execution_api(db_session):
    customer = Customer(
        name="Retry Workflow Customer",
        email="retry.workflow@example.com",
    )

    ticket = SupportTicket(
        subject="Retry workflow test",
        description="Testing retry through approval and execution.",
        status="open",
        priority="medium",
        customer=customer,
    )

    failed_action = ResolutionAction(
        action_type="update_ticket",
        description="Resolve the customer's ticket.",
        status="failed",
        input_data={"status": "resolved"},
        result_data={"success": False, "error": "Previous failure"},
        ticket=ticket,
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(failed_action)

    original_action_id = failed_action.id

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            # 1. Create a retry action.
            retry_response = client.post(
                f"/api/v1/resolutions/{original_action_id}/retry"
            )

            assert retry_response.status_code == 201

            retry_data = retry_response.json()
            retry_action_id = retry_data["id"]

            assert retry_data["status"] == "proposed"
            assert retry_data["retry_of_action_id"] == original_action_id

            # Verify the retry cannot execute before its own approval.
            unapproved_execute_response = client.post(
                f"/api/v1/resolutions/{retry_action_id}/execute"
            )

            assert unapproved_execute_response.status_code == 400
            assert unapproved_execute_response.json()["detail"] == (
                "Only approved resolution actions can be executed."
            )

            db_session.refresh(failed_action)

            assert failed_action.status == "failed"

            # 2. Submit the retry action for approval.
            approval_response = client.post(
                "/api/v1/approvals/",
                json={"action_id": retry_action_id},
            )

            assert approval_response.status_code == 201

            approval_data = approval_response.json()
            approval_id = approval_data["id"]

            assert approval_data["action_id"] == retry_action_id
            assert approval_data["status"] == "pending"

            # 3. Approve the retry action.
            approve_response = client.post(
                f"/api/v1/approvals/{approval_id}/approve",
                json={
                    "reviewer": "Integration Test Reviewer",
                    "review_comment": "Approved for retry.",
                },
            )

            assert approve_response.status_code == 200
            approval_data = approve_response.json()

            assert approval_data["approval"]["status"] == "approved"
            assert approval_data["execution_status"] == "executed"
            assert approval_data["execution_error"] is None

            # 4. Execute the approved retry action.
            retry_action = db_session.get(
                ResolutionAction,
                retry_action_id,
            )

            db_session.refresh(retry_action)
            db_session.refresh(ticket)

            assert retry_action.status == "executed"
            assert retry_action.result_data["success"] is True
            assert retry_action.result_data["operation"] == "update_ticket"
            assert ticket.status == "resolved"
            assert retry_action.executed_at is not None

            db_session.refresh(ticket)
            db_session.refresh(failed_action)

        assert ticket.status == "resolved"
        assert failed_action.status == "failed"

    finally:
        app.dependency_overrides.clear()
