
from types import SimpleNamespace
from unittest.mock import patch
from unittest.mock import Mock, patch

import pytest

from backend.app.retrieval.service import (
    RetrievedChunk,
    process_active_knowledge_documents,
)


@patch(
    "backend.app.retrieval.service.knowledge_document_repository.get_knowledge_documents"
)
def test_process_active_knowledge_documents_returns_empty_list(
    mock_get_documents,
):
    mock_get_documents.return_value = []

    result = process_active_knowledge_documents(db=None)

    assert result == []
    mock_get_documents.assert_called_once_with(
        None,
        skip=0,
        limit=100,
        is_active=True,
    )


@patch(
    "backend.app.retrieval.service.knowledge_document_repository.get_knowledge_documents"
)
def test_process_active_knowledge_documents_processes_document(
    mock_get_documents,
):
    document = SimpleNamespace(
        id=2,
        title="Password Reset Guide",
        category="Account Access",
        content=(
            "Reset your password using the login page. "
            "Enter your registered email address."
        ),
    )

    mock_get_documents.side_effect = [[document],[],]
    result = process_active_knowledge_documents(
        db=None,
        chunk_size=20,
        chunk_overlap=0,
    )

    assert len(result) == 1
    assert isinstance(result[0], RetrievedChunk)
    assert result[0].document_id == 2
    assert result[0].document_title == "Password Reset Guide"
    assert result[0].category == "Account Access"
    assert result[0].chunk_index == 0
    assert "Reset your password" in result[0].content


@patch(
    "backend.app.retrieval.service.knowledge_document_repository.get_knowledge_documents"
)
def test_process_active_knowledge_documents_preserves_multiple_chunks(
    mock_get_documents,
):
    document = SimpleNamespace(
        id=5,
        title="Account Access Guide",
        category="Account Access",
        content=" ".join(f"word{i}" for i in range(1, 21)),
    )

    mock_get_documents.side_effect = [[document],[],]

    result = process_active_knowledge_documents(
        db=None,
        chunk_size=10,
        chunk_overlap=2,
    )

    assert len(result) == 3
    assert [chunk.chunk_index for chunk in result] == [0, 1, 2]
    assert all(chunk.document_id == 5 for chunk in result)


@patch(
    "backend.app.retrieval.service.knowledge_document_repository.get_knowledge_documents"
)
def test_process_active_knowledge_documents_preserves_document_metadata(
    mock_get_documents,
):
    documents = [
        SimpleNamespace(
            id=1,
            title="Password Guide",
            category="Account Access",
            content="Reset your password.",
        ),
        SimpleNamespace(
            id=2,
            title="Payment Guide",
            category="Billing",
            content="Update your payment method.",
        ),
    ]

    mock_get_documents.side_effect = [
    documents,
    [],
    ]

    result = process_active_knowledge_documents(db=None)

    assert len(result) == 2
    assert result[0].document_id == 1
    assert result[0].category == "Account Access"
    assert result[1].document_id == 2
    assert result[1].category == "Billing"


@patch(
    "backend.app.retrieval.service.knowledge_document_repository.get_knowledge_documents"
)
def test_process_active_knowledge_documents_fetches_documents_in_batches(
    mock_get_documents,
):
    first_batch = [
        SimpleNamespace(
            id=document_id,
            title=f"Document {document_id}",
            category="General",
            content="This is a test document.",
        )
        for document_id in range(1, 101)
    ]

    second_batch = [
        SimpleNamespace(
            id=101,
            title="Document 101",
            category="General",
            content="This is another test document.",
        )
    ]

    mock_get_documents.side_effect = [
        first_batch,
        second_batch,
        [],
    ]

    result = process_active_knowledge_documents(db=None)

    assert len(result) == 101
    assert mock_get_documents.call_count == 3

    first_call = mock_get_documents.call_args_list[0]
    second_call = mock_get_documents.call_args_list[1]
    third_call = mock_get_documents.call_args_list[2]

    assert first_call.kwargs["skip"] == 0
    assert first_call.kwargs["limit"] == 100

    assert second_call.kwargs["skip"] == 100
    assert second_call.kwargs["limit"] == 100

    assert third_call.kwargs["skip"] == 101
    assert third_call.kwargs["limit"] == 100

from backend.app.retrieval.retrieval_service import (
    RetrievalResponse,
    RetrievalService,
)
from backend.app.retrieval.search_service import SearchResult


def test_retrieve_returns_relevant_results():
    mock_search = Mock()

    sample_result = SearchResult(
        document_id=1,
        document_title="Password Reset Guide",
        category="Account Access",
        chunk_index=0,
        content="Use the forgot password option.",
        score=0.92,
    )

    mock_search.search.return_value = [sample_result]

    service = RetrievalService(mock_search)

    response = service.retrieve(
        query="How do I reset my password?"
    )

    assert isinstance(response, RetrievalResponse)
    assert response.query == "How do I reset my password?"
    assert response.results == [sample_result]
    assert response.has_results is True


def test_retrieve_returns_empty_results():
    mock_search = Mock()
    mock_search.search.return_value = []

    service = RetrievalService(mock_search)

    response = service.retrieve(query="Unknown question")

    assert response.results == []
    assert response.has_results is False


def test_retrieve_passes_search_parameters():
    mock_search = Mock()
    mock_search.search.return_value = []

    service = RetrievalService(mock_search)

    service.retrieve(
        query="Password reset",
        limit=10,
        category="Account Access",
        score_threshold=0.8,
    )

    mock_search.search.assert_called_once_with(
        query="Password reset",
        limit=10,
        category="Account Access",
        score_threshold=0.8,
    )


@pytest.mark.parametrize(
    "query",
    ["", " ", "\n", "\t"],
)
def test_retrieve_rejects_empty_query(query):
    mock_search = Mock()
    service = RetrievalService(mock_search)

    with pytest.raises(
        ValueError,
        match="Retrieval query cannot be empty.",
    ):
        service.retrieve(query=query)

    mock_search.search.assert_not_called()


def test_retrieve_propagates_search_service_error():
    mock_search = Mock()
    mock_search.search.side_effect = RuntimeError(
        "Vector search failed."
    )

    service = RetrievalService(mock_search)

    with pytest.raises(
        RuntimeError,
        match="Vector search failed.",
    ):
        service.retrieve(query="Password reset")
