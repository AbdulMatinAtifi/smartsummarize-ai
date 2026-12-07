import json
from pathlib import Path

import pytest

from src.languages import LANGUAGES
from src.metrics import TextStats, character_reduction, count_text
from src.preprocessing import encode_text_export, validate_text


@pytest.mark.parametrize("text", ["", " \t\n", "\u00a0\u3000", "\u200d\u200f"])
def test_blank_input(text):
    with pytest.raises(ValueError, match="Enter some text"):
        validate_text(text)


def test_validation_preserves_unicode_and_line_endings():
    text = "می\u200cروم،\r\n你好！ cafe\u0301"
    assert validate_text(f"\u3000{text}\u00a0") == text


def test_invalid_unicode():
    with pytest.raises(ValueError, match="invalid Unicode"):
        validate_text("text\ud800")


def test_reading_directions_and_dari_tier():
    assert {code for code, lang in LANGUAGES.items() if lang.direction == "rtl"} == {
        "fa", "prs", "ps", "ur", "ar",
    }
    assert LANGUAGES["zh"].direction == "ltr"
    assert LANGUAGES["prs"].tier == "experimental"


@pytest.mark.parametrize("language_code", ["zh", None, "en"])
def test_chinese_counts_without_guessing_word_boundaries(language_code):
    assert count_text("你好，世界！", language_code) == TextStats(6, None)


def test_counts_keep_joined_words_and_skip_punctuation():
    assert count_text("می\u200cروم ، خانه") == TextStats(13, 2)
    assert count_text("") == TextStats(0, 0)


def test_character_reduction():
    assert character_reduction(10, 5) == 50
    assert character_reduction(10, 20) == -100
    assert character_reduction(0, 0) is None
    with pytest.raises(ValueError, match="nonnegative"):
        character_reduction(10, -1)


def test_plain_text_export():
    text = "<script>سلام</script>\r\n你好"
    result = encode_text_export(text)
    assert result.decode("utf-8") == text
    assert not result.startswith(b"\xef\xbb\xbf")


def test_samples_cover_primary_and_experimental_languages():
    path = Path(__file__).resolve().parents[1] / "examples" / "sample_texts.json"
    samples = json.loads(path.read_text(encoding="utf-8"))
    assert set(samples) == {
        code
        for code, lang in LANGUAGES.items()
        if lang.tier in {"primary", "experimental"}
    }
    for passage in samples.values():
        assert validate_text(passage) == passage
        assert encode_text_export(passage).decode("utf-8") == passage
