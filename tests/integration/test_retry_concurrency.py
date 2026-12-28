import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import sessionmaker

from backend.app.models import Customer, ResolutionAction, SupportTicket
from backend.app.services import resolution_service


def test_concurrent_retry_requests_create_only_one_retry(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    customer = Customer(
        name="Retry Concurrency Test Customer",
        email=f"retry.concurrency.{uuid4().hex}@example.com",
    )

    ticket = SupportTicket(
        subject="Retry concurrency test",
        description="Testing concurrent retry requests.",
        customer=customer,
    )

    failed_action = ResolutionAction(
        action_type="update_ticket",
        description="Retry concurrency test action",
        status="failed",
        input_data={},
        ticket=ticket,
    )

    with TestingSessionLocal() as db:
        db.add(customer)
        db.commit()
        db.refresh(failed_action)

        failed_action_id = failed_action.id
        ticket_id = ticket.id
        customer_id = customer.id

    barrier = Barrier(2)

    def retry_action():
        with TestingSessionLocal() as db:
            barrier.wait()

            try:
                retry = resolution_service.create_retry_resolution_action(
                    db,
                    failed_action_id,
                )
                return "success", retry.id

            except ValueError as exc:
                return "rejected", str(exc)

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(retry_action)
                for _ in range(2)
            ]

            results = [
                future.result()
                for future in futures
            ]

        successes = [
            result for result in results
            if result[0] == "success"
        ]

        rejections = [
            result for result in results
            if result[0] == "rejected"
        ]

        assert len(successes) == 1
        assert len(rejections) == 1
        assert "retry action already exists" in rejections[0][1].lower()

        with TestingSessionLocal() as db:
            retries = db.scalars(
                select(ResolutionAction).where(
                    ResolutionAction.retry_of_action_id
                    == failed_action_id
                )
            ).all()

            assert len(retries) == 1
            assert retries[0].status == "proposed"

    finally:
        with TestingSessionLocal() as db:
            db.execute(
                delete(ResolutionAction).where(
                    ResolutionAction.ticket_id == ticket_id
                )
            )
            db.execute(
                delete(SupportTicket).where(
                    SupportTicket.id == ticket_id
                )
            )
            db.execute(
                delete(Customer).where(
                    Customer.id == customer_id
                )
            )
            db.commit()


def test_retry_chain_rejects_fourth_retry(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    customer = Customer(
        name="Retry Limit Test Customer",
        email=f"retry.limit.{uuid4().hex}@example.com",
    )

    ticket = SupportTicket(
        subject="Retry limit test",
        description="Testing maximum retry count.",
        customer=customer,
    )

    root_action = ResolutionAction(
        action_type="update_ticket",
        description="Original action",
        status="failed",
        input_data={},
        ticket=ticket,
    )

    with TestingSessionLocal() as db:
        db.add(customer)
        db.commit()
        db.refresh(root_action)
        root_action_id = root_action.id
        ticket_id = ticket.id
        customer_id = customer.id

    try:
        current_action_id = root_action_id

        # Create and fail three successive retry attempts.
        for attempt in range(3):
            with TestingSessionLocal() as db:
                retry = resolution_service.create_retry_resolution_action(
                    db,
                    current_action_id,
                )
                current_action_id = retry.id

            with TestingSessionLocal() as db:
                action = db.get(
                    ResolutionAction,
                    current_action_id,
                )
                action.status = "failed"
                db.commit()

        # A fourth retry must be rejected.
        with TestingSessionLocal() as db:
            with pytest.raises(
                ValueError,
                match="Maximum of 3 retries allowed",
            ):
                resolution_service.create_retry_resolution_action(
                    db,
                    current_action_id,
                )

        with TestingSessionLocal() as db:
            retry_count = resolution_service.resolution_repository.get_retry_count(
                db,
                root_action_id,
            )
            assert retry_count == 3

    finally:
        with TestingSessionLocal() as db:
            db.execute(
                delete(ResolutionAction).where(
                    ResolutionAction.ticket_id == ticket_id
                )
            )
            db.execute(
                delete(SupportTicket).where(
                    SupportTicket.id == ticket_id
                )
            )
            db.execute(
                delete(Customer).where(
                    Customer.id == customer_id
                )
            )
            db.commit()
