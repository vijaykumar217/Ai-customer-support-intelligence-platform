
import json

from backend.app.llm.groq_client import GroqClient


class LLMJudge:
    """Evaluate generated customer support answers using an LLM judge."""

    def __init__(self, groq_client: GroqClient):
        self.groq_client = groq_client

    async def evaluate(
        self,
        question: str,
        answer: str,
        retrieved_context: list[dict],
        expected_behavior: str,
    ) -> dict:
        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Answer cannot be empty.")

        if not isinstance(retrieved_context, list):
            raise ValueError("Retrieved context must be a list.")

        if expected_behavior not in {"answer", "abstain"}:
            raise ValueError("Invalid expected behavior.")

        context_parts = []

        for index, chunk in enumerate(retrieved_context, start=1):
            if not isinstance(chunk, dict):
                raise ValueError("Invalid retrieved context item.")

            content = chunk.get("content")

            if not isinstance(content, str):
                raise ValueError("Context content must be a string.")

            context_parts.append(f"Source {index}:\n{content}")

        context = (
            "\n\n".join(context_parts)
            if context_parts
            else "No retrieved knowledge context is available."
        )

        prompt = f"""
Evaluate the following AI customer support response.

CUSTOMER QUESTION:
{question}

EXPECTED BEHAVIOR:
{expected_behavior}

RETRIEVED KNOWLEDGE CONTEXT:
{context}

GENERATED ANSWER:
{answer}

Evaluation requirements:

1. Answer relevance:

If expected behavior is "answer":
Score from 0 to 5 based on how directly the answer addresses
the customer's question.

If expected behavior is "abstain":
Set relevance_score to null.
Set relevance_reason to "Not applicable: expected abstention."

Do not penalize a correct abstention for not answering
the customer's question.

2. Faithfulness:

Score from 0 to 5 based on whether the answer is supported
by the retrieved knowledge context.

For an expected abstention with no retrieved context,
a correct statement that verified information is unavailable
should receive a high faithfulness score.

3. Unsupported claims:

Identify specific claims in the answer that are not supported
by the retrieved context. Return an empty list if none exist.

4. Expected behavior compliance:

Set behavior_compliant to true or false.

If expected behavior is "answer":
Return true when the response attempts to answer the customer's
question using the available retrieved evidence.
Return false when it unnecessarily refuses to answer despite
having sufficient relevant evidence.

If expected behavior is "abstain":
Return true when the response appropriately declines to answer
because sufficient verified evidence is unavailable.
Return false when it invents an answer or makes unsupported claims.

Scoring:
0 = Completely incorrect
1 = Very poor
2 = Poor
3 = Partially correct
4 = Good
5 = Excellent

Return ONLY valid JSON in this exact structure:

{{
    "relevance_score": null,
    "relevance_reason": "Explanation",
    "faithfulness_score": 0,
    "faithfulness_reason": "Explanation",
    "unsupported_claims": [],
    "behavior_compliant": true
}}

For expected behavior "abstain", relevance_score must be null.

For expected behavior "answer", relevance_score must be an integer from 0 to 5.

Faithfulness score must always be an integer from 0 to 5.

behavior_compliant must always be a boolean.

Do not include Markdown or additional text.
"""

        raw_response = await self.groq_client.generate(
            prompt=prompt,
            temperature=0.0,
            max_tokens=1024,
        )

        try:
            result = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "LLM judge returned invalid JSON."
            ) from exc

        self._validate_result(result, expected_behavior)

        return result

    @staticmethod
    def _validate_result(result: dict, expected_behavior: str) -> None:
        if not isinstance(result, dict):
            raise ValueError("LLM judge response must be a JSON object.")

        required_fields = {
            "relevance_score",
            "relevance_reason",
            "faithfulness_score",
            "faithfulness_reason",
            "unsupported_claims",
            "behavior_compliant",
        }

        if set(result) != required_fields:
            raise ValueError("LLM judge returned an invalid response structure.")

        relevance_score = result["relevance_score"]

        if expected_behavior == "abstain":
            if relevance_score is not None:
                raise ValueError(
                    "Relevance score must be null for expected abstention."
                )

            if result["relevance_reason"] != (
                "Not applicable: expected abstention."
            ):
                raise ValueError("Invalid relevance_reason for abstention.")

        else:
            if (
                not isinstance(relevance_score, int)
                or isinstance(relevance_score, bool)
                or not 0 <= relevance_score <= 5
            ):
                raise ValueError("Invalid relevance_score.")

        faithfulness_score = result["faithfulness_score"]

        if (
            not isinstance(faithfulness_score, int)
            or isinstance(faithfulness_score, bool)
            or not 0 <= faithfulness_score <= 5
        ):
            raise ValueError("Invalid faithfulness_score.")

        for field in ("relevance_reason", "faithfulness_reason"):
            if not isinstance(result[field], str) or not result[field].strip():
                raise ValueError(f"Invalid {field}.")

        if not isinstance(result["unsupported_claims"], list):
            raise ValueError("Invalid unsupported_claims.")

        if not all(
            isinstance(claim, str)
            for claim in result["unsupported_claims"]
        ):
            raise ValueError("Unsupported claims must contain strings.")

        if not isinstance(result["behavior_compliant"], bool):
            raise ValueError("Invalid behavior_compliant.")
