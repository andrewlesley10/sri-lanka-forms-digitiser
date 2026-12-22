import csv
import json
import subprocess
import sys
from pathlib import Path

from digitiser.datagen.template import FIELDS


def test_failed_photo_stays_in_denominator_and_split_is_required(tmp_path):
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "example.jpg").write_bytes(b"unreadable")
    (tmp_path / "labels").mkdir()
    (tmp_path / "labels" / "example.json").write_text(json.dumps(dict.fromkeys(FIELDS, "value")))
    (tmp_path / "manifest.csv").write_text("id,split\nexample,train\nunused,test\n")
    script = Path(__file__).resolve().parents[1] / "scripts/evaluate.py"
    cmd = [sys.executable, str(script), "--images", str(tmp_path), "--out", str(tmp_path)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode != 0 and "--split" in result.stderr
    subprocess.run([*cmd, "--split", "train"], check=True)
    with (tmp_path / "results.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6
    assert all(row["flagged"] == "True" and row["exact"] == "False" for row in rows)
    assert "Failed photos 1/1" in (tmp_path / "accuracy.md").read_text(encoding="utf-8")
