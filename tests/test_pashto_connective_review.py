"""Keep the frozen Iqbal verdicts and note eligibility reproducible."""

import json
import os
from pathlib import Path

import pytest

from src import qwen
from src.factuality import (
    _PASHTO_CONNECTIVE_NOTE,
    _PASHTO_NO,
    _PASHTO_WHEN,
    _pashto_connective_note,
    check_summary,
)
from src.preprocessing import split_sentences

_ROWS = json.loads(
    (Path(__file__).with_name("fixtures") / "pashto_connective_review.json")
    .read_text(encoding="utf-8")
)
_FROZEN = [row for row in _ROWS if row["group"] == "frozen"]
_TRAPS = [row for row in _ROWS if row["group"] == "causal_trap"]


@pytest.mark.parametrize("row", _TRAPS, ids=lambda row: row["id"])
def test_temporal_pattern_alone_cannot_add_a_note(row):
    match = _PASHTO_NO.search(row["candidate"])
    assert match is not None
    assert _PASHTO_WHEN.fullmatch(row["candidate"][:match.start()].rstrip())
    assert _pashto_connective_note(
        split_sentences(row["source"]), row["candidate"]
    ) is None


def test_note_is_omitted_when_the_candidate_has_two_linkers():
    case = next(row for row in _FROZEN if row["id"] == "P")
    candidate = case["candidate"] + " نو بازار هم وتړل شو."
    assert _pashto_connective_note(split_sentences(case["source"]), candidate) is None


def _assert_frozen_outcome(row, language, reviewer):
    calls = []

    def capture(prompt, payload):
        calls.append(json.loads(payload))
        return reviewer(prompt, payload)

    outcome = check_summary(row["source"], row["candidate"], capture, language=language)
    assert len(calls) == 1  # The wrong claims must reach the reviewer.
    assert calls[0]["candidate"] == row["candidate"]
    assert calls[0].get("note") == (
        _PASHTO_CONNECTIVE_NOTE if row["id"] == "P" else None
    )
    assert outcome.supported is row["expected"]
    if not row["expected"]:
        assert outcome.reason == "The factuality check found an unsupported claim."


@pytest.mark.parametrize("language", ["ps", None], ids=["manual", "auto"])
@pytest.mark.parametrize("row", _FROZEN, ids=lambda row: row["id"])
def test_frozen_review_payload(row, language):
    def replay(_prompt, _payload):
        return json.dumps({"supported": row["expected"], "evidence": [1]})

    _assert_frozen_outcome(row, language, replay)


@pytest.mark.skipif(
    not os.environ.get(qwen.PORT_ENV), reason="Requires a local Qwen server"
)
@pytest.mark.parametrize("language", ["ps", None], ids=["manual", "auto"])
@pytest.mark.parametrize("row", _FROZEN, ids=lambda row: row["id"])
def test_frozen_live_qwen_verdict(row, language):
    _assert_frozen_outcome(row, language, qwen.review_candidate)
