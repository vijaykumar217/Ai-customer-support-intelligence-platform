
from dataclasses import asdict
from typing import Any

from sqlalchemy.orm import Session

from backend.app.retrieval.retrieval_service import RetrievalService
from backend.app.schemas.approval import ApprovalRequestResponse
from backend.app.schemas.resolution import ResolutionActionResponse
from backend.app.schemas.resolution_proposal import ResolutionProposalResponse
from backend.app.schemas.ticket import TicketResponse
from backend.app.services import ticket_service
from backend.app.workflows.resolution_workflow import ResolutionWorkflow


def get_ticket_details(
    db: Session,
    ticket_id: int,
) -> dict[str, Any]:
    """Retrieve the details of an existing support ticket."""

    ticket = ticket_service.get_ticket(db, ticket_id)

    return TicketResponse.model_validate(ticket).model_dump(mode="json")


def search_knowledge_base(
    retrieval_service: RetrievalService,
    query: str,
    limit: int = 5,
    category: str | None = None,
    score_threshold: float | None = None,
) -> dict[str, Any]:
    """Search verified support documentation using semantic retrieval."""

    result = retrieval_service.retrieve(
        query=query,
        limit=limit,
        category=category,
        score_threshold=score_threshold,
    )

    return {
        "query": result.query,
        "has_results": result.has_results,
        "results": [
            asdict(search_result)
            for search_result in result.results
        ],
    }


async def propose_ticket_update(
    db: Session,
    resolution_workflow: ResolutionWorkflow,
    ticket_id: int,
    customer_message: str,
) -> dict[str, Any]:
    """Generate a ticket update proposal requiring human approval."""

    result = await resolution_workflow.process_resolution_request(
        db=db,
        ticket_id=ticket_id,
        customer_message=customer_message,
    )

    proposal = result["proposal"]
    action = result["resolution_action"]
    approval = result["approval_request"]

    return {
        "proposal": ResolutionProposalResponse.model_validate(
            proposal
        ).model_dump(mode="json"),
        "resolution_action": (
            ResolutionActionResponse.model_validate(action).model_dump(
                mode="json"
            )
            if action is not None
            else None
        ),
        "approval_request": (
            ApprovalRequestResponse.model_validate(approval).model_dump(
                mode="json"
            )
            if approval is not None
            else None
        ),
    }
