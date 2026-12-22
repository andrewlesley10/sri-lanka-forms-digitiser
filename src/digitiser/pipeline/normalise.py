"""Keep human edits distinct from automatic corrections to OCR output."""

import unicodedata


def clean(text):
    text = text.replace("\u200c", "").replace("\u200d", "")
    return unicodedata.normalize("NFC", " ".join(text.split()))


def normalise(field, text):
    """Return the tidied OCR value and whether a character was guessed."""
    value = clean(text)
    if field == "nic":
        value = value.replace(" ", "").upper()
        corrected = value.translate(str.maketrans("OILSB", "01158"))
        return corrected, corrected != value
    if field in ("date_of_birth", "date"):
        value = value.replace(" ", "")
    return value, False
