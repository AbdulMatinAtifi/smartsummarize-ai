# Independent Manual and Auto validation handoff

The project owner chose to wait for an independently authored corpus. Existing
pilots and the review probes are regression material. They cannot supply new
release evidence for these changes.

## Prepare and freeze

1. Ask authors who have not seen the guard, its probes, or previous outputs to
   provide representative passages in each language being considered for
   release. Use JSON with unique `id`, `language`, and `source` fields.
   Retain main-point references and reviewer notes in a separate file keyed by
   ID. Paraphrase traps and rare events can be a diagnostic set alongside the
   representative sample.
2. Freeze the source manifest, model, code, release targets, and intended
   language claims before the first run. Use the same passage in paired
   **Manual** and **Auto** runs. The supplied language is used by Manual. Auto
   receives only the source text and uses the app's normal language path.
3. Have native reviewers adjudicate Pashto and Dari, especially meaning,
   language drift, qualifications, and critical actor, amount, or time changes.
   Compare each displayed summary with its source and separately review the
   raw candidate when one was returned. Hide the gate decision and condition
   during initial quality scoring where practical.

## Measure and decide

Report each language and mode separately. Also show pooled totals as a
descriptive summary. Count unsupported facts in **displayed abstractive**
outputs separately from the factuality and coverage of extractive fallbacks.
Count supported drafts rejected by the gate, unsupported drafts displayed,
incomplete generations, fallback rate, and main point captured on all
attempts. Uncertain language or material facts require adjudication.

For each language and mode being claimed, the provisional targets remain zero
observed displayed factual errors, at most 30% fallback, and at least 80%
main-point coverage. A missed target or unadjudicated material claim keeps that
language and mode experimental. Do not tune on the same passages and count
them again as independent evidence. If a fix is made, freeze a new evaluation
with fresh material.

For a one-sided 95% exact binomial upper bound with zero errors, the bound is
`1 - 0.05 ** (1 / n)`, where `n` is the number of independent, representative
**displayed abstractive** summaries. Zero in 15 gives an upper bound of about
18.1%. At least 59 zero-error outputs per language and mode are needed to put
that bound below 5% under the binomial assumptions. Run enough passages to
allow for fallbacks. Paired Manual and Auto outputs are not two independent
observations for a pooled claim. These bounds are per language and mode,
without a multiple-comparison adjustment.

## Run

With the pinned local server running and the agreed manifest frozen:

Before generation, the coordinator creates a UTF-8 JSON freeze manifest with
`commit`, `gate_sha256`, `model_sha256`, `corpus_sha256`, and
`server_flags`. Record the exact llama.cpp flags as an array of strings,
including the loopback bind, model alias, context size and reasoning setting.
Confirm that the running server loaded the same GGUF file supplied to the
runner. The runner verifies the supplied file digest and records the
operator-declared flags. It cannot inspect the separate server process's
launch command.

```powershell
python -m scripts.evaluate_blind_factuality --corpus independent.json --language-mode both --freeze-manifest freeze.json --model-file 'C:\path\model.gguf' --output validation-results.jsonl
```

Each result row includes the verified gate, corpus and model hashes, commit,
and declared server flags. A Git checkout must be at the manifest's commit.
For an extracted archive, verify its commit and archive hash separately.
The gate fingerprint normalizes CRLF to LF so checkout line endings do not
change the hash. A source change still changes the hash.

The runner writes one JSON object per attempt containing the language mode,
reference language, selected language, draft where available, displayed
text, and fallback status. It does not score results. Keep independently
reviewed judgments separately, keyed by passage ID and evaluation mode.

Prepare randomized reviewer CSVs after generation. Share only the language CSV
with reviewers. Keep the coordinator key private.

```powershell
python -m scripts.prepare_native_review --results validation-results.jsonl --corpus independent.json --destination native-review
```

See the [release tiers and freeze policy](validation-freeze-policy.md).
