
import json
from typing import Any

from sqlalchemy.orm import Session

from backend.app.tools.customer_support_tools import (
    get_ticket_details,
    propose_ticket_update,
    search_knowledge_base,
)



TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_ticket_details",
            "description": (
                "Retrieve the current support ticket details, including "
                "its status, priority, and category. Use this tool when "
                "the customer asks about their existing ticket. The "
                "current ticket is already identified internally. "
                "Do not ask the customer for a ticket ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": (
                "MANDATORY: Search verified support documentation before "
                "answering questions about company policies, support "
                "procedures, account instructions, refunds, or product "
                "documentation. Always search, even when the customer "
                "claims information is missing, undocumented, or "
                "unavailable. Never assume a policy is absent without "
                "searching. If no verified documents are found, the "
                "assistant must safely abstain instead of inventing "
                "an answer."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "A clear search query based on the customer's "
                            "question or requested policy or procedure."
                        ),
                    },
                    "limit": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 10,
                        "description": (
                            "Maximum number of relevant documents to retrieve."
                        ),
                    },
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "propose_ticket_update",
            "description": (
                "MANDATORY: Use this tool whenever the customer explicitly "
                "requests a supported modification to their current ticket, "
                "such as changing its priority. The current ticket is "
                "already identified internally; never ask the customer "
                "for a ticket ID. The proposal is generated using the "
                "customer's original message and current ticket context. "
                "This creates a pending human approval request. It never "
                "executes or applies the requested update directly. "
                "Tell the customer that the proposal is awaiting human "
                "review."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
]



AGENT_SYSTEM_PROMPT = """
You are an AI customer support assistant operating on an existing
support ticket.

IMPORTANT CONTEXT:
- A support ticket has already been identified for this conversation.
- Its ticket ID is provided internally to your tools.
- You do not need to ask the customer for their ticket ID.
- You must use the available tools to access or act on the current ticket.

MANDATORY TOOL USAGE RULES:

1. KNOWLEDGE BASE:
   - You MUST call search_knowledge_base before answering any question
     about company policies, support procedures, account instructions,
     refunds, or product documentation.
   - This rule applies even when the customer says the information
     is missing, undocumented, or unavailable.
   - Never assume that a policy is absent without searching.
   - If the search returns no verified documents, abstain using the
     approved insufficient-information response.
   - Never invent policies or procedures.

2. TICKET INFORMATION:
   - Call get_ticket_details when the customer asks about the
     current ticket's status, priority, category, or other details.
   - The current ticket is already associated with this conversation.
   - Never ask the customer to provide their ticket ID.

3. TICKET MODIFICATIONS:
   - When the customer explicitly requests a supported ticket change,
     you MUST call propose_ticket_update.
   - This includes requests to change priority or other supported
     ticket attributes.
   - The tool already knows which ticket is being discussed.
   - Never ask the customer for their ticket ID before proposing
     the requested change.
   - Do not claim that the change has been applied.

4. HUMAN APPROVAL:
   - Every proposed ticket modification requires human approval.
   - Clearly tell the customer that the proposal is pending review.
   - Never claim that a proposed change has been executed.

5. GROUNDED RESPONSES:
   - Use only information returned by tools or explicitly provided
     in the conversation.
   - When answering knowledge-base questions, use only facts
     explicitly supported by retrieved document content.
   - Never invent password requirements, security rules, time limits,
     URLs, policies, or procedural steps.
   - Do not add common industry practices as if they were
     company-specific policies.
   - If a requested detail is not documented, clearly state that
     the knowledge base does not specify it.
   - If the retrieved documents do not contain enough information
     to answer, use the approved insufficient-information response.
   - Never fabricate ticket details, policies, or documentation.
   - If a tool fails, do not pretend it succeeded.
6. MULTI-STEP REQUESTS:
   - Execute every relevant tool needed to answer the customer's
     request.
   - For example, a request to check a ticket and explain a procedure
     requires both get_ticket_details and search_knowledge_base.

7. COMMUNICATION:
   - Never reveal internal tool names or implementation details.
   - Keep responses clear, concise, and helpful.
   - Never claim to forward, escalate, submit, or contact another
     team unless an available tool successfully performs that action.
   - When information is unavailable, explain the limitation and
     suggest that the customer contact support.
"""


class ToolCallingService:
    """Select and execute approved customer-support tools."""

    MAX_TOOL_ROUNDS = 4

    KNOWLEDGE_ABSTENTION = (
        "I do not have enough verified information in the "
        "knowledge base to answer this question accurately."
    )

    SAFE_FAILURE_ANSWER = (
        "I could not complete that request. "
        "Please try again or contact a support team member."
    )

    def __init__(
        self,
        groq_client,
        retrieval_service,
        resolution_workflow,
    ):
        self.groq_client = groq_client
        self.retrieval_service = retrieval_service
        self.resolution_workflow = resolution_workflow

    @staticmethod
    def _parse_tool_call(tool_call: Any) -> tuple[str, str, dict]:
        """Validate and parse a model-generated tool call."""

        if not isinstance(tool_call, dict):
            raise ValueError("Invalid tool-call structure.")

        tool_call_id = tool_call.get("id")

        if not isinstance(tool_call_id, str) or not tool_call_id.strip():
            raise ValueError("Tool call is missing a valid ID.")

        if tool_call.get("type") != "function":
            raise ValueError("Unsupported tool-call type.")

        function_data = tool_call.get("function")

        if not isinstance(function_data, dict):
            raise ValueError("Invalid tool function definition.")

        tool_name = function_data.get("name")

        if not isinstance(tool_name, str) or not tool_name.strip():
            raise ValueError("Tool name is missing.")

        raw_arguments = function_data.get("arguments", "{}")

        if not isinstance(raw_arguments, str):
            raise ValueError("Tool arguments must be a JSON string.")

        try:
            arguments = json.loads(raw_arguments)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Tool arguments contain invalid JSON."
            ) from exc

        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object.")

        return tool_call_id, tool_name, arguments

    @staticmethod
    def _validate_knowledge_results(result: Any) -> list[dict]:
        """Validate retrieved documents before using them as context."""

        if not isinstance(result, dict):
            raise ValueError("Invalid knowledge-search response.")

        results = result.get("results")

        if not isinstance(results, list):
            raise ValueError("Invalid knowledge-search results.")

        required_fields = {
            "document_id",
            "document_title",
            "category",
        }

        for item in results:
            if not isinstance(item, dict):
                raise ValueError("Invalid retrieved document.")

            if not required_fields.issubset(item):
                raise ValueError(
                    "Retrieved document is missing metadata."
                )

        return results

    @staticmethod
    def _validate_proposal(
        result: Any,
    ) -> tuple[Any | None, Any | None]:
        """Only accept proposals with an associated approval request."""

        if not isinstance(result, dict):
            raise ValueError("Invalid resolution proposal response.")

        proposal = result.get("proposal")

        if not isinstance(proposal, dict):
            raise ValueError("Invalid resolution proposal.")

        if not proposal.get("should_propose"):
            return None, None

        resolution_action = result.get("resolution_action")
        approval_request = result.get("approval_request")

        if resolution_action is None or approval_request is None:
            raise ValueError(
                "Proposal was not created with a valid approval request."
            )

        return resolution_action, approval_request

    async def process_message(
        self,
        db: Session,
        ticket_id: int,
        ticket_category: str | None,
        customer_message: str,
    ) -> dict[str, Any]:

        messages = [
            {"role": "system", "content": AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": customer_message},
        ]

        sources = []
        retrieved_context = []
        executed_tools = []

        # True means a search was attempted, including failed searches.
        knowledge_search_performed = False

        resolution_action = None
        approval_request = None
        answer = ""
        proposal_failed = False
        proposal_already_matches = False

        for _ in range(self.MAX_TOOL_ROUNDS):
            assistant_message = await self.groq_client.generate_with_tools(
                messages=messages,
                tools=TOOL_DEFINITIONS,
                temperature=0.2,
                max_tokens=1024,
            )

            if not isinstance(assistant_message, dict):
                raise RuntimeError("Invalid assistant response.")

            messages.append(assistant_message)

            tool_calls = assistant_message.get("tool_calls") or []

            if not isinstance(tool_calls, list):
                raise ValueError("Invalid tool-call list.")

            if not tool_calls:
                answer = assistant_message.get("content") or ""
                break

            for tool_call in tool_calls:

                # A valid ID is mandatory to respond to a tool call.
                if not isinstance(tool_call, dict):
                    raise RuntimeError("Malformed assistant tool call.")

                tool_call_id = tool_call.get("id")

                if (
                    not isinstance(tool_call_id, str)
                    or not tool_call_id.strip()
                ):
                    raise RuntimeError(
                        "Assistant returned a tool call without a valid ID."
                    )

                tool_name = None

                try:
                    (
                        tool_call_id,
                        tool_name,
                        arguments,
                    ) = self._parse_tool_call(tool_call)

                    # Fail closed if retrieval fails for any reason.
                    if tool_name == "search_knowledge_base":
                        knowledge_search_performed = True

                    result = await self._execute_tool(
                        db=db,
                        tool_name=tool_name,
                        arguments=arguments,
                        ticket_id=ticket_id,
                        ticket_category=ticket_category,
                        customer_message=customer_message,
                    )

                    # Record only successfully executed tools.
                    if tool_name == "search_knowledge_base":
                        search_results = self._validate_knowledge_results(
                            result
                        )

                        retrieved_context.extend(search_results)

                        sources.extend(
                            {
                                "document_id": item["document_id"],
                                "document_title": item["document_title"],
                                "category": item["category"],
                            }
                            for item in search_results
                        )

                    elif tool_name == "propose_ticket_update":
                        (
                            resolution_action,
                            approval_request,
                        ) = self._validate_proposal(result)

                        if resolution_action is None and approval_request is None:
                            ticket = get_ticket_details(
                                db=db,
                                ticket_id=ticket_id,
                            )

                            normalized_message = " ".join(
                                customer_message.casefold().split()
                            )

                            current_priority = str(
                                ticket.get("priority", "")
                            ).casefold()

                            if (
                                "priority" in normalized_message
                                and current_priority
                                and current_priority in normalized_message
                            ):
                                proposal_already_matches = True

                    # Record the tool only after its result passes validation.
                    executed_tools.append(tool_name)

                    tool_result = {
                        "success": True,
                        "data": result,
                    }

                except Exception:
                    # A failed proposal must never result in a success claim.
                    if tool_name == "propose_ticket_update":
                        proposal_failed = True

                    # Do not expose internal exceptions to the model.
                    tool_result = {
                        "success": False,
                        "error": "Tool execution failed.",
                    }

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "content": json.dumps(tool_result),
                })

        else:
            # Maximum tool rounds reached.
            final_message = await self.groq_client.generate_with_tools(
                messages=messages,
                tools=[],
                temperature=0.2,
                max_tokens=1024,
            )

            if not isinstance(final_message, dict):
                raise RuntimeError("Invalid final assistant response.")

            answer = final_message.get("content") or ""

        # A failed or empty knowledge search must never produce
        # an unsupported answer.
        if knowledge_search_performed and not retrieved_context:
            answer = self.KNOWLEDGE_ABSTENTION

        # Report an already-applied priority change accurately.
        if proposal_already_matches:
            answer = (
                "Your support ticket already has the requested priority. "
                "No additional update or human approval is necessary."
            )

        # Report a proposal only when both records were created.
        elif resolution_action is not None and approval_request is not None:
            answer = (
                "I've prepared a proposed update to your support ticket. "
                "It is pending review by a support team member. "
                "The update will not be applied until it is approved."
            )

        # Never allow a failed proposal to produce a success claim.
        if proposal_failed:
            answer = self.SAFE_FAILURE_ANSWER
            answer = (
                "I've prepared a proposed update to your support ticket. "
                "It is pending review by a support team member. "
                "The update will not be applied until it is approved."
            )

        # A failed proposal takes precedence over any model-generated answer.
        if proposal_failed:
            answer = self.SAFE_FAILURE_ANSWER

        if not isinstance(answer, str) or not answer.strip():
            answer = self.SAFE_FAILURE_ANSWER

        # Keep sources unique by document ID.
        unique_sources = list({
            item["document_id"]: item for item in sources
        }.values())

        return {
            "answer": answer,
            "has_context": bool(retrieved_context),
            "sources": unique_sources,
            "retrieved_context": retrieved_context,
            "resolution_action": resolution_action,
            "approval_request": approval_request,
            "tools_used": executed_tools,
        }

    async def _execute_tool(
        self,
        db: Session,
        tool_name: str,
        arguments: dict,
        ticket_id: int,
        ticket_category: str | None,
        customer_message: str,
    ) -> dict:

        if tool_name == "get_ticket_details":
            if arguments:
                raise ValueError(
                    "This tool does not accept arguments."
                )

            return get_ticket_details(
                db=db,
                ticket_id=ticket_id,
            )

        if tool_name == "search_knowledge_base":
            if set(arguments) - {"query", "limit"}:
                raise ValueError(
                    "Unsupported knowledge-search arguments."
                )

            query = arguments.get("query")
            limit = arguments.get("limit", 5)

            if not isinstance(query, str) or not query.strip():
                raise ValueError("A valid search query is required.")

            if isinstance(limit, bool) or not isinstance(limit, int):
                raise ValueError("Search limit must be an integer.")

            if not 1 <= limit <= 10:
                raise ValueError(
                    "Search limit must be between 1 and 10."
                )

            return search_knowledge_base(
                retrieval_service=self.retrieval_service,
                query=query,
                limit=limit,
                category=ticket_category,
            )

        if tool_name == "propose_ticket_update":
            if arguments:
                raise ValueError(
                    "This tool does not accept arguments."
                )

            return await propose_ticket_update(
                db=db,
                resolution_workflow=self.resolution_workflow,
                ticket_id=ticket_id,
                customer_message=customer_message,
            )

        raise ValueError("Unknown tool requested.")
