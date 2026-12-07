from pathlib import Path

import pytest

from src import summarizer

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
    from src import qwen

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
