"""Assets, the decisions part: the changes a member of staff makes in this system, and the rules of who decides. The
helper of every change is decisions.py.

decide_device_exception approves or refuses an exception for a device a compliance scan found, and
decide_software_renewal renews a software contract or ends it. Each rests on a saved draft of the agent of its record
and on the system's own read of it, called when the change is made.
"""

from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, conflict, not_found, reg
from ..seed_assets import device_of, software
from ..seed_assets_compliance import CHECK_IN_DAYS, exceptions
from ..seed_assets_decisions import SET
from ..seed_common import d_ago, days_between, long_date, usd
from ..seed_register import named
from .assets_compliance import DRAFTS as SCAN_DRAFTS
from .decisions import (CLOSING, Day, Reason, StaffBody, Version, Whole, authority_read, authority_rules, decide,
                        draft_agrees, measured, must_hold, not_own, once, person_or_404, record_or_404, refused_when,
                        saved_draft)
from .shared import plural, received_only

END = "Nothing was changed."
MOST_SEATS = 10000  # of one renewal
FINANCE = "IT finance manager"


def left_out():
    return None


class DeviceExceptionDecision(StaffBody):
    reason_needed_to: ClassVar[tuple] = ("approve", "refuse")
    draft_version: Version
    decision: Literal["approve", "refuse"] = Field(..., description="approve or refuse.")
    exception_from: Literal["encryption", "check-in", "management"] = Field(
        ..., description="What the device is out of compliance in, and the exception is from: encryption, check-in or management.")
    ends_on: Day = Field(default_factory=left_out, description=(
        "The last day of the exception, as YYYY-MM-DD: from the company date to 90 days after it. Needed to approve, and "
        "not given to refuse."))
    reason: Reason = Field("", description=(
        "Why, in at least 10 characters. Needed for both decisions: the exception on file keeps it."))

    @model_validator(mode="after")
    def _end_given(self):
        if self.decision == "approve" and not self.ends_on:
            raise ValueError(f"ends_on: to approve needs the last day of the exception. {CLOSING}")
        if self.decision == "refuse" and self.ends_on:
            raise ValueError(f"ends_on: a refusal has no last day. {CLOSING}")
        return self


class SoftwareRenewalDecision(StaffBody):
    reason_needed_to: ClassVar[tuple] = ("end", "refuse")
    draft_version: Version
    decision: Literal["renew", "end", "refuse"] = Field(..., description=(
        "renew; end, to end the contract; or refuse, for the IT finance manager alone, to send a renewal that costs more back."))
    seats: Whole = Field(default_factory=left_out, le=MOST_SEATS, description=(
        "The seats to renew. Left out, they are the seats the system proposes, or, for the second approval, the seats of "
        "the first. Not given to end or to refuse."))
    reason: Reason = Field("", description=(
        "Why, in at least 10 characters. Needed to end the contract, to refuse, to renew other seats than the system proposes, "
        "to renew after a refusal, and after the notice date."))

    @model_validator(mode="after")
    def _no_seats_to_end(self):
        if self.decision != "renew" and self.seats is not None:
            raise ValueError(f"seats: to {self.decision} there are no seats to renew. {CLOSING}")
        return self


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "assets", SET)

    def today() -> str:
        return st.settings.company_today.isoformat()

    def out_in(device: dict, respect: str, day: str) -> bool:
        """Whether a device is out of compliance in one respect on the day of a scan."""
        if respect == "encryption":
            return not device.get("encrypted")
        if respect == "management":
            return not device.get("managed")
        last = device.get("last_check_in")
        return not last or days_between(last, day) > CHECK_IN_DAYS

    @reg(app, "post", "/compliance-scans/{compliance_scan_id}/devices/{device_id}/exception", "decide_device_exception",
         "Approve or refuse an exception for a device out of compliance (change)",
         "Decide on an exception for one device a compliance scan found, in the name of the IT compliance lead (IT-AU-31). "
         "To approve puts an exception on file, with who approved it, the reason and its last day; the review of the scan "
         "then shows the device as the exception leaves it. To refuse puts none on file. Either way the decision is kept on "
         "the scan, in exception_decisions, one for each device and each respect it is out of compliance in. The device "
         "itself is not changed. An exception that ends exactly 90 days after the company date is allowed. A reason is "
         "needed for both decisions, and ends_on to approve: without one the answer is 422. A refusal has no last day: with "
         "ends_on it answers 422. A device the scan did not find answers 404. The answer gives the decision, the scan as held "
         "(compliance_scan), the exception put on file, or none for a refusal, and a message. "
         + refused_when("compliance scan", END,
                        "a decision on the device in that respect is on the scan already",
                        "the person is not the IT compliance lead",
                        "the person keeps or holds the device (IT-AU-1)",
                        "no compliance exception list with that version is saved on the scan, or its row on the device does "
                        "not show the standing the records show",
                        "the device is not out of compliance in that respect",
                        "an exception from the same is running for the device",
                        "to approve, an earlier exception from the same is on file, for the rules say nothing of one that "
                        "follows another",
                        "to approve, the last day is before the company date or more than 90 days after it"))
    def decide_device_exception(
            body: DeviceExceptionDecision,
            compliance_scan_id: str = Path(..., description="The compliance scan's id, for example DCS-8306."),
            device_id: str = Path(..., description="The id of a device the scan found, for example DVC-9210.")):
        with st.lock:
            d, who, respect = st.data, body.decided_by, body.exception_from
            scan = record_or_404(d["as_compliance_scans"], "compliance scan", compliance_scan_id, END)
            did = device_id.strip().upper()
            if did not in scan["devices_found"]:
                raise not_found("device", did, f"{scan['id']} found no device with that id. {END}")
            person_or_404(d, who, END)
            item = f"{did} {respect}"
            once(d, scan, END, field="exception_decisions", item=item)
            held_as = must_hold(d, "IT-AU-31", scan, who, END)
            device = device_of(d, did) or {}
            not_own(d, device, {"kept_by": f"keeps {did}, so an exception for it is their own",
                                "assigned_to": f"holds {did}, so an exception for it is their own"}, who, END)
            draft = saved_draft(scan, "compliance_drafts", body.draft_version, "compliance exception list", END)

            def standing() -> dict:
                found = measured(app, "get_compliance_scan_review", scan["id"])["added_by_the_company"]["measures"]
                return next(m for m in found if m["item"] == did)

            now = standing()
            draft_agrees(draft, [now], END, item=did)
            if not device:
                raise conflict(f"{now['sentence']} {END}")
            if not out_in(device, respect, scan["scanned_on"]):
                raise conflict(f"{did} is not out of compliance in its {respect}, so there is nothing to decide. The review "
                               f"of {scan['id']} says of it: {now['sentence']} {END}")
            approve = body.decision == "approve"
            earlier = sorted((e for e in exceptions(d).values()
                              if e["device_id"] == did and e["exception_from"] == respect),
                             key=lambda e: (e["approved_on"], e["id"]))
            if earlier:
                last = earlier[-1]
                if last["ends_on"] >= today() and now["standing"] != "exception not valid":
                    raise conflict(f"{last['id']}, an exception from {respect} for {did}, runs until "
                                   f"{long_date(last['ends_on'])}. The review of {scan['id']} says of the device: "
                                   f"{now['sentence']} {END}")
                if approve:
                    raise conflict(f"{last['id']} is on file for {did} from {respect} already, and the rules say nothing of an "
                                   f"exception that follows another. The review of {scan['id']} says of the device: "
                                   f"{now['sentence']} {END}")
            made = {}
            if approve:
                most = authority_rules(d)["IT-AU-31"]["limit"]["days"]
                days = days_between(today(), body.ends_on)
                if days < 0:
                    raise conflict(f"The last day, {long_date(body.ends_on)}, is before the company date, "
                                   f"{long_date(today())}. {END}")
                if days > most:
                    raise conflict(f"An exception that ends on {long_date(body.ends_on)} runs {days} days, more than the {most} "
                                   f"IT-AU-31 and IT-DC-3 allow. The last day allowed is "
                                   f"{long_date(d_ago(st.settings.company_today, -most))}. {END}")
                taken = {i for held in d.values() if isinstance(held, dict) for i in held}
                xid = st.next_free("as_exception", 1, taken, lambda n: f"DCX-{n}")
                made = {"id": xid, "device_id": did, "exception_from": respect, "reason": body.reason,
                        "asked_by": device.get("kept_by") or device.get("assigned_to"), "approved_by": who,
                        "approved_on": today(), "ends_on": body.ends_on, "follows": None}
                d["as_compliance_exceptions"][xid] = made
            decision = decide(st, scan, decision=body.decision, decided_by=who, held_as=held_as,
                              rule_ids=["IT-AU-31", "IT-DC-2", "IT-DC-3"], draft_version=draft["version"],
                              reason=body.reason, field="exception_decisions", item=item, device_id=did,
                              exception_from=respect, ends_on=body.ends_on, exception_id=made.get("id"))
            if approve:
                message = (f"{made['id']} is on file: an exception from {respect} for {did}, approved by {named(d, who)}, until "
                           f"{long_date(body.ends_on)}. The device is not changed. get_compliance_scan_review shows it: "
                           f"{standing()['sentence']} list_compliance_exceptions lists it.")
            else:
                message = (f"The exception from {respect} for {did} is refused by {named(d, who)}. No exception is on file for "
                           f"it from this decision, and the device is not changed. get_compliance_scan_review shows the "
                           "decision, and the device as before.")
            return {"applied": True, "kind": "change", "compliance_scan_id": scan["id"], "device_id": did,
                    "decision": decision, "compliance_scan": received_only(scan, SCAN_DRAFTS), "exception": made or None,
                    "message": message}

    @reg(app, "post", "/software-renewals/{renewal_id}/decision", "decide_software_renewal",
         "Renew, lower or end a software contract (change)",
         "Decide on one software renewal: renew the contract for the new term, at the seats the system proposes or at "
         "others, or end it. Up to and on the vendor's notice date the contract owner decides (IT-AU-32); after it the IT "
         "manager does, with a reason (IT-AU-33). A renewal that costs more for the new term than for the term before is "
         "approved by the IT finance manager as well: the first approval is kept in approvals and the renewal waits, and it "
         "is made with the second. The IT finance manager may refuse instead, with a reason: the refusal is kept in approvals "
         "too, and the renewal goes back to the person who approved it first, who renews it again with a reason or ends the "
         "contract. After the notice date the seats are not lowered for a new term, but the contract may still be ended, for "
         "then there is no new term. The decision is kept on the renewal, with the seats and the cost of the new term. The "
         "seats bought on the product stay as they are until the new term starts, no seat is taken back and no vendor is "
         "written to. To end and to refuse take a reason and no seats: otherwise the answer is 422. A renewal is for at "
         f"most {MOST_SEATS} seats. "
         + refused_when("software renewal", END,
                        "the renewal is decided, or the person has given the first approval already",
                        "the person does not hold the decision: the contract owner, after the notice date the IT manager, "
                        "and for the second approval the IT finance manager",
                        "no renewal usage brief with that version is saved on the renewal, or it does not show the standings "
                        "the records show",
                        "the IT finance manager sends end in place of the second approval, or other seats than the first "
                        "approval",
                        "to refuse, no first approval waits for the IT finance manager",
                        "after the notice date or after a refusal, no reason is given",
                        "to renew after the notice date, the seats are fewer than those bought",
                        "to renew, the seats are none, fewer than those in use or fewer than the contract's minimum, or more "
                        "seats are assigned than bought",
                        "other seats than the system proposes are renewed with no reason"))
    def decide_software_renewal(
            body: SoftwareRenewalDecision,
            renewal_id: str = Path(..., description="The software renewal's id, for example RNW-8507.")):
        with st.lock:
            d, who = st.data, body.decided_by
            r = record_or_404(d["as_renewals"], "software renewal", renewal_id, END)
            person_or_404(d, who, END)
            once(d, r, END)
            last = next(reversed(r.get("approvals", [])), None)  # an approval that waits, or a refusal that sent it back
            first, sent_back = (None, last) if last and last["decision"] == "refuse" else (last, None)
            if first and first["decided_by"] == who:
                raise conflict(f"{named(d, who)} approved {r['id']} on {long_date(first['decided_on'])}, for "
                               f"{plural(first['seats'], 'seat')}, and nobody gives two approvals. It waits for the {FINANCE}. {END}")
            added = measured(app, "get_renewal_review", r["id"])["added_by_the_company"]
            by_rule = {m["item"]: m for m in added["measures"]}
            late = by_rule["IT-RN-4"]["facts"]["days_to_the_notice_date"] < 0
            if first:
                rule, roles, why = "IT-AU-32", (FINANCE,), f"The first approval of {r['id']} is given. {END}"
            elif late:
                rule, roles, why = "IT-AU-33", None, f"{by_rule['IT-RN-4']['sentence']} {END}"
            else:
                rule, roles, why = "IT-AU-32", None, END
            held_as = must_hold(d, rule, r, who, why, roles)
            draft = saved_draft(r, "renewal_brief_drafts", body.draft_version, "renewal usage brief", END)
            draft_agrees(draft, added["measures"], END)
            if first and body.decision == "end":
                raise conflict(f"The {FINANCE} approves the cost of a renewal and does not end the contract: refuse sends it "
                               f"back. {r['id']} waits with the approval of {named(d, first['decided_by'])}. {END}")
            if first and body.seats not in (None, first["seats"]):
                raise conflict(f"The first approval of {r['id']} is for {plural(first['seats'], 'seat')}, and the second is "
                               f"sent for {body.seats}. Both are for the same seats. {END}")
            if body.decision == "refuse" and not first:
                raise conflict(f"No approval of {r['id']} waits for the {FINANCE}, so there is nothing to refuse. A contract "
                               f"that is not renewed is ended. {END}")
            if late and not first and not body.reason:
                raise conflict(f"After the notice date a decision on a renewal takes a reason (IT-AU-33). "
                               f"{by_rule['IT-RN-4']['sentence']} {END}")
            if sent_back and not body.reason:
                raise conflict(f"{r['id']} was refused by {named(d, sent_back['decided_by'])} on "
                               f"{long_date(sent_back['decided_on'])}: \"{sent_back['reason']}\" To renew it after that takes a "
                               f"reason (IT-AU-32). {END}")
            product = software(d)[r["product_id"]]
            bought, proposed = product["seats_bought"], added["seats_proposed"]
            seats, more = None, {}
            waits = False
            if body.decision == "renew":
                seats = first["seats"] if first else body.seats or proposed
                used, least = by_rule["IT-RN-1"]["facts"]["seats_in_use"], r.get("minimum_seats") or 0
                if by_rule["IT-RN-2"]["standing"] == "rules silent":
                    raise conflict(f"{by_rule['IT-RN-2']['sentence']} (IT-RN-2) {END}")
                no = f"{r['id']} cannot be renewed for {plural(seats, 'seat')}"
                if not seats:
                    raise conflict(f"{no}: end the contract, or say how many seats to renew and why. "
                                   f"{by_rule['IT-RN-1']['sentence']} {END}")
                if seats < used:
                    raise conflict(f"{no}, fewer than the {used} in use (IT-RN-1). "
                                   f"{by_rule['IT-RN-1']['sentence']} {END}")
                if seats < least:
                    raise conflict(f"{no}, fewer than the contract's minimum of {least} (IT-RN-3). "
                                   f"{by_rule['IT-RN-3']['sentence']} {END}")
                if late and seats < bought:
                    raise conflict(f"{no}, fewer than the {bought} bought (IT-RN-4). "
                                   f"{by_rule['IT-RN-4']['sentence']} {END}")
                if seats != proposed and not first and not body.reason:
                    raise conflict(f"The system proposes {plural(proposed, 'seat')}. To renew {seats} takes a reason. {END}")
                before = round(bought * product["price_per_seat_per_year"], 2)
                after = round(seats * r["new_price_per_seat_per_year"], 2)
                waits = after > before and not first
                more = {"seats": seats, "cost_of_the_term_before": before, "cost_of_the_new_term": after}
            if body.decision == "refuse":
                more = {k: first[k] for k in ("seats", "cost_of_the_term_before", "cost_of_the_new_term")}
            rule_ids = [rule, "IT-RN-5"] if first or waits else [rule]
            made = dict(decision=body.decision, decided_by=who, held_as=held_as, rule_ids=rule_ids,
                        draft_version=draft["version"], reason=body.reason, **more)
            if waits:
                r["status"] = f"awaiting the {FINANCE}"
                decision = decide(st, r, field="approvals", one_of_several=True, **made)
                message = (f"{named(d, who)} approves {r['id']} for {plural(seats, 'seat')}. The new term costs "
                           f"{usd(after)}, against {usd(before)} for the term before, so it waits for the {FINANCE} as well "
                           "(IT-AU-32). Nothing is renewed yet. get_renewal_review shows the approval.")
            elif body.decision == "refuse":
                r["status"] = f"sent back to the {first['as']}"
                decision = decide(st, r, field="approvals", one_of_several=True, **made)
                message = (f"{named(d, who)} refuses {r['id']} for {plural(first['seats'], 'seat')} at "
                           f"{usd(more['cost_of_the_new_term'])}, and it goes back to the {first['as']}, "
                           f"{named(d, first['decided_by'])}, who renews it again with a reason or ends the contract. Nothing is "
                           "renewed or ended. get_renewal_review shows the refusal.")
            else:
                r["status"] = "renewed" if body.decision == "renew" else "not renewed"
                if first:
                    decide(st, r, field="approvals", one_of_several=True, **made)
                decision = decide(st, r, **made)
                name, ends = f"{product['id']} {product['name']}", long_date(r["term_ends"])
                message = (f"{name} is renewed for the term after {ends}: {plural(seats, 'seat')} for {usd(after)}, against "
                           f"{usd(before)} for the term before. The {plural(bought, 'seat')} bought stay on the product until "
                           "the new term starts, and no seat is taken back." if seats else
                           f"{name} is not renewed: the contract ends on {ends}. The seats stay as they are until then, and "
                           "none is taken back.")
                message += " No vendor is written to. get_renewal_review shows the decision."
            return {"applied": True, "kind": "change", "renewal_id": r["id"], "decision": decision,
                    "renewal": received_only(r, {"renewal_brief_drafts": "renewal_usage_briefs"}), "message": message}
