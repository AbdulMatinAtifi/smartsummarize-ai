# Blind factuality pilot results

**Decision: hold v1.0.0.** The displayed results contained zero unsupported
material claims in the preliminary review. The pilot exceeded the agreed
fallback limit and fell short of the main-point coverage target.

| Measure | Result | Agreed target | Outcome |
| --- | ---: | ---: | --- |
| Displayed outputs with unsupported material claims | 0/15 | 0 | Met in this pilot |
| Extractive fallback | 7/15 (46.7%) | ≤30% | Missed |
| Displayed output captured the main point | 8/15 (53.3%) | ≥80% | Missed |

All eight displayed abstractive summaries captured the main point.
All seven extractive fallbacks omitted it. Of the 12 complete candidates,
11 were assessed as supported and one contained an unsupported cause.
The gate rejected three of the 11 supported candidates and the one unsupported
candidate. The other three fallbacks had no complete generated candidate,
all on Pashto cases.

| Language | Passages | Fallbacks | Main point captured | Unsupported displayed |
| --- | ---: | ---: | ---: | ---: |
| English | 2 | 1 | 1 | 0 |
| Persian | 2 | 0 | 2 | 0 |
| Pashto | 3 | 3 | 0 | 0 |
| Dari | 3 | 2 | 1 | 0 |
| Chinese | 2 | 0 | 2 | 0 |
| Arabic | 1 | 0 | 1 | 0 |
| Urdu | 2 | 1 | 1 | 0 |

The rejected Urdu candidate attributed the harbor closure to fog. The source
specified a safety inspection. A supported English relocation summary and two
supported Dari candidates also triggered fallbacks. The fallback ranker then
selected a true background sentence in each case. This run points to
candidate completion in Pashto, false rejections in the source gate, and
main-point selection in the fallback as separate quality issues.

The corpus and agreed rubric were committed before generation at
`4232dda`. Every case ran once through the production guarded-summary path,
using the pinned 4B Qwen checkpoint and llama.cpp b13046 on the local CPU.
The model received the source text with the manual language setting. The
reviewer references and trap notes stayed outside both model calls.

These are preliminary assistant judgments on a small synthetic test. The zero
observed errors do not establish a population error rate. Independent human
review, especially for Pashto and Dari, and new passages for the next
measurement remain necessary.

[Protocol](blind-factuality-protocol.md) ·
[Raw candidates, app outputs, and review notes](blind-factuality-results.json)

Reproduce a run with the [local server setup](factuality-gate.md):

```powershell
python -m scripts.evaluate_blind_factuality --corpus examples/blind_factuality_passages.json --freeze-manifest freeze.json --model-file model.gguf
```
