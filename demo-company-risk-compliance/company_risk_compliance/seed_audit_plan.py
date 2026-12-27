"""Seed of the plan part of the internal audit system: the plan rules RX-AP-1 to RX-AP-5, the audit universe RXAU-1 to
RXAU-9 (one entry for each auditable area, with its rating and the audit days it takes), the prior audits RXPV-1 to
RXPV-8, the links between areas and the risks of the risk register RXAL-1 to RXAL-10, and the plan drafts RXIP-9701 to
RXIP-9705, each for a set of areas and the audit days available.

Each year the chief audit executive drafts the plan for the next year from the audit universe: each area's cycle, the
risk events since its last audit, and the findings still open. Internal Audit Plan Preparation reads one plan draft
with every area measured. The chief audit executive and the audit committee approve the plan; nothing here approves it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-AP-1", "Cycle", "An area rated high is audited every year, medium every two years and low every three years. "
     "An area whose next audit falls due by the end of the plan year, or that was never audited, is in the plan."),
    ("RX-AP-2", "Risk event", "An area with an incident logged against one of its risks since its last audit is in the "
     "plan."),
    ("RX-AP-3", "Open findings", "An area with a finding still open is in the plan, for a follow-up."),
    ("RX-AP-4", "Out of cycle", "Any other area is out of the plan, with the year its next audit falls due."),
    ("RX-AP-5", "Approval", "The chief audit executive proposes the plan and the audit committee approves it. The audit "
     "days of the areas in the plan are set against the days available."),
]
CYCLE_YEARS = {"high": 1, "medium": 2, "low": 3}

# universe entry, area, rating, audit days
UNIVERSE = [
    ("RXAU-1", "RXA-1", "high", 30), ("RXAU-2", "RXA-2", "medium", 20), ("RXAU-3", "RXA-3", "medium", 25),
    ("RXAU-4", "RXA-4", "high", 35), ("RXAU-5", "RXA-5", "high", 20), ("RXAU-6", "RXA-6", "medium", 25),
    ("RXAU-7", "RXA-7", "low", 15), ("RXAU-8", "RXA-8", "medium", 30), ("RXAU-9", "RXA-9", "low", 15),
]
# prior audit, area, completed (days before the company date), opinion; RXA-8 was never audited. RXA-7, rated low, was
# audited under a year ago, so on any company date its next audit falls due after the plan year.
PRIOR = [
    ("RXPV-1", "RXA-1", 400, "needs improvement"), ("RXPV-2", "RXA-2", 300, "needs improvement"),
    ("RXPV-3", "RXA-3", 200, "satisfactory"), ("RXPV-4", "RXA-4", 250, "needs improvement"),
    ("RXPV-5", "RXA-5", 150, "satisfactory"), ("RXPV-6", "RXA-6", 800, "satisfactory"),
    ("RXPV-7", "RXA-7", 340, "satisfactory"), ("RXPV-8", "RXA-9", 600, "needs improvement"),
]
# link, area, risk of the risk register
LINKS = [
    ("RXAL-1", "RXA-1", "RXR-7"), ("RXAL-2", "RXA-1", "RXR-9"), ("RXAL-3", "RXA-3", "RXR-4"),
    ("RXAL-4", "RXA-3", "RXR-6"), ("RXAL-5", "RXA-4", "RXR-14"), ("RXAL-6", "RXA-4", "RXR-15"),
    ("RXAL-7", "RXA-4", "RXR-16"), ("RXAL-8", "RXA-5", "RXR-1"), ("RXAL-9", "RXA-5", "RXR-3"),
    ("RXAL-10", "RXA-6", "RXR-8"),
]
# plan draft, title, areas, audit days available
PLANS = [
    ("RXIP-9701", "The whole audit universe", ["RXA-1", "RXA-2", "RXA-3", "RXA-4", "RXA-5", "RXA-6", "RXA-7", "RXA-8",
                                               "RXA-9"], 180),
    ("RXIP-9702", "The finance areas", ["RXA-1", "RXA-2", "RXA-6", "RXA-7"], 80),
    ("RXIP-9703", "The operations areas", ["RXA-3", "RXA-5", "RXA-8", "RXA-9"], 90),
    ("RXIP-9704", "Treasury, put forward by the finance director", ["RXA-7"], 20),
    ("RXIP-9705", "The technology areas", ["RXA-4"], 30),
]
STATUS = "awaiting the chief audit executive"
ARRIVALS = [1, 2]


def plan_record(today: date, pid, title, areas, days) -> dict:
    return {"id": pid, "title": title, "plan_year": today.year + 1, "area_ids": list(areas), "days_available": days,
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "au_plan_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "au_universe": {u: {"id": u, "area_id": a, "rating": r, "audit_days": n} for u, a, r, n in UNIVERSE},
        "au_prior_audits": {p: {"id": p, "area_id": a, "completed_on": d_ago(today, n), "opinion": o}
                            for p, a, n, o in PRIOR},
        "au_area_risks": {k: {"id": k, "area_id": a, "risk_id": r} for k, a, r in LINKS},
        "au_plan_drafts": {p[0]: plan_record(today, *p) for p in PLANS},
    }


def counts(d: dict) -> dict:
    return {"plan drafts": len(d.get("au_plan_drafts", {}))}


def _arrive(store, n: int):
    """A new plan draft: one on file, opened again."""
    row = PLANS[ARRIVALS[n % len(ARRIVALS)]]
    pid = f"RXIP-{9901 + n}"
    store.data["au_plan_drafts"][pid] = plan_record(store.settings.company_today, pid, *row[1:])
    return pid, f"The chief audit executive opened a plan draft for {row[1].lower()}, in {pid}. It awaits them."


EVENTS = {"plan-draft": _arrive}
