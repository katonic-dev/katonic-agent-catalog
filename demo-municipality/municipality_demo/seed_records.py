"""Seed of the records system: the retention schedule (RS-1 to RS-7) and the file series the authority keeps (FSR-), each
with its files (RCF-).

A series gives its title, the team that keeps it, the class of the retention schedule it falls under (or none, where no
class was ever given), and its files: each with a title, the day it was closed (none while it is open), any legal hold
with its reason, and the information requests and ombudsman enquiries that name it. The system works out when each file
falls due and what is due on the day of the check, and holds a file back while a request or an enquiry that names it is
open. The schedule as text, the series FSR-4606 to FSR-4608 and a sample of the contents of every file are in
seed_records_files. Nothing here destroys, transfers or reviews a record.
"""

from __future__ import annotations

from datetime import date

from . import seed_records_files  # the schedule as text, FSR-4606 to FSR-4608 and the sample of every file
from . import seed_records_legacy  # the legacy records as read off their scans, the data standards and the modern register
from .seed_registry import months_back

SCHEDULE = [
    ("RS-1", "Planning application files", 15, "closure", "destroy"),
    ("RS-2", "Complaint files", 6, "closure", "destroy"),
    ("RS-3", "Council minutes", 20, "closure", "review for transfer to the archive"),
    ("RS-4", "Contract files", 6, "the end of the contract", "review"),
    ("RS-5", "Staff personnel files", 6, "the member of staff leaving", "destroy"),
]


def _file(today, fid, title, closed_months_ago=None, hold=None, named_in=()):
    return {"id": fid, "title": title,
            "closed_on": months_back(today, closed_months_ago) if closed_months_ago is not None else None,
            "legal_hold": hold, "named_in": list(named_in)}


def series_records(today: date) -> list[dict]:
    f = lambda *a, **k: _file(today, *a, **k)  # noqa: E731
    return [
        {"id": "FSR-4601", "title": "Complaint files, Customer Services", "kept_by": "the Customer Services team",
         "schedule_class": "RS-2",
         "files": [f("RCF-4611", "Complaint about missed bin collections, Heron Close", 14),
                   f("RCF-4612", "Complaint about a parking warden's conduct", 30),
                   f("RCF-4613", "Complaint about the state of Ferry Row market", 51),
                   f("RCF-4614", "Complaint about noise from the Northgate depot")]},
        {"id": "FSR-4602", "title": "Complaint files, Housing", "kept_by": "the Housing team", "schedule_class": "RS-2",
         "files": [f("RCF-4621", "Complaint about repairs at 9 Cooper's Row", 90),
                   f("RCF-4622", "Complaint about a housing allocation", 79),
                   f("RCF-4623", "Complaint about damp at 4 Kiln Terrace", 72),
                   f("RCF-4624", "Complaint about a housing officer's letter", 40)]},
        {"id": "FSR-4603", "title": "Contract files, Highways", "kept_by": "the Highways team", "schedule_class": "RS-4",
         "files": [f("RCF-4631", "Resurfacing contract, Quay Street", 84),
                   f("RCF-4632", "Street lighting maintenance contract", 98,
                     hold="a claim against the contractor that is not settled"),
                   f("RCF-4633", "Gully cleaning contract", 26)]},
        {"id": "FSR-4604", "title": "Market trader files", "kept_by": "the Markets team", "schedule_class": None,
         "files": [f("RCF-4641", "Trader file, Ferry Row fish stall", 100),
                   f("RCF-4642", "Trader file, Old Harbour flower stall", 21)]},
        # files past their day that an information request or an ombudsman enquiry names
        {"id": "FSR-4605", "title": "Complaint files, Waste and Streets", "kept_by": "the Environment team",
         "schedule_class": "RS-2",
         "files": [f("RCF-4651", "Complaint about missed assisted collections, Marsh Lane", 80, named_in=["FOI-6306"]),
                   f("RCF-4652", "Complaint about a pothole on the estate road, Northgate", 76, named_in=["OEQ-8102"]),
                   f("RCF-4653", "Complaint about street lights out in Northgate", 74, named_in=["FOI-6310"])]},
    ]


def all_series(today: date) -> list[dict]:
    """Every series the authority keeps: FSR-4601 to FSR-4605, then the series of seed_records_files."""
    return series_records(today) + seed_records_files.new_series(today)


def build_records(today: date) -> dict:
    series = all_series(today)
    return {"rc_series": {r["id"]: r for r in series},
            "rc_schedule": {i: {"id": i, "title": t, "keep_years": n, "counted_from": start, "then": then}
                            for i, t, n, start, then in SCHEDULE + seed_records_files.MORE_CLASSES},
            **seed_records_files.build_samples(today, series), **seed_records_legacy.build_legacy(today)}


def counts(d: dict) -> dict:
    return {"file series kept": len(d.get("rc_series", {}))}
