
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.app.llm.answer_generation_service import (
    AnswerGenerationService,
)
from backend.app.retrieval.search_service import SearchResult
from backend.app.retrieval.retrieval_service import RetrievalResponse


@pytest.fixture
def retrieved_chunk():
    return SearchResult(
        document_id=1,
        document_title="Customer Password Reset Guide",
        category="account",
        chunk_index=0,
        content=(
            "Open the login page and click Forgot Password. "
            "Enter your registered email address."
        ),
        score=0.85,
    )


@pytest.fixture
def retrieval_service(retrieved_chunk):
    service = MagicMock()

    service.retrieve.return_value = RetrievalResponse(
        query="How can I reset my password?",
        results=[retrieved_chunk],
        has_results=True,
    )

    return service


@pytest.fixture
def groq_client():
    client = MagicMock()
    client.generate = AsyncMock(
        return_value=(
            "Open the login page and click Forgot Password "
            "to reset your password."
        )
    )
    return client


@pytest.fixture
def answer_service(retrieval_service, groq_client):
    return AnswerGenerationService(
        retrieval_service=retrieval_service,
        groq_client=groq_client,
    )


@pytest.mark.asyncio
async def test_generate_answer_returns_answer_and_sources(
    answer_service,
):
    result = await answer_service.generate_answer(
        question="How can I reset my password?"
    )

    assert result["question"] == "How can I reset my password?"
    assert "Forgot Password" in result["answer"]
    assert result["has_context"] is True
    assert len(result["sources"]) == 1
    assert (
        result["sources"][0]["document_title"]
        == "Customer Password Reset Guide"
    )


@pytest.mark.asyncio
async def test_generate_answer_calls_retrieval_service(
    answer_service,
    retrieval_service,
):
    await answer_service.generate_answer(
        question="How can I reset my password?",
        limit=3,
        category="account",
        score_threshold=0.7,
    )

    retrieval_service.retrieve.assert_called_once_with(
        query="How can I reset my password?",
        limit=3,
        category="account",
        score_threshold=0.7,
    )


@pytest.mark.asyncio
async def test_generate_answer_calls_groq_client(
    answer_service,
    groq_client,
):
    await answer_service.generate_answer(
        question="How can I reset my password?"
    )

    groq_client.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_generate_answer_handles_no_retrieved_context(
    retrieval_service,
    groq_client,
):
    retrieval_service.retrieve.return_value = RetrievalResponse(
        query="Unknown question",
        results=[],
        has_results=False,
    )

    service = AnswerGenerationService(
        retrieval_service=retrieval_service,
        groq_client=groq_client,
    )

    result = await service.generate_answer(
        question="Unknown question"
    )

    assert result["has_context"] is False
    assert result["sources"] == []
    assert (
        result["answer"]
        == "I do not have enough verified information "
        "to answer this question."
    )

    groq_client.generate.assert_not_awaited()


@pytest.mark.asyncio
async def test_generate_answer_rejects_empty_question(
    answer_service,
    retrieval_service,
    groq_client,
):
    with pytest.raises(
        ValueError,
        match="Customer question cannot be empty",
    ):
        await answer_service.generate_answer("   ")

    retrieval_service.retrieve.assert_not_called()
    groq_client.generate.assert_not_awaited()


@pytest.mark.asyncio
async def test_generate_answer_propagates_groq_error(
    answer_service,
    groq_client,
):
    groq_client.generate.side_effect = RuntimeError(
        "Groq API request timed out."
    )

    with pytest.raises(
        RuntimeError,
        match="Groq API request timed out",
    ):
        await answer_service.generate_answer(
            question="How can I reset my password?"
        )
