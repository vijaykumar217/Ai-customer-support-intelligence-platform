
from unittest.mock import MagicMock

import pytest

from backend.app.models.support_ticket import SupportTicket
from backend.app.schemas.ticket import TicketCreate, TicketUpdate
from backend.app.services import ticket_service


def test_create_ticket_rejects_nonexistent_customer():
    db = MagicMock()
    db.get.return_value = None

    ticket_data = TicketCreate(
        customer_id=999,
        subject="Login issue",
        description="Unable to log in.",
    )

    with pytest.raises(ValueError, match="Customer not found"):
        ticket_service.create_ticket(db, ticket_data)


def test_get_ticket_not_found():
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(ValueError, match="Ticket not found"):
        ticket_service.get_ticket(db, 999)


@pytest.mark.parametrize(
    ("skip", "limit"),
    [
        (-1, 10),
        (0, 0),
        (0, 101),
    ],
)
def test_get_tickets_rejects_invalid_pagination(skip, limit):
    db = MagicMock()

    with pytest.raises(ValueError):
        ticket_service.get_tickets(db, skip=skip, limit=limit)


def test_get_tickets_by_customer_rejects_nonexistent_customer():
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(ValueError, match="Customer not found"):
        ticket_service.get_tickets_by_customer(db, 999)


def test_update_ticket_not_found():
    db = MagicMock()
    db.get.return_value = None

    ticket_data = TicketUpdate(status="resolved")

    with pytest.raises(ValueError, match="Ticket not found"):
        ticket_service.update_ticket(db, 999, ticket_data)


def test_delete_ticket_not_found():
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(ValueError, match="Ticket not found"):
        ticket_service.delete_ticket(db, 999)
