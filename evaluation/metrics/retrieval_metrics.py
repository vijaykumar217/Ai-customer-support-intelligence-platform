
from typing import Any


def _chunk_id(chunk: Any) -> tuple[int, int]:
    """Return the unique identifier of a retrieved chunk."""
    if isinstance(chunk, dict):
        return (
            chunk["document_id"],
            chunk["chunk_index"],
        )

    return (
        chunk.document_id,
        chunk.chunk_index,
    )


def precision_at_k(
    retrieved_chunks: list[Any],
    relevant_chunks: list[dict],
    k: int,
) -> float:
    """Calculate Precision@K."""

    if k < 1:
        raise ValueError("k must be greater than zero.")

    if not retrieved_chunks or not relevant_chunks:
        return 0.0

    relevant_ids = {
        (chunk["document_id"], chunk["chunk_index"])
        for chunk in relevant_chunks
    }

    top_k = retrieved_chunks[:k]

    relevant_retrieved = sum(
        1
        for chunk in top_k
        if _chunk_id(chunk) in relevant_ids
    )

    return relevant_retrieved / k


def recall_at_k(
    retrieved_chunks: list[Any],
    relevant_chunks: list[dict],
    k: int,
) -> float:
    """Calculate Recall@K."""

    if k < 1:
        raise ValueError("k must be greater than zero.")

    if not relevant_chunks:
        return 0.0

    relevant_ids = {
        (chunk["document_id"], chunk["chunk_index"])
        for chunk in relevant_chunks
    }

    top_k = retrieved_chunks[:k]

    retrieved_relevant_ids = {
        _chunk_id(chunk)
        for chunk in top_k
        if _chunk_id(chunk) in relevant_ids
    }

    return len(retrieved_relevant_ids) / len(relevant_ids)


def mean_reciprocal_rank(
    retrieved_chunks: list[Any],
    relevant_chunks: list[dict],
) -> float:
    """Calculate the reciprocal rank of the first relevant chunk."""

    if not retrieved_chunks or not relevant_chunks:
        return 0.0

    relevant_ids = {
        (chunk["document_id"], chunk["chunk_index"])
        for chunk in relevant_chunks
    }

    for rank, chunk in enumerate(retrieved_chunks, start=1):
        if _chunk_id(chunk) in relevant_ids:
            return 1.0 / rank

    return 0.0
