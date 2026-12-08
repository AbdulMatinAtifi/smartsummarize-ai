import json
import os
from pathlib import Path

import pytest

from src import qwen, summarizer
from src.languages import detect_language, language_evidence

app_testing = pytest.importorskip("streamlit.testing.v1")
APP = Path(__file__).resolve().parents[1] / "app.py"


def test_blank_input_shows_an_error(monkeypatch):
    monkeypatch.delenv("SMARTSUMMARIZE_ENABLE_RESEARCH_MT5", raising=False)
    app = app_testing.AppTest.from_file(APP).run()
    assert app.selectbox(key="mode").value == "extractive"
    assert "Research only · mT5 XL-Sum" not in app.selectbox(key="mode").options
    app.button[1].click().run()
    assert not app.exception
    assert app.error[0].value == "Enter some text to summarize."


def test_load_rtl_sample_generate_and_clear():
    app = app_testing.AppTest.from_file(APP).run()
    app.selectbox(key="sample").select("prs")
    app.button[0].click().run()
    assert app.selectbox(key="language").value == "prs"
    assert app.text_area(key="passage").value.startswith("کتابخانۀ")

    app.selectbox(key="mode").select("extractive").run()
    app.button[1].click().run()
    assert not app.exception
    assert app.get("download_button")
    assert app.header[0].value == "Summary"
    assert any("experimental" in warning.value for warning in app.warning)

    app.button[2].click().run()
    assert not app.text_area(key="passage").value
    assert not app.header
    assert not app.get("download_button")


def test_model_error_keeps_editor_available(monkeypatch):
    monkeypatch.setenv("SMARTSUMMARIZE_ENABLE_RESEARCH_MT5", "1")
    message = "Model unavailable. Use extractive mode."

    def unavailable():
        raise summarizer.ModelUnavailableError(message)

    monkeypatch.setattr(summarizer, "load_model", unavailable)
    app = app_testing.AppTest.from_file(APP).run()
    app.selectbox(key="mode").select("abstractive").run()
    app.text_area(key="passage").set_value("A passage to summarize.").run()
    app.button[1].click().run()
    assert not app.exception
    assert app.error[0].value == message
    assert app.text_area(key="passage").value == "A passage to summarize."


def test_length_control_regenerates_extractive_summary():
    app = app_testing.AppTest.from_file(APP).run()
    app.button[0].click().run()
    passage = app.text_area(key="passage").value
    app.selectbox(key="mode").select("extractive").run()
    app.selectbox(key="length").select("short").run()
    app.button[1].click().run()
    assert app.get("download_button")
    assert len(app.session_state["result"][0].text) < len(passage)

    app.selectbox(key="length").select("detailed").run()
    assert not app.get("download_button")
    app.button[1].click().run()
    assert not app.exception
    assert app.get("download_button")
    assert app.session_state["result"][0].text == passage


def test_qwen_rejection_is_labeled_and_only_the_source_text_is_shown(monkeypatch):
    text = "The park will close on Monday."
    monkeypatch.setattr(qwen, "count_tokens", lambda *args, **kwargs: 10)
    monkeypatch.setattr(qwen, "generate_candidate", lambda *args: "The park closed.")
    monkeypatch.setattr(
        qwen, "review_candidate", lambda *args: '{"supported":false,"evidence":[]}',
    )
    app = app_testing.AppTest.from_file(APP).run()
    app.selectbox(key="mode").select("guarded").run()
    app.text_area(key="passage").set_value(text).run()
    app.button[1].click().run()
    assert not app.exception
    assert any("Extractive fallback" in caption.value for caption in app.caption)
    assert app.session_state["result"][0].text == text
    assert app.get("download_button")



MULTILINGUAL_SMOKE_CASES = json.loads(
    (Path(__file__).parent / "fixtures" / "multilingual_app_smoke.json")
    .read_text(encoding="utf-8")
)


@pytest.mark.parametrize("case", MULTILINGUAL_SMOKE_CASES, ids=lambda c: c["language"])
@pytest.mark.parametrize("mode", ["extractive", "guarded"])
@pytest.mark.parametrize("auto", [False, True], ids=["manual", "auto"])
def test_multilingual_app_smoke(case, mode, auto, monkeypatch):
    """Pin Auto abstentions and exercise the app without a model dependency."""
    source = case["source"]
    selected = "auto" if auto else case["language"]
    expected = case["auto_detection"] if auto else selected
    assert detect_language(source) == case["auto_detection"]
    assert language_evidence(source) == case["language_evidence"]

    refs = []

    def review(_prompt, payload):
        numbered = json.loads(payload)["source"]
        refs.extend(item["id"] for item in numbered)
        return json.dumps({"supported": True, "evidence": refs})

    monkeypatch.setattr(qwen, "count_tokens", lambda *_a, **_k: 40)
    def generate(_text, _length, language_name):
        recorded = next(
            (
                item for item in case.get("guarded_generation", [])
                if item["selection"] == selected
            ),
            None,
        )
        if recorded:
            assert language_name == recorded["instruction"]
            return recorded["summary"]
        if expected == "fa-prs":
            assert language_name == "the same language as the source"
        return source

    monkeypatch.setattr(qwen, "generate_candidate", generate)
    monkeypatch.setattr(qwen, "review_candidate", review)

    app = app_testing.AppTest.from_file(APP).run()
    app.text_area(key="passage").set_value(source)
    app.selectbox(key="language").select(selected)
    app.selectbox(key="mode").select(mode)
    app.button[1].click().run()

    assert not app.exception and not app.error
    result = app.session_state["result"][0]
    assert result.language == expected
    assert result.mode == mode
    assert not result.fallback_reason
    assert bool(refs) is (mode == "guarded")
    assert app.get("download_button")
    if expected == "fa-prs":
        assert any("Auto suggests Persian / Dari." in c.value for c in app.caption)
        assert any(c.value.endswith("Persian / Dari") for c in app.caption)


def test_mixed_script_family_abstention_still_produces_output():
    source = "امروز هوا خوب است و جلسه شروع کرد. افتتحت المكتبةُ المعرضَ."
    app = app_testing.AppTest.from_file(APP).run()
    app.text_area(key="passage").set_value(source)
    app.button[1].click().run()

    assert not app.exception and not app.error
    assert app.session_state["result"][0].language is None
    assert any("Auto is uncertain." in caption.value for caption in app.caption)
    assert any(caption.value.endswith("Uncertain") for caption in app.caption)
    assert app.get("download_button")



@pytest.mark.parametrize(
    "case",
    [
        case for case in MULTILINGUAL_SMOKE_CASES
        if case["language"] in {"fa", "prs", "ar"}
    ],
    ids=lambda case: case["language"],
)
def test_shared_script_auto_keeps_label_on_model_fallback(case, monkeypatch):
    monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    app = app_testing.AppTest.from_file(APP).run()
    app.text_area(key="passage").set_value(case["source"])
    app.selectbox(key="mode").select("guarded")
    app.button[1].click().run()

    assert not app.exception and not app.error
    result = app.session_state["result"][0]
    assert result.language == case["auto_detection"]
    assert result.mode == "extractive"
    assert qwen.PORT_ENV in result.fallback_reason
    assert any(c.value.startswith("Extractive fallback") for c in app.caption)
    assert app.get("download_button")



@pytest.mark.skipif(
    not os.environ.get(qwen.PORT_ENV), reason="Requires a local Qwen server"
)
def test_live_persian_manual_and_auto_agree(monkeypatch):
    case = next(case for case in MULTILINGUAL_SMOKE_CASES if case["language"] == "fa")
    generate = qwen.generate_candidate
    instructions = []

    def record_language(text, length, language_name):
        instructions.append(language_name)
        return generate(text, length, language_name)

    monkeypatch.setattr(qwen, "generate_candidate", record_language)
    summaries = [
        summarizer.summarize(
            case["source"], length="short", language=row["selection"], mode="guarded"
        )
        for row in case["guarded_generation"]
    ]
    assert instructions == [row["instruction"] for row in case["guarded_generation"]]
    assert [s.language for s in summaries] == [
        row["displayed_language"] for row in case["guarded_generation"]
    ]
    assert all(s.mode == "guarded" for s in summaries)
    assert summaries[0].text == summaries[1].text



@pytest.mark.parametrize("language", ["ps", "auto"])
@pytest.mark.parametrize(("source", "candidate", "accepted"), [
    ("ملا جمعه ته راغی.", "ملا د جمعې په ورځ راغی.", False),
    ("د جمعې په ورځ راشه.", "جمعې ته راشه.", True),
])
def test_pashto_friday_context_in_guarded_app(
    language, source, candidate, accepted, monkeypatch
):
    reviewed = []

    def review(_prompt, payload):
        reviewed.append(json.loads(payload)["candidate"])
        return '{"supported":true,"evidence":[1]}'

    monkeypatch.setattr(qwen, "count_tokens", lambda *_args, **_kwargs: 12)
    monkeypatch.setattr(qwen, "generate_candidate", lambda *_args: candidate)
    monkeypatch.setattr(qwen, "review_candidate", review)
    app = app_testing.AppTest.from_file(APP).run()
    app.text_area(key="passage").set_value(source)
    app.selectbox(key="language").select(language)
    app.selectbox(key="mode").select("guarded")
    app.button[1].click().run()

    assert not app.exception and not app.error
    summary = app.session_state["result"][0]
    assert summary.text == (candidate if accepted else source)
    assert reviewed == ([candidate] if accepted else [])
    if not accepted:
        assert "month or weekday" in summary.fallback_reason
        assert any(c.value.startswith("Extractive fallback") for c in app.caption)
