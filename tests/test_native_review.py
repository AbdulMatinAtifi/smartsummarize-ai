import csv
import json
from uuid import UUID

from scripts.prepare_native_review import prepare


def test_review_csv_hides_mode_provenance_and_retains_private_mapping(tmp_path):
    corpus = tmp_path / "source.json"
    results = tmp_path / "results.jsonl"
    destination = tmp_path / "reviews"
    corpus.write_text(
        json.dumps([{"id": "r", "source": "Source text."}]), encoding="utf-8",
    )
    results.write_text("\n".join(
        json.dumps({
            "id": "r", "reference_language": "ps", "displayed": "Same text.",
            "evaluation_mode": mode, "mode": branch,
        })
        for mode, branch in (("manual", "guarded"), ("auto", "extractive"))
    ), encoding="utf-8")

    answer = tmp_path / "answer.json"
    answer.write_text(
        json.dumps({"r": {"main_point": "غونډه‌ ده."}}), encoding="utf-8"
    )
    prepare(results, corpus, destination, answer_key=answer)

    review_file = destination / "review-ps.csv"
    assert review_file.read_bytes().startswith(b"\xef\xbb\xbf")
    with review_file.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        assert "evaluation_mode" not in reader.fieldnames
        assert "mode" not in reader.fieldnames
        [row] = list(reader)
    assert row["summary"] == "Same text."
    assert row["severity"] == ""
    assert row["main_point_reference"] == "غونډه‌ ده."
    assert UUID(row["review_id"]).version == 4
    key = json.loads(
        (destination / "PRIVATE-coordinator-key.json").read_text(encoding="utf-8")
    )
    assert key[row["review_id"]] == [
        {"id": "r", "condition": "manual", "display_mode": "guarded"},
        {"id": "r", "condition": "auto", "display_mode": "extractive"},
    ]
