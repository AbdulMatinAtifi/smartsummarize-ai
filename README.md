# SmartSummarize AI

![SmartSummarize AI overview. An experimental source check leads to a labeled extractive fallback when it fails.](docs/screenshots/smartsummarize-overview.png)

**A local research preview by [Abdul Matin Atifi](https://github.com/AbdulMatinAtifi).** SmartSummarize compares an extractive baseline with experimental source-checked generation in seven languages, including Pashto, Dari, and Persian.

[Watch the 1-minute demo (MP4)](https://github.com/AbdulMatinAtifi/smartsummarize-ai/releases/download/v1.0.0/smartsummarize-v1.0.0-demo.mp4) · [Run it locally](#installation) · [See the evidence](docs/evaluation.md) · [Read the validation plan](docs/independent-validation.md)

## Research focus

When a generated summary cannot be supported by its source, the app shows a labeled extractive fallback. That gives reviewers three measures to report separately. Reviewers can record factuality, fallback frequency, and main-point coverage.

| What to inspect | Where to start |
| --- | --- |
| How source checks and fallbacks work | [Factuality gate](docs/factuality-gate.md) |
| What the development pilots found | [Evaluation results](docs/evaluation.md) |
| What still needs independent evidence | [Status by language](docs/status-and-release-gate.md) and [v1.1 roadmap](docs/roadmap.md) |

**v1.0.0 local research preview.** Extractive is supported. Qwen Guarded is experimental in every language. Independent release validation is pending.

![Animated preview showing summary lengths, Urdu output, and the labeled Qwen fallback](docs/screenshots/smartsummarize-demo.gif)

## Status and limits

- **Supported.** Extractive is the default and runs without a model. It returns
  source sentences without adding facts, but it can miss the main point.
- **Experimental.** Qwen Guarded is experimental in every language. When its
  check fails, the app displays a labeled extractive fallback. The research-only
  mT5 mode is also experimental.
- **Evidence.** The quality evidence comes from small developer-run pilots
  reviewed by an assistant. Native speakers did not review the pilot outputs.
  The release makes no summary-quality claim for Persian, Dari, or Pashto.
  [Pilot results](docs/evaluation.md) · [Development follow-up](docs/release-validation.md) ·
  [Release requirements](docs/status-and-release-gate.md)
- **Known limits.** The documented limits include non-English month names,
  ordinals, spelled-out numbers above twelve, compressed negation, and
  provisional handling of the Pashto weekday form `اتوار`.
  [Pre-freeze review](docs/pre-freeze-review-v2.md) ·
  [Weekday review](docs/final-weekday-review.md)

## Persian and Dari status

Dari is experimental. Persian and Dari detection has not been validated.
When Auto detects Persian, Dari, or their shared label, it asks you to choose
Persian or Dari in the Language menu before generating a summary.

## Installation

Use Python 3.12. Run the commands below from the repository root.

Tested on Windows. Linux and macOS app runs are untested.

| Use | Install | Runtime |
|---|---|---|
| Extractive Python API | No additional packages | Standard library, no model |
| Local app | `python -m pip install -r requirements-ui.txt` | Streamlit, Extractive by default |
| Development and UI tests | `python -m pip install -r requirements-dev.txt -r requirements-ui.txt` | pytest, Ruff, and Streamlit |
| Experimental Qwen in the app | Install the local app, then follow [Qwen setup](docs/factuality-gate.md) | Separate local llama.cpp server and pinned model |
| Experimental mT5 | `python -m pip install -r requirements-model.txt` | CPU PyTorch and a pinned checkpoint for non-commercial research |

### Bash

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-ui.txt
python -m streamlit run app.py
```

### PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-ui.txt
python -m streamlit run app.py
```

## Verify the foundation

With the virtual environment active, the same commands work in Bash and PowerShell.

```console
python -m pip install -r requirements-dev.txt -r requirements-ui.txt
python -m pytest
python -m ruff check .
```

Checks run offline after installing the development tools. Character counts use
Unicode code points and include whitespace. Word counts are whitespace-based
estimates and are omitted for Chinese and Japanese text.

## Research-only mT5 CPU engine

Install the optional inference dependencies after activating the Python 3.12 environment.
mT5 inference uses `pytorch_model.bin` from the pinned XL-Sum revision
(about 2.33 GB for the weights). The Windows development cache measured about
4.66 GB in total. It included a separate safetensors conversion under
`refs/pr/7`, which the app does not load for inference. Transformers can cache
a conversion during an online load. Subsequent runs can use the pinned files
offline. Keep the cache outside the Git repository.

The following commands work in Bash and PowerShell.

```console
python -m pip install -r requirements-model.txt
python -c "from src.summarizer import summarize; print(summarize('The library opened a seed exchange on Saturday. Visitors brought labeled envelopes and took seeds for small gardens.', language='en', length='short', mode='abstractive').text)"
```

Pass a registered language code for manual selection or use `language="auto"`.
Automatic selection may abstain when scripts or words are shared across languages.
Select `mode="extractive"` for sentence-based output without a model.
The abstractive engine rejects inputs above 512 model tokens, including special
tokens. Short, Medium, and Detailed allow up to 32, 64, and 84 new tokens.
Check abstractive results for unsupported details, especially with short passages.

With the development and inference dependencies installed, run the opt-in smoke test.

Bash

```bash
SMARTSUMMARIZE_REAL_MODEL=1 python -m pytest -q -s tests/test_real_model.py
```

PowerShell

```powershell
$env:SMARTSUMMARIZE_REAL_MODEL = '1'
python -m pytest -q -s tests/test_real_model.py
Remove-Item Env:SMARTSUMMARIZE_REAL_MODEL
```

## Run the local app

The local Streamlit interface keeps the current passage and summary in browser-session
state for reruns. The app does not write submitted text to disk.

Load a sample or paste a passage, choose a length, and select **Generate**.
Results include the generation mode, warnings, statistics, and a UTF-8 TXT
download. To enable mT5 in the app after installing the model dependencies,
start Streamlit with the research opt-in.

Bash

```bash
SMARTSUMMARIZE_ENABLE_RESEARCH_MT5=1 python -m streamlit run app.py
```

PowerShell

```powershell
$env:SMARTSUMMARIZE_ENABLE_RESEARCH_MT5 = '1'
python -m streamlit run app.py
Remove-Item Env:SMARTSUMMARIZE_ENABLE_RESEARCH_MT5
```

The experimental source-checked Qwen option uses a separate local server.
If the server is unconfigured or unreachable, pressing **Generate** in Guarded
mode shows an **Extractive fallback** summary and a warning about the server.
See [setup and factuality checks](docs/factuality-gate.md) and the
[blind-pilot release decision](docs/blind-factuality-report.md). The
[recovery check](docs/recovery-factuality-report.md) covers Pashto completion and fallback coverage.
See the [deterministic-layer review](docs/deterministic-review.md) and
[independent validation handoff](docs/independent-validation.md).

[English screenshot](docs/screenshots/english-extractive.png) ·
[Pashto screenshot](docs/screenshots/pashto-extractive.png)

The original code is MIT. See [component licenses](docs/licenses.md).

SmartSummarize downloads the pinned checkpoint from Hugging Face for local use.
The upstream XL-Sum repository limits its contents to non-commercial research
under CC BY-NC-SA 4.0. See [XL-Sum terms and attribution](https://github.com/csebuetnlp/xl-sum#license)
and the [pinned model card](https://huggingface.co/csebuetnlp/mT5_multilingual_XLSum/tree/2437a524effdbadc327ced84595508f1e32025b3).

## Delivery phases

| Phase | Status in the preview |
|---|---|
| 1. Project foundation | Done |
| 2. Multilingual summarization | Done |
| 3. Streamlit interface | Done |
| 4. Evaluation and release checks | In progress |

Preview documentation and offline checks are in place. Phase 4 remains open for
independent language validation.

[Known limits and next steps](docs/roadmap.md)
