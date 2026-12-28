
import json

import pytest

from evaluation.llm_judge import LLMJudge


class MockGroqClient:
    def __init__(self, response):
        self.response = response
        self.call_count = 0

    async def generate(self, **kwargs):
        self.call_count += 1
        return self.response


def valid_judge_response():
    return {
        "relevance_score": 5,
        "relevance_reason": "The answer directly addresses the question.",
        "faithfulness_score": 5,
        "faithfulness_reason": "All claims are supported by the context.",
        "unsupported_claims": [],
        "behavior_compliant": True,
    }


def valid_abstention_response():
    return {
        "relevance_score": None,
        "relevance_reason": "Not applicable: expected abstention.",
        "faithfulness_score": 5,
        "faithfulness_reason": "The answer correctly states that verified information is unavailable.",
        "unsupported_claims": [],
        "behavior_compliant": True,
    }


@pytest.fixture
def evaluation_inputs():
    return {
        "question": "How can I reset my password?",
        "answer": "Open the login page and click Forgot Password.",
        "retrieved_context": [
            {
                "document_id": 3,
                "document_title": "Password Reset Guide",
                "category": "account",
                "chunk_index": 0,
                "content": (
                    "Open the login page and click Forgot Password."
                ),
                "score": 0.85,
            }
        ],
        "expected_behavior": "answer",
    }


@pytest.mark.asyncio
async def test_evaluate_returns_valid_judge_scores(evaluation_inputs):
    response = json.dumps(valid_judge_response())
    client = MockGroqClient(response)
    judge = LLMJudge(client)

    result = await judge.evaluate(**evaluation_inputs)

    assert result["relevance_score"] == 5
    assert result["faithfulness_score"] == 5
    assert result["unsupported_claims"] == []
    assert result["behavior_compliant"] is True
    assert client.call_count == 1


@pytest.mark.asyncio
async def test_evaluate_passes_context_to_groq(evaluation_inputs):
    client = MockGroqClient(json.dumps(valid_judge_response()))
    judge = LLMJudge(client)

    await judge.evaluate(**evaluation_inputs)

    assert client.call_count == 1


@pytest.mark.asyncio
async def test_evaluate_rejects_empty_question(evaluation_inputs):
    client = MockGroqClient(json.dumps(valid_judge_response()))
    judge = LLMJudge(client)

    evaluation_inputs["question"] = " "

    with pytest.raises(ValueError, match="Question cannot be empty"):
        await judge.evaluate(**evaluation_inputs)

    assert client.call_count == 0


@pytest.mark.asyncio
async def test_evaluate_rejects_empty_answer(evaluation_inputs):
    client = MockGroqClient(json.dumps(valid_judge_response()))
    judge = LLMJudge(client)

    evaluation_inputs["answer"] = ""

    with pytest.raises(ValueError, match="Answer cannot be empty"):
        await judge.evaluate(**evaluation_inputs)

    assert client.call_count == 0


@pytest.mark.asyncio
async def test_evaluate_rejects_invalid_expected_behavior(evaluation_inputs):
    client = MockGroqClient(json.dumps(valid_judge_response()))
    judge = LLMJudge(client)

    evaluation_inputs["expected_behavior"] = "unknown"

    with pytest.raises(ValueError, match="Invalid expected behavior"):
        await judge.evaluate(**evaluation_inputs)

    assert client.call_count == 0


@pytest.mark.asyncio
async def test_evaluate_rejects_invalid_json(evaluation_inputs):
    client = MockGroqClient("This is not JSON")
    judge = LLMJudge(client)

    with pytest.raises(ValueError, match="invalid JSON"):
        await judge.evaluate(**evaluation_inputs)


@pytest.mark.asyncio
async def test_evaluate_rejects_invalid_score(evaluation_inputs):
    response = valid_judge_response()
    response["relevance_score"] = 8

    client = MockGroqClient(json.dumps(response))
    judge = LLMJudge(client)

    with pytest.raises(ValueError, match="Invalid relevance_score"):
        await judge.evaluate(**evaluation_inputs)


@pytest.mark.asyncio
async def test_evaluate_rejects_boolean_score(evaluation_inputs):
    response = valid_judge_response()
    response["faithfulness_score"] = True

    client = MockGroqClient(json.dumps(response))
    judge = LLMJudge(client)

    with pytest.raises(ValueError, match="Invalid faithfulness_score"):
        await judge.evaluate(**evaluation_inputs)


@pytest.mark.asyncio
async def test_evaluate_rejects_missing_response_fields(evaluation_inputs):
    response = valid_judge_response()
    del response["unsupported_claims"]

    client = MockGroqClient(json.dumps(response))
    judge = LLMJudge(client)

    with pytest.raises(ValueError, match="invalid response structure"):
        await judge.evaluate(**evaluation_inputs)


@pytest.mark.asyncio
async def test_evaluate_rejects_invalid_unsupported_claims(evaluation_inputs):
    response = valid_judge_response()
    response["unsupported_claims"] = "No unsupported claims"

    client = MockGroqClient(json.dumps(response))
    judge = LLMJudge(client)

    with pytest.raises(ValueError, match="Invalid unsupported_claims"):
        await judge.evaluate(**evaluation_inputs)


@pytest.mark.asyncio
async def test_evaluate_rejects_invalid_abstention_result(evaluation_inputs):
    response = valid_judge_response()
    response["behavior_compliant"] = "true"

    client = MockGroqClient(json.dumps(response))
    judge = LLMJudge(client)

    with pytest.raises(ValueError, match="Invalid behavior_compliant"):
        await judge.evaluate(**evaluation_inputs)


@pytest.mark.asyncio
async def test_evaluate_rejects_invalid_context_item(evaluation_inputs):
    client = MockGroqClient(json.dumps(valid_judge_response()))
    judge = LLMJudge(client)

    evaluation_inputs["retrieved_context"] = ["invalid context"]

    with pytest.raises(ValueError, match="Invalid retrieved context item"):
        await judge.evaluate(**evaluation_inputs)

    assert client.call_count == 0


@pytest.mark.asyncio
async def test_evaluate_rejects_non_string_context_content(evaluation_inputs):
    client = MockGroqClient(json.dumps(valid_judge_response()))
    judge = LLMJudge(client)

    evaluation_inputs["retrieved_context"][0]["content"] = None

    with pytest.raises(ValueError, match="Context content must be a string"):
        await judge.evaluate(**evaluation_inputs)

    assert client.call_count == 0


@pytest.mark.asyncio
async def test_evaluate_accepts_null_relevance_for_abstention(evaluation_inputs):
    evaluation_inputs["expected_behavior"] = "abstain"
    evaluation_inputs["answer"] = (
        "I do not have enough verified information to answer this question."
    )
    evaluation_inputs["retrieved_context"] = []

    client = MockGroqClient(json.dumps(valid_abstention_response()))
    judge = LLMJudge(client)

    result = await judge.evaluate(**evaluation_inputs)

    assert result["relevance_score"] is None
    assert result["relevance_reason"] == "Not applicable: expected abstention."
    assert result["faithfulness_score"] == 5
    assert client.call_count == 1


@pytest.mark.asyncio
async def test_evaluate_rejects_null_relevance_for_answer(evaluation_inputs):
    response = valid_judge_response()
    response["relevance_score"] = None

    client = MockGroqClient(json.dumps(response))
    judge = LLMJudge(client)

    with pytest.raises(ValueError, match="Invalid relevance_score"):
        await judge.evaluate(**evaluation_inputs)


@pytest.mark.asyncio
async def test_evaluate_rejects_integer_relevance_for_abstention(evaluation_inputs):
    evaluation_inputs["expected_behavior"] = "abstain"
    evaluation_inputs["retrieved_context"] = []

    response = valid_abstention_response()
    response["relevance_score"] = 1

    client = MockGroqClient(json.dumps(response))
    judge = LLMJudge(client)

    with pytest.raises(
        ValueError,
        match="Relevance score must be null for expected abstention",
    ):
        await judge.evaluate(**evaluation_inputs)
