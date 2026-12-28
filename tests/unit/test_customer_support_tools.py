
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.app.retrieval.search_service import SearchResult
from backend.app.schemas.approval import ApprovalRequestResponse
from backend.app.schemas.resolution import ResolutionActionResponse
from backend.app.schemas.resolution_proposal import ResolutionProposalResponse
from backend.app.schemas.ticket import TicketResponse
from backend.app.tools import (
    get_ticket_details,
    propose_ticket_update,
    search_knowledge_base,
)


def test_get_ticket_details(monkeypatch):
    db = MagicMock()

    ticket = TicketResponse(
        id=5,
        customer_id=2,
        subject="Password reset",
        description="Customer cannot reset password.",
        status="open",
        priority="medium",
        category="account",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    get_ticket = MagicMock(return_value=ticket)

    monkeypatch.setattr(
        "backend.app.tools.customer_support_tools.ticket_service.get_ticket",
        get_ticket,
    )

    result = get_ticket_details(db, 5)

    get_ticket.assert_called_once_with(db, 5)
    assert result["id"] == 5
    assert result["subject"] == "Password reset"
    assert result["status"] == "open"


def test_search_knowledge_base():
    retrieval_service = MagicMock()

    retrieval_service.retrieve.return_value = SimpleNamespace(
        query="password reset",
        has_results=True,
        results=[
            SearchResult(
                document_id=3,
                document_title="Password Reset Guide",
                category="account",
                chunk_index=0,
                content="Follow the password reset instructions.",
                score=0.91,
            )
        ],
    )

    result = search_knowledge_base(
        retrieval_service=retrieval_service,
        query="password reset",
        category="account",
    )

    retrieval_service.retrieve.assert_called_once_with(
        query="password reset",
        limit=5,
        category="account",
        score_threshold=None,
    )

    assert result["has_results"] is True
    assert result["results"][0]["document_id"] == 3
    assert result["results"][0]["score"] == 0.91


@pytest.mark.asyncio
async def test_propose_ticket_update_requires_approval():
    db = MagicMock()
    resolution_workflow = MagicMock()
    resolution_workflow.process_resolution_request = AsyncMock()

    now = datetime.now(timezone.utc)

    proposal = ResolutionProposalResponse(
        should_propose=True,
        action_type="update_ticket",
        description="Update ticket priority to high.",
        input_data={"priority": "high"},
    )

    action = ResolutionActionResponse(
        id=10,
        ticket_id=5,
        action_type="update_ticket",
        description="Update ticket priority to high.",
        status="pending_approval",
        input_data={"priority": "high"},
        result_data=None,
        retry_of_action_id=None,
        created_at=now,
        executed_at=None,
    )

    approval = ApprovalRequestResponse(
        id=20,
        action_id=10,
        status="pending",
        reviewer=None,
        review_comment=None,
        requested_at=now,
        reviewed_at=None,
    )

    resolution_workflow.process_resolution_request.return_value = {
        "proposal": proposal,
        "resolution_action": action,
        "approval_request": approval,
    }

    result = await propose_ticket_update(
        db=db,
        resolution_workflow=resolution_workflow,
        ticket_id=5,
        customer_message="Please change my priority to high.",
    )

    resolution_workflow.process_resolution_request.assert_awaited_once_with(
        db=db,
        ticket_id=5,
        customer_message="Please change my priority to high.",
    )

    assert result["proposal"]["should_propose"] is True
    assert result["resolution_action"]["status"] == "pending_approval"
    assert result["approval_request"]["status"] == "pending"

    # The tool proposes an update; it never executes it.
    assert action.status != "executed"
