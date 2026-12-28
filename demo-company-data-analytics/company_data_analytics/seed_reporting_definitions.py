"""Seed of the definitions part of the reporting and metrics system: the metric definition rules DT-MD-1 to DT-MD-7 and
the metric definition requests DTMQ-601 to DTMQ-603, each for a measure in use that the semantic layer does not define,
with the requester's words, the source SQL behind it and the BI calculations that show it.

Metric Definition Draft reads one request's question: the words, the SQL, the calculations and two closed lists, the
glossary's terms and the expressions found in the SQL and the calculations. A model picks a term and a formula, each
with the words it rests on; the system measures each pick, checks the formula against the SQL and every calculation,
and gives the grain and filters of the SQL, the owner and a description from the glossary.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-MD-1", "Business term", "The term of the glossary the metric measures, picked with the words it rests on."),
    ("DT-MD-2", "Formula", "The expression the metric is worked out by, picked from the expressions of the source SQL "
     "and the BI calculations, with the words it rests on."),
    ("DT-MD-3", "Source agreement", "The formula matches where the source SQL holds it and every BI calculation uses it. "
     "It differs where the SQL holds it and a calculation uses another expression. It is not in the SQL where only a "
     "calculation holds it. Where no formula is proposed, it is not checked."),
    ("DT-MD-4", "Grain and filters", "The grain is the source SQL's GROUP BY, and the filters its WHERE clause."),
    ("DT-MD-5", "Owner", "The owner named on the request, or blank."),
    ("DT-MD-6", "Description", "The glossary's words for the term proposed, or blank where no term is proposed."),
    ("DT-MD-7", "Decision", "The metric owner approves or changes the definition. The draft publishes and certifies "
     "nothing."),
]
WORDS_RULE = ("A pick rests on words of the request, the source SQL or a BI calculation: a few words, copied as they "
              "stand, no more than one line. A pick whose words are not there is marked check the words. The "
              "words count as whole words, with three letters or figures or more.")
STATUS = "open, awaiting the metric owner"
# request, metric name, owner (None: none named), words, source SQL, BI calculations as (dashboard, expression)
REQUESTS = [
    ("DTMQ-601", "Average order value", "EMP-3350",
     "Please define the average net revenue per order, as the daily orders dashboard shows it.",
     "SELECT Day, Region, SUM(Revenue) / SUM(Orders) AS AverageOrderValue FROM sales.DailyRevenue "
     "WHERE Channel <> 'internal' GROUP BY Day, Region",
     [("DTB-1", "SUM(Revenue) / SUM(Orders)")]),
    ("DTMQ-602", "Technician fix rate", None,
     "The technician fix rate needs one definition: the share of visits fixed first time, by technician.",
     "SELECT Week, Region, SUM(FirstTimeFixRate * Visits) / SUM(Visits) AS FixRate FROM service.VisitPerformance "
     "GROUP BY Week, Region",
     [("DTB-3", "SUM(FirstTimeFixRate * Visits) / SUM(Visits)"), ("DTB-6", "AVG(FirstTimeFixRate)")]),
    ("DTMQ-603", "Stock-out days", "EMP-3033",
     "Count the days a product had no cover at a site.",
     "SELECT Site, ProductCode, SUM(CASE WHEN DaysOfCover = 0 THEN 1 ELSE 0 END) AS StockOutDays FROM ops.StockCover "
     "GROUP BY Site, ProductCode",
     [("DTB-7", "SUM(CASE WHEN DaysOfCover = 0 THEN 1 ELSE 0 END)")]),
]


def build(today: date) -> dict:
    return {
        "rp_definition_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_definition_requests": {r: {"id": r, "metric": m, "owner_id": o, "words": w, "sql": sql,
                                       "calculations": [{"dashboard_id": b, "expression": e} for b, e in calcs],
                                       "opened_at": at(today, 0, "07:20"), "status": STATUS}
                                   for r, m, o, w, sql, calcs in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"metric definition requests": len(d.get("rp_definition_requests", {}))}


def _arrive(store, n: int):
    """A new metric definition request, a copy of DTMQ-601."""
    rid = f"DTMQ-{901 + n}"
    source = store.data["rp_definition_requests"]["DTMQ-601"]
    store.data["rp_definition_requests"][rid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                                 "id": rid, "opened_at": at(store.settings.company_today, 0, "08:10")}
    return rid, f"A metric definition request, {rid}, was opened. It awaits the metric owner."


EVENTS = {"metric-definition": _arrive}
