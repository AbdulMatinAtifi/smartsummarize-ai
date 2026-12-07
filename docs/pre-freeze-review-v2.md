# Second pre-freeze review

The candidate restores decimal-digit matching next to letters and Han
characters. Regression tests with a permissive verifier reject Chinese
`3点` to `5点`, `10am` to `11am`, `5km` to `9km`, and Persian
`۳مسافر` to `۹مسافر`. A fifth test covers Chinese people counts. The
existing time and date collision checks still reject using a temporal
value as a quantity.

The literal gate now checks explicit English month names and common named
Urdu and Chinese weekdays. Chinese weekday aliases such as 周一 and 星期一
compare equally. A temporal month can appear in lowercase when introduced
by a recognized temporal phrase. English “so far” no longer triggers the
causal-marker rule by itself.

## Known limits

The verifier still carries the semantic burden for ordinals, spelled
numbers above twelve, compressed negation changes, “without,” and Urdu and
Chinese negation. Unit and meridiem changes with the same digit are also
outside the digit comparator. Keyword and pattern checks are incomplete.

The deterministic gate can still reject a supported paraphrase such as
“A bus” to “one bus,” hour ranges shortened from “10:00 to 12:00” to
“10 to 12,” and ISO dates rewritten as “December 7.” Those cases need
coverage in the independent corpus and do not establish a fallback rate.

## Reproducibility and release

Git records text with LF line endings and the gate manifest hashes
LF-normalized content. Paired results contain the recorded commit, gate
hash, supplied model-file hash, corpus hash, and declared server flags.
The runner validates the contents before inference. Operator confirmation
is still needed that the running server loaded the named model file.

The library defaults to Extractive. Research mT5 requires an explicit
backend choice, and the UI also requires its research opt-in. The project
package declares its MIT license.

The 26 stored candidates are regression material. No fresh corpus was run
and no independent language rating was performed. Wait for the independent
zip rerun before tagging the evaluation freeze.
