import pytest

from digitiser.pipeline.confidence import THRESHOLD, score
from digitiser.pipeline.normalise import clean, normalise
from digitiser.pipeline.validate import (check_date, check_date_of_birth, check_nic, check_nic_matches_dob,
                                         check_request_date, check_required, validate)


@pytest.mark.parametrize("text", ["30/02/2020", "29/02/1900", "2/1/2020", "1-2-1999", ""])
def test_invalid_date(text):
    assert check_date(text)


def test_date_boundaries():
    assert not check_date("29/02/2000")
    assert check_date_of_birth("01/01/9999")
    assert check_date_of_birth("01/01/1800")
    assert not check_date_of_birth("01/01/2000")
    assert check_request_date("01/01/9999", "01/01/2000")
    assert check_request_date("31/12/1999", "01/01/2000")
    assert not check_request_date("12/01/2000", "01/01/2000")


def test_nic_and_dob():
    assert not check_nic("855611234V")
    assert not check_nic_matches_dob("855611234V", "01/03/1985")
    assert check_nic_matches_dob("855611234V", "01/03/1984")
    for nic in ("853671234V", "000000100000", "８５５６１１２３４V", "855611234B"):
        assert check_nic(nic)


def test_problems_apply_to_both_sides_of_a_disagreement():
    problems = validate(dict(nic="855611234V", date_of_birth="01/03/1984", full_name="A",
                             address="B", request_type="unknown", date="01/01/2020"))
    assert problems["nic"] == problems["date_of_birth"] != []
    assert problems["request_type"]
    assert not problems["address"]
    assert score(1, False, problems["nic"]) == 0
    assert score(1, True, []) < THRESHOLD
    assert score(1, False, []) >= THRESHOLD


def test_normalisation_preserves_names_and_marks_guessed_digits():
    assert normalise("nic", " 85 O0I lSB4v ") == ("850011584V", True)
    assert normalise("nic", "855611234 x") == ("855611234X", False)
    assert normalise("full_name", "  Olive   SILVA  ") == ("Olive SILVA", False)
    assert clean("හරස්\u200c  පා\u200dර") == "හරස් පාර"
    assert check_required("\u200d \n")
    assert not check_required("හරස්")
