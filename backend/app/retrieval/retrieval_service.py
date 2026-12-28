from dataclasses import dataclass

from backend.app.retrieval.search_service import (
    SearchResult,
    SearchService,
)


@dataclass(frozen=True)
class RetrievalResponse:
    query: str
    results: list[SearchResult]
    has_results: bool


class RetrievalService:
    def __init__(self, search_service: SearchService):
        self.search_service = search_service

    def retrieve(
        self,
        query: str,
        limit: int = 5,
        category: str | None = None,
        score_threshold: float | None = None,
    ) -> RetrievalResponse:

        if not query or not query.strip():
            raise ValueError("Retrieval query cannot be empty.")

        results = self.search_service.search(
            query=query,
            limit=limit,
            category=category,
            score_threshold=score_threshold,
        )

        return RetrievalResponse(
            query=query,
            results=results,
            has_results=bool(results),
        )
