
from sqlalchemy.orm import Session

from backend.app.llm.answer_generation_service import (
    AnswerGenerationService,
)
from backend.app.schemas.message import MessageCreate
from backend.app.services import (
    conversation_service,
    message_service,
)
from backend.app.workflows.resolution_workflow import ResolutionWorkflow


class CustomerSupportAgent:
    """Orchestrate customer messages, tools, RAG, and resolutions."""

    def __init__(
        self,
        answer_generation_service: AnswerGenerationService,
        resolution_workflow: ResolutionWorkflow | None = None,
        tool_calling_service=None,
    ):
        self.answer_generation_service = answer_generation_service
        self.resolution_workflow = resolution_workflow
        self.tool_calling_service = tool_calling_service

    async def process_message(
        self,
        db: Session,
        conversation_id: int,
        content: str,
    ) -> dict:
        if not content or not content.strip():
            raise ValueError("Customer message cannot be empty.")

        content = content.strip()

        conversation = conversation_service.get_conversation(
            db,
            conversation_id,
        )

        if conversation.status != "active":
            raise ValueError(
                "Cannot process messages in a closed conversation."
            )

        customer_message = message_service.create_message(
            db,
            MessageCreate(
                conversation_id=conversation_id,
                sender_type="customer",
                content=content,
            ),
        )

        if self.tool_calling_service is not None:
            result = await self.tool_calling_service.process_message(
                db=db,
                ticket_id=conversation.ticket.id,
                ticket_category=conversation.ticket.category,
                customer_message=content,
            )

            answer = result["answer"]
            has_context = result["has_context"]
            sources = result["sources"]
            resolution_action = result["resolution_action"]
            approval_request = result["approval_request"]
            tools_used = result.get("tools_used", [])

            metadata = {
                "has_context": has_context,
                "sources": sources,
                "resolution_proposed": resolution_action is not None,
                "tools_used": tools_used,
            }

            if resolution_action is not None:
                metadata.update({
                    "resolution_action_id": resolution_action["id"],
                    "approval_request_id": approval_request["id"],
                    "approval_status": approval_request["status"],
                })

            agent_message = message_service.create_message(
                db,
                MessageCreate(
                    conversation_id=conversation_id,
                    sender_type="agent",
                    content=answer,
                    message_metadata=metadata,
                ),
            )

            return {
                "conversation_id": conversation_id,
                "customer_message": customer_message,
                "agent_message": agent_message,
                "answer": answer,
                "has_context": has_context,
                "sources": sources,
                "resolution_action": resolution_action,
                "approval_request": approval_request,
                "tools_used": tools_used,
            }

        # Backward-compatible workflow for agents without tool calling.
        resolution_action = None
        approval_request = None

        if self.resolution_workflow is not None:
            workflow_result = (
                await self.resolution_workflow.process_resolution_request(
                    db=db,
                    ticket_id=conversation.ticket.id,
                    customer_message=content,
                )
            )

            proposal = workflow_result["proposal"]

            if proposal.should_propose:
                resolution_action = workflow_result["resolution_action"]
                approval_request = workflow_result["approval_request"]

                answer = (
                    "I've prepared a proposed update to your support ticket. "
                    "It is pending review by a support team member. "
                    "The update will not be applied until it is approved."
                )

                agent_message = message_service.create_message(
                    db,
                    MessageCreate(
                        conversation_id=conversation_id,
                        sender_type="agent",
                        content=answer,
                        message_metadata={
                            "resolution_proposed": True,
                            "resolution_action_id": resolution_action.id,
                            "approval_request_id": approval_request.id,
                            "approval_status": approval_request.status,
                            "tools_used": [],
                        },
                    ),
                )

                return {
                    "conversation_id": conversation_id,
                    "customer_message": customer_message,
                    "agent_message": agent_message,
                    "answer": answer,
                    "has_context": False,
                    "sources": [],
                    "resolution_action": resolution_action,
                    "approval_request": approval_request,
                    "tools_used": [],
                }

        answer_result = await self.answer_generation_service.generate_answer(
            question=content,
            category=conversation.ticket.category,
        )

        agent_message = message_service.create_message(
            db,
            MessageCreate(
                conversation_id=conversation_id,
                sender_type="agent",
                content=answer_result["answer"],
                message_metadata={
                    "has_context": answer_result["has_context"],
                    "sources": answer_result["sources"],
                    "tools_used": [],
                },
            ),
        )

        return {
            "conversation_id": conversation_id,
            "customer_message": customer_message,
            "agent_message": agent_message,
            "answer": answer_result["answer"],
            "has_context": answer_result["has_context"],
            "sources": answer_result["sources"],
            "resolution_action": None,
            "approval_request": None,
            "tools_used": [],
        }
