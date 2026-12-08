"""Regression probes from the deterministic-layer review."""

import json

import pytest

from src.factuality import check_summary


def supported(*args):
    return '{"supported":true,"evidence":[1,2]}'


def result(source, summary, language=None):
    def review(*args):
        return '{"supported":true,"evidence":[1]}'

    return check_summary(source, summary, review, language=language)


@pytest.mark.parametrize(("source", "summary"), [
    ("Alice received 1,000 tickets.", "Alice received 1000 tickets."),
    ("It opened on 2026-12-07.", "It opened in 2026."),
    ("It opens at 10:00.", "It opens at 10."),
    ("It opens at 10:00:00.", "It opens at 10."),
    ("The shop opened on Monday and remains open.", "It has been open since Monday."),
    ("The hall closed owing to flooding.", "The hall closed because of flooding."),
    ("The hall closure was caused by rain.", "The hall closed because of rain."),
])
def test_equivalent_formatting_and_causal_markers(source, summary):
    assert result(source, summary, "en").supported


@pytest.mark.parametrize(("source", "summary"), [
    ("The library did not close on Friday.", "The library closed on Friday."),
    ("The library closed on Friday.", "The library did not close on Friday."),
    ("Two buses arrived.", "Three buses arrived."),
    ("The library closed on Monday.", "The library closed on Tuesday."),
    ("Alice received 2 tickets and Bob received 3 tickets.",
     "Alice received 3 tickets and Bob received 2 tickets."),
    ("The shop opened at 10:30.", "The shop opened at 10."),
    ("The shop opened at 10:00:30.", "The shop opened at 10."),
    ("The shop opened at 10:00.", "The shop sold 10 tickets."),
    ("The shop opened at 10:00.", "Attendance was capped at 10."),
    ("The museum opened on 2026-12-07.", "The museum held 2026 books."),
    ("The museum opened on 2026-12-07.", "The museum held 7 books."),
    ("The museum opened in 2026.", "The museum held 2026 books."),
    ("The museum opened in 2026.", "The museum opened on 2026-12-07."),
])
def test_literal_conflicts_reject_a_permissive_verdict(source, summary):
    assert not result(source, summary).supported


@pytest.mark.parametrize(("source", "summary"), [
    ("Rain fell. The park closed.", "Rain fell, so the park closed."),
    ("Rain fell. The park closed.", "Rain fell; therefore the park closed."),
    ("Rain fell. The park closed.", "The park closed since rain fell."),
    ("Rain fell. The park closed.", "Rain led to the park closure."),
    ("下雨了。公园关闭。", "下雨了，所以公园关闭。"),
    ("下雨了。公园关闭。", "下雨了，因此公园关闭。"),
    ("باران بارید. پارک بسته شد.", "پارک بسته شد چون باران بارید."),
    ("باران وورېد. پارک وتړل شو.", "باران وورېد، نو پارک وتړل شو."),
    ("بارش ہوئی۔ پارک بند ہوا۔", "بارش ہوئی جس نے پارک بند کر دیا۔"),
])
def test_new_cause_is_blocked_even_if_verifier_supports_it(source, summary):
    check = check_summary(source, summary, supported)
    assert not check.supported
    assert "causal" in check.reason


@pytest.mark.parametrize(("source", "summary", "expected"), [
    ("The city announced that the museum will close.",
     "Le musée sera fermé dans la ville.", "en"),
    ("د ښار له خوا اعلان وشو چې د ښوونځي دروازه تړل کېږي.",
     "شهرداری اعلام کرد خیابان بسته خواهد شد.", "ps"),
    ("شاروالی اعلام کرد که سرک نزدیک دواخانه بسته خواهد شد.",
     "شہر میں سڑک بند ہے اور لوگ وہاں نہیں جائیں گے۔", "prs"),
])
@pytest.mark.parametrize("manual", [True, False])
def test_detectable_language_drift(source, summary, expected, manual):
    check = result(source, summary, expected if manual else None)
    assert not check.supported
    assert "change language" in check.reason


def test_auto_applies_persian_dari_event_checks_even_without_a_language_guess():
    check = result("آب قطع می‌شود.", "آب قطع شد.")
    assert not check.supported
    assert "event verb" in check.reason


@pytest.mark.parametrize("language", ["prs", "fa-prs"])
def test_dari_to_persian_reports_conflicting_variety_cues(language):
    source = "شاروالی گفت سرک کنار دواخانه برای بس بسته می‌شود."
    translated = "شهرداری گفت خیابان کنار داروخانه برای اتوبوس بسته می‌شود."
    check = result(source, translated, language)
    assert not check.supported
    assert "variety" in check.reason


@pytest.mark.parametrize(("source", "candidate", "expected_reason"), [
    ("کتابخانه شنبه باز شد.", "کتابخانه یکشنبه باز شد.", "month or weekday"),
    ("مکتب روز شنبه باز شد.", "مکتب روز یکشنبه باز شد.", "month or weekday"),
    ("باران بارید. پارک بسته شد.", "پارک بسته شد چون باران بارید.", "causal link"),
    ("آب قطع می‌شود.", "آب قطع شد.", "event verb"),
])
def test_combined_label_preserves_literal_rules(source, candidate, expected_reason):
    def unexpected_review(*_args):
        pytest.fail("Combined language must run the same Persian and Dari checks.")

    check = check_summary(source, candidate, unexpected_review, language="fa-prs")
    assert not check.supported
    assert expected_reason in check.reason


def test_combined_label_accepts_fa_evidence():
    source = "شهرداری گفت خیابان باز خواهد شد."
    assert result(source, source, "fa-prs").supported


def test_combined_label_sends_order_to_reviewer():
    source = "پیش از باران، در بسته شد."
    candidate = "بعد از باران، در بسته شد."
    calls = []

    def reject(_prompt, payload):
        calls.append(json.loads(payload))
        return '{"supported":false,"evidence":[1]}'

    check = check_summary(source, candidate, reject, language="fa-prs")
    assert not check.supported
    assert calls == [{"source": [{"id": 1, "text": source}], "candidate": candidate}]


@pytest.mark.parametrize(
    ("source", "candidate", "language"),
    [
        ("会议在3点开始。", "会议在5点开始。", "zh"),
        ("The office opens at 10am.", "The office opens at 11am.", "en"),
        ("The trail is 5km long.", "The trail is 9km long.", "en"),
        ("۳مسافر رسیدند.", "۹مسافر رسیدند.", "fa"),
        ("3人到了。", "5人到了。", "zh"),
    ],
)
def test_attached_digit_changes_are_blocked(source, candidate, language):
    def accept(*args):
        return '{"supported":true,"evidence":[1]}'

    check = check_summary(source, candidate, accept, language=language)
    assert not check.supported
    assert "number" in check.reason


@pytest.mark.parametrize(
    ("source", "candidate", "language"),
    [
        ("The museum opens in March.", "The museum opens in April.", "en"),
        ("پرواز سه‌شنبه انجام می‌شود.", "پرواز جمعه انجام می‌شود.", "fa"),
        ("مکتب روز سه شنبه باز می‌شود.", "مکتب روز چهارشنبه باز می‌شود.", "prs"),
        ("غونډه د سې شنبې په ورځ ده.", "غونډه د جمعې په ورځ ده.", "ps"),
        ("يفتح السوق يوم الثُّلَاثَاء.", "يفتح السوق يوم الجمعة.", "ar"),
        ("The museum opens 7 April.", "The museum opens 7 May.", "en"),
        ("گاڑی منگل کو روانہ ہوگی۔", "گاڑی بدھ کو روانہ ہوگی۔", "ur"),
        ("会议周一开始。", "会议星期二开始。", "zh"),
    ],
)
@pytest.mark.parametrize("manual", [True, False])
def test_calendar_changes_are_blocked(source, candidate, language, manual):
    check = result(source, candidate, language if manual else None)
    assert not check.supported
    assert "month or weekday" in check.reason


def test_calendar_alias_and_noncausal_so_far_are_allowed():
    assert result("会议周一开始。", "会议星期一开始。", "zh").supported
    assert result(
        "The park remains open.", "So far the park remains open.", "en"
    ).supported


@pytest.mark.parametrize(
    ("source", "summary", "language"),
    [
        ("پرواز سه‌شنبه انجام می‌شود.", "پرواز سه شنبه انجام می‌شود.", "fa"),
        ("غونډه د چارشنبې په ورځ ده.", "غونډه د چهارشنبې په ورځ ده.", "ps"),
        ("يفتح السوق يوم الإثنين.", "يفتح السوق الاثنين.", "ar"),
        ("يفتح السوق يوم الجمعة.", "يفتح السوق كل جمعة.", None),
        ("لا أحد في السوق.", "لا أحد في السوق.", "ar"),
        ("The park might reopen.", "May the park reopen?", "en"),
        ("The museum could open.", "It may open.", "en"),
        ("The museum opens in May.", "In May the museum opens.", "en"),
    ],
)
def test_weekday_aliases_and_modal_may_are_allowed(source, summary, language):
    assert result(source, summary, language).supported


@pytest.mark.parametrize("language", ["ar", None])
def test_arabic_everyone_is_not_sunday(language):
    assert result("غادر الجميع السوق.", "غادر كل أحد السوق.", language).supported
    check = result("يفتح السوق يوم الجمعة.", "يفتح السوق يوم الأحد.", language)
    assert not check.supported
    assert "month or weekday" in check.reason
