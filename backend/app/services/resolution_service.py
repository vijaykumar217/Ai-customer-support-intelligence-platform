
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.resolution_action import ResolutionAction
from backend.app.repositories import (
    resolution_repository,
    ticket_repository,
)
from backend.app.services import ticket_service
from backend.app.schemas.ticket import TicketUpdate

MAX_RETRIES = 3


def create_resolution_action(
    db: Session,
    ticket_id: int,
    action_type: str,
    description: str,
    input_data: dict[str, Any] | None = None,
    commit: bool = True,
) -> ResolutionAction:
    """Create a resolution action while preventing active duplicates."""

    ticket_service.get_ticket(db, ticket_id)

    if not action_type.strip():
        raise ValueError("Action type cannot be empty.")

    if not description.strip():
        raise ValueError("Description cannot be empty.")

    normalized_input_data = input_data or {}

    # Check for an existing identical active action.
    existing_action = resolution_repository.get_active_resolution_action(
        db,
        ticket_id,
        action_type,
        normalized_input_data,
    )

    if existing_action is not None:
        raise ValueError(
            "An identical active resolution action already exists for this ticket."
        )

    action_data = {
        "ticket_id": ticket_id,
        "action_type": action_type,
        "description": description,
        "input_data": normalized_input_data,
    }

    try:
        if commit:
            return resolution_repository.create_resolution_action(
                db,
                action_data,
            )

        return resolution_repository.create_resolution_action(
            db,
            action_data,
            commit=False,
        )

    except IntegrityError as exc:
        if commit:
            db.rollback()

        existing_action = resolution_repository.get_active_resolution_action(
            db,
            ticket_id,
            action_type,
            normalized_input_data,
        )

        if existing_action is not None:
            raise ValueError(
                "An identical active resolution action already exists for this ticket."
            ) from exc

        raise


def create_retry_resolution_action(
    db: Session,
    failed_action_id: int,
) -> ResolutionAction:
    """Create a new proposed action to retry a failed resolution."""

    failed_action = get_resolution_action_for_update(
        db,
        failed_action_id,
    )

    if failed_action.status != "failed":
        raise ValueError(
            "Only failed resolution actions can be retried."
        )

    # Prevent duplicate retries for the same failed action.
    existing_retry = resolution_repository.get_retry_action_by_parent(
        db,
        failed_action.id,
    )

    if existing_retry is not None:
        raise ValueError(
            "A retry action already exists for this failed action."
        )

    # Find the original action in the retry chain.
    original_action_id = failed_action.id
    parent_action_id = getattr(
        failed_action,
        "retry_of_action_id",
        None,
    )

    while parent_action_id is not None:
        parent_action = resolution_repository.get_resolution_action_by_id(
            db,
            parent_action_id,
        )

        if parent_action is None:
            raise ValueError("Original resolution action not found.")

        original_action_id = parent_action.id
        parent_action_id = parent_action.retry_of_action_id

    # Enforce the maximum retry limit.
    retry_count = resolution_repository.get_retry_count(
        db,
        original_action_id,
    )

    if retry_count >= MAX_RETRIES:
        raise ValueError(
            f"Maximum of {MAX_RETRIES} retries allowed."
        )

    # Preserve the failed attempt's data and parent relationship.
    retry_data = {
        "ticket_id": failed_action.ticket_id,
        "action_type": failed_action.action_type,
        "description": failed_action.description,
        "input_data": dict(failed_action.input_data or {}),
        "retry_of_action_id": failed_action.id,
        "status": "proposed",
    }

    return resolution_repository.create_resolution_action(
        db,
        retry_data,
    )


def get_resolution_action(
    db: Session,
    action_id: int,
) -> ResolutionAction:
    action = resolution_repository.get_resolution_action_by_id(
        db,
        action_id,
    )

    if action is None:
        raise ValueError("Resolution action not found.")

    return action


def get_resolution_actions_by_ticket(
    db: Session,
    ticket_id: int,
) -> list[ResolutionAction]:
    ticket_service.get_ticket(db, ticket_id)

    return resolution_repository.get_resolution_actions_by_ticket(
        db,
        ticket_id,
    )


def get_resolution_actions(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[ResolutionAction]:
    if skip < 0:
        raise ValueError("skip cannot be negative.")

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100.")

    return resolution_repository.get_resolution_actions(
        db,
        skip=skip,
        limit=limit,
    )


def get_resolution_action_for_update(
    db: Session,
    action_id: int,
) -> ResolutionAction:
    action = resolution_repository.get_resolution_action_for_update(
        db,
        action_id,
    )

    if action is None:
        raise ValueError("Resolution action not found.")

    return action


def execute_resolution_action(
    db: Session,
    action_id: int,
) -> ResolutionAction:
    """Execute an approved action and track execution failures."""

    action = None
    should_record_failure = False

    try:
        action = get_resolution_action_for_update(db, action_id)

        if action.status != "approved":
            raise ValueError(
                "Only approved resolution actions can be executed."
            )

        # Failure tracking begins only after approval is verified.
        should_record_failure = True

        if action.action_type != "update_ticket":
            raise ValueError(
                f"Unsupported resolution action type: {action.action_type}"
            )

        ticket = ticket_repository.get_ticket_for_update(
            db,
            action.ticket_id,
        )

        if ticket is None:
            raise ValueError("Support ticket not found.")

        ticket_update = TicketUpdate.model_validate(
            action.input_data
        )

        update_data = ticket_update.model_dump(exclude_unset=True)

        if not update_data:
            raise ValueError(
                "Ticket update data cannot be empty."
            )

        for field, value in update_data.items():
            setattr(ticket, field, value)

        action.result_data = {
            "success": True,
            "operation": "update_ticket",
            "updated_fields": list(update_data.keys()),
            "ticket_id": ticket.id,
        }

        action.status = "executed"
        action.executed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(action)

        return action

    except Exception as exc:
        db.rollback()

        # Do not record failures for missing or unapproved actions.
        if should_record_failure:
            try:
                failed_action = get_resolution_action_for_update(
                    db,
                    action_id,
                )

                if failed_action.status == "approved":
                    failed_action.status = "failed"
                    failed_action.result_data = {
                        "success": False,
                        "error": str(exc),
                        "error_type": type(exc).__name__,
                    }

                    failed_action.executed_at = datetime.now(
                        timezone.utc
                    )

                    db.commit()

            except Exception:
                db.rollback()

        raise
