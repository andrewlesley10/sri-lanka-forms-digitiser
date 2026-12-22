"""Evaluate a manifest split or a directory of paired photos and answer keys."""

import argparse
import csv
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from statistics import mean
from time import perf_counter

import pytesseract
from rapidfuzz.distance import Levenshtein

from digitiser.datagen.template import FIELDS
from digitiser.pipeline import run_pipeline
from digitiser.pipeline.cleanup import PhotoError, read_photo
from digitiser.pipeline.confidence import THRESHOLD
from digitiser.pipeline.normalise import clean


def pairs(root, split):
    photos = {p.stem: p for p in (root / "images").iterdir()
              if p.suffix.lower() in (".jpg", ".jpeg", ".png")}
    manifest = root / "manifest.csv"
    if manifest.exists() and not split:
        raise ValueError("Choose --split train or --split test for a dataset with a manifest.")
    ids = sorted(photos)
    if split:
        with manifest.open(encoding="utf-8") as handle:
            ids = [row["id"] for row in csv.DictReader(handle) if row["split"] == split]
    if not ids:
        raise ValueError("No photos in this selection.")
    for image_id in ids:
        if image_id not in photos:
            raise ValueError(f"Missing photo for {image_id}")
        yield photos[image_id], root / "labels" / f"{image_id}.json"


def compare(expected, actual):
    expected, actual = clean(expected).casefold(), clean(actual).casefold()
    edits = Levenshtein.editops(expected, actual)
    substitutions = [(expected[i], actual[j]) for op, i, j in edits if op == "replace"]
    return expected == actual, len(edits) / max(len(expected), 1), substitutions


def evaluate(pair):
    photo, label = pair
    start = perf_counter()
    try:
        readings = run_pipeline(read_photo(photo))
    except PhotoError:
        readings = {}
    elapsed = perf_counter() - start
    truth = json.loads(label.read_text(encoding="utf-8"))
    effects = truth.get("effects", {})
    strength = max((v for k, v in effects.items() if k != "desk_background"), default=None)
    group = "unknown" if strength is None else "strong" if strength >= 0.75 else "weak"
    rows = []
    errors = Counter()
    for field in FIELDS:
        result = readings.get(field, {"value": "", "confidence": 0, "flagged": True})
        exact, cer, swaps = compare(truth[field], result["value"])
        errors.update(swaps)
        rows.append(dict(id=photo.stem, field=field, expected=truth[field], actual=result["value"],
                         confidence=result["confidence"], flagged=result["flagged"], exact=exact,
                         cer=cer, missed=not exact and not result["flagged"], failed=not readings,
                         language=truth.get("language", "unknown"), font=truth.get("font", "unknown"),
                         strength=group, effects=json.dumps(effects), seconds=round(elapsed, 3)))
    return rows, errors


def report(rows, errors, dataset, workers):
    forms = [r for r in rows if r["field"] == "nic"]
    count = len(forms)
    lines = [
        f"# Accuracy on {dataset}", "",
        f"{date.today()} · Tesseract {pytesseract.get_tesseract_version()} · "
        f"{count} forms · {workers} worker(s) · flag below {THRESHOLD:.0%}", "",
        f"Failed photos {sum(r['failed'] for r in forms)}/{count}. "
        f"Mean processing time {mean(r['seconds'] for r in forms):.2f} seconds per form. "
        f"Mean incorrect fields per form {sum(not r['exact'] for r in rows)/count:.2f}.", "",
        "Exact matches ignore case, repeated whitespace and zero-width joiners and non-joiners "
        "after Unicode NFC normalisation. Punctuation counts. CER averages edit distance divided "
        "by reference length per field. Missed errors are wrong, unflagged fields divided by all "
        "fields in the row. Failed photos count as six flagged blanks.", "",
        "| Field | Exact | CER | Flagged | Missed errors |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for field in [*FIELDS, "All"]:
        group = [r for r in rows if field == "All" or r["field"] == field]
        cer = f"{mean(r['cer'] for r in group):.2%}" if field in ("full_name", "address") else "—"
        lines.append(f"| {field} | {mean(r['exact'] for r in group):.2%} | {cer} | "
                     f"{mean(r['flagged'] for r in group):.2%} | {mean(r['missed'] for r in group):.2%} |")
    lines.extend(["", "## Exact matches by group", "",
                  "Strong means at least one photo effect excluding desk background reached 0.75.", "",
                  "| Group | Forms | " + " | ".join(FIELDS) + " | All |",
                  "| --- | ---: |" + " ---: |" * (len(FIELDS) + 1)])
    for key in ("language", "font", "strength"):
        for value in sorted({r[key] for r in forms}):
            group = [r for r in rows if r[key] == value]
            rates = [mean(r["exact"] for r in group if r["field"] == f) for f in FIELDS]
            rates.append(mean(r["exact"] for r in group))
            lines.append(f"| {value} | {len(group)//len(FIELDS)} | " +
                         " | ".join(f"{rate:.1%}" for rate in rates) + " |")
    lines.extend(["", "## Most frequent substitutions", ""])
    lines.extend(f"- `{a}` → `{b}` ({n})" for (a, b), n in errors.most_common(10))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--split", choices=("train", "test"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.workers < 1 or (args.limit is not None and args.limit < 1):
        parser.error("workers and limit must be positive")
    try:
        selected = list(pairs(args.images, args.split))[:args.limit]
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    args.out.mkdir(exist_ok=True, parents=True)
    rows, errors = [], Counter()
    with ThreadPoolExecutor(args.workers) as pool:
        for i, (batch, swaps) in enumerate(pool.map(evaluate, selected), 1):
            rows.extend(batch)
            errors.update(swaps)
            if i % 20 == 0:
                print(f"{i}/{len(selected)}", flush=True)
    with (args.out / "results.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = report(rows, errors, f"{args.images.name} {args.split or 'photos'}", args.workers)
    (args.out / "accuracy.md").write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
