# Experimental source-checked Qwen mode

The private preview offers **Experimental Qwen · source-checked** alongside
**Extractive**. Extractive is the default. The older mT5 experiment is a separate
research opt-in. The Qwen
option runs generation and a second evidence check on a local llama.cpp server.
The same checkpoint performs both calls, so this is an automated screen with
correlated failure modes. It is not independent factual verification.

The gate compares normalized number, date, and time forms and checks selected
causal markers. It also checks simple English polarity, weekdays and named
amounts, common Persian and Dari event verbs, Chinese actor attribution, and
distinctive language-drift cues. Auto applies these checks when evidence permits. It asks Qwen to cite numbered
source sentences and applies the literal checks to the cited evidence. The
checks cover selected patterns and may reject valid paraphrases. They cannot
establish whether every claim is true or whether the summary includes the main
point.

For Short, the guarded fallback selects up to two source sentences so a
background lead can be accompanied by the main event.

When a response is incomplete, unsupported, or the server cannot be reached,
the app displays **Extractive fallback**, explains why, and exports only that
extractive text. An input over the 512-token limit receives the usual validation
error. Requests use loopback with environment proxies and redirects disabled.

## Run locally

Use the pinned [Qwen3.5 4B GGUF checkpoint](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/tree/e87f176479d0855a907a41277aca2f8ee7a09523)
and the [llama.cpp b13046 Windows CPU runner](https://github.com/ggml-org/llama.cpp/releases/tag/b13046).
The tested file is `Qwen3.5-4B-UD-Q4_K_XL.gguf`, SHA-256
`b252c5610a42ca82d20fe2a12813e9d069eed89292907e26c783eeb0bc961bc7`.
Keep weights outside the repository.

Start the local server with the model alias expected by the app.

```powershell
llama-server.exe --model 'C:\path\to\Qwen3.5-4B-UD-Q4_K_XL.gguf' --host 127.0.0.1 --port 8080 --alias smartsummarize-qwen35 --ctx-size 4096 --threads 4 --parallel 1 --n-gpu-layers 0 --reasoning off --log-disable
```

With the server running, use a second PowerShell window from the repository root.

```powershell
$env:SMARTSUMMARIZE_QWEN_PORT = '8080'
streamlit run app.py
```

Run the CPU replay from the same window with
`python -m scripts.evaluate_factuality`. The fixtures come from the previous
release review. Independent passages and agreed error and fallback limits are
still needed for release evaluation.

## Recorded-error replay

The CPU run rejected **6 of 6** recorded errors and accepted **7 of 7**
controls, including one supported English paraphrase. The first reviewer-only
run let the Dari tense change and Chinese actor change through. The final run
covered those cases with the added language-specific rules. These are tuned
regressions, so they do not estimate the error or fallback rate on new input.
[Replay results](factuality-replay-results.json)
