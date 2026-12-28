"""Access, part 2: waiting list entries and the waiting list rules WL-1 to WL-8, registered on the access app.

For every open entry the system counts the days (calendar days from the clock start, or from the date a consultant restarted
the clock from, to the day of the read, less the days of pauses the patient asked for), the weeks waited, the weeks to breach,
the breach date, whether the entry has breached, the days since the last activity, for a missed appointment the figures a
restart would give, where the entry and the referral differ the figures by each, where a pause was not asked for by the
patient the figures with and without it, and the action the rules give. No read and no saved validation books, restarts,
pauses or removes: a restart is a change of its own (access_changes).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_access import BOOK_WITHIN_WEEKS, LETTER_AFTER_DAYS, TARGET_DAYS
from ..seed_common import days_between, long_date
from ..seed_registry import flag_of, patient_of
from .flow_shared import DraftModel, clean_proposal, flat, plural, received_only

DRAFTS = {"validation_drafts": "waiting_list_validations"}
ACTION = Literal["records disagree", "rules silent", "for the clinician to decide on a restart", "breached, for the service manager",
                 "paused, no breach while paused", "send a validation letter", "book before the breach date", "no action",
                 "flag on record"]
PROPOSAL = Literal["for the waiting list coordinator, every entry has an action",
                   "for the waiting list coordinator, a record to settle first"]
ACTIVE_STATES = ("attended", "did not attend")


class ValidationRow(DraftModel):
    entry_and_patient: str = Field(..., min_length=1, description=(
        "The entry and its patient, for example: WLE-6305 PAT-1114. A flag row names the patient, for example: PAT-1114 "
        "flag."))
    clock_start: str = Field("-", description="The clock start as the system gave it, for example 2 Sep 2026; where the entry "
                                              "and the referral differ, both. A hyphen for a flag row.")
    weeks_waited: str = Field("-", description="The weeks waited as the system gave them; where there are two figures, both "
                                               "with their record. A hyphen for a flag row.")
    weeks_to_breach: str = Field("-", description="The weeks to breach as the system gave them. A hyphen for a flag row.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show in one line: the appointments, pauses and last activity that touch the clock, with dates and "
        "figures as the system gave them. For a flag row, the register's reason."))
    mark: ACTION = Field(..., description=(
        "The action the rules give for the entry, the first that applies: records disagree; rules silent; for the clinician "
        "to decide on a restart; breached, for the service manager; paused, no breach while paused; send a validation letter; "
        "book before the breach date; no action. flag on record for the row of a flagged patient."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, ACTION.__args__)


class Validation(DraftModel):
    rows: list[ValidationRow] = Field(..., min_length=1, description="One row for each entry, and a row of its own for a "
                                                                     "flagged patient after the entry's row.")
    entry_id: str = Field("", description="For the validation of one entry, its id, for example WLE-6305. Leave empty for the "
                                          "whole list of the service.")
    proposal: PROPOSAL = Field(..., description=(
        "for the waiting list coordinator, a record to settle first, when any row is records disagree or rules silent; "
        "otherwise for the waiting list coordinator, every entry has an action. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the waiting list coordinator. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _plus(iso: str, days: int) -> str:
    return (date.fromisoformat(iso[:10]) + timedelta(days=days)).isoformat()


def figures(start: str, pauses: list[dict], on: str) -> dict:
    """The clock figures from a start date on a day, with the pauses that count. An open pause stops the count at its start."""
    calendar = days_between(start, on)
    paused, open_pause = 0, None
    for p in pauses:
        if p["starts_on"] > on or (p.get("ends_on") and p["ends_on"] < start):
            continue
        begin = max(p["starts_on"], start)
        if p.get("ends_on") is None:
            open_pause = p
            paused += days_between(begin, on)
        else:
            paused += days_between(begin, min(p["ends_on"], on))
    counted = calendar - paused
    out = {"clock_start": start, "clock_start_written_out": long_date(start), "calendar_days": calendar,
           "days_paused": paused, "days_counted": counted, "weeks_waited": counted // 7,
           "days_to_breach": TARGET_DAYS - counted, "weeks_to_breach": (TARGET_DAYS - counted) // 7,
           "paused_now": open_pause is not None}
    if open_pause is not None:
        out.update(breach_date=None, breach_date_written_out=None, breached=False, days_past_breach=0,
                   breach_sentence=(("A pause the patient asked for" if open_pause.get("asked_by") == "the patient" else
                                     f"A pause recorded by {open_pause.get('asked_by') or 'the hospital'}")
                                    + f" is open since {long_date(open_pause['starts_on'])}: no "
                                    f"breach date while it is open. {counted} days counted, {TARGET_DAYS - counted} remain "
                                    "once the clock runs again."))
        return out
    breach = _plus(start, TARGET_DAYS + paused)
    past = days_between(breach, on)
    out.update(breach_date=breach, breach_date_written_out=long_date(breach), breached=past > 0, days_past_breach=max(past, 0))
    if past > 0:
        out["breach_sentence"] = f"The breach date, {long_date(breach)}, passed {plural(past, 'day')} before the day of the read: breached."
    elif past == 0:
        out["breach_sentence"] = (f"The breach date is {long_date(breach)}, the day of the read: not breached. An entry breaches "
                                  "only after its breach date.")
    else:
        out["breach_sentence"] = f"The breach date is {long_date(breach)}, {plural(-past, 'day')} after the day of the read."
    return out


def register(app, ctx: Ctx):
    """Registers the operations and returns the measure of one entry, which the change of a clock reads again."""
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    def service_or_404(service: str) -> dict:
        text = flat(service)
        for lead in ("the ",):
            if text.startswith(lead):
                text = text[len(lead):]
        if text.endswith(" service"):
            text = text[:-len(" service")]
        svc = d().get("ac_services", {}).get(text)
        if svc is None:
            raise HTTPException(404, f"No service with id {service.strip()}. The service table holds no service called "
                                     f"{text}, so the organisation holds no waiting list for it. Nothing else was looked up "
                                     "and nothing was saved.")
        return svc

    def entry_or_404(entry_id: str) -> dict:
        e = d().get("ac_waiting_list_entries", {}).get(entry_id.strip().upper())
        if e is None:
            raise not_found("waiting list entry", entry_id.strip().upper(), "The access system holds no waiting list entry "
                                                                           "with that id. Nothing else was looked up and "
                                                                           "nothing was saved.")
        return e

    def measure(e: dict) -> dict:
        on = today()
        ref = d().get("ac_referrals", {}).get(e.get("referral_id") or "", {})
        apts = sorted((a for a in d().get("ac_appointments", {}).values() if a.get("referral_id") == e.get("referral_id")),
                      key=lambda a: a["at"])
        patient_pauses = [p for p in e.get("pauses", []) if flat(p.get("asked_by")) in ("the patient", "patient")]
        other_pauses = [p for p in e.get("pauses", []) if p not in patient_pauses]
        start, restarted = e["clock_start"], e.get("clock_restarted_from")
        main = figures(restarted or start, patient_pauses, on)  # WL-5: a restarted clock counts from the missed appointment
        added: dict = {"day_of_the_read": long_date(on), "figures": main}
        # WL-8: the entry against the referral
        received = ref.get("received_on")
        disagree = bool(received) and received != start
        if disagree:
            added["figures_by_record"] = [{"record": e["id"], **main},
                                          {"record": ref["id"], **figures(received, patient_pauses, on)}]
            added["clock_start_sentence"] = (f"{e['id']} holds the clock start {long_date(start)}; {ref['id']} gives the "
                                             f"received date {long_date(received)}. Both stand; neither is chosen.")
        else:
            added["clock_start_sentence"] = (f"The clock start held on {e['id']}, {long_date(start)}, is the received date of "
                                             f"{e.get('referral_id')}.")
        if restarted:
            by = e.get("clock_restart") or {}
            added["clock_start_sentence"] += (
                f" The clock was restarted from {long_date(restarted)}"
                + (f", the date of the missed appointment {by['appointment_id']}, by {by['by']} {by['name']} on "
                   f"{long_date(by['on'])}" if by else "") + ", and the days are counted from that date (WL-5).")
        # WL-2: a pause not asked for by the patient
        silent = bool(other_pauses)
        if silent:
            p = other_pauses[0]
            added["figures_if_the_pause_counts"] = figures(restarted or start, patient_pauses + other_pauses, on)
            added["figures_if_the_pause_does_not_count"] = main
            added["pause_sentence"] = (f"A pause recorded by {p['asked_by']} from {long_date(p['starts_on'])}, "
                                       f"{'open' if not p.get('ends_on') else 'ended ' + long_date(p['ends_on'])}, with the "
                                       f"reason \"{p['reason']}\". WL-2 names only a pause the patient asked for; the rules "
                                       "are silent on this one. Both sets of figures are given.")
        # WL-5: a missed appointment with no reason recorded
        missed = [a for a in apts if a["state"] == "did not attend" and not a.get("reason_given")]
        restart = None
        if missed and not restarted:
            from_ = missed[-1]["at"][:10]
            restart = {"appointment_id": missed[-1]["id"], "restart_from": from_, "restart_from_written_out": long_date(from_),
                       **{k: v for k, v in figures(from_, patient_pauses, on).items() if k != "clock_start"}}
            added["restart_figures"] = restart
            added["restart_sentence"] = (f"{missed[-1]['id']} on {long_date(from_)}: did not attend, no reason recorded. The "
                                         f"clinician may restart the clock from {long_date(from_)}, once for "
                                         f"{e.get('referral_id')}; then {restart['days_counted']} days, "
                                         f"{restart['weeks_waited']} weeks waited, {restart['weeks_to_breach']} weeks to "
                                         "breach. Until the clinician decides, the clock runs on.")
        cancelled = [a for a in apts if a["state"] == "cancelled by the hospital"]
        if cancelled:
            added["hospital_cancellation_sentence"] = "; ".join(
                f"{a['id']} on {long_date(a['at'])} was cancelled by the hospital" for a in cancelled) + (
                ". A cancellation by the hospital neither pauses nor restarts the clock.")
        # WL-7: the last activity
        acts = [(a["at"][:10], f"{a['id']} {a['state']}") for a in apts if a["state"] in ACTIVE_STATES]
        acts += [(c["on"][:10], c.get("kind", "contact")) for c in e.get("contacts", [])]
        acts += [(p["starts_on"], f"a pause {'asked for' if p in patient_pauses else 'recorded'} by {p['asked_by']}")
                 for p in e.get("pauses", [])]
        last = max(acts) if acts else None
        since = days_between(last[0], on) if last else None
        added["last_activity"] = ({"on": last[0], "on_written_out": long_date(last[0]), "what": last[1],
                                   "days_since": since} if last else None)
        letter_due = since is not None and since >= LETTER_AFTER_DAYS
        added["last_activity_sentence"] = (
            "No activity is recorded." if last is None else
            f"The last activity was {last[1]} on {long_date(last[0])}, {plural(since, 'day')} before the day of the read: "
            + ("a validation letter is due (84 days or more)." if letter_due else "under 84 days, no letter is due."))
        book = (not main["paused_now"] and not main["breached"] and main["weeks_to_breach"] <= BOOK_WITHIN_WEEKS
                and not e.get("treatment_date"))
        if disagree:
            action = "records disagree"
        elif silent:
            action = "rules silent"
        elif restart:
            action = "for the clinician to decide on a restart"
        elif main["breached"]:
            action = "breached, for the service manager"
        elif main["paused_now"]:
            action = "paused, no breach while paused"
        elif letter_due:
            action = "send a validation letter"
        elif book:
            action = "book before the breach date"
        else:
            action = "no action"
        added["action_the_rules_give"] = action
        p = patient_of(d(), e.get("patient_id")) or {}
        flag = flag_of(d(), e.get("patient_id"))
        added["flag"] = flag
        return {**e, "patient_name": p.get("name"), "referral_received_on": received,
                "appointments": [{"id": a["id"], "at": a["at"], "at_written_out": long_date(a["at"]), "state": a["state"],
                                  "kind": a.get("kind"), "note": a.get("note")} for a in apts],
                "flag_kind": p.get("flag_kind"), "flag_reason": p.get("flag_reason"),
                "added_by_the_organisation": added}

    def proposal_for(measured: list[dict]) -> str:
        if any(m["added_by_the_organisation"]["action_the_rules_give"] in ("records disagree", "rules silent") for m in measured):
            return "for the waiting list coordinator, a record to settle first"
        return "for the waiting list coordinator, every entry has an action"

    svc_p = Path(..., description="The service in words, for example orthopaedics.")

    @reg(app, "get", "/waiting-list-rules", "get_waiting_list_rules", "Get the waiting list rules WL-1 to WL-8",
         "Read the waiting list rules WL-1 to WL-8, each with its id, title and words, and the figures they fix: the target of "
         "126 days counted (18 weeks), booking within 4 weeks of the breach, a validation letter after 84 days with no "
         "activity. An entry whose breach date is the day of the read has not breached; 84 days since the last activity is "
         "due a letter; 4 weeks to breach is to be booked. It judges no entry: the validation read does that.")
    def get_waiting_list_rules():
        return listing(list(d().get("ac_waiting_list_rules", {}).values()), target_days=TARGET_DAYS,
                       book_within_weeks=BOOK_WITHIN_WEEKS, letter_after_days=LETTER_AFTER_DAYS,
                       sentence="The waiting list rules are WL-1 to WL-8.")

    @reg(app, "get", "/waiting-lists", "list_services_with_waiting_lists", "List the services that have a waiting list",
         "List each service with at least one open waiting list entry: the service in words, the number of open entries and "
         "their ids. The weekly validation run starts one validation for each service listed. A service of the table with no "
         "open entry is not listed. It reads only.")
    def list_services_with_waiting_lists():
        by: dict = {}
        for e in d().get("ac_waiting_list_entries", {}).values():
            if e.get("status") == "open":
                by.setdefault(e["service"], []).append(e["id"])
        items = [{"service": s, "open_entries": len(ids), "entry_ids": sorted(ids)} for s, ids in by.items()]
        return listing(items, sentence=(f"{plural(len(items), 'service')} with open waiting list entries: "
                                        f"{', '.join(i['service'] for i in items)}." if items else
                                        "No service has an open waiting list entry."))

    @reg(app, "get", "/waiting-lists/{service}", "list_waiting_list_validation",
         "Get one service's waiting list with every entry measured",
         "Read every open waiting list entry of one service in one call, each with the patient and name, the referral and its "
         "received date, the clock start held on the entry, each pause (who asked for it, its reason, its start, its end or "
         "empty while open), each appointment with its state and date, the patient's flag with its reason, and under "
         "added_by_the_organisation: figures (calendar days from the clock start, or from the date the clock was restarted from "
         "where a consultant restarted it, days paused, days counted, weeks waited, weeks to breach, the "
         "breach date or none while a patient's pause is open, breached yes or no, days past the breach date, and a sentence); "
         "where the entry and the referral differ, figures_by_record for each; where a pause was not asked for by the patient, "
         "the figures if it counts and if it does not; for a missed appointment with no reason, restart_figures from its date; "
         "the last activity with the days since; and action_the_rules_give, the first that applies. An entry whose breach date "
         "is the day of the read has not breached; 84 days since the last activity is due a letter; weeks are rounded down. "
         "proposal_the_rules_give follows the actions. The service may be written as orthopaedics or the orthopaedics service. "
         "A service the table does not hold answers 404 with a sentence; a service with no open entry answers 200 with an "
         "empty list. Saved validations are not part of this read: drafts_on_file only counts them.")
    def list_waiting_list_validation(service: str = svc_p):
        svc = service_or_404(service)
        entries = sorted((e for e in d().get("ac_waiting_list_entries", {}).values()
                          if e.get("service") == svc["service"] and e.get("status") == "open"), key=lambda e: e["id"])
        measured = [measure(e) for e in entries]
        return listing(measured, service=svc["service"], day_of_the_read=long_date(today()),
                       drafts_on_file=received_only(svc, DRAFTS)["drafts_on_file"],
                       proposal_the_rules_give=proposal_for(measured) if measured else None,
                       sentence=(f"{plural(len(measured), 'open entry', 'open entries')} on the {svc['service']} waiting list."
                                 if measured else f"The {svc['service']} service has no open waiting list entry."))

    @reg(app, "get", "/waiting-list-entries/{entry_id}", "get_waiting_list_entry", "Get one waiting list entry measured",
         "Read one waiting list entry with the same measures as the read of the whole list: the entry, its pauses, "
         "appointments and flag, clock_restarted_from and clock_restart where a consultant restarted the clock (the figures then "
         "count from that date), and under added_by_the_organisation the figures, the figures by each record where the entry "
         "and the referral differ, the figures with and without a pause not asked for by the patient, the restart figures for "
         "a missed appointment, the last activity and the action the rules give; and proposal_the_rules_give for the entry "
         "alone. An id the system does not hold answers 404 with the id written out.")
    def get_waiting_list_entry(entry_id: str = Path(..., description="The waiting list entry's id, for example WLE-6305.")):
        m = measure(entry_or_404(entry_id))
        return {**m, "proposal_the_rules_give": proposal_for([m])}

    @reg(app, "get", "/waiting-lists/{service}/validations", "list_saved_waiting_list_validations",
         "List the validations saved for a service's waiting list",
         "Read every waiting list validation saved for one service, oldest first, each with its version number, who wrote it "
         "and when, the entry it is for (empty for the whole list), its rows, its proposal and its summary. A saved validation "
         "is a proposal for the waiting list coordinator, not a decision. With none saved the list is empty and a sentence "
         "says so. A service the table does not hold answers 404.")
    def list_saved_waiting_list_validations(service: str = svc_p):
        svc = service_or_404(service)
        items = svc.get("validation_drafts", [])
        return listing(items, service=svc["service"], sentence=(
            f"{plural(len(items), 'saved validation')} for the {svc['service']} waiting list." if items else
            f"No waiting list validation is saved for the {svc['service']} service."))

    @reg(app, "post", "/waiting-lists/{service}/validations", "save_waiting_list_validation",
         "Save a validation of a waiting list or one entry for the waiting list coordinator (draft)",
         "Save the validation of one service's waiting list, or of one entry of it (entry_id): one row for each entry and a "
         "flag row after a flagged patient's entry, each with the clock start, weeks waited, weeks to breach, what the records "
         "show and a mark (records disagree; rules silent; for the clinician to decide on a restart; breached, for the service "
         "manager; paused, no breach while paused; send a validation letter; book before the breach date; no action; flag on "
         "record), then the proposal (for the waiting list coordinator, every entry has an action; for the waiting list "
         "coordinator, a record to settle first) and an optional summary. This is a draft, stored on the service with who "
         "wrote it, a time and a version number. It changes nothing else: no appointment is booked, no clock restarted and no "
         "patient taken off the list. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         "above, no row is sent, or the entry named is not on this service's list. A service the table does not hold answers "
         "404 and nothing is saved.")
    def save_waiting_list_validation(body: Validation, service: str = svc_p):
        svc = service_or_404(service)
        entry = body.entry_id.strip().upper()
        if entry:
            e = d().get("ac_waiting_list_entries", {}).get(entry)
            if e is None or e.get("service") != svc["service"]:
                raise HTTPException(422, f"{entry} is not an entry on the {svc['service']} waiting list. Nothing was saved.")
        v = st.add_draft(svc, "validation_drafts", {"service": svc["service"], "entry_id": entry or None,
                                                    "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                                                    "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "service": svc["service"], "draft": v,
                "message": (f"Validation version {v['version']} is saved for the {svc['service']} waiting list as a draft. "
                            "No entry was changed.")}

    return measure
