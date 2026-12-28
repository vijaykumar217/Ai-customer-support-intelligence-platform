
from backend.app.models.customer import Customer
from backend.app.repositories.customer_repository import (
    create_customer,
    get_customer_by_id,
    get_customer_by_email,
    get_customers,
    update_customer,
    delete_customer,
)
from backend.app.schemas.customer import CustomerCreate, CustomerUpdate


def test_create_customer(db_session):
    customer_data = CustomerCreate(
        name="Repository Test Customer",
        email="repository.create@example.com",
        phone="9000000001",
    )

    customer = create_customer(db_session, customer_data)

    assert customer.id is not None
    assert customer.name == "Repository Test Customer"
    assert customer.email == "repository.create@example.com"


def test_get_customer_by_id(db_session):
    customer = Customer(
        name="Get By ID Customer",
        email="repository.getid@example.com",
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    result = get_customer_by_id(db_session, customer.id)

    assert result is not None
    assert result.email == "repository.getid@example.com"


def test_get_customer_by_email(db_session):
    customer = Customer(
        name="Get By Email Customer",
        email="repository.getemail@example.com",
    )
    db_session.add(customer)
    db_session.commit()

    result = get_customer_by_email(
        db_session,
        "repository.getemail@example.com",
    )

    assert result is not None
    assert result.name == "Get By Email Customer"


def test_get_customers_with_pagination(db_session):
    first = Customer(
        name="Pagination Customer One",
        email="repository.page1@example.com",
    )
    second = Customer(
        name="Pagination Customer Two",
        email="repository.page2@example.com",
    )
    db_session.add_all([first, second])
    db_session.commit()

    results = get_customers(db_session, skip=0, limit=1)

    assert len(results) == 1


def test_update_customer(db_session):
    customer = Customer(
        name="Before Update",
        email="repository.update@example.com",
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    update_data = CustomerUpdate(name="After Update")

    updated_customer = update_customer(
        db_session,
        customer,
        update_data,
    )

    assert updated_customer.name == "After Update"
    assert updated_customer.email == "repository.update@example.com"


def test_delete_customer(db_session):
    customer = Customer(
        name="Delete Test Customer",
        email="repository.delete@example.com",
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)

    customer_id = customer.id

    delete_customer(db_session, customer)

    result = get_customer_by_id(db_session, customer_id)

    assert result is None
