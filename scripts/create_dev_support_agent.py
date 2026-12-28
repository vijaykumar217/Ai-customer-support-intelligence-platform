
from getpass import getpass

from backend.app.core.security import hash_password
from backend.app.database.session import SessionLocal
from backend.app.models.user import User


def main():
    print("Create Development Support Agent")
    print("-" * 35)

    full_name = input("Full name: ").strip()
    email = input("Email: ").strip().lower()
    password = getpass("Password (minimum 12 characters): ")

    if len(full_name) < 2:
        print("ERROR: Full name must contain at least 2 characters.")
        return

    if len(password) < 12:
        print("ERROR: Password must contain at least 12 characters.")
        return

    db = SessionLocal()

    try:
        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("ERROR: An account with this email already exists.")
            return

        agent = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            role="support_agent",
            customer_id=None,
            is_active=True,
        )

        db.add(agent)
        db.commit()
        db.refresh(agent)

        print("\nSupport-agent account created successfully.")
        print("User ID:", agent.id)
        print("Email:", agent.email)
        print("Role:", agent.role)
        print("Active:", agent.is_active)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
