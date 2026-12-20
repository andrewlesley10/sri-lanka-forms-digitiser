import random

import pytest

from digitiser.datagen.person import make_person
from digitiser.datagen.render import ANSWER_FIELDS, FILL_FONTS, blank_form, render_form, split_address
from digitiser.datagen.template import FIELDS, PAGE_HEIGHT, PAGE_WIDTH


def render(seed, language):
    rng = random.Random(seed)
    person = make_person(rng, language)
    image, answer_key = render_form(person, rng)
    return person, image, answer_key


@pytest.mark.parametrize("language", ["en", "si"])
def test_form_is_page_sized_and_key_holds_the_true_values(language):
    person, image, answer_key = render(3, language)
    assert image.size == (PAGE_WIDTH, PAGE_HEIGHT)
    for name in ANSWER_FIELDS:
        assert answer_key[name] == person[name]
    assert answer_key["language"] == language
    assert answer_key["font"] in FILL_FONTS[language]


def test_same_seed_gives_the_same_image():
    _, first, first_key = render(8, "si")
    _, second, second_key = render(8, "si")
    assert first.tobytes() == second.tobytes()
    assert first_key == second_key


@pytest.mark.parametrize("language", ["en", "si"])
def test_nothing_is_drawn_outside_the_field_boxes(language):
    # Blank out every field box on both images. What is left must be identical,
    # which proves no text or tick spilled over a border.
    blank = blank_form()
    for seed in range(40):
        _, image, _ = render(seed, language)
        filled, empty = image.copy(), blank.copy()
        for field in FIELDS.values():
            x, y, width, height = field["box"]
            for picture in (filled, empty):
                picture.paste("white", (x, y, x + width, y + height))
        assert filled.tobytes() == empty.tobytes(), f"seed {seed} drew outside a box"


def test_only_the_chosen_tick_box_is_marked():
    blank = blank_form()
    for seed in range(20):
        person, image, _ = render(seed, "en")
        for option in FIELDS["request_type"]["options"]:
            x, y, width, height = option["box"]
            # Look just inside the printed border.
            area = (x + 6, y + 6, x + width - 6, y + height - 6)
            changed = image.crop(area).tobytes() != blank.crop(area).tobytes()
            assert changed == (option["value"] == person["request_type"])


def test_address_splits_after_the_street():
    assert split_address("45, Temple Road, Kandy") == ["45, Temple Road,", "Kandy"]
    assert split_address("Kandy") == ["Kandy"]
