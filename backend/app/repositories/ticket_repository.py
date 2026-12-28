
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.support_ticket import SupportTicket
from backend.app.schemas.ticket import TicketCreate, TicketUpdate


def create_ticket(db: Session, ticket_data: TicketCreate) -> SupportTicket:
    ticket = SupportTicket(**ticket_data.model_dump())
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def get_ticket_by_id(db: Session, ticket_id: int) -> SupportTicket | None:
    return db.get(SupportTicket, ticket_id)


def get_tickets(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[SupportTicket]:
    statement = (
        select(SupportTicket)
        .order_by(SupportTicket.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def get_tickets_by_customer(
    db: Session,
    customer_id: int,
) -> list[SupportTicket]:
    statement = (
        select(SupportTicket)
        .where(SupportTicket.customer_id == customer_id)
        .order_by(SupportTicket.id)
    )
    return list(db.scalars(statement).all())


def update_ticket(
    db: Session,
    ticket: SupportTicket,
    ticket_data: TicketUpdate,
) -> SupportTicket:
    update_data = ticket_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(ticket, field, value)

    db.commit()
    db.refresh(ticket)
    return ticket


def delete_ticket(db: Session, ticket: SupportTicket) -> None:
    db.delete(ticket)
    db.commit()

def get_ticket_for_update(
    db: Session,
    ticket_id: int,
) -> SupportTicket | None:
    statement = (
        select(SupportTicket)
        .where(SupportTicket.id == ticket_id)
        .with_for_update()
    )

    return db.scalar(statement)
