
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.app.models.approval_request import ApprovalRequest
from backend.app.repositories import approval_repository
from backend.app.services import resolution_service


def create_approval_request(
    db: Session,
    action_id: int,
    commit: bool = True,
) -> ApprovalRequest:
    try:
        # Lock the resolution action before checking its status.
        action = resolution_service.get_resolution_action_for_update(
            db,
            action_id,
        )

        if action.status != "proposed":
            raise ValueError(
                "Only proposed actions can be submitted for approval."
            )

        existing_requests = (
            approval_repository.get_approval_requests_by_action(
                db,
                action_id,
            )
        )

        if any(request.status == "pending" for request in existing_requests):
            raise ValueError(
                "An approval request is already pending for this action."
            )

        action.status = "pending_approval"

        approval = approval_repository.create_approval_request(
            db,
            action_id,
        )

        if commit:
            db.commit()
            db.refresh(approval)

        return approval

    except Exception:
        if commit:
            db.rollback()
        raise


def get_approval_request_for_update(
    db: Session,
    approval_id: int,
) -> ApprovalRequest:
    approval = approval_repository.get_approval_request_for_update(
        db,
        approval_id,
    )

    if approval is None:
        raise ValueError("Approval request not found.")

    return approval


def get_approval_request(
    db: Session,
    approval_id: int,
) -> ApprovalRequest:
    approval = approval_repository.get_approval_request_by_id(
        db,
        approval_id,
    )

    if approval is None:
        raise ValueError("Approval request not found.")

    return approval


def get_approval_requests(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[ApprovalRequest]:
    if skip < 0:
        raise ValueError("skip cannot be negative.")

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100.")

    return approval_repository.get_approval_requests(
        db,
        skip=skip,
        limit=limit,
    )


def approve_request(
    db: Session,
    approval_id: int,
    reviewer: str,
    review_comment: str | None = None,
) -> dict:
    try:
        approval = get_approval_request_for_update(
            db,
            approval_id,
        )

        if approval.status != "pending":
            raise ValueError(
                "Only pending approval requests can be approved."
            )

        if not reviewer.strip():
            raise ValueError("Reviewer cannot be empty.")

        action = resolution_service.get_resolution_action_for_update(
            db,
            approval.action_id,
        )

        if action.status != "pending_approval":
            raise ValueError(
                "The resolution action is not awaiting approval."
            )

        update_data = {
            "status": "approved",
            "reviewer": reviewer.strip(),
            "review_comment": review_comment,
            "reviewed_at": datetime.now(timezone.utc),
        }

        action.status = "approved"

        approval = approval_repository.update_approval_request(
            db,
            approval,
            update_data,
        )

        db.commit()
        db.refresh(approval)

    except Exception:
        db.rollback()
        raise

    try:
        resolution_service.execute_resolution_action(
            db,
            action.id,
        )

        return {
            "approval": approval,
            "execution_status": "executed",
            "execution_error": None,
        }

    except Exception as exc:
        return {
            "approval": approval,
            "execution_status": "failed",
            "execution_error": str(exc),
        }


def reject_request(
    db: Session,
    approval_id: int,
    reviewer: str,
    review_comment: str | None = None,
) -> ApprovalRequest:
    try:
        # Lock the approval request first.
        approval = get_approval_request_for_update(
            db,
            approval_id,
        )

        if approval.status != "pending":
            raise ValueError(
                "Only pending approval requests can be rejected."
            )

        if not reviewer.strip():
            raise ValueError("Reviewer cannot be empty.")

        # Lock the associated resolution action.
        action = resolution_service.get_resolution_action_for_update(
            db,
            approval.action_id,
        )

        if action.status != "pending_approval":
            raise ValueError(
                "The resolution action is not awaiting approval."
            )

        update_data = {
            "status": "rejected",
            "reviewer": reviewer.strip(),
            "review_comment": review_comment,
            "reviewed_at": datetime.now(timezone.utc),
        }

        action.status = "rejected"

        approval = approval_repository.update_approval_request(
            db,
            approval,
            update_data,
        )

        db.commit()
        db.refresh(approval)

        return approval

    except Exception:
        db.rollback()
        raise
