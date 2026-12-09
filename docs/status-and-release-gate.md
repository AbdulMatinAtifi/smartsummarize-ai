# Status and release gate

Last updated: 2026-12-09 · Development checkpoint: `bb867b09f12806085265f09db7bc63165eea4f8a`
(`development-tested` commit). Persian smoke fixture: `e29c1e7`.

## Claim wording

Guarded mode ("Experimental Qwen · source-checked") is **development-tested**.
No language has passed independent release validation. Extractive mode returns
source text. A Guarded result may be called validated only for a language variety
and mode that pass the release gate.

## Status by language

| Language | Detector on smoke sample | Rules audited | Verifier probed | Native review | Release status |
|---|---|---|---|---|---|
| English | en | No independent audit | Smoke only | None | Provisional |
| Pashto | ps | Development audit of weekdays, cause, timing and when/if | Extensive constructed probes | One Kandahar packet, five development rows. Earlier AI assessments excluded. | Provisional |
| Persian | fa-prs | Initial weekday, cause and timing checks | Smoke and [initial constructed pairs](persian-dari-development-probes.md) | One Tehran [development questionnaire](persian-dari-native-questionnaires.md) | Provisional |
| Dari | fa-prs | Initial weekday, cause and timing checks | Smoke and [initial constructed pairs](persian-dari-development-probes.md) | One Kabul [development questionnaire](persian-dari-native-questionnaires.md) | Provisional |
| Arabic | ar | No independent audit | Smoke only | None | Provisional |
| Urdu | ur | No independent audit | Smoke only | None | Provisional |
| Chinese | zh | No independent audit | Smoke only | None | Provisional |

The [smoke fixture](../tests/fixtures/multilingual_app_smoke.json) freezes one
source per language across Manual and Auto, including Guarded fallback with
Qwen unconfigured. It measures repeatability on those samples.

## Known issues

### Pashto

- T05 and C03 are confirmed false rejections on the reviewed development cases.
  Keep fallback and retain the known-failure fixtures.
- Day names «اتوار», «درې شنبه», «څلورشنبه» and name heads «جان / شاه / محمد»
  await native confirmation.
- The note guard accepts a `None` language when the source-frame check passes.
  Broader native validation is pending. Source matching already folds ي/ی and
  ك/ک in that comparison only, and also needs broader native validation.
- Many faithful timing probes become identical in the verifier payload after
  normalization. Count those separately when judging paraphrase handling.

### All languages

- The detector can return `fa-prs` on ambiguous Persian and Dari text.
  Choose Persian or Dari manually in this preview.
  The Tehran and Kabul reviewers agree on «باشندگان» as a candidate Dari cue and disagree on «تخم» and
  «دربارۀ». Keep all three out of single-word variety decisions.
- The production Qwen reviewer runs with thinking off and returns no explanation
  field. Out-of-range evidence IDs are counted for diagnostics and do not change
  rejection policy.
- In the Chinese smoke case, the summary changed an action into an option.
  Native review is pending. Both questionnaire reviewers found «در مورد»
  meaning-preserving in the Dari smoke example. The shift from «باشندگان»
  to «ساکنان» still needs an in-context review.

## Release gate (per language variety and mode)

1. Start with at least 20 fresh passages written by native authors across news,
   explanatory prose, opinion, and dialogue. At least one-third of the initial
   intake should exercise tricky cause, timing, weekday, or naming constructions.
   Keep representative and diagnostic material separate for scoring.
2. Authors write the keys before generation using the intake schema. Include the
   main point, supporting lines, relevant cause, timing and weekday facts, and
   any traps or genuine ambiguities.
3. A second native reviewer audits original keys without verifier verdicts or
   outputs. Record disagreements as reported. AI-assessed keys do not count.
   Independent blind summary scoring and adjudication are separate stages.
4. Before generation, record the commit and tag, gate, model, and corpus hashes,
   runtime settings, and exclusions. Keep frozen release passages out of tuning.
5. Report false rejections and false acceptances separately by variety and mode.
   Pair faithful controls with reversals and use counts until the sample supports
   rates. Apply the [existing release thresholds](validation-freeze-policy.md).
   The first 20 passages are an intake milestone. A claim below 5% requires at
   least 59 independent representative displayed Qwen summaries per mode with
   zero observed material errors.
6. Cover more than one register where applicable. Pashto intake should include
   Southern/Kandahar and Kabul Pashto as well as Eastern Pashto.
7. Fix or explicitly accept the relevant known issues in writing before changing
   a variety's release tier.

## Process rules

- Constructed examples are development diagnostics.
- Keep frozen release passages out of rule and prompt tuning.
- Record a reviewer identity or private ID, variety, and region for each packet.
  Keep verifier verdicts out of native review materials. Keep the pre-freeze
  keyword audit separate from blind scoring of summaries.

[Pashto follow-up](pashto-open-items.md) ·
[Independent evaluation protocol](independent-validation.md)
