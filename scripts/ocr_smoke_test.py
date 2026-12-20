"""Quick check: can Tesseract read clean text in the fonts this project uses?

It renders made-up names, addresses, NIC numbers and dates as single clean
lines, black on white, with no photo effects, then reads each one back.

Run it with:

    python scripts/ocr_smoke_test.py

This is a first look, not the accuracy report. Real forms are harder.
"""

import random

import pytesseract
from PIL import Image, ImageDraw, ImageFont
from rapidfuzz.distance import Levenshtein

from digitiser.datagen.person import make_person
from digitiser.datagen.template import FONT_DIR

FONTS = {
    "si": {
        "Noto Sans Sinhala": FONT_DIR / "noto-sans-sinhala" / "NotoSansSinhala-Variable.ttf",
        "Abhaya Libre": FONT_DIR / "abhaya-libre" / "AbhayaLibre-Regular.ttf",
    },
    "en": {
        "Noto Sans": FONT_DIR / "noto-sans" / "NotoSans-Variable.ttf",
        "Caveat": FONT_DIR / "caveat" / "Caveat-Variable.ttf",
        "Kalam": FONT_DIR / "kalam" / "Kalam-Regular.ttf",
        "Patrick Hand": FONT_DIR / "patrick-hand" / "PatrickHand-Regular.ttf",
    },
}
TEXT_LANGUAGE = {"si": "sin", "en": "eng"}
DIGIT_CONFIG = "--psm 7 -c tessedit_char_whitelist=0123456789VX/"
PEOPLE_PER_FONT = 10
FONT_SIZE = 56


def render_line(text, font_path):
    font = ImageFont.truetype(str(font_path), FONT_SIZE, layout_engine=ImageFont.Layout.RAQM)
    left, top, right, bottom = font.getbbox(text)
    image = Image.new("RGB", (right - left + 80, bottom - top + 80), "white")
    ImageDraw.Draw(image).text((40 - left, 40 - top), text, font=font, fill="black")
    return image


def read_line(image, language, config="--psm 7"):
    return pytesseract.image_to_string(image, lang=language, config=config).strip()


def main():
    print(f"{'font':<20}{'field':<10}{'exact':>8}{'char errors':>14}")
    for language, fonts in FONTS.items():
        for font_name, font_path in fonts.items():
            rng = random.Random(42)
            people = [make_person(rng, language) for _ in range(PEOPLE_PER_FONT)]
            examples = []
            for field in ("full_name", "address", "nic", "date_of_birth"):
                is_digits = field in ("nic", "date_of_birth")
                exact = errors = characters = 0
                for person in people:
                    truth = person[field]
                    image = render_line(truth, font_path)
                    if is_digits:
                        got = read_line(image, "eng", DIGIT_CONFIG)
                    else:
                        got = read_line(image, TEXT_LANGUAGE[language])
                    exact += got == truth
                    errors += Levenshtein.distance(got, truth)
                    characters += len(truth)
                    if got != truth and len(examples) < 2:
                        examples.append((truth, got))
                print(f"{font_name:<20}{field:<10}{exact:>5}/{PEOPLE_PER_FONT}"
                      f"{100 * errors / characters:>13.1f}%")
            for truth, got in examples:
                print(f"    wrote: {truth}\n    read:  {got}")
            print()


if __name__ == "__main__":
    main()
