
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from backend.app.database.session import get_db
from backend.app.retrieval.indexing_service import IndexingService
from backend.app.schemas.retrieval import RetrievalResponse


router = APIRouter(
    prefix="/retrieval",
    tags=["Knowledge Retrieval"],
)

class AnswerRequest(BaseModel):
    question: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=100)
    category: str | None = None
    score_threshold: float | None = Field(
        default=None,
        ge=-1.0,
        le=1.0,
    )


class AnswerSource(BaseModel):
    document_id: int
    document_title: str
    category: str


class AnswerResponse(BaseModel):
    question: str
    answer: str
    has_context: bool
    sources: list[AnswerSource]

@router.post(
    "/index",
    status_code=status.HTTP_200_OK,
)
def index_knowledge_documents(
    request: Request,
    db: Session = Depends(get_db),
):
    try:
        indexing_service = IndexingService(
            embedding_service=request.app.state.embedding_service,
            vector_store=request.app.state.vector_store,
        )

        indexed_count = indexing_service.index_active_documents(db)

        return {
            "message": "Knowledge document indexing completed successfully.",
            "indexed_chunks": indexed_count,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post(
    "/search",
    response_model=RetrievalResponse,
)
def retrieve_knowledge(
    request: Request,
    query: str = Query(..., min_length=1),
    limit: int = Query(default=5, ge=1, le=100),
    category: str | None = None,
    score_threshold: float | None = Query(
        default=None,
        ge=-1.0,
        le=1.0,
    ),
):
    retrieval_service = request.app.state.retrieval_service

    try:
        return retrieval_service.retrieve(
            query=query,
            limit=limit,
            category=category,
            score_threshold=score_threshold,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post(
    "/answer",
    response_model=AnswerResponse,
)
async def generate_customer_answer(
    payload: AnswerRequest,
    request: Request,
):
    answer_service = request.app.state.answer_generation_service

    try:
        return await answer_service.generate_answer(
            question=payload.question,
            limit=payload.limit,
            category=payload.category,
            score_threshold=payload.score_threshold,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
