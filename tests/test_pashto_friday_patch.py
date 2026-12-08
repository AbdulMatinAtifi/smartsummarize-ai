"""Pin occurrence-level Friday handling and provisional Pashto weekday forms."""

import pytest

from src.factuality_literals import (
    _IRANIAN_WEEKDAY,
    _calendar_cues,
    _pashto_friday,
)

LANGS = ["ps", None]


def _friday_flags(text, *, allow_unresolved=False, auto=False):
    matches = list(_IRANIAN_WEEKDAY.finditer(text))
    return [
        _pashto_friday(
            text, matches, index, allow_unresolved=allow_unresolved, auto=auto
        )
        for index, match in enumerate(matches)
        if match["friday"]
    ]


FRIDAY_ROWS = [
    ("ملا جمعه ته راغی.", [False]),
    ("ملا جمعې ته راغی.", [False]),
    ("حاجی جمعه راغی.", [False]),
    ("حاجي جمعه راغی.", [False]),
    ("حاجي\u200cجمعه راغی.", [False]),
    ("جمعه نه راغی.", [False]),
    ("جمعه ته راغی.", [False]),
    ("جمعه\u200cخان راغی.", [False]),
    ("جمعه خان راغی.", [False]),
    ("هغه د جمعه بازار ته لاړ.", [False]),
    ("جمعې ته راشه.", [True]),
    ("د جمعې په ورځ.", [True]),
    ("د جمعې لمونځ وشو.", [True]),
    ("تر جمعې کار بشپړ شي.", [True]),
    ("نن جمعه ده.", [True]),
    ("د جمعې کور.", [False]),
    ("جمعه راغی.", [False]),
    ("جمعه خان د جمعې په ورځ د جمعه بازار ته لاړ.", [False, True, False]),
]


@pytest.mark.parametrize("text,expected", FRIDAY_ROWS)
def test_friday_occurrences(text, expected):
    assert _friday_flags(text) == expected


def test_title_veto_survives_permissive_source_mode():
    assert _friday_flags("ملا جمعه راغی.", allow_unresolved=True) == [False]


def test_unresolved_bare_friday_is_allowed_only_in_source_mode():
    assert _friday_flags("جمعه راغی.", allow_unresolved=True) == [True]
    assert _friday_flags("جمعه راغی.", allow_unresolved=False) == [False]


# These forms remain pending native confirmation.
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize(
    "text,day",
    [
        ("اتوار غونډه ده.", "sun"),
        ("د څلورشنبې غونډه.", "wed"),
        ("درې شنبه ښوونځی بند دی.", "tue"),
        ("د درې\u200cشنبې غونډه.", "tue"),
    ],
)
def test_new_day_names(text, day, lang):
    assert f"regional:{day}" in _calendar_cues(text, lang)


@pytest.mark.parametrize("lang", LANGS)
def test_existing_days_unchanged(lang):
    assert "regional:thu" in _calendar_cues("د پنجشنبې غونډه.", lang)
    assert "regional:sat" in _calendar_cues("د شنبې په ورځ غونډه ده.", lang)


@pytest.mark.parametrize("lang", LANGS)
def test_name_in_source_does_not_support_friday_in_summary(lang):
    source = _calendar_cues("جمعه خان راغی.", lang, allow_unresolved_friday=True)
    summary = _calendar_cues("خان د جمعې په ورځ راغی.", lang)
    assert summary - source == {"regional:fri"}


@pytest.mark.parametrize("lang", LANGS)
def test_real_friday_in_source_supports_summary(lang):
    source = _calendar_cues(
        "د جمعې په ورځ غونډه ده.", lang, allow_unresolved_friday=True
    )
    summary = _calendar_cues("غونډه د جمعې په ورځ ده.", lang)
    assert summary - source == set()


@pytest.mark.parametrize("lang", LANGS)
def test_titled_name_in_source_gives_no_friday_cue(lang):
    assert not _calendar_cues("ملا جمعه ته راغی.", lang, allow_unresolved_friday=True)
