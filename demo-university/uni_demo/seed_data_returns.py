"""Seed of the data return part of the records system: the validation rules DVR-1 to DVR-5 of the statutory student
data return, the code lists, and the return checks DRT-7601 to DRT-7605, each one school's slice of the return with the
records as the records system extracts them.

A record holds the values the extract would send. The system applies every validation rule; nothing here is a finding
written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import academic_year, year_long

FIELDS = ("programme_id", "year_of_study", "mode", "fee_status", "domicile", "entry_qualification", "credits")
DOMICILES = {"D01": "home country", "D02": "overseas"}
MODES = ("FT", "PT")
FEE_STATUSES = ("home", "international")
QUALIFICATIONS = ("Q01", "Q02", "Q03", "Q09")
MOST_CREDITS = {"FT": 120, "PT": 90}
HIGHEST_CREDITS = 180  # above the usual load, up to this, is a warning; above this fails

RULES = [
    ("DVR-1", "Required fields", "Every record has a value for the programme, year of study, mode, fee status, "
     "domicile, entry qualification and credits."),
    ("DVR-2", "Valid codes", "The domicile is D01 or D02, the mode is FT or PT, the fee status is home or international "
     "and the entry qualification is Q01, Q02, Q03 or Q09."),
    ("DVR-3", "Programme and year", "The programme is one the records system holds, and the year of study is within "
     "the programme's length."),
    ("DVR-4", "Study load", "The credits are at most 120 full time and 90 part time. A full-time load of exactly 120 "
     "passes. A full-time load above 120 and at most 180 is a warning that needs a reason; above 180, or a part-time "
     "load above 90, fails."),
    ("DVR-5", "Fee status and domicile", "A student domiciled overseas (D02) has the international fee status, and one "
     "domiciled in the home country (D01) the home fee status."),
]


def _r(sid, programme, year, mode, fee, domicile, qual, credits):
    return {"student_id": sid, "programme_id": programme, "year_of_study": year, "mode": mode, "fee_status": fee,
            "domicile": domicile, "entry_qualification": qual, "credits": credits}


CHECKS = [
    ("DRT-7601", "SCL-11", [
        _r("STU-24001", "PRG-21", 2, "FT", "home", "D01", "Q01", 120),
        _r("STU-24002", "PRG-22", 1, "FT", "home", "D01", "Q02", 100),
        _r("STU-24009", "PRG-27", 1, "FT", "international", "D02", "Q03", 90),
    ]),
    ("DRT-7602", "SCL-12", [
        _r("STU-24004", "PRG-23", 1, "FT", "home", "D01", None, 120),
        _r("STU-24005", "PRG-23", 3, "FT", "international", "ZZ", "Q01", 120),
        _r("STU-24019", "PRG-23", 3, "FT", "home", "D01", "Q01", 100),
    ]),
    ("DRT-7603", "SCL-11", [
        _r("STU-24003", "PRG-22", 4, "FT", "home", "D01", "Q01", 120),
        _r("STU-24011", "PRG-29", 2, "FT", "home", "D01", "Q02", 120),
    ]),
    ("DRT-7604", "SCL-13", [
        _r("STU-24006", "PRG-24", 1, "FT", "home", "D01", "Q01", 140),
        _r("STU-24016", "PRG-24", 2, "PT", "home", "D01", "Q09", 100),
    ]),
    ("DRT-7605", "SCL-14", [
        _r("STU-24007", "PRG-25", 3, "FT", "home", "D02", "Q01", 120),
        _r("STU-24008", "PRG-26", 2, "PT", "home", "D01", "Q02", 60),
    ]),
]


def build_data_returns(today: date) -> dict:
    return {"rc_return_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_return_checks": {i: {"id": i, "school_id": s,
                                     "return": f"student data return {year_long(academic_year(today))}",
                                     "status": "extracted, not submitted", "records": rs} for i, s, rs in CHECKS}}
