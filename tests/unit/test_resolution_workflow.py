
from types import SimpleNamespace
from unittest.mock import MagicMock, AsyncMock

import pytest

from backend.app.workflows.resolution_workflow import ResolutionWorkflow
from backend.app.schemas.resolution_proposal import (
    ResolutionProposalResponse,
)


@pytest.mark.asyncio
async def test_workflow_creates_action_and_approval(monkeypatch):
    proposal = ResolutionProposalResponse(
        should_propose=True,
        action_type="update_ticket",
        description="Increase ticket priority.",
        input_data={"priority": "high"},
    )

    proposal_service = MagicMock()
    proposal_service.generate_proposal = AsyncMock(return_value=proposal)

    action = SimpleNamespace(id=10)
    approval_request = SimpleNamespace(id=20)

    create_action = MagicMock(return_value=action)
    create_approval = MagicMock(return_value=approval_request)

    monkeypatch.setattr(
        "backend.app.workflows.resolution_workflow.resolution_service.create_resolution_action",
        create_action,
    )
    monkeypatch.setattr(
        "backend.app.workflows.resolution_workflow.approval_service.create_approval_request",
        create_approval,
    )

    db = MagicMock()
    workflow = ResolutionWorkflow(proposal_service)

    result = await workflow.process_resolution_request(
        db=db,
        ticket_id=1,
        customer_message="Please change my ticket priority to high.",
    )

    assert result["proposal"] == proposal
    assert result["resolution_action"] == action
    assert result["approval_request"] == approval_request

    create_action.assert_called_once_with(
        db=db,
        ticket_id=1,
        action_type="update_ticket",
        description="Increase ticket priority.",
        input_data={"priority": "high"},
        commit=False,
    )

    create_approval.assert_called_once_with(
        db=db,
        action_id=10,
        commit=False,
    )

    db.commit.assert_called_once()
    db.rollback.assert_not_called()


@pytest.mark.asyncio
async def test_workflow_does_not_create_action_without_proposal(monkeypatch):
    proposal = ResolutionProposalResponse(
        should_propose=False,
        action_type=None,
        description="",
        input_data={},
    )

    proposal_service = MagicMock()
    proposal_service.generate_proposal = AsyncMock(return_value=proposal)

    create_action = MagicMock()
    create_approval = MagicMock()

    monkeypatch.setattr(
        "backend.app.workflows.resolution_workflow.resolution_service.create_resolution_action",
        create_action,
    )
    monkeypatch.setattr(
        "backend.app.workflows.resolution_workflow.approval_service.create_approval_request",
        create_approval,
    )

    db = MagicMock()
    workflow = ResolutionWorkflow(proposal_service)

    result = await workflow.process_resolution_request(
        db=db,
        ticket_id=1,
        customer_message="I have a general question.",
    )

    assert result["proposal"] == proposal
    assert result["resolution_action"] is None
    assert result["approval_request"] is None

    create_action.assert_not_called()
    create_approval.assert_not_called()
    db.commit.assert_not_called()
    db.rollback.assert_not_called()


@pytest.mark.asyncio
async def test_workflow_rolls_back_when_approval_creation_fails(monkeypatch):
    proposal = ResolutionProposalResponse(
        should_propose=True,
        action_type="update_ticket",
        description="Increase ticket priority.",
        input_data={"priority": "high"},
    )

    proposal_service = MagicMock()
    proposal_service.generate_proposal = AsyncMock(return_value=proposal)

    db = MagicMock()
    action = SimpleNamespace(id=10)

    create_action = MagicMock(return_value=action)
    create_approval = MagicMock(
        side_effect=RuntimeError("Approval creation failed.")
    )

    monkeypatch.setattr(
        "backend.app.workflows.resolution_workflow.resolution_service.create_resolution_action",
        create_action,
    )
    monkeypatch.setattr(
        "backend.app.workflows.resolution_workflow.approval_service.create_approval_request",
        create_approval,
    )

    workflow = ResolutionWorkflow(proposal_service)

    with pytest.raises(RuntimeError, match="Approval creation failed"):
        await workflow.process_resolution_request(
            db=db,
            ticket_id=1,
            customer_message="Please change my ticket priority to high.",
        )

    create_action.assert_called_once()
    create_approval.assert_called_once()

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
