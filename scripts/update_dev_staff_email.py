from sqlalchemy import select

from backend.app.database.session import SessionLocal
from backend.app.models.user import User


db = SessionLocal()

try:
    old_email = "support.agent@localhost.test"
    new_email = "support.agent.dev@gmail.com"

    agent = db.scalar(
        select(User).where(User.email == old_email)
    )

    if agent is None:
        print("ERROR: Existing support-agent account not found.")

    elif db.scalar(
        select(User).where(User.email == new_email)
    ):
        print("ERROR: New email is already registered.")

    else:
        agent.email = new_email
        db.commit()

        print("Email updated successfully.")
        print("Email:", agent.email)
        print("Role:", agent.role)
        print("User ID:", agent.id)

finally:
    db.close()
