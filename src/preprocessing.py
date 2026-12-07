"""Unicode-safe input validation and plain-text export."""

import re
from unicodedata import category

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?؟۔])\s+|(?<=[。！？])\s*|\n+")


def split_sentences(text: str) -> list[str]:
    """Split multilingual text while preserving source sentence text."""
    return list(filter(None, map(str.strip, _SENTENCE_BOUNDARY.split(text))))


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
