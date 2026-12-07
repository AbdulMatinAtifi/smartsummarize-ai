# SmartSummarize AI

A Python 3.12 project for local multilingual summarization. The project includes a
language registry, Unicode validation, text statistics, UTF-8 export, seven original
sample passages, and a CPU summarization engine. Dari is experimental.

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

## Run the CPU engine

Install the optional inference dependencies after activating the Python 3.12 environment.
The first run downloads the pinned mT5 XL-Sum checkpoint (about 2.33 GB) to the
Hugging Face cache. Subsequent runs can use the cache offline. Keep the checkpoint
outside the Git repository.

```powershell
python -m pip install -r requirements-model.txt
python -c "from src.summarizer import summarize; print(summarize('The library opened a seed exchange on Saturday. Visitors brought labeled envelopes and took seeds for small gardens.', language='en', length='short').text)"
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
python -m pip install -r requirements-ui.txt -r requirements-model.txt
streamlit run app.py
```

Load a sample or paste a passage, choose a length, and select **Generate**.
Use **Extractive** to run without model dependencies. The output includes the
generation mode, any language or factuality warnings, statistics, and a UTF-8 TXT
download. To run the interface tests, also install `requirements-dev.txt`.

## Delivery phases

1. Project foundation and offline tests
2. Multilingual summarization engine and CPU smoke tests
3. Streamlit interface and multilingual UI checks
4. Evaluation, documentation, CI, and release checks
