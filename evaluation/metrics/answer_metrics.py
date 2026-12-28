ABSTENTION_ANSWERS = {
    (
        "I do not have enough verified information "
        "to answer this question."
    ).casefold(),
    (
        "I do not have enough verified information "
        "to answer that question."
    ).casefold(),
}


def evaluate_abstention(
    answer: str,
    expected_behavior: str,
) -> bool:
    """Check whether the answer follows expected abstention behavior."""

    if expected_behavior not in {"answer", "abstain"}:
        raise ValueError("Invalid expected behavior.")

    if not isinstance(answer, str):
        raise ValueError("Answer must be a string.")

    actual_abstention = (
        answer.strip().casefold()
        in ABSTENTION_ANSWERS
    )

    expected_abstention = (
        expected_behavior == "abstain"
    )

    return actual_abstention == expected_abstention


def evaluate_answer_presence(
    answer: str,
    expected_behavior: str,
) -> bool:
    """Check whether an expected answer is present."""

    if expected_behavior not in {"answer", "abstain"}:
        raise ValueError("Invalid expected behavior.")

    if not isinstance(answer, str):
        raise ValueError("Answer must be a string.")

    if expected_behavior == "answer":
        return bool(answer.strip())

    return True


def evaluate_source_attribution(
    actual_sources: list[dict],
    expected_source_ids: list[int],
) -> bool:
    """Check whether returned source IDs match expected IDs."""

    if not isinstance(actual_sources, list):
        raise ValueError("Actual sources must be a list.")

    if not isinstance(expected_source_ids, list):
        raise ValueError("Expected source IDs must be a list.")

    actual_ids = set()

    for source in actual_sources:
        if not isinstance(source, dict):
            raise ValueError("Each source must be an object.")

        document_id = source.get("document_id")

        if not isinstance(document_id, int) or isinstance(document_id, bool):
            raise ValueError("Source document ID must be an integer.")

        actual_ids.add(document_id)

    if any(
        not isinstance(document_id, int)
        or isinstance(document_id, bool)
        for document_id in expected_source_ids
    ):
        raise ValueError("Expected source IDs must be integers.")

    expected_ids = set(expected_source_ids)

    if not expected_ids:
        return not actual_ids

    return expected_ids.issubset(actual_ids)
