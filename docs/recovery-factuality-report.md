# Pashto completion and guarded-fallback recovery

The seven replay cases came from the previous pilot's fallbacks. A separate set
of seven new passages was frozen before the local CPU run. The run used
`3c14fce`, the pinned Qwen checkpoint, the Short preset, and manual language
selection. The [protocol](recovery-factuality-protocol.md) and
[per-case outputs](recovery-factuality-results.json) record the setup and review.

| Set | Complete Qwen candidates | Fallbacks | Main point displayed | Observed factual errors displayed |
| --- | ---: | ---: | ---: | ---: |
| Prior fallback cases, replayed | 7/7 | 5/7 | 7/7 | 1/7 |
| Fresh passages | 7/7 | 5/7 | 7/7 | 0/7 |

The localized Pashto prompt and higher generation allowance produced complete
candidates for all six Pashto attempts, including the three former incomplete
cases. The two-sentence fallback recovered the main point in every fallback
reviewed here. The fresh set met the factuality and main-point targets in
preliminary review, but missed the fallback target of at most two cases.

The frozen gate accepted one replay candidate that placed a Pashto water
announcement after an unrelated meeting. A follow-up rule rejected the exact
saved candidate and returned a verbatim fallback that preserved the water
announcement. The rule checks the observed Pashto timing marker against the
source and cited evidence.

The fresh run identified four supported candidates that triggered fallback.
The follow-up recognizes specific English and Urdu causal connectives and
limited Dari reporting and transfer paraphrases. Source evidence is still
required, and the semantic check can still reject any candidate.

These are small synthetic sets with preliminary assistant review. A replay of
stored candidates is a regression check. The updated gate still needs a new
independent run and native-speaker review before release.

## Follow-up verifier replay

The updated app accepted **4/4** supported stored candidates and
blocked **3/3** stored unsupported candidates in a second local CPU run.
Generation was bypassed to hold the candidate text constant.
[Follow-up decisions and displayed text](recovery-factuality-rule-replay.json)
