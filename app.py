"""Streamlit interface for local multilingual summarization."""

import json
import os
from html import escape
from pathlib import Path

import streamlit as st

from src.languages import (
    LANGUAGES,
    MANUAL_ONLY,
    MANUAL_ONLY_ERROR,
    detect_language,
    language_info,
)
from src.metrics import character_reduction, count_text
from src.preprocessing import encode_text_export, validate_text
from src.summarizer import InferenceError, ModelUnavailableError, summarize

SAMPLE_PATH = Path(__file__).parent / "examples" / "sample_texts.json"
SAMPLES = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
MODES = {
    "extractive": "Extractive",
    "guarded": "Experimental Qwen · source-checked",
    "abstractive": "Research only · mT5 XL-Sum",
}
PRESETS = {"short": "Short", "medium": "Medium", "detailed": "Detailed"}


def language_label(code: str) -> str:
    if code == "auto":
        return "Auto"
    if code == "prs":
        return "Dari (experimental)"
    return language_info(code).name


def clear_result() -> None:
    st.session_state.pop("result", None)


def load_sample() -> None:
    code = st.session_state.sample
    st.session_state.passage = SAMPLES[code]
    st.session_state.language = code
    clear_result()


def clear_text() -> None:
    st.session_state.passage = ""
    clear_result()


def generate_summary(passage: str, length: str, language: str, mode: str) -> None:
    clear_result()
    try:
        text = validate_text(passage)
        if language == "auto" and detect_language(text) in MANUAL_ONLY:
            st.error(MANUAL_ONLY_ERROR)
            return
        with st.spinner("Generating summary…"):
            result = summarize(text, length=length, language=language, mode=mode)
    except (ValueError, InferenceError, ModelUnavailableError) as error:
        st.error(str(error))
    else:
        st.session_state.result = (result, count_text(text, result.language))


def show_result() -> None:
    result, source = st.session_state.result
    output = count_text(result.text, result.language)
    direction = language_info(result.language).direction if result.language else "auto"
    reduction = character_reduction(source.characters, output.characters)

    st.header("Summary", anchor=False)
    language = language_label(result.language) if result.language else "Uncertain"
    mode_label = "Extractive fallback" if result.fallback_reason else MODES[result.mode]
    st.caption(f"{mode_label}  ·  {language}")
    st.html(
        f'<div data-summary dir="{direction}" style="white-space: pre-wrap; '
        f'overflow-wrap: anywhere; text-align: start; unicode-bidi: isolate">'
        f"{escape(result.text)}</div>"
    )
    if result.fallback_reason:
        st.warning(result.fallback_reason)
    for warning in result.warnings:
        st.warning(warning)
    st.download_button(
        "Download summary (.txt)", data=encode_text_export(result.text),
        file_name="summary.txt", mime="text/plain; charset=utf-8", on_click="ignore",
    )

    with st.expander("Summary statistics", expanded=True):
        columns = st.columns(3)
        columns[0].metric("Input characters", f"{source.characters:,}")
        columns[1].metric("Summary characters", f"{output.characters:,}")
        if reduction is not None:
            columns[2].metric("Character reduction", f"{reduction:.1f}%")
        if source.words is not None and output.words is not None:
            st.write(
                f"Estimated words · {source.words:,} input / {output.words:,} summary"
            )
        if result.input_tokens is not None and result.output_tokens is not None:
            st.write(f"Model tokens · {result.input_tokens:,} input / "
                     f"{result.output_tokens:,} summary")
        st.write(f"Generation time · {result.elapsed_seconds:.2f} s")


def main() -> None:
    st.set_page_config(page_title="SmartSummarize AI", page_icon=":material/summarize:")
    st.title("SmartSummarize AI", anchor=False)
    st.caption("Summarize text in its original language on this device.")

    sample_column, load_column = st.columns([3, 1], vertical_alignment="bottom")
    sample_column.selectbox(
        "Sample passage", list(SAMPLES), format_func=language_label, key="sample",
    )
    load_column.button("Load sample", on_click=load_sample)

    language_column, length_column, mode_column = st.columns(3)
    language = language_column.selectbox(
        "Language", ["auto", *LANGUAGES], format_func=language_label,
        key="language", on_change=clear_result,
    )
    length = length_column.selectbox(
        "Summary length", list(PRESETS), index=1, format_func=PRESETS.__getitem__,
        key="length", on_change=clear_result,
    )
    available_modes = ["extractive", "guarded"]
    if os.environ.get("SMARTSUMMARIZE_ENABLE_RESEARCH_MT5") == "1":
        available_modes.append("abstractive")
    mode = mode_column.selectbox(
        "Mode", available_modes, format_func=MODES.__getitem__, key="mode",
        on_change=clear_result,
        help="Extractive quotes the source. Abstractive output may invent details.",
    )

    # Keep the editor readable with pasted RTL text, including when Auto abstains.
    st.html(
        "<style>[data-testid='stTextArea'] textarea "
        "{ unicode-bidi: plaintext; }</style>"
    )
    passage = st.text_area(
        "Text to summarize", key="passage", height=224, on_change=clear_result,
        placeholder="Paste an article or passage",
    )
    if language == "auto" and passage.strip():
        guess = detect_language(passage)
        if guess in MANUAL_ONLY:
            st.caption(
                "This looks like Persian or Dari. Please choose the language manually."
            )
        elif guess is None:
            st.caption("Auto is uncertain. You can select a language manually.")
        else:
            st.caption(f"Auto suggests {language_label(guess)}.")

    generate_column, clear_column, _ = st.columns([1.15, 1, 3])
    generate = generate_column.button("Generate", type="primary")
    clear_column.button("Clear", on_click=clear_text)
    if generate:
        generate_summary(passage, length, language, mode)
    if "result" in st.session_state:
        st.divider()
        show_result()


if __name__ == "__main__":
    main()
