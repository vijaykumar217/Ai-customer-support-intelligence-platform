
import json
from pathlib import Path
from typing import Any


DEFAULT_DATASET_PATH = (
    Path(__file__).parent
    / "datasets"
    / "rag_evaluation.json"
)


REQUIRED_CASE_FIELDS = {
    "id",
    "question",
    "expected_answer",
    "relevant_chunks",
    "category",
    "expected_to_have_context",
}


def load_evaluation_dataset(
    dataset_path: Path | str = DEFAULT_DATASET_PATH,
) -> dict[str, Any]:
    """Load and validate the RAG evaluation dataset."""

    path = Path(dataset_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Evaluation dataset not found: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            dataset = json.load(file)

    except json.JSONDecodeError as exc:
        raise ValueError(
            "Evaluation dataset contains invalid JSON."
        ) from exc

    if not isinstance(dataset, dict):
        raise ValueError(
            "Evaluation dataset must be a JSON object."
        )

    if not isinstance(dataset.get("dataset_name"), str):
        raise ValueError(
            "Dataset name must be a string."
        )

    if not isinstance(dataset.get("cases"), list):
        raise ValueError(
            "Dataset must contain a cases list."
        )

    case_ids = set()

    for index, case in enumerate(dataset["cases"]):

        if not isinstance(case, dict):
            raise ValueError(
                f"Evaluation case at index {index} must be an object."
            )

        missing_fields = REQUIRED_CASE_FIELDS - case.keys()

        if missing_fields:
            raise ValueError(
                f"Evaluation case at index {index} "
                f"is missing fields: {sorted(missing_fields)}"
            )

        if not isinstance(case["id"], str) or not case["id"].strip():
            raise ValueError(
                f"Evaluation case at index {index} has an invalid ID."
            )

        if case["id"] in case_ids:
            raise ValueError(
                f"Duplicate evaluation case ID: {case['id']}"
            )

        case_ids.add(case["id"])

        if not isinstance(case["question"], str) or not case["question"].strip():
            raise ValueError(
                f"Evaluation case {case['id']} has an invalid question."
            )

        if not isinstance(case["expected_answer"], str):
            raise ValueError(
                f"Evaluation case {case['id']} has an invalid expected answer."
            )

        if not isinstance(case["relevant_chunks"], list):
            raise ValueError(
                f"Evaluation case {case['id']} has invalid relevant chunks."
            )

        if not isinstance(case["category"], str):
            raise ValueError(
                f"Evaluation case {case['id']} has an invalid category."
            )

        if not isinstance(case["expected_to_have_context"], bool):
            raise ValueError(
                f"Evaluation case {case['id']} has an invalid context expectation."
            )

        for chunk in case["relevant_chunks"]:

            if not isinstance(chunk, dict):
                raise ValueError(
                    f"Evaluation case {case['id']} contains an invalid chunk."
                )

            if (
            not isinstance(chunk.get("document_id"), int)
            or isinstance(chunk.get("document_id"), bool)
            or not isinstance(chunk.get("chunk_index"), int)
            or isinstance(chunk.get("chunk_index"), bool)
            or chunk["document_id"] < 1
            or chunk["chunk_index"] < 0
            ):
                raise ValueError(
                    f"Evaluation case {case['id']} contains invalid chunk identifiers."
                )

    return dataset
