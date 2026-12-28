
import re


def normalize_text(text: str) -> str:
    if not text or not text.strip():
        return ""

    # Normalize Windows and old Mac line endings.
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove leading and trailing whitespace from each line.
    lines = [line.strip() for line in text.split("\n")]

    # Replace multiple blank lines with a single blank line.
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Replace multiple spaces and tabs with a single space.
    text = re.sub(r"[ \t]+", " ", text)

    return text.strip()
