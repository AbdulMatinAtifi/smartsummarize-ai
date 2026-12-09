"""Planned languages and their reading directions."""

import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal
from unicodedata import category, name


@dataclass(frozen=True, slots=True)
class Language:
    name: str
    tier: Literal["primary", "additional", "experimental"]
    direction: Literal["ltr", "rtl"] = "ltr"


PERSIAN_DARI = "fa-prs"
# The detector can return the family label as well as an individual code.
MANUAL_ONLY = frozenset({"fa", "prs", PERSIAN_DARI})
MANUAL_ONLY_ERROR = (
    "Auto cannot tell Persian from Dari. Choose Persian or Dari in the Language menu."
)
_PASHTO_LETTERS = "ټډړږښڅځڼ"
_NON_ARABIC_LETTERS = "پچژگ"
_URDU_LETTERS = "ےںہھ"
_ARABIC_ARTICLE_MIN_COUNT = 3
_ARABIC_ARTICLE_MIN_SHARE = 0.20
_PERSIAN_GRAMMAR_CUES = {
    "این", "اینکه", "را", "باید", "نباید", "نیست", "باشد", "بود",
    "خواهد", "چنین", "کسی",
}
_QUOTED_SPAN = re.compile(r"«[^»]*»|“[^”]*”")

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


def language_info(code: str) -> Language:
    if code == PERSIAN_DARI:
        return Language("Persian / Dari", "experimental", "rtl")
    return LANGUAGES[code]


def _script_labels(text: str) -> set[str]:
    return {name(char, "").partition(" ")[0] for char in text if char.isalpha()}


def _script_language(text: str, labels: set[str]) -> str | None:
    if labels == {"ARABIC"} and sum(char in _PASHTO_LETTERS for char in text) >= 2:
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
    return None


# These signatures provide evidence of a mismatch. Shared-script or short text
# can remain ambiguous, particularly between Persian and Dari.
_LANGUAGE_CUES = {
    "en": {"the", "and", "with", "from", "will", "was", "were", "this", "that"},
    "fr": {"le", "les", "une", "des", "dans", "avec", "pour", "est", "sera", "ont"},
    "es": {"los", "las", "una", "para", "que", "está", "será", "con", "del"},
    "tr": {"bir", "için", "ve", "ile", "olarak", "değil", "olacak"},
    "fa": {"است", "شود", "کرد", "خواهد", "شهرداری", "اتوبوس", "خیابان", "مسافران"},
    "prs": {"شاروالی", "موتر", "سرک", "دواخانه", "مکتب", "شفاخانه", "چاشت"},
    "ur": {"اور", "ہے", "ہیں", "میں", "نے", "کے", "کی", "ہوگا", "جاتا", "لیے"},
    "ps": {"د", "په", "به", "چې", "له", "تر", "لپاره", "غونډه", "ورځ"},
    "ar": {"التي", "الذي", "في", "من", "على", "إلى", "سوف", "أعلنت", "يوم"},
}


def _language_tokens(text: str) -> set[str]:
    return set(re.findall(r"[^\W\d_]+", text.casefold()))


def _language_scores(tokens: set[str]) -> dict[str, int]:
    return {code: len(tokens & cues) for code, cues in _LANGUAGE_CUES.items()}


def _scored_language(scores: dict[str, int]) -> str | None:
    best, second, third = sorted(scores, key=scores.__getitem__, reverse=True)[:3]
    if {best, second} == {"fa", "prs"} and scores[best] - scores[third] >= 2:
        return best
    if scores[best] >= 2 and scores[best] - scores[second] >= 2:
        return best
    return None


def _arabic_forms(text: str) -> tuple[int, float, bool]:
    unmarked = "".join(char for char in text if not category(char).startswith("M"))
    words = re.findall(r"[^\W\d_]+", unmarked)
    articles = sum(word.startswith("ال") and len(word) > 3 for word in words)
    return (
        articles,
        articles / len(words) if words else 0.0,
        any(char in text for char in "ةًٌٍ"),
    )


def detect_language(text: str) -> str | None:
    """Suggest a language from script, structural cues, and shared-family evidence."""
    labels = _script_labels(text)
    detected = _script_language(text, labels)
    if detected:
        return detected
    if "ARABIC" not in labels or labels - {"ARABIC", "LATIN"}:
        return None
    if "LATIN" in labels:
        letters = [char for char in text if char.isalpha()]
        if sum(name(char).startswith("LATIN ") for char in letters) > len(letters) / 10:
            return None

    # Prefer the surrounding prose when it contains enough unquoted text.
    unquoted = _QUOTED_SPAN.sub(" ", text)
    if len(unquoted.split()) >= 8:
        text = unquoted
    tokens = _language_tokens(text)
    scores = _language_scores(tokens)
    scored = _scored_language(scores)
    pashto_letters = any(char in _PASHTO_LETTERS for char in text)
    if max(scores["fa"], scores["ar"], scores["ur"]) < 2 and (
        ("چې" in tokens and scores["ps"] >= 2)
        or (pashto_letters and {"به", "شي"} <= tokens)
    ):
        return "ps"
    if scored == "ur" and any(char in _URDU_LETTERS for char in text):
        return "ur"

    articles, share, arabic_form = _arabic_forms(text)
    persian_letter_words = sum(
        any(char in _NON_ARABIC_LETTERS for char in word) for word in tokens
    )
    persian_grammar = len(tokens & _PERSIAN_GRAMMAR_CUES) >= 3
    contrary_family = bool(
        tokens & (_LANGUAGE_CUES["ur"] | {"چې", "غونډه", "ورځ", "لپاره"})
        or pashto_letters
    )
    if (
        articles >= _ARABIC_ARTICLE_MIN_COUNT
        and share >= _ARABIC_ARTICLE_MIN_SHARE
        and arabic_form
        and not contrary_family
        and (
            persian_letter_words == 0
            or (persian_letter_words == 1 and scores["ar"] >= 2)
        )
        and not (persian_grammar or scores["fa"] or tokens & _VARIETY_CUES["prs"])
    ):
        return "ar"
    if (
        (scored == "fa" or persian_grammar)
        and not tokens & _VARIETY_CUES["prs"]
        and not contrary_family
        and not (articles and arabic_form and not persian_letter_words)
        and scores["ar"] < 2
    ):
        return PERSIAN_DARI
    return None


def language_evidence(text: str) -> str | None:
    """Return a distinctive language signal, with abstention on close matches."""
    detected = detect_language(text)
    if detected in {"ps", "zh", "ja", "ko", "ar", "ur"}:
        return detected
    return _scored_language(_language_scores(_language_tokens(text)))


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
