
import pytest

from backend.app.retrieval.service import RetrievedChunk
from backend.app.retrieval.vector_store import VectorStore


@pytest.fixture
def vector_store(tmp_path):
    store = VectorStore(
        storage_path=str(tmp_path / "qdrant"),
    )

    yield store

    store.close()


def test_vector_store_creates_collection(vector_store):
    assert vector_store.client.collection_exists(
        vector_store.collection_name
    )


def test_add_chunks_stores_vectors_and_metadata(vector_store):
    chunk = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Reset your password using the login page.",
    )

    embedding = [0.1] * 384

    result = vector_store.add_chunks(
        [chunk],
        [embedding],
    )

    assert result == 1

    collection = vector_store.client.get_collection(
        vector_store.collection_name
    )

    assert collection.points_count == 1


def test_add_chunks_rejects_mismatched_counts(vector_store):
    chunk = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Reset your password.",
    )

    with pytest.raises(
        ValueError,
        match="number of chunks and embeddings must match",
    ):
        vector_store.add_chunks(
            [chunk],
            [],
        )


def test_add_chunks_returns_zero_for_empty_input(vector_store):
    result = vector_store.add_chunks([], [])

    assert result == 0


def test_add_chunks_rejects_invalid_embedding_dimension(vector_store):
    chunk = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Reset your password.",
    )

    with pytest.raises(
        ValueError,
        match="Embedding dimension does not match",
    ):
        vector_store.add_chunks(
            [chunk],
            [[0.1, 0.2, 0.3]],
        )


def test_add_chunks_updates_existing_chunk(vector_store):
    chunk = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Reset your password.",
    )

    vector_store.add_chunks([chunk], [[0.1] * 384])
    vector_store.add_chunks([chunk], [[0.2] * 384])

    collection = vector_store.client.get_collection(
        vector_store.collection_name
    )

    assert collection.points_count == 1


def test_search_returns_matching_chunks_and_metadata(vector_store):
    chunk = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Reset your password using the login page.",
    )

    embedding = [0.1] * 384

    vector_store.add_chunks([chunk], [embedding])

    results = vector_store.search(
        query_embedding=embedding,
        limit=5,
    )

    assert len(results) == 1
    assert results[0]["document_id"] == 1
    assert results[0]["document_title"] == "Password Reset Guide"
    assert results[0]["category"] == "Account Access"
    assert results[0]["chunk_index"] == 0
    assert results[0]["content"] == (
        "Reset your password using the login page."
    )
    assert results[0]["score"] > 0.99


def test_search_returns_empty_list_for_empty_collection(vector_store):
    results = vector_store.search(
        query_embedding=[0.1] * 384,
    )

    assert results == []


def test_search_rejects_invalid_embedding_dimension(vector_store):
    with pytest.raises(
        ValueError,
        match="Query embedding dimension does not match",
    ):
        vector_store.search(
            query_embedding=[0.1, 0.2, 0.3],
        )


@pytest.mark.parametrize("limit", [0, 101])
def test_search_rejects_invalid_limit(vector_store, limit):
    with pytest.raises(
        ValueError,
        match="limit must be between 1 and 100",
    ):
        vector_store.search(
            query_embedding=[0.1] * 384,
            limit=limit,
        )

def test_delete_document_chunks_removes_only_matching_document(
    vector_store,
):
    chunk_1 = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Open the login page.",
    )

    chunk_2 = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=1,
        content="Select Forgot Password.",
    )

    chunk_3 = RetrievedChunk(
        document_id=2,
        document_title="Payment Guide",
        category="Payments",
        chunk_index=0,
        content="Open the payment page.",
    )

    embeddings = [
        [0.1] * 384,
        [0.2] * 384,
        [0.3] * 384,
    ]

    vector_store.add_chunks(
        [chunk_1, chunk_2, chunk_3],
        embeddings,
    )

    vector_store.delete_document_chunks(document_id=1)

    remaining = vector_store.search(
        query_embedding=[0.3] * 384,
        limit=10,
    )

    assert len(remaining) == 1
    assert remaining[0]["document_id"] == 2


def test_delete_document_chunks_handles_nonexistent_document(
    vector_store,
):
    vector_store.delete_document_chunks(document_id=999)

    results = vector_store.search(
        query_embedding=[0.1] * 384,
    )

    assert results == []


@pytest.mark.parametrize("document_id", [0, -1])
def test_delete_document_chunks_rejects_invalid_document_id(
    vector_store,
    document_id,
):
    with pytest.raises(
        ValueError,
        match="Document ID must be greater than zero",
    ):
        vector_store.delete_document_chunks(document_id)

def test_search_filters_results_by_category(vector_store):
    chunk_1 = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Reset your password using the login page.",
    )

    chunk_2 = RetrievedChunk(
        document_id=2,
        document_title="Payment Guide",
        category="Payments",
        chunk_index=0,
        content="Complete your payment using the payment page.",
    )

    vector_store.add_chunks(
        [chunk_1, chunk_2],
        [
            [0.1] * 384,
            [0.2] * 384,
        ],
    )

    results = vector_store.search(
        query_embedding=[0.1] * 384,
        limit=10,
        category="Account Access",
    )

    assert len(results) == 1
    assert results[0]["document_id"] == 1
    assert results[0]["category"] == "Account Access"

def test_search_filters_results_by_score_threshold(vector_store):
    chunk = RetrievedChunk(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Reset your password using the login page.",
    )

    vector_store.add_chunks(
        [chunk],
        [[0.1] * 384],
    )

    results = vector_store.search(
        query_embedding=[0.1] * 384,
        limit=5,
        score_threshold=0.99,
    )

    assert len(results) == 1
    assert results[0]["score"] >= 0.99

@pytest.mark.parametrize("score_threshold", [-1.1, 1.1])
def test_search_rejects_invalid_score_threshold(
    vector_store,
    score_threshold,
):
    with pytest.raises(ValueError):
        vector_store.search(
            query_embedding=[0.1] * 384,
            limit=5,
            score_threshold=score_threshold,
        )
