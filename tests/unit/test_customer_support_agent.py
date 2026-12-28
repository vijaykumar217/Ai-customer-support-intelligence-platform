
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.app.agents.customer_support_agent import CustomerSupportAgent
from backend.app.schemas.message import MessageCreate


@pytest.fixture
def setup_agent():
    answer_generation_service = MagicMock()
    answer_generation_service.generate_answer = AsyncMock()

    agent = CustomerSupportAgent(
        answer_generation_service=answer_generation_service,
    )

    db = MagicMock()

    return agent, db, answer_generation_service

@pytest.fixture
def setup_agent_with_workflow():
    answer_generation_service = MagicMock()
    answer_generation_service.generate_answer = AsyncMock()

    resolution_workflow = MagicMock()
    resolution_workflow.process_resolution_request = AsyncMock()

    agent = CustomerSupportAgent(
        answer_generation_service=answer_generation_service,
        resolution_workflow=resolution_workflow,
    )

    db = MagicMock()

    return agent, db, answer_generation_service, resolution_workflow

@pytest.mark.asyncio
async def test_process_message_success(setup_agent, monkeypatch):
    agent, db, answer_generation_service = setup_agent

    conversation = SimpleNamespace(
        status="active",
        ticket=SimpleNamespace(category="account"),
    )

    customer_message = SimpleNamespace(
        id=1,
        content="How do I reset my password?",
        sender_type="customer",
    )

    agent_message = SimpleNamespace(
        id=2,
        content="Follow the password reset guide.",
        sender_type="agent",
    )

    answer_generation_service.generate_answer.return_value = {
        "answer": "Follow the password reset guide.",
        "has_context": True,
        "sources": [{"document_id": 3, "title": "Password Reset Guide"}],
    }

    get_conversation = MagicMock(return_value=conversation)
    create_message = MagicMock(
        side_effect=[customer_message, agent_message]
    )

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.conversation_service.get_conversation",
        get_conversation,
    )
    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.message_service.create_message",
        create_message,
    )

    result = await agent.process_message(
        db=db,
        conversation_id=10,
        content="  How do I reset my password?  ",
    )

    get_conversation.assert_called_once_with(db, 10)

    answer_generation_service.generate_answer.assert_awaited_once_with(
        question="How do I reset my password?",
        category="account",
    )

    assert create_message.call_count == 2

    first_message = create_message.call_args_list[0].args[1]
    second_message = create_message.call_args_list[1].args[1]

    assert isinstance(first_message, MessageCreate)
    assert first_message.sender_type == "customer"
    assert first_message.content == "How do I reset my password?"

    assert second_message.sender_type == "agent"
    assert second_message.content == "Follow the password reset guide."
    assert second_message.message_metadata == {
    "has_context": True,
    "sources": [
        {"document_id": 3, "title": "Password Reset Guide"}
    ],
    "tools_used": [],
    }

    assert result["conversation_id"] == 10
    assert result["customer_message"] == customer_message
    assert result["agent_message"] == agent_message
    assert result["answer"] == "Follow the password reset guide."
    assert result["has_context"] is True
    assert result["sources"] == [
        {"document_id": 3, "title": "Password Reset Guide"}
    ]


@pytest.mark.asyncio
async def test_process_message_rejects_empty_content(setup_agent):
    agent, db, answer_generation_service = setup_agent

    with pytest.raises(
        ValueError,
        match="Customer message cannot be empty.",
    ):
        await agent.process_message(
            db=db,
            conversation_id=10,
            content="   ",
        )

    answer_generation_service.generate_answer.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_message_rejects_closed_conversation(
    setup_agent,
    monkeypatch,
):
    agent, db, answer_generation_service = setup_agent

    conversation = SimpleNamespace(
        status="closed",
        ticket=SimpleNamespace(category="account"),
    )

    get_conversation = MagicMock(return_value=conversation)
    create_message = MagicMock()

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.conversation_service.get_conversation",
        get_conversation,
    )
    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.message_service.create_message",
        create_message,
    )

    with pytest.raises(
        ValueError,
        match="Cannot process messages in a closed conversation.",
    ):
        await agent.process_message(
            db=db,
            conversation_id=10,
            content="I need help.",
        )

    create_message.assert_not_called()
    answer_generation_service.generate_answer.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_message_handles_missing_context(
    setup_agent,
    monkeypatch,
):
    agent, db, answer_generation_service = setup_agent

    conversation = SimpleNamespace(
        status="active",
        ticket=SimpleNamespace(category="account"),
    )

    customer_message = SimpleNamespace(id=1)
    agent_message = SimpleNamespace(id=2)

    answer_generation_service.generate_answer.return_value = {
        "answer": "I do not have enough verified information to answer this question.",
        "has_context": False,
        "sources": [],
    }

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.conversation_service.get_conversation",
        MagicMock(return_value=conversation),
    )
    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.message_service.create_message",
        MagicMock(side_effect=[customer_message, agent_message]),
    )

    result = await agent.process_message(
        db=db,
        conversation_id=10,
        content="Unknown question",
    )

    assert result["has_context"] is False
    assert result["sources"] == []
    assert result["answer"] == (
        "I do not have enough verified information to answer this question."
    )

@pytest.mark.asyncio
async def test_process_message_creates_pending_approval(
    setup_agent_with_workflow,
    monkeypatch,
):
    agent, db, answer_service, resolution_workflow = (
        setup_agent_with_workflow
    )

    conversation = SimpleNamespace(
        status="active",
        ticket=SimpleNamespace(id=5, category="account"),
    )

    customer_message = SimpleNamespace(id=1)
    agent_message = SimpleNamespace(id=2)

    resolution_action = SimpleNamespace(id=10)
    approval_request = SimpleNamespace(id=20, status="pending")

    proposal = SimpleNamespace(should_propose=True)

    resolution_workflow.process_resolution_request.return_value = {
        "proposal": proposal,
        "resolution_action": resolution_action,
        "approval_request": approval_request,
    }

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.conversation_service.get_conversation",
        MagicMock(return_value=conversation),
    )

    create_message = MagicMock(
        side_effect=[customer_message, agent_message]
    )

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.message_service.create_message",
        create_message,
    )

    result = await agent.process_message(
        db=db,
        conversation_id=10,
        content="Please change my ticket priority to high.",
    )

    resolution_workflow.process_resolution_request.assert_awaited_once_with(
        db=db,
        ticket_id=5,
        customer_message="Please change my ticket priority to high.",
    )

    answer_service.generate_answer.assert_not_awaited()

    assert result["resolution_action"] == resolution_action
    assert result["approval_request"] == approval_request
    assert result["has_context"] is False
    assert result["sources"] == []
    assert "pending review" in result["answer"]

    second_message = create_message.call_args_list[1].args[1]

    assert second_message.sender_type == "agent"
    assert second_message.message_metadata["resolution_proposed"] is True
    assert second_message.message_metadata["resolution_action_id"] == 10
    assert second_message.message_metadata["approval_request_id"] == 20


@pytest.mark.asyncio
async def test_process_message_falls_back_to_rag_when_no_proposal(
    setup_agent_with_workflow,
    monkeypatch,
):
    agent, db, answer_service, resolution_workflow = (
        setup_agent_with_workflow
    )

    conversation = SimpleNamespace(
        status="active",
        ticket=SimpleNamespace(id=5, category="account"),
    )

    resolution_workflow.process_resolution_request.return_value = {
        "proposal": SimpleNamespace(should_propose=False),
        "resolution_action": None,
        "approval_request": None,
    }

    answer_service.generate_answer.return_value = {
        "answer": "Follow the password reset guide.",
        "has_context": True,
        "sources": [{"document_id": 3, "title": "Password Reset Guide"}],
    }

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.conversation_service.get_conversation",
        MagicMock(return_value=conversation),
    )

    customer_message = SimpleNamespace(id=1)
    agent_message = SimpleNamespace(id=2)

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.message_service.create_message",
        MagicMock(side_effect=[customer_message, agent_message]),
    )

    result = await agent.process_message(
        db=db,
        conversation_id=10,
        content="How do I reset my password?",
    )

    answer_service.generate_answer.assert_awaited_once_with(
        question="How do I reset my password?",
        category="account",
    )

    assert result["answer"] == "Follow the password reset guide."
    assert result["resolution_action"] is None
    assert result["approval_request"] is None
    assert result["has_context"] is True


@pytest.mark.asyncio
async def test_process_message_propagates_resolution_workflow_error(
    setup_agent_with_workflow,
    monkeypatch,
):
    agent, db, answer_service, resolution_workflow = (
        setup_agent_with_workflow
    )

    conversation = SimpleNamespace(
        status="active",
        ticket=SimpleNamespace(id=5, category="account"),
    )

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.conversation_service.get_conversation",
        MagicMock(return_value=conversation),
    )

    monkeypatch.setattr(
        "backend.app.agents.customer_support_agent.message_service.create_message",
        MagicMock(),
    )

    resolution_workflow.process_resolution_request.side_effect = RuntimeError(
        "Resolution service unavailable."
    )

    with pytest.raises(
        RuntimeError,
        match="Resolution service unavailable.",
    ):
        await agent.process_message(
            db=db,
            conversation_id=10,
            content="Please update my ticket.",
        )

    answer_service.generate_answer.assert_not_awaited()
