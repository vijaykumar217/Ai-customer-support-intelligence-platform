
from sqlalchemy.orm import Session

from backend.app.models.customer import Customer
from backend.app.repositories import customer_repository
from backend.app.schemas.customer import CustomerCreate, CustomerUpdate


def create_customer(
    db: Session,
    customer_data: CustomerCreate,
) -> Customer:
    """Create a customer after checking email uniqueness."""

    existing_customer = customer_repository.get_customer_by_email(
        db,
        customer_data.email,
    )

    if existing_customer:
        raise ValueError("A customer with this email already exists.")

    return customer_repository.create_customer(db, customer_data)


def get_customer(
    db: Session,
    customer_id: int,
) -> Customer:
    """Retrieve a customer or raise an error if not found."""

    customer = customer_repository.get_customer_by_id(
        db,
        customer_id,
    )

    if customer is None:
        raise ValueError("Customer not found.")

    return customer


def get_customers(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[Customer]:
    """Retrieve customers with pagination."""

    if skip < 0:
        raise ValueError("skip cannot be negative.")

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100.")

    return customer_repository.get_customers(
        db,
        skip=skip,
        limit=limit,
    )


def update_customer(
    db: Session,
    customer_id: int,
    customer_data: CustomerUpdate,
) -> Customer:
    """Update an existing customer."""

    customer = get_customer(db, customer_id)

    update_data = customer_data.model_dump(exclude_unset=True)

    if "email" in update_data and update_data["email"] != customer.email:
        existing_customer = customer_repository.get_customer_by_email(
            db,
            update_data["email"],
        )

        if existing_customer:
            raise ValueError("A customer with this email already exists.")

    return customer_repository.update_customer(
        db,
        customer,
        customer_data,
    )


def delete_customer(
    db: Session,
    customer_id: int,
) -> None:
    """Delete an existing customer."""

    customer = get_customer(db, customer_id)

    customer_repository.delete_customer(db, customer)
