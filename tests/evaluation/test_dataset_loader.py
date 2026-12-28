
import json

import pytest

from evaluation.dataset_loader import load_evaluation_dataset


@pytest.fixture
def valid_dataset():
    return {
        "dataset_name": "Test Dataset",
        "version": "1.0",
        "cases": [
            {
                "id": "TEST-001",
                "question": "How can I reset my password?",
                "expected_answer": "Use Forgot Password.",
                "relevant_chunks": [
                    {
                        "document_id": 3,
                        "chunk_index": 0,
                    }
                ],
                "category": "account",
                "expected_to_have_context": True,
            }
        ],
    }


@pytest.fixture
def dataset_file(tmp_path, valid_dataset):
    path = tmp_path / "dataset.json"

    path.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    return path


def test_load_dataset_returns_valid_data(dataset_file):
    result = load_evaluation_dataset(dataset_file)

    assert result["dataset_name"] == "Test Dataset"
    assert len(result["cases"]) == 1
    assert result["cases"][0]["id"] == "TEST-001"


def test_load_dataset_raises_error_for_missing_file(tmp_path):
    missing_path = tmp_path / "missing.json"

    with pytest.raises(
        FileNotFoundError,
        match="Evaluation dataset not found",
    ):
        load_evaluation_dataset(missing_path)


def test_load_dataset_rejects_invalid_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(
        ValueError,
        match="invalid JSON",
    ):
        load_evaluation_dataset(path)


def test_load_dataset_rejects_non_object_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("[]", encoding="utf-8")

    with pytest.raises(
        ValueError,
        match="must be a JSON object",
    ):
        load_evaluation_dataset(path)


def test_load_dataset_rejects_missing_cases(dataset_file, valid_dataset):
    valid_dataset.pop("cases")

    dataset_file.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="cases list",
    ):
        load_evaluation_dataset(dataset_file)


def test_load_dataset_rejects_missing_case_fields(
    dataset_file,
    valid_dataset,
):
    valid_dataset["cases"][0].pop("question")

    dataset_file.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="missing fields",
    ):
        load_evaluation_dataset(dataset_file)


def test_load_dataset_rejects_duplicate_case_ids(
    dataset_file,
    valid_dataset,
):
    duplicate = valid_dataset["cases"][0].copy()
    valid_dataset["cases"].append(duplicate)

    dataset_file.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="Duplicate evaluation case ID",
    ):
        load_evaluation_dataset(dataset_file)


def test_load_dataset_rejects_invalid_chunk_identifier(
    dataset_file,
    valid_dataset,
):
    valid_dataset["cases"][0]["relevant_chunks"][0]["chunk_index"] = -1

    dataset_file.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="invalid chunk identifiers",
    ):
        load_evaluation_dataset(dataset_file)


def test_load_dataset_rejects_invalid_context_expectation(
    dataset_file,
    valid_dataset,
):
    valid_dataset["cases"][0]["expected_to_have_context"] = "yes"

    dataset_file.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="invalid context expectation",
    ):
        load_evaluation_dataset(dataset_file)
