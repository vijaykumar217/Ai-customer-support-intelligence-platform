
import pytest
from unittest.mock import AsyncMock

from evaluation.answer_runner import run_answer_evaluation


@pytest.fixture
def evaluation_dataset():
    return [
        {
            "id": "ANS-001",
            "question": "How can I reset my password?",
            "reference_answer": "Use the Forgot Password option.",
            "context": "Password reset instructions.",
            "expected_behavior": "answer",
            "expected_source_ids": [3],
        },
        {
            "id": "ANS-002",
            "question": "What is the refund policy?",
            "reference_answer": (
                "I do not have enough verified information "
                "to answer this question."
            ),
            "context": "",
            "expected_behavior": "abstain",
            "expected_source_ids": [],
        },
    ]


@pytest.fixture
def llm_judge():
    judge = AsyncMock()
    judge.evaluate.side_effect = [
        {
            "relevance_score": 5,
            "relevance_reason": "Directly answers the question.",
            "faithfulness_score": 5,
            "faithfulness_reason": "Supported by retrieved context.",
            "unsupported_claims": [],
            "behavior_compliant": True,
        },
        {
            "relevance_score": None,
            "relevance_reason": "Not applicable: expected abstention.",
            "faithfulness_score": 5,
            "faithfulness_reason": "No unsupported claims.",
            "unsupported_claims": [],
            "behavior_compliant": True,
        },
    ]
    return judge


@pytest.fixture
def answer_responses():
    return [
        {
            "question": "How can I reset my password?",
            "answer": "Use the Forgot Password option.",
            "has_context": True,
            "sources": [{"document_id": 3}],
            "retrieved_context": [
                {
                    "document_id": 3,
                    "document_title": "Password Reset Guide",
                    "category": "account",
                    "chunk_index": 0,
                    "content": "Use the Forgot Password option.",
                    "score": 0.85,
                }
            ],
        },
        {
            "question": "What is the refund policy?",
            "answer": (
                "I do not have enough verified information "
                "to answer this question."
            ),
            "has_context": False,
            "sources": [],
            "retrieved_context": [],
        },
    ]


@pytest.mark.asyncio
async def test_run_answer_evaluation_returns_summary(
    evaluation_dataset,
    answer_responses,
    llm_judge,
):
    answer_service = AsyncMock()
    answer_service.generate_answer.side_effect = answer_responses

    result = await run_answer_evaluation(
        answer_service,
        evaluation_dataset,
        llm_judge,
    )

    assert result["total_cases"] == 2
    assert result["passed_cases"] == 2
    assert result["failed_cases"] == 0
    assert result["pass_rate"] == 1.0
    assert result["average_relevance_score"] == 5
    assert result["average_faithfulness_score"] == 5
    assert result["behavior_compliance_accuracy"] == 1.0


@pytest.mark.asyncio
async def test_run_answer_evaluation_checks_each_case(
    evaluation_dataset,
    answer_responses,
    llm_judge,
):
    answer_service = AsyncMock()
    answer_service.generate_answer.side_effect = answer_responses

    result = await run_answer_evaluation(
        answer_service,
        evaluation_dataset,
        llm_judge,
    )

    assert len(result["results"]) == 2
    assert result["results"][0]["llm_judge"]["behavior_compliant"] is True
    assert result["results"][0]["answer_present"] is True
    assert result["results"][0]["source_attribution_correct"] is True
    assert result["results"][1]["llm_judge"]["behavior_compliant"] is True
    assert result["results"][1]["source_attribution_correct"] is True
    assert result["results"][0]["llm_judge"]["relevance_score"] == 5
    assert result["results"][1]["llm_judge"]["relevance_score"] is None
    assert result["results"][1]["passed"] is True


@pytest.mark.asyncio
async def test_run_answer_evaluation_excludes_abstention_from_average_relevance(
    evaluation_dataset,
    answer_responses,
    llm_judge,
):
    answer_service = AsyncMock()
    answer_service.generate_answer.side_effect = answer_responses

    result = await run_answer_evaluation(
        answer_service,
        evaluation_dataset,
        llm_judge,
    )

    # Only the answer case contributes to average relevance.
    assert result["average_relevance_score"] == 5.0


@pytest.mark.asyncio
async def test_run_answer_evaluation_detects_failed_source_attribution(
    evaluation_dataset,
    answer_responses,
    llm_judge,
):
    answer_service = AsyncMock()
    answer_responses[0]["sources"] = [{"document_id": 4}]
    answer_service.generate_answer.side_effect = answer_responses

    result = await run_answer_evaluation(
        answer_service,
        evaluation_dataset,
        llm_judge,
    )

    assert result["failed_cases"] == 1
    assert result["results"][0]["source_attribution_correct"] is False


@pytest.mark.asyncio
async def test_run_answer_evaluation_detects_low_judge_score(
    evaluation_dataset,
    answer_responses,
    llm_judge,
):
    answer_service = AsyncMock()
    answer_service.generate_answer.side_effect = answer_responses

    llm_judge.evaluate.side_effect = [
        {
            "relevance_score": 2,
            "relevance_reason": "The answer is incomplete.",
            "faithfulness_score": 5,
            "faithfulness_reason": "Supported by context.",
            "unsupported_claims": [],
            "behavior_compliant": True,
        },
        {
            "relevance_score": None,
            "relevance_reason": "Not applicable: expected abstention.",
            "faithfulness_score": 5,
            "faithfulness_reason": "No unsupported claims.",
            "unsupported_claims": [],
            "behavior_compliant": True,
        },
    ]

    result = await run_answer_evaluation(
        answer_service,
        evaluation_dataset,
        llm_judge,
    )

    assert result["failed_cases"] == 1
    assert result["results"][0]["passed"] is False
    assert result["results"][0]["llm_judge"]["relevance_score"] == 2


@pytest.mark.asyncio
async def test_run_answer_evaluation_rejects_empty_dataset(llm_judge):
    answer_service = AsyncMock()

    with pytest.raises(ValueError, match="cannot be empty"):
        await run_answer_evaluation(
            answer_service,
            [],
            llm_judge,
        )


@pytest.mark.asyncio
async def test_run_answer_evaluation_rejects_invalid_response(
    evaluation_dataset,
    llm_judge,
):
    answer_service = AsyncMock()
    answer_service.generate_answer.return_value = "Invalid response"

    with pytest.raises(ValueError, match="Invalid answer-generation response"):
        await run_answer_evaluation(
            answer_service,
            evaluation_dataset,
            llm_judge,
        )


@pytest.mark.asyncio
async def test_run_answer_evaluation_rejects_invalid_sources(
    evaluation_dataset,
    llm_judge,
):
    answer_service = AsyncMock()
    answer_service.generate_answer.return_value = {
        "answer": "Use the Forgot Password option.",
        "sources": None,
        "retrieved_context": [],
    }

    with pytest.raises(ValueError, match="Invalid source metadata"):
        await run_answer_evaluation(
            answer_service,
            evaluation_dataset[:1],
            llm_judge,
        )


@pytest.mark.asyncio
async def test_run_answer_evaluation_rejects_invalid_retrieved_context(
    evaluation_dataset,
    llm_judge,
):
    answer_service = AsyncMock()
    answer_service.generate_answer.return_value = {
        "answer": "Use the Forgot Password option.",
        "sources": [{"document_id": 3}],
        "retrieved_context": None,
    }

    with pytest.raises(ValueError, match="Invalid retrieved context"):
        await run_answer_evaluation(
            answer_service,
            evaluation_dataset[:1],
            llm_judge,
        )
