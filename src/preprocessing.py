"""Unicode-safe input validation and plain-text export."""

import re
from unicodedata import category

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?؟۔])\s+|(?<=[。！？])\s*|\n+")


_BALANCED_QUOTE = re.compile(r"«[^«»]*»|“[^“”]*”")


def split_sentences(text: str, *, keep_quoted: bool = False) -> list[str]:
    """Split multilingual text while preserving source sentence text."""
    if not keep_quoted:
        return list(filter(None, map(str.strip, _SENTENCE_BOUNDARY.split(text))))

    quotes = iter(_BALANCED_QUOTE.finditer(text))
    quote = next(quotes, None)
    parts = []
    start = 0
    for separator in _SENTENCE_BOUNDARY.finditer(text):
        while quote and quote.end() <= separator.start():
            quote = next(quotes, None)
        if quote and quote.start() <= separator.start():
            continue
        parts.append(text[start:separator.start()])
        start = separator.end()
    parts.append(text[start:])
    return list(filter(None, map(str.strip, parts)))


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
