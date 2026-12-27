"""Seed of the editions part of the reporting and metrics system: the summary rules DT-DS-1 to DT-DS-6 and the
published editions of three operational dashboards, DTPB-701 to DTPB-703, each with its cells (a figure for the period
beside the period before, tied to a metric where one is defined) and the notes its operators wrote.

Dashboard Summary Draft reads one edition's question: the cells and notes, with two closed lists a model picks from,
the cells for the headline and the notes for the explanation. The system measures each pick, checks every number of
the note picked against the edition's cells, and gives every other cell's movement and the metric definitions.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at, d_ago
from .seed_reporting_questions import SITES, last_whole_week, rows_of

RULES = [
    ("DT-DS-1", "Headline", "The cell the summary leads with, picked with the words of the edition it rests on, with its "
     "figure against the period before."),
    ("DT-DS-2", "Explanation", "The note of the edition that explains the headline, picked with its words, or none."),
    ("DT-DS-3", "Figures checked", "Every number of the note picked is a figure of a cell of the edition. A number no "
     "cell holds is named."),
    ("DT-DS-4", "Other movements", "Every other cell, with its figure against the period before."),
    ("DT-DS-5", "Definitions", "The metric definition of each cell, where one is defined."),
    ("DT-DS-6", "Decision", "The report owner edits the summary and sends it. The draft sends nothing."),
]
WORDS_RULE = ("A pick rests on words of the edition, a cell's label or a note: a few words, copied as they stand, no "
              "more than one line. A pick whose words are not there is marked check the words. The "
              "words count as whole words, with three letters or figures or more.")
STATUS = "published, summary awaiting the report owner"


def _stock_cells() -> list:
    """The days of cover of each site, as ops.StockCover holds them."""
    return [(f"C{n}", f"Days of cover, {site}", "DTL-4", last_7, before, "days")
            for n, (site, (last_7, before)) in enumerate(SITES.items(), start=1)]


def _order_cells(today: date) -> list:
    """Orders and net revenue of the 7 days before the company date and of the 7 before them, as sales.DailyRevenue
    holds them."""
    weeks = [[r for r in rows_of("DTT-14", today) if d_ago(today, back + 6) <= r["Day"] <= d_ago(today, back)]
             for back in (1, 8)]
    return [("C1", "Orders", "DTL-2", *(sum(r["Orders"] for r in week) for week in weeks), "orders"),
            ("C2", "Net revenue", "DTL-1", *(round(sum(r["Revenue"] for r in week)) for week in weeks), "USD")]


def _visit_cells(today: date) -> list:
    """The first-time fix rates and the visits of the last whole week and of the week before it, as
    service.VisitPerformance holds them. The table has one row for each week and region."""
    last = last_whole_week(today)
    held = {(r["Region"], r["WeekStarts"]): r for r in rows_of("DTT-20", today)}
    weeks = [last.isoformat(), (last - timedelta(days=7)).isoformat()]
    rates = {region: [round(held[region, w]["FirstTimeFixRate"] * 100, 1) for w in weeks] for region in ("North", "South")}
    return [("C1", "First-time fix rate, North", "DTL-3", *rates["North"], "percent"),
            ("C2", "First-time fix rate, South", "DTL-3", *rates["South"], "percent"),
            ("C3", "Visits, North", None, *(held["North", w]["Visits"] for w in weeks), "visits")]


# edition, dashboard, notes as (note, words). The cells are worked out from the mart tables in build().
EDITIONS = [
    ("DTPB-701", "DTB-2",
     [("N1", "Northgate held a stock count over two days, and 1,240 units were written off."),
      ("N2", "Riverside took an early delivery of garden lines.")]),
    ("DTPB-702", "DTB-3",
     [("N1", "North had 412 visits, with two new technicians in their first weeks."),
      ("N2", "South replaced its parts van.")]),
    ("DTPB-703", "DTB-1",
     [("N1", "Orders held steady at every site, and no site reported a problem.")]),
]


def build(today: date) -> dict:
    # each edition's cells, and the first and last day of its period: its table is held by day, or by calendar week
    monday = last_whole_week(today)
    week = (monday.isoformat(), (monday + timedelta(days=6)).isoformat())
    days = (d_ago(today, 7), d_ago(today, 1))
    worked = {"DTPB-701": (_stock_cells(), *days), "DTPB-702": (_visit_cells(today), *week),
              "DTPB-703": (_order_cells(today), *days)}
    return {
        "rp_summary_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_editions": {e: {"id": e, "dashboard_id": b, "period_from": worked[e][1], "period_to": worked[e][2],
                            "cells": [{"cell": c, "label": lb, "metric_id": m, "this": v, "before": p, "unit": u}
                                      for c, lb, m, v, p, u in worked[e][0]],
                            "notes": [{"note": n, "words": w} for n, w in notes],
                            "published_at": at(today, 0, "06:00"), "status": STATUS}
                        for e, b, notes in EDITIONS},
    }


def counts(d: dict) -> dict:
    return {"published editions": len(d.get("rp_editions", {}))}


def _arrive(store, n: int):
    """A new edition of the stock cover dashboard, a copy of DTPB-701."""
    eid = f"DTPB-{901 + n}"
    source = store.data["rp_editions"]["DTPB-701"]
    store.data["rp_editions"][eid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")}, "id": eid,
                                      "published_at": at(store.settings.company_today, 0, "06:30")}
    return eid, f"An edition of DTB-2 Stock cover, {eid}, was published. Its summary awaits the report owner."


EVENTS = {"edition-published": _arrive}
