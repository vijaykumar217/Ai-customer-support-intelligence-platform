
from unittest.mock import MagicMock, patch

import pytest

from backend.app.schemas.knowledge_document import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentUpdate,
)
from backend.app.services import knowledge_document_service


@patch(
    "backend.app.services.knowledge_document_service."
    "knowledge_document_repository"
)
def test_create_knowledge_document(mock_repository):
    db = MagicMock()
    document_data = KnowledgeDocumentCreate(
        title="Password Reset Guide",
        content="Steps to reset a customer password.",
        category="Account Access",
    )

    knowledge_document_service.create_knowledge_document(
        db,
        document_data,
    )

    mock_repository.create_knowledge_document.assert_called_once_with(
        db,
        document_data,
    )


def test_get_knowledge_document_rejects_invalid_id():
    db = MagicMock()

    with pytest.raises(ValueError, match="greater than zero"):
        knowledge_document_service.get_knowledge_document(db, 0)


@patch(
    "backend.app.services.knowledge_document_service."
    "knowledge_document_repository"
)
def test_get_knowledge_document_not_found(mock_repository):
    db = MagicMock()
    mock_repository.get_knowledge_document_by_id.return_value = None

    with pytest.raises(ValueError, match="Knowledge document not found"):
        knowledge_document_service.get_knowledge_document(db, 999)


@pytest.mark.parametrize(
    ("skip", "limit"),
    [
        (-1, 10),
        (0, 0),
        (0, 101),
    ],
)
def test_get_knowledge_documents_rejects_invalid_pagination(
    skip,
    limit,
):
    db = MagicMock()

    with pytest.raises(ValueError):
        knowledge_document_service.get_knowledge_documents(
            db,
            skip=skip,
            limit=limit,
        )


def test_get_knowledge_documents_rejects_blank_category():
    db = MagicMock()

    with pytest.raises(ValueError, match="category cannot be empty"):
        knowledge_document_service.get_knowledge_documents(
            db,
            category="   ",
        )


@patch(
    "backend.app.services.knowledge_document_service."
    "knowledge_document_repository"
)
def test_update_knowledge_document_not_found(mock_repository):
    db = MagicMock()
    mock_repository.get_knowledge_document_by_id.return_value = None

    document_data = KnowledgeDocumentUpdate(
        title="Updated Guide",
    )

    with pytest.raises(ValueError, match="Knowledge document not found"):
        knowledge_document_service.update_knowledge_document(
            db,
            999,
            document_data,
        )

    mock_repository.update_knowledge_document.assert_not_called()


@patch(
    "backend.app.services.knowledge_document_service."
    "knowledge_document_repository"
)
def test_deactivate_knowledge_document(mock_repository):
    db = MagicMock()
    document = MagicMock()
    document.is_active = True

    mock_repository.get_knowledge_document_by_id.return_value = document

    knowledge_document_service.deactivate_knowledge_document(
        db,
        1,
    )

    mock_repository.update_knowledge_document.assert_called_once()

    update_data = (
        mock_repository.update_knowledge_document.call_args.args[2]
    )

    assert update_data.is_active is False


@patch(
    "backend.app.services.knowledge_document_service."
    "knowledge_document_repository"
)
def test_deactivate_already_inactive_document(mock_repository):
    db = MagicMock()
    document = MagicMock()
    document.is_active = False

    mock_repository.get_knowledge_document_by_id.return_value = document

    with pytest.raises(
        ValueError,
        match="already inactive",
    ):
        knowledge_document_service.deactivate_knowledge_document(
            db,
            1,
        )

    mock_repository.update_knowledge_document.assert_not_called()
