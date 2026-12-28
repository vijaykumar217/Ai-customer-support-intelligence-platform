
from dataclasses import dataclass

from sqlalchemy.orm import Session

from backend.app.repositories import knowledge_document_repository
from backend.app.retrieval.pipeline import process_document


@dataclass(frozen=True)
class RetrievedChunk:
    document_id: int
    document_title: str
    category: str
    chunk_index: int
    content: str



def process_active_knowledge_documents(
    db: Session,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[RetrievedChunk]:
    documents = []
    skip = 0
    batch_size = 100

    while True:
        batch = knowledge_document_repository.get_knowledge_documents(
            db,
            skip=skip,
            limit=batch_size,
            is_active=True,
        )

        if not batch:
            break

        documents.extend(batch)
        skip += len(batch)

    processed_chunks = []

    for document in documents:
        chunks = process_document(
            document.content,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        for chunk in chunks:
            processed_chunks.append(
                RetrievedChunk(
                    document_id=document.id,
                    document_title=document.title,
                    category=document.category,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                )
            )

    return processed_chunks
