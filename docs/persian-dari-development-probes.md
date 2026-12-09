# Persian and Dari development probes

2026-12-09. Constructed examples for development, excluded from release scoring.

| Language | Faithful rewrites passed | Changed claims blocked | Routing |
|---|---:|---:|---|
| Persian | 3/3 | 3/3 | Same outcomes with Manual and the Persian / Dari label |
| Dari | 3/3 | 3/3 | Same outcomes with Manual and the Persian / Dari label |

Each group covered a weekday, a cause, and event order. Both changed weekdays stopped at the literal gate. Qwen rejected both order reversals and the Persian cause reversal. The Dari cause reversal stopped at the event-verb check, so that row does not isolate Qwen's cause-direction judgment.

The literal matcher recognizes Friday in a weekday frame. It also reads the name «جمعه خان» as a weekday in these two languages. The standalone cause matcher recognizes comparative «چون» in «او چون شیر جنگید» as a causal marker, while «همچون» did not match. Persian and Dari timing rewrites and reversals both reach the verifier on the tested examples.

The Dari library sample contains «تخم», «باشندگان» and «دربارۀ». Both library samples still return the shared Auto label. «تخم» in «تخم پرندگان» is an example of why the word alone is not a variety label. Record their variety judgments separately. The [native questionnaires](persian-dari-native-questionnaires.md) support «باشندگان» as a candidate but record disagreement on «تخم» and «دربارۀ».

[Release status and validation gate](status-and-release-gate.md)
