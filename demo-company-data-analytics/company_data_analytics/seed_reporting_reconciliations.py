"""Seed of the reconciliations part of the reporting and metrics system: the reconciliation rules DT-RC-1 to DT-RC-6 and
the reconciliation requests DTRC-501 to DTRC-504, each two reports that show different figures for the same measure and
month, with how each report reads it and the effect of each difference as the warehouse measured it.

Report Figure Reconciliation reads one request with the gap split into its parts: filters, timing, date basis, source
table and definition, and what is left unexplained. The analyst rules which figure is right.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, period_of

TOLERANCE = 1.00
CAUSES = [("DT-RC-1", "Filters", "filters"), ("DT-RC-2", "Timing", "as_of"), ("DT-RC-3", "Date basis", "date_basis"),
          ("DT-RC-4", "Source table", "table"), ("DT-RC-5", "Definition", "expression")]
RULES = [(r, t, f"Where the two reports differ in their {t.lower()}, the part of the gap it makes, as the warehouse "
          "measured it; where they do not, no part.") for r, t, _ in CAUSES] + [
    ("DT-RC-6", "Unexplained", f"What is left of the gap after the parts above. USD {TOLERANCE:.2f} or less either "
     "way, exactly that included, is explained; more is unexplained.")]

_DAILY = {"table": "DTT-14", "expression": "SUM(Revenue)", "filters": [], "as_of": "refreshed every hour",
          "date_basis": "order date"}
_REGIONAL = {"table": "DTT-14", "expression": "SUM(Revenue)", "filters": ["Status <> 'cancelled'"],
             "as_of": "refreshed at 06:00 on the first of the month", "date_basis": "order date"}
_LEDGER = {"table": "DTT-16", "expression": "SUM(Balance) of the revenue accounts", "filters": [],
           "as_of": "refreshed every hour", "date_basis": "posting date"}
_TRACKER = {**_REGIONAL, "filters": []}

STATUS = "open, awaiting the analyst"
# request, asked by, month back, report A, how A reads, figure A, report B, how B reads, effects (B less A) by
# attribute, figure B
RECONCILIATIONS = [
    ("DTRC-501", "EMP-3350", 1, "DTB-1", _DAILY, 4029010.08, "DTB-5", _REGIONAL,
     {"filters": -18420.50, "as_of": -6115.25}, 4004474.33),
    ("DTRC-502", "EMP-3151", 1, "DTB-1", _DAILY, 4029010.08, "DTB-4", _LEDGER,
     {"date_basis": -31250.00, "table": 20000.00, "expression": -7159.25}, 4010600.83),
    ("DTRC-503", "EMP-3721", 2, "DTB-1", _DAILY, 3918915.75, "DTB-5", _REGIONAL,
     {"filters": -17240.00, "as_of": -5980.40}, 3894445.35),
    ("DTRC-504", "EMP-3721", 2, "DTB-5", _REGIONAL, 3894445.35, "DTB-8", _TRACKER,
     {"filters": 17240.00}, 3911686.35),
]


def build(today: date) -> dict:
    return {
        "rp_reconciliation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_reconciliations": {
            r: {"id": r, "asked_by": who, "measure": "DTL-1", "month": period_of(today, back),
                "report_a": {"dashboard_id": a, **ha, "filters": list(ha["filters"]), "figure": fa},
                "report_b": {"dashboard_id": b, **hb, "filters": list(hb["filters"]), "figure": fb},
                "effects": dict(effects), "asked_at": at(today, 0, "10:40"), "status": STATUS}
            for r, who, back, a, ha, fa, b, hb, effects, fb in RECONCILIATIONS},
    }


def counts(d: dict) -> dict:
    return {"reconciliation requests": len(d.get("rp_reconciliations", {}))}


def _arrive(store, n: int):
    """A new reconciliation request, a copy of DTRC-501."""
    rid = f"DTRC-{901 + n}"
    source = store.data["rp_reconciliations"]["DTRC-501"]
    store.data["rp_reconciliations"][rid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                             "id": rid, "asked_at": at(store.settings.company_today, 0, "12:20")}
    return rid, f"A reconciliation request, {rid}, was raised for DTB-1 and DTB-5. It awaits the analyst."


EVENTS = {"figures-differ": _arrive}
