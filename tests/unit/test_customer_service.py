
import pytest

from backend.app.models.customer import Customer
from backend.app.schemas.customer import CustomerCreate, CustomerUpdate
from backend.app.services.customer_service import (
    create_customer,
    get_customer,
    get_customers,
    update_customer,
    delete_customer,
)


def test_create_customer_rejects_duplicate_email(db_session):
    customer_data = CustomerCreate(
        name="First Customer",
        email="duplicate@example.com",
    )

    create_customer(db_session, customer_data)

    with pytest.raises(ValueError, match="already exists"):
        create_customer(db_session, customer_data)


def test_get_customer_not_found(db_session):
    with pytest.raises(ValueError, match="Customer not found"):
        get_customer(db_session, 99999)


def test_get_customers_rejects_invalid_pagination(db_session):
    with pytest.raises(ValueError, match="skip cannot be negative"):
        get_customers(db_session, skip=-1)

    with pytest.raises(ValueError, match="limit must be"):
        get_customers(db_session, limit=101)


def test_update_customer_rejects_duplicate_email(db_session):
    first = Customer(
        name="First Customer",
        email="first@example.com",
    )
    second = Customer(
        name="Second Customer",
        email="second@example.com",
    )

    db_session.add_all([first, second])
    db_session.commit()

    update_data = CustomerUpdate(email="first@example.com")

    with pytest.raises(ValueError, match="already exists"):
        update_customer(db_session, second.id, update_data)


def test_update_customer_not_found(db_session):
    with pytest.raises(ValueError, match="Customer not found"):
        update_customer(
            db_session,
            99999,
            CustomerUpdate(name="Updated Name"),
        )


def test_delete_customer_not_found(db_session):
    with pytest.raises(ValueError, match="Customer not found"):
        delete_customer(db_session, 99999)
