
from pydantic import BaseModel, ConfigDict


class RetrievedChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: int
    document_title: str
    category: str
    chunk_index: int
    content: str
    score: float


class RetrievalResponse(BaseModel):
    query: str
    results: list[RetrievedChunkResponse]
    has_results: bool
