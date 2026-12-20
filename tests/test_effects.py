import random

import numpy as np
import pytest

from digitiser.datagen.effects import (LOOK_EFFECTS, MIN_DESK_MARGIN, desk_background, map_points,
                                       tilt, to_array, to_image)

PAGE_WIDTH, PAGE_HEIGHT = 400, 560


@pytest.fixture
def page():
    """A small white page with a black block, standing in for a form."""
    array = np.full((PAGE_HEIGHT, PAGE_WIDTH, 3), 255, dtype=np.uint8)
    array[100:160, 60:340] = 0
    return array


@pytest.fixture
def on_desk(page):
    return desk_background(page, random.Random(1), 0.5)[0]


@pytest.mark.parametrize("name", sorted(LOOK_EFFECTS))
@pytest.mark.parametrize("strength", [0.0, 0.5, 1.0])
def test_look_effects_keep_size_and_type(on_desk, name, strength):
    result = LOOK_EFFECTS[name](on_desk, random.Random(2), strength)
    assert result.shape == on_desk.shape
    assert result.dtype == np.uint8


@pytest.mark.parametrize("name", sorted(LOOK_EFFECTS))
def test_look_effects_do_not_change_their_input(on_desk, name):
    before = on_desk.copy()
    LOOK_EFFECTS[name](on_desk, random.Random(2), 1.0)
    assert np.array_equal(on_desk, before)


@pytest.mark.parametrize("name", sorted(LOOK_EFFECTS))
def test_look_effects_are_repeatable(on_desk, name):
    first = LOOK_EFFECTS[name](on_desk, random.Random(9), 0.8)
    second = LOOK_EFFECTS[name](on_desk, random.Random(9), 0.8)
    assert np.array_equal(first, second)


@pytest.mark.parametrize("name", sorted(LOOK_EFFECTS))
def test_stronger_means_further_from_the_original(on_desk, name):
    def difference(strength):
        result = LOOK_EFFECTS[name](on_desk, random.Random(4), strength)
        return np.abs(result.astype(int) - on_desk.astype(int)).mean()

    assert difference(1.0) > difference(0.1)


def test_low_light_makes_the_picture_darker(on_desk):
    darker = LOOK_EFFECTS["low_light"](on_desk, random.Random(1), 1.0)
    assert darker.mean() < on_desk.mean() * 0.7


def test_desk_background_adds_a_margin_on_every_side(page):
    for seed in range(20):
        canvas, matrix = desk_background(page, random.Random(seed), 1.0)
        (left, top), = map_points(matrix, [(0, 0)])
        right = canvas.shape[1] - left - PAGE_WIDTH
        bottom = canvas.shape[0] - top - PAGE_HEIGHT
        assert min(left, top, right, bottom) >= MIN_DESK_MARGIN


def test_desk_background_matrix_says_where_the_page_is(page):
    canvas, matrix = desk_background(page, random.Random(3), 0.5)
    (left, top), = map_points(matrix, [(0, 0)])
    left, top = int(left), int(top)
    assert np.array_equal(canvas[top:top + PAGE_HEIGHT, left:left + PAGE_WIDTH], page)
    # Just outside the page is desk, which is never white.
    assert canvas[top - 5, left - 5].max() < 220


def test_tilt_keeps_the_whole_page_in_the_picture(page):
    for seed in range(30):
        rng = random.Random(seed)
        canvas, to_desk = desk_background(page, rng, 0.0)  # narrowest margins
        tilted, to_tilted = tilt(canvas, rng, 1.0)         # strongest tilt
        corners = map_points(to_tilted @ to_desk,
                             [(0, 0), (PAGE_WIDTH, 0), (PAGE_WIDTH, PAGE_HEIGHT), (0, PAGE_HEIGHT)])
        height, width = tilted.shape[:2]
        assert tilted.shape == canvas.shape
        assert corners[:, 0].min() >= 0 and corners[:, 0].max() <= width
        assert corners[:, 1].min() >= 0 and corners[:, 1].max() <= height


def test_tilt_matrix_says_where_a_point_ends_up(page):
    rng = random.Random(5)
    canvas, to_desk = desk_background(page, rng, 0.5)
    tilted, to_tilted = tilt(canvas, rng, 1.0)
    # The middle of the black block must still be black after the move.
    (x, y), = map_points(to_tilted @ to_desk, [(200, 130)])
    assert tilted[int(round(y)), int(round(x))].max() < 60
    # A point on the white part of the page must still be white.
    (x, y), = map_points(to_tilted @ to_desk, [(200, 400)])
    assert tilted[int(round(y)), int(round(x))].min() > 200


def test_tilt_at_zero_strength_changes_nothing(on_desk):
    tilted, matrix = tilt(on_desk, random.Random(1), 0.0)
    assert np.array_equal(tilted, on_desk)
    assert np.allclose(matrix, np.eye(3))


def test_array_and_image_conversion_round_trips(page):
    assert np.array_equal(to_array(to_image(page)), page)


# --- apply_effects: the random mix ------------------------------------------

from digitiser.datagen.effects import CHANCE, apply_effects  # noqa: E402


def test_mix_always_has_desk_tilt_and_jpeg(page):
    for seed in range(30):
        _, details = apply_effects(page, random.Random(seed))
        assert {"desk_background", "tilt", "jpeg"} <= set(details["effects"])
        assert set(details["effects"]) <= {"desk_background", "tilt", "jpeg"} | set(CHANCE)
        assert all(0.0 <= strength <= 1.0 for strength in details["effects"].values())


def test_mix_uses_every_optional_effect_sometimes_but_not_always(page):
    counts = dict.fromkeys(CHANCE, 0)
    for seed in range(200):
        for name in apply_effects(page, random.Random(seed))[1]["effects"]:
            if name in counts:
                counts[name] += 1
    for name, count in counts.items():
        assert 0 < count < 200, name


def test_mix_is_repeatable(page):
    first_photo, first = apply_effects(page, random.Random(21))
    second_photo, second = apply_effects(page, random.Random(21))
    assert first == second
    assert first_photo.tobytes() == second_photo.tobytes()


def test_mix_reports_page_corners_inside_the_photo(page):
    for seed in range(30):
        photo, details = apply_effects(page, random.Random(seed))
        assert list(photo.size) == details["image_size"]
        width, height = photo.size
        for x, y in details["page_corners"]:
            assert 0 <= x <= width and 0 <= y <= height


def test_mix_without_tilt_leaves_the_page_square(page):
    for seed in range(10):
        _, details = apply_effects(page, random.Random(seed), with_tilt=False)
        assert "tilt" not in details["effects"]
        (x1, y1), (x2, y2), (x3, y3), (x4, y4) = details["page_corners"]
        assert y1 == y2 and y3 == y4 and x1 == x4 and x2 == x3
        assert x2 - x1 == PAGE_WIDTH and y3 - y1 == PAGE_HEIGHT


def test_mix_accepts_a_pil_image(page):
    photo, _ = apply_effects(to_image(page), random.Random(1))
    assert photo.mode == "RGB"
