"""Rules for Sri Lankan National Identity Card (NIC) numbers.

Two formats are in use:

    Old:  YY DDD SSSS L     9 digits and a letter, for example 850011234V
    New:  YYYY DDD SSSSS    12 digits, for example 198500101234

    YY / YYYY   year of birth (the old format only covers 1900 to 1999)
    DDD         day of the year, with 500 added for women
    SSSS(S)     serial number and check digit
    L           V or X

The day of the year is counted as if every year had 366 days, so 1 March is
always day 061, whether or not the year is a leap year.

The check digit's formula is not published, so it is not verified here. The
generator fills those digits at random.

Both the data generator and the pipeline's validator use this module.
"""

import re
from dataclasses import dataclass
from datetime import date, timedelta

OLD_PATTERN = re.compile(r"^([0-9]{2})([0-9]{3})[0-9]{4}([VX])$")
NEW_PATTERN = re.compile(r"^([0-9]{4})([0-9]{3})[0-9]{5}$")

FEMALE_OFFSET = 500
# Any leap year works as the reference for counting days.
LEAP_YEAR = 2000


class NicError(ValueError):
    """Raised when a NIC number is not valid."""


@dataclass(frozen=True)
class NicInfo:
    format: str  # "old" or "new"
    birth_year: int
    day_number: int  # 1 to 366, with the 500 for women already removed
    sex: str  # "male" or "female"
    birth_date: date


def day_number(dob, sex):
    """The three-digit day value that goes into a NIC, as a number."""
    day = date(LEAP_YEAR, dob.month, dob.day).timetuple().tm_yday
    return day + FEMALE_OFFSET if sex == "female" else day


def make_nic(dob, sex, rng, style=None):
    """Build a NIC number that matches a date of birth and sex.

    style is "old", "new" or None. With None, people born before 2000 usually
    get the old format and sometimes the new one. People born in 2000 or later
    always get the new format, because the old one cannot hold their year.
    """
    if dob.year >= 2000:
        if style == "old":
            raise NicError("The old format only covers people born before 2000")
        style = "new"
    elif style is None:
        style = "old" if rng.random() < 0.7 else "new"

    day = day_number(dob, sex)
    if style == "old":
        serial = rng.randrange(10_000)
        letter = "V" if rng.random() < 0.9 else "X"
        return f"{dob.year % 100:02d}{day:03d}{serial:04d}{letter}"

    if dob.year < 2000:
        # A new-format number issued in place of an old one keeps the old
        # serial with a 0 in front of it.
        serial = rng.randrange(10_000)
    else:
        serial = rng.randrange(100_000)
    return f"{dob.year:04d}{day:03d}{serial:05d}"


def parse_nic(text):
    """Read the birth year, day and sex out of a NIC number.

    Raises NicError if the number is not in a valid format.
    """
    cleaned = text.strip().upper()

    match = OLD_PATTERN.match(cleaned)
    if match:
        nic_format = "old"
        birth_year = 1900 + int(match.group(1))
    else:
        match = NEW_PATTERN.match(cleaned)
        if not match:
            raise NicError("NIC must be 9 digits followed by V or X, or 12 digits")
        nic_format = "new"
        birth_year = int(match.group(1))

    if not birth_year:
        raise NicError("NIC contains an invalid birth year")

    day = int(match.group(2))
    sex = "male"
    if day > FEMALE_OFFSET:
        day -= FEMALE_OFFSET
        sex = "female"
    if not 1 <= day <= 366:
        raise NicError("The day-of-year part of the NIC is out of range")

    in_leap_year = date(LEAP_YEAR, 1, 1) + timedelta(days=day - 1)
    try:
        birth_date = date(birth_year, in_leap_year.month, in_leap_year.day)
    except ValueError:
        raise NicError(f"The NIC points to 29 February, but {birth_year} is not a leap year")

    return NicInfo(nic_format, birth_year, day, sex, birth_date)


def nic_matches(text, dob, sex=None):
    """True if a NIC number agrees with a date of birth (and sex, if given)."""
    try:
        info = parse_nic(text)
    except NicError:
        return False
    if info.birth_date != dob:
        return False
    return sex is None or info.sex == sex
