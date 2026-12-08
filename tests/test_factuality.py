import json

import pytest

from src import factuality, qwen
from src.factuality import check_summary
from src.summarizer import summarize


def test_new_urdu_cause_fails_before_review():
    def unused(*args):
        pytest.fail("The explicit causal marker should reject the summary.")

    result = check_summary(
        "صبح سے بارش ہو رہی تھی۔ ریلوے نے گاڑی منسوخ کر دی۔",
        "بارش کی وجہ سے گاڑی منسوخ ہوئی۔",
        unused,
    )
    assert not result.supported
    assert "causal link" in result.reason


@pytest.mark.parametrize(
    "verdict",
    [
        "not JSON",
        '{"supported":false,"evidence":[1]}',
        '{"supported":true,"evidence":[0]}',
        '{"supported":true,"evidence":[true]}',
        '{"supported":true,"evidence":[]}',
        '{"supported":"true","evidence":[1]}',
    ],
)
def test_gate_rejects_unusable_or_unsupported_evidence(verdict):
    result = check_summary(
        "The park will close on Monday.", "The park closed.", lambda *_: verdict
    )
    assert not result.supported


@pytest.mark.parametrize(("evidence", "logged"), [([1, 2], True), ([], False)])
def test_rejected_verdict_logs_only_out_of_range_ids(evidence, logged, caplog):
    source = "The park is closed."
    result = check_summary(
        source, source,
        lambda *_: json.dumps({"supported": False, "evidence": evidence}),
    )
    assert result.reason == "The factuality check found an unsupported claim."
    assert not result.supported
    assert ("out-of-range evidence IDs [2]" in caplog.text) is logged
    assert source not in caplog.text


def test_evidence_must_contain_the_number_in_the_claim():
    source = "The council held 3 meetings. The bridge will close on Monday."
    claim = "The bridge will close for ۳ days."
    result = check_summary(
        source, claim, lambda *_: '{"supported":true,"evidence":[2]}'
    )
    assert not result.supported
    assert "number" in result.reason


def test_guarded_pass_keeps_candidate_and_uses_supplied_source(monkeypatch):
    source = "On Monday the council approved the plan. The vote was unanimous."
    candidate = "The council approved the plan on Monday."
    monkeypatch.setattr(qwen, "count_tokens", lambda text, **kwargs: len(text.split()))
    monkeypatch.setattr(qwen, "generate_candidate", lambda *args: candidate)

    def review(prompt, payload):
        inputs = json.loads(payload)
        assert inputs["candidate"] == candidate
        assert inputs["source"][0]["text"] == "On Monday the council approved the plan."
        return '{"supported":true,"evidence":[1]}'

    monkeypatch.setattr(qwen, "review_candidate", review)
    result = summarize(source, length="short", language="en", mode="guarded")
    assert result.text == candidate
    assert result.mode == "guarded"
    assert result.fallback_reason is None


def test_guarded_verification_failure_returns_labeled_extraction(monkeypatch):
    source = "شاروالی روز جمعه آب را قطع می‌کند. کارگران نل را ترمیم می‌کنند."
    monkeypatch.setattr(qwen, "count_tokens", lambda *args, **kwargs: 20)
    monkeypatch.setattr(
        qwen, "generate_candidate", lambda *args: "شاروالی آب را قطع کرد."
    )
    monkeypatch.setattr(
        qwen, "review_candidate", lambda *args: '{"supported":false,"evidence":[]}'
    )
    result = summarize(source, length="short", language="prs", mode="guarded")
    assert result.text in source
    assert result.mode == "extractive"
    assert result.fallback_reason
    assert result.input_tokens is None


def test_guarded_unavailable_server_falls_back(monkeypatch):
    monkeypatch.delenv(qwen.PORT_ENV, raising=False)
    text = "The school opens on Monday. Doors open at ten."
    result = summarize(text, length="short", mode="guarded")
    assert result.text in text
    assert result.mode == "extractive"
    assert qwen.PORT_ENV in result.fallback_reason


def test_guarded_over_limit_stays_an_error(monkeypatch):
    monkeypatch.setattr(qwen, "count_tokens", lambda *args, **kwargs: 513)
    with pytest.raises(ValueError, match="513 tokens"):
        summarize("The school opens on Monday.", mode="guarded")

@pytest.mark.parametrize(("language", "source", "claim", "message"), [
    ("prs", "شاروالی روز جمعه آب را قطع می‌کند. پیشتر باران بارید.",
     "شاروالی روز جمعه آب را قطع کرد.", "event verb"),
    ("zh", "听证会在社区举行。市政府决定暂停停车场运营。",
     "听证会决定暂停停车场运营。", "actor"),
])
def test_language_rules_reject_wrong_tense_or_actor(language, source, claim, message):
    def unused(*args):
        pytest.fail("A deterministic rule should reject this candidate.")

    result = check_summary(source, claim, unused, language=language)
    assert not result.supported
    assert message in result.reason


@pytest.mark.parametrize("language", ["ps", None])
@pytest.mark.parametrize(("source", "claim"), [
    (
        "د خبرو اترو له لارې موافقه وشوه. له دې وروسته کرکه او نفرت کم شول. "
        "د لیک له لارې خبر خپور شو.",
        "د کرکې او نفرت له لارې موافقه وشوه، او د لیک له لارې خبر خپور شو.",
    ),
    (
        "ترمیم د یوې وسیلې په واسطه وشو. اوبه بېرته راغلې او تنده کمه شوه.",
        "د تندې په وسیله اوبه بېرته راغلې.",
    ),
    (
        "مرستې د پله له لارې ورسېدې. په سیمه کې اندېښنه زیاته وه.",
        "مرستې د اندېښنې له لارې ورسېدې.",
    ),
])
def test_pashto_means_cannot_be_reassigned(language, source, claim):
    def unused(*args):
        pytest.fail("A reassigned means should be rejected before model review.")

    result = check_summary(source, claim, unused, language=language)
    assert not result.supported
    assert "causal link" in result.reason


@pytest.mark.parametrize(("source", "claim"), [
    (
        "د خبرو اترو له لارې موافقه وشوه. له دې وروسته کرکه او نفرت کم شول.",
        "موافقه د خبرو اترو په وسیله وشوه.",
    ),
    (
        "مرستې د زاړه پله له لارې ورسېدې. په سیمه کې اندېښنه زیاته وه.",
        "مرستې د پله له لارې ورسېدې.",
    ),
    (
        "د خبرو اترو له لارې موافقه وشوه. یو کس وویل چې په دې کې یې برخه اخیستې.",
        "د مصالحې له لارې موافقه وشوه.",
    ),
    (
        "د خبرو اترو له لارې موافقه وشوه. دا د منځګړیتوب هڅه وه.",
        "د دې له لارې موافقه وشوه.",
    ),
    (
        "خبر د لیک له لارې خپور شو. مرستې په بس ورسېدې.",
        "مرستې د بس له لارې ورسېدې.",
    ),
])
def test_pashto_means_allows_equivalent_or_implicit_wording(source, claim):
    result = check_summary(
        source, claim, lambda *_: '{"supported":true,"evidence":[1,2]}', language="ps"
    )
    assert result.supported



@pytest.mark.parametrize("marker", ["وروسته", "نه پس", "څخه پس"])
@pytest.mark.parametrize("language", ["ps", "auto"])
def test_pashto_review_timing_is_private_and_literals_keep_original(
    marker, language, monkeypatch
):
    source = "له تمرین څخه پس ازموینه پیل شوه."
    candidate = f"له تمرین {marker} ازموینه پیل شوه."
    normalized = "له تمرین وروسته ازموینه پیل شوه."
    literal_checks = []
    original_literal_check = factuality._unsupported_literal

    def check_literals(text, summary, language):
        literal_checks.append((text, summary))
        return original_literal_check(text, summary, language)

    def generate(text, *_args):
        assert text == source
        return candidate

    def review(_prompt, payload):
        assert json.loads(payload) == {
            "source": [{"id": 1, "text": normalized}],
            "candidate": normalized,
        }
        return '{"supported":true,"evidence":[1]}'

    monkeypatch.setattr(factuality, "_unsupported_literal", check_literals)
    monkeypatch.setattr(qwen, "count_tokens", lambda *args, **kwargs: 12)
    monkeypatch.setattr(qwen, "generate_candidate", generate)
    monkeypatch.setattr(qwen, "review_candidate", review)

    result = summarize(source, length="short", language=language, mode="guarded")
    assert result.mode == "guarded"
    assert result.text == candidate
    assert literal_checks == [(source, candidate), (source, candidate)]


@pytest.mark.parametrize("marker", ["مخکې", "مخکښې"])
def test_pashto_review_timing_leaves_before_untouched(marker):
    source = f"له ازموینې نه {marker} تمرین وشو."

    def review(_prompt, payload):
        assert json.loads(payload) == {
            "source": [{"id": 1, "text": source}],
            "candidate": source,
        }
        return '{"supported":true,"evidence":[1]}'

    assert check_summary(source, source, review, language="ps").supported


def test_unsupported_original_timing_stops_before_payload_normalization():
    source = "تمرین وشو. ازموینه پیل شوه."
    candidate = "له تمرین نه پس ازموینه پیل شوه."

    def unexpected_review(*_args):
        pytest.fail("The original timing claim must be checked before review.")

    result = check_summary(source, candidate, unexpected_review, language="ps")
    assert not result.supported
    assert result.reason == "The summary introduced an unsupported Pashto timing link."
