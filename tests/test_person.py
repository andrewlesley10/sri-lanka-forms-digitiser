import random
import re
from datetime import datetime

import pytest

from digitiser.datagen.person import DATE_FORMAT, REQUEST_TYPES, make_person
from digitiser.nic import nic_matches

SINHALA = re.compile(r"[\u0D80-\u0DFF]")
LATIN = re.compile(r"[A-Za-z]")


def parse(text):
    return datetime.strptime(text, DATE_FORMAT).date()


def test_same_seed_gives_same_person():
    assert make_person(random.Random(5), "en") == make_person(random.Random(5), "en")


def test_different_seeds_give_different_people():
    assert make_person(random.Random(5), "en") != make_person(random.Random(6), "en")


@pytest.mark.parametrize("language", ["en", "si"])
def test_every_nic_matches_its_date_of_birth_and_sex(language):
    rng = random.Random(11)
    for _ in range(300):
        person = make_person(rng, language)
        assert nic_matches(person["nic"], parse(person["date_of_birth"]), person["sex"])


def test_people_born_from_2000_have_the_new_format():
    rng = random.Random(12)
    for _ in range(500):
        person = make_person(rng, "en")
        if parse(person["date_of_birth"]).year >= 2000:
            assert len(person["nic"]) == 12


def test_english_people_have_no_sinhala_and_the_reverse():
    rng = random.Random(13)
    for _ in range(100):
        english = make_person(rng, "en")
        sinhala = make_person(rng, "si")
        for field in ("full_name", "address"):
            assert not SINHALA.search(english[field])
            assert not LATIN.search(sinhala[field])
            assert SINHALA.search(sinhala[field])


def test_dates_are_sensible():
    rng = random.Random(14)
    for _ in range(300):
        person = make_person(rng, "en")
        assert parse(person["date_of_birth"]) < parse(person["date"])
        assert person["request_type"] in REQUEST_TYPES


def test_unknown_language_is_an_error():
    with pytest.raises(ValueError):
        make_person(random.Random(1), "ta")
