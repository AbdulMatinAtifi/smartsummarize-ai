import json

import pytest

from src.factuality import check_summary
from src.preprocessing import split_sentences


@pytest.mark.parametrize("language", ["ps", None])
@pytest.mark.parametrize(
    ("source", "candidate", "reason"),
    [
        (
            "که باران وشي، لوبه به وځنډېږي.",
            "که باران وشي، نو لوبه به وځنډېږي.",
            None,
        ),
        (
            "احمد چې کابل ته تلو، په پېښور کې یې له لیکوالو سره ولیدل.",
            "احمد چې کابل ته تلو نو په پېښور کې یې له لیکوالو سره ولیدل.",
            None,
        ),
        (
            "کله چې غونډه پای ته ورسېده، خلک کورونو ته لاړل.",
            "کله چې غونډه پای ته ورسېده، نو خلک کورونو ته لاړل.",
            None,
        ),
        (
            "احمد وویل چې بس راغی. خلک کورونو ته لاړل.",
            "احمد وویل چې بس راغی نو خلک کورونو ته لاړل.",
            "causal link",
        ),
        (
            "کله چې غونډه پای ته ورسېده، خلک کورونو ته لاړل. بازار هم بند شو.",
            "کله چې غونډه پای ته ورسېده، نو خلک کورونو ته لاړل، نو بازار هم بند شو.",
            "causal link",
        ),
        (
            "که باران وشي، نو موږ به لوبه وځنډوو.",
            "که باران وشي، نو موږ به لوبه وځنډوو، نو هر څوک به کور ته لاړ شي.",
            "causal link",
        ),
        (
            "باران وورېد. لوبه وځنډېده.",
            "ځکه چې باران وورېد، لوبه وځنډېده.",
            "causal link",
        ),
        (
            "د باران له امله لوبه وځنډېده.",
            "لوبه وځنډېده ځکه چې باران وورېد.",
            None,
        ),
        (
            "باران وورېد. لوبه وځنډېده.",
            "د باران له کبله لوبه وځنډېده.",
            "causal link",
        ),
        (
            "باران وورېد، له همدې امله لوبه وځنډېده.",
            "لوبه وځنډېده ځکه چې باران وورېد.",
            None,
        ),
        (
            "باران وورېد. لوبه وځنډېده.",
            "باران وورېد، له همدې امله لوبه وځنډېده.",
            "causal link",
        ),
        (
            "له غونډې نه پس اوبه بندې شوې.",
            "له غونډې وروسته اوبه بندې شوې.",
            None,
        ),
        (
            "له غونډې وروسته اوبه بندې شوې.",
            "له غونډې وروستو اوبه بندې شوې.",
            None,
        ),
        (
            "غونډه وشوه. اوبه بندې شوې.",
            "له غونډې وروستو اوبه بندې شوې.",
            "timing link",
        ),
        (
            "غونډه وشوه. اوبه بندې شوې.",
            "له غونډې نه پس اوبه بندې شوې.",
            "timing link",
        ),
        (
            "وروستۍ غونډه وشوه.",
            "وروستۍ غونډه وشوه.",
            None,
        ),
    ],
)
def test_pashto_causal_and_timing_links(source, candidate, reason, language):
    called = False

    def supported(*args):
        nonlocal called
        called = True
        return json.dumps({
            "supported": True,
            "evidence": list(range(1, len(split_sentences(source)) + 1)),
        })

    result = check_summary(source, candidate, supported, language=language)
    assert result.supported == (reason is None)
    assert called == (reason is None)
    if reason:
        assert reason in result.reason


def test_pashto_cause_must_also_be_in_the_cited_evidence():
    source = "د باران له امله لوبه وځنډېده. لوبه سبا ده."
    candidate = "لوبه ځکه چې باران وورېد وځنډېده."
    result = check_summary(
        source, candidate, lambda *_: '{"supported":true,"evidence":[2]}',
        language="ps",
    )
    assert not result.supported
    assert "causal link" in result.reason
