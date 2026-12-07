import json

import pytest

from scripts.validate_corpus_intake import _unique_object, validate


@pytest.fixture
def submission():
    corpus = [{"id": "ps-0001", "language": "ps", "source": "غونډه ده."}]
    key = {
        "ps-0001": {
            "main_point": "غونډه ده.",
            "supporting_sentences": ["غونډه ده."],
            "legitimate_ambiguities": [],
            "category": "representative",
            "author_id": "private-author",
            "variety": "Pashto",
            "reuse_permission": "Permitted for evaluation.",
            "adaptations": None,
        }
    }
    return corpus, key


def test_intake_reports_counts_without_private_author_details(submission):
    totals = validate(*submission)
    ps = next(row for row in totals if row["language"] == "ps")
    assert ps["representative"] == ps["declared_authors"] == 1
    assert ps["representative_planning_floor"] == 85
    assert len(totals) == 7
    assert "private-author" not in json.dumps(totals)


def test_intake_rejects_duplicate_ids_and_json_keys(submission):
    corpus, key = submission
    with pytest.raises(ValueError, match="duplicate passage ID"):
        validate(corpus * 2, key)
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        json.loads('{"ps-0001": {}, "ps-0001": {}}', object_pairs_hook=_unique_object)


def test_intake_rejects_unmatched_keys_and_wrong_category(submission):
    corpus, key = submission
    with pytest.raises(ValueError, match="unmatched IDs"):
        validate(corpus, {**key, "unused": {}})
    corpus[0]["language"] = "en"
    with pytest.raises(ValueError, match="diagnostic-only"):
        validate(corpus, key)
