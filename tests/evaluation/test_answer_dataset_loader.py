import json

import pytest

from evaluation.answer_dataset_loader import (
    load_answer_evaluation_dataset,
)


def test_load_answer_evaluation_dataset_returns_cases():
    cases = load_answer_evaluation_dataset()

    assert len(cases) == 12
    assert cases[0]["id"] == "ANS-001"


def test_load_answer_evaluation_dataset_validates_expected_fields():
    cases = load_answer_evaluation_dataset()

    required_fields = {
        "id",
        "question",
        "reference_answer",
        "context",
        "expected_behavior",
        "expected_source_ids",
    }

    for case in cases:
        assert required_fields.issubset(case.keys())


def test_load_answer_evaluation_dataset_rejects_missing_file(tmp_path):
    missing_path = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):
        load_answer_evaluation_dataset(missing_path)


def test_load_answer_evaluation_dataset_rejects_invalid_json(tmp_path):
    invalid_path = tmp_path / "invalid.json"
    invalid_path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_answer_evaluation_dataset(invalid_path)


def test_load_answer_evaluation_dataset_rejects_empty_cases(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text(
        json.dumps({"cases": []}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_answer_evaluation_dataset(path)


def test_load_answer_evaluation_dataset_rejects_duplicate_ids(tmp_path):
    case = {
        "id": "ANS-001",
        "question": "How can I reset my password?",
        "reference_answer": "Use the password reset option.",
        "context": "Password reset instructions.",
        "expected_behavior": "answer",
        "expected_source_ids": [3],
    }

    path = tmp_path / "duplicate.json"
    path.write_text(
        json.dumps({"cases": [case, case]}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Duplicate"):
        load_answer_evaluation_dataset(path)


def test_load_answer_evaluation_dataset_rejects_invalid_behavior(tmp_path):
    case = {
        "id": "ANS-001",
        "question": "How can I reset my password?",
        "reference_answer": "Use the password reset option.",
        "context": "Password reset instructions.",
        "expected_behavior": "unknown",
        "expected_source_ids": [3],
    }

    path = tmp_path / "invalid_behavior.json"
    path.write_text(
        json.dumps({"cases": [case]}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="expected behavior"):
        load_answer_evaluation_dataset(path)


def test_load_answer_evaluation_dataset_rejects_invalid_source_ids(tmp_path):
    case = {
        "id": "ANS-001",
        "question": "How can I reset my password?",
        "reference_answer": "Use the password reset option.",
        "context": "Password reset instructions.",
        "expected_behavior": "answer",
        "expected_source_ids": ["3"],
    }

    path = tmp_path / "invalid_sources.json"
    path.write_text(
        json.dumps({"cases": [case]}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Source IDs"):
        load_answer_evaluation_dataset(path)


def test_load_answer_evaluation_dataset_rejects_non_object_case(tmp_path):
    path = tmp_path / "invalid_case.json"
    path.write_text(
        json.dumps({"cases": ["invalid"]}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="object"):
        load_answer_evaluation_dataset(path)
