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


def prepare(
    results: Path, corpus: Path, destination: Path, *,
    answer_key: Path | None = None,
) -> None:
    sources = {
        item["id"]: item["source"]
        for item in json.loads(corpus.read_text(encoding="utf-8"))
    }
    references = (
        json.loads(answer_key.read_text(encoding="utf-8-sig")) if answer_key else {}
    )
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
        "review_id", "language", "source", "summary", "factuality", "severity",
        "main_point_reference", "main_point", "language_fidelity", "notes",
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
                main_points = {
                    references[attempt["id"]]["main_point"] for attempt in attempts
                } if answer_key else {""}
                if len(main_points) != 1:
                    raise ValueError("Duplicate review pairs disagree on main point.")
                reference = main_points.pop()
                writer.writerow({
                    "review_id": identifier, "language": language,
                    "source": _spreadsheet_text(source),
                    "summary": _spreadsheet_text(summary),
                    "main_point_reference": _spreadsheet_text(reference),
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
    parser.add_argument("--answer-key", type=Path)
    args = parser.parse_args()
    prepare(args.results, args.corpus, args.destination, answer_key=args.answer_key)


if __name__ == "__main__":
    main()
