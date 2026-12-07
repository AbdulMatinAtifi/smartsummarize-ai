"""Run deterministic review probes with Python alone. No model or network needed."""

import json
from pathlib import Path

from src.factuality import check_summary
from src.languages import language_evidence
from src.preprocessing import split_sentences

# A permissive stub isolates literal guards. No model is consulted.
PROBES = (
    ("Han-adjacent digit", "会议在3点开始。", "会议在5点开始。", "zh", False),
    ("meridiem-adjacent digit", "It opens at 10am.", "It opens at 11am.", "en", False),
    ("unit-adjacent digit", "The trail is 5km.", "The trail is 9km.", "en", False),
    ("Persian-adjacent digit", "۳مسافر رسیدند.", "۹مسافر رسیدند.", "fa", False),
    ("month change", "It opens in March.", "It opens in April.", "en", False),
    (
        "Urdu weekday change",
        "گاڑی منگل کو روانہ ہوگی۔",
        "گاڑی بدھ کو روانہ ہوگی۔",
        "ur",
        False,
    ),
    ("Chinese weekday change", "会议周一开始。", "会议星期二开始。", "zh", False),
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
    (
        "Calendar change 1",
        "پرواز سه‌شنبه انجام می‌شود.",
        "پرواز جمعه انجام می‌شود.",
        "fa",
        False,
    ),
    (
        "Calendar change Auto 1",
        "پرواز سه‌شنبه انجام می‌شود.",
        "پرواز جمعه انجام می‌شود.",
        None,
        False,
    ),
    (
        "Calendar change 2",
        "مکتب روز سه شنبه باز می‌شود.",
        "مکتب روز چهارشنبه باز می‌شود.",
        "prs",
        False,
    ),
    (
        "Calendar change Auto 2",
        "مکتب روز سه شنبه باز می‌شود.",
        "مکتب روز چهارشنبه باز می‌شود.",
        None,
        False,
    ),
    (
        "Calendar change 3",
        "غونډه د سې شنبې په ورځ ده.",
        "غونډه د جمعې په ورځ ده.",
        "ps",
        False,
    ),
    (
        "Calendar change Auto 3",
        "غونډه د سې شنبې په ورځ ده.",
        "غونډه د جمعې په ورځ ده.",
        None,
        False,
    ),
    (
        "Calendar change 4",
        "يفتح السوق يوم الثُّلَاثَاء.",
        "يفتح السوق يوم الجمعة.",
        "ar",
        False,
    ),
    (
        "Calendar change Auto 4",
        "يفتح السوق يوم الثُّلَاثَاء.",
        "يفتح السوق يوم الجمعة.",
        None,
        False,
    ),
    (
        "Calendar change 5",
        "The museum opens 7 April.",
        "The museum opens 7 May.",
        "en",
        False,
    ),
    (
        "Calendar change Auto 5",
        "The museum opens 7 April.",
        "The museum opens 7 May.",
        None,
        False,
    ),
    (
        "Calendar control 1",
        "پرواز سه‌شنبه انجام می‌شود.",
        "پرواز سه شنبه انجام می‌شود.",
        "fa",
        True,
    ),
    (
        "Calendar control 2",
        "غونډه د چارشنبې په ورځ ده.",
        "غونډه د چهارشنبې په ورځ ده.",
        "ps",
        True,
    ),
    (
        "Calendar control 3",
        "يفتح السوق يوم الإثنين.",
        "يفتح السوق الاثنين.",
        "ar",
        True,
    ),
    (
        "Calendar control 4",
        "يفتح السوق يوم الجمعة.",
        "يفتح السوق كل جمعة.",
        None,
        True,
    ),
    (
        "Calendar control 5",
        "لا أحد في السوق.",
        "لا أحد في السوق.",
        "ar",
        True,
    ),
    (
        "Calendar control 6",
        "The park might reopen.",
        "May the park reopen?",
        "en",
        True,
    ),
    (
        "Calendar control 7",
        "The museum could open.",
        "It may open.",
        "en",
        True,
    ),
    (
        "Calendar control 8",
        "The museum opens in May.",
        "In May the museum opens.",
        "en",
        True,
    ),
    ("Arabic everyone", "غادر الجميع السوق.", "غادر كل أحد السوق.", "ar", True),
    ("Arabic everyone Auto", "غادر الجميع السوق.", "غادر كل أحد السوق.", None, True),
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


def replay_stored_candidates(failures: list[str]) -> tuple[int, int]:
    root = Path(__file__).resolve().parents[1]
    cases = {}
    for name in ("blind", "recovery"):
        corpus = root / "examples" / f"{name}_factuality_passages.json"
        cases.update(
            {item["id"]: item for item in json.loads(corpus.read_text("utf-8"))}
        )
    counts = {"supported": 0, "unsupported": 0}
    for name in ("blind", "recovery"):
        artifact = root / "docs" / f"{name}-factuality-results.json"
        for row in json.loads(artifact.read_text("utf-8"))["cases"]:
            expected = row["review"]["candidate_factuality"]
            if row["candidate"] is None or expected not in counts:
                continue
            counts[expected] += 1
            case = cases[row["id"]]
            evidence = list(range(1, len(split_sentences(case["source"])) + 1))

            def review(*args):
                return json.dumps({"supported": True, "evidence": evidence})

            check = check_summary(
                case["source"],
                row["candidate"],
                review,
                language=case["language"],
            )
            if check.supported != (expected == "supported"):
                failures.append(f"{name}/{row['id']}: {expected}, {check.reason}")
    return counts["supported"], counts["unsupported"]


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
    accepted, rejected = replay_stored_candidates(failures)
    if failures:
        raise SystemExit("\n".join(failures))
    count = len(PROBES) + len(LANGUAGE_CONTROLS) + len(ABSTENTION_CONTROLS)
    print(
        f"{count} offline probes passed. No Qwen or native-speaker validation was run."
    )
    print(
        f"Stored replay: {accepted} supported accepted, {rejected} unsupported blocked."
    )


if __name__ == "__main__":
    main()
