import pytest

from evaluation.metrics.answer_metrics import (
    ABSTENTION_ANSWERS,
    evaluate_abstention,
    evaluate_answer_presence,
    evaluate_source_attribution,
)


def test_evaluate_abstention_accepts_expected_abstention():
    assert evaluate_abstention(
        "I do not have enough verified information to answer this question.",
        "abstain",
    ) is True


def test_evaluate_abstention_rejects_unexpected_abstention():
    assert evaluate_abstention(
        "I do not have enough verified information to answer this question.",
        "answer",
    ) is False


def test_evaluate_abstention_accepts_expected_answer():
    assert evaluate_abstention(
        "Your password was reset successfully.",
        "answer",
    ) is True


def test_evaluate_abstention_rejects_unexpected_answer():
    assert evaluate_abstention(
        "Your password was reset successfully.",
        "abstain",
    ) is False


def test_evaluate_abstention_accepts_alternate_abstention():
    assert evaluate_abstention(
        "I do not have enough verified information to answer that question.",
        "abstain",
    ) is True


def test_evaluate_abstention_rejects_invalid_behavior():
    with pytest.raises(ValueError, match="Invalid expected behavior"):
        evaluate_abstention("Some answer", "invalid")


def test_evaluate_abstention_rejects_non_string_answer():
    with pytest.raises(ValueError, match="Answer must be a string"):
        evaluate_abstention(None, "abstain")


def test_evaluate_answer_presence_for_answer():
    assert evaluate_answer_presence("Some answer", "answer") is True


def test_evaluate_answer_presence_for_empty_answer():
    assert evaluate_answer_presence("", "answer") is False


def test_evaluate_answer_presence_for_abstention():
    assert evaluate_answer_presence("", "abstain") is True


def test_evaluate_answer_presence_rejects_invalid_behavior():
    with pytest.raises(ValueError, match="Invalid expected behavior"):
        evaluate_answer_presence("Some answer", "invalid")


def test_evaluate_source_attribution_matches_expected_ids():
    assert evaluate_source_attribution(
        [{"document_id": 1}, {"document_id": 2}],
        [1, 2],
    ) is True


def test_evaluate_source_attribution_rejects_missing_ids():
    assert evaluate_source_attribution(
        [{"document_id": 1}],
        [1, 2],
    ) is False


def test_evaluate_source_attribution_with_empty_expected_ids():
    assert evaluate_source_attribution([], []) is True


def test_evaluate_source_attribution_rejects_invalid_source():
    with pytest.raises(ValueError):
        evaluate_source_attribution([{"document_id": "1"}], [1])


def test_evaluate_source_attribution_rejects_invalid_expected_id():
    with pytest.raises(ValueError):
        evaluate_source_attribution([], ["1"])
