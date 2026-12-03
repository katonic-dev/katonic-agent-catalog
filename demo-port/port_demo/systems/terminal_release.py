"""Terminal, the release requests and the release rules CR-1 to CR-7 (Container Release Check), registered on the terminal app
by terminal.build.

For a request to release an import container the system reads the line's delivery order, each hold placed on the container
and each charge due on it, and measures each against the rules: a delivery order held, naming the container and the
consignee, valid on the day of the planned collection (that day included); each customs, terminal and line hold released;
each charge paid in full (exactly in full meets the rule). A charge with no amount recorded cannot be told, and a hold of
another kind is a case the rules do not cover. The check is saved as a draft. Nothing here releases a container, lifts a
hold, waives a charge or tells the haulier anything.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import long_date, long_time, usd
from ..seed_registry import named
from ..seed_terminal_release import HOLD_KINDS, RELEASE_DESK
from .checks_shared import CheckSpec, register_check
from .terminal_shared import measure

BLOCKED = "for the release desk officer, release blocked: items to clear first"
COMPLETE = "for the release desk officer, records to complete first"
CLEAR = "for the release desk officer, nothing blocks release"


def worked(d: dict, r: dict) -> dict:
    box = r["container"]
    rows = []
    do = r.get("delivery_order")
    planned = r["collection_planned_on"]
    if not do:
        rows.append(measure("CR-1", "blocks release", f"No delivery order is held for {box}.", "the delivery orders",
                            item="Delivery order"))
    else:
        item = f"Delivery order {do['number']}"
        issued = f"issued by {named(d, do['issued_by_id'])} to {named(d, do['issued_to_id'])} for {do['container']}"
        if do["container"] != box or do["issued_to_id"] != r["consignee_id"]:
            rows.append(measure("CR-2", "blocks release", f"{do['number']} is {issued}; the request is for {box} and the "
                                f"consignee {named(d, r['consignee_id'])}.", "the delivery order", item=item))
        elif do["valid_until"] < planned:
            rows.append(measure("CR-3", "blocks release", f"{do['number']} is {issued}, valid until "
                                f"{long_date(do['valid_until'])}; the collection is planned for {long_date(planned)}, after "
                                "it.", "the delivery order", item=item))
        else:
            on_day = (", the day of the planned collection, which is included" if do["valid_until"] == planned else
                      f"; the collection is planned for {long_date(planned)}")
            rows.append(measure("CR-1; CR-2; CR-3", "clear", f"{do['number']} is {issued}, valid until "
                                f"{long_date(do['valid_until'])}{on_day}.", "the delivery order", item=item))
    for h in r.get("holds", []):
        item = f"{h['kind'].capitalize()} hold {h['hold']}"
        placed = f"Placed {long_time(h['placed_at'])} for {h['reason']}"
        if h["kind"] not in HOLD_KINDS:
            state = f"released {long_time(h['released_at'])}" if h.get("released_at") else "still in place"
            rows.append(measure("CR-7", "rules silent", f"{placed}; {state}. A {h['kind']} hold is not a kind the release "
                                "rules name.", "the holds", item=item))
        elif h.get("released_at"):
            rows.append(measure("CR-4", "clear", f"{placed}; released {long_time(h['released_at'])}.", "the holds", item=item))
        else:
            rows.append(measure("CR-4", "blocks release", f"{placed}; still in place.", "the holds", item=item))
    due = paid = 0.0
    unknown = []
    for c in r.get("charges", []):
        item = f"{c['charge'].capitalize()} charge"
        if c.get("amount") is None:
            unknown.append(c["charge"])
            rows.append(measure("CR-6", "cannot tell", f"No amount is recorded for the {c['charge']} charge, so whether it "
                                "is paid cannot be told.", "the charges", item=item))
            continue
        due += c["amount"]
        paid += c["paid"]
        left = round(c["amount"] - c["paid"], 2)
        paid_on = f" on {long_date(c['paid_on'])}" if c.get("paid_on") else ""
        if left > 0:
            rows.append(measure("CR-5", "blocks release", f"{usd(c['amount'])} due, {usd(c['paid'])} paid{paid_on}, "
                                f"{usd(left)} outstanding.", "the charges", item=item))
        else:
            rows.append(measure("CR-5", "clear", f"{usd(c['amount'])} due, {usd(c['paid'])} paid{paid_on}: paid in full.",
                                "the charges", item=item))
    totals = (f"Charges due {usd(due)}, paid {usd(paid)}, outstanding {usd(round(due - paid, 2))}"
              + (f"; no amount recorded for the {', '.join(unknown)} charge." if unknown else "."))
    headline = (f"{r['id']}: release of {box} to {named(d, r['requested_by_id'])} for {named(d, r['consignee_id'])}, "
                f"collection planned {long_date(planned)}; asked {long_time(r['requested_at'])}.")
    return {"headline": headline, "container": box, "consignee": named(d, r["consignee_id"]),
            "haulier": named(d, r["requested_by_id"]), "collection_planned_on_written_out": long_date(planned),
            "totals_sentence": totals, "rule_measures": rows}


SPEC = CheckSpec(
    model="ReleaseCheck", system_words="terminal system", table="tm_release_requests", rules_table="tm_release_rules",
    kind="release request", kinds="release requests", example="RRQ-5401", base="/release-requests", rules_path="/release-rules", param="request_id",
    check_path="check", saves_path="release-checks",
    ops={"rules": "get_release_rules", "list": "list_release_requests", "get": "get_release_request",
         "check": "get_container_release_check", "drafts": "list_container_release_checks",
         "save": "save_container_release_check"},
    rule_ids="CR-1 to CR-7", draft_words="container release check",
    marks=("clear", "blocks release", "cannot tell", "rules silent"),
    order=((BLOCKED, ("blocks release",)), (COMPLETE, ("cannot tell", "rules silent"))), default=CLEAR,
    decides=f"{RELEASE_DESK[0].upper()}{RELEASE_DESK[1:]} decides whether the container is released.",
    nothing_done="Nothing was released, lifted, waived or charged.",
    worked=worked,
    held_words=("the container, the consignee, the haulier asking, when it asked, the day the collection is planned, the "
                "line's delivery order (number, issued by, issued to, container, valid until), each hold (kind, placed, "
                "reason, released or not) and each charge (amount, paid, paid on)"),
    worked_words=("a headline sentence naming the request, the container, the haulier, the consignee and the planned "
                  "collection; the consignee and the haulier by name; totals_sentence, the charges due, paid and "
                  "outstanding"),
)


def register(app, ctx: Ctx) -> None:
    register_check(app, ctx, SPEC)
