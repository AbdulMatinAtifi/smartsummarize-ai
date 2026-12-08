import pytest

from src import qwen
from src.summarizer import summarize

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
