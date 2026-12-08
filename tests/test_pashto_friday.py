import json

import pytest

from src.factuality import check_summary
from src.factuality_literals import _IRANIAN_WEEKDAY, _calendar_cues, _pashto_friday
from src.languages import language_evidence
from src.preprocessing import split_sentences


@pytest.mark.parametrize("language", ["ps", None])
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("د جمعې په ورځ غونډه ده.", True),
        ("د جمعې لمونځ وشو.", True),
        ("جمعه خان راغی.", False),
        ("هغه د جمعه بازار ته لاړ.", False),
        ("جمعه خان د جمعې په ورځ د جمعه بازار ته لاړ.", True),
        ("نن جمعه ده.", True),
        ("جمعه راغی.", False),
        ("ملا جمعه ته راغی.", False),
        ("ملا جمعې ته راغی.", False),
        ("ملا‌جمعه ته راغی.", False),
        ("هغه د جمعه مارکیټ ته لاړ.", False),
        ("جمعه‌جان راغی.", False),
        ("جمعه شاه راغی.", False),
        ("جمعه محمد کار کوي.", False),
        ("جمعه نه راغی.", False),
        ("جمعه‌خان راغی.", False),
        ("د جمعې کور دی.", False),
        ("جمعې ته راشم.", True),
        ("جمعې ته راشه.", True),
        ("جمعې نه مخکې راشه.", True),
        ("تر جمعې کار بشپړ شي.", True),
        ("د پنجشنبې او جمعې غونډې دي.", True),
        ("جمعه، شنبه او یکشنبه رخصتي ده.", True),
    ],
)
def test_pashto_friday_context(text, expected, language):
    assert ("regional:fri" in _calendar_cues(text, language)) is expected


@pytest.mark.parametrize("language", ["ps", None])
@pytest.mark.parametrize(
    ("source", "candidate", "expected"),
    [
        (
            "جمعه خان بازار ته لاړ.",
            "جمعه خان د جمعې په ورځ بازار ته لاړ.",
            False,
        ),
        ("هغه د جمعه بازار ته لاړ.", "هغه د جمعې په ورځ بازار ته لاړ.", False),
        ("جمعه‌خان راغی.", "خان د جمعې په ورځ راغی.", False),
        ("جمعه خان راغی.", "خان د جمعې په ورځ راغی.", False),
        ("غونډه د شنبې په ورځ ده.", "غونډه د څلورشنبې په ورځ ده.", False),
        ("غونډه د شنبې په ورځ ده.", "غونډه د درې شنبې په ورځ ده.", False),
        ("غونډه یکشنبه ده.", "غونډه اتوار ده.", True),
        ("هغه د جمعې کور ته لاړ.", "هغه د جمعې په ورځ لاړ.", True),
        ("حاجي جمعه راغی.", "هغه د جمعې په ورځ راغی.", False),
        ("ملا جمعې ته راغی.", "ملا د جمعې په ورځ راغی.", False),
        ("ملا جمعه ته راغی.", "ملا د جمعې په ورځ راغی.", False),
        ("د جمعې په ورځ راشه.", "جمعې ته راشه.", True),
        ("هغه د جمعه مارکیټ ته لاړ.", "هغه د جمعې په ورځ لاړ.", False),
        (
            "جمعه خان د جمعې په ورځ د جمعه بازار ته لاړ.",
            "جمعه خان د جمعې په ورځ بازار ته لاړ.",
            True,
        ),
        ("هغه جمعه راغی.", "هغه د جمعې په ورځ راغی.", True),
        ("غونډه وشوه.", "جمعه راغی.", True),
    ],
)
def test_pashto_friday_gate(source, candidate, expected, language):
    assert language_evidence(source) in {None, "ps"}
    called = False

    def reviewed(*args):
        nonlocal called
        called = True
        return json.dumps({
            "supported": True,
            "evidence": list(range(1, len(split_sentences(source)) + 1)),
        })

    result = check_summary(source, candidate, reviewed, language=language)

    assert result.supported is expected
    assert called is expected
    if not expected:
        assert "month or weekday" in result.reason


def test_friday_occurrences_are_classified_individually():
    text = "جمعه خان د جمعې په ورځ د جمعه بازار ته لاړ."
    matches = list(_IRANIAN_WEEKDAY.finditer(text))
    assert [
        _pashto_friday(text, matches, index, allow_unresolved=False, auto=False)
        for index in range(len(matches))
    ] == [False, True, False]
