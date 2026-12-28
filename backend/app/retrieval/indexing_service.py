from sqlalchemy.orm import Session
from backend.app.repositories import knowledge_document_repository
from backend.app.retrieval.embedding_service import EmbeddingService
from backend.app.retrieval.service import (
    process_active_knowledge_documents,
)
from backend.app.retrieval.vector_store import VectorStore


class IndexingService:
    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
    ):
        self.embedding_service = embedding_service
        self.vector_store = vector_store


    def index_active_documents(
        self,
        db: Session,
    ) -> int:
        # Fetch all knowledge documents, including inactive documents.
        documents = []
        skip = 0
        batch_size = 100

        while True:
            batch = knowledge_document_repository.get_knowledge_documents(
                db,
                skip=skip,
                limit=batch_size,
                is_active=None,
            )

            if not batch:
                break

            documents.extend(batch)
            skip += len(batch)

        # Process only active documents into chunks.
        chunks = process_active_knowledge_documents(db)

        # Include every database document ID, even if it has no chunks.
        document_ids = {
            document.id
            for document in documents
        }

        # Also include IDs represented by chunks.
        document_ids.update(
            chunk.document_id
            for chunk in chunks
        )

        # Generate embeddings before deleting existing vectors.
        embeddings = []

        if chunks:
            texts = [
                chunk.content
                for chunk in chunks
            ]

            embeddings = self.embedding_service.embed_texts(texts)

        # Remove old vectors for all known documents.
        for document_id in sorted(document_ids):
            self.vector_store.delete_document_chunks(document_id)

        # No active chunks means cleanup is complete.
        if not chunks:
            return 0

        return self.vector_store.add_chunks(
            chunks=chunks,
            embeddings=embeddings,
        )
