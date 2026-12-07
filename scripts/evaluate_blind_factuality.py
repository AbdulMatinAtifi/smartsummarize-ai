"""Record the guarded result and candidate without giving the model references."""

import json
from pathlib import Path
from unittest.mock import patch

from src import qwen
from src.summarizer import InferenceError, summarize

CORPUS = (
    Path(__file__).resolve().parents[1] / "examples" / "blind_factuality_passages.json"
)


def capture_case(item: dict) -> dict:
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
                language=item["language"], mode="guarded",
            )
    except (InferenceError, ValueError) as error:
        return {"id": item["id"], "candidate": candidate, "error": str(error)}
    return {
        "id": item["id"],
        "candidate": candidate,
        "displayed": outcome.text,
        "mode": outcome.mode,
        "fallback_reason": outcome.fallback_reason,
        "seconds": round(outcome.elapsed_seconds, 3),
    }


def main() -> None:
    cases = json.loads(CORPUS.read_text(encoding="utf-8"))
    for item in cases:
        print(json.dumps(capture_case(item), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
