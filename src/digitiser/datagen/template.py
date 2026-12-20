"""Draw the blank form and record where every field is.

Run it with:

    python -m digitiser.datagen.template            # writes blank.png and template.json
    python -m digitiser.datagen.template --debug    # also writes debug_boxes.png

The layout is our own. It is not a copy of an official form, and the footer
says so, because every image made from it is synthetic test data.
"""

import argparse
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[3]
ASSETS = Path(os.environ.get("DIGITISER_ASSETS", REPO_ROOT / "assets"))
FONT_DIR = ASSETS / "fonts"
TEMPLATE_DIR = ASSETS / "template"

FONT_EN = FONT_DIR / "noto-sans" / "NotoSans-Variable.ttf"
FONT_SI = FONT_DIR / "noto-sans-sinhala" / "NotoSansSinhala-Variable.ttf"

# A4 at 200 DPI.
DPI = 200
PAGE_WIDTH, PAGE_HEIGHT = 1654, 2339

MARGIN = 120
INNER_WIDTH = PAGE_WIDTH - 2 * MARGIN  # 1414
HALF_WIDTH = 660
RIGHT_COLUMN_X = PAGE_WIDTH - MARGIN - HALF_WIDTH  # 874

INK = (0, 0, 0)
GREY = (90, 90, 90)

TITLE = {
    "en": "Application for a Character Certificate",
    "si": "චරිත සහතිකයක් සඳහා ඉල්ලුම් පත්‍රය",
}
FOOTER = "Specimen layout for software testing. Not an official form."

# Every field the pipeline reads. A box is x, y, width, height in pixels,
# measured from the top-left corner of the page.
FIELDS = {
    "full_name": {
        "type": "text",
        "label": {"en": "Full name", "si": "සම්පූර්ණ නම"},
        "box": [MARGIN, 375, INNER_WIDTH, 110],
    },
    "nic": {
        "type": "digits",
        "label": {"en": "NIC number", "si": "ජාතික හැඳුනුම්පත් අංකය"},
        "box": [MARGIN, 595, HALF_WIDTH, 110],
    },
    "date_of_birth": {
        "type": "date",
        "label": {"en": "Date of birth", "si": "උපන් දිනය"},
        "hint": "DD/MM/YYYY",
        "box": [RIGHT_COLUMN_X, 595, HALF_WIDTH, 110],
    },
    "address": {
        "type": "text",
        "lines": 2,
        "label": {"en": "Address", "si": "ලිපිනය"},
        "box": [MARGIN, 815, INNER_WIDTH, 220],
    },
    "request_type": {
        "type": "tick_boxes",
        "label": {"en": "Purpose of request (tick one)", "si": "ඉල්ලීමේ අරමුණ"},
        # The box that surrounds all the options.
        "box": [MARGIN, 1145, INNER_WIDTH, 190],
        "options": [
            {
                "value": "employment",
                "label": {"en": "Employment", "si": "රැකියාව"},
                "box": [MARGIN + 30, 1170, 56, 56],
            },
            {
                "value": "education",
                "label": {"en": "Education", "si": "අධ්‍යාපනය"},
                "box": [RIGHT_COLUMN_X, 1170, 56, 56],
            },
            {
                "value": "banking",
                "label": {"en": "Banking", "si": "බැංකු කටයුතු"},
                "box": [MARGIN + 30, 1255, 56, 56],
            },
            {
                "value": "other",
                "label": {"en": "Other", "si": "වෙනත්"},
                "box": [RIGHT_COLUMN_X, 1255, 56, 56],
            },
        ],
    },
    "date": {
        "type": "date",
        "label": {"en": "Date", "si": "දිනය"},
        "hint": "DD/MM/YYYY",
        "box": [MARGIN, 1445, HALF_WIDTH, 110],
    },
}

SIGNATURE = {
    "label": {"en": "Signature of applicant", "si": "අයදුම්කරුගේ අත්සන"},
    "line": [RIGHT_COLUMN_X, 1555, HALF_WIDTH],  # x, y, width
}


def load_font(path, size, bold=False):
    """Load a font with the shaping engine Sinhala needs."""
    font = ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)
    if bold:
        font.set_variation_by_name("Bold")
    return font


def draw_bilingual(draw, x, y, label, size, bold=False, hint=None):
    """Draw 'English / Sinhala' on one line, each part in its own font."""
    font_en = load_font(FONT_EN, size, bold)
    font_si = load_font(FONT_SI, size, bold)
    font_hint = load_font(FONT_EN, int(size * 0.8))

    # Anchor "ls" puts y on the text baseline, so both scripts sit on one line.
    english = label["en"] + "  /  "
    draw.text((x, y), english, font=font_en, fill=INK, anchor="ls")
    x += draw.textlength(english, font=font_en)
    draw.text((x, y), label["si"], font=font_si, fill=INK, anchor="ls")
    x += draw.textlength(label["si"], font=font_si)
    if hint:
        draw.text((x + 20, y), f"({hint})", font=font_hint, fill=GREY, anchor="ls")


def draw_centred(draw, y, text, font, fill=INK):
    draw.text((PAGE_WIDTH / 2, y), text, font=font, fill=fill, anchor="ms")


def draw_blank_form():
    """Return the blank form as an image."""
    image = Image.new("RGB", (PAGE_WIDTH, PAGE_HEIGHT), "white")
    draw = ImageDraw.Draw(image)

    draw_centred(draw, 150, TITLE["en"], load_font(FONT_EN, 54, bold=True))
    draw_centred(draw, 225, TITLE["si"], load_font(FONT_SI, 46, bold=True))
    draw.line([(MARGIN, 265), (PAGE_WIDTH - MARGIN, 265)], fill=INK, width=3)

    for field in FIELDS.values():
        x, y, width, height = field["box"]
        draw_bilingual(draw, x, y - 18, field["label"], 32, hint=field.get("hint"))

        if field["type"] == "tick_boxes":
            for option in field["options"]:
                ox, oy, ow, oh = option["box"]
                draw.rectangle([ox, oy, ox + ow, oy + oh], outline=INK, width=3)
                draw_bilingual(draw, ox + ow + 22, oy + oh - 14, option["label"], 30)
        else:
            draw.rectangle([x, y, x + width, y + height], outline=INK, width=3)

    line_x, line_y, line_width = SIGNATURE["line"]
    draw.line([(line_x, line_y), (line_x + line_width, line_y)], fill=INK, width=3)
    draw_bilingual(draw, line_x, line_y + 45, SIGNATURE["label"], 28)

    draw_centred(draw, PAGE_HEIGHT - 110, FOOTER, load_font(FONT_EN, 24), fill=GREY)
    return image


def template_data():
    """The description of the form that gets saved as template.json."""
    return {
        "form": "character_certificate_request",
        "dpi": DPI,
        "page": {"width": PAGE_WIDTH, "height": PAGE_HEIGHT},
        "box_format": "x, y, width, height in pixels from the top-left corner",
        "fields": FIELDS,
    }


def draw_debug_boxes(image):
    """Return a copy of the form with every recorded box outlined in red."""
    debug = image.copy()
    draw = ImageDraw.Draw(debug)
    for field in FIELDS.values():
        boxes = [field["box"]] + [option["box"] for option in field.get("options", [])]
        for x, y, width, height in boxes:
            draw.rectangle([x, y, x + width, y + height], outline=(255, 0, 0), width=4)
    return debug


def main():
    parser = argparse.ArgumentParser(description="Draw the blank form template.")
    parser.add_argument("--debug", action="store_true",
                        help="also save debug_boxes.png with every box outlined in red")
    args = parser.parse_args()

    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    image = draw_blank_form()
    image.save(TEMPLATE_DIR / "blank.png", dpi=(DPI, DPI))
    (TEMPLATE_DIR / "template.json").write_text(
        json.dumps(template_data(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {TEMPLATE_DIR / 'blank.png'}")
    print(f"Wrote {TEMPLATE_DIR / 'template.json'}")

    if args.debug:
        draw_debug_boxes(image).save(TEMPLATE_DIR / "debug_boxes.png")
        print(f"Wrote {TEMPLATE_DIR / 'debug_boxes.png'}")


if __name__ == "__main__":
    main()
