import pytest

from scripts.evaluate import rouge, tokens


def test_unicode_tokenization_preserves_persian_words_and_segments_han():
    assert tokens("می‌روم، كتاب!", "fa") == ["میروم", "کتاب"]
    assert tokens("图书馆，AI。", "zh") == ["图", "书", "馆", "ai"]


def test_rouge_counts_repetitions_and_penalizes_reordering():
    rouge1, rouge_l = rouge("red red blue", "blue red", "en")
    assert rouge1 == pytest.approx(0.8)
    assert rouge_l == pytest.approx(0.4)
