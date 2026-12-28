
from statistics import mean

from evaluation.metrics.answer_metrics import (
    evaluate_abstention,
    evaluate_answer_presence,
    evaluate_source_attribution,
)


async def run_answer_evaluation(
    answer_service,
    dataset: list[dict],
    llm_judge,
) -> dict:
    """Evaluate generated answers using deterministic metrics and an LLM judge."""

    if not dataset:
        raise ValueError("Evaluation dataset cannot be empty.")

    if llm_judge is None:
        raise ValueError("LLM judge cannot be None.")

    case_results = []

    for case in dataset:
        response = await answer_service.generate_answer(
            question=case["question"],
            category=case.get("category"),
        )

        if not isinstance(response, dict):
            raise ValueError(
                f"Invalid answer-generation response for {case['id']}."
            )

        answer = response.get("answer")
        actual_sources = response.get("sources")
        retrieved_context = response.get("retrieved_context")

        if not isinstance(actual_sources, list):
            raise ValueError(
                f"Invalid source metadata for {case['id']}."
            )

        if not isinstance(retrieved_context, list):
            raise ValueError(
                f"Invalid retrieved context for {case['id']}."
            )

        abstention_correct = evaluate_abstention(
            answer=answer,
            expected_behavior=case["expected_behavior"],
        )

        answer_present = evaluate_answer_presence(
            answer=answer,
            expected_behavior=case["expected_behavior"],
        )

        source_attribution_correct = evaluate_source_attribution(
            actual_sources=actual_sources,
            expected_source_ids=case["expected_source_ids"],
        )

        judge_result = await llm_judge.evaluate(
            question=case["question"],
            answer=answer,
            retrieved_context=retrieved_context,
            expected_behavior=case["expected_behavior"],
        )

        relevance_score = judge_result["relevance_score"]
        faithfulness_score = judge_result["faithfulness_score"]
        judge_behavior_compliant = judge_result["behavior_compliant"]

        if case["expected_behavior"] == "answer":
            relevance_passed = (
                isinstance(relevance_score, int)
                and not isinstance(relevance_score, bool)
                and relevance_score >= 4
            )
        else:
            relevance_passed = relevance_score is None

        case_passed = (
            abstention_correct
            and answer_present
            and source_attribution_correct
            and relevance_passed
            and faithfulness_score >= 4
            and judge_behavior_compliant
        )

        case_results.append({
            "case_id": case["id"],
            "question": case["question"],
            "reference_answer": case["reference_answer"],
            "actual_answer": answer,
            "expected_behavior": case["expected_behavior"],
            "abstention_correct": abstention_correct,
            "answer_present": answer_present,
            "source_attribution_correct": source_attribution_correct,
            "expected_source_ids": case["expected_source_ids"],
            "actual_source_ids": [
                source["document_id"]
                for source in actual_sources
            ],
            "llm_judge": judge_result,
            "passed": case_passed,
        })

    total_cases = len(case_results)

    relevance_scores = [
        result["llm_judge"]["relevance_score"]
        for result in case_results
        if result["llm_judge"]["relevance_score"] is not None
    ]

    return {
        "total_cases": total_cases,
        "passed_cases": sum(
            result["passed"] for result in case_results
        ),
        "failed_cases": sum(
            not result["passed"] for result in case_results
        ),
        "pass_rate": mean(
            result["passed"] for result in case_results
        ),
        "abstention_accuracy": mean(
            result["abstention_correct"] for result in case_results
        ),
        "answer_presence_rate": mean(
            result["answer_present"] for result in case_results
        ),
        "source_attribution_accuracy": mean(
            result["source_attribution_correct"]
            for result in case_results
        ),
        "average_relevance_score": (
            mean(relevance_scores) if relevance_scores else None
        ),
        "average_faithfulness_score": mean(
            result["llm_judge"]["faithfulness_score"]
            for result in case_results
        ),
        "behavior_compliance_accuracy": mean(
        result["llm_judge"]["behavior_compliant"] for result in case_results
        ),
        "results": case_results,
    }
