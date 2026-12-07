"""Fingerprint the files that affect the guarded validation path."""

import hashlib
import json
from pathlib import Path

FILES = (
    "app.py",
    "scripts/evaluate_blind_factuality.py",
    "src/factuality.py",
    "src/factuality_literals.py",
    "src/languages.py",
    "src/preprocessing.py",
    "src/qwen.py",
    "src/summarizer.py",
)


def fingerprint(root: Path) -> dict:
    files = {}
    for path in sorted(FILES):
        data = (root / path).read_bytes().replace(b"\r\n", b"\n")
        files[path] = hashlib.sha256(data).hexdigest()
    lines = "".join(f"{digest}  {path}\n" for path, digest in files.items())
    return {
        "algorithm": "SHA-256 of sorted digest/path lines; input normalized to LF",
        "gate_sha256": hashlib.sha256(lines.encode("utf-8")).hexdigest(),
        "files": files,
    }


if __name__ == "__main__":
    repository = Path(__file__).resolve().parents[1]
    print(json.dumps(fingerprint(repository), indent=2))
