import json
import sys
from types import SimpleNamespace

from scripts import evaluate_blind_factuality as evaluation


def test_paired_runner_uses_only_source_and_labels_each_attempt(monkeypatch, tmp_path):
    cases = [{
        "id": "sample", "language": "prs", "source": "آب قطع می‌شود.",
        "reference": "Reviewer-only information.",
    }]
    corpus = tmp_path / "manifest.json"
    corpus.write_text(json.dumps(cases), encoding="utf-8")
    output = tmp_path / "output.jsonl"
    seen = []

    def fake_summary(source, *, language, length, mode):
        seen.append((source, language, length, mode))
        return SimpleNamespace(
            text=source, language=None if language == "auto" else language,
            mode="extractive", fallback_reason="test fallback", elapsed_seconds=1.0,
        )

    monkeypatch.setattr(evaluation, "summarize", fake_summary)
    monkeypatch.setattr(sys, "argv", [
        "evaluate", "--corpus", str(corpus), "--language-mode", "both",
        "--output", str(output),
    ])
    evaluation.main()

    assert seen == [
        ("آب قطع می‌شود.", "prs", "short", "guarded"),
        ("آب قطع می‌شود.", "auto", "short", "guarded"),
    ]
    text = output.read_text(encoding="utf-8")
    rows = [json.loads(line) for line in text.splitlines()]
    assert [row["evaluation_mode"] for row in rows] == ["manual", "auto"]
    assert [row["detected_language"] for row in rows] == ["prs", None]
    assert all(row["reference_language"] == "prs" for row in rows)
