
from datetime import datetime
from typing import Any

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base


class ResolutionAction(Base):
    """Database model representing an AI-proposed resolution action."""

    __tablename__ = "resolution_actions"
    __table_args__ = (
        Index(
            "uq_resolution_actions_retry_of_action_id",
            "retry_of_action_id",
            unique=True,
            postgresql_where=text(
                "retry_of_action_id IS NOT NULL"
            ),
        ),
        Index(
            "uq_resolution_actions_active_ticket_type_input",
            "ticket_id",
            "action_type",
            "input_data",
            unique=True,
            postgresql_where=text(
                "status IN ('proposed', 'pending_approval', 'approved')"
            ),
        ),
    )
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("support_tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    action_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="proposed",
        nullable=False,
        index=True,
    )

    input_data: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    result_data: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    retry_of_action_id: Mapped[int | None] = mapped_column(
    ForeignKey(
        "resolution_actions.id",
        ondelete="SET NULL",
        name="fk_resolution_actions_retry_of_action_id",
    ),
    nullable=True,
    index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    executed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    ticket: Mapped["SupportTicket"] = relationship(
        back_populates="resolution_actions",
    )

    approval_requests: Mapped[list["ApprovalRequest"]] = relationship(
        back_populates="action",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    retry_of_action: Mapped["ResolutionAction | None"] = relationship(
        "ResolutionAction",
        remote_side="ResolutionAction.id",
        back_populates="retry_attempts",
    )

    retry_attempts: Mapped[list["ResolutionAction"]] = relationship(
        "ResolutionAction",
        back_populates="retry_of_action",
    )
