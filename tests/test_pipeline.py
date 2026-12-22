import io
import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from digitiser.datagen.template import FIELDS, PAGE_HEIGHT, PAGE_WIDTH, TEMPLATE_DIR
from digitiser.pipeline import run_pipeline
from digitiser.pipeline.cleanup import PAGE, PhotoError, read_photo, straighten
from digitiser.pipeline.extract import read_request_type

SAMPLE = Path(__file__).resolve().parents[1] / "data/sample"


def label(number):
    return json.loads((SAMPLE / "labels" / f"{number}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("number", ["000008", "000001"])
def test_photo_to_fields(number):
    truth = label(number)
    result = run_pipeline(read_photo(SAMPLE / "images" / f"{number}.jpg"))
    assert result.keys() == FIELDS.keys()
    for field in ("nic", "date_of_birth", "date", "request_type"):
        assert result[field]["value"] == truth[field]
    for item in result.values():
        assert 0 <= item["confidence"] <= 1
        if item["problems"]:
            assert item["flagged"]


def test_tilt_is_undone():
    result = straighten(read_photo(SAMPLE / "images/000000.jpg"))
    assert result.method == "outline"
    corners = np.float32([label("000000")["page_corners"]])
    mapped = cv2.perspectiveTransform(corners, result.transform)
    assert np.max(np.abs(mapped - PAGE)) < 10
    assert result.image.shape == (PAGE_HEIGHT, PAGE_WIDTH)


def test_fallback_for_cropped_page():
    page = read_photo(TEMPLATE_DIR / "blank.png")
    assert straighten(page[40:-80, 45:-60]).method == "fallback"


def test_bad_photo_and_unrelated_page():
    with pytest.raises(PhotoError):
        read_photo(io.BytesIO(b"not an image"))
    photo = np.zeros((1200, 900, 3), dtype=np.uint8)
    photo[100:1100, 100:800] = 255
    with pytest.raises(PhotoError, match="retake"):
        run_pipeline(photo)


def test_read_one_or_ambiguous_ticks():
    page = cv2.imread(str(TEMPLATE_DIR / "blank.png"), cv2.IMREAD_GRAYSCALE)
    assert read_request_type(page) == ("", 0)
    for index in (1, 3):
        x, y, w, h = FIELDS["request_type"]["options"][index]["box"]
        cv2.line(page, (x + 10, y + 10), (x + w - 10, y + h - 10), 0, 7)
        if index == 1:
            assert read_request_type(page)[0] == "education"
    assert read_request_type(page) == ("", 0)
