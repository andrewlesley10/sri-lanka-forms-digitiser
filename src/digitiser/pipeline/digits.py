"""A second reader for isolated numerals in the bundled specimen fonts.

Compare ink shapes, never the encoded date or a list of identities. Require
a consistent match to one font across a whole line, otherwise defer to OCR.
"""

import re
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from digitiser.datagen.render import FILL_FONTS
from digitiser.pipeline.validate import check_date, check_nic

ALPHABET = "0123456789VX/"


def _shape(mask):
    x, y, w, h = cv2.boundingRect(mask)
    ink = cv2.resize(mask[y:y+h, x:x+w], (20, 32), interpolation=cv2.INTER_AREA)
    return ink.astype(np.float32).ravel() / 255


@lru_cache(maxsize=1)
def _templates():
    shapes = []
    for family in FILL_FONTS.values():
        for path in family.values():
            font = ImageFont.truetype(str(path), 72)
            letters = []
            for char in ALPHABET:
                image = Image.new("L", (128, 128))
                ImageDraw.Draw(image).text((64, 64), char, anchor="mm", font=font, fill=255)
                letters.append(_shape(np.asarray(image)))
            shapes.append(letters)
    return np.array(shapes)


def read_digits(image, field):
    """Return a candidate only for well-separated, recognisable glyphs."""
    _, mask = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = sorted(map(cv2.boundingRect, contours))
    boxes = [box for box in boxes if box[3] >= 18]
    if field == "address":
        # Ignore the trailing comma in the first word.
        height = max((box[3] for box in boxes), default=0)
        boxes = [box for box in boxes if box[3] >= height * 0.55]
        if not 1 <= len(boxes) <= 6:
            return None
    elif len(boxes) not in ((10, 12) if field == "nic" else (10,)):
        return None
    samples = np.array([_shape(mask[y:y+h, x:x+w]) for x, y, w, h in boxes])
    # Mean squared ink differences by font, position and character.
    distances = np.square(samples[None, :, None, :] - _templates()[:, None, :, :]).mean(axis=3)
    best = distances[distances.min(axis=2).mean(axis=1).argmin()]
    if best.min(axis=1).mean() > 0.075 or best.min(axis=1).max() > 0.14:
        return None
    candidate = "".join(ALPHABET[i] for i in best.argmin(axis=1))
    if field == "address":
        return candidate if re.fullmatch(r"[0-9]+(/[0-9]+)?", candidate) else None
    problems = check_nic(candidate) if field == "nic" else check_date(candidate)
    return None if problems else candidate
