
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from evaluation.runner import run_evaluation


@pytest.fixture
def evaluation_dataset():
    return {
        "dataset_name": "Test RAG Evaluation",
        "version": "1.0",
        "cases": [
            {
                "id": "RAG-001",
                "question": "How can I reset my password?",
                "expected_answer": "Click Forgot Password.",
                "relevant_chunks": [
                    {"document_id": 3, "chunk_index": 0}
                ],
                "category": "account",
                "expected_to_have_context": True,
            },
            {
                "id": "RAG-002",
                "question": "What is the refund policy?",
                "expected_answer": "No verified information.",
                "relevant_chunks": [],
                "category": "refund",
                "expected_to_have_context": False,
            },
        ],
    }


@pytest.fixture
def search_service():
    service = Mock()

    service.search.side_effect = [
        [
            SimpleNamespace(
                document_id=3,
                document_title="Password Reset Guide",
                category="account",
                chunk_index=0,
                score=0.85,
            )
        ],
        [],
    ]

    return service


def test_run_evaluation_returns_dataset_metadata(
    search_service,
    evaluation_dataset,
):
    report = run_evaluation(
        search_service,
        evaluation_dataset,
    )

    metadata = report["evaluation_metadata"]

    assert metadata["dataset_name"] == "Test RAG Evaluation"
    assert metadata["dataset_version"] == "1.0"
    assert metadata["total_cases"] == 2
    assert metadata["k"] == 5


def test_run_evaluation_returns_results_for_all_cases(
    search_service,
    evaluation_dataset,
):
    report = run_evaluation(
        search_service,
        evaluation_dataset,
    )

    assert len(report["results"]) == 2

    assert report["results"][0]["case_id"] == "RAG-001"
    assert report["results"][1]["case_id"] == "RAG-002"


def test_run_evaluation_calculates_retrieval_metrics(
    search_service,
    evaluation_dataset,
):
    report = run_evaluation(
        search_service,
        evaluation_dataset,
    )

    metrics = report["results"][0]["metrics"]

    assert metrics["precision_at_k"] == 0.2
    assert metrics["recall_at_k"] == 1.0
    assert metrics["mrr"] == 1.0


def test_run_evaluation_tracks_context_availability(
    search_service,
    evaluation_dataset,
):
    report = run_evaluation(
        search_service,
        evaluation_dataset,
    )

    results = report["results"]

    assert results[0]["actual_has_context"] is True
    assert results[0]["context_prediction_correct"] is True

    assert results[1]["actual_has_context"] is False
    assert results[1]["context_prediction_correct"] is True


def test_run_evaluation_separates_unsupported_cases(
    search_service,
    evaluation_dataset,
):
    report = run_evaluation(
        search_service,
        evaluation_dataset,
    )

    summary = report["summary"]

    assert summary["answerable_cases"] == 1
    assert summary["unsupported_cases"] == 1

    assert summary["unsupported_retrieval_false_positives"] == 0

    assert summary["average_precision_at_k"] == 0.2
    assert summary["average_recall_at_k"] == 1.0
    assert summary["average_mrr"] == 1.0


def test_run_evaluation_calls_search_with_correct_parameters(
    search_service,
    evaluation_dataset,
):
    run_evaluation(
        search_service,
        evaluation_dataset,
        k=3,
    )

    assert search_service.search.call_count == 2

    search_service.search.assert_any_call(
        query="How can I reset my password?",
        limit=3,
        category="account",
    )

    search_service.search.assert_any_call(
        query="What is the refund policy?",
        limit=3,
        category="refund",
    )


def test_run_evaluation_rejects_invalid_k(
    search_service,
    evaluation_dataset,
):
    with pytest.raises(ValueError):
        run_evaluation(
            search_service,
            evaluation_dataset,
            k=0,
        )


def test_run_evaluation_handles_empty_dataset(search_service):
    dataset = {
        "dataset_name": "Empty Dataset",
        "version": "1.0",
        "cases": [],
    }

    report = run_evaluation(
        search_service,
        dataset,
    )

    assert report["results"] == []
    assert report["summary"]["context_prediction_accuracy"] is None
    assert report["summary"]["average_precision_at_k"] is None
