import pytest

from src import qwen
from src.preprocessing import split_sentences
from src.summarizer import _split_pashto_fallback, summarize

_LEAD = "د هوا پېژندنې ادارې د سیمې د هوا په اړه راپور خپور کړ."
_CONTEXT = "دغه سړکونه د واورې او یخنۍ له امله د پېښو له خطر سره مخ دي."


@pytest.mark.parametrize("language", ["ps", "auto"])
def test_short_guarded_fallback_retains_linked_pashto_condition(monkeypatch, language):
    monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    condition = "که دغه سړکونه کنګل شي، نو سفر به وځنډېږي."
    source = f"{_LEAD} {_CONTEXT} {condition}"

    result = summarize(source, mode="guarded", length="short", language=language)

    assert result.mode == "extractive"
    assert result.text == f"{_CONTEXT} {condition}"
    assert summarize(source, length="short", language=language).text == _LEAD


def test_short_guarded_fallback_does_not_promote_an_unlinked_condition(monkeypatch):
    monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    condition = "که د کتابتون دروازه خلاصه وي، نو ماشومان به هلته کتاب واخلي."
    source = f"{_LEAD} {_CONTEXT} {condition}"

    result = summarize(source, mode="guarded", length="short", language="ps")

    assert result.mode == "extractive"
    assert result.text == f"{_LEAD} {_CONTEXT}"


@pytest.mark.parametrize("language", ["ps", "auto"])
def test_short_guarded_pashto_splits_repeated_attached_dashes(monkeypatch, language):
    monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    lead = "د کلي کتابتون پرانیستل شو-"
    details = "کتابتون ته زده کوونکي هره ورځ ورځي--"
    extra = "د کتابتون مخې ته ونې دي-"
    source = f"{lead} {details} {extra}"

    result = summarize(source, mode="guarded", length="short", language=language)

    assert result.language == "ps"
    assert result.mode == "extractive"
    assert result.text == f"{lead} {details}"
    assert summarize(source, language=language).text == source


def test_pashto_fallback_dash_split_keeps_punctuation_and_tail():
    source = "غونډه وشوه- ټول حاضر وو-- پرېکړه سبا اعلانیږي"
    assert _split_pashto_fallback(source) == [
        "غونډه وشوه-", "ټول حاضر وو--", "پرېکړه سبا اعلانیږي",
    ]


def test_pashto_fallback_keeps_isolated_dashes_compounds_ranges_and_verse():
    parts = [
        "د کلي نوم شین-غر دی، د تګ وخت ۵- ۷ بجې دی.",
        "لیکوال وویل- غونډه سبا کېږي.",
        "رڼا به لري ډېره ---",
        "خو نړۍ به نه ویني ---",
    ]
    for line in parts:
        assert _split_pashto_fallback(line) == [line]


def test_short_guarded_pashto_keeps_existing_paragraph_boundaries(monkeypatch):
    monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    title = "د کلي کتابتون"
    paragraph = (
        "د کلي کتابتون پرانیستل شو- زده کوونکي هره ورځ ورځي- "
        "د پرانیستلو ساعتونه بدلېږي-"
    )
    source = f"{title}\n{paragraph}"

    result = summarize(source, mode="guarded", length="short", language="ps")

    assert result.text == f"{title} {paragraph}"


@pytest.mark.parametrize("language", ["ps", "auto"])
def test_short_guarded_pashto_keeps_complete_attributed_dialogue(monkeypatch, language):
    monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    dialogue = (
        "ښوونکې وویل: «واورئ! سبا ښوونځی پرانیستی دی.» "
        "یوه زده کوونکي وویل: «کتابتون هم خلاص دی؟» "
        "ښوونکې وویل: «هو! تر غرمې پورې خلاص دی.»"
    )

    result = summarize(dialogue, mode="guarded", length="short", language=language)

    assert result.language == "ps"
    assert result.mode == "extractive"
    assert result.text == dialogue


def test_short_fallback_keeps_attribution_after_a_closing_quote():
    sentence = "«سبا دلته راشه! کتاب درکوم.» هغې وویل."
    next_sentence = "ښوونځی سبا خلاص دی."
    assert split_sentences(f"{sentence} {next_sentence}", keep_quoted=True) == [
        sentence, next_sentence,
    ]


def test_pashto_fallback_does_not_split_dashes_inside_dialogue():
    sentence = "ښوونکې وویل: «کتابتون خلاص دی- کتابونه واخلئ- ور بېرته راشئ-»"
    assert _split_pashto_fallback(sentence) == [sentence]


def test_quote_protection_keeps_default_evidence_segments():
    source = "هغې وویل: “واورئ! غونډه پای ته ورسېده.”"
    assert split_sentences(source) == [
        "هغې وویل: “واورئ!",
        "غونډه پای ته ورسېده.”",
    ]
    assert split_sentences(source, keep_quoted=True) == [source]
