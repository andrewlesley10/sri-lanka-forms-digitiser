"""Fill the blank form with one made-up person's details.

The result is a clean image, as if the form had been filled in and scanned
perfectly. The phone-photo effects are added afterwards, in effects.py.

Save a few clean forms to look at with:

    python -m digitiser.datagen.render --n 10 --out data/clean_trial
"""

import argparse
import json
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from digitiser.datagen.person import make_person
from digitiser.datagen.template import FIELDS, FONT_DIR, TEMPLATE_DIR

# The fonts a form can be filled in with, by language of the name and address.
FILL_FONTS = {
    "en": {
        "Noto Sans": FONT_DIR / "noto-sans" / "NotoSans-Variable.ttf",
        "Caveat": FONT_DIR / "caveat" / "Caveat-Variable.ttf",
        "Kalam": FONT_DIR / "kalam" / "Kalam-Regular.ttf",
        "Patrick Hand": FONT_DIR / "patrick-hand" / "PatrickHand-Regular.ttf",
    },
    "si": {
        "Noto Sans Sinhala": FONT_DIR / "noto-sans-sinhala" / "NotoSansSinhala-Variable.ttf",
        "Abhaya Libre": FONT_DIR / "abhaya-libre" / "AbhayaLibre-Regular.ttf",
    },
}

INKS = {"black": (25, 25, 25), "blue": (20, 40, 130)}

ANSWER_FIELDS = ("full_name", "nic", "date_of_birth", "address", "request_type", "date")

# Space kept clear between the text and the printed box border.
PADDING = 14
# Fonts draw at very different sizes for the same point size, so the size is
# set by how tall the digit 0 comes out, in pixels.
DIGIT_HEIGHT_RANGE = (34, 44)
MIN_FONT_SIZE = 16
LINE_HEIGHT = 110  # one writing line; the address box holds two


@lru_cache(maxsize=None)
def load_font(path, size):
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)


@lru_cache(maxsize=None)
def blank_form():
    return Image.open(TEMPLATE_DIR / "blank.png").convert("RGB")


def size_for_digit_height(font_path, digit_height):
    """The font size at which the digit 0 is digit_height pixels tall."""
    left, top, right, bottom = load_font(font_path, 100).getbbox("0")
    return round(digit_height * 100 / (bottom - top))


def fit_font(draw, text, font_path, size, max_width, max_height):
    """Shrink the font until the text fits. Returns the font and its size."""
    while True:
        font = load_font(font_path, size)
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        if (right - left <= max_width and bottom - top <= max_height) or size <= MIN_FONT_SIZE:
            return font, size
        size -= 2


def draw_line(draw, text, area, font_path, size, ink, rng):
    """Write one line of text inside area (x, y, width, height)."""
    x, y, width, height = area
    inner_width, inner_height = width - 2 * PADDING, height - 2 * PADDING
    font, size = fit_font(draw, text, font_path, size, inner_width, inner_height)
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    text_width, text_height = right - left, bottom - top

    # Start near the left edge and near the vertical middle, but never so far
    # off that the text crosses the border.
    spare_x = inner_width - text_width
    spare_y = inner_height - text_height
    offset_x = rng.uniform(0, min(40, spare_x))
    offset_y = spare_y / 2 + rng.uniform(-1, 1) * min(8, spare_y / 2)

    draw.text((x + PADDING + offset_x - left, y + PADDING + offset_y - top),
              text, font=font, fill=ink)
    return size


def split_address(address):
    """Break an address into two lines after the street."""
    head, _, town = address.rpartition(", ")
    return [head + ",", town] if head else [address]


def draw_tick(draw, box, ink, rng):
    """Mark a tick box with a tick or a cross, drawn slightly unevenly."""
    x, y, width, height = box

    def point(fx, fy):
        return (x + width * fx + rng.uniform(-3, 3), y + height * fy + rng.uniform(-3, 3))

    mark = rng.choice(["tick", "cross"])
    if mark == "tick":
        draw.line([point(0.18, 0.55), point(0.42, 0.82), point(0.86, 0.16)],
                  fill=ink, width=6, joint="curve")
    else:
        draw.line([point(0.18, 0.18), point(0.82, 0.82)], fill=ink, width=6)
        draw.line([point(0.82, 0.18), point(0.18, 0.82)], fill=ink, width=6)
    return mark


def render_form(person, rng):
    """Draw a person's details onto the blank form.

    Returns the image and its answer key. One font, one ink and one base text
    size are used for the whole form, because one person fills in one form.
    """
    image = blank_form().copy()
    draw = ImageDraw.Draw(image)

    font_name = rng.choice(sorted(FILL_FONTS[person["language"]]))
    font_path = FILL_FONTS[person["language"]][font_name]
    ink_name = rng.choice(sorted(INKS))
    ink = INKS[ink_name]
    base_size = size_for_digit_height(font_path, rng.uniform(*DIGIT_HEIGHT_RANGE))

    for name in ("full_name", "nic", "date_of_birth", "date"):
        size = round(base_size * rng.uniform(0.95, 1.05))
        draw_line(draw, person[name], FIELDS[name]["box"], font_path, size, ink, rng)

    x, y, width, height = FIELDS["address"]["box"]
    for index, line in enumerate(split_address(person["address"])):
        size = round(base_size * rng.uniform(0.95, 1.05))
        draw_line(draw, line, (x, y + index * LINE_HEIGHT, width, LINE_HEIGHT),
                  font_path, size, ink, rng)

    option = next(option for option in FIELDS["request_type"]["options"]
                  if option["value"] == person["request_type"])
    mark = draw_tick(draw, option["box"], ink, rng)

    answer_key = {name: person[name] for name in ANSWER_FIELDS}
    answer_key.update({
        "language": person["language"],
        "font": font_name,
        "ink": ink_name,
        "mark": mark,
    })
    return image, answer_key


def main():
    parser = argparse.ArgumentParser(description="Save a few clean filled-in forms.")
    parser.add_argument("--n", type=int, default=10, help="how many forms to make")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, default=Path("data/clean_trial"))
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    for index in range(args.n):
        rng = random.Random(args.seed + index)
        person = make_person(rng, "en" if index % 2 == 0 else "si")
        image, answer_key = render_form(person, rng)
        image.save(args.out / f"{index:03d}.png")
        (args.out / f"{index:03d}.json").write_text(
            json.dumps(answer_key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{index:03d}  {answer_key['font']:<18} {answer_key['full_name']}")
    print(f"Saved {args.n} forms to {args.out}")


if __name__ == "__main__":
    main()
