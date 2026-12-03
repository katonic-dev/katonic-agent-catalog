"""Freight, the route costs of each month and the route cost rules RC-1 to RC-6 (Route Cost Variance Review), registered on
the freight app by freight.build.

For each route of a month the system works out the variance (actual minus planned, both ways, in USD and as a percentage of
the plan) and marks the route within plan (at most 5% either way, exactly 5% within), over plan (with the cause the transport
planner recorded, in the planner's words), over plan with no cause recorded, under plan, cannot tell (no actual cost booked)
or rules silent (no planned cost). A month is asked for as November 2026, Nov 2026 or 2026-11. The review is saved as a
draft. Nothing here changes a plan, a cost or a booking.
"""

from __future__ import annotations

import re

from ..common import Ctx
from ..seed_common import usd
from ..seed_freight_routes import MONTH_NAMES, OVER_PER_CENT, TRANSPORT_MANAGER, month_words
from .checks_shared import CheckSpec, register_check
from .customs_shared import cents, dec
from .terminal_shared import measure

CAUSE = "for the transport manager, a cause to record first"
OVER = "for the transport manager, routes over plan to review"
COMPLETE = "for the transport manager, records to complete first"
WITHIN = "for the transport manager, every route within plan"


def month_key(raw: str) -> str:
    """November 2026, Nov 2026 or 2026-11 as 2026-11; anything else as it came."""
    text = " ".join(str(raw or "").split())
    m = re.fullmatch(r"(\d{4})-(\d{1,2})", text)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    m = re.fullmatch(r"([A-Za-z]{3,9})\.?,?\s+(\d{4})", text)
    if m:
        hit = [n for n in MONTH_NAMES if m.group(1).lower() in (n.lower(), n[:3].lower())]
        if hit:
            return f"{m.group(2)}-{MONTH_NAMES.index(hit[0]) + 1:02d}"
    return text


def shown(key: str) -> str:
    try:
        return f"{key} ({month_words(key)})"
    except (ValueError, IndexError):
        return key


def signed_usd(x) -> str:
    x = cents(x)
    return "USD 0.00" if x == 0 else f"USD {x:+,.2f}"


def worked(d: dict, mo: dict) -> dict:
    rows, planned_all, actual_all = [], dec(0), dec(0)
    names = d.get("fr_routes", {})
    for r in mo.get("routes", []):
        item = f"{r['route_id']} {names.get(r['route_id'], {}).get('route', '')}".strip()
        trips = f"{r['trips']} trips"
        if r.get("planned_cost") is None:
            rows.append(measure("RC-6", "rules silent", f"{trips}, actual {usd(r['actual_cost'])}; the month's transport plan "
                                "holds no planned cost for the route.", "the transport plan and the cost bookings", item=item))
            continue
        if r.get("actual_cost") is None:
            rows.append(measure("RC-5", "cannot tell", f"{trips}, planned {usd(r['planned_cost'])}; no actual cost is booked "
                                "for the month, so the route cannot be compared.", "the cost bookings", item=item))
            continue
        planned, actual = dec(r["planned_cost"]), dec(r["actual_cost"])
        planned_all += planned
        actual_all += actual
        var = cents(actual - planned)
        pct = round(float((actual - planned) / planned * 100), 1)
        base = (f"{trips}, planned {usd(r['planned_cost'])}, actual {usd(r['actual_cost'])}, variance {signed_usd(var)} "
                f"({pct:+.1f}%)")
        if pct > OVER_PER_CENT:
            if r.get("cause_recorded"):
                rows.append(measure("RC-2; RC-3", "over plan", f"{base}: over plan. Cause recorded by the transport planner: "
                                    f"\"{r['cause_recorded']}\"", "the transport plan and the cost bookings", item=item))
            else:
                rows.append(measure("RC-2; RC-3", "over plan, no cause recorded", f"{base}: over plan, and the transport "
                                    "planner has recorded no cause.", "the transport plan and the cost bookings", item=item))
        elif pct < -OVER_PER_CENT:
            rows.append(measure("RC-4", "under plan", f"{base}: under plan.", "the transport plan and the cost bookings",
                                item=item))
        else:
            on = f": exactly {OVER_PER_CENT}% over, within plan." if pct == OVER_PER_CENT else ": within plan."
            rows.append(measure("RC-1; RC-2", "within plan", base + on, "the transport plan and the cost bookings", item=item))
    var_all = cents(actual_all - planned_all)
    pct_all = round(float((actual_all - planned_all) / planned_all * 100), 1) if planned_all else 0.0
    totals = (f"Over the routes compared: planned {usd(cents(planned_all))}, actual {usd(cents(actual_all))}, variance "
              f"{signed_usd(var_all)} ({pct_all:+.1f}%).")
    headline = (f"{mo['month_written_out']}: planned against actual trip cost for {len(mo.get('routes', []))} routes of the "
                "own fleet, as booked.")
    return {"headline": headline, "month_written_out": mo["month_written_out"], "over_plan_above_per_cent": OVER_PER_CENT,
            "totals_sentence": totals, "rule_measures": rows}


SPEC = CheckSpec(
    model="RouteCostReview", system_words="freight system", table="fr_route_months", rules_table="fr_route_rules",
    kind="route cost month", kinds="route cost months", example="2026-11", base="/route-costs",
    rules_path="/route-cost-rules", param="month", check_path="review", saves_path="route-cost-reviews",
    ops={"rules": "get_route_cost_rules", "list": "list_route_cost_months", "get": "get_route_cost_month",
         "check": "get_route_cost_review", "drafts": "list_route_cost_reviews", "save": "save_route_cost_review"},
    rule_ids="RC-1 to RC-6", draft_words="route cost review",
    marks=("within plan", "under plan", "over plan", "over plan, no cause recorded", "cannot tell", "rules silent"),
    order=((CAUSE, ("over plan, no cause recorded",)), (OVER, ("over plan",)), (COMPLETE, ("cannot tell", "rules silent"))),
    default=WITHIN,
    decides=f"{TRANSPORT_MANAGER[0].upper()}{TRANSPORT_MANAGER[1:]} decides which routes are looked into and what changes.",
    nothing_done="No plan, cost or booking was changed.",
    worked=worked, find=month_key, shown=shown,
    held_words=("the month as 2026-11 and written out, and each route with its trips, the planned cost of the month's "
                "transport plan, the actual cost booked and any cause the transport planner recorded"),
    worked_words=("a headline sentence naming the month; the month written out; the percentage over plan the rules allow; "
                  "totals_sentence, the planned and actual cost and the variance over the routes compared. The month is "
                  "given as November 2026, Nov 2026 or 2026-11"),
)


def register(app, ctx: Ctx) -> None:
    register_check(app, ctx, SPEC)
