"""Planned languages and their reading directions."""

import re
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


# These signatures provide evidence of a mismatch. Shared-script or short text
# can remain ambiguous, particularly between Persian and Dari.
_LANGUAGE_CUES = {
    "en": {"the", "and", "with", "from", "will", "was", "were", "this", "that"},
    "fr": {"le", "les", "une", "des", "dans", "avec", "pour", "est", "sera", "ont"},
    "es": {"los", "las", "una", "para", "que", "está", "será", "con", "del"},
    "tr": {"bir", "için", "ve", "ile", "olarak", "değil", "olacak"},
    "fa": {"است", "شود", "کرد", "خواهد", "شهرداری", "اتوبوس", "خیابان", "مسافران"},
    "prs": {"شاروالی", "موتر", "سرک", "دواخانه", "مکتب", "شفاخانه", "چاشت", "بس"},
    "ur": {"اور", "ہے", "ہیں", "میں", "نے", "کے", "کی", "ہوگا", "جاتا", "لیے"},
    "ps": {"د", "په", "به", "چې", "له", "تر", "لپاره", "غونډه", "ورځ"},
    "ar": {"التي", "الذي", "في", "من", "على", "إلى", "سوف", "أعلنت", "يوم"},
}


def language_evidence(text: str) -> str | None:
    """Return a distinctive language signal, with abstention on close matches."""
    detected = detect_language(text)
    if detected in {"ps", "zh", "ja", "ko"}:
        return detected
    tokens = set(re.findall(r"[^\W\d_]+", text.casefold()))
    scores = {code: len(tokens & cues) for code, cues in _LANGUAGE_CUES.items()}
    best, second, third = sorted(scores, key=scores.get, reverse=True)[:3]
    if {best, second} == {"fa", "prs"} and scores[best] - scores[third] >= 2:
        return best
    if scores[best] >= 2 and scores[best] - scores[second] >= 2:
        return best
    return None


_VARIETY_CUES = {
    "fa": {"شهرداری", "خیابان", "اتوبوس", "داروخانه", "بیمارستان", "مدرسه", "ماشین"},
    "prs": {"شاروالی", "سرک", "دواخانه", "مکتب", "شفاخانه", "موتر", "چاشت"},
}


def iranian_variety_evidence(text: str) -> str | None:
    """Flag only a cluster of contrasting dialect choices."""
    tokens = set(re.findall(r"[^\W\d_]+", text.casefold()))
    for code, other in (("fa", "prs"), ("prs", "fa")):
        if len(tokens & _VARIETY_CUES[code]) >= 3 and not tokens & _VARIETY_CUES[other]:
            return code
    return None


def incompatible_languages(first: str, second: str) -> bool:
    """Treat Persian and Dari signals as a shared family for mismatch checks."""
    return first != second and {first, second} != {"fa", "prs"}
