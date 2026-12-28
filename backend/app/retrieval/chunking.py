


import re
from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    content: str


def split_into_sentences(text: str) -> list[str]:
    paragraphs = [
        paragraph.strip()
        for paragraph in text.splitlines()
        if paragraph.strip()
    ]

    sentences = []

    for paragraph in paragraphs:
        parts = re.split(r"(?<=[.!?])\s+", paragraph)

        sentences.extend(
            part.strip()
            for part in parts
            if part.strip()
        )

    return sentences


def chunk_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[TextChunk]:
    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative.")

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")

    sentences = split_into_sentences(text)

    chunks = []
    current_sentences = []
    current_word_count = 0

    def add_chunk(content: str):
        chunks.append(
            TextChunk(
                chunk_index=len(chunks),
                content=content,
            )
        )

    def flush_current():
        nonlocal current_sentences, current_word_count

        if current_sentences:
            add_chunk(" ".join(current_sentences))
            current_sentences = []
            current_word_count = 0

    for sentence in sentences:
        words = sentence.split()
        sentence_word_count = len(words)

        # Handle sentences longer than the configured chunk size.
        if sentence_word_count > chunk_size:
            flush_current()

            step = chunk_size - chunk_overlap

            for start in range(0, sentence_word_count, step):
                end = min(start + chunk_size, sentence_word_count)

                add_chunk(" ".join(words[start:end]))

                if end == sentence_word_count:
                    break

            continue

        # Start a new chunk when adding this sentence exceeds the limit.
        if (
            current_sentences
            and current_word_count + sentence_word_count > chunk_size
        ):
            previous_sentences = current_sentences.copy()
            flush_current()

            # Preserve complete sentences within the overlap budget.
            overlap_sentences = []
            overlap_word_count = 0

            for previous_sentence in reversed(previous_sentences):
                previous_word_count = len(previous_sentence.split())

                if overlap_word_count + previous_word_count > chunk_overlap:
                    break

                overlap_sentences.insert(0, previous_sentence)
                overlap_word_count += previous_word_count

            current_sentences = overlap_sentences
            current_word_count = overlap_word_count

        current_sentences.append(sentence)
        current_word_count += sentence_word_count

    flush_current()

    return chunks
