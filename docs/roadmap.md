# SmartSummarize roadmap

## v1.0 local research preview

The package version is `1.0.0`.

- Extractive is the default in the Python API and Streamlit app.
- Qwen Guarded and mT5 are experimental research options. Qwen can fall back
  to extractive output when its local server is unavailable.
- Auto asks the user to choose Persian or Dari when detection returns `fa`,
  `prs`, or `fa-prs`. Persian and Dari detection has not been validated.
- Experimental mT5 treats the shared Persian / Dari output label as compatible
  with either manual selection. Unknown languages and mismatches still warn.
- The preview includes the offline checks, development smoke fixtures, and
  the [release validation requirements](status-and-release-gate.md).

Windows release checks with Python 3.12 passed with 616 tests passing and
77 skipped. Ruff passed.

## v1.1 plans

- Re-run the existing Iranian Persian and Dari reviewer checks. Recruit one new
  native Iranian Persian reviewer and one new native Dari reviewer.
- Add a detector cue only after at least two independent reviewers of the same
  variety agree on its meaning and usage. Keep the
  [Part 4 disagreements](persian-dari-native-questionnaires.md#part-4-variety-disagreements)
  tied to the original questionnaires.

### Before the evaluation freeze

1. **Resolve the open weekday questions.** Ask native keyword auditors to
   confirm the varieties and contexts where «اتوار», Pashto «څلورشنبه», and
   «درې شنبه» name weekdays. Record the evidence and any unresolved variants.
   [Pashto weekday review](final-weekday-review.md)
2. **Decide Pashto Auto behavior.** Compare Auto with manual Pashto on
   detection, abstentions, and fallback. Record when Auto should proceed or
   ask for a manual selection, and how abstentions will count, before
   freezing the evaluation.
3. **Fix the scorer export.** Update
   [`prepare_native_review.py`](../scripts/prepare_native_review.py) so native
   scorers receive each raw Qwen draft available in the evaluation results,
   including rejected drafts, alongside the displayed summaries. Deduplicate
   identical source and summary pairs. Keep draft versus displayed status,
   Manual versus Auto, fallback status, and gate verdicts in the private
   coordinator key. Use the blinded scores to distinguish faithful drafts
   rejected by the gate from weak drafts correctly sent to fallback. Add a
   regression case that exports a rejected draft and its displayed fallback
   as separate review rows.

### Run the independent corpus plan

- Recruit at least two independent human authors per language. Collect
  author-written answer keys and include Southern and Kabul Pashto. Keep the
  native keyword auditors separate from the blinded native summary scorers.
- Freeze the eligible corpus and evaluation configuration before generation.
  Collect at least 59 independent, representative displayed Qwen summaries
  per language and mode covered by a claim. Plan enough source passages to
  allow for fallbacks, and score Manual and Auto separately. Keep rejected
  drafts and displayed extractive fallbacks out of the 59-summary count.
- Report displayed Qwen factuality, fallback rate, and main-point coverage
  alongside draft quality and faithful rejections. Apply the release
  thresholds before promoting a language and mode.
  [Corpus and scoring plan](independent-validation.md) ·
  [Freeze policy](validation-freeze-policy.md)

### Regression checks

- Retain the T05 and C03 known-failure fixtures and verify faithful controls
  alongside reversal controls when assessing future verifier changes.

[Pashto open items](pashto-open-items.md) · [Independent evaluation](independent-validation.md)
