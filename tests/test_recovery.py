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
