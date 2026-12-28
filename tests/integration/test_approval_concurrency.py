
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from backend.app.models import (
    ApprovalRequest,
    Customer,
    ResolutionAction,
    SupportTicket,
)
from backend.app.services import approval_service


def test_concurrent_approval_submission(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    with TestingSessionLocal() as db:
        customer = Customer(
            name="Concurrency Test Customer",
            email=f"concurrency.test.{uuid4().hex}@example.com",
        )

        ticket = SupportTicket(
            subject="Concurrency test ticket",
            description="Testing simultaneous approval submissions.",
            customer=customer,
        )

        action = ResolutionAction(
            action_type="account_access_assistance",
            description="Concurrency test resolution action.",
            status="proposed",
            input_data={},
            ticket=ticket,
        )

        db.add(customer)
        db.commit()

        action_id = action.id
        customer_id = customer.id

    barrier = Barrier(2)

    def submit_approval():
        with TestingSessionLocal() as db:
            try:
                barrier.wait(timeout=10)

                approval = approval_service.create_approval_request(
                    db,
                    action_id,
                )

                return ("success", approval.id)

            except ValueError as exc:
                return ("rejected", str(exc))

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(submit_approval)
                for _ in range(2)
            ]

            results = [
                future.result(timeout=30)
                for future in futures
            ]

        successful_requests = [
            result for result in results
            if result[0] == "success"
        ]

        rejected_requests = [
            result for result in results
            if result[0] == "rejected"
        ]

        assert len(successful_requests) == 1
        assert len(rejected_requests) == 1

        assert "Only proposed actions" in rejected_requests[0][1]

        with TestingSessionLocal() as db:
            action = db.get(ResolutionAction, action_id)

            pending_approvals = db.scalars(
                select(ApprovalRequest).where(
                    ApprovalRequest.action_id == action_id,
                    ApprovalRequest.status == "pending",
                )
            ).all()

            assert action.status == "pending_approval"
            assert len(pending_approvals) == 1

    finally:
        with TestingSessionLocal() as db:
            db.query(ApprovalRequest).filter(
                ApprovalRequest.action_id == action_id
            ).delete(synchronize_session=False)

            db.query(ResolutionAction).filter(
                ResolutionAction.id == action_id
            ).delete(synchronize_session=False)

            db.query(SupportTicket).filter(
                SupportTicket.customer_id == customer_id
            ).delete(synchronize_session=False)

            db.query(Customer).filter(
                Customer.id == customer_id
            ).delete(synchronize_session=False)

            db.commit()


def test_concurrent_approval_and_rejection(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    # Create an isolated pending approval request.
    with TestingSessionLocal() as db:
        customer = Customer(
            name="Concurrent Review Test Customer",
            email=f"concurrent.review.{uuid4().hex}@example.com",
        )

        ticket = SupportTicket(
            subject="Concurrent review test ticket",
            description="Testing simultaneous approval and rejection.",
            customer=customer,
        )

        action = ResolutionAction(
            action_type="update_ticket",
            description="Concurrent review test action.",
            status="pending_approval",
            input_data={"status": "resolved"},
            ticket=ticket,
        )

        db.add(customer)
        db.flush()

        approval = ApprovalRequest(
            action_id=action.id,
            status="pending",
        )

        db.add(approval)
        db.commit()

        action_id = action.id
        approval_id = approval.id
        customer_id = customer.id

    barrier = Barrier(2)

    def approve():
        with TestingSessionLocal() as db:
            try:
                barrier.wait(timeout=10)

                result = approval_service.approve_request(
                    db,
                    approval_id,
                    "Admin Approver",
                    "Concurrent approval test.",
                )

                return ("success", result["approval"].status)

            except ValueError as exc:
                return ("rejected", str(exc))

    def reject():
        with TestingSessionLocal() as db:
            try:
                barrier.wait(timeout=10)

                result = approval_service.reject_request(
                    db,
                    approval_id,
                    "Admin Rejector",
                    "Concurrent rejection test.",
                )

                return ("success", result.status)

            except ValueError as exc:
                return ("rejected", str(exc))

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            approve_future = executor.submit(approve)
            reject_future = executor.submit(reject)

            results = [
                approve_future.result(timeout=30),
                reject_future.result(timeout=30),
            ]

        successful_decisions = [
            result for result in results
            if result[0] == "success"
        ]

        rejected_decisions = [
            result for result in results
            if result[0] == "rejected"
        ]

        # Exactly one decision must succeed.
        assert len(successful_decisions) == 1
        assert len(rejected_decisions) == 1

        assert (
            "Only pending approval requests"
            in rejected_decisions[0][1]
        )

        # Verify that both database records have matching final states.
        with TestingSessionLocal() as db:
            final_approval = db.get(
                ApprovalRequest,
                approval_id,
            )

            final_action = db.get(
                ResolutionAction,
                action_id,
            )

            assert final_approval.status in ("approved", "rejected")

            if final_approval.status == "approved":
                assert final_action.status == "executed"
                assert final_action.result_data["success"] is True
            else:
                assert final_action.status == "rejected"

    finally:
        # Clean up only the records created by this test.
        with TestingSessionLocal() as db:
            db.query(ApprovalRequest).filter(
                ApprovalRequest.id == approval_id
            ).delete(synchronize_session=False)

            db.query(ResolutionAction).filter(
                ResolutionAction.id == action_id
            ).delete(synchronize_session=False)

            db.query(SupportTicket).filter(
                SupportTicket.customer_id == customer_id
            ).delete(synchronize_session=False)

            db.query(Customer).filter(
                Customer.id == customer_id
            ).delete(synchronize_session=False)

            db.commit()
