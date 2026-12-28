
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.knowledge_document import KnowledgeDocument
from backend.app.schemas.knowledge_document import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentUpdate,
)


def create_knowledge_document(
    db: Session,
    document_data: KnowledgeDocumentCreate,
) -> KnowledgeDocument:
    document = KnowledgeDocument(**document_data.model_dump())

    db.add(document)
    db.commit()
    db.refresh(document)

    return document


def get_knowledge_document_by_id(
    db: Session,
    document_id: int,
) -> KnowledgeDocument | None:
    return db.get(KnowledgeDocument, document_id)


def get_knowledge_documents(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    category: str | None = None,
    is_active: bool | None = None,
) -> list[KnowledgeDocument]:
    statement = select(KnowledgeDocument)

    if category is not None:
        statement = statement.where(
            KnowledgeDocument.category == category
        )

    if is_active is not None:
        statement = statement.where(
            KnowledgeDocument.is_active == is_active
        )

    statement = (
        statement
        .order_by(KnowledgeDocument.id)
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def update_knowledge_document(
    db: Session,
    document: KnowledgeDocument,
    document_data: KnowledgeDocumentUpdate,
) -> KnowledgeDocument:
    update_data = document_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(document, field, value)

    db.commit()
    db.refresh(document)

    return document
