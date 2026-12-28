
from backend.app.retrieval.chunking import TextChunk, chunk_text
from backend.app.retrieval.preprocessing import normalize_text


def process_document(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[TextChunk]:
    cleaned_text = normalize_text(text)

    if not cleaned_text:
        return []

    return chunk_text(
        cleaned_text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
