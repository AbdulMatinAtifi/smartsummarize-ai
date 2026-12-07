"""Planned languages and their reading directions."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal
from unicodedata import name


@dataclass(frozen=True, slots=True)
class Language:
    name: str
    tier: Literal["primary", "additional", "experimental"]
    direction: Literal["ltr", "rtl"] = "ltr"


LANGUAGES = MappingProxyType({
    "en": Language("English", "primary"),
    "fa": Language("Persian", "primary", "rtl"),
    "ps": Language("Pashto", "primary", "rtl"),
    "zh": Language("Chinese", "primary"),
    "ur": Language("Urdu", "primary", "rtl"),
    "ar": Language("Arabic", "primary", "rtl"),
    "tr": Language("Turkish", "additional"),
    "fr": Language("French", "additional"),
    "es": Language("Spanish", "additional"),
    "ru": Language("Russian", "additional"),
    "hi": Language("Hindi", "additional"),
    "ja": Language("Japanese", "additional"),
    "ko": Language("Korean", "additional"),
    "prs": Language("Dari", "experimental", "rtl"),
})


def detect_language(text: str) -> str | None:
    """Suggest a language from distinctive script cues, or abstain."""
    labels = {name(char, "").partition(" ")[0] for char in text if char.isalpha()}
    if labels == {"ARABIC"} and sum(char in "ټډړږښڅځڼ" for char in text) >= 2:
        return "ps"
    if labels == {"HANGUL"}:
        return "ko"
    if labels and labels <= {"CJK", "HIRAGANA", "KATAKANA"}:
        if labels & {"HIRAGANA", "KATAKANA"}:
            return "ja"
        return "zh"
    if labels == {"LATIN"}:
        words = set(text.casefold().split())
        indicators = {"the", "this", "that", "with", "from", "of", "and", "for"}
        if len(words & indicators) >= 2:
            return "en"
    # A shared Arabic script is insufficient to distinguish Persian and Dari.
    return None
