# Deterministic-layer review

The [recovery report](recovery-factuality-report.md) had two displayed Qwen
summaries and five displayed extractive fallbacks on the seven fresh passages.
The 7/7 main-point score and zero observed displayed errors describe the
combined path. The fresh set missed the fallback target. The stored replay
checked wording regressions. Of the three blocked drafts, two had already
been blocked by semantic review. The Pashto timing draft was the newly blocked case.

The literal layer now normalizes Unicode decimal digits, grouping separators,
ISO dates, whole-hour times, and a small English number-word vocabulary. It
supports reducing a source date to its year or a source whole-hour time to
its hour in explicit English temporal contexts. Quantities cannot borrow these
values. Other shorthand still goes through conservative literal checks. The semantic reviewer still has to check the resulting time meaning.
English weekday, near-identical-clause polarity, and simple named-amount checks
catch the reported counterexamples. Expanded causal cues catch the documented
examples in English, Chinese, Persian, Pashto and Urdu. These remain
heuristic checks. They do not establish entailment and may miss complex claims
or reject supported wording.

Manual selection gives an expected language. Auto uses separate language
signals for the factuality check and still runs narrow script-compatible
literal rules when there is no language guess. Shared-script and short-text
ambiguity remains, including overlapping Persian and Dari vocabulary. Clear
contrasting lexical cues can flag a likely shift. The heuristic can abstain.
The model remains responsible for a semantic judgment in either mode.

Short Extractive remains a separate release-quality issue. The earlier
challenge results warrant a fresh independent check before any improvement
claim. See the [handoff protocol](independent-validation.md) and
[component licenses](licenses.md).

The cached Qwen CPU replay rejected the six known errors and accepted the seven
existing controls. The replay used stored cases and leaves the independent
Manual/Auto validation open.
