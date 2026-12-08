# Pashto release follow-up

See [claim wording and the release gate](status-and-release-gate.md) for release criteria.

- **Note guard with unknown language.** The note can fire when the language is `None` and the source supports the same clause join. Validate this on fresh short or mixed-script passages, including controls where the note must stay off.
- **Source-match letter folding.** The note guard folds ي/ی and ك/ک only when comparing source and candidate. Verify spelling variants and mixed-script cases with native samples. Preserve the original text for display and literal checks.
- **Friday and weekday native review.** Ask native reviewers to confirm اتوار، درې شنبه، څلورشنبه and the name heads جان، شاه، محمد. Record register, meaning, spelling and context. Use the existing [Friday fixtures](../tests/test_pashto_friday_patch.py) and keep the keyword audit separate from blind scoring.
- **Known false rejections.** A Kandahar Pashto reviewer marked T05-moved and both C03 forms faithful. Keep fallback and retain the known-failure fixtures. Review them when a verifier change improves the held-out results.
- **Release intake.** Obtain fresh author-written passages and author keys from independent native writers, including Southern and Kabul Pashto. Freeze the eligible corpus before the run, keep it out of tuning, and have independent native readers score the outputs blind. Track representative and diagnostic passages separately. [Independent evaluation protocol](independent-validation.md)
