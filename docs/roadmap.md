# SmartSummarize roadmap

## v1.0 local research preview

The package and Git tag use `0.1.0` and `v0.1.0`, respectively.

- Extractive is the default in the Python API and Streamlit app.
- Qwen Guarded and mT5 are experimental research options. Qwen can fall back
  to extractive output when its local server is unavailable.
- The app offers manual Persian and Dari selection. Use it for both varieties
  while Auto detection remains provisional.
- The preview includes the offline checks, development smoke fixtures, and
  the [release validation requirements](status-and-release-gate.md).

Windows release checks with Python 3.12: 594 tests passed, 76 skipped.
Ruff passed.

## v1.1 plans

- Require manual selection for Persian and Dari. Preserve the other Auto routes.
- Re-run the existing Iranian Persian and Dari reviewer checks. Recruit one new
  native Iranian Persian reviewer and one new native Dari reviewer.
- Add a detector cue only after at least two independent reviewers of the same
  variety agree on its meaning and usage. Keep the
  [Part 4 disagreements](persian-dari-native-questionnaires.md#part-4-variety-disagreements)
  tied to the original questionnaires.
- Collect independent Pashto passages and author keys, including Southern and
  Kabul Pashto. Freeze the set before evaluation and arrange blind native
  scoring. Track faithful rejections and changed claims separately.
- Retain the T05 and C03 known-failure fixtures and verify faithful controls
  alongside reversal controls when assessing future verifier changes.

[Pashto open items](pashto-open-items.md) · [Independent evaluation](independent-validation.md)
