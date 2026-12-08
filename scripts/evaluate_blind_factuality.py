"""Record the guarded result and candidate without giving the model references."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from unittest.mock import patch

from scripts.gate_manifest import fingerprint
from src import qwen
from src.factuality import out_of_range_evidence_ids
from src.languages import language_evidence
from src.summarizer import InferenceError, summarize

ROOT = Path(__file__).resolve().parents[1]


def capture_case(item: dict, *, language_mode: str = "manual") -> dict:
    candidate = None
    generate = qwen.generate_candidate
    review = qwen.review_candidate
    evidence_signals = {
        "verifier_calls": 0,
        "out_of_range_evidence_ids": [],
        "out_of_range_evidence_count": 0,
        "rejected_out_of_range_evidence_count": 0,
    }

    def capture(*args, **kwargs):
        nonlocal candidate
        candidate = generate(*args, **kwargs)
        return candidate

    def capture_review(prompt, payload):
        evidence_signals["verifier_calls"] += 1
        raw = review(prompt, payload)
        try:
            verdict = json.loads(raw)
        except ValueError:
            return raw
        if isinstance(verdict, dict):
            source_count = len(json.loads(payload)["source"])
            invalid = out_of_range_evidence_ids(verdict.get("evidence"), source_count)
            evidence_signals["out_of_range_evidence_ids"].extend(invalid)
            evidence_signals["out_of_range_evidence_count"] += len(invalid)
            if verdict.get("supported") is False:
                evidence_signals["rejected_out_of_range_evidence_count"] += len(invalid)
        return raw

    try:
        with (
            patch.object(qwen, "generate_candidate", capture),
            patch.object(qwen, "review_candidate", capture_review),
        ):
            outcome = summarize(
                item["source"],
                length="short",
                language=item["language"] if language_mode == "manual" else "auto",
                mode="guarded",
            )
    except (InferenceError, ValueError) as error:
        return {
            "id": item["id"], "candidate": candidate, "error": str(error),
            **evidence_signals,
        }
    return {
        "id": item["id"],
        "candidate": candidate,
        "displayed": outcome.text,
        "mode": outcome.mode,
        "detected_language": outcome.language,
        "fallback_reason": outcome.fallback_reason,
        "seconds": round(outcome.elapsed_seconds, 3),
        **evidence_signals,
    }


def _file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _load_freeze(manifest: Path, model: Path, corpus: Path) -> dict:
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("The freeze manifest must be a JSON object.")
    lengths = {"commit": 40, "gate_sha256": 64, "model_sha256": 64, "corpus_sha256": 64}
    for key, length in lengths.items():
        if not re.fullmatch(rf"[0-9a-f]{{{length}}}", str(data.get(key, ""))):
            raise ValueError(f"Invalid or missing freeze field: {key}.")
    flags = data.get("server_flags")
    if (
        not isinstance(flags, list)
        or not flags
        or any(not isinstance(flag, str) or not flag for flag in flags)
    ):
        raise ValueError("Record the server flags as a list of nonempty strings.")
    if data["gate_sha256"] != fingerprint(ROOT)["gate_sha256"]:
        raise ValueError("The current gate differs from the freeze manifest.")
    if (ROOT / ".git").exists():
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
        ).strip()
        if data["commit"] != head:
            raise ValueError("The current commit differs from the freeze manifest.")
    if _file_sha256(corpus) != data["corpus_sha256"]:
        raise ValueError("The current corpus differs from the freeze manifest.")
    if _file_sha256(model) != data["model_sha256"]:
        raise ValueError("The supplied model file differs from the freeze manifest.")
    return {key: data[key] for key in (*lengths, "server_flags")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument(
        "--language-mode",
        choices=("manual", "auto", "both"),
        default="manual",
    )
    parser.add_argument("--output", type=Path, help="Write JSONL in UTF-8.")
    parser.add_argument("--freeze-manifest", type=Path, required=True)
    parser.add_argument("--model-file", type=Path, required=True)
    args = parser.parse_args()
    try:
        freeze = _load_freeze(args.freeze_manifest, args.model_file, args.corpus)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    cases = json.loads(args.corpus.read_text(encoding="utf-8"))
    modes = (args.language_mode,)
    if args.language_mode == "both":
        modes = ("manual", "auto")

    def write_results(stream):
        for mode in modes:
            for item in cases:
                result = capture_case(item, language_mode=mode)
                result["evaluation_mode"] = mode
                result["reference_language"] = item["language"]
                result["source_language_evidence"] = language_evidence(item["source"])
                result["candidate_language_evidence"] = language_evidence(
                    result["candidate"] or ""
                )
                result["freeze"] = freeze
                print(json.dumps(result, ensure_ascii=False), file=stream, flush=True)

    if args.output is None:
        write_results(None)
    else:
        with args.output.open("w", encoding="utf-8") as output:
            write_results(output)


if __name__ == "__main__":
    main()
