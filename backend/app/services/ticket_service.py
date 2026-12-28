
from sqlalchemy.orm import Session

from backend.app.models.support_ticket import SupportTicket
from backend.app.repositories import (
    customer_repository,
    ticket_repository,
)
from backend.app.schemas.ticket import TicketCreate, TicketUpdate


def create_ticket(
    db: Session,
    ticket_data: TicketCreate,
) -> SupportTicket:
    customer = customer_repository.get_customer_by_id(
        db,
        ticket_data.customer_id,
    )

    if customer is None:
        raise ValueError("Customer not found.")

    return ticket_repository.create_ticket(db, ticket_data)


def get_ticket(db: Session, ticket_id: int) -> SupportTicket:
    ticket = ticket_repository.get_ticket_by_id(db, ticket_id)

    if ticket is None:
        raise ValueError("Ticket not found.")

    return ticket


def get_tickets(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[SupportTicket]:
    if skip < 0:
        raise ValueError("skip cannot be negative.")

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100.")

    return ticket_repository.get_tickets(
        db,
        skip=skip,
        limit=limit,
    )


def get_tickets_by_customer(
    db: Session,
    customer_id: int,
) -> list[SupportTicket]:
    customer = customer_repository.get_customer_by_id(
        db,
        customer_id,
    )

    if customer is None:
        raise ValueError("Customer not found.")

    return ticket_repository.get_tickets_by_customer(
        db,
        customer_id,
    )


def update_ticket(
    db: Session,
    ticket_id: int,
    ticket_data: TicketUpdate,
) -> SupportTicket:
    ticket = get_ticket(db, ticket_id)

    return ticket_repository.update_ticket(
        db,
        ticket,
        ticket_data,
    )


def delete_ticket(db: Session, ticket_id: int) -> None:
    ticket = get_ticket(db, ticket_id)
    ticket_repository.delete_ticket(db, ticket)
