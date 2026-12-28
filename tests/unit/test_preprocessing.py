from backend.app.retrieval.preprocessing import normalize_text


def test_normalize_text_returns_empty_string_for_empty_input():
    assert normalize_text("") == ""
    assert normalize_text("   ") == ""


def test_normalize_text_removes_leading_and_trailing_whitespace():
    text = "   Hello customer support   "

    assert normalize_text(text) == "Hello customer support"


def test_normalize_text_reduces_multiple_spaces():
    text = "Reset    your     password"

    assert normalize_text(text) == "Reset your password"


def test_normalize_text_reduces_multiple_blank_lines():
    text = "First paragraph\n\n\n\nSecond paragraph"

    assert normalize_text(text) == "First paragraph\n\nSecond paragraph"


def test_normalize_text_handles_windows_line_endings():
    text = "First line\r\nSecond line"

    assert normalize_text(text) == "First line\nSecond line"


def test_normalize_text_preserves_paragraph_separation():
    text = "First paragraph.\n\nSecond paragraph."

    assert normalize_text(text) == "First paragraph.\n\nSecond paragraph."


def test_normalize_text_reduces_tabs_and_spaces():
    text = "Reset\t\t your   password"

    assert normalize_text(text) == "Reset your password"
