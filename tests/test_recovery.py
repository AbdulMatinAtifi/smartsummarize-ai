import pytest

from src import qwen
from src.summarizer import summarize


def test_pashto_short_uses_localized_prompt_and_larger_output_budget(monkeypatch):
    def complete(prompt, source, max_tokens):
        assert "پښتو" in prompt
        assert "یوه" in prompt
        assert source == "د کلي خبر."
        assert max_tokens == 192
        return "لنډ خبر."

    monkeypatch.setattr(qwen, "_complete", complete)
    assert qwen.generate_candidate("د کلي خبر.", "short", "Pashto") == "لنډ خبر."


def test_qwen_reports_token_limit_separately(monkeypatch):
    monkeypatch.setattr(qwen, "_post", lambda *args: {
        "model": qwen.MODEL_ALIAS,
        "choices": [{"finish_reason": "length", "message": {"content": "Incomplete"}}],
    })
    with pytest.raises(qwen.QwenUnavailableError, match="output limit"):
        qwen.generate_candidate("Source text.", "short", "English")


def test_short_guarded_fallback_adds_a_complementary_source_sentence(monkeypatch):
    monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    lead = "The meeting began on Tuesday."
    main = "The council approved overnight bus service on Friday and Saturday."
    source = f"{lead} {main} The meeting ended."
    result = summarize(source, length="short", language="en", mode="guarded")
    assert result.mode == "extractive"
    assert result.fallback_reason
    assert result.text == f"{lead} {main}"
    assert summarize(source, length="short", mode="extractive").text == lead


def test_pashto_unsourced_after_does_not_reach_reviewer(monkeypatch):
    source = "تېره اوونۍ د کرنې غونډه وشوه. د اوبو اداره د سه شنبې په ورځ اوبه بندوي."
    candidate = "د غونډې وروسته د اوبو اداره د سه شنبې په ورځ اوبه بندوي."
    monkeypatch.setattr(qwen, "count_tokens", lambda *args, **kwargs: 20)
    monkeypatch.setattr(qwen, "generate_candidate", lambda *args: candidate)

    def reviewer(*args):
        pytest.fail("The new timing link should be rejected before semantic review.")

    monkeypatch.setattr(qwen, "review_candidate", reviewer)
    result = summarize(source, mode="guarded", language="ps", length="short")
    assert result.text == source
    assert result.mode == "extractive"
    assert "timing link" in result.fallback_reason


@pytest.mark.parametrize(("language", "source", "candidate"), [
    (
        "en", "The room closed because of the repairs.",
        "The room closed due to repairs.",
    ),
    ("ur", "راستہ بند ہے کیونکہ مرمت ہو رہی ہے۔", "راستہ مرمت کی وجہ سے بند ہے۔"),
    (
        "prs", "ریاست گفته است که بس انتقال می‌یابد.",
        "ریاست اعلام کرد که بس منتقل می‌شود.",
    ),
])
def test_equivalent_wording_still_requires_review(language, source, candidate):
    from src.factuality import check_summary

    def supported(*args):
        return '{"supported":true,"evidence":[1]}'

    def unsupported(*args):
        return '{"supported":false,"evidence":[]}'

    assert check_summary(source, candidate, supported, language=language).supported
    rejected = check_summary(source, candidate, unsupported, language=language)
    assert not rejected.supported
