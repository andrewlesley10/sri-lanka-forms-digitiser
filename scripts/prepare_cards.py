"""Prepare synthetic details to copy onto printed specimen forms by hand."""

import argparse
import html
import json
import random
from pathlib import Path

from digitiser.datagen.person import make_person
from digitiser.datagen.template import FIELDS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/real"))
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--seed", type=int, default=91)
    args = parser.parse_args()
    if args.n < 1:
        parser.error("Choose a positive number of cards.")
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("Choose an empty directory to protect any corrected answer keys.")
    (args.out / "images").mkdir(parents=True, exist_ok=True)
    labels = args.out / "labels"
    labels.mkdir(exist_ok=True)
    cards = ['<!doctype html><meta charset="utf-8"><title>Specimen details</title>',
             '<style>article {break-inside:avoid; border:1px dashed; padding:1em; '
             'font:16px/1.6 sans-serif} b {display:inline-block; min-width:16em}</style>']
    rng = random.Random(args.seed)
    for i in range(args.n):
        key = f"real_{i+1:03d}"
        person = make_person(rng, ("en", "si")[i % 2])
        (labels / f"{key}.json").write_text(
            json.dumps(person, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cards.append(f"<article><strong>{key} · Fictional details for testing</strong><br>")
        for name, spec in FIELDS.items():
            cards.append(f'<b>{spec["label"]["en"]}</b> {html.escape(person[name])}<br>')
        cards.append("</article>")
    (args.out / "cards.html").write_text("\n".join(cards), encoding="utf-8")


if __name__ == "__main__":
    main()
