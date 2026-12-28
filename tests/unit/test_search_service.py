import pytest
from unittest.mock import Mock

from backend.app.retrieval.search_service import (
    SearchService,
    SearchResult,
)


@pytest.fixture
def search_service():
    embedding_service = Mock()
    vector_store = Mock()

    embedding_service.embed_text.return_value = [0.1] * 384

    vector_store.search.return_value = [
        {
            "document_id": 1,
            "document_title": "Password Reset Guide",
            "category": "Account Access",
            "chunk_index": 0,
            "content": "Reset your password using the login page.",
            "score": 0.95,
        }
    ]

    service = SearchService(
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    return service, embedding_service, vector_store


def test_search_returns_search_results(search_service):
    service, _, _ = search_service

    results = service.search("How can I reset my password?")

    assert len(results) == 1
    assert isinstance(results[0], SearchResult)
    assert results[0].document_id == 1
    assert results[0].document_title == "Password Reset Guide"
    assert results[0].category == "Account Access"
    assert results[0].chunk_index == 0
    assert results[0].content == "Reset your password using the login page."
    assert results[0].score == 0.95


def test_search_generates_query_embedding(search_service):
    service, embedding_service, _ = search_service

    service.search("How can I reset my password?")

    embedding_service.embed_text.assert_called_once_with(
        "How can I reset my password?"
    )


def test_search_passes_embedding_to_vector_store(search_service):
    service, _, vector_store = search_service

    service.search("How can I reset my password?", limit=3)

    vector_store.search.assert_called_once_with(
        query_embedding=[0.1] * 384,
        limit=3,
        category=None,
        score_threshold=None,
    )


def test_search_returns_empty_list(search_service):
    service, _, vector_store = search_service
    vector_store.search.return_value = []

    results = service.search("How can I reset my password?")

    assert results == []


@pytest.mark.parametrize("query", ["", "   ", None])
def test_search_rejects_empty_query(search_service, query):
    service, _, _ = search_service

    with pytest.raises(
        ValueError,
        match="Search query cannot be empty",
    ):
        service.search(query)


@pytest.mark.parametrize("limit", [0, 101])
def test_search_rejects_invalid_limit(search_service, limit):
    service, _, _ = search_service

    with pytest.raises(
        ValueError,
        match="limit must be between 1 and 100",
    ):
        service.search("password reset", limit=limit)

def test_search_accepts_minimum_valid_limit(search_service):
    service, _, vector_store = search_service

    service.search("password reset", limit=1)

    vector_store.search.assert_called_once_with(
        query_embedding=[0.1] * 384,
        limit=1,
        category=None,
        score_threshold=None,
    )


def test_search_accepts_maximum_valid_limit(search_service):
    service, _, vector_store = search_service

    service.search("password reset", limit=100)

    vector_store.search.assert_called_once_with(
        query_embedding=[0.1] * 384,
        limit=100,
        category=None,
        score_threshold=None,
    )

def test_search_propagates_vector_store_error(search_service):
    service, _, vector_store = search_service

    vector_store.search.side_effect = RuntimeError(
        "Vector search failed."
    )

    with pytest.raises(
        RuntimeError,
        match="Vector search failed",
    ):
        service.search("password reset")

def test_search_passes_category_to_vector_store(search_service):
    service, _, vector_store = search_service

    service.search(
        query="password reset",
        category="Account Access",
    )

    vector_store.search.assert_called_once_with(
        query_embedding=[0.1] * 384,
        limit=5,
        category="Account Access",
        score_threshold=None,
    )

def test_search_passes_score_threshold_to_vector_store(search_service):
    service, _, vector_store = search_service

    service.search(
        query="password reset",
        score_threshold=0.8,
    )

    vector_store.search.assert_called_once_with(
        query_embedding=[0.1] * 384,
        limit=5,
        category=None,
        score_threshold=0.8,
    )
