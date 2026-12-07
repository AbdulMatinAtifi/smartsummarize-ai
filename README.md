# SmartSummarize AI

A Python 3.12 foundation for local multilingual summarization. This phase includes
a registry of planned languages, Unicode validation, statistics, plain UTF-8 export,
and seven original sample passages. Dari is experimental.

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

## Roadmap

1. Project foundation and offline tests
2. Multilingual summarization engine and CPU smoke tests
3. Streamlit interface and multilingual UI checks
4. Evaluation, documentation, CI, and release checks
