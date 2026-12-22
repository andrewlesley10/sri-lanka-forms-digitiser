"""Validation shared by extraction and review. Dates use the form's DD/MM/YYYY."""

import re
from datetime import date, datetime

from digitiser.datagen.person import DATE_FORMAT, REQUEST_TYPES
from digitiser.nic import NicError, parse_nic
from digitiser.pipeline.normalise import clean


def check_required(text):
    return [] if clean(text) else ["This field is required."]


def check_nic(text):
    try:
        parse_nic(text)
    except NicError as exc:
        return [str(exc)]
    return []


def _parse(text):
    if re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", text):
        try:
            return datetime.strptime(text, DATE_FORMAT).date()
        except ValueError:
            pass
    return None


def check_date(text):
    return [] if _parse(text) else ["Enter a valid date as DD/MM/YYYY."]


def check_date_of_birth(dob):
    birth = _parse(dob)
    if not birth:
        return check_date(dob)
    today = date.today()
    if birth > today:
        return ["Date of birth is in the future."]
    age = today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
    return ["Check the birth year. Age exceeds 120 years."] if age > 120 else []


def check_request_date(text, dob):
    requested, birth = _parse(text), _parse(dob)
    if not requested:
        return check_date(text)
    if requested > date.today():
        return ["Request date is in the future."]
    if birth and requested < birth:
        return ["Request date precedes date of birth."]
    return []


def check_nic_matches_dob(nic, dob):
    birth = _parse(dob)
    if birth and not check_nic(nic) and parse_nic(nic).birth_date != birth:
        return ["NIC and date of birth disagree."]
    return []


def validate(values):
    nic, dob = values["nic"], values["date_of_birth"]
    mismatch = check_nic_matches_dob(nic, dob)
    return {
        "full_name": check_required(values["full_name"]),
        "nic": check_nic(nic) + mismatch,
        "date_of_birth": check_date_of_birth(dob) + mismatch,
        "address": check_required(values["address"]),
        "request_type": [] if values["request_type"] in REQUEST_TYPES else ["Select one purpose."],
        "date": check_request_date(values["date"], dob),
    }
