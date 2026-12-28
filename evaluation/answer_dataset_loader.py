import json
from pathlib import Path


DEFAULT_ANSWER_DATASET_PATH = (
    Path(__file__).parent
    / "datasets"
    / "answers"
    / "answer_evaluation.json"
)


def load_answer_evaluation_dataset(
    dataset_path: str | Path = DEFAULT_ANSWER_DATASET_PATH,
) -> list[dict]:
    """Load and validate the answer evaluation dataset."""

    path = Path(dataset_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Answer evaluation dataset not found: {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Dataset must be a JSON object.")

    cases = data.get("cases")

    if not isinstance(cases, list) or not cases:
        raise ValueError("Dataset must contain a non-empty cases list.")

    required_fields = {
        "id",
        "question",
        "reference_answer",
        "context",
        "expected_behavior",
        "expected_source_ids",
    }

    case_ids = set()

    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Each evaluation case must be an object.")

        missing_fields = required_fields - case.keys()

        if missing_fields:
            raise ValueError(
                f"Evaluation case is missing fields: {sorted(missing_fields)}"
            )

        case_id = case["id"]

        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("Case ID must be a non-empty string.")

        if case_id in case_ids:
            raise ValueError(f"Duplicate evaluation case ID: {case_id}")

        case_ids.add(case_id)

        if not isinstance(case["question"], str) or not case["question"].strip():
            raise ValueError(f"Invalid question in case: {case_id}")

        if not isinstance(case["reference_answer"], str):
            raise ValueError(f"Invalid reference answer in case: {case_id}")

        if not isinstance(case["context"], str):
            raise ValueError(f"Invalid context in case: {case_id}")

        if case["expected_behavior"] not in {"answer", "abstain"}:
            raise ValueError(f"Invalid expected behavior in case: {case_id}")

        source_ids = case["expected_source_ids"]

        if not isinstance(source_ids, list):
            raise ValueError(f"Invalid expected source IDs in case: {case_id}")

        if any(
            not isinstance(source_id, int) or isinstance(source_id, bool)
            for source_id in source_ids
        ):
            raise ValueError(f"Source IDs must be integers in case: {case_id}")

    return cases
