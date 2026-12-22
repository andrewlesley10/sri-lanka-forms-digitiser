"""Compare Tesseract settings on aligned training forms only."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from time import perf_counter

import cv2
from rapidfuzz.distance import Levenshtein

from digitiser.datagen.template import FIELDS
from digitiser.pipeline.cleanup import read_photo, straighten
from digitiser.pipeline.extract import crop, read_text
from digitiser.pipeline.normalise import clean, normalise


def main():
    root = Path("data/synthetic")
    with (root / "manifest.csv").open() as manifest:
        ids = [row["id"] for row in csv.DictReader(manifest) if row["split"] == "train"]
    results = defaultdict(list)
    for image_id in ids[:20]:
        page = straighten(read_photo(root / "images" / f"{image_id}.jpg")).image
        truth = json.loads((root / "labels" / f"{image_id}.json").read_text(encoding="utf-8"))
        for field, spec in FIELDS.items():
            if field == "request_type":
                continue
            image = crop(page, spec["box"])
            large = cv2.resize(image, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            binary = cv2.threshold(large, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
            languages = ("sin+eng", "eng+sin") if spec["type"] == "text" else ("eng",)
            for lang in languages:
                for mode, pixels in (("gray", image), ("large", large), ("binary", binary)):
                    start = perf_counter()
                    text, _, _ = read_text(pixels, field, lang)
                    elapsed = perf_counter() - start
                    expected = clean(truth[field]).casefold()
                    result = normalise(field, text)[0].casefold()
                    error = Levenshtein.distance(result, expected) / len(expected)
                    group = "text" if spec["type"] == "text" else "numbers"
                    results[truth["language"], group, lang, mode].append((error, elapsed))

    print("Forms  Fields  OCR  Mode  Exact  Mean CER  Seconds/field")
    for key, rows in sorted(results.items()):
        exact = sum(error == 0 for error, _ in rows)
        print(*key, f"{exact}/{len(rows)}", f"{sum(e for e, _ in rows)/len(rows):.1%}",
              f"{sum(t for _, t in rows)/len(rows):.3f}")


if __name__ == "__main__":
    main()
