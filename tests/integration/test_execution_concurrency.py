
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy.orm import sessionmaker

from backend.app.models import (
    Customer,
    ResolutionAction,
    SupportTicket,
)
from backend.app.services import resolution_service


def test_concurrent_execution_only_executes_once(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    with TestingSessionLocal() as db:
        customer = Customer(
            name="Concurrent Execution Customer",
            email="concurrent.execution@example.com",
        )

        ticket = SupportTicket(
            subject="Concurrent execution test",
            description="Testing simultaneous execution.",
            status="open",
            priority="medium",
            customer=customer,
        )

        action = ResolutionAction(
            action_type="update_ticket",
            description="Resolve ticket exactly once.",
            status="approved",
            input_data={"status": "resolved"},
            ticket=ticket,
        )

        db.add(customer)
        db.commit()
        db.refresh(action)

        action_id = action.id
        ticket_id = ticket.id

    barrier = Barrier(2)

    def execute_action():
        with TestingSessionLocal() as db:
            barrier.wait()

            try:
                result = resolution_service.execute_resolution_action(
                    db,
                    action_id,
                )
                return result.status
            except ValueError as exc:
                return str(exc)

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(execute_action)
            for _ in range(2)
        ]

        results = [
            future.result()
            for future in futures
        ]

    assert results.count("executed") == 1

    assert results.count(
        "Only approved resolution actions can be executed."
    ) == 1

    with TestingSessionLocal() as db:
        final_action = db.get(ResolutionAction, action_id)
        final_ticket = db.get(SupportTicket, ticket_id)

        assert final_action.status == "executed"
        assert final_action.result_data["success"] is True
        assert final_ticket.status == "resolved"
