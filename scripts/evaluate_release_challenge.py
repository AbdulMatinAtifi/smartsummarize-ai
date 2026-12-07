"""Check whether extractive summaries include the designated main sentence."""

import argparse
import json
from pathlib import Path

from src.summarizer import summarize

CORPUS = (
    Path(__file__).resolve().parents[1] / "examples" / "release_challenge_passages.json"
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    passages = json.loads(parser.parse_args().corpus.read_text(encoding="utf-8"))
    results = []
    for passage in passages:
        source = passage["source"]
        target = passage["reference"]
        summaries = {}
        for length in ("short", "medium", "detailed"):
            result = summarize(
                source, language=passage["language"], length=length, mode="extractive",
            )
            summaries[length] = {
                "text": result.text, "includes_main": target in result.text,
            }
        results.append({
            "id": passage["id"],
            "key_sentence_position": passage["key_sentence_position"],
            "summaries": summaries,
        })
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
