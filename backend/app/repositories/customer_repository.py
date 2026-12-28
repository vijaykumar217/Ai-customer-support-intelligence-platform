
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.customer import Customer
from backend.app.schemas.customer import CustomerCreate, CustomerUpdate


def create_customer(
    db: Session,
    customer_data: CustomerCreate,
) -> Customer:
    """Create and persist a new customer."""

    customer = Customer(**customer_data.model_dump())

    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer


def get_customer_by_id(
    db: Session,
    customer_id: int,
) -> Customer | None:
    """Retrieve a customer by ID."""

    return db.get(Customer, customer_id)


def get_customer_by_email(
    db: Session,
    email: str,
) -> Customer | None:
    """Retrieve a customer by email."""

    statement = select(Customer).where(Customer.email == email)

    return db.scalar(statement)


def get_customers(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[Customer]:
    """Retrieve customers with pagination."""

    statement = (
        select(Customer)
        .order_by(Customer.id)
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def update_customer(
    db: Session,
    customer: Customer,
    customer_data: CustomerUpdate,
) -> Customer:
    """Update customer information."""

    update_data = customer_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(customer, field, value)

    db.commit()
    db.refresh(customer)

    return customer


def delete_customer(
    db: Session,
    customer: Customer,
) -> None:
    """Delete a customer."""

    db.delete(customer)
    db.commit()
