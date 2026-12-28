
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.knowledge_document import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentResponse,
    KnowledgeDocumentUpdate,
)
from backend.app.services import knowledge_document_service


router = APIRouter(
    prefix="/knowledge-documents",
    tags=["Knowledge Documents"],
)


@router.post(
    "/",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_knowledge_document(
    document_data: KnowledgeDocumentCreate,
    db: Session = Depends(get_db),
):
    return knowledge_document_service.create_knowledge_document(
        db,
        document_data,
    )


@router.get(
    "/",
    response_model=list[KnowledgeDocumentResponse],
)
def get_knowledge_documents(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    category: str | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
):
    try:
        return knowledge_document_service.get_knowledge_documents(
            db,
            skip=skip,
            limit=limit,
            category=category,
            is_active=is_active,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "/{document_id}",
    response_model=KnowledgeDocumentResponse,
)
def get_knowledge_document(
    document_id: int,
    db: Session = Depends(get_db),
):
    try:
        return knowledge_document_service.get_knowledge_document(
            db,
            document_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{document_id}",
    response_model=KnowledgeDocumentResponse,
)
def update_knowledge_document(
    document_id: int,
    document_data: KnowledgeDocumentUpdate,
    db: Session = Depends(get_db),
):
    try:
        return knowledge_document_service.update_knowledge_document(
            db,
            document_id,
            document_data,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{document_id}/deactivate",
    response_model=KnowledgeDocumentResponse,
)
def deactivate_knowledge_document(
    document_id: int,
    db: Session = Depends(get_db),
):
    try:
        return knowledge_document_service.deactivate_knowledge_document(
            db,
            document_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
