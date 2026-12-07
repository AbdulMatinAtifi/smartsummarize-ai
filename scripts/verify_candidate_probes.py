"""Run deterministic review probes with Python alone. No model or network needed."""

from src.factuality import check_summary
from src.languages import language_evidence

# A permissive stub isolates literal guards. No model is consulted.
PROBES = (
    ("time shorthand", "It opens at 10:00.", "It opens at 10.", "en", True),
    ("hour reused as count", "It opens at 10:00.", "It sold 10 tickets.", "en", False),
    (
        "hour reused as cap",
        "It opens at 10:00.",
        "Attendance was capped at 10.",
        "en",
        False,
    ),
    ("nonzero seconds", "It opens at 10:00:30.", "It opens at 10.", "en", False),
    ("year shorthand", "It opened on 2026-12-07.", "It opened in 2026.", "en", True),
    (
        "year reused as count",
        "It opened on 2026-12-07.",
        "It holds 2026 books.",
        "en",
        False,
    ),
    (
        "day reused as count",
        "It opened on 2026-12-07.",
        "It holds 7 books.",
        "en",
        False,
    ),
    (
        "grouped number",
        "Alice received 1,000 tickets.",
        "Alice got 1000 tickets.",
        "en",
        True,
    ),
    (
        "negation",
        "The port did not close on Monday.",
        "The port closed on Monday.",
        "en",
        False,
    ),
    ("number words", "Two buses arrived.", "Three buses arrived.", "en", False),
    (
        "weekday",
        "The museum opens on Monday.",
        "The museum opens on Tuesday.",
        "en",
        False,
    ),
    (
        "swapped amounts",
        "Alice got 2 tickets and Bob got 3 tickets.",
        "Alice got 3 tickets and Bob got 2 tickets.",
        "en",
        False,
    ),
    (
        "implicit cause",
        "It rained. The park closed.",
        "It rained, so the park closed.",
        "en",
        False,
    ),
    (
        "Auto language drift",
        "The museum will close and the staff will leave.",
        "Le musée sera fermé dans la ville.",
        None,
        False,
    ),
    ("Auto event verb", "آب قطع می‌شود.", "آب قطع شد.", None, False),
)

LANGUAGE_CONTROLS = {
    "en": "The team will meet and this is final.",
    "fr": "Le musée sera fermé et les portes resteront fermées.",
    "es": "Los trenes salen con demora para las ciudades del norte.",
    "tr": "Bu toplantı için bir oda ve bir saat ayırdık.",
    "fa": "شهرداری گفت اتوبوس در خیابان حرکت خواهد کرد.",
    "prs": "شاروالی گفت موتر در سرک کنار دواخانه می‌ماند.",
    "ur": "شہر میں سڑک بند ہے اور لوگ وہاں نہیں جائیں گے۔",
    "ps": "د ښوونځي غونډه به په تالار کې وي.",
    "ar": "أعلنت الإدارة في يوم الجمعة أن السوق على الطريق الرئيسي.",
    "zh": "社区图书馆明天恢复开放。",
    "ja": "この図書館は明日開きます。",
    "ko": "도서관은 내일 문을 엽니다.",
}

ABSTENTION_CONTROLS = (
    "کتابخانه",
    "городская библиотека открыта",
    "पुस्तकालय खुला है",
)


def main() -> None:
    failures = []

    for label, source, candidate, language, expected in PROBES:
        evidence = [1, 2] if source == "It rained. The park closed." else [1]

        def review(*args):
            return '{"supported":true,"evidence":' + str(evidence) + "}"

        verdict = check_summary(source, candidate, review, language=language)
        if verdict.supported is not expected:
            failures.append(f"{label}: {verdict.reason}")

    for language, example in LANGUAGE_CONTROLS.items():
        if language_evidence(example) != language:
            failures.append(f"expected a {language} signal")
    for example in ABSTENTION_CONTROLS:
        if language_evidence(example) is not None:
            failures.append(f"expected abstention for {example!r}")
    if failures:
        raise SystemExit("\n".join(failures))
    count = len(PROBES) + len(LANGUAGE_CONTROLS) + len(ABSTENTION_CONTROLS)
    print(
        f"{count} offline probes passed. No Qwen or native-speaker validation was run."
    )


if __name__ == "__main__":
    main()
