# Independent Manual and Auto validation handoff

The project owner chose to wait for an independently authored corpus. Existing
pilots and the review probes are regression material. They cannot supply new
release evidence for these changes.

## Prepare and freeze

1. Commission two or more independent human authors per language. Target
   100 eligible representative passages each for Pashto, Dari, and Persian
   (85 is the planning floor at 30% fallback). Use the other four languages
   for diagnostic evidence in this round. Keep representative and diagnostic
   assignments and main-point references in a separate ID-keyed answer file.
2. Before freezing, have a pair of native keyword auditors per relevant
   language review the gate wording, weekday aliases, and ambiguity examples.
   Do not give them the independent evaluation corpus. Use different people
   for summary scoring and adjudication. Resolve proposed fixes and rerun
   regressions before assigning the final gate hash.
3. Check the submission and private answer key before starting the server.
   The intake command reports declared authors and submitted counts. Compare
   those against the targets, then verify actual eligible counts after token
   preflight. Confirm authorship, language, and permission with the contributors.

   ```powershell
   python -m scripts.validate_corpus_intake --corpus submitted.json --answer-key answer-key.json
   ```

   Start the pinned server and run token-only preflight. Preserve the submission,
   eligible corpus, excluded IDs, and reasons. Hash the eligible corpus in
   the freeze manifest. Preserve author independence by replacing exclusions
   before freezing if needed to meet the sampling plan.

   ```powershell
   python -m scripts.preflight_corpus --corpus submitted.json --eligible independent.json --report token-audit.json
   ```

4. Freeze the eligible corpus, model, code, release targets, and intended
   language claims before generation. Pair Manual and Auto on the same sources.
   Manual uses the supplied language and Auto receives only the source text.
5. After generation, send each summary scorer only their randomized language
   CSV and scoring instructions. Use two independent native scorers and appoint
   a third native reader per language to adjudicate. Keep gate lists, conditions,
   and the coordinator key out of scoring. Text may reveal a verbatim fallback.

## Measure and decide

Report each language and mode separately. Also show pooled totals as a
descriptive summary. Count unsupported facts in **displayed abstractive**
outputs separately from the factuality and coverage of extractive fallbacks.
Count supported drafts rejected by the gate, unsupported drafts displayed,
incomplete generations, fallback rate, and main point captured on all
attempts. Record factuality and severity separately. Count unresolved factual uncertainty
as unsupported and potentially material until adjudicated. Report pre-adjudication
exact agreement with denominators for factuality, severity (where either scorer
flagged an issue), main point, and language fidelity per language. Record the
third native reader’s adjudication separately.

For each language and mode being claimed, the provisional targets remain zero
observed material factual errors, at most 30% fallback, and at least 80%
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
and scoring instructions with reviewers. Keep the coordinator key private. The
export uses random UUIDs, shuffled rows, one row per identical source/display
pair per language, and UTF-8 with BOM. Use the supplied main-point reference
only to judge coverage. The private key maps each judgment back to every
underlying attempt.

```powershell
python -m scripts.prepare_native_review --results validation-results.jsonl --corpus independent.json --destination native-review --answer-key answer-key.json
```

See the [release tiers and freeze policy](validation-freeze-policy.md).
