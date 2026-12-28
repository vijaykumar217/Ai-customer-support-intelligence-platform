
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from backend.app.retrieval.indexing_service import IndexingService
from backend.app.retrieval.service import RetrievedChunk


@pytest.fixture
def indexing_service(request):
    embedding_service = Mock()
    vector_store = Mock()

    embedding_service.embed_texts.return_value = [
        [0.1] * 384,
        [0.2] * 384,
    ]

    vector_store.add_chunks.return_value = 2

    service = IndexingService(
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    repository_patch = patch(
        "backend.app.retrieval.indexing_service.knowledge_document_repository.get_knowledge_documents",
        return_value=[],
    )

    repository_patch.start()
    request.addfinalizer(repository_patch.stop)

    return service, embedding_service, vector_store


@patch(
    "backend.app.retrieval.indexing_service.process_active_knowledge_documents"
)
def test_index_active_documents_stores_chunks(
    mock_process,
    indexing_service,
):
    service, embedding_service, vector_store = indexing_service
    db = Mock()

    chunks = [
        RetrievedChunk(
            document_id=1,
            document_title="Password Reset Guide",
            category="Account Access",
            chunk_index=0,
            content="Open the login page.",
        ),
        RetrievedChunk(
            document_id=1,
            document_title="Password Reset Guide",
            category="Account Access",
            chunk_index=1,
            content="Select Forgot Password.",
        ),
    ]

    mock_process.return_value = chunks

    result = service.index_active_documents(db)

    assert result == 2

    embedding_service.embed_texts.assert_called_once_with(
        [
            "Open the login page.",
            "Select Forgot Password.",
        ]
    )

    vector_store.add_chunks.assert_called_once_with(
        chunks=chunks,
        embeddings=[[0.1] * 384, [0.2] * 384],
    )

    vector_store.delete_document_chunks.assert_called_once_with(1)


@patch(
    "backend.app.retrieval.indexing_service.process_active_knowledge_documents"
)
def test_index_active_documents_returns_zero_when_no_chunks(
    mock_process,
    indexing_service,
):
    service, embedding_service, vector_store = indexing_service
    db = Mock()

    mock_process.return_value = []

    result = service.index_active_documents(db)

    assert result == 0

    embedding_service.embed_texts.assert_not_called()
    vector_store.add_chunks.assert_not_called()


@patch(
    "backend.app.retrieval.indexing_service.process_active_knowledge_documents"
)
def test_index_active_documents_propagates_embedding_error(
    mock_process,
    indexing_service,
):
    service, embedding_service, vector_store = indexing_service
    db = Mock()

    mock_process.return_value = [
        RetrievedChunk(
            document_id=1,
            document_title="Password Reset Guide",
            category="Account Access",
            chunk_index=0,
            content="Open the login page.",
        )
    ]

    embedding_service.embed_texts.side_effect = RuntimeError(
        "Embedding generation failed."
    )

    with pytest.raises(
        RuntimeError,
        match="Embedding generation failed",
    ):
        service.index_active_documents(db)

    vector_store.add_chunks.assert_not_called()
    vector_store.delete_document_chunks.assert_not_called()


def test_index_active_documents_deletes_vectors_for_inactive_document(
    indexing_service,
):
    service, embedding_service, vector_store = indexing_service
    db = Mock()

    inactive_document = SimpleNamespace(
        id=5,
        title="Old Password Guide",
        category="Account Access",
        content="This document is inactive.",
        is_active=False,
    )

    with patch(
        "backend.app.retrieval.indexing_service.process_active_knowledge_documents",
        return_value=[],
    ), patch(
        "backend.app.retrieval.indexing_service.knowledge_document_repository.get_knowledge_documents",
        side_effect=[
            [inactive_document],
            [],
        ],
    ):
        result = service.index_active_documents(db)

    assert result == 0

    vector_store.delete_document_chunks.assert_called_once_with(5)
    embedding_service.embed_texts.assert_not_called()
    vector_store.add_chunks.assert_not_called()


def test_index_active_documents_fetches_documents_in_batches(
    indexing_service,
):
    service, embedding_service, vector_store = indexing_service
    db = Mock()

    first_batch = [
        SimpleNamespace(
            id=document_id,
            title=f"Document {document_id}",
            category="General",
            content="Test content.",
            is_active=True,
        )
        for document_id in range(1, 101)
    ]

    second_batch = [
        SimpleNamespace(
            id=101,
            title="Document 101",
            category="General",
            content="Test content.",
            is_active=True,
        )
    ]

    with patch(
        "backend.app.retrieval.indexing_service.knowledge_document_repository.get_knowledge_documents",
        side_effect=[
            first_batch,
            second_batch,
            [],
        ],
    ) as mock_get_documents, patch(
        "backend.app.retrieval.indexing_service.process_active_knowledge_documents",
        return_value=[],
    ):
        result = service.index_active_documents(db)

    assert result == 0

    assert mock_get_documents.call_count == 3

    calls = mock_get_documents.call_args_list

    assert calls[0].kwargs["skip"] == 0
    assert calls[1].kwargs["skip"] == 100
    assert calls[2].kwargs["skip"] == 101

    assert all(
        call.kwargs["limit"] == 100
        for call in calls
    )

    assert vector_store.delete_document_chunks.call_count == 101

    embedding_service.embed_texts.assert_not_called()
    vector_store.add_chunks.assert_not_called()
