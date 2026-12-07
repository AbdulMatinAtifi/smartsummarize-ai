"""Conservative literal comparisons. Semantic claims still require review."""

import re
from collections import Counter
from datetime import date
from unicodedata import decimal, normalize

from src.preprocessing import split_sentences

_WORD_NUMBERS = dict(enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split()
))
_WORD_VALUES = {word: str(value) for value, word in _WORD_NUMBERS.items()}
_TOKEN = re.compile(
    r"(?<!\w)(?:\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}|"
    r"\d{1,3}(?:[,٬ \u202f\u00a0]\d{3})+(?:[.٫]\d+)?|"
    r"\d+(?:[.٫]\d+)?|"
    + "|".join(_WORD_VALUES)
    + r")(?!\w)",
    re.IGNORECASE,
)
_WEEKDAYS = (
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
)
_WEEKDAY = re.compile(r"\b(?:" + "|".join(_WEEKDAYS) + r")\b", re.IGNORECASE)
_NAME = re.compile(r"\b[A-Z][a-z]{1,}\b")
_TEMPORAL_PREPOSITION = re.compile(r"\b(?:in|at|on|by|since)\s*$", re.IGNORECASE)
_NEGATION = re.compile(r"\b(?:not|never|no|cannot)\b|n['’]t\b", re.IGNORECASE)
_WORD = re.compile(r"[a-z]+", re.IGNORECASE)
_FUNCTION_WORDS = {
    "a", "an", "the", "of", "to", "on", "in", "is", "are", "was", "were",
    "do", "does", "did", "will", "has", "have", "had", "it", "they", "and",
}


def _ascii_digits(text: str) -> str:
    return "".join(
        str(decimal(char)) if char.isdecimal() else char
        for char in normalize("NFKC", text)
    )


def _fact(token: str) -> tuple[str, str]:
    if "-" in token:
        try:
            return "date", date.fromisoformat(token).isoformat()
        except ValueError:
            return "literal", token
    if ":" in token:
        hour, minute = map(int, token.split(":"))
        return "time", f"{hour:02d}:{minute:02d}"
    if token.casefold() in _WORD_VALUES:
        return "number", _WORD_VALUES[token.casefold()]
    translated = token.replace("٫", ".")
    cleaned = translated.translate(str.maketrans("", "", ",٬ \u202f\u00a0"))
    whole, point, fraction = cleaned.partition(".")
    whole = whole.lstrip("0") or "0"
    fraction = fraction.rstrip("0")
    return "number", f"{whole}.{fraction}" if point and fraction else whole


def _numeric_facts(text: str):
    return (_fact(match[0]) for match in _TOKEN.finditer(_ascii_digits(text)))


def _supports_numbers(source: str, summary: str) -> bool:
    available = Counter(_numeric_facts(source))
    missing = Counter(_numeric_facts(summary)) - available
    projections = Counter()
    for (kind, value), count in available.items():
        if kind == "date":
            projections["number", value[:4]] += count
        elif kind == "time" and value.endswith(":00"):
            projections["number", str(int(value[:2]))] += count
    return not (missing - projections)


def _named_amounts(text: str) -> dict[str, set[str]]:
    pairs: dict[str, set[str]] = {}
    for sentence in split_sentences(_ascii_digits(text)):
        names = [match for match in _NAME.finditer(sentence)
                 if match[0].casefold() not in {*_WEEKDAYS, *_FUNCTION_WORDS}]
        for match in _TOKEN.finditer(sentence):
            kind, value = _fact(match[0])
            if kind != "number":
                continue
            anchor = next(
                (item for item in reversed(names) if item.end() <= match.start()), None,
            )
            if anchor is None:
                continue
            context = sentence[anchor.end():match.start()]
            separate_clause = re.search(r"[,;:]", context)
            if not separate_clause and not _TEMPORAL_PREPOSITION.search(context):
                pairs.setdefault(anchor[0], set()).add(value)
    return pairs


def _content_words(sentence: str) -> set[str]:
    normalized = re.sub(r"n['’]t\b", " not", sentence.casefold())
    without_negation = _NEGATION.sub("", normalized)
    words = set(_WORD.findall(without_negation)) - _FUNCTION_WORDS
    return {_literal_stem(word) for word in words}


def _literal_stem(word: str) -> str:
    if len(word) <= 3:
        return word
    if word.endswith("ed"):
        return word[:-2]
    return word.removesuffix("s").removesuffix("e")


def _changed_negation(source: str, summary: str) -> bool:
    evidence = split_sentences(source)
    for claim in split_sentences(summary):
        words = _content_words(claim)
        if len(words) < 2:
            continue
        # Only compare near-identical clauses with an unambiguous source polarity.
        matching = [
            sentence for sentence in evidence
            if (content := _content_words(sentence))
            and len(words & content) / len(words | content) >= 0.8
        ]
        polarities = {bool(_NEGATION.search(sentence)) for sentence in matching}
        if len(polarities) == 1 and bool(_NEGATION.search(claim)) not in polarities:
            return True
    return False


def literal_difference(source: str, summary: str, language: str | None) -> str | None:
    """Reject specific conflicts while allowing equivalent formatting."""
    if not _supports_numbers(source, summary):
        return "The generated summary introduced a number absent from the evidence."
    if language in {None, "en"}:
        source_days = set(_WEEKDAY.findall(source.casefold()))
        if set(_WEEKDAY.findall(summary.casefold())) - source_days:
            return "The generated summary introduced an unsupported weekday."
        before = _named_amounts(source)
        after = _named_amounts(summary)
        if any(after[name] - before[name] for name in before.keys() & after.keys()):
            return "The generated summary reassigned a named amount."
        if _changed_negation(source, summary):
            return "The generated summary changed the negation of a source statement."
    return None
