"""Count source tokens with the pinned Qwen tokenizer before freezing a corpus."""

import argparse
import json
from pathlib import Path

from src import qwen
from src.languages import LANGUAGES
from src.preprocessing import validate_text
from src.summarizer import MAX_INPUT_TOKENS


def preflight(cases: list[dict]) -> tuple[list[dict], list[dict]]:
    included = []
    report = []
    seen = set()
    for case in cases:
        identifier = case["id"]
        if (
            not isinstance(identifier, str)
            or not identifier.strip()
            or identifier in seen
        ):
            raise ValueError(f"Invalid or duplicate passage ID: {identifier!r}")
        seen.add(identifier)
        language = case["language"]
        if language not in LANGUAGES:
            raise ValueError(f"Unsupported passage language: {language!r}")
        try:
            source = validate_text(case["source"])
        except ValueError as error:
            report.append({
                "id": identifier, "language": language, "tokens": None,
                "included": False, "reason": str(error),
            })
            continue
        count = qwen.count_tokens(source, add_special=True)
        eligible = count <= MAX_INPUT_TOKENS
        if eligible:
            included.append(case)
        report.append({
            "id": identifier, "language": language, "tokens": count,
            "included": eligible,
            "reason": None if eligible else f"Exceeds {MAX_INPUT_TOKENS} input tokens.",
        })
    return included, report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--eligible", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if len({p.resolve() for p in (args.corpus, args.eligible, args.report)}) != 3:
        parser.error("Use distinct paths for the corpus, eligible corpus, and report.")
    if args.eligible.exists() or args.report.exists():
        parser.error("Use new paths for the eligible corpus and report.")
    cases = json.loads(args.corpus.read_text(encoding="utf-8-sig"))
    try:
        if not isinstance(cases, list):
            raise ValueError("The corpus must be a JSON array.")
        included, report = preflight(cases)
    except (KeyError, TypeError, ValueError, qwen.QwenUnavailableError) as error:
        parser.error(str(error))
    for output, data in ((args.eligible, included), (args.report, report)):
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(included)}/{len(report)} passages meet the input token limit.")


if __name__ == "__main__":
    main()
