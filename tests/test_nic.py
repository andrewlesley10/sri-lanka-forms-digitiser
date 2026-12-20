"""Tests for the NIC rules.

The expected day numbers are worked out by hand, not with the code under test:
January has 31 days and February is always counted as 29, so 1 March is
31 + 29 + 1 = day 61.
"""

import random
from datetime import date

import pytest

from digitiser.nic import NicError, day_number, make_nic, nic_matches, parse_nic


def test_man_born_1_january_is_day_001():
    assert day_number(date(1985, 1, 1), "male") == 1


def test_woman_born_1_january_is_day_501():
    assert day_number(date(1985, 1, 1), "female") == 501


def test_1_march_is_day_061_in_a_non_leap_year():
    assert day_number(date(1985, 3, 1), "male") == 61


def test_1_march_is_day_061_in_a_leap_year():
    assert day_number(date(1984, 3, 1), "male") == 61


def test_31_december_is_day_366_in_any_year():
    assert day_number(date(1985, 12, 31), "male") == 366
    assert day_number(date(1984, 12, 31), "female") == 866


def test_old_format_layout():
    nic = make_nic(date(1985, 1, 1), "male", random.Random(1), style="old")
    assert len(nic) == 10
    assert nic[:2] == "85"
    assert nic[2:5] == "001"
    assert nic[5:9].isdigit()
    assert nic[9] in "VX"


def test_new_format_layout():
    nic = make_nic(date(1985, 3, 1), "female", random.Random(1), style="new")
    assert len(nic) == 12
    assert nic.isdigit()
    assert nic[:4] == "1985"
    assert nic[4:7] == "561"


def test_people_born_from_2000_never_get_the_old_format():
    rng = random.Random(7)
    for _ in range(200):
        nic = make_nic(date(2003, 6, 15), "male", rng)
        assert len(nic) == 12


def test_asking_for_old_format_after_1999_is_an_error():
    with pytest.raises(NicError):
        make_nic(date(2003, 6, 15), "male", random.Random(1), style="old")


def test_people_born_before_2000_get_both_formats():
    rng = random.Random(7)
    lengths = {len(make_nic(date(1970, 6, 15), "female", rng)) for _ in range(200)}
    assert lengths == {10, 12}


@pytest.mark.parametrize("dob", [date(1950, 1, 1), date(1984, 2, 29), date(1985, 3, 1),
                                 date(1999, 12, 31), date(2000, 2, 29), date(2006, 7, 4)])
@pytest.mark.parametrize("sex", ["male", "female"])
def test_parse_gives_back_what_make_was_given(dob, sex):
    info = parse_nic(make_nic(dob, sex, random.Random(3)))
    assert info.birth_date == dob
    assert info.sex == sex
    assert info.birth_year == dob.year


def test_parse_reads_a_hand_written_old_number():
    info = parse_nic("855611234V")
    assert info.format == "old"
    assert info.sex == "female"
    assert info.birth_date == date(1985, 3, 1)


def test_parse_reads_a_hand_written_new_number():
    info = parse_nic("200306101234")
    assert info.format == "new"
    assert info.sex == "male"
    assert info.birth_date == date(2003, 3, 1)


def test_parse_accepts_lower_case_letter_and_spaces():
    assert parse_nic(" 850011234v ").birth_date == date(1985, 1, 1)


@pytest.mark.parametrize("bad", [
    "",
    "85001123V",       # 8 digits
    "8500112345V",     # 10 digits and a letter
    "850011234",       # 9 digits, no letter
    "850011234A",      # wrong letter
    "85O011234V",      # letter O in place of a zero
    "19850010123",     # 11 digits
    "1985001012345",   # 13 digits
    "850001234V",      # day 000
    "853671234V",      # day 367
    "855001234V",      # day 500, which is day 000 for a woman
    "858671234V",      # day 867, which is day 367 for a woman
    "198500001234",    # new format, day 000
])
def test_bad_numbers_are_rejected(bad):
    with pytest.raises(NicError):
        parse_nic(bad)


def test_29_february_in_a_non_leap_year_is_rejected():
    # Day 060 is 29 February, and 1985 had no 29 February.
    with pytest.raises(NicError):
        parse_nic("850601234V")


def test_29_february_in_a_leap_year_is_accepted():
    assert parse_nic("840601234V").birth_date == date(1984, 2, 29)


def test_nic_matches_checks_date_and_sex():
    assert nic_matches("850011234V", date(1985, 1, 1))
    assert nic_matches("850011234V", date(1985, 1, 1), "male")
    assert not nic_matches("850011234V", date(1985, 1, 2))
    assert not nic_matches("850011234V", date(1986, 1, 1))
    assert not nic_matches("850011234V", date(1985, 1, 1), "female")
    assert not nic_matches("not a nic", date(1985, 1, 1))
