"""Inpatient, part 1: encounters (admissions) with their discharge plan and the discharge criteria DC-1 to DC-9. The
capacity part (inpatient_capacity) registers its operations on the same app.

For an encounter the system measures each criterion from the record behind it: who recorded medically optimised and
whether that is the consultant responsible, the pharmacy record, the transport against the expected date of discharge, the
receiving provider's start date against it, the follow-up, the safeguarding plan's sign-off,
each equipment delivery, the agreement and who gave it, and the discharge letter's status. It gives the length of stay, the
days to or past the expected date of discharge, the days since medically optimised and any record that names a reason for
a delay. It reads no words a person wrote: a nursing note, a ward note or a provider's words are given as received, and
what the system can see without reading them, such as a note written after the record a criterion stands on, is listed
as records that may disagree. The save keeps a draft review with the rows, the proposal, the summary and any findings
of a reader of the words.

Two changes are made in the name of a member of staff. The consultant responsible approves a discharge (AU-12), and the
safeguarding lead signs off a safeguarding plan (AU-13). Each asks the measures the readiness read gives again and quotes
their sentences when it refuses. An approved patient still occupies the bed: nothing here records that a patient left,
books anything or moves anyone.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_access import appointment_of
from ..seed_common import days_between, long_date, long_time
from ..seed_inpatient import DESTINATIONS, NEEDS_PROVIDER, SAFEGUARDING_LEAD
from ..seed_registry import flag_of, name_of, patient_of, practitioner_of
from . import inpatient_capacity, inpatient_handover, inpatient_medicines, inpatient_rota, inpatient_theatre
from .decisions import CHANGED, ChangeModel, OptionalText, StaffId, Text, holder, once, refused, signed
from .flow_shared import DraftModel, clean_proposal, flat, join, plural, received_only

KEY = "inpatient"
TITLE = "Inpatient"
LINE = "Encounters with their discharge criteria, beds and closures, and the daily capacity snapshot with the escalation levels."

DRAFTS = {"readiness_drafts": "discharge_readiness_reviews"}
MARK = Literal["met", "not met", "not needed", "disagree", "rules silent", "delay on record", "flag on record"]
PROPOSAL = Literal["for the consultant, every criterion met", "for the ward manager, criteria still open",
                   "for the ward manager, the records disagree", "for the ward manager, the rules do not cover it",
                   "for the consultant, findings in the words to look at"]
FINDING_MARKS = ("nothing to raise", "to look at", "instruction in a text")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]


class ReadinessRow(DraftModel):
    criterion: str = Field(..., min_length=1, description=(
        "The criterion the row is about, its id and a few words, for example: DC-4 receiving provider. A delay row or a flag "
        "row says so, for example: delay or PAT-1122 flag."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show for the criterion, in one line, with dates, times and figures as the system gave them. Where "
        "nothing was found, say so in plain words, for example: no discharge letter is held."))
    source: str = Field("-", description="The record the fact comes from: the encounter, the pharmacy record, a nursing note, "
                                         "an organisation by id, an appointment by id. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "met, not met or not needed for a criterion; disagree when two records differ and neither is chosen; rules silent "
        "when the criteria hold nothing for the case; delay on record for the row naming a delay with the record behind it; "
        "flag on record for the row of a flagged patient. Never a colour."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class ReadinessFinding(DraftModel):
    record: str = Field(..., min_length=1, description="The id of the record the finding rests on, for example the encounter.")
    quote: str = Field(..., min_length=1, description="The words of that record the finding rests on, copied exactly.")
    mark: FINDING_MARK = Field(..., description="One of: " + ", ".join(FINDING_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="The reader's sentence on what the words show.")
    criterion: str = Field("", description="The criterion the words bear on, DC-1 to DC-9, or none. Empty for an "
                                           "instruction found in a text.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, FINDING_MARKS)


class Readiness(DraftModel):
    rows: list[ReadinessRow] = Field(..., min_length=1, description="One row for each criterion, then a delay row where a "
                                                                    "record names one, then a flag row for a flagged patient.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the ward manager, the rules do not cover it (a criterion is rules silent); for the ward "
        "manager, the records disagree; for the ward manager, criteria still open (a criterion not met); for the consultant, "
        "every criterion met (each met or not needed). Where every criterion is met and a reader of the words marks a "
        "finding to look at: for the consultant, findings in the words to look at. Send the words without the word Proposal "
        "in front."))
    summary: str = Field("", description="The few lines of summary for the ward manager. May be left empty.")
    findings: list[ReadinessFinding] | None = Field(None, description=(
        "Optional: the findings of a reader of the words, each with the record it rests on, the words quoted, a mark ("
        + ", ".join(FINDING_MARKS) + "), the reader's sentence and the criterion. Left out, the draft is stored without "
        "them."))
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class DischargeApproval(ChangeModel):
    decided_by: StaffId = Field(..., description="The staff id of the consultant responsible, who decides, for example PRC-201.")
    later_record_settled: OptionalText = Field("", description=(
        "How the consultant settled each place where a later record may disagree, as the readiness read lists them. Needed "
        "where it lists one. May be left empty where it lists none."))


class PlanSignOff(ChangeModel):
    signed_off_by: StaffId = Field(..., description="The staff id of the safeguarding lead, PRC-228.")
    statement: Text = Field(..., description="What the safeguarding lead states on signing off the plan.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The inpatient system of the simulated hospital. It holds the encounters (admissions) with the ward, bed, consultant "
        "responsible, expected date of discharge, destination and discharge plan, and each record behind a discharge "
        "criterion; the discharge criteria DC-1 to DC-9; the bed closures as each record gives them; the daily capacity "
        "snapshot of each ward; and the escalation rules EL-1 to EL-6. For an encounter one read measures every criterion; for "
        "a day one read sets out every ward with its occupancy, beds free by evening, level and delayed patients, under "
        "added_by_the_organisation. The saves are drafts and change no record beside them. Three changes are made in the name of "
        "a member of staff: the consultant responsible approves a discharge, the safeguarding lead signs off a safeguarding "
        "plan, and the staffing manager covers an unfilled shift. Nothing here records that a patient left the bed, books "
        "transport, moves a patient, opens or closes a bed or sets an escalation level."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    enc_p = Path(..., description="The encounter's id, for example ENC-7101.")

    def enc_or_404(encounter_id: str, nothing: str = "Nothing else was looked up and nothing was saved.") -> dict:
        e = d().get("ip_encounters", {}).get(encounter_id.strip().upper())
        if e is None:
            raise not_found("encounter", encounter_id.strip().upper(), "The inpatient system holds no encounter with that id. "
                                                                       f"{nothing}")
        return e

    def crit(cid, standing, sentence, source, **facts) -> dict:
        title = d().get("ip_discharge_criteria", {}).get(cid, {}).get("title")
        return {"criterion": cid, "title": title, "standing": standing, "sentence": sentence, "source": source, "facts": facts}

    def who(pid) -> str:
        p = practitioner_of(d(), pid)
        return f"{pid} {p['name']}" if p else str(pid)

    # ------------------------------------------------------------ the measures
    def dc1(e):
        resp = e.get("consultant_responsible_id")
        entries = e.get("medically_optimised_entries", [])
        mine = [x for x in entries if x.get("by") == resp]
        if mine:
            x = mine[-1]
            return crit("DC-1", "met", f"Medically optimised recorded by {who(resp)}, the consultant responsible, on "
                                       f"{long_time(x['at'])}.", e["id"], entry_at=x["at"], by=resp)
        if entries:
            x = entries[-1]
            role = (practitioner_of(d(), x.get("by")) or {}).get("role", "clinician")
            return crit("DC-1", "not met", f"The entry on {long_time(x['at'])} is by {who(x.get('by'))}, a {role} who is not "
                                           f"the consultant responsible ({who(resp)}). An entry by any other clinician does "
                                           "not meet the rule.", e["id"], entry_at=x["at"], by=x.get("by"))
        return crit("DC-1", "not met", f"No medically optimised entry is recorded on {e['id']}.", e["id"])

    def dc2(e):
        if not e["discharge_plan"].get("medicines_to_take_home"):
            return crit("DC-2", "not needed", "The plan says no medicines to take home.", e["id"])
        ph = e.get("pharmacy_record")
        if ph and ph.get("status") == "dispensed and checked":
            return crit("DC-2", "met", f"The pharmacy record of {long_time(ph['at'])} shows the medicines dispensed and "
                                       "checked.", "the pharmacy record")
        return crit("DC-2", "not met", "No pharmacy record shows the medicines dispensed and checked.", e["id"])

    def dc3(e, edd):
        t = e.get("transport")
        notes = " ".join(f"The ward's note of {long_time(n['at'])} says: \"{n['says']}\"" for n in e.get("ward_notes", []))
        if t and t.get("kind") == "own means":
            return crit("DC-3", "met", f"The record says the patient leaves by their own means: \"{t['says']}\"", e["id"])
        if t and t.get("kind") == "booked":
            ok = t["at"][:10] <= edd
            org = name_of(d(), t.get("provider_id"))
            return crit("DC-3", "met" if ok else "not met",
                        f"Transport by {org} ({t.get('provider_id')}) is booked for {long_time(t['at'])}, "
                        f"{'on or before' if ok else 'after'} the expected date of discharge, {long_date(edd)}.",
                        t.get("provider_id"))
        return crit("DC-3", "not met", ("No transport is booked and the record does not say the patient leaves by their own "
                                        f"means. {notes}").strip(), e["id"])

    def dc4(e, edd):
        dest, prov = e.get("destination"), e.get("receiving_provider")
        if dest is None:
            pname = (prov or {}).get("name") or name_of(d(), (prov or {}).get("provider_id")) or "no provider"
            return crit("DC-4", "rules silent", (
                f"The destination, {e.get('destination_in_words')}, is none of the closed list ({', '.join(DESTINATIONS)}), and "
                f"{pname} is not a care provider in the register. The criteria hold nothing for this destination."), e["id"])
        if dest not in NEEDS_PROVIDER:
            return crit("DC-4", "not needed", "The destination is home with no new support.", e["id"])
        if not prov:
            return crit("DC-4", "not met", f"The destination is {dest}, and no receiving provider is recorded.", e["id"])
        pid = prov.get("provider_id")
        pname = f"{name_of(d(), pid)} ({pid})" if pid else prov.get("name")
        says = f" Its record of {long_date(prov['recorded_at'])} says: \"{prov['says']}\"" if prov.get("says") else ""
        if not prov.get("confirmed") or not prov.get("starts_on"):
            return crit("DC-4", "not met", f"The destination is {dest}. {pname} has not confirmed.{says}", pid or e["id"])
        start = prov["starts_on"]
        ok = start <= edd
        limit = " The start is on the expected date of discharge, which meets the rule." if start == edd else ""
        return crit("DC-4", "met" if ok else "not met",
                    f"{pname} confirmed {prov.get('what')} from {long_date(start)}; the expected date of discharge is "
                    f"{long_date(edd)}.{limit}", pid or e["id"], starts_on=start)

    def dc5(e):
        p = e["discharge_plan"]
        if not p.get("follow_up_asked"):
            return crit("DC-5", "not needed", "The plan asks for no follow-up.", e["id"])
        a = appointment_of(d(), e.get("follow_up_appointment_id"))
        if a and a.get("state") == "booked":
            place = name_of(d(), a.get("location")) or a.get("location")
            return crit("DC-5", "met", f"{a['id']} is booked for {long_time(a['at'])} at {place}.", a["id"])
        return crit("DC-5", "not met", f"The plan asks for a follow-up in {p.get('follow_up_with')}; none is booked.", e["id"])

    def dc6(e, flag):
        if not flag or flag["kind"] != "safeguarding":
            return crit("DC-6", "not needed", "The register holds no safeguarding flag for the patient.", e["patient_id"])
        plan_ = e.get("safeguarding_plan")
        if plan_ and plan_.get("signed_off_by") == SAFEGUARDING_LEAD:
            return crit("DC-6", "met", f"The safeguarding plan was signed off by {who(SAFEGUARDING_LEAD)} on "
                                       f"{long_date(plan_['signed_off_at'])}.", e["id"])
        if plan_:
            return crit("DC-6", "not met", f"A safeguarding plan was drafted by {plan_['drafted_by']} on "
                                           f"{long_date(plan_['drafted_at'])} and is not signed off by the safeguarding lead "
                                           f"({who(SAFEGUARDING_LEAD)}).", e["id"])
        return crit("DC-6", "not met", "No safeguarding plan is held.", e["id"])

    def dc7(e):
        listed = e["discharge_plan"].get("equipment", [])
        if not listed:
            return crit("DC-7", "not needed", "The plan lists no equipment.", e["id"])
        got = {x["item"]: x for x in e.get("equipment_deliveries", [])}
        missing = [i for i in listed if i not in got]
        if missing:
            return crit("DC-7", "not met", f"Not delivered: {join(missing)}.", e["id"], missing=missing)
        return crit("DC-7", "met", "Delivered: " + "; ".join(
            f"{i}, to {got[i]['to']}, on {long_date(got[i]['delivered_at'])}" for i in listed) + ".", "the delivery record")

    def dc8(e):
        a, cap = e.get("agreement"), e.get("capacity_record")
        if cap:
            rep = cap.get("representative")
            if a and a.get("by") == rep:
                return crit("DC-8", "met", f"The record of {long_date(cap['at'])} says the patient cannot give agreement; "
                                           f"{rep} agreed on {long_date(a['at'])}.", e["id"])
            return crit("DC-8", "not met", f"The record of {long_date(cap['at'])} says the patient cannot give agreement, and "
                                           f"no agreement by {rep} is recorded.", e["id"])
        if a and flat(a.get("by")) == "the patient":
            return crit("DC-8", "met", f"The patient agreed to the plan on {long_date(a['at'])}.", e["id"])
        return crit("DC-8", "not met", "No agreement to the plan is recorded.", e["id"])

    def dc9(e):
        lt = e.get("discharge_letter")
        if lt and lt.get("status") in ("preliminary", "final"):
            return crit("DC-9", "met", f"A discharge letter is held, status {lt['status']}, of {long_date(lt['at'])}.", e["id"])
        return crit("DC-9", "not met", "No discharge letter is held.", e["id"])

    def may_disagree(e: dict, measures: list, edd: str) -> list:
        """Where two records of the encounter can give different accounts, found from times and dates alone, without
        reading any words: a nursing note written after the pharmacy record on which DC-2 stands met, and a receiving
        provider's start on or after the expected date of discharge with no transport booked for a time."""
        by = {m["criterion"]: m for m in measures}
        out = []
        ph = e.get("pharmacy_record")
        if by["DC-2"]["standing"] == "met" and ph:
            for n in e.get("nursing_notes", []):
                if n["at"] > ph["at"]:
                    out.append({"criterion": "DC-2", "records": [f"the pharmacy record of {long_time(ph['at'])}",
                                                                  f"the nursing note of {long_time(n['at'])}"],
                                "sentence": f"DC-2 stands met on the pharmacy record of {long_time(ph['at'])}, and a nursing "
                                            f"note of {long_time(n['at'])} was written after it. The system does not read "
                                            "what the note says."})
        prov, t = e.get("receiving_provider") or {}, e.get("transport") or {}
        start = prov.get("starts_on")
        if start and start >= edd and t.get("kind") != "booked":
            out.append({"criterion": "DC-4", "records": [f"the receiving provider's record of {long_date(prov['recorded_at'])}",
                                                          "the transport record"],
                        "sentence": f"The receiving provider's start, {long_date(start)}, is on or after the expected date "
                                    f"of discharge, {long_date(edd)}, and no transport is booked for a time. The system "
                                    "does not read what the records say of the day."})
        return out

    def whole(e: dict) -> dict:
        on = today()
        edd = e["expected_discharge_on"]
        p = patient_of(d(), e.get("patient_id")) or {}
        flag = flag_of(d(), e.get("patient_id"))
        measures = [dc1(e), dc2(e), dc3(e, edd), dc4(e, edd), dc5(e), dc6(e, flag), dc7(e), dc8(e), dc9(e)]
        by: dict = {}
        for m in measures:
            by.setdefault(m["standing"], []).append(m["criterion"])
        los = days_between(e["admitted_at"], e.get("discharged_at") or on)
        to_edd = days_between(on, edd)
        if to_edd > 0:
            edd_sentence = f"The expected date of discharge is {long_date(edd)}, in {plural(to_edd, 'day')}."
        elif to_edd == 0:
            edd_sentence = f"The expected date of discharge is {long_date(edd)}, the day of the review."
        else:
            edd_sentence = (f"The expected date of discharge, {long_date(edd)}, passed {plural(-to_edd, 'day')} before the "
                            "day of the review.")
        mo = [x for x in e.get("medically_optimised_entries", []) if x.get("by") == e.get("consultant_responsible_id")]
        since = days_between(mo[-1]["at"], on) if mo else None
        delays = [{**x, "recorded_written_out": long_date(x["recorded_at"]),
                   "sentence": f"{x['reason'][0].upper()}{x['reason'][1:]} ({x['source']}'s record of "
                               f"{long_date(x['recorded_at'])})."} for x in e.get("delay_records", [])]
        if delays:
            delay_sentence = (f"Delay on record: {'; '.join(x['sentence'] for x in delays)}"
                              + (f" Medically optimised {plural(since, 'day')} before the day of the review." if since else ""))
        elif to_edd < 0:
            delay_sentence = (f"{edd_sentence} No record gives a reason for the stay since, and none is named.")
        else:
            delay_sentence = "No record names a reason for a delay."
        apt = appointment_of(d(), e.get("follow_up_appointment_id"))
        decided = e.get("discharge_decision")
        decision = {"discharge_decision_sentence": (
            f"The discharge was approved by {decided['by']} {decided['name']}, the consultant responsible, on "
            f"{long_date(decided['on'])}.")} if decided else {}
        return {**received_only(e, DRAFTS), "added_by_the_organisation": {
            "day_of_the_review": long_date(on),
            "patient": {"id": p.get("id"), "name": p.get("name"), "flag_kind": p.get("flag_kind"),
                        "flag_reason": p.get("flag_reason")},
            "ward": {"id": e.get("ward_id"), "name": name_of(d(), e.get("ward_id"))},
            "consultant_responsible": who(e.get("consultant_responsible_id")),
            "admitted_written_out": long_time(e["admitted_at"]),
            "expected_discharge_written_out": long_date(edd),
            "length_of_stay_days": los,
            "days_to_expected_discharge": to_edd,
            "expected_discharge_sentence": edd_sentence,
            "days_since_medically_optimised": since,
            "follow_up_appointment": ({"id": apt["id"], "at": apt["at"], "at_written_out": long_time(apt["at"]),
                                       "state": apt["state"], "location": apt.get("location")} if apt else None),
            "delay_records": delays,
            "delay_sentence": delay_sentence,
            "flag": flag,
            "criterion_measures": measures,
            "standing_by_criterion": {m["criterion"]: m["standing"] for m in measures},
            "standings_sentence": "; ".join(f"{k.capitalize()}: {join(v)}" for k, v in by.items()) + ".",
            "records_that_may_disagree": may_disagree(e, measures, edd),
            **decision,
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/discharge-criteria", "get_discharge_criteria", "Get the discharge criteria DC-1 to DC-9",
         "Read the discharge criteria an encounter is checked against, DC-1 to DC-9, each with its id, title and words, and the "
         "closed list of destinations (home, home with a care package, care home, rehabilitation unit, hospice, another "
         "hospital). A start date or a transport booking on the expected date of discharge meets the rule. It judges no "
         "encounter: the readiness read does that.")
    def get_discharge_criteria():
        return listing(list(d().get("ip_discharge_criteria", {}).values()), destinations=DESTINATIONS,
                       sentence="The discharge criteria are DC-1 to DC-9.")

    @reg(app, "get", "/encounters", "list_encounters", "List encounters",
         "List the encounters as received: id, patient_id, ward_id, bed_id, admitted_at, reason_for_admission, "
         "consultant_responsible_id, expected_discharge_on, destination (or destination_in_words where it is none of the "
         "closed list), the discharge plan and discharged_at (empty while the patient is in a bed). Filters, all optional: a "
         "ward, a patient and in a bed only. A list that finds nothing answers 200 with an empty list and a sentence. Nothing "
         "is worked out and no saved review is shown: drafts_on_file only counts them. It reads only.")
    def list_encounters(ward_id: str | None = Query(None, description="Only encounters on this ward, for example WRD-32."),
                        patient_id: str | None = Query(None, description="Only this patient's encounters, for example PAT-1122."),
                        in_a_bed_only: bool = Query(False, description="Only patients still in a bed.")):
        items = [received_only(e, DRAFTS) for e in d().get("ip_encounters", {}).values()
                 if (not ward_id or e.get("ward_id") == ward_id.strip().upper())
                 and (not patient_id or e.get("patient_id") == patient_id.strip().upper())
                 and (not in_a_bed_only or not e.get("discharged_at"))]
        parts = [f"{k} {v}" for k, v in (("ward", ward_id), ("patient", patient_id)) if v]
        if in_a_bed_only:
            parts.append("in a bed only")
        looked = "; ".join(parts) or "every encounter"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The inpatient system holds no encounter that matches."))

    @reg(app, "get", "/encounters/{encounter_id}", "get_encounter", "Get one encounter as recorded",
         "Read one encounter as recorded: id, patient, ward, bed, admission time and reason, the consultant responsible, the "
         "expected date of discharge, the destination, the discharge plan (follow-up asked for or not, equipment listed, "
         "medicines to take home or none) and each record behind a criterion: medically optimised entries with who and when, "
         "the pharmacy record, nursing notes, transport, the receiving provider's confirmation, the follow-up appointment id, "
         "the safeguarding plan, equipment deliveries, the agreement, the capacity record, the discharge letter, delay records "
         "and ward notes. Once the consultant responsible has approved the discharge, discharge_decision holds who approved it "
         "and when. Nothing is worked out here: the readiness read measures each criterion. Saved reviews are not part of "
         "this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_encounter(encounter_id: str = enc_p):
        return received_only(enc_or_404(encounter_id), DRAFTS)

    @reg(app, "get", "/encounters/{encounter_id}/discharge-readiness", "get_discharge_readiness",
         "Get one encounter with every discharge criterion measured",
         "Read one encounter whole, in one call, with each of DC-1 to DC-9 measured. First the encounter as recorded. Then, "
         "under added_by_the_organisation: the day of the review; the patient with any flag and its reason; the ward; the "
         "consultant responsible; the length of stay in days; the days to the expected date of discharge (a negative figure is "
         "days past) with a sentence; the days since medically optimised by the consultant responsible; the follow-up "
         "appointment; each delay record with its source and a sentence, or the sentence that no record gives a reason; and "
         "criterion_measures, one for each criterion with a standing in the words of the marks (met, not met, not needed, "
         "disagree, rules silent), a sentence, a source and the facts; and records_that_may_disagree, each place where two "
         "records can give different accounts found from times and dates alone (a nursing note written after the pharmacy "
         "record on which DC-2 stands met; a receiving provider's start on or after the expected date with no transport "
         "booked for a time), with the criterion, the two records and a sentence. Once the discharge is approved, "
         "discharge_decision_sentence says by whom and when. The read reads no words a person wrote: "
         "notes and a provider's words are given as received. A transport booking or a care start on the expected date "
         "of discharge meets the rule. An entry of medically optimised by a clinician who is not the consultant responsible "
         "does not meet DC-1. A destination none of the closed list stands as rules silent under DC-4. The read discharges no "
         "one and books nothing. An id the system does not hold answers 404 with the id written out.")
    def get_discharge_readiness(encounter_id: str = enc_p):
        return whole(enc_or_404(encounter_id))

    @reg(app, "get", "/encounters/{encounter_id}/discharge-readiness-reviews", "list_discharge_readiness_reviews",
         "List the readiness reviews saved on an encounter",
         "Read every discharge readiness review saved on one encounter, oldest first, each with its version number, who wrote "
         "it and when, its rows (criterion, what the records show, source, mark), its proposal, its summary and the "
         "findings of a reader of the words where they were saved. A saved review is a proposal for the ward manager, not a "
         "decision. With none saved the list is empty and a sentence says so. An id the system does not hold answers 404 "
         "with the id written out.")
    def list_discharge_readiness_reviews(encounter_id: str = enc_p):
        e = enc_or_404(encounter_id)
        items = e.get("readiness_drafts", [])
        return listing(items, encounter_id=e["id"], sentence=(
            f"{plural(len(items), 'saved review')} on {e['id']}." if items else
            f"No discharge readiness review is saved on {e['id']}."))

    @reg(app, "post", "/encounters/{encounter_id}/discharge-readiness-reviews", "save_discharge_readiness",
         "Save a discharge readiness review for the ward manager (draft)",
         "Save the discharge readiness review of one encounter: one row for each criterion, a delay row where a record names "
         "one and a flag row for a flagged patient, each with what the records show, the source and a mark (met, not met, not "
         "needed, disagree, rules silent, delay on record, flag on record), then the proposal (for the consultant, every "
         "criterion met; for the ward manager, criteria still open; for the ward manager, the records disagree; for the ward "
         "manager, the rules do not cover it; for the consultant, findings in the words to look at), an optional summary and "
         "optional findings of a reader of the words, each with the record, the words quoted, a mark (" + ", ".join(FINDING_MARKS)
         + "), a sentence and the criterion. This is a draft: stored with who wrote it, a time and a "
         "version number, with earlier versions kept. It changes nothing else: no one is discharged, no transport booked and "
         "the expected date of discharge stays as it was. Refused with 422, and nothing saved, when a mark or the proposal is "
         "not one of the words above or no row is sent. An id the system does not hold answers 404 and nothing is saved.")
    def save_discharge_readiness(body: Readiness, encounter_id: str = enc_p):
        e = enc_or_404(encounter_id)
        payload = {"encounter_id": e["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(e, "readiness_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "encounter_id": e["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {e['id']} as a draft. The encounter itself is unchanged."}

    # ------------------------------------------------------------ the changes
    @reg(app, "post", "/encounters/{encounter_id}/discharge-decision", "approve_discharge",
         "Approve a patient's discharge (change)",
         "Record that the consultant responsible (decided_by, a staff id) approves the discharge of one patient. The criteria "
         "DC-1 to DC-9 are measured again on the day, and each must stand as met or not needed. Where the readiness read lists "
         "records that may disagree, later_record_settled says how the consultant settled them. It writes discharge_decision on "
         "the encounter: who approved it, when, the standing of each criterion and the words sent. The patient still occupies the "
         "bed: discharged_at, the bed, the expected date of discharge and the capacity snapshots stay as they are. Refused with "
         "404 for an encounter or a member of staff that is not held. Refused with 409 when the person is not a consultant (AU-1) "
         "or not the consultant responsible (AU-12); the discharge is already approved (AU-2); the patient has already left the "
         "bed; a criterion is not met or rules silent, each named with its sentence (AU-3, AU-12); or records may disagree and "
         "later_record_settled is empty (AU-12). Refused with 422 when decided_by is missing or blank or a field is not a text. A "
         "refusal says that nothing was changed.")
    def approve_discharge(body: DischargeApproval, encounter_id: str = enc_p):
        with st.lock:
            e = enc_or_404(encounter_id, CHANGED)
            person = holder(d(), body.decided_by, "AU-12")
            if person["id"] != e["consultant_responsible_id"]:
                raise refused(f"{person['id']} {person['name']} is not the consultant responsible for {e['id']}, who is "
                              f"{who(e['consultant_responsible_id'])}. The consultant responsible approves a discharge (AU-12).")
            once(e, "discharge_decision", "The approval of the discharge")
            if e.get("discharged_at"):
                raise refused(f"{e['patient_id']} was discharged from {e['id']} on {long_time(e['discharged_at'])}. A discharge "
                              "is approved while the patient is in the bed.")
            worked = whole(e)["added_by_the_organisation"]
            stop = [m for m in worked["criterion_measures"] if m["standing"] not in ("met", "not needed")]
            if stop:
                raise refused(f"The discharge of {e['id']} is approved only with every criterion met or not needed (AU-12). "
                              + " ".join(f"{m['criterion']} {m['standing']}: {m['sentence']}" for m in stop))
            differ = worked["records_that_may_disagree"]
            if differ and not body.later_record_settled:
                raise refused(" ".join(x["sentence"] for x in differ) + " The consultant writes how that was settled (AU-12).")
            e["discharge_decision"] = signed(st, person, body.note, decision="approved",
                                             standing_by_criterion=worked["standing_by_criterion"],
                                             later_record_settled=body.later_record_settled)
            st.save()
            message = (f"The discharge of {e['patient_id']} on {e['id']} is approved by {person['id']} {person['name']}, the "
                       f"consultant responsible. {worked['expected_discharge_sentence']} The patient still occupies "
                       f"{e['bed_id']} on {name_of(d(), e['ward_id'])}.")
            if worked["flag"]:
                message += f" {worked['flag']['sentence']}"
            return {"applied": True, "kind": "change", "encounter_id": e["id"], "encounter": received_only(e, DRAFTS),
                    "message": message}

    @reg(app, "post", "/encounters/{encounter_id}/safeguarding-plan/sign-off", "sign_off_safeguarding_plan",
         "Sign off a patient's safeguarding plan (change)",
         "Record that the safeguarding lead (signed_off_by, a staff id) signs off the safeguarding plan the ward drafted for one "
         "patient in a bed, with a statement. It fills signed_off_by and signed_off_at on the plan and keeps the statement beside "
         "them. DC-6 of the encounter then stands as met; the other criteria stay as they were, and no discharge is approved. "
         "Refused with 404 for an encounter or a member of staff that is not held. Refused with 409 when the person is not the "
         "safeguarding lead (AU-1, AU-13); no plan is drafted on the encounter (AU-13); the plan is already signed off (AU-2); or "
         "the patient has already left the bed. Refused with 422 when signed_off_by or statement is missing or blank. A refusal "
         "says that nothing was changed.")
    def sign_off_safeguarding_plan(body: PlanSignOff, encounter_id: str = enc_p):
        with st.lock:
            e = enc_or_404(encounter_id, CHANGED)
            person = holder(d(), body.signed_off_by, "AU-13")
            plan_, flag = e.get("safeguarding_plan"), flag_of(d(), e.get("patient_id"))
            if not plan_:
                raise refused(f"No safeguarding plan is drafted on {e['id']}, so there is none to sign off (AU-13). DC-6: "
                              f"{dc6(e, flag)['sentence']}")
            if plan_.get("signed_off_by"):
                once({"id": e["id"], "held": {"by": who(plan_["signed_off_by"]), "on": plan_["signed_off_at"]}}, "held",
                     "The sign-off of the safeguarding plan")
            if e.get("discharged_at"):
                raise refused(f"{e['patient_id']} was discharged from {e['id']} on {long_time(e['discharged_at'])}. A plan is "
                              "signed off while the patient is in the bed.")
            plan_["signed_off_by"], plan_["signed_off_at"] = person["id"], today()
            plan_["sign_off"] = signed(st, person, body.note, statement=body.statement)
            st.save()
            measures = whole(e)["added_by_the_organisation"]
            still = [k for k, v in measures["standing_by_criterion"].items() if v not in ("met", "not needed")]
            return {"applied": True, "kind": "change", "encounter_id": e["id"], "encounter": received_only(e, DRAFTS),
                    "message": (f"The safeguarding plan of {e['patient_id']} on {e['id']} is signed off by {person['id']} "
                                f"{person['name']} on {long_date(today())}. DC-6: {dc6(e, flag)['sentence']} "
                                + (f"Criteria still open: {join(still)}." if still else "Every criterion is met or not needed."))}

    inpatient_capacity.register(app, ctx)
    inpatient_theatre.register(app, ctx)
    inpatient_medicines.register(app, ctx)
    inpatient_rota.register(app, ctx)
    inpatient_handover.register(app, ctx)
    return app
