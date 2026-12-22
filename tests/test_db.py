import json
import sqlite3

import pytest

from digitiser.app import db


@pytest.fixture
def record(tmp_path, monkeypatch):
    monkeypatch.setenv("DIGITISER_DATA", str(tmp_path))
    db.init_db()
    return dict(full_name="  Olive   Silva ", address="No 7", nic="855611234v",
                date_of_birth="01/03/1985", date="01/03/2020", request_type="banking")


def test_approval_and_search(record):
    reading = {"full_name": {"value": "Old OCR"}}
    first = db.save_record(record, reading, b"image")
    second = db.save_record(dict(record, full_name="ලහිරු ද සිල්වා"), reading, b"photo")
    db.init_db()
    assert [r["id"] for r in db.search_records("561")] == [second, first]
    assert len(db.search_records("855611234v")) == 2
    assert db.search_records("sILv")[0]["full_name"] == "Olive Silva"
    assert not db.search_records("%")
    assert not db.search_records("' OR 1=1 --")
    rows = db.search_records("ලහිරු")
    assert len(rows) == 1
    assert (db.storage() / rows[0]["image_path"]).read_bytes() == b"photo"
    assert not rows[0]["saved_with_problems"]
    assert "ලහිරු" in db.export_csv(rows).decode("utf-8-sig")
    with sqlite3.connect(db.storage() / "records.db") as connection:
        raw = connection.execute("SELECT ocr_json FROM records WHERE id=?", (first,)).fetchone()[0]
        assert json.loads(raw) == reading


def test_override_is_explicit(record):
    record.update(nic="invalid", full_name="=2+3")
    with pytest.raises(ValueError):
        db.save_record(record, {}, b"photo")
    assert db.search_records() == []
    assert not list((db.storage() / "images").iterdir())
    db.save_record(record, {}, b"photo", override=True)
    rows = db.search_records()
    assert rows[0]["saved_with_problems"]
    assert "'=2+3" in db.export_csv(rows).decode("utf-8-sig")
