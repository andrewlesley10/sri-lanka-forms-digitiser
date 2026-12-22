"""Generate the synthetic dataset: phone-style photos of filled-in forms.

    python -m digitiser.datagen.generate --n 1000 --seed 42 --out data/synthetic

This writes, for every image number:

    data/synthetic/images/000123.jpg    the photo
    data/synthetic/labels/000123.json   its answer key

The answer key holds the six true field values, plus how the image was made
(language, font, ink, effects, where the page is in the photo, and the seed).

Half the forms are in English and half in Sinhala. The same seed always
gives exactly the same dataset.
"""

import argparse
import csv
import json
import random
import time
from pathlib import Path

from digitiser.datagen.effects import apply_effects
from digitiser.datagen.person import make_person
from digitiser.datagen.render import render_form

LANGUAGES = ("en", "si")
JPEG_QUALITY = 95  # the photo effects have already added the compression damage


def make_example(seed, index, with_tilt=True):
    """Make one photo and its answer key.

    Each image gets its own random generator, built from the dataset seed and
    the image number, so any single image can be remade without the others.
    """
    rng = random.Random(f"{seed}-{index}")
    language = LANGUAGES[index % len(LANGUAGES)]

    person = make_person(rng, language)
    form, answer_key = render_form(person, rng)
    photo, details = apply_effects(form, rng, with_tilt=with_tilt)

    answer_key.update(details)
    answer_key.update({"id": f"{index:06d}", "seed": seed})
    return photo, answer_key


def write_manifest(answer_keys, seed, out):
    """Hold back a reproducible fifth of each language for the final test."""
    rng = random.Random(seed)
    held_out = set()
    for language in LANGUAGES:
        ids = sorted(key["id"] for key in answer_keys if key["language"] == language)
        held_out.update(rng.sample(ids, round(len(ids) / 5)))
    with (out / "manifest.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["id", "split"])
        for key in sorted(answer_keys, key=lambda item: item["id"]):
            writer.writerow([key["id"], "test" if key["id"] in held_out else "train"])


def generate(count, seed, out, with_tilt=True, progress=None):
    """Write count images and answer keys under out. Returns the answer keys."""
    if count < 1:
        raise ValueError("Generate at least one form")
    images, labels = out / "images", out / "labels"
    images.mkdir(parents=True, exist_ok=True)
    labels.mkdir(parents=True, exist_ok=True)

    answer_keys = []
    for index in range(count):
        photo, answer_key = make_example(seed, index, with_tilt)
        photo.save(images / f"{answer_key['id']}.jpg", quality=JPEG_QUALITY)
        (labels / f"{answer_key['id']}.json").write_text(
            json.dumps(answer_key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        answer_keys.append(answer_key)
        if progress:
            progress(index + 1, count)
    write_manifest(answer_keys, seed, out)
    return answer_keys


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic form photos with answer keys.")
    parser.add_argument("--n", type=int, default=1000, help="how many images to make")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("data/synthetic"))
    parser.add_argument("--no-tilt", action="store_true",
                        help="leave every page square to the camera")
    args = parser.parse_args()

    started = time.perf_counter()

    def progress(done, total):
        if done % 50 == 0 or done == total:
            print(f"  {done}/{total}  ({time.perf_counter() - started:.0f}s)", flush=True)

    print(f"Generating {args.n} images into {args.out} (seed {args.seed})")
    answer_keys = generate(args.n, args.seed, args.out, with_tilt=not args.no_tilt,
                           progress=progress)

    seconds = time.perf_counter() - started
    by_language = {language: sum(key["language"] == language for key in answer_keys)
                   for language in LANGUAGES}
    fonts = sorted({key["font"] for key in answer_keys})
    print(f"Done in {seconds:.0f}s ({seconds / max(args.n, 1):.2f}s per image)")
    print(f"Languages: {by_language}")
    print(f"Fonts used: {', '.join(fonts)}")


if __name__ == "__main__":
    main()
