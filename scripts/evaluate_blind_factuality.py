"""Record the guarded result and candidate without giving the model references."""

import argparse
import json
from pathlib import Path
from unittest.mock import patch

from src import qwen
from src.summarizer import InferenceError, summarize

CORPUS = (
    Path(__file__).resolve().parents[1] / "examples" / "blind_factuality_passages.json"
)


def capture_case(item: dict, *, language_mode: str = "manual") -> dict:
    candidate = None
    generate = qwen.generate_candidate

    def capture(*args, **kwargs):
        nonlocal candidate
        candidate = generate(*args, **kwargs)
        return candidate

    try:
        with patch.object(qwen, "generate_candidate", capture):
            outcome = summarize(
                item["source"], length="short",
                language=item["language"] if language_mode == "manual" else "auto",
                mode="guarded",
            )
    except (InferenceError, ValueError) as error:
        return {"id": item["id"], "candidate": candidate, "error": str(error)}
    return {
        "id": item["id"],
        "candidate": candidate,
        "displayed": outcome.text,
        "mode": outcome.mode,
        "detected_language": outcome.language,
        "fallback_reason": outcome.fallback_reason,
        "seconds": round(outcome.elapsed_seconds, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument(
        "--language-mode", choices=("manual", "auto", "both"), default="manual",
    )
    parser.add_argument("--output", type=Path, help="Write JSONL in UTF-8.")
    args = parser.parse_args()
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
                print(json.dumps(result, ensure_ascii=False), file=stream, flush=True)

    if args.output is None:
        write_results(None)
    else:
        with args.output.open("w", encoding="utf-8") as output:
            write_results(output)


if __name__ == "__main__":
    main()
