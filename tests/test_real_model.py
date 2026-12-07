"""Opt-in CPU smoke tests with the real pinned model."""

import json
import os
from pathlib import Path
from time import perf_counter
from unicodedata import name

import pytest

from src.summarizer import load_model, summarize

pytestmark = pytest.mark.skipif(
    os.environ.get("SMARTSUMMARIZE_REAL_MODEL") != "1",
    reason="Set SMARTSUMMARIZE_REAL_MODEL=1 to run the real CPU checks.",
)
SAMPLES = Path(__file__).with_name("fixtures") / "cpu_smoke_passages.json"


@pytest.fixture(scope="module")
def cpu_model():
    start = perf_counter()
    resources = load_model()
    print(f"\nInitial CPU model load: {perf_counter() - start:.3f}s")
    return resources


@pytest.mark.parametrize(("code", "script"), [
    ("en", "LATIN"), ("fa", "ARABIC"), ("ps", "ARABIC"), ("prs", "ARABIC"),
])
def test_cpu_inference(code, script, cpu_model):
    passage = json.loads(SAMPLES.read_text(encoding="utf-8"))[code]
    result = summarize(passage, language=code, length="short", mode="abstractive")
    print(json.dumps({
        "language": code, "summary": result.text,
        "inference_seconds": result.elapsed_seconds,
        "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
        "warnings": result.warnings,
    }, ensure_ascii=False))
    letters = [char for char in result.text if char.isalpha()]
    assert letters
    matching = sum(name(char, "").startswith(script) for char in letters)
    assert matching / len(letters) > 0.8
    assert result.mode == "abstractive"
    assert result.language == code
    assert load_model() is cpu_model


def test_real_tokenizer_rejects_long_input(cpu_model):
    with pytest.raises(ValueError, match=r"Input has \d+ tokens. Shorten it to 512"):
        summarize(
            "The library opened an exchange. " * 180, language="en", mode="abstractive",
        )
