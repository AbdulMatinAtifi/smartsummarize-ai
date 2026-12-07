from scripts import preflight_corpus


def test_preflight_uses_guarded_token_limit_and_records_exclusions(monkeypatch):
    token_calls = []

    def count(source, *, add_special):
        token_calls.append((source, add_special))
        return 512 if source == "یک‌شنبه" else 513

    monkeypatch.setattr(preflight_corpus.qwen, "count_tokens", count)
    cases = [
        {"id": "a", "language": "fa", "source": "  یک‌شنبه  "},
        {"id": "b", "language": "ps", "source": "over"},
        {"id": "c", "language": "zh", "source": " "},
    ]
    eligible, report = preflight_corpus.preflight(cases)
    assert token_calls == [("یک‌شنبه", True), ("over", True)]
    assert eligible == cases[:1]
    assert [row["tokens"] for row in report] == [512, 513, None]
    assert [row["included"] for row in report] == [True, False, False]
    assert "512" in report[1]["reason"]
