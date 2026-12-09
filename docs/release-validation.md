# Release validation follow-up

Validation not executed; v1.0.0 makes no verified-abstractive claim.

The results below are development checks for the local research preview.

## Extractive ranking

The challenge uses 11 original synthetic passages across seven languages.
Four put the main event in the first sentence and seven put it in the third.
The follow-up adds seven different passages with shorter key sentences and
longer background details. A preset earns credit when it includes the designated
verbatim main sentence. This measures main-sentence selection on the supplied
examples.

The vocabulary candidate scored sentences by position (15%), shared terms (35%),
and distinct vocabulary relative to the longest sentence by that measure (50%).
These weights were explored using the challenge set before the follow-up was run.

| Set | Ranker | Short | Medium | Detailed |
| --- | --- | ---: | ---: | ---: |
| Challenge | Current preview | 4/11 | 4/11 | 10/11 |
| Challenge | Vocabulary candidate | 11/11 | 11/11 | 11/11 |
| Follow-up | Current preview | 2/7 | 7/7 | 7/7 |
| Follow-up | Vocabulary candidate | 1/7 | 4/7 | 7/7 |

The app keeps the current preview ranker because the vocabulary candidate lost
coverage on the separate follow-up. Every follow-up passage has three sentences,
so Detailed includes all of them. Short remains sensitive to where the source
puts its main point.

Reproduce the current ranker's results from the repository root.

```powershell
python -m scripts.evaluate_release_challenge
python -m scripts.evaluate_release_challenge --corpus examples/release_followup_passages.json
```

[Challenge outputs](release-challenge-results.json) · [Follow-up outputs](release-followup-results.json)

## Abstractive candidates

Qwen3 checkpoints offer a model-side Apache 2.0 license. We ran the models
locally on original passages. The comparison asks for one concise sentence in
the source language and reviews the main event, fidelity, and completeness.
An independent native-speaker review remains pending. [Qwen3-0.6B model card](https://huggingface.co/Qwen/Qwen3-0.6B)

The 0.6B exploratory run used the checkpoint's sampling defaults and a
64-token limit. It repeated the full English parking passage, omitted the
main decision from both Pashto summaries, and cut off several Persian, Dari,
and Urdu responses. That run did not qualify the model for the app.
[0.6B outputs](release-qwen-0.6b-results.json)

The 1.7B Q8 checkpoint used llama.cpp b13046, greedy decoding, and a
96-token limit. The model loaded in 2.16 seconds on the CPU. English captured
the main event on all three passages. Pashto captured the vaccination notice
and parking ban, but missed the pipe-repair decision. The three Dari samples
omitted the main event or changed the library's hours. The Chinese parking
summary attributed a city-government decision to the hearing. The Urdu
train-cancellation output ended mid-sentence. These issues ruled out the 1.7B
checkpoint for release. [1.7B outputs](release-qwen-1.7b-results.json) ·
[Official quantized checkpoint](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/tree/90862c4b9d2787eaed51d12237eafdfe7c5f6077)

The Qwen3.5 4B checkpoint used the same CPU runner and decoding settings.
It loaded in 2.70 seconds and completed all 18 cases. It recovered the Dari
bridge closure and library hours in the challenge set. On the separate
follow-up, it changed a planned Dari water shutoff to a past event, supplied
rain as the cause of an Urdu train cancellation, and attributed an English
pool closure to the board without support in the passage. The first Pashto
pipe-repair result ran into the token limit. The preview offers the model in
experimental Qwen Guarded mode. [4B outputs](release-qwen-3.5-4b-results.json) ·
[Pinned quantized checkpoint](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/tree/e87f176479d0855a907a41277aca2f8ee7a09523)

A Pashto-language prompt recovered the Friday pipe-repair decision, but
redirected clinic visitors to a school meeting in the vaccination sample.
The prompt change therefore leaves the factuality gate open.
[Pashto prompt outputs](release-qwen-3.5-pashto-results.json)

Run the Transformers comparison with `python -m scripts.compare_abstractive`
(default greedy decoding) or add `--sample` to use the 0.6B sampling settings.
For a GGUF comparison, start the pinned llama.cpp CPU server on loopback
with reasoning disabled. Pass its port using `--llama-port` and select a set
with `--corpus`. The runner sends the passages only to that local server.
