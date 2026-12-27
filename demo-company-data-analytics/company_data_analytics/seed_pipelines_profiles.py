"""Seed of the profiles part of the pipelines and data quality system: the check rules DT-QR-1 to DT-QR-4 and the column
profiles DTQ-501 to DTQ-506, one for each of six tables. DTQ-505 and DTQ-506 are the records the decisions are tried on.

A profile holds, for each column of a table, how many queries read it over the days of history, whether it is the
table's key, the values a short code column held, and the daily history of its share of empty values and, for a key,
of its duplicate values. Data Quality Rule Proposal reads one profile with a check proposed for each critical column.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-QR-1", "Critical columns", "A column is critical where it is the table's key or where 50 or more queries read it "
     "over the days of history. A check is proposed only for a critical column, and not for one a monitor already "
     "checks."),
    ("DT-QR-2", "Not empty", "For a critical column that is not a key and holds more than six values, the check proposed "
     "is a limit on its share of empty values: twice the highest daily share of the history, and never below 0.5 "
     "percent."),
    ("DT-QR-3", "Unique and accepted values", "For the key, the check proposed is that its values are unique, where no "
     "day of the history held a duplicate. For a text column that held six values or fewer over the history, the check "
     "proposed is that it holds only those values."),
    ("DT-QR-4", "History", "A threshold needs 14 days of history or more. Where the highest daily share of empty values "
     "is above 5 percent, the history is unsettled and no threshold is proposed; a share of exactly 5 percent is "
     "settled."),
]

STATUS = "profiled, awaiting the data owner"


def _empty(days: int, low: float, peak: float, peak_day: int) -> list:
    """A daily history of the share of empty values, oldest first: low every day but one, peak on the day peak_day
    days before the profile."""
    return [peak if days - 1 - i == peak_day else low for i in range(days)]


# profile, table, days of history, days back it was made, columns as (name, queries, key, values or None,
# empty share history as (low, peak, peak day back))
PROFILES = [
    ("DTQ-501", "DTT-11", 30, 0, [
        ("OrderId", 212, True, None, (0.0, 0.0, 0)),
        ("OrderDate", 186, False, None, (0.0, 0.0, 0)),
        ("CustomerId", 154, False, None, (0.1, 0.4, 16)),
        ("Region", 141, False, ["East", "North", "South", "West"], (0.0, 0.0, 0)),
        ("Channel", 12, False, ["key account", "online", "trade"], (0.0, 0.0, 0)),
        ("NetAmount", 190, False, None, (0.0, 0.1, 9)),
        ("Status", 31, False, ["cancelled", "invoiced", "open", "shipped"], (0.0, 0.0, 0)),
    ]),
    ("DTQ-502", "DTT-15", 30, 0, [
        ("EntryId", 98, True, None, (0.0, 0.0, 0)),
        ("AccountCode", 133, False, None, (0.0, 0.2, 21)),
        ("Amount", 140, False, None, (0.0, 0.0, 0)),
        ("PostingDate", 44, False, None, (0.0, 0.0, 0)),
        ("CostCentre", 121, False, None, (0.4, 7.1, 0)),
        ("Entity", 63, False, ["ENT-1", "ENT-2", "ENT-3"], (0.0, 0.0, 0)),
    ]),
    ("DTQ-503", "DTT-17", 9, 0, [
        ("MovementId", 58, True, None, (0.0, 0.0, 0)),
        ("ProductCode", 77, False, None, (0.0, 0.3, 4)),
        ("Site", 81, False, None, (3.1, 3.4, 2)),
        ("Quantity", 66, False, None, (0.0, 0.0, 0)),
        ("MovedAt", 23, False, None, (0.0, 0.0, 0)),
    ]),
    ("DTQ-504", "DTT-19", 30, 0, [
        ("VisitId", 120, True, None, (0.0, 0.0, 0)),
        ("ContractId", 20, False, None, (0.0, 0.0, 0)),
        ("ArrivedAt", 88, False, None, (1.0, 5.0, 11)),
        ("FinishedAt", 92, False, None, (2.0, 9.0, 8)),
        ("Outcome", 104, False, ["fixed", "no access", "parts ordered", "second visit"], (0.0, 0.0, 0)),
    ]),
    ("DTQ-505", "DTT-25", 30, 0, [
        ("CallbackId", 64, True, None, (0.0, 0.0, 0)),
        ("ContactName", 12, False, None, (0.0, 0.0, 0)),
        ("ContactPhone", 58, False, None, (0.2, 1.5, 12)),
        ("RequestedDate", 71, False, None, (1.0, 6.2, 9)),
        ("Region", 50, False, ["East", "North", "South", "West"], (0.0, 0.0, 0)),
    ]),
    ("DTQ-506", "DTT-24", 13, 0, [
        ("CaseId", 80, True, None, (0.0, 0.0, 0)),
        ("Name", 22, False, None, (0.0, 0.0, 0)),
        ("Phone", 75, False, None, (0.1, 0.3, 5)),
        ("Topic", 40, False, ["billing", "delivery", "other"], (0.0, 0.0, 0)),
    ]),
]


def build(today: date) -> dict:
    out = {}
    for pid, table, days, back, columns in PROFILES:
        out[pid] = {"id": pid, "table_id": table, "profiled_at": at(today, back, "05:30"), "days_of_history": days,
                    "status": STATUS,
                    "columns": [{"name": n, "queries": q, "key": key, "values": list(values) if values else None,
                                 "empty_history": _empty(days, *hist),
                                 "duplicates_history": [0] * days if key else None}
                                for n, q, key, values, hist in columns]}
    return {"pi_check_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES}, "pi_profiles": out}


def counts(d: dict) -> dict:
    return {"column profiles": len(d.get("pi_profiles", {}))}


def _arrive(store, n: int):
    """A new profile of sales.Orders, made again on the company date."""
    pid = f"DTQ-{901 + n}"
    source = build(store.settings.company_today)["pi_profiles"]["DTQ-501"]  # as at the start, undecided
    store.data["pi_profiles"][pid] = {**source, "id": pid,
                                      "profiled_at": at(store.settings.company_today, 0, "07:30")}
    return pid, f"A column profile, {pid}, was made of DTT-11 sales.Orders. It awaits the data owner."


EVENTS = {"column-profile": _arrive}
