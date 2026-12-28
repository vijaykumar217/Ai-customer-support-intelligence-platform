
from sqlalchemy.orm import Session

from backend.app.repositories import knowledge_document_repository
from backend.app.schemas.knowledge_document import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentUpdate,
)


def create_knowledge_document(
    db: Session,
    document_data: KnowledgeDocumentCreate,
):
    return knowledge_document_repository.create_knowledge_document(
        db,
        document_data,
    )


def get_knowledge_document(
    db: Session,
    document_id: int,
):
    if document_id < 1:
        raise ValueError("document_id must be greater than zero.")

    document = (
        knowledge_document_repository.get_knowledge_document_by_id(
            db,
            document_id,
        )
    )

    if document is None:
        raise ValueError("Knowledge document not found.")

    return document


def get_knowledge_documents(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    category: str | None = None,
    is_active: bool | None = None,
):
    if skip < 0:
        raise ValueError("skip cannot be negative.")

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100.")

    if category is not None and not category.strip():
        raise ValueError("category cannot be empty.")

    return knowledge_document_repository.get_knowledge_documents(
        db,
        skip=skip,
        limit=limit,
        category=category,
        is_active=is_active,
    )


def update_knowledge_document(
    db: Session,
    document_id: int,
    document_data: KnowledgeDocumentUpdate,
):
    document = get_knowledge_document(db, document_id)

    return knowledge_document_repository.update_knowledge_document(
        db,
        document,
        document_data,
    )


def deactivate_knowledge_document(
    db: Session,
    document_id: int,
):
    document = get_knowledge_document(db, document_id)

    if not document.is_active:
        raise ValueError("Knowledge document is already inactive.")

    update_data = KnowledgeDocumentUpdate(is_active=False)

    return knowledge_document_repository.update_knowledge_document(
        db,
        document,
        update_data,
    )
