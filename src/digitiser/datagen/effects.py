"""Effects that make a clean form look like a phone photo.

Every effect takes an image, a random generator and a strength from 0 to 1,
and returns a new image. Images are numpy arrays of shape (height, width, 3)
in RGB order with values 0 to 255. Use to_array and to_image to convert.

Two effects move the page: desk_background and tilt. Those two return the
image and a 3 x 3 matrix that maps a point on the clean form to where it
ends up, so the true position of the page is always known.

See each effect on its own at a weak and a strong setting with:

    python -m digitiser.datagen.effects --out data/effects_trial
"""

import argparse
import math
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

# Desk colours, RGB: dark wood, light wood, grey, dark green, near black.
DESK_COLOURS = [(92, 64, 44), (150, 116, 84), (110, 112, 116), (52, 74, 62), (40, 40, 44)]

# The desk margin is always at least this wide, and tilt never moves a corner
# further than MAX_TILT_SHIFT, so the whole page stays in the picture.
MIN_DESK_MARGIN = 180
MAX_TILT_SHIFT = 150


def to_array(image):
    """PIL image to numpy array."""
    return np.asarray(image.convert("RGB"), dtype=np.uint8).copy()


def to_image(array):
    """numpy array to PIL image."""
    return Image.fromarray(array)


def numpy_rng(rng):
    """A numpy random generator seeded from the Python one, for noise."""
    return np.random.default_rng(rng.getrandbits(32))


def clip(array):
    return np.clip(array, 0, 255).astype(np.uint8)


def map_points(matrix, points):
    """Apply a 3 x 3 matrix to a list of (x, y) points."""
    points = np.asarray(points, dtype=np.float64).reshape(-1, 1, 2)
    return cv2.perspectiveTransform(points, matrix).reshape(-1, 2)


# --- Effects that move the page -------------------------------------------

def desk_background(image, rng, strength):
    """Put the page on a larger desk-coloured canvas.

    The pipeline finds the form by looking for the edge of the paper, so
    every photo needs something around the page. A higher strength gives
    wider and more uneven margins. Returns the image and its matrix.
    """
    height, width = image.shape[:2]
    extra = int(60 + 260 * strength)
    left, right, top, bottom = (MIN_DESK_MARGIN + rng.randint(0, extra) for _ in range(4))
    canvas_height, canvas_width = height + top + bottom, width + left + right

    colour = np.array(rng.choice(DESK_COLOURS), dtype=np.float32)
    noise = numpy_rng(rng)
    # Slow changes in shade, like wood grain or uneven light, plus fine grain.
    coarse = noise.normal(0, 10, (canvas_height // 64 + 2, canvas_width // 64 + 2)).astype(np.float32)
    coarse = cv2.resize(coarse, (canvas_width, canvas_height), interpolation=cv2.INTER_CUBIC)
    fine = noise.normal(0, 4, (canvas_height, canvas_width)).astype(np.float32)
    canvas = clip(colour[None, None, :] + (coarse + fine)[:, :, None])

    canvas[top:top + height, left:left + width] = image
    matrix = np.array([[1, 0, left], [0, 1, top], [0, 0, 1]], dtype=np.float64)
    return canvas, matrix


def tilt(image, rng, strength):
    """Change the viewpoint, as if the phone was not held flat over the page.

    Four points near the corners of the picture are stretched out to the
    corners, each by a different random amount. Nothing outside the picture
    is ever needed, so no empty areas appear. Returns the image and its matrix.

    Use this after desk_background: the desk margin is what gets cropped.
    """
    height, width = image.shape[:2]
    shift = MAX_TILT_SHIFT * strength
    corners = np.float32([[0, 0], [width, 0], [width, height], [0, height]])
    inward = np.float32([[1, 1], [-1, 1], [-1, -1], [1, -1]])
    moved = corners + inward * np.float32(
        [[rng.uniform(0, shift), rng.uniform(0, shift)] for _ in range(4)])

    matrix = cv2.getPerspectiveTransform(moved, corners)
    tilted = cv2.warpPerspective(image, matrix, (width, height), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_REPLICATE)
    return tilted, matrix.astype(np.float64)


# --- Effects that change how the picture looks -----------------------------

def blur(image, rng, strength):
    """Out-of-focus blur, or motion blur from a moving hand."""
    if strength <= 0:
        return image.copy()
    if rng.random() < 0.5:
        sigma = 0.4 + 2.2 * strength
        return cv2.GaussianBlur(image, (0, 0), sigma)

    # Longer smears than this made digits unreadable even by eye.
    length = max(3, int(3 + 9 * strength)) | 1  # odd number of pixels
    kernel = np.zeros((length, length), dtype=np.float32)
    kernel[length // 2, :] = 1.0
    turn = cv2.getRotationMatrix2D((length / 2 - 0.5, length / 2 - 0.5), rng.uniform(0, 180), 1.0)
    kernel = cv2.warpAffine(kernel, turn, (length, length))
    kernel /= kernel.sum()
    return cv2.filter2D(image, -1, kernel)


def shadow(image, rng, strength):
    """A soft shadow across part of the picture, like a hand or the phone."""
    height, width = image.shape[:2]
    angle = rng.uniform(0, 2 * math.pi)
    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    # Distance of every pixel from a line through a random point.
    centre_x, centre_y = rng.uniform(0.25, 0.75) * width, rng.uniform(0.25, 0.75) * height
    distance = (xs - centre_x) * math.cos(angle) + (ys - centre_y) * math.sin(angle)
    softness = rng.uniform(0.05, 0.25) * max(height, width)
    in_shadow = 1.0 / (1.0 + np.exp(-distance / softness))
    factor = 1.0 - 0.6 * strength * in_shadow
    return clip(image.astype(np.float32) * factor[:, :, None])


def low_light(image, rng, strength):
    """Darker, flatter and slightly yellow, like a dim room."""
    pixels = image.astype(np.float32)
    brightness = 1.0 - 0.5 * strength
    contrast = 1.0 - 0.35 * strength
    pixels = (pixels - 128.0) * contrast + 128.0
    pixels *= brightness
    warmth = rng.uniform(0, 0.12) * strength
    pixels *= np.float32([1.0, 1.0 - warmth / 2, 1.0 - warmth])
    return clip(pixels)


def noise(image, rng, strength):
    """Grain from the phone's camera sensor."""
    sigma = 1.0 + 15.0 * strength
    grain = numpy_rng(rng).normal(0, sigma, image.shape).astype(np.float32)
    return clip(image.astype(np.float32) + grain)


def crease(image, rng, strength):
    """One or two fold lines: a thin dark line with different shade each side."""
    height, width = image.shape[:2]
    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    change = np.zeros((height, width), dtype=np.float32)

    for _ in range(rng.choice([1, 1, 2])):
        # Folds run roughly across or roughly down the page.
        angle = rng.choice([0, math.pi / 2]) + rng.uniform(-0.12, 0.12)
        centre_x, centre_y = rng.uniform(0.3, 0.7) * width, rng.uniform(0.3, 0.7) * height
        distance = (xs - centre_x) * math.sin(angle) - (ys - centre_y) * math.cos(angle)
        line = np.exp(-(distance / rng.uniform(1.5, 3.0)) ** 2)
        shade = np.tanh(distance / rng.uniform(25, 60))
        change += -(15 + 55 * strength) * line + (4 + 14 * strength) * shade * rng.choice([-1, 1])

    return clip(image.astype(np.float32) + change[:, :, None])


def jpeg(image, rng, strength):
    """Save as a JPEG and load it back. Strength 0 is quality 90, strength 1 is 30."""
    quality = int(round(90 - 60 * strength))
    ok, encoded = cv2.imencode(".jpg", cv2.cvtColor(image, cv2.COLOR_RGB2BGR),
                               [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("JPEG encoding failed")
    return cv2.cvtColor(cv2.imdecode(encoded, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


MOVING_EFFECTS = {"desk_background": desk_background, "tilt": tilt}
LOOK_EFFECTS = {"blur": blur, "shadow": shadow, "low_light": low_light,
                "noise": noise, "crease": crease, "jpeg": jpeg}


# How often each optional effect is used. The desk background, tilt and JPEG
# compression are on every photo.
CHANCE = {"crease": 0.3, "shadow": 0.5, "low_light": 0.4, "blur": 0.5, "noise": 0.6}


def random_strength(rng):
    """A strength between 0.05 and 1, more often mild than severe."""
    return round(rng.triangular(0.05, 1.0, 0.3), 3)


def apply_effects(image, rng, with_tilt=True):
    """Turn a clean form into something like a phone photo.

    Takes a PIL image or an array and returns a PIL image and a dictionary:

        effects       the name and strength of every effect that was used
        page_corners  where the four corners of the page ended up, in the
                      order top-left, top-right, bottom-right, bottom-left
        image_size    width and height of the photo

    The effects are applied in the order they happen to a real photo: the
    paper is creased, it lies on a desk, the phone looks at it from an angle
    in uneven light, the lens blurs, the sensor adds grain, and the phone
    saves a JPEG.

    with_tilt=False leaves the page square to the camera, for testing the
    reading of text separately from the straightening.
    """
    array = image if isinstance(image, np.ndarray) else to_array(image)
    page_height, page_width = array.shape[:2]
    used = {}

    def maybe(name, effect, picture):
        if rng.random() < CHANCE[name]:
            used[name] = random_strength(rng)
            return effect(picture, rng, used[name])
        return picture

    array = maybe("crease", crease, array)

    used["desk_background"] = round(rng.uniform(0.0, 1.0), 3)
    array, matrix = desk_background(array, rng, used["desk_background"])

    if with_tilt:
        used["tilt"] = round(rng.uniform(0.1, 1.0), 3)
        array, tilt_matrix = tilt(array, rng, used["tilt"])
        matrix = tilt_matrix @ matrix

    array = maybe("shadow", shadow, array)
    array = maybe("low_light", low_light, array)
    array = maybe("blur", blur, array)
    array = maybe("noise", noise, array)

    used["jpeg"] = round(rng.uniform(0.0, 1.0), 3)
    array = jpeg(array, rng, used["jpeg"])

    corners = map_points(matrix, [(0, 0), (page_width, 0),
                                  (page_width, page_height), (0, page_height)])
    details = {
        "effects": used,
        "page_corners": [[round(float(x), 1), round(float(y), 1)] for x, y in corners],
        "image_size": [array.shape[1], array.shape[0]],
    }
    return to_image(array), details


def main():
    import json

    from digitiser.datagen.person import make_person
    from digitiser.datagen.render import render_form

    parser = argparse.ArgumentParser(
        description="Save each effect on its own, weak and strong, or a set of mixed photos.")
    parser.add_argument("--out", type=Path, default=Path("data/effects_trial"))
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--mix", type=int, default=0,
                        help="save this many photos with a random mix of effects instead")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if args.mix:
        for index in range(args.mix):
            rng = random.Random(args.seed + index)
            form, answer_key = render_form(make_person(rng, "en" if index % 2 == 0 else "si"), rng)
            photo, details = apply_effects(form, rng)
            answer_key.update(details)
            photo.save(args.out / f"mix_{index:03d}.jpg", quality=95)
            (args.out / f"mix_{index:03d}.json").write_text(
                json.dumps(answer_key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"mix_{index:03d}  {details['effects']}")
        print(f"Saved {args.mix} mixed photos to {args.out}")
        return

    rng = random.Random(args.seed)
    form, _ = render_form(make_person(rng, "si"), rng)
    clean = to_array(form)
    on_desk, _ = desk_background(clean, random.Random(args.seed), 0.3)
    to_image(on_desk).save(args.out / "desk_background.jpg", quality=92)

    for strength in (0.3, 1.0):
        tilted, _ = tilt(on_desk, random.Random(args.seed), strength)
        to_image(tilted).save(args.out / f"tilt_{strength}.jpg", quality=92)
        for name, effect in LOOK_EFFECTS.items():
            result = effect(on_desk, random.Random(args.seed), strength)
            to_image(result).save(args.out / f"{name}_{strength}.jpg", quality=92)
    print(f"Saved each effect at strength 0.3 and 1.0 to {args.out}")


if __name__ == "__main__":
    main()
