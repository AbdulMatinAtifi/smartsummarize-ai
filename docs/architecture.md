# Summarization engine

The CPU engine loads the tokenizer and model once per process from the pinned
[mT5 XL-Sum revision](https://huggingface.co/csebuetnlp/mT5_multilingual_XLSum/tree/2437a524effdbadc327ced84595508f1e32025b3).
It counts input tokens with special tokens and rejects any input over 512 before
generation. Four-beam decoding uses no sampling. The response reports generation
time separately from model loading, and reports counts for the input and visible
output. The first download uses Hugging Face, and model weights stay in the local cache.

Extractive mode favors early sentences and rewards the fraction of distinct terms
shared with other sentences. Each term counts once per sentence.
The engine selects up to one, two, or three sentences depending on length and
returns them in source order. It runs with the standard library alone. Model token
counts are unavailable in this mode.

## Language identification

Phase 2 compared [fastText LID-176 compressed](https://fasttext.cc/docs/en/language-identification.html)
and [GlotLID v4 small](https://huggingface.co/cis-lmu/glotlid/tree/e9592e0) on one original
sample each in Persian, Pashto, and Dari. These were the top predictions.

| Sample | LID-176 | GlotLID v4 small |
| --- | --- | --- |
| Persian | `fa` | `fas_Arab` |
| Pashto | `ps` | `pbt_Arab` |
| Dari | `fa` | `fas_Arab` |

Auto uses conservative text cues. Users can select any registered language
manually, including Dari. The shared Arabic script is insufficient to confirm
which language a summary uses. Review source and summary meaning before using
model output. This comparison uses three samples and does not estimate accuracy.

## CPU smoke results

The pinned checkpoint ran with PyTorch 2.8.0 CPU on an AMD Ryzen 7 5800H.
With network access disabled, cached model loading took 37.7 seconds. The
same model instance served all four passages and the over-limit check. The
script checks and the tokenizer's 512-token limit test passed. Review of the
generated text found unsupported details even with fuller passages.

| Sample | Generation | Manual review |
| --- | ---: | --- |
| English | 5.05 s | Captured the seed exchange. Added Lincolnshire. |
| Persian | 7.15 s | Mentioned the exchange. Invented attendance and a location. |
| Pashto | 7.79 s | Captured the exchange. Added Khyber Pakhtunkhwa. |
| Dari (experimental) | 7.82 s | Added a location and ended mid-thought. Dari could not be confirmed. |

These timings cover generation only. Each language has one passage in
`tests/fixtures/cpu_smoke_passages.json`. A single-beam comparison took 2.94–3.21
seconds per passage and still added unsupported details or ended mid-thought.
The engine retains the four-beam setting documented by the model authors.
Use extractive mode when a verbatim
source sentence is preferable. The evaluation in this phase covers engine
functionality and identifies factual errors for further investigation.
