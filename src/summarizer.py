"""Local CPU summarization with an explicit extractive fallback."""

import os
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import pairwise
from threading import Lock
from time import perf_counter
from typing import Any, Literal
from unicodedata import category, name

from src import qwen
from src.factuality import check_summary
from src.languages import LANGUAGES, PERSIAN_DARI, detect_language
from src.preprocessing import split_sentences, validate_text

MODEL_ID = "csebuetnlp/mT5_multilingual_XLSum"
MODEL_REVISION = "2437a524effdbadc327ced84595508f1e32025b3"
MAX_INPUT_TOKENS = 512
TOKEN_BUDGETS = {"short": 32, "medium": 64, "detailed": 84}
EXTRACTIVE_SENTENCES = {"short": 1, "medium": 2, "detailed": 3}

_TERMS = re.compile(r"[\u3400-\u9fff\u3040-\u30ff]|[^\W_]+(?:[\u200c\u200d][^\W_]+)*")
_ARABIC_LETTER = r"[\u0620-\u064a\u066e-\u06d3]"
_PASHTO_DASH_END = re.compile(
    rf"(?<={_ARABIC_LETTER})-{{1,2}}(?=[ \t]+{_ARABIC_LETTER}|$)"
)
_QUOTE_OPENERS = {"«", "“"}
_PASHTO_CONDITIONAL = re.compile(r"^که\s+[^،,]+[،,]\s*نو\s+\S")
_PASHTO_DEMONSTRATIVES = {"دغه", "دغې", "دغو"}
_load_lock = Lock()


class ModelUnavailableError(RuntimeError):
    """The local model could not be initialized."""


class InferenceError(RuntimeError):
    """The model failed to return a usable summary."""


@dataclass(frozen=True, slots=True)
class Summary:
    text: str
    mode: Literal["abstractive", "extractive", "guarded"]
    language: str | None
    input_tokens: int | None
    output_tokens: int | None
    elapsed_seconds: float
    warnings: tuple[str, ...]
    fallback_reason: str | None = None


@lru_cache(maxsize=1)
def _load_model() -> tuple[Any, Any, Any]:
    try:
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        options = {"revision": MODEL_REVISION}
        tokenizer = AutoTokenizer.from_pretrained(
            MODEL_ID, use_fast=False, legacy=True, **options
        )
        model = AutoModelForSeq2SeqLM.from_pretrained(
            MODEL_ID, use_safetensors=False, weights_only=True, **options
        )
        model.to("cpu").eval()
        # Large default thread pools can slow short autoregressive CPU requests.
        torch.set_num_threads(min(4, torch.get_num_threads(), os.cpu_count() or 1))
        return tokenizer, model, torch
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        raise ModelUnavailableError(
            "Could not load the pinned CPU model. Install requirements-model.txt "
            "and check the model cache, memory, and Hugging Face connection. "
            "You can also use extractive mode."
        ) from error


def load_model() -> tuple[Any, Any, Any]:
    """Load the pinned tokenizer and model once per process."""
    with _load_lock:
        return _load_model()


def _split_pashto_fallback(sentence: str) -> list[str]:
    endings = [match.end() for match in _PASHTO_DASH_END.finditer(sentence)]
    # Repeated attached dashes can serve as prose punctuation.
    if len(endings) < 2 or any(opener in sentence for opener in _QUOTE_OPENERS):
        return [sentence]
    boundaries = [0, *endings]
    if boundaries[-1] < len(sentence):
        boundaries.append(len(sentence))
    return [sentence[start:end].strip() for start, end in pairwise(boundaries)]


def _extract(
    text: str, length: str, *,
    broaden_short: bool = False, language: str | None = None,
) -> str:
    pashto_short = broaden_short and length == "short" and language == "ps"
    sentences = split_sentences(text, keep_quoted=pashto_short)
    if pashto_short and len(sentences) == 1:
        sentences = _split_pashto_fallback(sentences[0])

    def terms(sentence: str) -> set[str]:
        unmarked = "".join(
            char for char in sentence.casefold() if not category(char).startswith("M")
        )
        return set(_TERMS.findall(unmarked))

    sentence_terms = [terms(sentence) for sentence in sentences]
    frequencies = Counter(term for words in sentence_terms for term in words)
    scores = []
    for position, words in enumerate(sentence_terms, start=1):
        shared = sum(frequencies[word] > 1 for word in words) / max(len(words), 1)
        # Favor the lead while letting a strongly shared topic outweigh position.
        scores.append(0.55 / position + 0.45 * shared)
    ranked = sorted(range(len(sentences)), key=lambda index: -scores[index])
    chosen = ranked[:EXTRACTIVE_SENTENCES[length]]
    if broaden_short and length == "short" and len(sentences) > 1:
        alternatives = [
            index for index in ranked[1:] if sentences[index] != sentences[ranked[0]]
        ]
        if alternatives:
            # Add a complementary source sentence instead of doubling down on the lead.
            def extra_score(index: int) -> tuple[int, float]:
                novel_terms = sentence_terms[index] - sentence_terms[ranked[0]]
                return len(novel_terms), scores[index]

            chosen.append(max(alternatives, key=extra_score))
        if language == "ps":
            for index in chosen:
                following = index + 1
                if (
                    following < len(sentences)
                    and following not in chosen
                    and _PASHTO_CONDITIONAL.match(sentences[following])
                    and sentence_terms[index] & sentence_terms[following]
                    & _PASHTO_DEMONSTRATIVES
                ):
                    # Preserve the complete condition with its referent.
                    chosen = [index, following]
                    break
    chosen.sort()
    return " ".join(sentences[index] for index in chosen)


def _script_profile(text: str) -> set[str]:
    return {name(char, "").partition(" ")[0] for char in text if char.isalpha()}


def _extractive_result(
    text: str, length: str, language: str | None, warnings: list[str],
    start: float, fallback_reason: str | None = None,
) -> Summary:
    summary = _extract(
        text, length, broaden_short=fallback_reason is not None, language=language,
    )
    return Summary(
        summary, "extractive", language, None, None, perf_counter() - start,
        tuple(warnings), fallback_reason,
    )


def _summarize_guarded(
    text: str, length: str, language: str | None, warnings: list[str],
) -> Summary:
    start = perf_counter()
    try:
        input_tokens = qwen.count_tokens(text, add_special=True)
    except qwen.QwenUnavailableError as error:
        return _extractive_result(text, length, language, warnings, start, str(error))
    if input_tokens > MAX_INPUT_TOKENS:
        raise ValueError(
            f"Input has {input_tokens} tokens. "
            f"Shorten it to {MAX_INPUT_TOKENS} or fewer."
        )

    try:
        language_name = (
            LANGUAGES[language].name if language and language != PERSIAN_DARI else None
        )
        candidate = validate_text(qwen.generate_candidate(text, length, language_name))
        source_scripts = _script_profile(text)
        candidate_scripts = _script_profile(candidate)
        if not candidate_scripts or source_scripts.isdisjoint(candidate_scripts):
            return _extractive_result(
                text, length, language, warnings, start,
                "The generated summary did not preserve the source script.",
            )
        review_language = "fa" if language == PERSIAN_DARI else language
        check = check_summary(
            text, candidate, qwen.review_candidate, language=review_language
        )
        if not check.supported:
            return _extractive_result(
                text, length, language, warnings, start, check.reason,
            )
        output_tokens = qwen.count_tokens(candidate)
    except (qwen.QwenUnavailableError, ValueError) as error:
        return _extractive_result(text, length, language, warnings, start, str(error))
    warnings.append("Review the summary against the source before use.")
    return Summary(
        candidate, "guarded", language, input_tokens, output_tokens,
        perf_counter() - start, tuple(warnings),
    )


def summarize(
    text: str, *, length: str = "medium", language: str = "auto",
    mode: Literal["abstractive", "extractive", "guarded"] = "extractive",
) -> Summary:
    """Summarize text using the selected mode and source language."""
    text = validate_text(text)
    if length not in TOKEN_BUDGETS:
        raise ValueError("Choose short, medium, or detailed.")
    if language != "auto" and language not in LANGUAGES:
        raise ValueError("Choose Auto or a registered language.")
    if mode not in {"abstractive", "extractive", "guarded"}:
        raise ValueError("Choose a registered summarization mode.")

    selected = detect_language(text) if language == "auto" else language
    warnings = []
    if selected is None:
        warnings.append("Source language is uncertain. Select it manually if known.")
    elif selected == PERSIAN_DARI:
        warnings.append(
            "Auto could not distinguish Persian from Dari. Select either manually."
        )
    elif selected == "prs":
        warnings.append("Dari is experimental. Review the summary before using it.")

    if mode == "extractive":
        return _extractive_result(text, length, selected, warnings, perf_counter())
    if mode == "guarded":
        return _summarize_guarded(text, length, selected, warnings)

    tokenizer, model, torch = load_model()
    encoded = tokenizer(
        text, add_special_tokens=True, truncation=False, return_tensors="pt",
    )
    input_tokens = encoded["input_ids"].shape[-1]
    if input_tokens > MAX_INPUT_TOKENS:
        raise ValueError(
            f"Input has {input_tokens} tokens. "
            f"Shorten it to {MAX_INPUT_TOKENS} or fewer."
        )

    start = perf_counter()
    try:
        with torch.inference_mode():
            generated = model.generate(
                **encoded, max_new_tokens=TOKEN_BUDGETS[length], do_sample=False,
                num_beams=4, no_repeat_ngram_size=2,
            )[0]
        elapsed = perf_counter() - start
        summary = validate_text(tokenizer.decode(
            generated, skip_special_tokens=True, clean_up_tokenization_spaces=False,
        ))
    except (RuntimeError, ValueError) as error:
        raise InferenceError(
            "The model failed to generate a usable summary. "
            "Try again or use extractive mode."
        ) from error

    output_tokens = len(
        tokenizer.encode(summary, add_special_tokens=False, truncation=False)
    )
    source_scripts = _script_profile(text)
    output_scripts = _script_profile(summary)
    output_language = detect_language(summary)
    warnings.append("Check the summary against the source for unsupported details.")
    if source_scripts and output_scripts and source_scripts.isdisjoint(output_scripts):
        warnings.append(
            "The summary uses a different script. Review it or use extractive mode."
        )
    elif selected is None or selected != output_language:
        warnings.append("The summary language is uncertain. Review the result.")
    return Summary(
        summary, mode, selected, input_tokens, output_tokens, elapsed, tuple(warnings),
    )
