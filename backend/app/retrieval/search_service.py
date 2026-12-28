from dataclasses import dataclass


@dataclass(frozen=True)
class SearchResult:
    document_id: int
    document_title: str
    category: str
    chunk_index: int
    content: str
    score: float


class SearchService:
    def __init__(self, embedding_service, vector_store):
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    def search(
        self,
        query: str,
        limit: int = 5,
        category: str | None = None,
        score_threshold: float | None = None,
    ) -> list[SearchResult]:

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if limit < 1 or limit > 100:
            raise ValueError("limit must be between 1 and 100.")

        query_embedding = self.embedding_service.embed_text(query)

        results = self.vector_store.search(
            query_embedding=query_embedding,
            limit=limit,
            category=category,
            score_threshold=score_threshold,
        )

        return [
            SearchResult(**result)
            for result in results
        ]
