# Multilingual release pilot

**Release decision: hold v1.0.0.** The checkpoint generated a summary for every
passage, and every abstractive summary introduced an unsupported location.
Extractive output avoided invented locations by quoting the source, though it
sometimes kept a secondary detail and omitted the main point.

## Method

The pilot used 11 original, synthetic passages and a project-authored reference
for each. English, Persian, Pashto, and experimental Dari each have two passages.
Chinese, Arabic, and Urdu each have one. The passages cover two deliberately
parallel scenarios, so treat them as functionality and error probes. The
references and qualitative review have no independent native-speaker validation.
[Evaluation corpus](../examples/evaluation_passages.json)

The runner compares Short abstractive and extractive output with an explicit
language selection. It records Auto separately. Character reduction uses
`100 × (1 − summary characters / source characters)` with Unicode code points.
ROUGE-1 uses clipped unigram overlap and ROUGE-L uses sequence-level longest
common subsequence. Both report F1. Tokenization uses Han characters for Chinese
and Unicode words elsewhere. It normalizes case, Arabic yeh and kaf variants,
and ignores combining marks and join controls for scoring. These scores measure
reference overlap. [ROUGE paper](https://aclanthology.org/W04-1013/)

The run used Python 3.12.16, PyTorch 2.8.0 CPU, Windows 11, and an AMD Ryzen 7
5800H. It used the pinned mT5 XL-Sum revision with Hugging Face offline mode
enabled and the checkpoint already cached. Load time and per-passage generation
time are recorded separately. [Pinned model](https://huggingface.co/csebuetnlp/mT5_multilingual_XLSum/tree/2437a524effdbadc327ced84595508f1e32025b3)

## Reproduce

Install the inference dependencies from `requirements-model.txt` and run from
the repository root. The checkpoint must be cached before enabling offline mode.

```powershell
$env:HF_HUB_OFFLINE = '1'
python -m scripts.evaluate
```

[Per-passage summaries and metrics](evaluation-results.json)

## Results

Cached model loading took 15.99 seconds. The table shows means for each
language and mode, with generation time separate from loading. Every extractive
output was a shorter, verbatim source sentence after the Urdu fix.

| Language | Passages | Mode | Character reduction | ROUGE-1 | ROUGE-L | Generation |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| English | 2 | abstractive | 73.1% | 0.194 | 0.157 | 5.50 s |
| English | 2 | extractive | 83.9% | 0.438 | 0.400 | 0.2 ms |
| Persian | 2 | abstractive | 65.8% | 0.155 | 0.126 | 5.96 s |
| Persian | 2 | extractive | 73.0% | 0.164 | 0.130 | 0.2 ms |
| Pashto | 2 | abstractive | 71.3% | 0.341 | 0.341 | 5.83 s |
| Pashto | 2 | extractive | 82.5% | 0.333 | 0.250 | 0.2 ms |
| Dari (experimental) | 2 | abstractive | 64.2% | 0.175 | 0.147 | 6.03 s |
| Dari (experimental) | 2 | extractive | 74.4% | 0.085 | 0.085 | 0.2 ms |
| Chinese | 1 | abstractive | 71.9% | 0.385 | 0.346 | 5.39 s |
| Chinese | 1 | extractive | 67.7% | 0.517 | 0.379 | 0.1 ms |
| Arabic | 1 | abstractive | 73.9% | 0.381 | 0.381 | 6.20 s |
| Arabic | 1 | extractive | 72.1% | 0.545 | 0.545 | 0.2 ms |
| Urdu | 1 | abstractive | 69.3% | 0.323 | 0.323 | 5.89 s |
| Urdu | 1 | extractive | 75.5% | 0.643 | 0.643 | 0.2 ms |

## Qualitative review

| Sample | Abstractive output review |
| --- | --- |
| English repair desk | Invented Lincolnshire and changed a repair service into a request for residents to leave desks. |
| English bus stop | Invented Bristol and reported a closure where the passage described a move. |
| Persian repair desk | Invented northern England and ended mid-sentence. |
| Persian bus stop | Invented central Tehran and omitted the three-week duration and unchanged schedule. |
| Pashto repair desk | Conveyed the repair desk opening but invented a location in Khyber Pakhtunkhwa. |
| Pashto bus stop | Invented Washington and ended mid-sentence. |
| Dari repair desk | Invented northern England and an attendance figure, then ended mid-sentence. |
| Dari bus stop | Retained the temporary move and duration, added northern Afghanistan, and ended mid-sentence. |
| Chinese repair desk | Retained the repair desk opening and added Hainan and an exact date. |
| Arabic repair desk | Retained the repair service and added New York City. |
| Urdu repair desk | Added an incorrect geographic attribution and an unsupported crowd size. |

The outputs use the expected scripts and generally retain the source language.
The two Dari outputs use shared Persian/Dari wording and are incomplete, so the
pilot leaves Dari variety confirmation uncertain. Auto suggested the intended
language on both English samples, both Pashto samples, and the Chinese sample.
It abstained on both Persian samples, both Dari samples, Arabic, and Urdu.
Manual language selection was used for all generation runs.

The first extractive pass returned the entire Urdu passage due to the Urdu
full stop. The sentence splitter now handles that punctuation, and a regression
test covers it. The reported measurements use the corrected splitter.

## Publication considerations

The repository contains original samples, generated summaries, and app screenshots.
The external checkpoint is cached locally. The upstream XL-Sum repository limits
its contents to non-commercial research under CC BY-NC-SA 4.0. A project code
license and the terms for any proposed redistribution should be settled before
publication. [Upstream terms and attribution](https://github.com/csebuetnlp/xl-sum#license)
