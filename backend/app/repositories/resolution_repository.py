
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy import func, select
from backend.app.models.resolution_action import ResolutionAction


def create_resolution_action(
    db: Session,
    action_data: dict,
    commit: bool = True,
) -> ResolutionAction:
    action = ResolutionAction(**action_data)
    db.add(action)
    db.flush()

    if commit:
        db.commit()
        db.refresh(action)

    return action


def get_resolution_action_by_id(
    db: Session,
    action_id: int,
) -> ResolutionAction | None:
    return db.get(ResolutionAction, action_id)

def get_retry_count(
    db: Session,
    original_action_id: int,
) -> int:
    """Count all retry descendants of an original resolution action."""

    retry_tree = (
        select(ResolutionAction.id)
        .where(ResolutionAction.id == original_action_id)
        .cte("retry_tree", recursive=True)
    )

    retry_tree = retry_tree.union_all(
        select(ResolutionAction.id).join(
            retry_tree,
            ResolutionAction.retry_of_action_id == retry_tree.c.id,
        )
    )

    statement = (
        select(func.count())
        .select_from(retry_tree)
        .where(retry_tree.c.id != original_action_id)
    )

    return db.scalar(statement) or 0

def get_resolution_action_for_update(
    db: Session,
    action_id: int,
) -> ResolutionAction | None:
    statement = (
        select(ResolutionAction)
        .where(ResolutionAction.id == action_id)
        .with_for_update()
    )

    return db.scalar(statement)


def get_resolution_actions_by_ticket(
    db: Session,
    ticket_id: int,
) -> list[ResolutionAction]:
    statement = (
        select(ResolutionAction)
        .where(ResolutionAction.ticket_id == ticket_id)
        .order_by(ResolutionAction.id)
    )
    return list(db.scalars(statement).all())


def get_resolution_actions(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[ResolutionAction]:
    statement = (
        select(ResolutionAction)
        .order_by(ResolutionAction.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def update_resolution_action(
    db: Session,
    action: ResolutionAction,
    update_data: dict,
) -> ResolutionAction:
    for field, value in update_data.items():
        setattr(action, field, value)

    db.commit()
    db.refresh(action)
    return action

def get_retry_action_by_parent(
    db: Session,
    parent_action_id: int,
) -> ResolutionAction | None:
    """Return the retry action already created for a parent action."""

    statement = select(ResolutionAction).where(
        ResolutionAction.retry_of_action_id == parent_action_id
    )

    return db.scalar(statement)

def get_active_resolution_action(
    db: Session,
    ticket_id: int,
    action_type: str,
    input_data: dict,
) -> ResolutionAction | None:
    """Find an identical active resolution action for a ticket."""

    statement = select(ResolutionAction).where(
        ResolutionAction.ticket_id == ticket_id,
        ResolutionAction.action_type == action_type,
        ResolutionAction.input_data == input_data,
        ResolutionAction.status.in_(
            ["proposed", "pending_approval", "approved"]
        ),
    )

    return db.scalar(statement)
