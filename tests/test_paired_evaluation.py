import hashlib
import json
import sys
from types import SimpleNamespace

import pytest

from scripts import evaluate_blind_factuality as evaluation
from scripts.gate_manifest import FILES, fingerprint


def test_paired_runner_uses_only_source_and_labels_each_attempt(monkeypatch, tmp_path):
    cases = [
        {
            "id": "sample",
            "language": "prs",
            "source": "آب قطع می‌شود.",
            "reference": "Reviewer-only information.",
        }
    ]
    corpus = tmp_path / "manifest.json"
    corpus.write_text(json.dumps(cases), encoding="utf-8")
    output = tmp_path / "output.jsonl"
    model = tmp_path / "model.gguf"
    model.write_bytes(b"fixture model")
    manifest = tmp_path / "freeze.json"
    freeze = {
        "commit": "a" * 40,
        "gate_sha256": "b" * 64,
        "model_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
        "corpus_sha256": hashlib.sha256(corpus.read_bytes()).hexdigest(),
        "server_flags": ["--ctx-size", "4096"],
    }
    manifest.write_text(json.dumps(freeze), encoding="utf-8")
    monkeypatch.setattr(evaluation, "ROOT", tmp_path)
    monkeypatch.setattr(
        evaluation, "fingerprint", lambda root: {"gate_sha256": "b" * 64}
    )
    seen = []

    def fake_summary(source, *, language, length, mode):
        seen.append((source, language, length, mode))
        return SimpleNamespace(
            text=source,
            language=None if language == "auto" else language,
            mode="extractive",
            fallback_reason="test fallback",
            elapsed_seconds=1.0,
        )

    monkeypatch.setattr(evaluation, "summarize", fake_summary)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate",
            "--corpus",
            str(corpus),
            "--language-mode",
            "both",
            "--output",
            str(output),
            "--freeze-manifest",
            str(manifest),
            "--model-file",
            str(model),
        ],
    )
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
    assert all(row["freeze"] == freeze for row in rows)


def test_freeze_manifest_rejects_the_wrong_gate_before_inference(monkeypatch, tmp_path):
    manifest = tmp_path / "freeze.json"
    manifest.write_text(
        json.dumps(
            {
                "commit": "a" * 40,
                "gate_sha256": "b" * 64,
                "model_sha256": "c" * 64,
                "corpus_sha256": "d" * 64,
                "server_flags": ["--ctx-size", "4096"],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        evaluation, "fingerprint", lambda root: {"gate_sha256": "e" * 64}
    )
    with pytest.raises(ValueError, match="gate differs"):
        evaluation._load_freeze(manifest, tmp_path / "model", tmp_path / "corpus")


def test_gate_hash_survives_crlf_conversion(tmp_path):
    for path in FILES:
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"first\nsecond\n")
    before = fingerprint(tmp_path)
    for path in FILES:
        (tmp_path / path).write_bytes(b"first\r\nsecond\r\n")
    assert fingerprint(tmp_path) == before
    (tmp_path / FILES[0]).write_bytes(b"first\r\nchanged\r\n")
    assert fingerprint(tmp_path)["gate_sha256"] != before["gate_sha256"]
