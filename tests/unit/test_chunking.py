
import pytest

from backend.app.retrieval.chunking import TextChunk, chunk_text


def test_chunk_text_returns_empty_list_for_empty_input():
    assert chunk_text("") == []
    assert chunk_text("   ") == []


def test_chunk_text_creates_single_chunk():
    result = chunk_text("one two three", chunk_size=5, chunk_overlap=1)

    assert result == [
        TextChunk(chunk_index=0, content="one two three")
    ]


def test_chunk_text_creates_multiple_chunks_with_overlap():
    text = " ".join(f"word{i}" for i in range(1, 21))

    result = chunk_text(text, chunk_size=10, chunk_overlap=2)

    assert len(result) == 3
    assert result[0].content.endswith("word10")
    assert result[1].content.startswith("word9 word10")
    assert result[2].content == "word17 word18 word19 word20"


def test_chunk_indexes_start_at_zero():
    text = " ".join(f"word{i}" for i in range(1, 21))

    result = chunk_text(text, chunk_size=10, chunk_overlap=2)

    assert [chunk.chunk_index for chunk in result] == [0, 1, 2]


@pytest.mark.parametrize("chunk_size", [0, -1])
def test_chunk_text_rejects_invalid_chunk_size(chunk_size):
    with pytest.raises(ValueError, match="chunk_size"):
        chunk_text("some text", chunk_size=chunk_size)


def test_chunk_text_rejects_negative_overlap():
    with pytest.raises(ValueError, match="chunk_overlap"):
        chunk_text("some text", chunk_size=10, chunk_overlap=-1)


def test_chunk_text_rejects_overlap_equal_to_chunk_size():
    with pytest.raises(ValueError, match="smaller than chunk_size"):
        chunk_text("some text", chunk_size=10, chunk_overlap=10)


def test_chunk_text_preserves_sentence_boundaries():
    text = (
        "Reset your password using the login page. "
        "Enter your registered email address. "
        "Follow the reset link to create a new password."
    )

    result = chunk_text(text, chunk_size=12, chunk_overlap=0)

    assert len(result) == 2
    assert result[0].content == (
        "Reset your password using the login page. "
        "Enter your registered email address."
    )
    assert result[1].content == (
        "Follow the reset link to create a new password."
    )


def test_chunk_text_splits_oversized_sentence():
    text = " ".join(f"word{i}" for i in range(1, 16))

    result = chunk_text(text, chunk_size=10, chunk_overlap=2)

    assert len(result) == 2
    assert len(result[0].content.split()) == 10
    assert len(result[1].content.split()) == 7
    assert result[1].content.startswith("word9 word10")
