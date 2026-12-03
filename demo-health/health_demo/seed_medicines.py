"""Seed of the medicines reconciliations, part of the inpatient system: the reconciliation rules MR-1 to MR-4 and the
reconciliations MRC-5101 to MRC-5104, each an admission's list of the medicines the patient took before admission, with
its source, against the current inpatient chart and the changes a prescriber recorded on it.

No medicine named here is real: every name is made up for the simulated organisation. Every patient is one of the
register's. A date is counted from the organisation date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

MEDICINES_RULES = [
    ("MR-1", "Source", "The admission list names its source (the patient's practice record, the patient or a carer, or the "
     "patient's own medicines brought in) and when it was taken."),
    ("MR-2", "On the chart", "Each medicine on the admission list is on the current chart at the same dose and how often, or "
     "the chart records a prescriber's reason for stopping or changing it."),
    ("MR-3", "Started in hospital", "A medicine on the chart and not on the admission list is recorded as started in hospital "
     "by a prescriber, with a reason."),
    ("MR-4", "Cannot be compared", "Where an entry of the admission list gives no dose or no how often, it cannot be compared "
     "with the chart: the pharmacist confirms it. The pharmacist resolves every difference with the prescriber; this check "
     "changes no chart."),
]


def _med(name, dose, how_often) -> dict:
    return {"name": name, "dose": dose, "how_often": how_often}


def _change(today, name, kind, by, days, clock, reason) -> dict:
    return {"name": name, "change": kind, "by": by, "at": at(today, days, clock), "reason": reason}


def reconciliation_records(today: date) -> list[dict]:
    def mrc(rid, patient, ward, admitted_days, source, admission_list, chart, changes=()):
        return {"id": rid, "patient_id": patient, "ward_id": ward, "admitted_at": at(today, admitted_days, "14:00"),
                "list_source": source, "list_taken_at": at(today, admitted_days, "16:00"),
                "admission_list": admission_list, "chart": chart, "chart_changes": list(changes)}

    return [
        mrc("MRC-5101", "PAT-1102", "WRD-31", 1, "the patient's practice record",
            [_med("Halprenol", "5 mg", "once a day"), _med("Tessalin", "20 mg", "twice a day"),
             _med("Duravent inhaler", "two puffs", "twice a day")],
            [_med("Halprenol", "5 mg", "once a day"), _med("Duravent inhaler", "two puffs", "twice a day"),
             _med("Clorvane", "1 g", "four times a day")],
            [_change(today, "Tessalin", "stopped", "PRC-209", 0, "09:40", "Held while the kidney tests are raised."),
             _change(today, "Clorvane", "started in hospital", "PRC-209", 1, "18:20", "For the chest infection.")]),
        mrc("MRC-5102", "PAT-1104", "WRD-33", 2, "the patient's own medicines brought in",
            [_med("Mivotrane", "50 mg", "twice a day"), _med("Halprenol", "5 mg", "once a day")],
            [_med("Halprenol", "5 mg", "once a day")]),
        mrc("MRC-5103", "PAT-1110", "WRD-32", 1, "the patient's practice record",
            [_med("Ostrevan", "2.5 mg", "once a day"), _med("Duravent inhaler", "two puffs", "twice a day")],
            [_med("Ostrevan", "5 mg", "once a day"), _med("Duravent inhaler", "two puffs", "twice a day")]),
        mrc("MRC-5104", "PAT-1113", "WRD-31", 1, "the patient",
            [_med("Corvalex", None, None), _med("Halprenol", "5 mg", "once a day")],
            [_med("Corvalex", "10 mg", "once a day"), _med("Halprenol", "5 mg", "once a day")]),
    ]


def build_medicines(today: date) -> dict:
    return {
        "ip_medicines_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in MEDICINES_RULES},
        "ip_medicines_reconciliations": {r["id"]: r for r in reconciliation_records(today)},
    }
