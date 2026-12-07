"""Replay the seven prior fallback cases and run the frozen recovery checks."""

import json
from pathlib import Path

from scripts.evaluate_blind_factuality import capture_case

ROOT = Path(__file__).resolve().parents[1]


def load(path: str) -> list[dict]:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main() -> None:
    prior = json.loads(
        (ROOT / "docs/blind-factuality-results.json").read_text(encoding="utf-8")
    )
    fallback_ids = {row["id"] for row in prior["cases"] if row["mode"] == "extractive"}
    replay = [
        case for case in load("examples/blind_factuality_passages.json")
        if case["id"] in fallback_ids
    ]
    fresh = load("examples/recovery_factuality_passages.json")
    for group, cases in (("replay", replay), ("fresh", fresh)):
        for case in cases:
            result = capture_case(case)
            line = json.dumps({"group": group, **result}, ensure_ascii=False)
            print(line, flush=True)


if __name__ == "__main__":
    main()
