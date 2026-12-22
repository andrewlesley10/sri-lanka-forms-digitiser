"""Photo to editable field values. No labels or file names are used for inference."""

from digitiser.datagen.template import FIELDS
from digitiser.pipeline.cleanup import PhotoError, straighten
from digitiser.pipeline.confidence import THRESHOLD, score
from digitiser.pipeline.digits import read_digits
from digitiser.pipeline.extract import crop, read_request_type, read_text
from digitiser.pipeline.normalise import normalise
from digitiser.pipeline.validate import validate


def read_fields(page):
    readings = {}
    values = {}
    for field, spec in FIELDS.items():
        candidate = None
        if field == "request_type":
            raw, confidence = read_request_type(page)
        else:
            image = crop(page, spec["box"])
            raw, confidence, first = read_text(image, field)
            if spec["type"] in ("digits", "date"):
                candidate = read_digits(image, field)
            elif field == "address" and first and raw.split()[0].endswith(","):
                number = read_digits(crop(image, first, margin=0), field)
                if number:
                    candidate = normalise(field, number + raw[raw.index(","):])[0]
        value, swapped = normalise(field, raw)
        if candidate and candidate != value:
            value, swapped = candidate, True
        values[field] = value
        readings[field] = {"value": value, "raw": raw, "swapped": swapped,
                           "confidence": confidence}

    for field, problems in validate(values).items():
        item = readings[field]
        confidence = score(item["confidence"], item["swapped"], problems)
        item.update(confidence=confidence, flagged=confidence < THRESHOLD, problems=problems)
    return readings


def run_pipeline(image, *, return_page=False):
    result = straighten(image)
    if not result.success:
        raise PhotoError("Could not find the form. Please retake the photo with the whole page visible.")
    fields = read_fields(result.image)
    return (fields, result.image) if return_page else fields
