from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.app.agents.tool_calling_service import ToolCallingService


@pytest.fixture
def service():
    return ToolCallingService(
        groq_client=MagicMock(),
        retrieval_service=MagicMock(),
        resolution_workflow=MagicMock(),
    )


def test_get_ticket_details_uses_conversation_ticket_id(service):
    expected = {"id": 5, "subject": "Password reset"}

    with patch(
        "backend.app.agents.tool_calling_service.get_ticket_details",
        return_value=expected,
    ) as get_details:
        result = pytest.importorskip(
            "backend.app.agents.tool_calling_service"
        )

        import asyncio

        actual = asyncio.run(
            service._execute_tool(
                db=MagicMock(),
                tool_name="get_ticket_details",
                arguments={},
                ticket_id=5,
                ticket_category="account",
                customer_message="Please help.",
            )
        )

    get_details.assert_called_once_with(db=get_details.call_args.kwargs["db"], ticket_id=5)
    assert actual == expected


@pytest.mark.asyncio
async def test_search_knowledge_base_uses_ticket_category(service):
    expected = {"query": "password reset", "has_results": True, "results": []}

    with patch(
        "backend.app.agents.tool_calling_service.search_knowledge_base",
        return_value=expected,
    ) as search:
        result = await service._execute_tool(
            db=MagicMock(),
            tool_name="search_knowledge_base",
            arguments={"query": "password reset", "limit": 3},
            ticket_id=5,
            ticket_category="account",
            customer_message="How do I reset my password?",
        )

    search.assert_called_once_with(
        retrieval_service=service.retrieval_service,
        query="password reset",
        limit=3,
        category="account",
    )
    assert result == expected


@pytest.mark.asyncio
async def test_propose_update_uses_original_customer_message(service):
    expected = {
        "proposal": {"should_propose": True},
        "resolution_action": {"id": 10, "status": "pending_approval"},
        "approval_request": {"id": 20, "status": "pending"},
    }

    with patch(
        "backend.app.agents.tool_calling_service.propose_ticket_update",
        new_callable=AsyncMock,
        return_value=expected,
    ) as propose:
        result = await service._execute_tool(
            db=MagicMock(),
            tool_name="propose_ticket_update",
            arguments={},
            ticket_id=5,
            ticket_category="account",
            customer_message="Please change my ticket priority to high.",
        )

    propose.assert_awaited_once_with(
        db=propose.call_args.kwargs["db"],
        resolution_workflow=service.resolution_workflow,
        ticket_id=5,
        customer_message="Please change my ticket priority to high.",
    )
    assert result == expected


@pytest.mark.asyncio
async def test_unknown_tool_is_rejected(service):
    with pytest.raises(ValueError, match="Unknown tool requested"):
        await service._execute_tool(
            db=MagicMock(),
            tool_name="delete_customer",
            arguments={},
            ticket_id=5,
            ticket_category="account",
            customer_message="Please help.",
        )


@pytest.mark.asyncio
async def test_tool_call_loop_returns_final_answer(service):
    service.groq_client.generate_with_tools = AsyncMock(
        side_effect=[
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {
                            "name": "search_knowledge_base",
                            "arguments": '{"query": "password reset"}',
                        },
                    }
                ],
            },
            {
                "role": "assistant",
                "content": "Use the password reset link on the login page.",
            },
        ]
    )

    search_result = {
        "query": "password reset",
        "has_results": True,
        "results": [
            {
                "document_id": 3,
                "document_title": "Password Reset Guide",
                "category": "account",
                "chunk_index": 0,
                "content": "Use the password reset link on the login page.",
                "score": 0.91,
            }
        ],
    }

    with patch(
        "backend.app.agents.tool_calling_service.search_knowledge_base",
        return_value=search_result,
    ):
        result = await service.process_message(
            db=MagicMock(),
            ticket_id=5,
            ticket_category="account",
            customer_message="How do I reset my password?",
        )

    assert result["answer"] == (
        "Use the password reset link on the login page."
    )
    assert result["has_context"] is True
    assert result["sources"] == [
        {
            "document_id": 3,
            "document_title": "Password Reset Guide",
            "category": "account",
        }
    ]
    assert result["resolution_action"] is None
    assert result["approval_request"] is None

    calls = service.groq_client.generate_with_tools.await_args_list
    assert len(calls) == 2

    # The final assistant response is appended after the second Groq call.
    # Therefore, the tool result is the second-to-last message.
    assert calls[1].kwargs["messages"][-2]["role"] == "tool"
    assert calls[1].kwargs["messages"][-2]["tool_call_id"] == "call_1"


@pytest.mark.asyncio
async def test_proposal_response_never_claims_update_was_applied(service):
    service.groq_client.generate_with_tools = AsyncMock(
        return_value={
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_2",
                    "type": "function",
                    "function": {
                        "name": "propose_ticket_update",
                        "arguments": "{}",
                    },
                }
            ],
        }
    )

    proposal_result = {
        "proposal": {"should_propose": True},
        "resolution_action": {
            "id": 10,
            "status": "pending_approval",
        },
        "approval_request": {
            "id": 20,
            "status": "pending",
        },
    }

    with patch(
        "backend.app.agents.tool_calling_service.propose_ticket_update",
        new_callable=AsyncMock,
        return_value=proposal_result,
    ):
        result = await service.process_message(
            db=MagicMock(),
            ticket_id=5,
            ticket_category="account",
            customer_message="Please change my ticket priority to high.",
        )

    assert "pending review" in result["answer"]
    assert "will not be applied until it is approved" in result["answer"]
    assert result["resolution_action"]["status"] == "pending_approval"
    assert result["approval_request"]["status"] == "pending"

@pytest.mark.parametrize(
    "tool_call",
    [
        None,
        {},
        {"id": "call_1"},
        {
            "id": "call_1",
            "type": "function",
            "function": {
                "name": "search_knowledge_base",
                "arguments": "{invalid json",
            },
        },
        {
            "id": "call_1",
            "type": "function",
            "function": {
                "name": "search_knowledge_base",
                "arguments": "[]",
            },
        },
    ],
)
def test_parse_tool_call_rejects_malformed_calls(tool_call):
    with pytest.raises(ValueError):
        ToolCallingService._parse_tool_call(tool_call)


def test_parse_tool_call_accepts_valid_call():
    tool_call = {
        "id": "call_1",
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "arguments": '{"query": "password reset"}',
        },
    }

    result = ToolCallingService._parse_tool_call(tool_call)

    assert result == (
        "call_1",
        "search_knowledge_base",
        {"query": "password reset"},
    )


@pytest.mark.asyncio
async def test_empty_knowledge_search_forces_safe_answer(service):
    service.groq_client.generate_with_tools = AsyncMock(
        side_effect=[
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {
                            "name": "search_knowledge_base",
                            "arguments": '{"query": "refund policy"}',
                        },
                    }
                ],
            },
            {
                "role": "assistant",
                "content": "Refunds are always guaranteed.",
            },
        ]
    )

    with patch(
        "backend.app.agents.tool_calling_service.search_knowledge_base",
        return_value={
            "query": "refund policy",
            "has_results": False,
            "results": [],
        },
    ):
        result = await service.process_message(
            db=MagicMock(),
            ticket_id=5,
            ticket_category="billing",
            customer_message="What is the refund policy?",
        )

    assert result["answer"] == (
        "I do not have enough verified information in the "
        "knowledge base to answer this question accurately."
    )
    assert result["has_context"] is False
    assert result["sources"] == []
