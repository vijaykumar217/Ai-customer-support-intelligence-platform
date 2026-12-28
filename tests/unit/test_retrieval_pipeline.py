
from backend.app.retrieval.pipeline import process_document


def test_process_document_returns_empty_list_for_empty_input():
    assert process_document("") == []
    assert process_document("   ") == []


def test_process_document_normalizes_text_before_chunking():
    text = (
        "  Reset    your password using the login page.  "
        "\n\n\n"
        " Enter your registered email address. "
    )

    result = process_document(
        text,
        chunk_size=20,
        chunk_overlap=0,
    )

    assert len(result) == 1
    assert result[0].content == (
        "Reset your password using the login page. "
        "Enter your registered email address."
    )


def test_process_document_creates_multiple_chunks():
    text = " ".join(f"word{i}" for i in range(1, 21))

    result = process_document(
        text,
        chunk_size=10,
        chunk_overlap=2,
    )

    assert len(result) == 3
    assert result[0].chunk_index == 0
    assert result[1].chunk_index == 1
    assert result[2].chunk_index == 2


def test_process_document_preserves_sentence_boundaries():
    text = (
        "Reset your password using the login page. "
        "Enter your registered email address. "
        "Follow the reset link to create a new password."
    )

    result = process_document(
        text,
        chunk_size=12,
        chunk_overlap=0,
    )

    assert len(result) == 2
    assert result[0].content.endswith(
        "Enter your registered email address."
    )


def test_process_document_passes_invalid_chunk_settings():
    import pytest

    with pytest.raises(ValueError, match="chunk_size"):
        process_document("Some document content", chunk_size=0)
