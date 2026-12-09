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


def _smoke_rows():
    for case in MULTILINGUAL_SMOKE_CASES:
        for run in case["runs"]:
            setting = run["setting"] if run["online"] else "offline"
            yield pytest.param(
                case, run,
                id=f"{case['language']}-{run['selection']}-{setting}",
            )


@pytest.mark.parametrize(("case", "run"), list(_smoke_rows()))
def test_multilingual_app_smoke(case, run, monkeypatch):
    """Replay a captured live-model verdict and check the app's full routing."""
    source = case["source"]
    assert detect_language(source) == case["auto_detection"]
    assert language_evidence(source) == case["language_evidence"]

    if "error" in run:
        def unexpected_summarize(*_args, **_kwargs):
            pytest.fail("The app must stop before calling summarize.")

        monkeypatch.setattr(summarizer, "summarize", unexpected_summarize)
        app = app_testing.AppTest.from_file(APP).run()
        app.text_area(key="passage").set_value(source)
        app.selectbox(key="mode").select(run["setting"])
        app.button[1].click().run()

        assert not app.exception
        assert app.error[0].value == run["error"]
        caption = (
            "This looks like Persian or Dari. Please choose the language manually."
        )
        assert any(c.value == caption for c in app.caption)
        assert not app.header and not app.get("download_button")
        return

    instructions = []
    reviews = []

    def generate(text, length, language_name):
        assert text == source
        assert length == "short"
        instructions.append(language_name)
        return run["displayed"]

    def review(_prompt, payload):
        reviews.append(json.loads(payload)["candidate"])
        return json.dumps(run["verdict"])

    if run["online"]:
        monkeypatch.setattr(qwen, "count_tokens", lambda *_a, **_k: 40)
    else:
        monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    monkeypatch.setattr(qwen, "generate_candidate", generate)
    monkeypatch.setattr(qwen, "review_candidate", review)

    app = app_testing.AppTest.from_file(APP).run()
    app.text_area(key="passage").set_value(source)
    app.selectbox(key="language").select(run["selection"])
    app.selectbox(key="mode").select(run["setting"])
    app.selectbox(key="length").select("short")
    app.button[1].click().run()

    assert not app.exception and not app.error
    result = app.session_state["result"][0]
    assert result.language == run["displayed_language"]
    assert result.mode == run["result_mode"]
    assert result.text == run["displayed"]
    assert result.fallback_reason == run["fallback_reason"]
    assert app.get("download_button")
    if run["verdict"] is not None:
        assert instructions == [run["generation_instruction"]]
        assert reviews == [run["displayed"]]
    else:
        assert not instructions and not reviews
    if result.fallback_reason:
        assert any(c.value.startswith("Extractive fallback") for c in app.caption)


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



@pytest.mark.skipif(
    not os.environ.get(qwen.PORT_ENV), reason="Requires a local Qwen server"
)
@pytest.mark.parametrize("language", ["fa", "prs"])
def test_live_manual_persian_and_dari(language, monkeypatch):
    case = next(
        case for case in MULTILINGUAL_SMOKE_CASES if case["language"] == language
    )
    manual = next(
        run for run in case["runs"]
        if run["selection"] == language and run["verdict"] is not None
    )
    generate = qwen.generate_candidate
    instructions = []

    def record_language(text, length, language_name):
        instructions.append(language_name)
        return generate(text, length, language_name)

    monkeypatch.setattr(qwen, "generate_candidate", record_language)
    summary = summarizer.summarize(
        case["source"], length="short", language=language, mode="guarded"
    )
    assert instructions == [manual["generation_instruction"]]
    assert summary.language == language
    assert summary.mode == "guarded"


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
