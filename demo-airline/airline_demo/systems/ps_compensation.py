"""Passenger, the part of Passenger Compensation Eligibility Check: one read of a compensation claim with every rule of
the passenger charter, CE-1 to CE-6, measured against the booking and the flight as operations control recorded it; the
drafts of the assessment.

The claimant's own words are kept on the claim and are not read for any rule: every rule turns on a field. A value
exactly on its limit meets the rule (the 60th day, exactly 180 minutes late, exactly 1,500 km). A cause category the
charter does not name, or none recorded, cannot be told. The amount (CE-6) is worked out only when every other rule is
met; it does not apply when one is not met. A payment made for the claim itself does not count against it under CE-5.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, not_found, reg
from ..seed_common import days_between, long_date, long_time, minutes_between
from ..seed_operations import HOME, flight_of, name_of, route_words, station_of
from ..seed_passenger import OUTSIDE_CONTROL, WITHIN_CONTROL, booking_of, compensation_claim_of
from .shared import as_received, join, plural, register_drafts, row

OWN = {"assessment_drafts": "compensation_assessments"}
MARKS = ("met", "not met", "cannot tell", "does not apply")
PROPOSALS = ("for the claims officer, not eligible as assessed", "for the claims officer, the records do not settle it",
             "for the claims officer, eligible as assessed")
BANDS = ((1500, 250), (3500, 400), (None, 600))


def claim_or_404(d: dict, cid: str) -> dict:
    c = compensation_claim_of(d, cid)
    if c is None:
        raise not_found("compensation claim", cid.strip().upper(), "The passenger system holds no compensation claim with "
                                                                   "that id. Nothing else was looked up and nothing was saved.")
    return c


def distance_of(d: dict, f: dict) -> int | None:
    other = f["destination"] if f["origin"] == HOME else f["origin"]
    s = station_of(d, other)
    return s.get("distance_km_from_home") if s else None


def rule_rows(d: dict, c: dict) -> list[dict]:
    rules = d.get("ps_compensation_rules", {})
    b, f = booking_of(d, c["booking_id"]), flight_of(d, c["flight_id"])

    def item(rid):
        return f"{rid} {rules[rid]['title']}"

    rows = []
    # CE-1
    if b is None:
        rows.append(row(item("CE-1"), "cannot tell", f"The passenger system holds no booking {c['booking_id']}.", c["id"]))
    elif c["flight_id"] in b["segments"]:
        rows.append(row(item("CE-1"), "met", f"{c['flight_id']} is on the journey of {b['id']} ({join(b['segments'])}).",
                        b["id"], journey=b["segments"]))
    else:
        rows.append(row(item("CE-1"), "not met", f"The journey of {b['id']} holds {join(b['segments'])}; "
                                                 f"{c['flight_id']} is not on it.", b["id"], journey=b["segments"]))
    # CE-2
    if f is None:
        rows.append(row(item("CE-2"), "cannot tell", f"The operations system holds no flight {c['flight_id']}.", c["id"]))
    else:
        days = days_between(f["scheduled_departure"][:10], c["received_on"])
        said = (f"{c['flight_id']} was scheduled on {long_date(f['scheduled_departure'])} and the claim was received on "
                f"{long_date(c['received_on'])}, " + (f"{plural(days, 'day')} after it" if days else "the day of the flight"))
        if days <= 60:
            exact = ": the 60th day, which is in time." if days == 60 else ", within the 60 days."
            rows.append(row(item("CE-2"), "met", said + exact, f"{c['id']} and {c['flight_id']}", days_after_the_flight=days))
        else:
            rows.append(row(item("CE-2"), "not met", said + ", after the 60 days.", f"{c['id']} and {c['flight_id']}",
                            days_after_the_flight=days))
    # CE-3
    if f is None:
        rows.append(row(item("CE-3"), "cannot tell", f"The operations system holds no flight {c['flight_id']}.", c["id"]))
    elif f["status"] in ("cancelled", "diverted"):
        rows.append(row(item("CE-3"), "met", f"{c['flight_id']} was {f['status']}, as operations control recorded it.",
                        c["flight_id"]))
    elif not f.get("actual_arrival"):
        rows.append(row(item("CE-3"), "cannot tell", f"No arrival time is recorded on {c['flight_id']}.", c["flight_id"]))
    else:
        late = minutes_between(f["scheduled_arrival"], f["actual_arrival"])
        said = (f"{c['flight_id']} was due at {long_time(f['scheduled_arrival'])} and arrived "
                f"{long_time(f['actual_arrival'])}, {late} minutes late")
        if late >= 180:
            exact = ": exactly 180 minutes, which is enough." if late == 180 else ", 180 minutes or more."
            rows.append(row(item("CE-3"), "met", said + exact, c["flight_id"], minutes_late=late))
        else:
            rows.append(row(item("CE-3"), "not met", said + ", less than 180 minutes.", c["flight_id"], minutes_late=late))
    # CE-4
    cause = (f or {}).get("cause_category")
    if f is None:
        rows.append(row(item("CE-4"), "cannot tell", f"The operations system holds no flight {c['flight_id']}.", c["id"]))
    elif not cause:
        rows.append(row(item("CE-4"), "cannot tell", f"No cause category is recorded on {c['flight_id']}, so the rule "
                                                     "cannot be applied.", c["flight_id"]))
    elif cause in WITHIN_CONTROL:
        rows.append(row(item("CE-4"), "met", f"Operations control recorded the cause of {c['flight_id']} as {cause}, "
                                             "within the airline's control.", c["flight_id"], cause=cause))
    elif cause in OUTSIDE_CONTROL:
        rows.append(row(item("CE-4"), "not met", f"Operations control recorded the cause of {c['flight_id']} as {cause}, "
                                                 "outside the airline's control under CE-4.", c["flight_id"], cause=cause))
    else:
        rows.append(row(item("CE-4"), "cannot tell", f"Operations control recorded the cause of {c['flight_id']} as "
                                                     f"{cause}, which CE-4 does not name.", c["flight_id"], cause=cause))
    # CE-5
    on_flight = [p for p in (b or {}).get("compensation_paid", []) if p["flight_id"] == c["flight_id"]]
    paid = [p for p in on_flight if p.get("claim_id") != c["id"]]  # the claim's own payment is not one before it
    if b is None:
        rows.append(row(item("CE-5"), "cannot tell", f"The passenger system holds no booking {c['booking_id']}.", c["id"]))
    elif paid:
        p = paid[0]
        rows.append(row(item("CE-5"), "not met", f"{p['reference']}: USD {p['amount_usd']:,} was paid on {b['id']} for "
                                                 f"{c['flight_id']} on {long_date(p['paid_on'])}.", p["reference"]))
    elif on_flight:
        p = on_flight[0]
        rows.append(row(item("CE-5"), "met", f"{p['reference']}: USD {p['amount_usd']:,} was paid on {b['id']} for this claim "
                                             f"on {long_date(p['paid_on'])}, and no other compensation for {c['flight_id']}.",
                        p["reference"]))
    else:
        rows.append(row(item("CE-5"), "met", f"No compensation is recorded as paid on {b['id']} for {c['flight_id']}.",
                        b["id"]))
    # CE-6
    others = [r for r in rows]
    failed = [r["item"].split(" ")[0] for r in others if r["standing"] == "not met"]
    unknown = [r["item"].split(" ")[0] for r in others if r["standing"] == "cannot tell"]
    km = distance_of(d, f) if f else None
    if failed:
        rows.append(row(item("CE-6"), "does not apply", f"No amount is worked out, since {join(failed)} "
                                                        f"{'is' if len(failed) == 1 else 'are'} not met.", "-"))
    elif unknown or km is None or b is None:
        rows.append(row(item("CE-6"), "cannot tell", f"No amount is worked out while {join(unknown) or 'the route'} "
                                                     "cannot be told.", "-"))
    else:
        each = next(amount for limit, amount in BANDS if limit is None or km <= limit)
        band = ("up to 1,500 km" if each == 250 else "more than 1,500 km and up to 3,500 km" if each == 400
                else "more than 3,500 km")
        total = each * b["party_size"]
        exact = ", exactly on the band's limit" if km in (1500, 3500) else ""
        rows.append(row(item("CE-6"), "met", f"The route from {name_of(d, f['origin'])} to {name_of(d, f['destination'])} is {km:,} km from the home base, {band}"
                                             f"{exact}: USD {each:,} for each of {plural(b['party_size'], 'passenger')}, "
                                             f"USD {total:,} in all.", f"{c['flight_id']} and {b['id']}",
                        distance_km=km, amount_each_usd=each, amount_usd=total))
    return rows


def whole(d: dict, c: dict, today: str) -> dict:
    rows = rule_rows(d, c)
    f, b = flight_of(d, c["flight_id"]), booking_of(d, c["booking_id"])
    party = f" ({plural(b['party_size'], 'passenger')})" if b else ""
    if f:
        head = (f"{c['id']}, a compensation claim by {c['claimant']} on {c['booking_id']}{party} for {f['id']} "
                f"{route_words(d, f)}, scheduled {long_time(f['scheduled_departure'])}, received "
                f"{long_date(c['received_on'])}.")
        if f["status"] in ("cancelled", "diverted"):
            how = f"{f['status']}"
        elif f.get("actual_arrival"):
            how = (f"{f['status']}, arrived {long_time(f['actual_arrival'])}, "
                   f"{minutes_between(f['scheduled_arrival'], f['actual_arrival'])} minutes late")
        else:
            how = f["status"]
        detail = (f"As operations control recorded {f['id']}: {how}. Cause category: "
                  f"{f.get('cause_category') or 'none recorded'}.")
    else:
        head = f"{c['id']}, a compensation claim by {c['claimant']} on {c['booking_id']} for {c['flight_id']}, received {long_date(c['received_on'])}."
        detail = f"The operations system holds no flight {c['flight_id']}."
    return {**as_received(c, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": head,
        "detail": detail,
        "rules": list(d.get("ps_compensation_rules", {}).values()),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "note": "This read pays nothing and decides nothing: the claims officer decides the claim. The claimant's "
                "statement is kept on the claim and no rule reads it."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/compensation-claims/{claim_id}/eligibility", "get_compensation_eligibility",
         "Get a compensation claim with every rule of the charter measured",
         "Read one compensation claim for its eligibility check, in one call. First the claim as received: id, booking_id, "
         "flight_id, claimant, received_on, statement (the claimant's own words, which no rule reads), status, once it is decided "
         "the decision, and, while it is paid, payment_id (its payment in the ledger). Then, "
         "under added_by_the_system: a headline (the claim, the booking with its passengers and the flight), the flight as "
         "operations control recorded it with the cause category, the rules CE-1 to CE-6 in full, and rows: one for each "
         "rule, each with a standing (met, not met, cannot tell, does not apply), a sentence, the record it comes from and "
         "the facts. A value exactly on its limit meets the rule. The amount (CE-6) is worked out only when every other "
         "rule is met. standing_by_item gives the standing of each rule. The read pays nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_compensation_eligibility(claim_id: str = Path(..., description="The claim's id, for example CMC-5101.")):
        return whole(d(), claim_or_404(d(), claim_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/compensation-claims/{claim_id}/assessments", find=lambda i: claim_or_404(d(), i),
                    field="assessment_drafts", noun="compensation assessment", list_op="list_compensation_assessments",
                    save_op="save_compensation_assessment", id_name="compensation claim", id_param="claim_id",
                    id_desc="The claim's id, for example CMC-5101.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The rule, by its id and title, for example: CE-1 On the booking.",
                    who="the claims officer",
                    unchanged="The claim, the booking and the flight stay as they were, and nothing is paid.")
