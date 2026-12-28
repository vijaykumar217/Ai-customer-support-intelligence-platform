
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.approval_request import ApprovalRequest


def create_approval_request(
    db: Session,
    action_id: int,
) -> ApprovalRequest:
    approval = ApprovalRequest(action_id=action_id)
    db.add(approval)
    db.flush()
    return approval


def get_approval_request_by_id(
    db: Session,
    approval_id: int,
) -> ApprovalRequest | None:
    return db.get(ApprovalRequest, approval_id)

def get_approval_request_for_update(
    db: Session,
    approval_id: int,
) -> ApprovalRequest | None:
    statement = (
        select(ApprovalRequest)
        .where(ApprovalRequest.id == approval_id)
        .with_for_update()
    )

    return db.scalar(statement)


def get_approval_requests_by_action(
    db: Session,
    action_id: int,
) -> list[ApprovalRequest]:
    statement = (
        select(ApprovalRequest)
        .where(ApprovalRequest.action_id == action_id)
        .order_by(ApprovalRequest.id)
    )
    return list(db.scalars(statement).all())


def get_approval_requests(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[ApprovalRequest]:
    statement = (
        select(ApprovalRequest)
        .order_by(ApprovalRequest.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def update_approval_request(
    db: Session,
    approval: ApprovalRequest,
    update_data: dict,
) -> ApprovalRequest:
    for field, value in update_data.items():
        setattr(approval, field, value)

    db.flush()
    return approval
