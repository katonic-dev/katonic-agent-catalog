"""Passenger, the part of Baggage Claim Assessment: one read of a baggage claim with every baggage rule of the passenger
charter, BG-1 to BG-5, measured against the booking, the flight and the bag's tracing record; the drafts of the
assessment.

The claimant's own words are kept on the claim and no rule reads them. A value exactly on its limit meets the rule (the
last day to report, exactly USD 1,800). Where the claim and the tracing record differ (BG-2 not met), no deadline runs
and BG-3 does not apply. A bag with no tracing record cannot be told.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_operations import flight_of, route_words
from ..seed_passenger import BAGGAGE_LIMIT, RECEIPT_ABOVE, baggage_claim_of, booking_of
from .shared import as_received, join, plural, register_drafts, row

OWN = {"assessment_drafts": "baggage_assessments"}
MARKS = ("met", "not met", "cannot tell", "does not apply")
PROPOSALS = ("for the baggage claims officer, the records do not settle it",
             "for the baggage claims officer, the claim and the tracing record differ",
             "for the baggage claims officer, not supported as claimed",
             "for the baggage claims officer, supported as claimed")
DEADLINES = {"damaged": (7, "the flight's arrival"), "delayed": (21, "the bag's delivery"),
             "lost": (21, "the day the bag was declared lost")}


def claim_or_404(d: dict, cid: str) -> dict:
    c = baggage_claim_of(d, cid)
    if c is None:
        raise not_found("baggage claim", cid.strip().upper(), "The passenger system holds no baggage claim with that id. "
                                                              "Nothing else was looked up and nothing was saved.")
    return c


def usd(n: int) -> str:
    return f"USD {n:,}"


def rule_rows(d: dict, c: dict) -> list[dict]:
    rules = d.get("ps_baggage_rules", {})
    b, f = booking_of(d, c["booking_id"]), flight_of(d, c["flight_id"])
    trace = d.get("ps_bag_traces", {}).get(c["tag"])
    arrived = (f or {}).get("actual_arrival")

    def item(rid):
        return f"{rid} {rules[rid]['title']}"

    rows = []
    # BG-1
    tags = [x["tag"] for x in (b or {}).get("checked_bags", []) if x["flight_id"] == c["flight_id"]]
    if b is None:
        rows.append(row(item("BG-1"), "cannot tell", f"The passenger system holds no booking {c['booking_id']}.", c["id"]))
    elif c["tag"] in tags:
        rows.append(row(item("BG-1"), "met", f"Tag {c['tag']} is recorded on {b['id']} as checked for {c['flight_id']}.",
                        b["id"]))
    else:
        held = f"tags {join(tags)}" if tags else "no tag"
        rows.append(row(item("BG-1"), "not met", f"{b['id']} records {held} as checked for {c['flight_id']}; tag "
                                                 f"{c['tag']} is not among them.", b["id"]))
    # BG-2
    agrees = None
    if trace is None:
        rows.append(row(item("BG-2"), "cannot tell", f"The tracing records hold no bag with tag {c['tag']}.", c["id"]))
    else:
        state = trace["status"]
        if state == "delivered":
            said = f"The tracing record of tag {c['tag']} says it was delivered on {long_date(trace['delivered_on'])}"
        elif state == "declared lost":
            said = f"The tracing record of tag {c['tag']} says it was declared lost on {long_date(trace['declared_lost_on'])}"
        else:
            said = f"The tracing record of tag {c['tag']} says {state}"
        if c["kind"] == "delayed":
            late = state == "delivered" and arrived and trace["delivered_on"] > arrived[:10]
            agrees = bool(late)
            tail = (f", after the flight's arrival on {long_date(arrived)}: a delayed bag." if late
                    else ", which is not a delayed bag.")
        elif c["kind"] == "lost":
            agrees = state == "declared lost"
            tail = ": a lost bag." if agrees else ", so the bag is not lost."
        else:
            agrees = state == "delivered"
            tail = ": a delivered bag that can be claimed as damaged." if agrees else ", so it was not delivered."
        rows.append(row(item("BG-2"), "met" if agrees else "not met",
                        f"The claim is for a {c['kind']} bag. {said}{tail}", c["tag"], tracing_status=state))
    # BG-3
    limit, start_words = DEADLINES[c["kind"]]
    start = {"damaged": arrived[:10] if arrived else None,
             "delayed": (trace or {}).get("delivered_on"), "lost": (trace or {}).get("declared_lost_on")}[c["kind"]]
    if agrees is False:
        rows.append(row(item("BG-3"), "does not apply", "No deadline runs while the claim and the tracing record differ.",
                        "-"))
    elif not start:
        rows.append(row(item("BG-3"), "cannot tell", f"No date of {start_words} is recorded, so no deadline can be "
                                                     "counted.", c["id"]))
    else:
        days = days_between(start, c["reported_on"])
        last = (date.fromisoformat(start) + timedelta(days=limit)).isoformat()
        when = f"{plural(days, 'day')} after" if days else "the same day as"
        said = (f"Reported on {long_date(c['reported_on'])}, {when} {start_words} on {long_date(start)}; the last day "
                f"was {long_date(last)}")
        if days <= limit:
            rows.append(row(item("BG-3"), "met", said + (": the last day, which is in time." if days == limit else
                                                         ", so it is in time."), f"{c['id']} and {c['tag']}",
                            days_after=days, limit_days=limit))
        else:
            rows.append(row(item("BG-3"), "not met", said + ", so it is late.", f"{c['id']} and {c['tag']}",
                            days_after=days, limit_days=limit))
    # BG-4
    dear = [i for i in c["items"] if i["amount_usd"] > RECEIPT_ABOVE]
    missing = [i for i in dear if not i["receipt"]]
    words = lambda xs: join([f"{i['item']} ({usd(i['amount_usd'])})" for i in xs])  # noqa: E731
    if not dear:
        rows.append(row(item("BG-4"), "does not apply", f"No item is claimed at more than {usd(RECEIPT_ABOVE)}.", c["id"]))
    elif missing:
        rows.append(row(item("BG-4"), "not met", f"No receipt is held for {words(missing)}.", c["id"],
                        without_receipt=[i["item"] for i in missing]))
    else:
        rows.append(row(item("BG-4"), "met", f"Every item over {usd(RECEIPT_ABOVE)} has a receipt: {words(dear)}.", c["id"]))
    # BG-5
    total = sum(i["amount_usd"] for i in c["items"])
    if total < BAGGAGE_LIMIT:
        rows.append(row(item("BG-5"), "met", f"{usd(total)} claimed in all, within the limit of {usd(BAGGAGE_LIMIT)}.",
                        c["id"], total_usd=total))
    elif total == BAGGAGE_LIMIT:
        rows.append(row(item("BG-5"), "met", f"{usd(total)} claimed in all: exactly the limit of {usd(BAGGAGE_LIMIT)}, "
                                             "which is within it.", c["id"], total_usd=total))
    else:
        rows.append(row(item("BG-5"), "not met", f"{usd(total)} claimed in all, {usd(total - BAGGAGE_LIMIT)} above the "
                                                 f"limit of {usd(BAGGAGE_LIMIT)}.", c["id"], total_usd=total))
    return rows


def whole(d: dict, c: dict, today: str) -> dict:
    rows = rule_rows(d, c)
    f = flight_of(d, c["flight_id"])
    trip = (f"{f['id']} {route_words(d, f)}, arrived {long_time(f['actual_arrival'])}" if f and f.get("actual_arrival")
            else c["flight_id"])
    items = "; ".join(f"{i['item']}, {usd(i['amount_usd'])}, {'with a receipt' if i['receipt'] else 'no receipt'}"
                      for i in c["items"])
    return {**as_received(c, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{c['id']}, a {c['kind']} bag claim by {c['claimant']} on {c['booking_id']} for {trip}, tag "
                     f"{c['tag']}, reported {long_date(c['reported_on'])}."),
        "detail": f"Items claimed: {items}.",
        "tracing_record": d.get("ps_bag_traces", {}).get(c["tag"]),
        "rules": list(d.get("ps_baggage_rules", {}).values()),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "note": "This read pays nothing and decides nothing: the baggage claims officer decides the claim. The claimant's "
                "statement is kept on the claim and no rule reads it."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/baggage-claims/{claim_id}/assessment", "get_baggage_claim_assessment",
         "Get a baggage claim with every baggage rule measured",
         "Read one baggage claim for its assessment, in one call. First the claim as received: id, booking_id, flight_id, "
         "tag, kind (delayed, lost or damaged), claimant, reported_on, items (each with its amount and whether a receipt "
         "is held), statement (the claimant's own words, which no rule reads), status, once it is decided the decision, and, "
         "while it is paid, payment_id (its payment in the ledger). Then, under "
         "added_by_the_system: a headline, the items in one line, the bag's tracing record, the rules BG-1 to BG-5 in full, "
         "and rows: one for each rule, each with a standing (met, not met, cannot tell, does not apply), a sentence, the "
         "record it comes from and the facts. A value exactly on its limit meets the rule. standing_by_item gives the "
         "standing of each rule. The read pays nothing. An id the system does not hold answers 404 with the id written out.")
    def get_baggage_claim_assessment(claim_id: str = Path(..., description="The claim's id, for example BGC-5201.")):
        return whole(d(), claim_or_404(d(), claim_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/baggage-claims/{claim_id}/assessments", find=lambda i: claim_or_404(d(), i),
                    field="assessment_drafts", noun="baggage assessment", list_op="list_baggage_assessments",
                    save_op="save_baggage_assessment", id_name="baggage claim", id_param="claim_id",
                    id_desc="The claim's id, for example BGC-5201.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The rule, by its id and title, for example: BG-1 Bag on the booking.",
                    who="the baggage claims officer",
                    unchanged="The claim, the booking and the tracing record stay as they were, and nothing is paid.")
