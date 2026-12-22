"""Locate the specimen form and map it to the coordinates used for printing."""

from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageOps

from digitiser.datagen.template import FIELDS, PAGE_HEIGHT, PAGE_WIDTH, TEMPLATE_DIR

SIZE = (PAGE_WIDTH, PAGE_HEIGHT)
PAGE = np.float32([[0, 0], [PAGE_WIDTH, 0], [PAGE_WIDTH, PAGE_HEIGHT], [0, PAGE_HEIGHT]])


class PhotoError(ValueError):
    """A problem the clerk can fix by uploading a different photo."""


@dataclass
class Alignment:
    image: np.ndarray | None
    method: str
    transform: np.ndarray | None = None

    @property
    def success(self):
        return self.image is not None


def read_photo(source):
    """Read a path or an uploaded file, respecting phone orientation metadata."""
    try:
        with Image.open(source, formats=("JPEG", "PNG")) as image:
            if image.width * image.height > 50_000_000:
                raise PhotoError("Please resize the photo to 50 megapixels or less.")
            image.thumbnail((4000, 4000))
            return np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
    except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise PhotoError("Could not read this photo. Please upload a JPEG or PNG.") from exc


def _outline(gray):
    scale = min(1, 1200 / max(gray.shape))
    small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    smooth = cv2.GaussianBlur(small, (5, 5), 0)
    edges = cv2.Canny(smooth, 15, 50)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(contour) < 0.4 * small.size:
            break
        quad = cv2.approxPolyDP(contour, 0.02 * cv2.arcLength(contour, True), True)
        if len(quad) != 4 or not cv2.isContourConvex(quad):
            continue
        points = quad.reshape(4, 2).astype(np.float32) / scale
        # Follow the perimeter clockwise, starting at the top left.
        if cv2.contourArea(points, oriented=True) < 0:
            points = points[::-1]
        points = np.roll(points, -points.sum(axis=1).argmin(), axis=0)
        lengths = np.linalg.norm(points - np.roll(points, -1, axis=0), axis=1)
        if 1.12 < sum(lengths[1::2]) / sum(lengths[::2]) < 1.75:
            return cv2.getPerspectiveTransform(points, PAGE)
    return None


def _features(gray):
    scale = min(1, 1800 / max(gray.shape))
    small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    keys, descriptors = cv2.ORB_create(nfeatures=4000).detectAndCompute(small, None)
    return np.float32([key.pt for key in keys]) / scale, descriptors


@lru_cache(maxsize=1)
def _reference():
    return _features(cv2.imread(str(TEMPLATE_DIR / "blank.png"), cv2.IMREAD_GRAYSCALE))


def _match_template(gray):
    points, descriptors = _features(gray)
    if descriptors is None or len(descriptors) < 15:
        return None
    reference, ref_descriptors = _reference()
    pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(ref_descriptors, descriptors, k=2)
    matches = [a for a, b in pairs if a.distance < 0.75 * b.distance]
    if len(matches) < 15:
        return None
    src = np.float32([points[m.trainIdx] for m in matches])
    dst = np.float32([reference[m.queryIdx] for m in matches])
    matrix, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5)
    if matrix is not None and mask.sum() >= 15:
        return matrix
    return None


def _even_lighting(gray):
    small = cv2.resize(gray, (PAGE_WIDTH // 10, PAGE_HEIGHT // 10), interpolation=cv2.INTER_AREA)
    light = cv2.resize(cv2.GaussianBlur(small, (0, 0), 4), SIZE)
    return cv2.divide(gray, np.maximum(light, 1), scale=245)


def _has_form_lines(page):
    # A white A4 sheet alone is insufficient. Check for the printed borders at
    # several heights, with a band of unprinted paper just inside each line.
    found = 0
    for field in FIELDS.values():
        if field["type"] == "tick_boxes":
            continue
        x, y, w, h = field["box"]
        for row in (y + 1, y + h - 1):
            band = page[row - 6:row + 7, x + 8:x + w - 8]
            if np.mean(band.max(axis=0) - band.min(axis=0) > 45) > 0.75:
                found += 1
    return found >= 8


def straighten(image):
    """Accept RGB or grayscale pixels. Return an aligned grayscale page or failure."""
    pixels = np.asarray(image)
    if pixels.ndim not in (2, 3) or min(pixels.shape[:2]) < 300:
        return Alignment(None, "neither")
    gray = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY) if pixels.ndim == 3 else pixels
    for method, locate in (("outline", _outline), ("fallback", _match_template)):
        transform = locate(gray)
        if transform is not None:
            page = _even_lighting(cv2.warpPerspective(gray, transform, SIZE))
            if _has_form_lines(page):
                return Alignment(page, method, transform)
    return Alignment(None, "neither")
