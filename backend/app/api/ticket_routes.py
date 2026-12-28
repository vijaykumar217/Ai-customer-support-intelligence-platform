
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.api.auth_dependencies import (
    get_current_user,
    require_roles,
)
from backend.app.api.authorization import ensure_ticket_access
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketUpdate,
)
from backend.app.services import ticket_service


router = APIRouter(
    prefix="/tickets",
    tags=["Support Tickets"],
)


staff_user = require_roles("support_agent", "admin")


@router.post(
    "/",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "customer":
        if current_user.customer_id is None:
            raise HTTPException(
                status_code=403,
                detail="Customer profile is not linked to this account.",
            )

        if ticket_data.customer_id != current_user.customer_id:
            raise HTTPException(
                status_code=403,
                detail="You can only create tickets for your own account.",
            )

    try:
        return ticket_service.create_ticket(db, ticket_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/",
    response_model=list[TicketResponse],
)
def get_tickets(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "customer":
        if current_user.customer_id is None:
            return []

        tickets = ticket_service.get_tickets_by_customer(
            db,
            current_user.customer_id,
        )
        return tickets[skip:skip + limit]

    return ticket_service.get_tickets(
        db,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/customer/{customer_id}",
    response_model=list[TicketResponse],
)
def get_tickets_by_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "customer":
        if current_user.customer_id != customer_id:
            raise HTTPException(
                status_code=404,
                detail="Resource not found.",
            )

    try:
        return ticket_service.get_tickets_by_customer(
            db,
            customer_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/{ticket_id}",
    response_model=TicketResponse,
)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_ticket_access(db, current_user, ticket_id)

    try:
        return ticket_service.get_ticket(db, ticket_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{ticket_id}",
    response_model=TicketResponse,
)
def update_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        return ticket_service.update_ticket(
            db,
            ticket_id,
            ticket_data,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{ticket_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_user),
):
    try:
        ticket_service.delete_ticket(db, ticket_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
