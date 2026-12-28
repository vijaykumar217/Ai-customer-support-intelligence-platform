
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from backend.app.retrieval.service import RetrievedChunk


COLLECTION_NAME = "knowledge_chunks"


class VectorStore:
    def __init__(
        self,
        storage_path: str = "storage/qdrant",
        collection_name: str = COLLECTION_NAME,
        embedding_dimension: int = 384,
    ):
        if embedding_dimension <= 0:
            raise ValueError(
                "embedding_dimension must be greater than zero."
            )

        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

        self.collection_name = collection_name
        self.embedding_dimension = embedding_dimension

        self.client = QdrantClient(
            path=str(self.storage_path)
        )

        self._initialize_collection()

    def _initialize_collection(self) -> None:
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=self.embedding_dimension,
                    distance=models.Distance.COSINE,
                ),
            )

    def add_chunks(
        self,
        chunks: list[RetrievedChunk],
        embeddings: list[list[float]],
    ) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError(
                "The number of chunks and embeddings must match."
            )

        if not chunks:
            return 0

        points = []

        for chunk, embedding in zip(chunks, embeddings):
            if len(embedding) != self.embedding_dimension:
                raise ValueError(
                    "Embedding dimension does not match the collection."
                )

            point_id = str(
                uuid5(
                    NAMESPACE_URL,
                    f"{chunk.document_id}:{chunk.chunk_index}",
                )
            )

            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "document_id": chunk.document_id,
                        "document_title": chunk.document_title,
                        "category": chunk.category,
                        "chunk_index": chunk.chunk_index,
                        "content": chunk.content,
                    },
                )
            )

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )

        return len(points)

    def search(
        self,
        query_embedding: list[float],
        limit: int = 5,
        category: str | None = None,
        score_threshold: float | None = None,
    ) -> list[dict]:
        if len(query_embedding) != self.embedding_dimension:
            raise ValueError(
                "Query embedding dimension does not match the collection."
            )

        if limit < 1 or limit > 100:
            raise ValueError("limit must be between 1 and 100.")

        if (
            score_threshold is not None
            and not -1.0 <= score_threshold <= 1.0
        ):
            raise ValueError(
                "score_threshold must be between -1.0 and 1.0."
            )

        query_filter = None

        if category is not None:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="category",
                        match=models.MatchValue(value=category),
                    )
                ]
            )

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            query_filter=query_filter,
            score_threshold=score_threshold,
            limit=limit,
            with_payload=True,
        )

        results = []

        for point in response.points:
            payload = point.payload or {}

            results.append(
                {
                    "document_id": payload["document_id"],
                    "document_title": payload["document_title"],
                    "category": payload["category"],
                    "chunk_index": payload["chunk_index"],
                    "content": payload["content"],
                    "score": point.score,
                }
            )

        return results

    def delete_document_chunks(self, document_id: int) -> None:
        if document_id <= 0:
            raise ValueError("Document ID must be greater than zero.")

        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(
                                value=document_id,
                            ),
                        )
                    ]
                )
            ),
            wait=True,
        )

    def close(self) -> None:
        self.client.close()
