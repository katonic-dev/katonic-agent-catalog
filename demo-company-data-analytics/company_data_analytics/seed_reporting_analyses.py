"""Seed of the analyses part of the reporting and metrics system: the check rules DT-AQ-1 to DT-AQ-5, the standard
filters and the unique keys of the tables, and the drafted analyses DTAN-101 to DTAN-105, each with its query as the
analyst wrote it, the tables it reads, its joins, its filters and the total it states.

Analysis Query Check reads one drafted analysis with each departure from the metric definitions and the certified
tables worked out: an uncertified table, a metric worked out otherwise than its definition, a join that multiplies
rows, a missing standard filter, and a total that does not match the certified figure.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at
from .seed_reporting_questions import rows_of, week_label

RULES = [
    ("DT-AQ-1", "Tables", "Every table the analysis reads is certified."),
    ("DT-AQ-2", "Metric", "The metric is worked out as its definition does: the expression of the definition on the "
     "mart table, or its core form on the core table."),
    ("DT-AQ-3", "Joins", "No join multiplies rows: each join is on the whole unique key of the table it joins to."),
    ("DT-AQ-4", "Standard filter", "Where a table the analysis reads has a standard filter, the analysis applies it."),
    ("DT-AQ-5", "Total", "The total the analysis states matches the certified figure for the metric and the period, to "
     "within 0.5% of the certified figure; a difference of exactly 0.5% matches."),
]
TOLERANCE = 0.005
# The core form of a metric: the same figure worked out on the core table.
CORE_FORMS = {"DTL-1": ("DTT-11", "SUM(NetAmount)"), "DTL-2": ("DTT-11", "COUNT(OrderId)")}
STANDARD_FILTERS = {"DTT-11": "Status <> 'cancelled'", "DTT-19": "FinishedAt IS NOT NULL"}
KEYS = {"DTT-11": ["OrderId"], "DTT-12": ["OrderId", "LineNo"], "DTT-13": ["CustomerId"],
        "DTT-14": ["Day", "Region", "Channel"], "DTT-15": ["EntryId"], "DTT-16": ["Month", "AccountCode", "Entity"],
        "DTT-17": ["MovementId"], "DTT-18": ["Day", "ProductCode", "Site"], "DTT-20": ["Week", "Region"],
        "DTT-21": ["Month", "Region"], "DTT-23": []}

STATUS = "drafted, awaiting review"


def last_full_month(today: date) -> tuple[date, date]:
    last = today.replace(day=1) - timedelta(days=1)
    return last.replace(day=1), last


def certified_figure(metric_id: str, today: date) -> float:
    """The certified figure of a metric for the last full month, for the whole company, from its mart table."""
    first, last = last_full_month(today)
    if metric_id == "DTL-1":
        return round(sum(r["Revenue"] for r in rows_of("DTT-14", today)
                         if first.isoformat() <= r["Day"] <= last.isoformat()), 2)
    rows = [r for r in rows_of("DTT-20", today) if first <= date.fromisoformat(r["WeekStarts"]) <= last]
    visits = sum(r["Visits"] for r in rows)
    return round(sum(r["FirstTimeFixRate"] * r["Visits"] for r in rows) / visits, 4)


def _unweighted_rate(today: date) -> float:
    first, last = last_full_month(today)
    rows = [r for r in rows_of("DTT-20", today) if first <= date.fromisoformat(r["WeekStarts"]) <= last]
    return round(sum(r["FirstTimeFixRate"] for r in rows) / len(rows), 4)


# analysis, analyst, title, metric, tables, expression, joins as (from, to, on), filters, the stated total as a
# function of the company date
ANALYSES = [
    ("DTAN-101", "EMP-3725", "Net revenue by region for the sales review", "DTL-1", ["DTT-14"], "SUM(Revenue)", [], [],
     lambda today: certified_figure("DTL-1", today)),
    ("DTAN-102", "EMP-3734", "Net revenue by product line", "DTL-1", ["DTT-11", "DTT-12"], "SUM(NetAmount)",
     [("DTT-11", "DTT-12", ["OrderId"])], ["Status <> 'cancelled'"],
     lambda today: round(certified_figure("DTL-1", today) * 2.37, 2)),
    ("DTAN-103", "EMP-3725", "First-time fix rate by region for the service review", "DTL-3", ["DTT-20"],
     "AVG(FirstTimeFixRate)", [], [], _unweighted_rate),
    ("DTAN-104", "EMP-3734", "Net revenue by channel from the orders", "DTL-1", ["DTT-11"], "SUM(NetAmount)", [], [],
     lambda today: round(certified_figure("DTL-1", today) * 1.012, 2)),
    ("DTAN-105", "EMP-3725", "Net revenue for the pricing test", "DTL-1", ["DTT-23"], "SUM(NetAmount)", [], [],
     lambda today: round(certified_figure("DTL-1", today) - round(certified_figure("DTL-1", today) * TOLERANCE, 2), 2)),
]


def query_text(tables: list, expression: str, joins: list, filters: list, names: dict, first: date, last: date) -> str:
    head = names[tables[0]]
    text = f"SELECT {expression} AS Total FROM {head}"
    for _, to, on in joins:
        text += f" JOIN {names[to]} USING ({', '.join(on)})"
    day = "Day" if tables[0] == "DTT-14" else "OrderDate"
    if tables[0] == "DTT-20":
        monday = first + timedelta(days=(7 - first.weekday()) % 7)
        final = last - timedelta(days=last.weekday())
        where = [f"Week BETWEEN '{week_label(monday)}' AND '{week_label(final)}'"]
    else:
        where = [f"{day} BETWEEN '{first.isoformat()}' AND '{last.isoformat()}'"]
    return text + " WHERE " + " AND ".join(where + list(filters))


def build(today: date) -> dict:
    from .seed_catalogue_tables import TABLES
    names = {t[0]: t[1] for t in TABLES}
    first, last = last_full_month(today)
    return {
        "rp_analysis_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_analyses": {a: {"id": a, "analyst_id": who, "title": title, "metric_id": metric, "period": "last full month",
                            "tables": list(tables), "expression": expr,
                            "joins": [{"from": f, "to": t, "on": list(on)} for f, t, on in joins],
                            "filters": list(filters), "stated_total": total(today),
                            "query": query_text(tables, expr, joins, filters, names, first, last),
                            "drafted_at": at(today, 0, "09:30"), "status": STATUS}
                        for a, who, title, metric, tables, expr, joins, filters, total in ANALYSES},
    }


def counts(d: dict) -> dict:
    return {"drafted analyses": len(d.get("rp_analyses", {}))}


def _arrive(store, n: int):
    """A new drafted analysis, a copy of DTAN-102."""
    aid = f"DTAN-{901 + n}"
    source = store.data["rp_analyses"]["DTAN-102"]
    store.data["rp_analyses"][aid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")}, "id": aid,
                                      "drafted_at": at(store.settings.company_today, 0, "11:30")}
    return aid, f"A drafted analysis, {aid}, was put forward for review. It awaits the analyst's check."


EVENTS = {"analysis-drafted": _arrive}
