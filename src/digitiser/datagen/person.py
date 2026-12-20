"""Invent people to fill forms with.

Every person is made by picking at random from the lists in assets/lists, so
none of them is a real record.

Print ten of them with:

    python -m digitiser.datagen.person
"""

import json
import random
from datetime import date, timedelta
from functools import lru_cache

from digitiser.datagen.template import ASSETS, FIELDS
from digitiser.nic import make_nic

LISTS_DIR = ASSETS / "lists"
DATE_FORMAT = "%d/%m/%Y"

EARLIEST_BIRTH = date(1950, 1, 1)
LATEST_BIRTH = date(2006, 12, 31)

# Request dates fall in the year before this day. It is fixed, not "today",
# so the same seed always gives the same person.
LATEST_REQUEST = date(2026, 12, 20)

REQUEST_TYPES = [option["value"] for option in FIELDS["request_type"]["options"]]


@lru_cache
def load_list(name):
    return json.loads((LISTS_DIR / f"{name}.json").read_text(encoding="utf-8"))


def random_date(rng, earliest, latest):
    return earliest + timedelta(days=rng.randrange((latest - earliest).days + 1))


def make_name(rng, sex, language):
    first_names = load_list(f"first_names_{sex}")
    # About a third of people get a second given name.
    count = 2 if rng.random() < 0.3 else 1
    parts = rng.sample(first_names, count) + [rng.choice(load_list("surnames"))]
    return " ".join(part[language] for part in parts)


def make_address(rng, language):
    number = str(rng.randint(1, 300))
    if rng.random() < 0.2:
        number += f"/{rng.randint(1, 9)}"
    street = rng.choice(load_list("streets"))[language]
    town = rng.choice(load_list("towns"))[language]
    return f"{number}, {street}, {town}"


def make_person(rng, language):
    """Return one made-up person as a dictionary.

    language is "en" or "si" and sets the script of the name and address.
    The NIC number and the dates are always in digits.
    """
    if language not in ("en", "si"):
        raise ValueError('language must be "en" or "si"')

    sex = rng.choice(["male", "female"])
    dob = random_date(rng, EARLIEST_BIRTH, LATEST_BIRTH)
    request_date = random_date(rng, LATEST_REQUEST - timedelta(days=365), LATEST_REQUEST)

    return {
        "full_name": make_name(rng, sex, language),
        "nic": make_nic(dob, sex, rng),
        "date_of_birth": dob.strftime(DATE_FORMAT),
        "address": make_address(rng, language),
        "request_type": rng.choice(REQUEST_TYPES),
        "date": request_date.strftime(DATE_FORMAT),
        "language": language,
        "sex": sex,
    }


def main():
    rng = random.Random(1)
    for index in range(10):
        person = make_person(rng, "en" if index % 2 == 0 else "si")
        print(json.dumps(person, ensure_ascii=False))


if __name__ == "__main__":
    main()
