"""Make separate blinded native-review CSVs from paired evaluation results."""

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path
from uuid import uuid4

from src.languages import LANGUAGES


def _spreadsheet_text(text: str) -> str:
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def prepare(results: Path, corpus: Path, destination: Path) -> None:
    sources = {
        item["id"]: item["source"]
        for item in json.loads(corpus.read_text(encoding="utf-8"))
    }
    by_language = defaultdict(dict)
    for line in results.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if not record.get("displayed"):
            continue
        language = record["reference_language"]
        if language not in LANGUAGES:
            raise ValueError(f"Unexpected review language: {language!r}")
        key = (sources[record["id"]], record["displayed"])
        by_language[language].setdefault(key, []).append({
            "id": record["id"],
            "condition": record["evaluation_mode"],
            "display_mode": record["mode"],
        })

    destination.mkdir(parents=True, exist_ok=True)
    mapping = {}
    fields = (
        "review_id", "language", "source", "summary", "factuality",
        "main_point", "language_fidelity", "notes",
    )
    for language, group in sorted(by_language.items()):
        reviews = list(group.items())
        random.SystemRandom().shuffle(reviews)
        with (destination / f"review-{language}.csv").open(
            "x", newline="", encoding="utf-8-sig",
        ) as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for (source, summary), attempts in reviews:
                identifier = uuid4().hex
                mapping[identifier] = attempts
                writer.writerow({
                    "review_id": identifier, "language": language,
                    "source": _spreadsheet_text(source),
                    "summary": _spreadsheet_text(summary),
                })

    private_key = destination / "PRIVATE-coordinator-key.json"
    with private_key.open("x", encoding="utf-8") as out:
        json.dump(mapping, out, ensure_ascii=False, indent=2)
        out.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.results, args.corpus, args.destination)


if __name__ == "__main__":
    main()
