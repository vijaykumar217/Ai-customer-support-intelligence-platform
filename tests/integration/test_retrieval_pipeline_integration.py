from backend.app.models.knowledge_document import KnowledgeDocument
from backend.app.retrieval.embedding_service import EmbeddingService
from backend.app.retrieval.indexing_service import IndexingService
from backend.app.retrieval.retrieval_service import RetrievalService
from backend.app.retrieval.search_service import SearchService
from backend.app.retrieval.vector_store import VectorStore


def test_retrieval_pipeline_end_to_end(db_session, tmp_path):
    # Create a temporary Qdrant vector store.
    vector_store = VectorStore(
        storage_path=str(tmp_path / "qdrant"),
    )

    document = KnowledgeDocument(
        title="Nimbus Account Recovery Guide",
        content=(
            "To recover access to a locked Nimbus account, "
            "the customer must visit the account recovery page. "
            "They should verify their registered email address "
            "and follow the password reset instructions."
        ),
        category="Integration Test",
        source="Integration Test Document",
        is_active=True,
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    try:
        # Initialize the embedding service.
        embedding_service = EmbeddingService()

        # Index the active knowledge documents.
        indexing_service = IndexingService(
            embedding_service=embedding_service,
            vector_store=vector_store,
        )

        indexed_count = indexing_service.index_active_documents(
            db=db_session,
        )

        assert indexed_count > 0

        # Initialize the search service.
        search_service = SearchService(
            embedding_service=embedding_service,
            vector_store=vector_store,
        )

        # Initialize the retrieval service.
        retrieval_service = RetrievalService(
            search_service=search_service,
        )

        # Submit a customer question.
        response = retrieval_service.retrieve(
            query="How can I recover my locked Nimbus account?",
            limit=5,
            category="Integration Test",
        )

        # Verify the complete retrieval result.
        assert response.has_results is True
        assert len(response.results) > 0

        result = response.results[0]

        assert result.document_id == document.id
        assert result.document_title == "Nimbus Account Recovery Guide"
        assert result.category == "Integration Test"
        assert "Nimbus account" in result.content
        assert result.score > 0

    finally:
        # Remove test vectors and the test database document.
        vector_store.delete_document_chunks(document.id)

        db_session.delete(document)
        db_session.commit()

        vector_store.close()
