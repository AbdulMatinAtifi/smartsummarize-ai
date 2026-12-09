# Validated release claims and evaluation freeze

Validation not executed; v1.0.0 makes no verified-abstractive claim.

The owner chose per-language verified and experimental tiers before
independent evaluation. Extractive mode remains available and has its own
main-point coverage metric. Qwen is experimental for every language today.
A future release can claim verified abstractive summarization only for
language-and-mode pairs that qualify. For example, Manual can qualify for a
language while Auto remains experimental.
The verified-abstractive requirement applies before claiming validation for a
future release. See the [current release status](status-and-release-gate.md).

For each language and mode, the agreed provisional thresholds are zero
observed material errors in displayed outputs, at most 30% fallback,
and at least 80% main-point coverage across all attempts. Report displayed
Qwen and fallback factuality and main-point coverage separately. A per-language and
mode claim below 5% additionally needs at least 59 independent representative
displayed Qwen summaries with zero errors for a one-sided 95% exact binomial
upper bound. Report the denominator and the scope of the claim. Diagnostic
challenge passages supplement representative material. Independent language
review and adjudication are required before a tier changes.

Before measurement, record the confirmed Git commit and evaluation tag, gate
bundle SHA-256, model file SHA-256, llama.cpp revision and settings, corpus
SHA-256, and review instructions. Keep the token-preflight exclusion log with the
freeze record. The review-candidate tag is an immutable
snapshot for checking the zip. The evaluation freeze follows pre-freeze native keyword and weekday review,
resolution of its findings, and the final probe rerun. The audit team is
separate from the native summary scorers and adjudicators. Keyword findings
received after the freeze go into the next round. Any changes to the gate, prompts, model, runtime settings, or
fallback rules require a new freeze and fresh independent passages.

If a threshold is missed or a material claim is unresolved, keep the affected
pair experimental. Diagnose and fix against those cases as regressions.
Evaluate again using a new independently authored set. Preserve the previous
results and avoid reusing them as independent evidence. No generation or
tier promotion occurs without the independent corpus and reviewer process.

[Paired evaluation and review setup](independent-validation.md) ·
[Known limits and second pre-freeze audit](pre-freeze-review-v2.md)
