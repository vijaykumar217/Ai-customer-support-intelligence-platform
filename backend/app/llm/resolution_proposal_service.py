
from sqlalchemy.orm import Session

from backend.app.llm.groq_client import GroqClient
from backend.app.llm.resolution_prompt_builder import (
    RESOLUTION_SYSTEM_PROMPT,
    ResolutionPromptBuilder,
)
from backend.app.llm.resolution_proposal_parser import (
    parse_resolution_proposal,
)
from backend.app.schemas.resolution_proposal import (
    ResolutionProposalResponse,
)
from backend.app.services import ticket_service


class ResolutionProposalService:

    def __init__(self, groq_client: GroqClient):
        self.groq_client = groq_client

    @staticmethod
    def _normalize(value: object) -> str:
        return " ".join(str(value).strip().casefold().split())

    @classmethod
    def _validate_customer_authorization(
        cls,
        ticket,
        customer_message: str,
        proposal: ResolutionProposalResponse,
    ) -> None:
        """Ensure every proposed change is explicitly requested."""

        if not proposal.should_propose:
            return

        message = cls._normalize(customer_message)

        for field, proposed_value in proposal.input_data.items():
            # The customer must explicitly identify the field.
            if field.casefold() not in message:
                raise ValueError(
                    f"Customer message does not explicitly authorize "
                    f"updating ticket field: {field}."
                )

            # The requested value must appear in the original message.
            normalized_value = cls._normalize(proposed_value)

            if not normalized_value or normalized_value not in message:
                raise ValueError(
                    f"Customer message does not explicitly authorize "
                    f"the proposed value for field: {field}."
                )

            # Reject updates that do not actually change the ticket.
            current_value = getattr(ticket, field)

            if (
                isinstance(current_value, str)
                and isinstance(proposed_value, str)
            ):
                unchanged = (
                    cls._normalize(current_value)
                    == normalized_value
                )
            else:
                unchanged = current_value == proposed_value

            if unchanged:
                raise ValueError(
                    f"Proposed value for {field} already matches "
                    f"the current ticket value."
                )

    async def generate_proposal(
        self,
        db: Session,
        ticket_id: int,
        customer_message: str,
    ) -> ResolutionProposalResponse:

        if not customer_message or not customer_message.strip():
            raise ValueError("Customer message cannot be empty.")

        ticket = ticket_service.get_ticket(db, ticket_id)

        ticket_data = {
            "id": ticket.id,
            "subject": ticket.subject,
            "description": ticket.description,
            "status": ticket.status,
            "priority": ticket.priority,
            "category": ticket.category,
        }

        prompt = ResolutionPromptBuilder.build_prompt(
            ticket_data=ticket_data,
            customer_message=customer_message,
        )

        raw_response = await self.groq_client.generate(
            prompt=prompt,
            system_prompt=RESOLUTION_SYSTEM_PROMPT,
            temperature=0.0,
        )

        proposal = parse_resolution_proposal(raw_response)
        print("\n========== RESOLUTION DEBUG ==========")
        print("CUSTOMER MESSAGE:", customer_message)
        print("TICKET PRIORITY:", ticket.priority)
        print("GROQ RAW RESPONSE:", raw_response)
        print("PARSED PROPOSAL:", proposal.model_dump())
        print("======================================\n")

        self._validate_customer_authorization(
            ticket=ticket,
            customer_message=customer_message,
            proposal=proposal,
        )

        return proposal
