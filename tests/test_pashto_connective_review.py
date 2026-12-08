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
    _has_pashto_cause,
    _pashto_connective_note,
    _pashto_source_frames,
    check_summary,
)
from src.languages import language_evidence
from src.preprocessing import split_sentences

_ROWS = json.loads(
    (Path(__file__).with_name("fixtures") / "pashto_connective_review.json")
    .read_text(encoding="utf-8")
)
_FROZEN = [row for row in _ROWS if "note_modes" in row]
_LITERAL_BLOCKS = [row for row in _ROWS if row.get("reject_layer") == "literal"]
_EXPLICIT_TIMING = [row for row in _ROWS if row["group"] == "explicit_timing"]


@pytest.mark.parametrize("language", ["ps", None], ids=["manual", "auto"])
@pytest.mark.parametrize("row", _LITERAL_BLOCKS, ids=lambda row: row["id"])
def test_unsupported_frame_is_blocked_before_qwen(row, language):
    match = _PASHTO_NO.search(row["candidate"])
    assert match is not None
    assert _PASHTO_WHEN.fullmatch(row["candidate"][:match.start()].rstrip())
    assert _has_pashto_cause(row["candidate"], _pashto_source_frames(row["source"]))
    assert _pashto_connective_note(
        split_sentences(row["source"]), row["candidate"]
    ) is None

    def unexpected_review(_prompt, _payload):
        pytest.fail("The literal check must reject the unsupported clause join.")

    outcome = check_summary(
        row["source"], row["candidate"], unexpected_review, language=language
    )
    assert not outcome.supported
    assert outcome.reason == row["expected_reason"]


@pytest.mark.parametrize("language", ["ps", None], ids=["manual", "auto"])
@pytest.mark.parametrize("row", _EXPLICIT_TIMING, ids=lambda row: row["id"])
def test_supported_timing_reaches_qwen(row, language):
    def review(_prompt, payload):
        source = json.loads(payload)["source"]
        return json.dumps(
            {"supported": True, "evidence": [item["id"] for item in source]}
        )

    outcome = check_summary(row["source"], row["candidate"], review, language=language)
    assert outcome.supported


def test_comma_is_optional_in_a_source_when_frame():
    source = "احمد چې بس ته راغی خلک کورونو ته لاړل."
    candidate = "احمد چې بس ته راغی نو خلک کورونو ته لاړل."
    assert _pashto_source_frames(source) == {"when"}
    assert _pashto_connective_note(
        split_sentences(source), candidate
    ) == _PASHTO_CONNECTIVE_NOTE


def test_note_source_match_folds_arabic_yeh_and_kaf():
    source = "چې ښوونځي ته راغی، احمد کتاب واخیست."
    candidate = "چې ښوونځي ته راغی نو احمد کتاب واخیست."
    for original, summary in (
        (source.translate(str.maketrans("یک", "يك")), candidate),
        (source, candidate.translate(str.maketrans("یک", "يك"))),
    ):
        assert _pashto_connective_note(
            split_sentences(original), summary
        ) == _PASHTO_CONNECTIVE_NOTE


def test_reworded_claim_does_not_get_the_exact_match_note():
    row = next(row for row in _ROWS if row["id"] == "R01")
    assert _pashto_connective_note(
        split_sentences(row["source"]), row["candidate"]
    ) is None


def test_reported_speech_does_not_license_a_when_frame():
    source = "احمد وویل چې هغه بس ته راغی. خلک کورونو ته لاړل."
    assert _pashto_source_frames(source) == set()


def test_short_conditional_keeps_language_abstention():
    row = next(row for row in _FROZEN if row["id"] == "F11")
    assert language_evidence(row["source"]) is None
    assert language_evidence(row["candidate"]) is None
    frames = _pashto_source_frames(row["source"])
    assert frames == {"if"}
    assert not _has_pashto_cause(row["candidate"], frames)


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
    mode = "auto" if language is None else "manual"
    assert calls[0].get("note") == (
        _PASHTO_CONNECTIVE_NOTE if mode in row["note_modes"] else None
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


@pytest.mark.parametrize("language", ["ps", None], ids=["manual", "auto"])
@pytest.mark.parametrize(
    "row", [row for row in _ROWS if "review_payload" in row],
    ids=lambda row: row["id"],
)
def test_gate_keeps_expected_review_payload(row, language):
    calls = []

    def review(_prompt, payload):
        calls.append(json.loads(payload))
        return json.dumps({"supported": row["expected"], "evidence": [1]})

    outcome = check_summary(row["source"], row["candidate"], review, language=language)
    assert calls == [row["review_payload"]]
    assert outcome.supported is row["expected"]



@pytest.mark.skipif(
    not os.environ.get(qwen.PORT_ENV), reason="Requires a local Qwen server"
)
@pytest.mark.parametrize("language", ["ps", None], ids=["manual", "auto"])
@pytest.mark.parametrize(
    "row",
    [
        row for row in _ROWS
        if row.get("frozen_reversal") or row["group"] == "known_false_rejection"
    ],
    ids=lambda row: row["id"],
)
def test_frozen_qwen_rejections(row, language):
    calls = []

    def review(prompt, payload):
        calls.append(json.loads(payload))
        verdict = qwen.review_candidate(prompt, payload)
        if row["group"] == "known_false_rejection":
            assert json.loads(verdict)["supported"] is False, (
                f"{row['id']} now passes live Qwen. Review this known_false_rejection."
            )
        else:
            assert json.loads(verdict)["supported"] is False
        return verdict

    result = check_summary(row["source"], row["candidate"], review, language=language)
    assert calls == [row["review_payload"]]
    assert not result.supported
