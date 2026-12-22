"""Local storage for clerk-approved forms and their original readings."""

import csv
import io
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from digitiser.pipeline.normalise import clean
from digitiser.pipeline.validate import validate

COLUMNS = ("id", "full_name", "nic", "date_of_birth", "address", "request_type",
           "request_date", "saved_with_problems", "created_at")


def storage():
    return Path(os.getenv("DIGITISER_DATA", "./storage"))


def _connect():
    db = sqlite3.connect(storage() / "records.db")
    db.row_factory = sqlite3.Row
    return db


def init_db():
    (storage() / "images").mkdir(parents=True, exist_ok=True)
    with closing(_connect()) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                nic TEXT NOT NULL,
                date_of_birth TEXT NOT NULL,
                address TEXT NOT NULL,
                request_type TEXT NOT NULL,
                request_date TEXT NOT NULL,
                ocr_json TEXT NOT NULL,
                image_path TEXT NOT NULL,
                saved_with_problems INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_name ON records(full_name);
            CREATE INDEX IF NOT EXISTS idx_nic ON records(nic);
        """)


def save_record(values, ocr_result, photo, *, override=False):
    """Persist the uploaded bytes only after approval. Recheck the final edits here."""
    values = {key: clean(value) for key, value in values.items()}
    values["nic"] = values["nic"].upper()
    problems = any(validate(values).values())
    if problems and not override:
        raise ValueError("Correct the validation errors or confirm the override.")
    extension = "png" if photo.startswith(b"\x89PNG") else "jpg"
    relative = Path("images") / f"{uuid4().hex}.{extension}"
    path = storage() / relative
    with path.open("xb") as handle:
        try:
            handle.write(photo)
            handle.flush()
            with closing(_connect()) as db, db:
                cursor = db.execute("""
                    INSERT INTO records (full_name, nic, date_of_birth, address, request_type,
                                         request_date, ocr_json, image_path, saved_with_problems)
                    VALUES (:full_name, :nic, :date_of_birth, :address, :request_type,
                            :date, :ocr_json, :image_path, :problems)
                """, dict(values, ocr_json=json.dumps(ocr_result, ensure_ascii=False),
                          image_path=str(relative), problems=problems))
                return cursor.lastrowid
        except Exception:
            path.unlink(missing_ok=True)
            raise


def search_records(term=""):
    # Literal substring search, including % and _ typed by the user.
    query = clean(term)
    with closing(_connect()) as db:
        rows = db.execute("""
            SELECT id, full_name, nic, date_of_birth, address, request_type,
                   request_date, saved_with_problems, created_at, image_path
            FROM records
            WHERE instr(lower(full_name), lower(?)) OR instr(nic, upper(?))
            ORDER BY id DESC
        """, (query, query))
        return [dict(row) for row in rows]


def export_csv(records):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(COLUMNS)
    for row in records:
        # Prevent text from a form being interpreted as a spreadsheet formula.
        writer.writerow("'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@"))
                        else value for value in (row[key] for key in COLUMNS))
    return output.getvalue().encode("utf-8-sig")
