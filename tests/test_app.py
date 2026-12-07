from pathlib import Path

import pytest

from src import summarizer

app_testing = pytest.importorskip("streamlit.testing.v1")
APP = Path(__file__).resolve().parents[1] / "app.py"


def test_blank_input_shows_an_error():
    app = app_testing.AppTest.from_file(APP).run()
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
    message = "Model unavailable. Use extractive mode."

    def unavailable():
        raise summarizer.ModelUnavailableError(message)

    monkeypatch.setattr(summarizer, "load_model", unavailable)
    app = app_testing.AppTest.from_file(APP).run()
    app.text_area(key="passage").set_value("A passage to summarize.").run()
    app.button[1].click().run()
    assert not app.exception
    assert app.error[0].value == message
    assert app.text_area(key="passage").value == "A passage to summarize."
