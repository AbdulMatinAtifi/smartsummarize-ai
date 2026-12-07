"""Run the release pilot on original passages with both summarization modes."""

import json
import platform
from collections import Counter
from pathlib import Path
from time import perf_counter
from unicodedata import category, name, normalize

from src.languages import detect_language
from src.metrics import character_reduction
from src.summarizer import MODEL_ID, MODEL_REVISION, load_model, summarize

CORPUS = Path(__file__).resolve().parents[1] / "examples" / "evaluation_passages.json"
ARABIC_VARIANTS = str.maketrans({"ي": "ی", "ك": "ک"})


def tokens(text: str, language: str) -> list[str]:
    """Use Han characters for Chinese and Unicode words elsewhere."""
    words = []
    word = []
    normalized = normalize("NFC", text.casefold()).translate(ARABIC_VARIANTS)
    for char in normalized:
        kind = category(char)
        if kind.startswith("M") or char in "\u200c\u200d":
            continue
        if language == "zh" and name(char, "").startswith("CJK "):
            if word:
                words.append("".join(word))
                word.clear()
            words.append(char)
        elif char.isalnum():
            word.append(char)
        elif word:
            words.append("".join(word))
            word.clear()
    if word:
        words.append("".join(word))
    return words


def rouge(summary: str, reference: str, language: str) -> tuple[float, float]:
    candidate = tokens(summary, language)
    target = tokens(reference, language)
    denominator = len(candidate) + len(target)
    if not denominator:
        return 0.0, 0.0
    overlap = sum((Counter(candidate) & Counter(target)).values())
    previous = [0] * (len(target) + 1)
    for token in candidate:
        row = [0]
        for index, other in enumerate(target):
            if token == other:
                best = previous[index] + 1
            else:
                best = max(row[-1], previous[index + 1])
            row.append(best)
        previous = row
    return 2 * overlap / denominator, 2 * previous[-1] / denominator


def main() -> None:
    corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
    start = perf_counter()
    _, _, torch = load_model()
    run = {
        "model": MODEL_ID,
        "revision": MODEL_REVISION,
        "python": platform.python_version(),
        "torch": torch.__version__,
        "platform": platform.platform(),
        "cpu": platform.processor(),
        "model_load_seconds": round(perf_counter() - start, 3),
        "preset": "short",
        "samples": [],
    }
    for passage in corpus:
        code = passage["language"]
        source = passage["source"]
        sample = {
            "id": passage["id"],
            "language": code,
            "auto_language": detect_language(source),
            "outputs": {},
        }
        for mode in ("abstractive", "extractive"):
            result = summarize(source, language=code, length=run["preset"], mode=mode)
            rouge1, rouge_l = rouge(result.text, passage["reference"], code)
            reduction = character_reduction(len(source), len(result.text))
            sample["outputs"][mode] = {
                "summary": result.text,
                "seconds": round(result.elapsed_seconds, 4),
                "character_reduction_pct": round(reduction, 2),
                "rouge1_f1": round(rouge1, 4),
                "rougeL_f1": round(rouge_l, 4),
            }
        run["samples"].append(sample)
    print(json.dumps(run, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
