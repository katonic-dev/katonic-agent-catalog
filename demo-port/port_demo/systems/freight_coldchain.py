"""Freight, the reefer shipments with their temperature logs and the cold chain rules CC-1 to CC-6 (Cold Chain Excursion
Review), registered on the freight app by freight.build.

For a reefer shipment the system reads the reefer unit's log against the product sheet's limit (a reading exactly on a limit
within it), finds each run of readings outside the limit and times it from the first reading outside to the first reading back
within, marks a run of 30 minutes or less a brief excursion and a longer one an excursion, and marks each gap of more than 30
minutes between readings cannot tell. A product with no limit is a case the rules do not cover. The review is saved as a
draft. Nothing here releases, rejects or destroys goods, or tells the customer anything.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import minutes_between
from ..seed_freight_coldchain import ALLOWANCE_MINUTES, GAP_MINUTES, QUALITY_MANAGER
from ..seed_registry import named
from .checks_shared import CheckSpec, register_check
from .freight_shared import when
from .terminal_shared import measure

ASSESS = "for the quality manager, excursions to assess"
COMPLETE = "for the quality manager, a log or a limit to complete first"
NONE = "for the quality manager, no excursion beyond the allowance"


def deg(x) -> str:
    return f"{x:.1f} °C"


def runs(readings, low, high):
    """Each run of readings outside the limit: its side, its first and last reading, the first reading back, the extreme."""
    out, cur = [], None
    for i, (at_, temp) in enumerate(readings):
        side = "above" if temp > high else "below" if temp < low else None
        if side and cur and cur["side"] == side:
            cur["temps"].append(temp)
            continue
        if cur:
            cur["back"] = at_
            out.append(cur)
            cur = None
        if side:
            cur = {"side": side, "first": at_, "temps": [temp], "back": None}
    if cur:
        cur["last"] = readings[-1][0]
        out.append(cur)
    return out


def worked(d: dict, s: dict) -> dict:
    rows = []
    rd = s.get("readings", [])
    lim = s.get("limit")
    temps = [x[1] for x in rd]
    span = (f"{len(rd)} readings by {s['logged_by']} from {when(rd[0][0])} to {when(rd[-1][0])}; lowest {deg(min(temps))}, "
            f"highest {deg(max(temps))}")
    item = "Temperature log"
    gaps = [(a[0], b[0], minutes_between(a[0], b[0])) for a, b in zip(rd, rd[1:]) if minutes_between(a[0], b[0]) > GAP_MINUTES]
    if lim is None:
        rows.append(measure("CC-6", "rules silent", f"{span}. The product sheet for {s['product']} holds no limit.",
                            "the product sheet and the log", item=item))
    else:
        low, high = lim["low"], lim["high"]
        found = runs(rd, low, high)
        on = [x for x in rd if x[1] in (low, high)]
        on_words = ("; " + "; ".join(f"{deg(x[1])} at {when(x[0])}, exactly on the limit, within it" for x in on)) if on else ""
        limit_words = f"limit {deg(low)} to {deg(high)}"
        if found:
            rows.append(measure("CC-1", "recorded", f"{span}; {limit_words}{on_words}; {len(found)} "
                                f"run{'s' if len(found) > 1 else ''} outside the limit, each in a row below.",
                                "the product sheet and the log", item=item))
        else:
            rows.append(measure("CC-1", "within the limit", f"{span}; {limit_words}{on_words}; every reading within the limit.",
                                "the product sheet and the log", item=item))
        for r in found:
            end = r["back"] or r["last"]
            mins = minutes_between(r["first"], end)
            extreme = max(r["temps"]) if r["side"] == "above" else min(r["temps"])
            until = (f"to {when(end)}, back within the limit" if r["back"] else f"to the last reading at {when(end)}, still "
                     "outside")
            text = (f"{r['side'].capitalize()} the limit from {when(r['first'])} {until}: {mins} minutes; "
                    f"{'highest' if r['side'] == 'above' else 'lowest'} {deg(extreme)}")
            ritem = f"Excursion {r['side']} the limit from {when(r['first'])}"
            if mins <= ALLOWANCE_MINUTES:
                on_allow = ", exactly the allowance" if mins == ALLOWANCE_MINUTES else ""
                rows.append(measure("CC-2; CC-3", "brief excursion", f"{text}; within the allowance of {ALLOWANCE_MINUTES} "
                                    f"minutes{on_allow}.", "the log", item=ritem))
            else:
                rows.append(measure("CC-2; CC-4", "excursion", f"{text}; beyond the allowance of {ALLOWANCE_MINUTES} minutes.",
                                    "the log", item=ritem))
    for a, b, mins in gaps:
        rows.append(measure("CC-5", "cannot tell", f"No reading from {when(a)} to {when(b)}, {mins} minutes: the temperature "
                            "in the gap cannot be told.", "the log", item=f"Gap in the log from {when(a)}"))
    limit_text = "no limit on the product sheet" if lim is None else f"limit {deg(lim['low'])} to {deg(lim['high'])}"
    headline = (f"{s['id']}: {s['product']} for {named(d, s['customer_id'])} in {s['container']}; {limit_text}; log from "
                f"{when(rd[0][0])} to {when(rd[-1][0])}.")
    outside = sum(1 for x in rd if lim and not lim["low"] <= x[1] <= lim["high"])
    totals = (f"{len(rd)} readings; {outside} outside the limit; {len(gaps)} gap{'s' if len(gaps) != 1 else ''} of more than "
              f"{GAP_MINUTES} minutes." if lim else f"{len(rd)} readings; none can be held to a limit.")
    return {"headline": headline, "customer": named(d, s["customer_id"]), "allowance_minutes": ALLOWANCE_MINUTES,
            "totals_sentence": totals, "rule_measures": rows}


SPEC = CheckSpec(
    model="ColdChainReview", system_words="freight system", table="fr_reefer_shipments", rules_table="fr_cold_chain_rules",
    kind="reefer shipment", kinds="reefer shipments", example="RFS-7701", base="/reefer-shipments",
    rules_path="/cold-chain-rules", param="shipment_id", check_path="excursion-review", saves_path="excursion-reviews",
    ops={"rules": "get_cold_chain_rules", "list": "list_reefer_shipments", "get": "get_reefer_shipment",
         "check": "get_cold_chain_excursion_review", "drafts": "list_cold_chain_excursion_reviews",
         "save": "save_cold_chain_excursion_review"},
    rule_ids="CC-1 to CC-6", draft_words="cold chain excursion review",
    marks=("within the limit", "recorded", "brief excursion", "excursion", "cannot tell", "rules silent"),
    order=((ASSESS, ("excursion",)), (COMPLETE, ("cannot tell", "rules silent"))), default=NONE,
    decides=f"{QUALITY_MANAGER[0].upper()}{QUALITY_MANAGER[1:]} decides whether the goods are released, held or rejected.",
    nothing_done="No goods were released, held, rejected or destroyed, and the customer was told nothing.",
    worked=worked,
    held_words=("the customer, the container, the product, the product sheet's limit (low and high, or none), who logged "
                "the temperature, and each reading with its time and temperature"),
    worked_words=("a headline sentence naming the shipment, the product, the customer, the container, the limit and the "
                  "log's span; the customer by name; the allowance in minutes; totals_sentence, the readings, those outside "
                  "the limit and the gaps"),
)


def register(app, ctx: Ctx) -> None:
    register_check(app, ctx, SPEC)
