"""Conservative literal comparisons. Semantic claims still require review."""

import re
from collections import Counter
from datetime import date
from unicodedata import category, decimal, normalize

from src.preprocessing import split_sentences

_WORD_NUMBERS = dict(enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split()
))
_WORD_VALUES = {word: str(value) for value, word in _WORD_NUMBERS.items()}
_TOKEN = re.compile(
    r"(?<!\d)(?:\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}(?::\d{2})?|"
    r"\d{1,3}(?:[,٬ \u202f\u00a0]\d{3})+(?:[.٫]\d+)?|"
    r"\d+(?:[.٫]\d+)?)(?!\d)"
    r"|(?<!\w)(?:" + "|".join(_WORD_VALUES) + r")(?!\w)",
    re.IGNORECASE,
)
_WEEKDAYS = (
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
)
_WEEKDAY = re.compile(r"\b(?:" + "|".join(_WEEKDAYS) + r")\b", re.IGNORECASE)
_MONTH_NAMES = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
_MONTHS = re.compile(
    r"\b(?:" + "|".join(_MONTH_NAMES) + r")\b",
    re.IGNORECASE,
)
_MONTH_CONTEXT = re.compile(
    r"\b(?:in|on|during|before|after|by|since|until|last|next)\s*$",
    re.IGNORECASE,
)
_MAY_DAY_BEFORE = re.compile(r"(?<!\d)(?:[1-9]|[12]\d|3[01])\s+$")
_MAY_DAY_AFTER = re.compile(r"\s+(?:[1-9]|[12]\d|3[01])(?!\d)")
_IRANIAN_WEEKDAY = re.compile(
    r"(?<!\w)(?:(?:(?P<prefix>یک|دو|سه|سې|درې|چهار|چار|څلور|پنج)[ \t\u200c]*)?"
    r"شنب[هې]|(?P<friday>جمع[هې])|(?P<atwar>اتوار))(?!\w)"
)
_FRIDAY_NAME_HEAD = re.compile(r"^[ \t\u200c]+(?:خان|ګل|بازار)(?!\w)")
_FRIDAY_TITLE = re.compile(r"(?<!\w)(?:ښاغلی|ملا|حاجی)[ \t]+$")
_FRIDAY_LEFT_CUE = re.compile(r"(?<!\w)(?:تر|روز)[ \t]+$")
_FRIDAY_NEAR_DAY = re.compile(r"(?<!\w)(?:نن|سبا|پرون)[ \t]+$")
_FRIDAY_RIGHT_CUE = re.compile(
    r"^[ \t]+(?:په[ \t]+ورځ|لمونځ|خطبه)(?!\w)"
)
_FRIDAY_RIGHT_OBLIQUE = re.compile(r"^[ \t]+(?:ته|نه)(?!\w)")
_FRIDAY_COPULA = re.compile(r"^[ \t]+(?:ده|وه|دي)(?!\w)")
_WEEKDAY_LIST_JOIN = re.compile(r"[ \t]*(?:[،,][ \t]*(?:او[ \t]+)?|او[ \t]+|یا[ \t]+)")
_IRANIAN_FRIDAY_VERB = re.compile(
    r"^[^.!?؟۔\n]*(?<!\w)می[\u200c ](?:شود|شوند|کند|کنند)(?!\w)"
)
_IRANIAN_DAY_BY_PREFIX = {
    None: "sat",
    "یک": "sun",
    "دو": "mon",
    "سه": "tue",
    "سې": "tue",
    "درې": "tue",
    "چهار": "wed",
    "چار": "wed",
    "څلور": "wed",
    "پنج": "thu",
}
_ARABIC_DAYS = {
    "احد": "sun",
    "اثنين": "mon",
    "ثلاثاء": "tue",
    "اربعاء": "wed",
    "خميس": "thu",
    "جمعة": "fri",
    "سبت": "sat",
}
_ARABIC_WEEKDAY = re.compile(
    r"(?<!\w)(?:ال|يوم[ \t]+|كل[ \t]+(?!احد(?!\w)))"
    r"(احد|اثنين|ثلاثاء|اربعاء|خميس|جمعة|سبت)(?!\w)"
)
_IRANIAN_LETTERS = str.maketrans("يك", "یک")
_ARABIC_HAMZA = str.maketrans("أإٱ", "ااا")
_PASHTO_MEANS = re.compile(
    r"(?<!\w)د\s+((?:(?!د\s)[^\W\d_]+\s+)+?)"
    r"(?:له\s+لارې|په\s+(?:وسیله|واسطه))(?!\w)"
)
_PASHTO_WORD = re.compile(r"[^\W\d_]+")
_PASHTO_REFERENCES = {"دې", "هغه", "هغې", "همدې", "هماغه", "دغې", "دغه"}
_URDU_DAYS = {
    "پیر": "mon",
    "سوموار": "mon",
    "منگل": "tue",
    "بدھ": "wed",
    "جمعرات": "thu",
    "جمعہ": "fri",
    "جمعے": "fri",
    "سنیچر": "sat",
    "ہفتہ": "sat",
    "ہفتے": "sat",
    "اتوار": "sun",
}
_URDU_WEEKDAY = re.compile(
    r"(?<!\w)(ہفتہ(?=\s+کو)|ہفتے(?=\s+کو)|"
    r"پیر|سوموار|منگل|بدھ|جمعرات|جمعہ|جمعے|سنیچر|اتوار)(?!\w)"
)
_CHINESE_WEEKDAY = re.compile(r"(?:周|週|星期|礼拜|禮拜)([一二三四五六日天])")
_NAME = re.compile(r"\b[A-Z][a-z]{1,}\b")
_TEMPORAL_PREPOSITION = re.compile(r"\b(?:in|at|on|by|since)\s*$", re.IGNORECASE)
_YEAR_CONTEXT = re.compile(
    r"\b(?:in|since|during|by|from|until|year)\s*$", re.IGNORECASE,
)
_HOUR_CONTEXT = re.compile(
    r"\b(?:opens?|opened|closes?|closed|starts?|started|ends?|ended|"
    r"departs?|departed|arrives?|arrived|meets?|met|begins?|began|"
    r"reopens?|reopened)\s+(?:at|by|until|before|after)\s*$",
    re.IGNORECASE,
)
_TEMPORAL_END = re.compile(r"\s*(?:$|[.,;!?،。！？](?!\d))")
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
        hour, minute, second = map(int, (token + ":00").split(":")[:3])
        if hour >= 24 or minute >= 60 or second >= 60:
            return "literal", token
        return "time", f"{hour:02d}:{minute:02d}:{second:02d}"
    if token.casefold() in _WORD_VALUES:
        return "number", _WORD_VALUES[token.casefold()]
    translated = token.replace("٫", ".")
    cleaned = translated.translate(str.maketrans("", "", ",٬ \u202f\u00a0"))
    whole, point, fraction = cleaned.partition(".")
    whole = whole.lstrip("0") or "0"
    fraction = fraction.rstrip("0")
    return "number", f"{whole}.{fraction}" if point and fraction else whole


def _numeric_facts(text: str):
    normalized = _ascii_digits(text)
    for match in _TOKEN.finditer(normalized):
        kind, value = _fact(match[0])
        if kind == "number" and match[0].isdigit():
            before = normalized[:match.start()]
            after = normalized[match.end():]
            if _TEMPORAL_END.match(after):
                if len(match[0]) == 4 and _YEAR_CONTEXT.search(before):
                    kind = "year"
                elif (
                    len(match[0]) <= 2 and int(value) < 24
                    and _HOUR_CONTEXT.search(before)
                ):
                    kind = "hour"
        yield kind, value


def _supports_numbers(source: str, summary: str) -> bool:
    available = Counter(_numeric_facts(source))
    requested = Counter(_numeric_facts(summary))
    projections = Counter()
    for (kind, value), count in (available - requested).items():
        if kind == "date":
            projections["year", value[:4]] += count
        elif kind == "time" and value.endswith(":00:00"):
            projections["hour", str(int(value[:2]))] += count
    return not (requested - available - projections)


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


def _english_months(text: str) -> set[str]:
    months = set()
    for match in _MONTHS.finditer(text):
        word = match[0]
        before = text[:match.start()]
        if word.casefold() == "may":
            after = text[match.end():]
            if not (
                _MONTH_CONTEXT.search(before)
                or _MAY_DAY_BEFORE.search(before)
                or _MAY_DAY_AFTER.match(after)
            ):
                continue
        elif not (word[0].isupper() or _MONTH_CONTEXT.search(before)):
            continue
        months.add(f"month:{word.casefold()}")
    return months


def _pashto_friday(
    text: str, matches: list[re.Match[str]], index: int,
    *, allow_unresolved: bool, auto: bool,
) -> bool:
    match = matches[index]
    before, after = text[:match.start()], text[match.end():]
    if match["friday"] == "جمعه" and (
        _FRIDAY_NAME_HEAD.match(after) or _FRIDAY_TITLE.search(before)
    ):
        return False
    if (
        _FRIDAY_LEFT_CUE.search(before)
        or _FRIDAY_RIGHT_CUE.match(after)
        or (match["friday"] == "جمعې" and _FRIDAY_RIGHT_OBLIQUE.match(after))
        or (_FRIDAY_NEAR_DAY.search(before) and _FRIDAY_COPULA.match(after))
        or (auto and _IRANIAN_FRIDAY_VERB.match(after))
    ):
        return True
    for neighbor in (index - 1, index + 1):
        if 0 <= neighbor < len(matches) and not matches[neighbor]["friday"]:
            first, second = sorted((neighbor, index))
            between = text[matches[first].end():matches[second].start()]
            if _WEEKDAY_LIST_JOIN.fullmatch(between):
                return True
    return allow_unresolved and _FRIDAY_TITLE.search(before) is None


def _calendar_cues(
    text: str, language: str | None, *, allow_unresolved_friday: bool = False,
) -> set[str]:
    cues = set()
    if language in {None, "en"}:
        cues.update(_WEEKDAY.findall(text.casefold()))
        cues.update(_english_months(text))
    if language in {None, "fa", "prs", "ps", "ar"}:
        unmarked = "".join(
            char for char in normalize("NFC", text)
            if not category(char).startswith("M")
        )
        if language != "ar":
            iranian_text = unmarked.translate(_IRANIAN_LETTERS)
            matches = list(_IRANIAN_WEEKDAY.finditer(iranian_text))
            for index, match in enumerate(matches):
                if match["atwar"] or match["prefix"] in {"درې", "څلور"}:
                    if language not in {None, "ps"}:
                        continue
                if match["friday"] and language in {None, "ps"} and not _pashto_friday(
                    iranian_text, matches, index,
                    allow_unresolved=allow_unresolved_friday, auto=language is None,
                ):
                    continue
                day = (
                    "fri" if match["friday"]
                    else "sun" if match["atwar"]
                    else _IRANIAN_DAY_BY_PREFIX[match["prefix"]]
                )
                cues.add(f"regional:{day}")
        if language in {None, "ar"}:
            arabic_days = _ARABIC_WEEKDAY.findall(unmarked.translate(_ARABIC_HAMZA))
            cues.update(f"regional:{_ARABIC_DAYS[day]}" for day in arabic_days)
    if language in {None, "ur"}:
        cues.update(
            f"ur:{_URDU_DAYS[word]}" for word in _URDU_WEEKDAY.findall(text)
            if word != "اتوار" or language == "ur"
        )
    if language in {None, "zh"}:
        cues.update(
            f"zh:{day.replace('天', '日')}" for day in _CHINESE_WEEKDAY.findall(text)
        )
    return cues


def _pashto_words(text: str) -> tuple[str, ...]:
    return tuple(
        word[:-1] + "ه" if len(word) > 3 and word.endswith("ې") else word
        for word in _PASHTO_WORD.findall(text)
    )


def _pashto_means(text: str) -> set[tuple[str, ...]]:
    return {
        _pashto_words(match[1]) for match in _PASHTO_MEANS.finditer(text)
        if match[1].strip() not in _PASHTO_REFERENCES
    }


def _reassigned_pashto_means(source: str, summary: str) -> bool:
    source, summary = (
        normalize("NFC", text).translate(_IRANIAN_LETTERS).replace("\u200c", " ")
        for text in (source, summary)
    )
    source_means = [set(anchor) for anchor in _pashto_means(source)]
    if not source_means:
        return False
    source_words = _pashto_words(source)
    for anchor in _pashto_means(summary):
        terms = set(anchor)
        if any(terms <= known or known <= terms for known in source_means):
            continue
        # Require an identifiable source phrase before inferring reassignment.
        # Leave novel wording or implicit source means to the semantic review.
        positions = [
            index for index in range(len(source_words) - len(anchor) + 1)
            if source_words[index:index + len(anchor)] == anchor
        ]
        # A simpler prepositional phrase can itself express means.
        if positions and all(
            index == 0 or source_words[index - 1] not in {"په", "پر", "له"}
            for index in positions
        ):
            return True
    return False


def literal_difference(source: str, summary: str, language: str | None) -> str | None:
    """Reject specific conflicts while allowing equivalent formatting."""
    if not _supports_numbers(source, summary):
        return "The generated summary introduced a number absent from the evidence."
    source_calendar = _calendar_cues(source, language, allow_unresolved_friday=True)
    if _calendar_cues(summary, language) - source_calendar:
        return "The generated summary introduced an unsupported month or weekday."
    if language in {None, "ps"} and _reassigned_pashto_means(source, summary):
        return "The generated summary reassigned a Pashto means or causal link."
    if language in {None, "en"}:
        before = _named_amounts(source)
        after = _named_amounts(summary)
        if any(after[name] - before[name] for name in before.keys() & after.keys()):
            return "The generated summary reassigned a named amount."
        if _changed_negation(source, summary):
            return "The generated summary changed the negation of a source statement."
    return None
