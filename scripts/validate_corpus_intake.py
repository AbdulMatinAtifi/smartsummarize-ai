"""Validate private submission metadata before the Qwen token preflight."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from src.preprocessing import validate_text

LANGUAGES = ("ps", "prs", "fa", "en", "ar", "ur", "zh")
QUANTITATIVE = {"ps", "prs", "fa"}
CATEGORIES = {"representative", "diagnostic"}


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(corpus, answer_key):
    if not isinstance(corpus, list) or not isinstance(answer_key, dict):
        raise ValueError("Expected a corpus array and an answer-key object.")
    if not corpus:
        raise ValueError("The corpus is empty.")
    ids = set()
    counts = Counter()
    authors = defaultdict(set)
    for row in corpus:
        if not isinstance(row, dict) or row.keys() != {"id", "language", "source"}:
            raise ValueError("Each corpus entry needs only id, language, and source.")
        identifier = row["id"]
        if not _text(identifier) or identifier in ids:
            raise ValueError(f"Invalid or duplicate passage ID: {identifier!r}")
        ids.add(identifier)
        language = row["language"]
        if language not in LANGUAGES:
            raise ValueError(f"{identifier}: unsupported intake language.")
        if not _text(row["source"]):
            raise ValueError(f"{identifier}: source must be nonempty text.")
        try:
            validate_text(row["source"])
        except ValueError as error:
            raise ValueError(f"{identifier}: {error}") from error

        entry = answer_key.get(identifier)
        if not isinstance(entry, dict):
            raise ValueError(f"{identifier}: missing or invalid answer-key entry.")
        for field in ("main_point", "author_id", "variety", "reuse_permission"):
            if not _text(entry.get(field)):
                raise ValueError(f"{identifier}: {field} must be nonempty text.")
        for field in ("supporting_sentences", "legitimate_ambiguities"):
            value = entry.get(field)
            if not isinstance(value, list) or not all(_text(item) for item in value):
                raise ValueError(f"{identifier}: {field} must be an array of text.")
        if not entry["supporting_sentences"]:
            raise ValueError(f"{identifier}: supply at least one supporting sentence.")
        if "adaptations" not in entry or (
            entry["adaptations"] is not None and not _text(entry["adaptations"])
        ):
            raise ValueError(f"{identifier}: adaptations must be null or text.")
        category = entry.get("category")
        if not isinstance(category, str) or category not in CATEGORIES:
            raise ValueError(f"{identifier}: unknown category.")
        if category == "representative" and language not in QUANTITATIVE:
            raise ValueError(f"{identifier}: {language} is diagnostic-only this round.")
        counts[language, category] += 1
        authors[language].add(entry["author_id"].strip())

    if extra := answer_key.keys() - ids:
        raise ValueError(f"Answer key has unmatched IDs: {', '.join(sorted(extra))}.")
    return [
        {
            "language": lang,
            "representative": counts[lang, "representative"],
            "diagnostic": counts[lang, "diagnostic"],
            "declared_authors": len(authors[lang]),
            "representative_target": 100 if lang in QUANTITATIVE else 0,
            "representative_planning_floor": 85 if lang in QUANTITATIVE else 0,
            "diagnostic_target": 15,
            "author_target": 2,
        }
        for lang in LANGUAGES
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--answer-key", type=Path, required=True)
    args = parser.parse_args()
    try:
        corpus, key = (
            json.loads(
                path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_object
            )
            for path in (args.corpus, args.answer_key)
        )
        totals = validate(corpus, key)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
