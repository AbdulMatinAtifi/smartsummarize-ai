# Blind factuality pilot protocol

The corpus contains 15 original passages in English, Persian, Pashto, Dari,
Chinese, Arabic, and Urdu. Pashto and Dari each have three items. The source
text goes to the app. The main-point reference and trap notes stay outside the
generation and verification prompts.

Run **Experimental Qwen · source-checked**, with manual source-language
selection and the Short preset. Use the pinned Qwen3.5 4B Q4 checkpoint and
llama.cpp configuration in [the factuality gate setup](factuality-gate.md).
Collect one run per passage. Preserve both the candidate and the text shown
by the app. Freeze this protocol and corpus before generating any output.

## Agreed pilot targets

| Measure | Denominator | Target on 15 passages |
| --- | --- | --- |
| Displayed output with any unsupported or contradicted material factual claim | All displayed outputs | 0 cases |
| Extractive fallback | All attempted passages | At most 30%, or 4 cases |
| Displayed output that captures the main point | All attempted passages | At least 80%, or 12 cases |

Measure accepted abstractive main-point coverage separately among accepted
abstractive results. Count an unavailable or incomplete candidate as a
generation failure. If the app displays an extractive fallback, include
it in the fallback rate. Score unsupported claims that reached the reader
separately from supported candidates the gate rejected. Count such a false
rejection only when the reviewer can assess a complete candidate.

## Review rules

- **Factuality.** Compare each material claim against the source. Score the
  output as supported, unsupported, or uncertain. A changed actor,
  negation, condition, time, amount, or cause is a material error. An
  uncertain output needs adjudication before a release decision.
- **Main point.** Compare with the reference. Credit a faithful paraphrase
  that communicates the event or decision and the condition, actor, date,
  amount, or location necessary to distinguish it. Score omissions
  independently of factual errors.
- **Language.** Review whether the result uses the intended source language.
  Record uncertainty separately, especially when Persian and Dari wording
  overlaps.
- **Independence.** The authored references and preliminary review are for
  this engineering pilot. Independent native-speaker review, especially for
  Pashto and Dari, and a broader test set are part of release validation.
  Passing this pilot alone leaves those release requirements open.

The script records the first result. Keep all attempted cases, including
fallbacks and errors. The source-checked model version and corpus content
must be identified in the findings.
