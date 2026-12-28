
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from backend.app.models.customer import Customer
from backend.app.models.user import User
from backend.app.schemas.auth import UserRegister


def register_user(db: Session, data: UserRegister) -> User:
    email = str(data.email).strip().lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise ValueError("An account with this email already exists.")

    customer = db.scalar(
        select(Customer).where(
            func.lower(Customer.email) == email
        )
    )

    if customer is None:
        customer = Customer(
            name=data.full_name.strip(),
            email=email,
            is_active=True,
        )
        db.add(customer)
        db.flush()

    elif not customer.is_active:
        raise ValueError(
            "This customer profile is inactive. Please contact support."
        )

    linked_user = db.scalar(
        select(User).where(User.customer_id == customer.id)
    )

    if linked_user:
        raise ValueError(
            "This customer profile is already linked to an account."
        )

    user = User(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role="customer",
        customer_id=customer.id,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> tuple[User, str] | None:
    normalized_email = email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if (
        user is None
        or not user.is_active
        or not verify_password(password, user.password_hash)
    ):
        return None

    token = create_access_token(user.id)

    return user, token
