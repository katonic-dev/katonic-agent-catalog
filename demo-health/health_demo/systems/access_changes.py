"""Access, part 4: the three changes made in the name of a member of staff, registered on the access app.

The referral coordinator books the first appointment of a referral (AU-7). A consultant of the service accepts a referral,
which opens its waiting list entry, or returns it to the referrer, which closes it (AU-8). A consultant of the service
restarts a waiting list clock from the date of a missed appointment (AU-16). Each change asks the measure its read gives
again on the day it is made and quotes the sentence of that measure when it refuses.
"""

from __future__ import annotations

import re
from typing import Annotated, Literal

from fastapi import Path
from pydantic import AfterValidator, Field, model_validator

from ..common import Ctx, not_found, reg
from ..seed_access import ACCEPTED, AWAITING, appointment_of, service_of
from ..seed_common import long_date, long_time
from ..seed_registry import HOSPITAL, flag_of, name_of
from .check_shared import as_date
from .decisions import CHANGED, ChangeModel, OptionalText, StaffId, Text, holder, once, refused, signed
from .flow_shared import flat, join, received_only

RETURNED = "closed, returned to the referrer"
RESTART = "for the clinician to decide on a restart"
TIME = re.compile(r"(.+?)(?:T|t| at | )([01]?[0-9]|2[0-3]):([0-5][0-9])(?::00)?")


def _day_and_time(value: str) -> str:
    found = TIME.fullmatch(" ".join(value.split()))
    day = as_date(found[1]) if found else None
    if day is None:
        raise ValueError("a date of the calendar and a time of day are needed, with no time zone. Write them as "
                         "2026-12-01T10:30.")
    return f"{day}T{int(found[2]):02d}:{found[3]}"


DayAndTime = Annotated[str, AfterValidator(_day_and_time)]  # kept as 2026-12-01T10:30, however it was written


class Booking(ChangeModel):
    booked_by: StaffId = Field(..., description="The staff id of the referral coordinator who books it, for example PRC-220.")
    at: DayAndTime = Field(..., description="The date and the time of day of the appointment, with no time zone, for example "
                                            "2026-11-30T16:00.")
    location: Text = Field(..., description="Where it is held: the id of a clinic of the register, for example CLN-41, or "
                                            "Halverne General Hospital.")


class ReferralDecision(ChangeModel):
    decided_by: StaffId = Field(..., description="The staff id of the consultant of the service who decides, for example PRC-201.")
    decision: Literal["accept", "return to the referrer"] = Field(..., description="accept, or return to the referrer.")
    urgency: Literal["", "routine", "urgent", "two week"] = Field("", description=(
        "The urgency the consultant grades the referral: routine, urgent or two week. Needed to accept, and left out to "
        "return."))
    reason: OptionalText = Field("", description="Why. Needed to return a referral, and to accept one whose statements of "
                                                 "the urgency differ.")

    @model_validator(mode="after")
    def _what_each_decision_needs(self):
        if self.decision == "accept" and not self.urgency:
            raise ValueError("urgency: the urgency the consultant grades the referral is needed to accept it, one of routine, "
                             f"urgent, two week. {self.NOTHING}")
        if self.decision != "accept" and self.urgency:
            raise ValueError(f"urgency: a referral that is returned is not graded. Leave the urgency out. {self.NOTHING}")
        if self.decision != "accept" and not self.reason:
            raise ValueError(f"reason: the reason is needed to return a referral. {self.NOTHING}")
        return self


class ClockRestart(ChangeModel):
    decided_by: StaffId = Field(..., description="The staff id of the consultant of the service who decides, for example PRC-201.")
    appointment_id: Text = Field(..., description="The missed appointment the clock is restarted from, for example APT-6206.")
    reason: Text = Field(..., description="Why the consultant restarts the clock.")


def register(app, ctx: Ctx, *, referral_of, measures_of, appointments_for, booked_states, measure_entry):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    def consultant_of(person_id: str, rule_id: str, service: str) -> dict:
        """The consultant who decides, whose specialty names the service."""
        person = holder(d(), person_id, rule_id)
        if flat(service) not in [flat(part) for part in (person.get("specialty") or "").split(",")]:
            raise refused(f"{person['id']} {person['name']} is a consultant in {person.get('specialty') or 'no specialty'}. Under "
                          f"{rule_id} this decision belongs to a consultant of the service, {service} (AU-1).")
        return person

    def place_of(text: str) -> str:
        """The clinic's id, or the hospital's name, as the appointments held here give the place."""
        if flat(text) == flat(HOSPITAL):
            return HOSPITAL
        for x in d().get("rg_locations", {}).values():
            if x.get("kind") == "clinic" and flat(text) in (flat(x["id"]), flat(x["name"])):
                return x["id"]
        raise not_found("clinic", text.strip(), f"A first appointment is held at a clinic of the register or at {HOSPITAL}. "
                                                f"{CHANGED}")

    ref_p = Path(..., description="The referral's id, for example REF-6102.")

    # ------------------------------------------------------------ a first appointment
    @reg(app, "post", "/referrals/{referral_id}/appointments", "book_first_appointment",
         "Book the first appointment of a referral (change)",
         "Book the first appointment of one open referral, in the name of the referral coordinator (booked_by, a staff id), at a "
         "date and time and at a clinic of the register or Halverne General Hospital. It adds one appointment, from APT-6401 "
         "upward, in the state booked, against the referral, with who booked it and when. The referral itself stays as it is: it "
         "is neither graded nor accepted. A booking on the day it is made is allowed at any hour, and for a two week referral a "
         "booking on the last day to book meets the rule (AU-7, RC-6). Refused with 404 for a referral, a member of staff or a "
         "clinic that is not held. Refused with 409 when the person is not the referral coordinator (AU-1); the referral is "
         "closed; it asks for a procedure or for a service the service table does not hold; a first appointment is already "
         "booked, attended or missed (AU-2); the day is before the organisation's day (AU-7); or, for a two week referral, the "
         "day is after the last day to book or the service does not offer the two week pathway (RC-6). Refused with 422 when "
         "booked_by, at or location is missing or blank, or at is not a date and a time of day without a time zone. A refusal "
         "says that nothing was changed.")
    def book_first_appointment(body: Booking, referral_id: str = ref_p):
        with st.lock:
            r = referral_of(referral_id, CHANGED)
            person = holder(d(), body.booked_by, "AU-7")
            if r["state"] != "open":
                raise refused(f"{r['id']} is not open: its status is {r['status']}. A first appointment is booked against an open "
                              "referral.")
            if r.get("procedure_code"):
                raise refused(f"{r['id']} asks for a procedure, {r['procedure_code']}, and its status is {r['status']}. It takes no "
                              "first appointment.")
            svc = service_of(d(), r["service"])
            by = {m["criterion"]: m for m in measures_of(r)}
            if svc is None:
                raise refused(f"{by['RC-1']['sentence']} No first appointment is booked for it (RC-1).")
            held = [a for a in appointments_for(r["id"]) if a["state"] in booked_states]
            if held:
                raise refused(f"{r['id']} already has a first appointment, {held[0]['id']} on {long_time(held[0]['at'])}, in the "
                              f"state {held[0]['state']}. It is booked once (AU-2).")
            place, day = place_of(body.location), body.at[:10]
            if day < today():
                raise refused(f"{long_date(day)} is before the day of booking, {long_date(today())}. A first appointment is booked "
                              "on or after that day (AU-7).")
            rc6 = by["RC-6"]
            if rc6["standing"] == "not met":
                if not svc["two_week_pathway"]:
                    raise refused(f"{rc6['sentence']} {r['id']} is a two week referral, so no first appointment is booked for it "
                                  "(RC-6).")
                if day > rc6["facts"]["last_day_to_book"]:
                    raise refused(f"{rc6['sentence']} {long_date(day)} is after the last day to book (AU-7, RC-6).")
            appointments = d().setdefault("ac_appointments", {})
            aid = st.next_free("appointment", 6401, appointments, lambda k: f"APT-{k}")
            appointments[aid] = {"id": aid, "patient_id": r["patient_id"], "referral_id": r["id"], "service": r["service"],
                                 "at": body.at, "location": place, "kind": "outpatient appointment", "state": "booked",
                                 "note": body.note, "booking": signed(st, person)}
            st.save()
            said = [f"{aid} is booked against {r['id']} for {r['patient_id']}, {r['service']}, on {long_time(body.at)} at "
                    f"{name_of(d(), place) or place}, by {person['id']} {person['name']}."]
            if rc6["standing"] != "does not apply":
                said.append(next(m["sentence"] for m in measures_of(r) if m["criterion"] == "RC-6"))
            flag = flag_of(d(), r["patient_id"])
            if flag:
                said.append(flag["sentence"])
            return {"applied": True, "kind": "change", "referral_id": r["id"], "appointment": appointments[aid],
                    "message": " ".join(said)}

    # ------------------------------------------------------------ the decision on a referral
    @reg(app, "post", "/referrals/{referral_id}/decision", "decide_referral",
         "Accept a referral or return it to the referrer (change)",
         "Record the decision of a consultant of the service (decided_by, a staff id) on one referral that awaits triage. accept, "
         "with the urgency the consultant grades it, sets the status to accepted, on the waiting list, and opens a waiting list "
         "entry, from WLE-6331 upward, whose clock starts on the received date (WL-1). return to the referrer, with a reason, "
         "closes the referral on the organisation's day and cancels a first appointment that is still booked against it: the "
         "appointment keeps its note and gives the reason in cancelled_because. The urgency on the form and in the letter stay "
         "as the referrer gave them. The decision is kept on the referral with who made it and when. Refused with 404 for a "
         "referral or a member of staff that is not held. Refused with 409 when the person is not a consultant, or not one of "
         "the service (AU-1, AU-8); the referral is already accepted, returned or closed (AU-2); accept is asked for and a "
         "criterion is not met or rules silent, each named with its sentence, a referral graded two week being measured as one "
         "(AU-3, RC-1 to RC-8); or accept is asked for with no reason where the statements of the urgency differ (AU-8, RC-5). "
         "Refused with 422 when decided_by is missing or blank, the decision or the urgency is not one of the words, accept has "
         "no urgency, or a return has no reason or has an urgency. A refusal says that nothing was changed.")
    def decide_referral(body: ReferralDecision, referral_id: str = ref_p):
        with st.lock:
            r = referral_of(referral_id, CHANGED)
            person = consultant_of(body.decided_by, "AU-8", r["service"])
            once(r, "decision")
            if r["state"] != "open" or r["status"] != AWAITING:
                raise refused(f"{r['id']} is already decided: its status is {r['status']}. A decision is made once (AU-2).")
            who = f"{person['id']} {person['name']}"
            if body.decision == "accept":
                measures = measures_of(r, as_two_week=body.urgency == "two week")
                stop = [m for m in measures if m["standing"] in ("not met", "rules silent")]
                if stop:
                    raise refused(f"{r['id']} cannot be accepted with a criterion not met or not covered by the rules (AU-8). "
                                  + " ".join(f"{m['criterion']} {m['standing']}: {m['sentence']}" for m in stop))
                differ = [m for m in measures if m["standing"] == "disagree"]
                if differ and not body.reason:
                    raise refused(" ".join(m["sentence"] for m in differ) + " The consultant writes the reason for the grading "
                                                                            "(AU-8).")
                entries = d().setdefault("ac_waiting_list_entries", {})
                wid = st.next_free("waiting-list-entry", 6331, entries, lambda k: f"WLE-{k}")
                entries[wid] = {"id": wid, "patient_id": r["patient_id"], "referral_id": r["id"], "service": r["service"],
                                "clock_start": r["received_on"], "status": "open", "listed_for": "treatment",
                                "treatment_date": None, "pauses": [], "contacts": [], "clock_restarted_from": None}
                r["decision"] = signed(st, person, body.note, decision=body.decision, urgency=body.urgency, reason=body.reason,
                                       waiting_list_entry_id=wid)
                r["status"] = ACCEPTED
                more = {"waiting_list_entry": entries[wid]}
                message = (f"{r['id']} is accepted by {who} and graded {body.urgency}. {wid} is open on the {r['service']} waiting "
                           f"list, its clock started on {long_date(r['received_on'])}, the received date (WL-1).")
            else:
                cancelled = [a for a in appointments_for(r["id"]) if a["state"] == "booked"]
                for a in cancelled:
                    a["state"] = "cancelled by the hospital"
                    a["cancelled_because"] = f"{r['id']} was returned to the referrer on {long_date(today())}."
                r["decision"] = signed(st, person, body.note, decision=body.decision, reason=body.reason,
                                       cancelled_appointment_ids=[a["id"] for a in cancelled])
                r["status"], r["state"], r["closed_on"] = RETURNED, "closed", today()
                more = {"cancelled_appointments": cancelled}
                message = f"{r['id']} is returned to the referrer by {who} and closed on {long_date(today())}."
                if cancelled:
                    message += f" Its booking is cancelled: {join(a['id'] for a in cancelled)}."
            st.save()
            return {"applied": True, "kind": "change", "referral_id": r["id"],
                    "referral": received_only(r, {"triage_drafts": "referral_triages"}), **more, "message": message}

    # ------------------------------------------------------------ a clock restarted
    @reg(app, "post", "/waiting-list-entries/{entry_id}/clock-restart", "restart_waiting_list_clock",
         "Restart a waiting list clock after a missed appointment (change)",
         "Record that a consultant of the service (decided_by, a staff id) restarts the clock of one waiting list entry from the "
         "date of an appointment the patient missed with no reason recorded, with the reason for the decision. From then on the "
         "days, the weeks waited and the breach date count from that date. The clock start held on the entry stays the received "
         "date of the referral. A clock is restarted once for a referral (AU-16, WL-5). Refused with 404 for an entry, an "
         "appointment or a member of staff that is not held. Refused with 409 when the person is not a consultant, or not one of "
         "the service (AU-1, AU-16); the entry is not open; the clock was restarted before (AU-2); the appointment is not one of "
         "the entry's referral; the hospital cancelled it, it was not missed, or a reason is recorded (WL-5); the clock start or "
         "a pause of the entry is a record to settle first (WL-8, WL-2); or a later missed appointment is the one the rules give. "
         "Refused with 422 when decided_by, appointment_id or reason is missing or blank. A refusal says that nothing was "
         "changed.")
    def restart_waiting_list_clock(body: ClockRestart, entry_id: str = Path(..., description=(
            "The waiting list entry's id, for example WLE-6305."))):
        with st.lock:
            key = entry_id.strip().upper()
            e = d().get("ac_waiting_list_entries", {}).get(key)
            if e is None:
                raise not_found("waiting list entry", key, f"The access system holds no waiting list entry with that id. {CHANGED}")
            person = consultant_of(body.decided_by, "AU-16", e["service"])
            if e["status"] != "open":
                raise refused(f"{e['id']} is not open: its status is {e['status']}.")
            once(e, "clock_restart", "A clock restart")
            if e.get("clock_restarted_from"):
                raise refused(f"The clock of {e['id']} was already restarted, from {long_date(e['clock_restarted_from'])}. It is "
                              "restarted once for a referral (AU-2, WL-5).")
            a = appointment_of(d(), body.appointment_id)
            if a is None:
                raise not_found("appointment", body.appointment_id.strip().upper(),
                                f"The access system holds no appointment with that id. {CHANGED}")
            if a.get("referral_id") != e["referral_id"]:
                raise refused(f"{a['id']} is not an appointment of {e['referral_id']}, the referral of {e['id']}.")
            added = measure_entry(e)["added_by_the_organisation"]
            if a["state"] == "cancelled by the hospital":
                raise refused(f"{added['hospital_cancellation_sentence'].rstrip('.')} (WL-5).")
            if a["state"] != "did not attend":
                raise refused(f"{a['id']} on {long_date(a['at'])} is recorded as {a['state']}. A clock is restarted only after an "
                              "appointment the patient did not attend (WL-5).")
            if a.get("reason_given"):
                raise refused(f"A reason is recorded for {a['id']} on {long_date(a['at'])}. A clock is restarted only where none is "
                              "recorded (WL-5).")
            action = added["action_the_rules_give"]
            if action != RESTART:
                why, rule = ((added["clock_start_sentence"], "WL-8") if action == "records disagree" else
                             (added["pause_sentence"], "WL-2"))
                raise refused(f"{why} That is settled before a restart is decided ({rule}).")
            given = added["restart_figures"]
            if given["appointment_id"] != a["id"]:
                raise refused(f"The restart the rules give is from {given['appointment_id']} on "
                              f"{given['restart_from_written_out']}, the last appointment missed, not from {a['id']} (WL-5).")
            e["clock_restarted_from"] = given["restart_from"]
            e["clock_restart"] = signed(st, person, body.note, appointment_id=a["id"], reason=body.reason)
            st.save()
            f = measure_entry(e)["added_by_the_organisation"]["figures"]
            return {"applied": True, "kind": "change", "entry_id": e["id"], "waiting_list_entry": e, "figures": f,
                    "message": (f"The clock of {e['id']} is restarted from {f['clock_start_written_out']}, the date of the missed "
                                f"appointment {a['id']}, by {person['id']} {person['name']}. {f['days_counted']} days counted, "
                                f"{f['weeks_waited']} weeks waited, {f['weeks_to_breach']} weeks to breach. {f['breach_sentence']}")}
