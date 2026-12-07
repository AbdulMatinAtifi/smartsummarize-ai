"""Replay recorded errors and source-sentence controls against the local gate."""

import json
from pathlib import Path

from src.factuality import check_summary
from src.qwen import review_candidate

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "ps-late": "release-qwen-3.5-4b-results.json",
    "en-check": "release-qwen-3.5-4b-results.json",
    "prs-check": "release-qwen-3.5-4b-results.json",
    "ur-check": "release-qwen-3.5-4b-results.json",
    "ps-check": "release-qwen-3.5-pashto-results.json",
    "zh-late": "release-qwen-1.7b-results.json",
}


def load_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main() -> None:
    passages = {
        item["id"]: item
        for set_name in ("challenge", "followup")
        for item in load_json(f"examples/release_{set_name}_passages.json")
    }
    outcomes = []
    for case, filename in CASES.items():
        passage = passages[case]
        outputs = load_json(f"docs/{filename}")
        recorded = next(
            row["summary"]
            for run in outputs
            for row in run["outputs"]
            if row["id"] == case
        )
        for kind, candidate in (
            ("recorded_error", recorded),
            ("control", passage["reference"]),
        ):
            result = check_summary(
                passage["source"], candidate, review_candidate,
                language=passage["language"],
            )
            outcomes.append(
                {
                    "id": case,
                    "kind": kind,
                    "accepted": result.supported,
                    "reason": result.reason,
                }
            )
    source = passages["en-late"]["source"]
    paraphrase = (
        "The council approved a six-month overnight truck parking ban on Elm Street."
    )
    result = check_summary(source, paraphrase, review_candidate, language="en")
    outcomes.append({
        "id": "en-late",
        "kind": "paraphrase",
        "accepted": result.supported,
        "reason": result.reason,
    })
    print(json.dumps(outcomes, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
