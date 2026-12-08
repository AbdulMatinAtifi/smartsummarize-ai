import json
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest

from src import summarizer
from src.languages import (
    PERSIAN_DARI,
    _arabic_forms,
    detect_language,
    language_evidence,
)


@pytest.mark.parametrize(("text", "expected"), [
    ("د کلي کتابتون د شنبې په ورځ غونډه وکړه.", "ps"),
    ("کتابخانهٔ محله برنامهٔ تبادل بذر را آغاز کرد.", None),
    ("کتابخانۀ محل برنامۀ تبادلۀ تخم را آغاز کرد.", None),
    ("The library opened the doors for the event.", "en"),
    ("图书馆今天开门。", "zh"),
])
def test_automatic_language_is_conservative(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize("text", [
    "الكتاب البيت الولد.",  # An article pattern without a second signal.
    "قرأت رسالة قصيرة.",  # Ta marbuta alone does not establish Arabic.
    "امروز هوا خوب است و جلسه شروع شد. افتتحت المكتبةُ معرضًا.",
    "امروز هوا خوب است و جلسه شروع کرد. افتتحت المكتبةُ المعرضَ.",
    "پژوهشگر گفت هوا خوب است و کار کرد. في المعرض الذي افتتحته المكتبة.",
])
def test_shared_script_does_not_force_a_language(text):
    assert detect_language(text) is None


def test_pashto_sample_preserves_existing_language_signals():
    path = Path(__file__).with_name("fixtures") / "cpu_smoke_passages.json"
    text = json.loads(path.read_text(encoding="utf-8"))["ps"]
    assert detect_language(text) == language_evidence(text) == "ps"


def test_loan_heavy_persian_does_not_trigger_arabic():
    loans = "البلاغة الفصاحة العدالة الحكمة المعرفة."
    text = f"پژوهشگر چاپ تازه را بررسی کرد و گفت منتشر خواهد شد: {loans}"
    for sample, expected in (
        (text, PERSIAN_DARI),
        (f"پژوهشگر چاپ گفت: {loans}", None),
    ):
        articles, share, form = _arabic_forms(sample)
        assert articles >= 3 and share >= 0.20 and form
        assert detect_language(sample) == expected


def test_short_arabic_abstains_without_enough_article_tokens():
    assert detect_language("افتتحت المكتبةُ معرضًا.") is None


def test_auto_detects_urdu_app_sample():
    samples = Path(__file__).resolve().parents[1] / "examples" / "sample_texts.json"
    urdu = json.loads(samples.read_text(encoding="utf-8"))["ur"]
    assert detect_language(urdu) == language_evidence(urdu) == "ur"


DEVELOPMENT_LANGUAGE_CASES = json.loads(
    (Path(__file__).with_name("fixtures") / "development_language_detection.json")
    .read_text(encoding="utf-8")
)


@pytest.mark.parametrize(
    "case", DEVELOPMENT_LANGUAGE_CASES, ids=lambda case: case["id"]
)
def test_supplied_shared_script_cases(case):
    text = case["source"]
    assert detect_language(text) == case["expected"]
    if "printout" in case:
        articles, share, form = _arabic_forms(text)
        assert case["printout"] == {
            "article_count": articles,
            "article_percent": round(share * 100, 1),
            "form": form,
            "persian_letters": sum(char in "پچژگ" for char in text),
        }


def test_extract_is_explicit_and_keeps_source_order(monkeypatch):
    def fail_if_loaded():
        pytest.fail("extractive mode tried to load the model")

    monkeypatch.setattr(summarizer, "load_model", fail_if_loaded)
    text = "واژهٔ اول. بذر در کتابخانه. کتابخانه در بذر."
    result = summarizer.summarize(text, language="prs", mode="extractive")
    assert result.text == "بذر در کتابخانه. کتابخانه در بذر."
    assert result.mode == "extractive"
    assert result.language == "prs"
    assert result.input_tokens is None
    assert any("experimental" in warning for warning in result.warnings)


@pytest.mark.parametrize("code", ["en", "fa", "ps", "prs"])
def test_extractive_short_summary_uses_verbatim_source_text(code):
    path = Path(__file__).with_name("fixtures") / "cpu_smoke_passages.json"
    passage = json.loads(path.read_text(encoding="utf-8"))[code]
    result = summarizer.summarize(
        passage, language=code, length="short", mode="extractive",
    )
    assert 0 < len(result.text) < len(passage)
    assert result.text in passage


def test_extractive_mode_splits_urdu_full_stops():
    sentences = ["لائبریری کھل گئی۔", "عملہ موجود ہے۔"]
    result = summarizer.summarize(
        " ".join(sentences), language="ur", length="short", mode="extractive",
    )
    assert result.text in sentences


def test_extractive_repetition_in_one_sentence_does_not_override_the_lead():
    lead = "The library opened a repair desk for residents."
    text = f"{lead} Please register, register, register, register."
    result = summarizer.summarize(
        text, language="en", length="short", mode="extractive",
    )
    assert result.text == lead


def test_extractive_can_select_a_shared_topic_after_background():
    topic = "کتابخانه چراغ‌ها را تعمیر می‌کند."
    text = (
        f"اطلاعیه دیروز چاپ شد. {topic} "
        "کتابخانه چراغ‌ها را رایگان تعمیر می‌کند و شنبه باز است."
    )
    result = summarizer.summarize(
        text, language="fa", length="short", mode="extractive",
    )
    assert result.text == topic


@pytest.mark.parametrize(
    ("length", "budget"), [("short", 32), ("medium", 64), ("detailed", 84)]
)
def test_generation_budget_and_no_truncation(monkeypatch, length, budget):
    calls = []

    class Tokenizer:
        def __call__(self, text, **options):
            assert options["truncation"] is False
            assert options["add_special_tokens"] is True
            return {"input_ids": SimpleNamespace(shape=(1, 512))}

        def decode(self, tokens, **options):
            assert options["skip_special_tokens"] is True
            return "The library opened for the event."

        def encode(self, text, **options):
            return [9, 8, 7]

    def generate(**options):
        calls.append(options)
        return [[0, 9, 8, 7, 1]]

    model = SimpleNamespace(generate=generate)
    torch = SimpleNamespace(inference_mode=nullcontext)
    monkeypatch.setattr(summarizer, "load_model", lambda: (Tokenizer(), model, torch))
    result = summarizer.summarize(
        "The library opened for the event.", length=length, mode="abstractive",
    )
    assert calls[0]["max_new_tokens"] == budget
    assert calls[0]["do_sample"] is False
    assert result.input_tokens == 512
    assert result.output_tokens == 3
    assert any("unsupported details" in warning for warning in result.warnings)


def test_over_limit_rejected_before_generation(monkeypatch):
    def encode(text, **options):
        assert options["truncation"] is False
        return {"input_ids": SimpleNamespace(shape=(1, 513))}

    monkeypatch.setattr(summarizer, "load_model", lambda: (encode, None, None))
    with pytest.raises(ValueError, match="513 tokens"):
        summarizer.summarize("A passage", mode="abstractive")


def test_output_script_change_warns(monkeypatch):
    class Tokenizer:
        def __call__(self, text, **options):
            return {"input_ids": SimpleNamespace(shape=(1, 20))}

        def decode(self, tokens, **options):
            return "An English output."

        def encode(self, text, **options):
            return [3, 4, 5]

    model = SimpleNamespace(generate=lambda **options: [[0, 3, 4, 5, 1]])
    torch = SimpleNamespace(inference_mode=nullcontext)
    monkeypatch.setattr(summarizer, "load_model", lambda: (Tokenizer(), model, torch))
    result = summarizer.summarize(
        "کتابخانهٔ محله برنامه‌ای برگزار کرد.", language="fa", mode="abstractive",
    )
    assert result.language == "fa"
    assert any("different script" in warning for warning in result.warnings)


def test_default_library_mode_does_not_load_research_mt5(monkeypatch):
    def unavailable():
        pytest.fail("The default library call must not load mT5.")

    monkeypatch.setattr(summarizer, "load_model", unavailable)
    assert summarizer.summarize("The park is open.").mode == "extractive"
