# SmartSummarize AI

A Python 3.12 project for local multilingual summarization. The project includes a
language registry, Unicode validation, text statistics, UTF-8 export, seven original
sample passages, and a CPU summarization engine. This is a local research preview.
Dari is experimental.

**Status:** Guarded mode is experimental and development-tested, not validated.
See [docs/status-and-release-gate.md](docs/status-and-release-gate.md).

The release pilot exercised English, Persian, Pashto, Dari, Chinese, Arabic, and
Urdu. The abstractive model introduced unsupported details in the pilot.
Extractive mode returns source sentences and can miss the main point.
See the [pilot results and release decision](docs/evaluation.md).
The [release validation follow-up](docs/release-validation.md) tests less
predictable sentence order and a separate abstractive checkpoint.

## Verify the foundation

With Python 3.12 and an activated virtual environment, run from the repository root:

```console
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

Checks run offline after installing the development tools. Character counts use Unicode
code points and include whitespace. Word counts are whitespace-based estimates and
are omitted for Chinese and Japanese text.

## Research-only mT5 CPU engine

Install the optional inference dependencies after activating the Python 3.12 environment.
The first run downloads the pinned mT5 XL-Sum checkpoint (about 2.33 GB) to the
Hugging Face cache. Subsequent runs can use the cache offline. Keep the checkpoint
outside the Git repository.

```powershell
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

```powershell
$env:SMARTSUMMARIZE_REAL_MODEL = '1'
python -m pytest -q -s tests/test_real_model.py
Remove-Item Env:SMARTSUMMARIZE_REAL_MODEL
```

## Run the local app

The local Streamlit interface keeps the current passage and summary in browser-session
state for reruns. The app does not write submitted text to disk.

```powershell
python -m pip install -r requirements-ui.txt
streamlit run app.py
```

Load a sample or paste a passage, choose a length, and select **Generate**.
**Extractive** is the preview default and runs without model dependencies.
For non-commercial mT5 research, install `requirements-model.txt` and opt in
with `$env:SMARTSUMMARIZE_ENABLE_RESEARCH_MT5 = "1"` before starting Streamlit.
Results include the generation mode, warnings, statistics, and a UTF-8 TXT download. To run the interface tests, also install `requirements-dev.txt`.

The experimental source-checked Qwen option uses a separate local server.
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

1. Project foundation and offline tests
2. Multilingual summarization engine and CPU smoke tests
3. Streamlit interface and multilingual UI checks
4. Evaluation, documentation, CI, and release checks
