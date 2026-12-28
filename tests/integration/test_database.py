
from sqlalchemy import text

from backend.app.models import (
    ApprovalRequest,
    Conversation,
    Customer,
    Message,
    ResolutionAction,
    SupportTicket,
)


def test_database_connection(db_session):
    database_name = db_session.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert database_name == "customer_support_test_db"


def test_customer_creation_and_retrieval(db_session):
    customer = Customer(
        name="Pytest Customer",
        email="pytest.customer@example.com",
        phone="9000000001",
    )

    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    retrieved_customer = db_session.query(Customer).filter(
        Customer.id == customer.id
    ).one()

    assert retrieved_customer.name == "Pytest Customer"
    assert retrieved_customer.email == "pytest.customer@example.com"
    assert retrieved_customer.phone == "9000000001"


def test_customer_ticket_relationship(db_session):
    customer = Customer(
        name="Ticket Test Customer",
        email="ticket.test@example.com",
    )

    ticket = SupportTicket(
        subject="Unable to access my account",
        description="Customer cannot log in.",
        status="open",
        priority="high",
        customer=customer,
    )

    db_session.add(customer)
    db_session.commit()

    assert len(customer.tickets) == 1
    assert customer.tickets[0].subject == "Unable to access my account"
    assert customer.tickets[0].customer_id == customer.id


def test_conversation_message_relationship(db_session):
    customer = Customer(
        name="Conversation Test Customer",
        email="conversation.test@example.com",
    )

    ticket = SupportTicket(
        subject="Login issue",
        description="Customer reports a login problem.",
        customer=customer,
    )

    conversation = Conversation(
        channel="web",
        status="active",
        ticket=ticket,
    )

    message = Message(
        sender_type="customer",
        content="I cannot log in to my account. Please help.",
        message_metadata={
            "source": "web",
            "language": "en",
        },
        conversation=conversation,
    )

    db_session.add(customer)
    db_session.commit()

    assert len(conversation.messages) == 1

    retrieved_message = conversation.messages[0]

    assert retrieved_message.sender_type == "customer"
    assert "cannot log in" in retrieved_message.content
    assert retrieved_message.message_metadata["source"] == "web"


def test_resolution_action_approval_relationship(db_session):
    customer = Customer(
        name="Approval Test Customer",
        email="approval.test@example.com",
    )

    ticket = SupportTicket(
        subject="Account access assistance",
        description="Customer needs password reset assistance.",
        customer=customer,
    )

    action = ResolutionAction(
        action_type="account_access_assistance",
        description="Assist customer with password reset.",
        status="proposed",
        input_data={
            "issue": "account_login_failure",
            "method": "password_reset",
        },
        ticket=ticket,
    )

    approval = ApprovalRequest(
        status="pending",
        action=action,
    )

    db_session.add(customer)
    db_session.commit()

    assert len(action.approval_requests) == 1

    retrieved_approval = action.approval_requests[0]

    assert retrieved_approval.status == "pending"
    assert retrieved_approval.action_id == action.id
