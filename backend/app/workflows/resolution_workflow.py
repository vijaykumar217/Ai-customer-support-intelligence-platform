
from sqlalchemy.orm import Session

from backend.app.llm.resolution_proposal_service import (
    ResolutionProposalService,
)
from backend.app.services import approval_service, resolution_service


class ResolutionWorkflow:

    def __init__(
        self,
        resolution_proposal_service: ResolutionProposalService,
    ):
        self.resolution_proposal_service = resolution_proposal_service

    async def process_resolution_request(
        self,
        db: Session,
        ticket_id: int,
        customer_message: str,
    ) -> dict:

        proposal = await self.resolution_proposal_service.generate_proposal(
            db=db,
            ticket_id=ticket_id,
            customer_message=customer_message,
        )

        if not proposal.should_propose:
            return {
                "proposal": proposal,
                "resolution_action": None,
                "approval_request": None,
            }

        try:
            action = resolution_service.create_resolution_action(
                db=db,
                ticket_id=ticket_id,
                action_type=proposal.action_type,
                description=proposal.description,
                input_data=proposal.input_data,
                commit=False,
            )

            approval_request = approval_service.create_approval_request(
                db=db,
                action_id=action.id,
                commit=False,
            )

            # Persist both records in one transaction.
            db.commit()
            db.refresh(action)
            db.refresh(approval_request)

            return {
                "proposal": proposal,
                "resolution_action": action,
                "approval_request": approval_request,
            }

        except Exception:
            db.rollback()
            raise
