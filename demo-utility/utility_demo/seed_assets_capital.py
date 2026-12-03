"""Assets, part 5: capital projects with their milestones and spend, and the status rules CP-1 to CP-4.

A project holds its approved budget, the spend to date, the orders committed and the estimate to complete, and its
milestones, each with a baseline date and either the date it was done or a forecast date. The system works out each
milestone's slippage in days against its baseline and the forecast at completion against the budget. Nothing here
changes a plan, a budget or an order.

Every project manager named here is simulated.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead

RULES = [  # id, title, standing
    ("CP-1", "A milestone done or forecast on or before its baseline", "on track"),
    ("CP-2", "A milestone done or forecast after its baseline", "slipped"),
    ("CP-3", "A milestone not done and with no forecast date", "cannot be told"),
    ("CP-4", "The forecast at completion against the approved budget", "on track or over budget"),
]


def _when(today, days):
    """A day counted from the utility date: negative is before it."""
    return d_ago(today, -days) if days < 0 else d_ahead(today, days)


# project id, title, region, project manager, budget, spent, committed, estimate to complete,
# milestones: (milestone id, name, baseline day, done day or None, forecast day or None), days from the utility date
PROJECTS = [
    ("CPX-1101", "Orchard Gate feeder reinforcement", "Tallowby", "Della Farrant", 1850000, 1120400, 310000, 360000, [
        ("M1", "design approved", -200, -205, None), ("M2", "cable laid and jointed", -40, -40, None),
        ("M3", "commissioned", 45, None, 45), ("M4", "project closed out", 90, None, 85)]),
    ("CPX-1102", "Kiln Street water main replacement", "Marlow Reach", "Corwin Ashby", 2400000, 900000, 600000, 800000, [
        ("M1", "road permits granted", -150, -129, None), ("M2", "new main laid and tested", 20, None, 65),
        ("M3", "services transferred and old main abandoned", 120, None, 165)]),
    ("CPX-1103", "Port Ilvane substation transformer replacement", "Port Ilvane", "Imelda Rook", 3200000, 2050000, 980000, 410000, [
        ("M1", "transformer delivered", -60, -62, None), ("M2", "transformer installed", -10, -12, None),
        ("M3", "energised and handed over", 30, None, 30)]),
    ("CPX-1104", "Tanner Row smart meter communications hub", "Marlow Reach", "Hollis Vane", 640000, 210000, 150000, 240000, [
        ("M1", "site survey done", -90, -90, None), ("M2", "mast erected", 25, None, None),
        ("M3", "hub live", 70, None, 70)]),
]


def build_assets_capital(today: date) -> dict:
    projects = {}
    for pid, title, region, pm, budget, spent, committed, etc, milestones in PROJECTS:
        projects[pid] = {"id": pid, "title": title, "region": region, "project_manager": pm, "sponsor": "the capital programme sponsor",
                         "status": "in delivery", "as_at": d_ago(today, 0), "budget_usd": budget, "spent_to_date_usd": spent,
                         "committed_usd": committed, "estimate_to_complete_usd": etc,
                         "milestones": [{"milestone_id": m, "name": n, "baseline": _when(today, b),
                                         "done_on": _when(today, done) if done is not None else None,
                                         "forecast": _when(today, fc) if fc is not None else None} for m, n, b, done, fc in milestones]}
    rules = {i: {"id": i, "title": t, "gives": g} for i, t, g in RULES}
    return {"am_capital_projects": projects, "am_capital_rules": rules}


def counts(d: dict) -> dict:
    return {"capital projects in delivery": sum(1 for p in d.get("am_capital_projects", {}).values() if p.get("status") == "in delivery")}
