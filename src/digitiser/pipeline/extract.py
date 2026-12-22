"""Read only the writable interiors of the known fields."""

from functools import lru_cache

import numpy as np
import pytesseract

from digitiser.datagen.template import FIELDS


class OcrError(RuntimeError):
    """Tesseract is missing, failed, or timed out."""


@lru_cache(maxsize=1)
def check_languages():
    # Tesseract can silently continue with just one language if a pack is missing.
    try:
        missing = {"eng", "sin"} - set(pytesseract.get_languages())
    except OSError as exc:
        raise OcrError("Install Tesseract and its eng and sin language packs.") from exc
    if missing:
        raise OcrError("Missing Tesseract language packs: " + ", ".join(sorted(missing)))


def crop(page, box, margin=10):
    x, y, w, h = box
    return page[y + margin:y + h - margin, x + margin:x + w - margin]


def read_request_type(page):
    scores = []
    for option in FIELDS["request_type"]["options"]:
        interior = crop(page, option["box"], margin=9)
        scores.append((float(np.mean(interior < 155)), option["value"]))
    scores.sort(reverse=True)
    best, choice = scores[0]
    second = scores[1][0]
    if best < 0.06 or second >= 0.06:
        return "", 0.0
    return choice, min(1.0, (best - second) / 0.14)


def read_text(image, field, language="sin+eng"):
    """Return the text, mean word score and first word's box for the house number."""
    check_languages()
    config = "--psm 6" if field == "address" else "--psm 7"
    if field in ("nic", "date", "date_of_birth"):
        language = "eng"
        allowed = "0123456789VvXx" if field == "nic" else "0123456789/"
        config += f" -c tessedit_char_whitelist={allowed}"
    try:
        data = pytesseract.image_to_data(image, lang=language, config=config,
                                         output_type=pytesseract.Output.DICT, timeout=8)
    except (OSError, RuntimeError) as exc:
        raise OcrError("Could not read text. Check Tesseract and its eng and sin language packs.") from exc
    indices = [i for i, word in enumerate(data["text"]) if word.strip() and float(data["conf"][i]) >= 0]
    text = " ".join(data["text"][i] for i in indices)
    score = sum(float(data["conf"][i]) for i in indices) / max(len(indices), 1) / 100
    box = [data[k][indices[0]] for k in ("left", "top", "width", "height")] if indices else None
    return text, score, box
