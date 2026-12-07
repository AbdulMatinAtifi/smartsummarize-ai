"""Text statistics and character-based reduction."""

from dataclasses import dataclass
from unicodedata import name


@dataclass(frozen=True, slots=True)
class TextStats:
    characters: int
    words: int | None


def count_text(text: str, language_code: str | None = None) -> TextStats:
    """Count code points and estimate words where whitespace separates them."""
    unsegmented = language_code in {"zh", "ja"} or any(
        name(char, "").startswith(("CJK ", "HIRAGANA ", "KATAKANA "))
        for char in text
    )
    words = None
    if not unsegmented:
        words = sum(any(char.isalnum() for char in chunk) for chunk in text.split())
    return TextStats(len(text), words)


def character_reduction(input_characters: int, output_characters: int) -> float | None:
    """Compute percent reduction, undefined for zero input characters."""
    if input_characters < 0 or output_characters < 0:
        raise ValueError("Character counts must be nonnegative.")
    if input_characters == 0:
        return None
    return 100 * (1 - output_characters / input_characters)
