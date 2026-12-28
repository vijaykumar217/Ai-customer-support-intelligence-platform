
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from backend.app.retrieval.embedding_service import EmbeddingService


@patch("backend.app.retrieval.embedding_service.SentenceTransformer")
def test_embedding_service_initializes_model(mock_transformer):
    mock_model = MagicMock()
    mock_model.get_embedding_dimension.return_value = 384
    mock_transformer.return_value = mock_model

    service = EmbeddingService()

    mock_transformer.assert_called_once_with(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
    )
    assert service.embedding_dimension == 384


@patch("backend.app.retrieval.embedding_service.SentenceTransformer")
def test_embed_text_returns_vector(mock_transformer):
    mock_model = MagicMock()
    mock_model.get_embedding_dimension.return_value = 384
    mock_model.encode.return_value = np.array([0.1, 0.2, 0.3])
    mock_transformer.return_value = mock_model

    service = EmbeddingService()

    result = service.embed_text("I cannot reset my password.")

    assert result == [0.1, 0.2, 0.3]
    mock_model.encode.assert_called_once_with(
        "I cannot reset my password.",
        normalize_embeddings=True,
        convert_to_numpy=True,
    )


@patch("backend.app.retrieval.embedding_service.SentenceTransformer")
def test_embed_text_rejects_empty_text(mock_transformer):
    mock_model = MagicMock()
    mock_model.get_embedding_dimension.return_value = 384
    mock_transformer.return_value = mock_model

    service = EmbeddingService()

    with pytest.raises(ValueError, match="Text cannot be empty"):
        service.embed_text("")

    mock_model.encode.assert_not_called()


@patch("backend.app.retrieval.embedding_service.SentenceTransformer")
def test_embed_texts_returns_empty_list_for_empty_input(
    mock_transformer,
):
    mock_model = MagicMock()
    mock_model.get_embedding_dimension.return_value = 384
    mock_transformer.return_value = mock_model

    service = EmbeddingService()

    result = service.embed_texts([])

    assert result == []
    mock_model.encode.assert_not_called()


@patch("backend.app.retrieval.embedding_service.SentenceTransformer")
def test_embed_texts_returns_multiple_vectors(mock_transformer):
    mock_model = MagicMock()
    mock_model.get_embedding_dimension.return_value = 384
    mock_model.encode.return_value = np.array(
        [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
        ]
    )
    mock_transformer.return_value = mock_model

    service = EmbeddingService()

    result = service.embed_texts(
        [
            "I cannot reset my password.",
            "How do I update my payment method?",
        ]
    )

    assert result == [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]
    mock_model.encode.assert_called_once_with(
        [
            "I cannot reset my password.",
            "How do I update my payment method?",
        ],
        batch_size=32,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )


@patch("backend.app.retrieval.embedding_service.SentenceTransformer")
def test_embed_texts_rejects_empty_text_inside_list(
    mock_transformer,
):
    mock_model = MagicMock()
    mock_model.get_embedding_dimension.return_value = 384
    mock_transformer.return_value = mock_model

    service = EmbeddingService()

    with pytest.raises(
        ValueError,
        match="Texts cannot contain empty values",
    ):
        service.embed_texts(["Valid text", "   "])

    mock_model.encode.assert_not_called()
