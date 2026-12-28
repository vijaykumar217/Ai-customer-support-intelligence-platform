
from datetime import datetime, timezone
from typing import Any

from evaluation.metrics.retrieval_metrics import (
    precision_at_k,
    recall_at_k,
    mean_reciprocal_rank,
)


def run_evaluation(
    search_service,
    dataset: dict[str, Any],
    k: int = 5,
) -> dict[str, Any]:
    """Evaluate retrieval performance against a dataset."""

    if k < 1:
        raise ValueError("k must be greater than zero.")

    cases = dataset.get("cases")

    if not isinstance(cases, list):
        raise ValueError("Dataset must contain a cases list.")

    case_results = []

    answerable_results = []
    unsupported_results = []

    for case in cases:
        retrieval_results = search_service.search(
            query=case["question"],
            limit=k,
            category=case["category"],
        )

        relevant_chunks = case["relevant_chunks"]

        retrieved_count = len(retrieval_results)

        actual_has_context = retrieved_count > 0
        expected_has_context = case["expected_to_have_context"]

        context_correct = (
            actual_has_context == expected_has_context
        )

        metrics = {
            "precision_at_k": precision_at_k(
                retrieval_results,
                relevant_chunks,
                k,
            ),
            "recall_at_k": recall_at_k(
                retrieval_results,
                relevant_chunks,
                k,
            ),
            "mrr": mean_reciprocal_rank(
                retrieval_results,
                relevant_chunks,
            ),
        }

        result = {
            "case_id": case["id"],
            "question": case["question"],
            "expected_to_have_context": expected_has_context,
            "actual_has_context": actual_has_context,
            "context_prediction_correct": context_correct,
            "retrieved_count": retrieved_count,
            "retrieved_chunks": [
                {
                    "document_id": chunk.document_id,
                    "document_title": chunk.document_title,
                    "category": chunk.category,
                    "chunk_index": chunk.chunk_index,
                    "score": chunk.score,
                }
                for chunk in retrieval_results
            ],
            "metrics": metrics,
        }

        case_results.append(result)

        if expected_has_context:
            answerable_results.append(metrics)
        else:
            unsupported_results.append(result)

    def average_metric(
        results: list[dict],
        metric_name: str,
    ) -> float | None:

        if not results:
            return None

        return round(
            sum(item[metric_name] for item in results)
            / len(results),
            4,
        )

    context_correct_count = sum(
        result["context_prediction_correct"]
        for result in case_results
    )

    unsupported_false_positive_count = sum(
        result["actual_has_context"]
        for result in unsupported_results
    )

    return {
        "evaluation_metadata": {
            "dataset_name": dataset["dataset_name"],
            "dataset_version": dataset.get("version"),
            "total_cases": len(cases),
            "k": k,
            "evaluated_at": datetime.now(
                timezone.utc
            ).isoformat(),
        },
        "summary": {
            "answerable_cases": len(answerable_results),
            "unsupported_cases": len(unsupported_results),
            "context_prediction_accuracy": (
                round(
                    context_correct_count / len(case_results),
                    4,
                )
                if case_results
                else None
            ),
            "unsupported_retrieval_false_positives": (
                unsupported_false_positive_count
            ),
            "average_precision_at_k": average_metric(
                answerable_results,
                "precision_at_k",
            ),
            "average_recall_at_k": average_metric(
                answerable_results,
                "recall_at_k",
            ),
            "average_mrr": average_metric(
                answerable_results,
                "mrr",
            ),
        },
        "results": case_results,
    }
