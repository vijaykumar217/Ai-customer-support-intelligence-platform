
import pytest

from evaluation.metrics.retrieval_metrics import (
    precision_at_k,
    recall_at_k,
    mean_reciprocal_rank,
)


@pytest.fixture
def retrieved_chunks():
    return [
        {"document_id": 3, "chunk_index": 0},
        {"document_id": 5, "chunk_index": 1},
        {"document_id": 3, "chunk_index": 2},
    ]


@pytest.fixture
def relevant_chunks():
    return [
        {"document_id": 3, "chunk_index": 0},
        {"document_id": 3, "chunk_index": 2},
    ]


def test_precision_at_k_returns_correct_value(
    retrieved_chunks,
    relevant_chunks,
):
    result = precision_at_k(
        retrieved_chunks,
        relevant_chunks,
        k=3,
    )

    assert result == pytest.approx(2 / 3)


def test_recall_at_k_returns_correct_value(
    retrieved_chunks,
    relevant_chunks,
):
    result = recall_at_k(
        retrieved_chunks,
        relevant_chunks,
        k=2,
    )

    assert result == pytest.approx(0.5)


def test_mean_reciprocal_rank_returns_correct_value(
    retrieved_chunks,
    relevant_chunks,
):
    result = mean_reciprocal_rank(
        retrieved_chunks,
        relevant_chunks,
    )

    assert result == 1.0


def test_precision_at_k_returns_zero_without_relevant_chunks(
    retrieved_chunks,
):
    assert precision_at_k(
        retrieved_chunks,
        [],
        k=3,
    ) == 0.0


def test_recall_at_k_returns_zero_without_relevant_chunks(
    retrieved_chunks,
):
    assert recall_at_k(
        retrieved_chunks,
        [],
        k=3,
    ) == 0.0


def test_mrr_returns_zero_when_no_relevant_chunk_is_retrieved(
    relevant_chunks,
):
    retrieved = [
        {"document_id": 8, "chunk_index": 0},
        {"document_id": 9, "chunk_index": 1},
    ]

    assert mean_reciprocal_rank(
        retrieved,
        relevant_chunks,
    ) == 0.0


def test_metrics_handle_empty_retrieval_results(
    relevant_chunks,
):
    assert precision_at_k([], relevant_chunks, k=3) == 0.0
    assert recall_at_k([], relevant_chunks, k=3) == 0.0
    assert mean_reciprocal_rank([], relevant_chunks) == 0.0


@pytest.mark.parametrize(
    "metric",
    [precision_at_k, recall_at_k],
)
def test_metrics_reject_invalid_k(metric):
    with pytest.raises(
        ValueError,
        match="k must be greater than zero",
    ):
        metric([], [], k=0)
