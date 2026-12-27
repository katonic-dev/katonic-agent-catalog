"""Engineering, the maintenance controller's changes on a deferred defect: the extension of its deferral (DER-1 to
DER-3) and its closure (DER-4 and DER-5), and the read that lists the rules of the engineering system's changes.

Every rule is measured on the records as they stand, never on a draft. An extension is written on the defect in the one
form an extension has. A closure takes the parts of the job card from stores. Neither releases an aircraft to service.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Annotated

from fastapi import Path
from pydantic import BeforeValidator, Field

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import days_between, long_date
from .decisions import (NOTHING, DraftVersion, StaffName, WrittenText, applied, refuse, register_rules, saved_draft, stamp,
                        taken_before)
from .shared import join, plural

NOT_RELEASED = "It releases no aircraft to service."


def _a_signature(value):
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not re.fullmatch(r"CE-[0-9]{4}", text):
        raise ValueError(f"a certifying signature is CE- and four figures, for example CE-0417. {NOTHING}")
    return text


Days = DraftVersion  # a whole number of 1 or more, and no true or false
Signature = Annotated[str, BeforeValidator(_a_signature)]


class DeferralExtension(ForgivingModel):
    days: Days = Field(..., description="The whole days to add to the last day of the deferral, 1 or more. DER-3 gives the most for each category.")
    reason: WrittenText = Field(..., description="Why the deferral is extended, in plain words.")
    granted_by: StaffName = Field(..., description="The name of the person who grants the extension.")
    draft_version: DraftVersion = Field(..., description="The version of the aircraft's saved deferral review the extension stands on, for example 1.")


class DefectClosure(ForgivingModel):
    rectification: WrittenText = Field(..., description="What was done to rectify the defect, in plain words.")
    certifying_signature: Signature = Field(..., description=(
        "The authorisation number of the certifying engineer who signed the work, as on the technical log: CE- and four figures, for example CE-0417."))
    closed_by: StaffName = Field(..., description="The name of the person who closes the defect in the system.")


def defect_or_404(d: dict, did: str) -> dict:
    ident = (did or "").strip().upper()
    x = d.get("en_defects", {}).get(ident)
    if x is None:
        raise not_found("deferred defect", ident, f"The engineering system holds no deferred defect with that id. {NOTHING}")
    return x


def granted_by(ext: dict) -> str:
    """Who gave an extension. One granted by a named person holds the name; the one the records start with, a role."""
    return f"granted by {ext['by']}" if "draft_version" in ext else f"recorded by the {ext['by']}"


def refuse_closed(x: dict, rule: str = "") -> None:
    """Refuse a closed defect. rule is the opening words of the refusal where a rule forbids the step."""
    if x.get("closure"):
        raise taken_before(f"{rule}{x['id']} was closed", x["closure"])
    if x["status"] != "open":
        raise refuse(f"{rule}{x['id']} is closed already")


def last_day(d: dict, x: dict) -> str | None:
    """The last day of the deferral with any extension, or None when no category is recorded."""
    cat = d["en_deferral_categories"].get(x.get("category") or "")
    if cat is None:
        return None
    days = cat["interval_days"] + (x["extension"]["days"] if x.get("extension") else 0)
    return (date.fromisoformat(x["deferred_on"]) + timedelta(days=days)).isoformat()


def next_check(d: dict, aircraft_id: str, last: str, today: str) -> tuple[dict | None, str]:
    """The aircraft's next planned check against the last day of a deferral: the facts and the sentence."""
    checks = [c for c in d.get("en_planned_checks", {}).values()
              if c["aircraft_id"] == aircraft_id and c["planned_on"] >= today]
    if not checks:
        return None, f"No check of {aircraft_id} is planned."
    check = min(checks, key=lambda c: (c["planned_on"], c["id"]))
    over = days_between(last, check["planned_on"])
    head = f"The next planned check of {aircraft_id}, {check['id']}, is on {long_date(check['planned_on'])}"
    if over > 0:
        said = f"{head}, {plural(over, 'day')} after that last day, so the defect cannot wait for the check."
    elif over == 0:
        said = f"{head}, that last day itself, which is within the deferral."
    else:
        said = f"{head}, {plural(-over, 'day')} before that last day."
    return {"id": check["id"], "planned_on": check["planned_on"], "falls_by_the_last_day": over <= 0,
            "days_after_the_last_day": max(over, 0)}, said


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    register_rules(app, ctx, path="/control-rules", op="list_engineering_control_rules", record_set="en_control_rules",
                   title="engineering control rules",
                   about="DER-1 to DER-5 govern the extension and the closure of a deferred defect, and AOR-1 to AOR-3 the "
                         "filing of a mandatory occurrence with the authority.")

    @reg(app, "post", "/deferred-defects/{defect_id}/extension", "grant_deferral_extension",
         "Grant an extension of a deferral (change)",
         "Extend the deferral of one open defect by a number of days, in the name of the person who grants it. The answer "
         "gives the extension with its reference (EXT-3121-1 for DFR-3121), the last day it moves to, and the aircraft's "
         "next planned check with whether it falls by that day. A deferral is extended once (DER-1), up to and including its "
         "last day (DER-2), by at most half the interval of its category, rounded down, exactly that many days included "
         "(DER-3). The rules are measured on the defect as it stands and not on the draft. It closes no defect and releases "
         "no aircraft. Refused with 404 for a deferred defect the system does not hold. Refused with 409 when the defect is "
         "closed, when it was extended before (DER-1), when its aircraft has no saved deferral review with that version, "
         "when no category is recorded or the days are more than DER-3 allows, and when the deferral is overdue (DER-2). "
         "Refused with 422 when a name or a reason is blank, the days are not a whole number of 1 or more, or a field is "
         "missing. After a refusal nothing is changed.")
    def grant_deferral_extension(body: DeferralExtension, defect_id: str = Path(
            ..., description="The deferred defect's id, for example DFR-3121.")):
        with st.lock:
            d, today = st.data, st.settings.airline_today.isoformat()
            x = defect_or_404(d, defect_id)
            refuse_closed(x)
            old = x.get("extension")
            if old:
                raise refuse(f"A deferral is extended once under DER-1, and {x['id']} was extended by "
                             f"{plural(old['days'], 'day')} under {old['reference']}, {granted_by(old)} on "
                             f"{long_date(old['granted_on'])}")
            file = next(f for f in d["en_review_files"] if f["id"] == x["aircraft_id"])
            saved_draft(file, "review_drafts", body.draft_version, "deferral review")
            last = last_day(d, x)
            if last is None:
                raise refuse(f"{x['id']} has no deferral category recorded, so its last day and the most days of DER-3 cannot "
                             "be counted")
            over = days_between(last, today)
            if over > 0:
                raise refuse(f"A deferral is extended up to and including its last day under DER-2, and {x['id']} is overdue: "
                             f"its last day was {long_date(last)}, {plural(over, 'day')} ago")
            most = d["en_control_rules"]["DER-3"]["most_days"][x["category"]]
            if body.days > most:
                raise refuse(f"An extension of category {x['category']} is at most {plural(most, 'day')} under DER-3, and "
                             f"{plural(body.days, 'day')} were asked for on {x['id']}")
            who = stamp(ctx, body.granted_by)
            x["extension"] = {"granted_on": who["on"], "days": body.days, "by": who["by"],
                              "reference": f"EXT-{x['id'].split('-', 1)[1]}-1", "reason": body.reason,
                              "draft_version": body.draft_version}
            st.save()
            moved = last_day(d, x)
            check, said = next_check(d, x["aircraft_id"], moved, today)
            edge = f", exactly the most DER-3 allows for category {x['category']}" if body.days == most else ""
            return applied(x["id"], f"{x['id']} is extended by {plural(body.days, 'day')}{edge}, under "
                                    f"{x['extension']['reference']}: its last day moves from {long_date(last)} to "
                                    f"{long_date(moved)}. {said} The defect stays open. {NOT_RELEASED}",
                           aircraft_id=x["aircraft_id"], status=x["status"], extension=dict(x["extension"]),
                           last_day_before=last, last_day=moved, days_left=days_between(today, moved),
                           next_planned_check=check)

    @reg(app, "post", "/deferred-defects/{defect_id}/closure", "close_deferred_defect",
         "Close a deferred defect (change)",
         "Close one open deferred defect with its rectification and the certifying signature (DER-4), and take the "
         "parts of its job card from stores (DER-5). Exactly the quantity needed in stores is enough. The answer "
         "gives the closure, each part taken with what stores hold after it, and how the day stands to the last day "
         "of the deferral. An overdue deferral can be closed, and so can one not yet due. The closed defect leaves "
         "the aircraft's deferral review and the work package of its check. It records what an engineer signed: it "
         "releases no aircraft to service. Refused with 404 for a deferred defect the system does not hold. Refused "
         "with 409 when the defect is closed already (DER-4), when no job card is held for it (DER-5), and when "
         "stores hold fewer of a part than the card needs, with the part and both counts (DER-5). Refused with 422 "
         "when the signature is not CE- and four figures, the rectification or the name is blank, or a field is "
         "missing. After a refusal nothing is changed.")
    def close_deferred_defect(body: DefectClosure, defect_id: str = Path(
            ..., description="The deferred defect's id, for example DFR-3121.")):
        with st.lock:
            d, today = st.data, st.settings.airline_today.isoformat()
            x = defect_or_404(d, defect_id)
            refuse_closed(x, "A deferred defect is closed once under DER-4, and ")
            card = next((c for c in d["en_job_cards"] if c["source"] == x["id"]), None)
            if card is None:
                raise refuse(f"No job card is held for {x['id']}, and a deferred defect is closed on its job card under DER-5")
            stores = {p["part_number"]: p for p in d["en_stores"]}
            short = []
            for p in card["parts"]:
                held = stores.get(p["part_number"], {"description": "a part stores do not list", "on_hand": 0})
                if held["on_hand"] < p["quantity"]:
                    short.append(f"{held['description']} (part {p['part_number']}), {p['quantity']} needed and "
                                 f"{held['on_hand']} in stores")
            if short:
                raise refuse(f"Stores do not hold the parts {x['id']} needs under DER-5: {'; '.join(short)}")
            taken = []
            for p in card["parts"]:
                held = stores[p["part_number"]]
                held["on_hand"] -= p["quantity"]
                taken.append({"part_number": p["part_number"], "description": held["description"],
                              "quantity": p["quantity"], "left_in_stores": held["on_hand"]})
            x["status"] = "closed"
            x["closure"] = stamp(ctx, body.closed_by, rectification=body.rectification,
                                 certifying_signature=body.certifying_signature, parts_taken=taken)
            st.save()
            last = last_day(d, x)
            left = None if last is None else days_between(today, last)
            when = ("with no last day to measure, as no category is recorded" if left is None
                    else f"on the last day of its deferral, {long_date(last)}" if left == 0
                    else f"{plural(abs(left), 'day')} {'before' if left > 0 else 'after'} the last day of its deferral, "
                         f"{long_date(last)}")
            parts = join([f"{t['quantity']} x {t['description']} (part {t['part_number']}), {t['left_in_stores']} left"
                          for t in taken]) if taken else "none"
            return applied(x["id"], f"{x['id']} is closed on {long_date(today)}, {when}, signed "
                                    f"{body.certifying_signature}. Parts taken from stores: {parts}. The closure records what "
                                    f"the engineer signed. {NOT_RELEASED}",
                           aircraft_id=x["aircraft_id"], status=x["status"],
                           closure={**x["closure"], "parts_taken": [dict(t) for t in taken]}, last_day=last, days_left=left)
