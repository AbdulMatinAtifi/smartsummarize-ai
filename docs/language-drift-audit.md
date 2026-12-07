# Drift coverage audit

The positive controls in `scripts/verify_candidate_probes.py` exercise the
following signals. They demonstrate what the current code recognizes on
specific examples.

| Signal | Language coverage |
| --- | --- |
| Distinctive lexical cues | English, French, Spanish, Turkish, Persian, Dari, Urdu, Pashto, Arabic |
| Distinctive script cues | Chinese, Japanese, Korean |
| No dedicated language signal | Russian, Hindi |
| Additional Persian/Dari variety check | Contrasting clusters of three or more variety-specific words |

Auto compares language signals inferred from source and candidate. Manual uses
the requested language as the expectation. Both can abstain on ambiguous,
mixed-script or very short inputs. The guarded summary path additionally checks
for disjoint scripts. Shared script alone does not establish language identity.

Permissive-verifier regression tests assert rejection for English-to-French,
Pashto-to-Persian, and Dari-to-Urdu in both Manual and Auto. A separate test
asserts rejection for strongly contrasting Dari and Persian variety cues.
Positive cue tests are broader than those tested rejection directions. None
are language-accuracy benchmarks.

The collision probes assert that a time at 10:00 cannot supply a count of 10,
and 2026-12-07 cannot supply counts of 2026 or 7. An explicitly temporal
English reduction such as "opens at 10" can still match 10:00. It cannot
borrow 10 from 10:00:30. Ambiguous and multilingual shorthand may still fall
back. Each blocked probe uses a stub that would accept the output.
