import json
from datetime import datetime

from PIL import Image

from digitiser.datagen.generate import generate, make_example
from digitiser.datagen.person import DATE_FORMAT
from digitiser.datagen.render import ANSWER_FIELDS
from digitiser.nic import nic_matches


def test_generate_writes_an_image_and_a_label_for_every_number(tmp_path):
    generate(4, seed=7, out=tmp_path)
    images = sorted(path.name for path in (tmp_path / "images").iterdir())
    labels = sorted(path.name for path in (tmp_path / "labels").iterdir())
    assert images == ["000000.jpg", "000001.jpg", "000002.jpg", "000003.jpg"]
    assert labels == ["000000.json", "000001.json", "000002.json", "000003.json"]


def test_label_describes_its_image(tmp_path):
    generate(2, seed=7, out=tmp_path)
    for name in ("000000", "000001"):
        label = json.loads((tmp_path / "labels" / f"{name}.json").read_text(encoding="utf-8"))
        with Image.open(tmp_path / "images" / f"{name}.jpg") as image:
            assert list(image.size) == label["image_size"]
        assert label["id"] == name
        assert label["seed"] == 7
        for field in ANSWER_FIELDS:
            assert label[field]
        for extra in ("language", "font", "ink", "effects", "page_corners"):
            assert extra in label
        dob = datetime.strptime(label["date_of_birth"], DATE_FORMAT).date()
        assert nic_matches(label["nic"], dob)


def test_languages_alternate_so_the_split_is_even():
    languages = [make_example(1, index)[1]["language"] for index in range(6)]
    assert languages == ["en", "si", "en", "si", "en", "si"]


def test_same_seed_gives_the_same_example():
    first_photo, first_key = make_example(3, 5)
    second_photo, second_key = make_example(3, 5)
    assert first_key == second_key
    assert first_photo.tobytes() == second_photo.tobytes()


def test_different_seeds_and_numbers_give_different_people():
    assert make_example(3, 4)[1]["nic"] != make_example(3, 6)[1]["nic"]
    assert make_example(3, 4)[1]["nic"] != make_example(4, 4)[1]["nic"]


def test_no_tilt_leaves_tilt_out_of_the_label():
    assert "tilt" in make_example(1, 0)[1]["effects"]
    assert "tilt" not in make_example(1, 0, with_tilt=False)[1]["effects"]


def test_manifest_holds_out_an_even_reproducible_fifth(tmp_path):
    import csv
    from collections import Counter

    from digitiser.datagen.generate import write_manifest

    keys = [{"id": str(i), "language": "en" if i % 2 == 0 else "si"} for i in range(1000)]
    write_manifest(keys, 42, tmp_path)
    manifest = tmp_path / "manifest.csv"
    first = manifest.read_bytes()
    write_manifest(keys[::-1], 42, tmp_path)
    assert manifest.read_bytes() == first
    with manifest.open() as handle:
        rows = list(csv.DictReader(handle))
    assert len({r["id"] for r in rows}) == len(rows) == 1000
    assert Counter((r["split"], keys[int(r["id"])]["language"]) for r in rows) == {
        ("train", "en"): 400, ("train", "si"): 400, ("test", "en"): 100, ("test", "si"): 100,
    }
