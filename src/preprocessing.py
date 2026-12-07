"""Unicode-safe input validation and plain-text export."""

from unicodedata import category


def validate_text(text: str) -> str:
    """Trim surrounding whitespace and preserve internal punctuation and Unicode."""
    cleaned = text.strip()
    if not any(
        not char.isspace() and category(char) not in {"Cc", "Cf", "Cs"}
        for char in cleaned
    ):
        raise ValueError("Enter some text to summarize.")
    try:
        cleaned.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("The text contains invalid Unicode.") from error
    return cleaned


def encode_text_export(text: str) -> bytes:
    """Encode plain text without changing content or line endings."""
    return text.encode("utf-8")
