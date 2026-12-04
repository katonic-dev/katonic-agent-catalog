"""Seed of the editions part of the reporting and metrics system: the summary rules DT-DS-1 to DT-DS-6 and the
published editions of three operational dashboards, DTPB-701 to DTPB-703, each with its cells (a figure for the period
beside the period before, tied to a metric where one is defined) and the notes its operators wrote.

Dashboard Summary Draft reads one edition's question: the cells and notes, with two closed lists a model picks from,
the cells for the headline and the notes for the explanation. The system measures each pick, checks every number of
the note picked against the edition's cells, and gives every other cell's movement and the metric definitions.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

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
              "more than one line. A pick whose words are not there is marked check the words.")
STATUS = "published, summary awaiting the report owner"
# edition, dashboard, cells as (cell, label, metric or None, this, before, unit), notes as (note, words)
EDITIONS = [
    ("DTPB-701", "DTB-2",
     [("C1", "Days of cover, Northgate", "DTL-4", 9.8, 12.1, "days"),
      ("C2", "Days of cover, Riverside", "DTL-4", 11.0, 10.7, "days"),
      ("C3", "Days of cover, Eastfield", "DTL-4", 8.2, 8.4, "days")],
     [("N1", "Northgate held a stock count over two days, and 1,240 units were written off."),
      ("N2", "Riverside took an early delivery of garden lines.")]),
    ("DTPB-702", "DTB-3",
     [("C1", "First-time fix rate, North", "DTL-3", 78.4, 81.0, "percent"),
      ("C2", "First-time fix rate, South", "DTL-3", 83.5, 83.1, "percent"),
      ("C3", "Visits, North", None, 412, 398, "visits")],
     [("N1", "North had 412 visits, with two new technicians in their first weeks."),
      ("N2", "South replaced its parts van.")]),
    ("DTPB-703", "DTB-1",
     [("C1", "Orders", "DTL-2", 1920, 1904, "orders"),
      ("C2", "Net revenue", "DTL-1", 182400, 181950, "USD")],
     [("N1", "Orders held steady at every site, and no site reported a problem.")]),
]


def build(today: date) -> dict:
    return {
        "rp_summary_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_editions": {e: {"id": e, "dashboard_id": b, "period_from": d_ago(today, 7), "period_to": d_ago(today, 1),
                            "cells": [{"cell": c, "label": lb, "metric_id": m, "this": v, "before": p, "unit": u}
                                      for c, lb, m, v, p, u in cells],
                            "notes": [{"note": n, "words": w} for n, w in notes],
                            "published_at": at(today, 0, "06:00"), "status": STATUS}
                        for e, b, cells, notes in EDITIONS},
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
