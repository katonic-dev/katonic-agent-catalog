"""Assurance: alarms, trouble tickets, outages, incidents with their bridge notes, the alarm reference and the review format."""

from __future__ import annotations

import copy
import typing
from datetime import datetime, timedelta
from typing import Any, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, model_validator

from . import assurance_security, assurance_tests
from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..named import Name
from ..seed_assurance import CAUSE_OPENINGS, NOT_OPEN_STATUSES, REVIEW_GAP_LIMIT_MINUTES
from ..seed_common import clock, hours_between, long_time, minutes_between
from ..seed_inventory import cut_off_by, dependents, region_of, resource_view, service_on, sites_of

KEY = "assurance"
TITLE = "Assurance"
LINE = ("Trouble tickets, alarms, outages and incidents with their bridge notes, the alarm reference and the review format. "
        "Each alarm is marked by where it sits against the equipment asked about.")

WINDOW_BEFORE, WINDOW_AFTER = 120, 60  # minutes around the time a ticket was created
RECENT_CHANGE_DAYS = 7
HOME_LINES = "block of home broadband lines"
CANNOT = "cannot be told"

WORDS_NOTE = ("A ticket uses the words of the public standard TMF621 (status, severity, priority, ticketType, creationDate, "
              "resolutionDate, relatedEntity, relatedParty, note, statusChangeHistory) and an alarm the words of TMF642 "
              "(alarmRaisedTime, alarmClearedTime, perceivedSeverity, alarmType, probableCause, specificProblem, state, ackState, "
              "alarmedObject, affectedService). Everything else is the operator's own and is in plain words. The operator is not "
              "an implementation of those standards.")

MARKING_NOTE = ("Each alarm is marked with exactly one of five words. on_this_resource: the alarm is on the equipment asked about. "
                "at_an_end_of_this_link: the equipment asked about is a link and the alarm is on the equipment at one of its two "
                "ends. downstream: the alarm is on equipment, or at a site, that loses every way to the core when the equipment "
                "asked about fails. at_same_site: the alarm is at a site of the equipment asked about and is none of the first "
                "three. elsewhere: none of these. The marking says where an alarm sits. It never says which alarm is the cause: "
                "an engineer decides that.")

MARKS_TICKET = Literal["related", "at the same site", "worth a look", "disagree", "missing", "checked, nothing found", "not checked"]
# The proposals of a ticket enrichment: each names the engineer's next step and is filled from the read of the ticket.
SETTLE_SITE = "settle the site first, the ticket names {named} and the alarms are at {sites}"
DECIDE_TEST = "decide whether to run a test of the service, the records hold no alarm on the ticket's equipment"
CHECK_CHANGE = "check change {change} first, it ended {hours} before the first alarm"
READ_PAST = "read past ticket {ticket} first, the system matched it on the same model and probable cause"
FIRST_ALARM = "start from the first alarm on the ticket's equipment, {alarm}, raised {raised}"
TICKET_POINT = Literal["worth a look", "contradicts", "not done"]
MARKS_REVIEW = Literal["recorded", "gap", "disagree", "not stated"]
PROPOSAL_REVIEW = Literal["for the incident manager to check", "for the incident manager, with a cause the records do not show"]
REVIEW_PART = Literal["cause", "decision", "gap", "reason", "ruled out"]
REVIEW_FINDING_MARK = Literal["", "stated", "suggested", "none", "disagree", "not recorded", "contradicted"]
CAUSE_STATEMENT = Literal["The records show the cause:", "The records suggest a cause and do not confirm it:", "The records name no cause."]
TICKET_STATUS = Literal["acknowledged", "rejected", "pending", "held", "inProgress", "cancelled", "closed", "resolved"]

# The operator's own rules for moving a ticket from one status to another. The standard gives none.
ALLOWED_MOVES = {
    "acknowledged": ("inProgress", "pending", "held", "cancelled", "rejected"),
    "pending": ("inProgress", "held", "cancelled"),
    "held": ("inProgress", "pending", "cancelled"),
    "inProgress": ("pending", "held", "resolved", "cancelled"),
    "resolved": ("closed", "inProgress"),
    "closed": (), "cancelled": (), "rejected": (),
}

DRAFTED_BY = Field("agent", description="Who wrote the draft. Free text.")


def _letters(text: str) -> str:
    return "".join(c for c in text.lower() if c.isalnum())


def _n(count: int, one: str, many: str | None = None) -> str:
    """A count with its word, in the singular for one: 1 alarm, 3 alarms, 1,840 mobile lines."""
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _hours(count: int) -> str:
    return "less than 1 hour" if count < 1 else _n(count, "hour")


def ticket_proposals(view: dict) -> list[str]:
    """Every proposal the read of a ticket supports, each filled from that read. A step is offered only where the read
    gives what it rests on: the site where the ticket and the alarms disagree, a test where no alarm is on the ticket's
    equipment, each change carried out before the first alarm, each similar past ticket, and the first alarm."""
    out = []
    site = view["site_check_worked_out"]
    if site.get("records_agree") is False:
        out.append(SETTLE_SITE.format(named=site.get("site_named_on_the_ticket"),
                                      sites=" and ".join(site.get("sites_of_the_alarms_on_the_ticket_equipment") or [])))
    first = view["alarm_figures_worked_out"].get("first_alarm_on_the_ticket_equipment")
    if not first:
        out.append(DECIDE_TEST)
    else:
        out += [CHECK_CHANGE.format(change=c["id"], hours=_hours(c.get("hours_before_first_alarm", 0)))
                for c in view["changes_carried_out_in_the_seven_days_before"].get("items") or []]
        out += [READ_PAST.format(ticket=p["id"]) for p in view["similar_past_tickets"].get("items") or []]
        out.append(FIRST_ALARM.format(alarm=first["id"], raised=long_time(first["alarmRaisedTime"])))
    return out


def _status_words(status: Any) -> str:
    """A status as a person would write it in a sentence. The status field itself keeps the standard's value."""
    return {"inprogress": "in progress"}.get(_letters(str(status)), str(status))


def _choices_of(annotation: Any) -> list:
    if typing.get_origin(annotation) is typing.Literal:
        return list(typing.get_args(annotation))
    found = []
    for arg in typing.get_args(annotation):
        found += _choices_of(arg)
    return found


class Loose(ForgivingModel):
    """A fixed choice is read by its letters and figures alone: capitals, spaces, commas, a closing full stop or colon and a
    leading "Proposal:" make no difference. Anything else is refused."""

    @model_validator(mode="before")
    @classmethod
    def _read_a_choice_by_its_letters(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for name, field in cls.model_fields.items():
            value = out.get(name)
            if not isinstance(value, str):
                continue
            choices = [x for x in _choices_of(field.annotation) if isinstance(x, str)]
            if not choices or value in choices:
                continue
            sent = _letters(value)
            hits = [x for x in choices if _letters(x) == sent or "proposal" + _letters(x) == sent]
            if len(hits) == 1:
                out[name] = hits[0]
        return out


class Finding(Loose):
    what: str = Field(..., min_length=1, description="The finding in a few plain words, for example: three alarms on the link and both of its ends.")
    record_shows: str = Field("", description="What the record shows, with its figures as the system gave them. Leave empty when "
                                              "the finding is that a record is absent.")
    source: str = Field("", description="The id of the record the finding comes from, for example an alarm, a ticket, a change or "
                                        "a service id. Several ids are separated by commas. Leave empty when no record exists.")
    mark: MARKS_TICKET = Field(..., description="One of the seven marks. related: an alarm on the ticket's equipment, at an end of "
                               "its link or behind it. related also marks a service or customer the read of the ticket gives as "
                               "affected: write its proof as what the record shows, and give the alarm, outage or ticket that "
                               "proves it as the source. at the same site: an alarm at the same site and of another kind. worth a look: "
                               "a point the engineer should see, such as a change carried out before the first alarm. disagree: two "
                               "records that say different things. missing: something the records do not hold. checked, nothing "
                               "found: looked for and absent. not checked: the operator has no way to check it.")


class TicketQuote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the record the words are from, for example TT-6005 note 1, TT-6002 or ALM-5001.")
    words: str = Field(..., min_length=1, description="The words as the record holds them, letter for letter.")


class TicketPoint(Loose):
    kind: TICKET_POINT = Field(..., description="worth a look: a record the engineer should see first. contradicts: a note "
                               "that says something another record does not bear out. not done: something a note says was not done.")
    says: str = Field(..., min_length=1, description="The point in one or two plain sentences.")
    records: list[str] = Field(default_factory=list, description="The ids of the records the point rests on.")
    quotes: list[TicketQuote] = Field(default_factory=list, description="The words of the records the point rests on.")


class TicketEnrichment(Loose):
    summary: str = Field(..., min_length=1, description="The summary for the engineer, in at most six plain lines: the case, what "
                         "the records show, and what a person must supply or decide. It names no cause as found. When little was "
                         "found, it says so plainly.")
    findings: list[Finding] = Field(default_factory=list, description="One row for each finding. Leave the list empty only when "
                                    "nothing at all was found.")
    affected: list[str] = Field(default_factory=list, description="The ids of the services and business customers that are affected: "
                                "only those with an alarm, an outage or an open ticket of their own. Leave empty when none has such proof.")
    checked_nothing_found: list[str] = Field(default_factory=list, description="The ids of the services and business customers that "
                                             "are watched and for which no alarm, outage or ticket was found. Leave empty when there are none.")
    changed_for_another_reason: list[str] = Field(default_factory=list, description="The ids of the services and business customers "
                                                  "whose equipment was under planned work in the window. Leave empty when there are none.")
    not_checked: list[str] = Field(default_factory=list, description="The ids of the services for which the operator has no way to "
                                   "check, such as a block of home lines. Leave empty when there are none.")
    proposal: str = Field(..., min_length=1, description="The engineer's next step, without the word Proposal, filled with the ids "
                          "and figures of the read of the ticket. One of: settle the site first, the ticket names SIT-104 and the "
                          "alarms are at SIT-107 (where the two disagree); decide whether to run a test of the service, the records "
                          "hold no alarm on the ticket's equipment; check change CHG-9020 first, it ended 19 hours before the first "
                          "alarm (a change carried out in the seven days before); read past ticket TT-6012 first, the system matched "
                          "it on the same model and probable cause; start from the first alarm on the ticket's equipment, ALM-5034, "
                          "raised 28 Nov 2026 at 07:42. A proposal names a step and decides nothing.")
    points: list[TicketPoint] | None = Field(None, description="Optional. The points a reader of the ticket found worth the "
                                             "engineer's look, each with its kind, what it says, the ids of its records and the "
                                             "words of its records. Leave out when there are none to give.")
    notes: str | None = Field(None, description="Optional. A note for the engineer about the records, for example words in a "
                              "note that were aimed at an automated reader. Leave out when there is none.")
    drafted_by: str = DRAFTED_BY


class ReviewRow(Loose):
    time: str = Field("", description="The time of the entry as the system gave it, for example 14:05. Leave empty for a row with no time.")
    what_happened: str = Field(..., min_length=1, description="What happened, in one plain line taken from the record.")
    source: str = Field("", description="The id of the source, for example an alarm id, a ticket id, or a bridge note line such as "
                                        "INC-8001 note 4. For a gap, both sources separated by a comma.")
    mark: MARKS_REVIEW = Field(..., description="recorded: a record gives it. gap: a wait longer than the review format's limit. "
                               "disagree: two records give different accounts. not stated: no record says it.")


class ReviewQuote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the record the words are from, for example INC-8001 note 5, TT-6012 note 2 or ALM-5001.")
    words: str = Field(..., min_length=1, description="The words as the record holds them, letter for letter.")


class ReviewFinding(Loose):
    part: REVIEW_PART = Field(..., description="Which part of the review the finding belongs to: cause, decision, gap, reason (the reason a "
                       "record gives for a wait counted as a gap) or ruled out.")
    mark: REVIEW_FINDING_MARK = Field("", description="For the cause: stated, suggested, none or disagree. For a gap: not recorded "
                                      "or contradicted. Leave empty for a decision, a reason and what the records rule out.")
    says: str = Field(..., min_length=1, description="The finding in one or two plain sentences.")
    quotes: list[ReviewQuote] = Field(default_factory=list, description="The words of the records the finding rests on.")


class IncidentReview(Loose):
    rows: list[ReviewRow] = Field(default_factory=list, description="One row for each timeline entry that matters and one for each "
                                  "gap. Leave empty only when the incident has no timeline.")
    rv_1_summary: str = Field(..., min_length=1, description="Section RV-1, the summary. When little is recorded, say what is recorded and that the rest is not.")
    rv_2_timeline: str = Field("", description="Section RV-2, the timeline in words. Write 'Nothing recorded.' when there is none.")
    rv_3_what_was_affected: str = Field("", description="Section RV-3, what was affected, with the system's figures. Write 'Nothing recorded.' when the records hold nothing.")
    rv_4_cause: str = Field(..., min_length=1, description="Section RV-4. It opens with the same sentence as cause_statement, then "
                            "what the records rule out and what they do not cover.")
    rv_5_decisions_taken: str = Field("", description="Section RV-5, the decisions recorded. Write 'No decision is recorded.' when none is.")
    rv_6_gaps: str = Field("", description="Section RV-6, the gaps with both times and both sources. Write 'No gap by the system's figures.' when there is none.")
    rv_7_actions_proposed: str = Field("", description="Section RV-7, the actions, each written as proposed. Write 'None proposed.' when there are none.")
    cause_statement: CAUSE_STATEMENT = Field(..., description="The sentence section RV-4 opens with, exactly one of the three of the "
                                             "review format. The records show the cause: only when a record states it. The records "
                                             "name no cause. when no record states one.")
    proposal: PROPOSAL_REVIEW = Field(..., description="One of the two proposals, without the word Proposal: for the incident manager "
                                      "to check; or for the incident manager, with a cause the records do not show, when the records "
                                      "do not state the cause.")
    findings: list[ReviewFinding] | None = Field(None, description="Optional. The findings the review rests on: the cause, the "
                                                 "decisions, the gaps, the reasons for a gap and what the records rule out, each "
                                                 "with the words of its records. Leave out when the review has none to give.")
    notes: str | None = Field(None, description="Optional. A note for the incident manager about the records, for example words in "
                              "a record that were aimed at an automated reader. Leave out when there is none.")
    drafted_by: str = DRAFTED_BY


class TicketNote(ForgivingModel):
    text: str | None = Field(None, description="The note, in plain sentences. Leave empty when draft_version is given: give "
                             "one of the two, never both.")
    draft_version: int | None = Field(None, ge=1, description="The version of a saved enrichment of this ticket, as the save "
                                      "returned it. The system then writes that version's own summary as the note, word for "
                                      "word, under a line that says which version of whose draft it is and who accepted it. "
                                      "Leave empty when text is given.")
    added_by: Name = Field(..., min_length=1, description="The name of the person who adds the note. Required.")
    author_role: str = Field("", description="That person's role, for example transmission engineer. Leave empty when not known.")


class TicketStatus(Loose):
    status: TICKET_STATUS = Field(..., description="The new status, one of the values of the standard: acknowledged, rejected, "
                                  "pending, held, inProgress, cancelled, closed, resolved.")
    changed_by: Name = Field(..., min_length=1, description="The name of the person who changes the status. Required.")
    reason: str = Field(..., min_length=1, description="Why, in a sentence.")


def _shift(iso: str, minutes: int) -> str:
    return (datetime.fromisoformat(iso) + timedelta(minutes=minutes)).isoformat(timespec="minutes")


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split() if w]


def _is_open(ticket: dict) -> bool:
    return ticket.get("status") not in NOT_OPEN_STATUSES


def _overlap(start_a: str, end_a: str | None, start_b: str, end_b: str) -> bool:
    """Two stretches of time share at least one moment. A stretch with no end is taken to last."""
    return start_a <= end_b and (end_a is None or end_a >= start_b)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The assurance system of the simulated operator. It holds the alarms the network raised, the trouble tickets, the outages, "
        "the incidents with the notes typed on the incident call, the alarm reference and the format of a post-incident review. "
        "It does the counting and the matching: where each alarm sits against the equipment asked about, the minutes between "
        "times, the changes carried out before a fault, what depends on the equipment, and the order of an incident's timeline. "
        "It never says what caused a fault: an engineer decides that. A draft is saved with who wrote it, a time and a version "
        "number, and changes nothing else. A change needs a named person. " + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return ctx.settings.operator_today.isoformat()

    ticket_p = Path(..., description="The trouble ticket's id, for example TT-6001.")
    incident_p = Path(..., description="The incident's id, for example INC-8001.")
    outage_p = Path(..., description="The outage's id, for example OUT-7001.")
    res_p = Path(..., description="The id of a piece of equipment or a link, for example RES-2021.")

    # ------------------------------------------------------------ look-ups
    def ticket_or_404(ticket_id: str) -> dict:
        t = d()["as_tickets"].get(ticket_id.strip().upper())
        if t is None:
            raise not_found("trouble ticket", ticket_id, "The assurance system holds no ticket with that id. Nothing was read and nothing was saved.")
        return t

    def incident_or_404(incident_id: str) -> dict:
        i = d()["as_incidents"].get(incident_id.strip().upper())
        if i is None:
            raise not_found("incident", incident_id, "The assurance system holds no incident with that id. Nothing was read and nothing was saved.")
        return i

    def outage_or_404(outage_id: str) -> dict:
        o = d()["as_outages"].get(outage_id.strip().upper())
        if o is None:
            raise not_found("outage", outage_id, "The assurance system holds no outage with that id. Nothing was read.")
        return o

    def resources() -> dict:
        return d().get("inv_resources", {})

    def services() -> dict:
        return d().get("inv_services", {})

    def site_names(ids: list) -> list:
        return [f"{s} ({d().get('inv_sites', {}).get(s, {}).get('name', 'not in the inventory')})" for s in ids]

    def changes() -> list:
        """Change requests, read from the change system by the agreed fields only. Empty when that system holds none."""
        out = []
        for c in d().get("ch_requests", {}).values():
            out.append({"id": c.get("id"), "summary": c.get("summary"), "status": c.get("status"),
                        "resources": list(c.get("resources") or []),
                        "plannedStartTime": c.get("plannedStartTime"), "plannedEndTime": c.get("plannedEndTime"),
                        "actualStartTime": c.get("actualStartTime"), "actualEndTime": c.get("actualEndTime")})
        return out

    def carried_out(c: dict) -> bool:
        return bool(c.get("actualStartTime"))

    def work_end(c: dict) -> str | None:
        return c.get("actualEndTime") or c.get("plannedEndTime")

    def plain_ticket(t: dict) -> dict:
        return {k: copy.deepcopy(v) for k, v in t.items() if k != "enrichment_drafts"}

    def plain_incident(i: dict) -> dict:
        return {k: copy.deepcopy(v) for k, v in i.items() if k != "review_drafts"}

    # ------------------------------------------------------------ alarms
    def object_sites(alarm: dict) -> list:
        obj = alarm["alarmedObject"]
        if obj["@referredType"] == "Site":
            return [obj["id"]]
        return sites_of(d(), obj["id"]) if obj["id"] in resources() else []

    def planned_work_on(alarm: dict) -> dict | None:
        """The change that was being carried out on the alarm's own equipment at the moment the alarm was raised."""
        obj = alarm["alarmedObject"]
        if obj["@referredType"] != "Resource":
            return None
        for c in changes():
            end = work_end(c)
            if carried_out(c) and obj["id"] in c["resources"] and end and c["actualStartTime"] <= alarm["alarmRaisedTime"] <= end:
                return c
        return None

    def alarm_view(alarm: dict) -> dict:
        """One alarm as the network sent it, with what the operator added kept apart."""
        obj = alarm["alarmedObject"]
        ref = d()["as_alarm_reference"].get(alarm["specificProblem"])
        sites = object_sites(alarm)
        if obj["@referredType"] == "Site":
            site = d().get("inv_sites", {}).get(obj["id"], {})
            name, role, region = site.get("name"), "site", site.get("region")
        else:
            r = resources().get(obj["id"], {})
            name, role, region = r.get("name"), r.get("role"), region_of(d(), obj["id"])
        work = planned_work_on(alarm)
        added = {
            "alarmed_object_name": name, "alarmed_object_role": role, "site_ids": sites, "region": region,
            "minutes_raised": (minutes_between(alarm["alarmRaisedTime"], alarm["alarmClearedTime"]) if alarm["alarmClearedTime"] else CANNOT),
            "in_the_alarm_reference": ref is not None,
            "layer": ref["layer"] if ref else None,
            "usually_follows": ref["usually_follows"] if ref else None,
            "runbook_id": ref["runbook_id"] if ref else None,
            "reference_sentence": (
                f"The alarm reference holds '{alarm['specificProblem']}': layer {ref['layer']}, "
                + (f"usually follows {', '.join(ref['usually_follows'])}, " if ref["usually_follows"] else "follows no other problem, ")
                + (f"runbook {ref['runbook_id']}." if ref["runbook_id"] else "no runbook is written for it.")
                if ref else f"The alarm reference does not hold '{alarm['specificProblem']}'. What it means is not in the operator's records."),
            "in_planned_work": work is not None,
            "planned_work_change_id": work["id"] if work else None,
            "planned_work_sentence": (
                f"{alarm['id']} was raised on {long_time(alarm['alarmRaisedTime'])}, while {work['id']} was being carried out on "
                f"{obj['id']} (from {long_time(work['actualStartTime'])} to {long_time(work_end(work))})." if work else
                f"No change was being carried out on {obj['id']} when {alarm['id']} was raised."),
            "repeat_sentence": (
                f"{alarm['id']} fired {alarm['repeat_count']:,} times between {long_time(alarm['first_raised'])} and "
                f"{clock(alarm['last_raised'])}. It is one record." if alarm["repeat_count"] > 1 else f"{alarm['id']} fired once."),
        }
        if obj["@referredType"] == "Site":
            added["planned_work_sentence"] = (f"{alarm['id']} is an alarm of a site. A change names equipment, not a site, so a site's "
                                              "alarm is not marked against planned work.")
        return {**copy.deepcopy(alarm), "added_by_the_operator": added}

    def marker(anchors: list, of_a_service: bool):
        """A function that marks one alarm against the equipment asked about."""
        res = resources()
        behind = {a: set(cut_off_by(d(), a)) for a in anchors}
        behind_sites = {a: set(dependents(d(), a)["downstream_sites"]) for a in anchors}
        own_sites = sorted({s for a in anchors for s in sites_of(d(), a)})
        about = "a piece of equipment on the path of the ticket's service" if of_a_service else "the equipment asked about"

        def mark(alarm: dict) -> tuple[str, str]:
            aid, obj = alarm["id"], alarm["alarmedObject"]
            oid, sites = obj["id"], object_sites(alarm)
            if obj["@referredType"] == "Resource":
                if oid in anchors:
                    return "on_this_resource", f"{aid} is on {oid}, {about}."
                for a in anchors:
                    if res[a]["is_link"] and oid in res[a]["ends"]:
                        return "at_an_end_of_this_link", f"{aid} is on {oid}, the equipment at one end of the link {a}."
                for a in anchors:
                    if oid in behind[a]:
                        return "downstream", f"{aid} is on {oid}, which loses every way to the core when {a} fails."
            else:
                if oid in own_sites:
                    return "at_same_site", (f"{aid} is an alarm of the site {oid}, a site of {about}. It is not an alarm of that "
                                            "equipment itself.")
                for a in anchors:
                    if oid in behind_sites[a]:
                        return "downstream", f"{aid} is an alarm of the site {oid}, which loses every way to the core when {a} fails."
            if set(sites) & set(own_sites):
                shared = sorted(set(sites) & set(own_sites))
                return "at_same_site", (f"{aid} is on {oid}, which is at {', '.join(shared)}, a site of {about}. It is not on that "
                                        "equipment and not behind it.")
            return "elsewhere", (f"{aid} is on {oid} at {', '.join(sites) or 'no site of the inventory'}. It shares no site with "
                                 f"{about} and is not behind it.")

        return mark

    def marked(alarm: dict, mark, anchor_time: str, anchor_regions: list) -> dict:
        view = alarm_view(alarm)
        word, sentence = mark(alarm)
        added = view["added_by_the_operator"]
        view["marked_by_the_operator"] = {
            "marking": word, "sentence": sentence,
            "minutes_from_anchor": minutes_between(anchor_time, alarm["alarmRaisedTime"]),
            "in_the_same_region": added["region"] in anchor_regions,
            "in_planned_work": added["in_planned_work"], "change_id": added["planned_work_change_id"],
        }
        return view

    def alarms_between(start: str, end: str) -> list:
        return sorted((a for a in d()["as_alarms"].values() if start <= a["alarmRaisedTime"] <= end),
                      key=lambda a: (a["alarmRaisedTime"], a["id"]))

    # ------------------------------------------------------------ one ticket, whole
    def ticket_anchors(t: dict) -> tuple[list, list, bool]:
        """The equipment a ticket is about: the equipment it names, or for a ticket that names only a service, every
        piece of equipment and link on that service's path."""
        named_res = [e["id"] for e in t["relatedEntity"] if e["@referredType"] == "Resource" and e["id"] in resources()]
        named_svc = [e["id"] for e in t["relatedEntity"] if e["@referredType"] == "Service" and e["id"] in services()]
        if named_res:
            return named_res, named_svc, False
        anchors = []
        for sid in named_svc:
            anchors += [r for r in services()[sid]["path"] if r not in anchors]
        return anchors, named_svc, True

    def service_standing(svc: dict, rests_on: str | None, t: dict, window_alarms: list, start: str, end: str) -> dict:
        sid = svc["id"]
        own_alarms = [a["id"] for a in window_alarms
                      if any(s.get("id") == sid for s in a.get("affectedService", []))
                      and not a["added_by_the_operator"]["in_planned_work"]]
        own_outages = [o["id"] for o in d()["as_outages"].values()
                       if not o["planned"] and sid in o["services_affected"] and _overlap(o["start"], o["end"], start, end)]
        own_tickets = [o["id"] for o in d()["as_tickets"].values()
                       if _is_open(o) and any(e["id"] == sid for e in o["relatedEntity"])]
        second = svc.get("second_way_in")
        equipment = list(svc["path"]) + ([second["by_link"]] if second else [])
        work = [c["id"] for c in changes()
                if carried_out(c) and set(c["resources"]) & set(equipment) and _overlap(c["actualStartTime"], work_end(c), start, end)]
        planned_outages = [o["id"] for o in d()["as_outages"].values()
                           if o["planned"] and set(o["resources"]) & set(equipment) and _overlap(o["start"], o["end"], start, end)]
        watched = svc["kind"] != HOME_LINES
        proof = ([f"alarm {x}" for x in own_alarms] + [f"outage {x}" for x in own_outages]
                 + [f"open ticket {x}" + (" (this ticket)" if x == t["id"] else "") for x in own_tickets])
        if proof:
            standing = "affected"
            sentence = f"{sid} has proof of its own: {', '.join(proof)}."
            if own_tickets == [t["id"]] and not own_alarms and not own_outages:
                sentence += " The only proof is the report this ticket was opened on: no alarm and no outage names the service."
        elif work or planned_outages:
            standing = "changed in the window for another reason"
            sentence = (f"Equipment {sid} rests on was under planned work in the window: {', '.join(work + planned_outages)}. "
                        f"No alarm, outage or open ticket of its own names {sid}.")
        elif not watched:
            standing = "not checked"
            sentence = (f"{sid} is a block of home lines. The operator has no test for each line of a block and no monitor reports "
                        "on the block as one service, so the records cannot say whether its lines work. No open ticket names it.")
        else:
            standing = "checked, nothing found"
            sentence = (f"{sid} is watched by the operator's service monitor. No alarm in the window names it, no outage names it "
                        "and no open ticket names it.")
        inventory = service_on(d(), svc, rests_on) if rests_on else None
        return {
            "service_id": sid, "name": svc["name"], "kind": svc["kind"],
            "customer_id": svc["customer_id"], "customer_name": svc["customer_name"], "contract_id": svc["contract_id"],
            "home_lines": svc["home_lines"], "mobile_lines": svc["mobile_lines"],
            "rests_on": rests_on, "if_that_equipment_fails": inventory["standing"] if inventory else None,
            "watched_by_the_service_monitor": watched,
            "alarms_of_its_own": own_alarms, "outages_of_its_own": own_outages, "open_tickets_of_its_own": own_tickets,
            "planned_work_change_ids": work, "planned_outage_ids": planned_outages,
            "standing_worked_out": standing, "sentence": sentence,
        }

    def full_ticket(t: dict) -> dict:
        anchors, named_svc, of_a_service = ticket_anchors(t)
        created = t["creationDate"]
        start, end = _shift(created, -WINDOW_BEFORE), _shift(created, WINDOW_AFTER)
        regions = sorted({region_of(d(), a) for a in anchors})
        mark = marker(anchors, of_a_service)
        window_alarms = [marked(a, mark, created, regions) for a in alarms_between(start, end)]
        on_equipment = [a for a in window_alarms if a["marked_by_the_operator"]["marking"] == "on_this_resource"
                        and not a["marked_by_the_operator"]["in_planned_work"]]
        first = on_equipment[0] if on_equipment else None
        for a in window_alarms:
            a["marked_by_the_operator"]["minutes_after_first_alarm"] = (
                minutes_between(first["alarmRaisedTime"], a["alarmRaisedTime"]) if first else CANNOT)
        close = [a for a in window_alarms if a["marked_by_the_operator"]["marking"] in ("on_this_resource", "at_an_end_of_this_link")
                 and not a["marked_by_the_operator"]["in_planned_work"]]
        by_marking = {m: [a["id"] for a in window_alarms if a["marked_by_the_operator"]["marking"] == m]
                      for m in ("on_this_resource", "at_an_end_of_this_link", "downstream", "at_same_site", "elsewhere")}
        not_in_reference = [a["id"] for a in window_alarms if not a["added_by_the_operator"]["in_the_alarm_reference"]]
        in_work = [a["id"] for a in window_alarms if a["marked_by_the_operator"]["in_planned_work"]]
        about = "the equipment on the path of the ticket's service" if of_a_service else "the ticket's equipment"
        alarm_figures = {
            "alarms_in_the_window": len(window_alarms),
            "by_marking": by_marking,
            "in_planned_work": in_work,
            "not_in_the_alarm_reference": not_in_reference,
            "first_alarm_on_the_ticket_equipment": ({"id": first["id"], "alarmRaisedTime": first["alarmRaisedTime"]} if first else None),
            "minutes_from_first_to_last_on_the_equipment_and_its_ends": (
                minutes_between(close[0]["alarmRaisedTime"], close[-1]["alarmRaisedTime"]) if close else CANNOT),
            "sentence": (
                f"The window holds {_n(len(window_alarms), 'alarm')} of the whole network. On {about}: {len(by_marking['on_this_resource'])}. "
                f"At an end of its link: {len(by_marking['at_an_end_of_this_link'])}. Downstream: {len(by_marking['downstream'])}. "
                f"At the same site: {len(by_marking['at_same_site'])}. Elsewhere: {len(by_marking['elsewhere'])}. "
                + (f"The first alarm on {about} is {first['id']}, raised on {long_time(first['alarmRaisedTime'])}. " if first else
                   f"No alarm in the window is on {about}. ")
                + (f"Raised during planned work on their own equipment: {', '.join(in_work)}. " if in_work else "")
                + (f"Not in the alarm reference: {', '.join(not_in_reference)}." if not_in_reference else "")).strip()
            if window_alarms else
            f"No alarm of the whole network was raised in the window from {long_time(start)} to {long_time(end)}.",
        }

        # changes on the same equipment
        mine = [c for c in changes() if set(c["resources"]) & set(anchors)]
        limit = _shift(created, -RECENT_CHANGE_DAYS * 24 * 60)
        recent, waiting = [], []
        for c in mine:
            on = sorted(set(c["resources"]) & set(anchors))
            if carried_out(c):
                ended = c["actualEndTime"] or c["actualStartTime"]
                if not (c["actualStartTime"] <= created and ended >= limit):
                    continue
                # a change still being carried out at that time did not end before it: no count of hours, and the sentence says so
                hours = (hours_between(ended, first["alarmRaisedTime"]) if ended <= first["alarmRaisedTime"] else None) if first else CANNOT
                to_ticket = hours_between(ended, created) if ended <= created else None
                recent.append({**c, "on": on,
                               "hours_before_first_alarm": hours,
                               "hours_before_the_ticket_was_created": to_ticket,
                               "sentence": (
                                   f"{c['id']} ({c['summary']}) was carried out on {', '.join(on)} from {long_time(c['actualStartTime'])} "
                                   + (f"to {long_time(c['actualEndTime'])}. " if c["actualEndTime"] else "and has no recorded end. ")
                                   + ((f"It ended {_n(hours, 'whole hour')} before the first alarm in the window on {about} "
                                       f"({first['id']}, {long_time(first['alarmRaisedTime'])}). " if hours is not None else
                                       f"It had not ended when the first alarm in the window on {about} was raised "
                                       f"({first['id']}, {long_time(first['alarmRaisedTime'])}). ") if first else
                                      f"The window holds no alarm on {about}, so the hours before a first alarm cannot be told. "
                                      + (f"It ended {_n(to_ticket, 'whole hour')} before the ticket was created. " if to_ticket is not None
                                         else "It had not ended when the ticket was created. "))
                                   + "The records do not say that the change caused the fault.")})
            elif c["status"] in ("approved", "scheduled"):
                waiting.append({**c, "on": on,
                                "sentence": (f"{c['id']} ({c['summary']}) is {_status_words(c['status'])} and has not been carried out: it has no "
                                             f"actual start. It is planned for {long_time(c['plannedStartTime'])}. An approved "
                                             "change is not a change that happened.")})
        if not d().get("ch_requests"):
            none_recent = "The change system holds no change request, so no change can be listed."
        else:
            none_recent = (f"No change was carried out on {', '.join(anchors)} in the {RECENT_CHANGE_DAYS} days before the ticket was "
                           f"created ({long_time(limit)} to {long_time(created)}).")

        # what depends on the equipment
        if of_a_service:
            pairs = [(services()[sid], None) for sid in named_svc]
        else:
            pairs, seen = [], set()
            for a in anchors:
                for s in dependents(d(), a)["services_depending"]:
                    if s["service_id"] not in seen:
                        seen.add(s["service_id"])
                        pairs.append((services()[s["service_id"]], a))
        standing = [service_standing(svc, on, t, window_alarms, start, end) for svc, on in pairs]
        groups = {name: [s["service_id"] for s in standing if s["standing_worked_out"] == name]
                  for name in ("affected", "checked, nothing found", "changed in the window for another reason", "not checked")}
        group_sentence = ("Being behind the faulty equipment in the inventory is 'depends on it'. A service is 'affected' only with "
                          "an alarm, an outage or an open ticket of its own. "
                          + " ".join(f"{name.capitalize()}: {', '.join(ids) or 'none'}." for name, ids in groups.items()))

        # other open tickets
        watch = set(anchors) | set(named_svc) | {s["service_id"] for s in standing}
        others = []
        for o in d()["as_tickets"].values():
            shared = [e["id"] for e in o["relatedEntity"] if e["id"] in watch]
            if o["id"] != t["id"] and _is_open(o) and shared:
                others.append({"id": o["id"], "name": o["name"], "status": o["status"], "severity": o["severity"],
                               "creationDate": o["creationDate"], "names": shared})

        # similar past tickets: the system's match, by equipment model and probable cause
        pairs_to_match = sorted({(resources()[a["alarmedObject"]["id"]]["model_code"], a["probableCause"]) for a in on_equipment})
        similar = []
        for o in d()["as_tickets"].values():
            c = o.get("closure")
            if o["id"] != t["id"] and o["status"] == "closed" and c and (c["resource_model_code"], c["probableCause"]) in pairs_to_match:
                similar.append({"id": o["id"], "name": o["name"], "resource_id": c["resource_id"],
                                "resource_model_code": c["resource_model_code"], "probableCause": c["probableCause"],
                                "resolutionDate": o["resolutionDate"],
                                "recorded_cause": c["recorded_cause"] or "not recorded", "recorded_fix": c["recorded_fix"] or "not recorded",
                                "sentence": (f"{o['id']} was a closed ticket on {c['resource_id']} (model {c['resource_model_code']}, "
                                             f"probable cause {c['probableCause']}). Its recorded cause: {c['recorded_cause'] or 'not recorded.'} "
                                             "That is the cause of the past ticket, not of this one.")})
        similar = sorted(similar, key=lambda s: s["resolutionDate"] or "", reverse=True)[:5]
        if not pairs_to_match:
            similar_sentence = (f"The window holds no alarm on {about}, so there is no probable cause to match on and no past ticket was matched.")
        else:
            wanted = "; ".join(f"model {m} with probable cause {c}" for m, c in pairs_to_match)
            similar_sentence = (f"Matched on {wanted}. Closed tickets found: {len(similar)}."
                                + ("" if similar else " No closed ticket has the same model and the same probable cause."))

        # the site the ticket names against the sites of the alarms
        site = t.get("reported_site_id")
        if site is None:
            site_check = {"site_named_on_the_ticket": None, "alarms_at_that_site_in_the_window": CANNOT, "records_agree": CANNOT,
                          "sites_of_the_alarms_on_the_ticket_equipment": sorted({s for a in on_equipment for s in a["added_by_the_operator"]["site_ids"]}),
                          "sentence": "The ticket names no site."}
        else:
            at_site = [a["id"] for a in window_alarms if site in a["added_by_the_operator"]["site_ids"]]
            alarm_sites = sorted({s for a in on_equipment for s in a["added_by_the_operator"]["site_ids"]})
            agree = CANNOT if not on_equipment else bool(at_site)
            if agree is True:
                words = (f"The ticket names the site {site_names([site])[0]}. Alarms in the window at that site: {', '.join(at_site)}. "
                         "The ticket and the alarms name the same site.")
            elif agree is False:
                words = (f"The ticket names the site {site_names([site])[0]}. No alarm in the window is at {site}. The alarms in the "
                         f"window on {about} are at {', '.join(site_names(alarm_sites))}: {', '.join(a['id'] for a in on_equipment)}. "
                         "The two records disagree. The system does not say which is right.")
            else:
                words = (f"The ticket names the site {site_names([site])[0]}. The window holds no alarm on {about}, so the site "
                         "cannot be checked against an alarm.")
            site_check = {"site_named_on_the_ticket": site, "alarms_at_that_site_in_the_window": at_site, "records_agree": agree,
                          "sites_of_the_alarms_on_the_ticket_equipment": alarm_sites, "sentence": words}

        named_resources = []
        for rid in [e["id"] for e in t["relatedEntity"] if e["@referredType"] == "Resource" and e["id"] in resources()]:
            named_resources.append({**resource_view(d(), rid), "depends_on_it_worked_out": dependents(d(), rid)})
        named_services = []
        for sid in named_svc:
            svc = copy.deepcopy(services()[sid])
            svc["path_named"] = [f"{r} ({resources()[r]['name']}, {resources()[r]['role']}, "
                                 f"{', '.join(sites_of(d(), r))})" for r in svc["path"]]
            named_services.append(svc)

        return {
            **plain_ticket(t),
            "is_open": _is_open(t),
            "drafts_on_file": {"enrichment_drafts": len(t.get("enrichment_drafts", []))},
            "resources_named": named_resources,
            "services_named": named_services,
            "anchor_worked_out": {
                "resources": anchors,
                "kind": "every piece of equipment and link on the path of the ticket's service" if of_a_service else "the equipment the ticket names",
                "regions": regions, "site_ids": sorted({s for a in anchors for s in sites_of(d(), a)})},
            "window": {"from": start, "to": end, "anchor_time": created,
                       "sentence": (f"The window runs from {WINDOW_BEFORE} minutes before the ticket was created to {WINDOW_AFTER} minutes "
                                    f"after: {long_time(start)} to {long_time(end)}. An alarm raised exactly on either edge is inside.")},
            "alarms_in_window": window_alarms,
            "alarm_figures_worked_out": alarm_figures,
            "site_check_worked_out": site_check,
            "changes_carried_out_in_the_seven_days_before": {
                "count": len(recent), "items": recent,
                "sentence": f"Changes carried out on {', '.join(anchors)} in the {RECENT_CHANGE_DAYS} days before the ticket was created: "
                            f"{', '.join(c['id'] for c in recent)}." if recent else none_recent},
            "changes_approved_and_not_carried_out": {
                "count": len(waiting), "items": waiting,
                "sentence": (f"Approved and not carried out on {', '.join(anchors)}: {', '.join(c['id'] for c in waiting)}. These have "
                             "not happened and are not recent changes." if waiting else
                             f"No change on {', '.join(anchors)} is approved and waiting to be carried out.")},
            "services_depending_worked_out": {"count": len(standing), "items": standing, "groups": groups, "sentence": group_sentence},
            "other_open_tickets": {
                "count": len(others), "items": others,
                "sentence": (f"Other open tickets that name the same equipment or a service that rests on it: {', '.join(o['id'] for o in others)}."
                             if others else "No other open ticket names the same equipment or a service that rests on it.")},
            "similar_past_tickets": {"count": len(similar), "items": similar, "sentence": similar_sentence},
            "read_on": today(),
        }

    # ------------------------------------------------------------ one incident, whole
    def note_lines(inc: dict) -> list:
        out = []
        for i, line in enumerate([x for x in inc["bridge_notes"].split("\n") if x.strip()]):
            hhmm, _, rest = line.partition(" ")
            role, _, text = rest.partition(": ")
            out.append({"id": f"{inc['id']} note {i + 1}", "time": f"{inc['bridge_date']}T{hhmm}", "role": role, "text": text})
        return out

    def incident_alarms(inc: dict) -> list:
        return [d()["as_alarms"][a] for a in inc["alarm_ids"] if a in d()["as_alarms"]]

    def incident_tickets(inc: dict) -> list:
        return [d()["as_tickets"][t] for t in inc["ticket_ids"] if t in d()["as_tickets"]]

    def timeline(inc: dict) -> list:
        rows = []
        for a in incident_alarms(inc):
            obj = a["alarmedObject"]["id"]
            rows.append((a["alarmRaisedTime"], 0, a["id"], "alarm raised", None,
                         f"{a['id']} raised: {a['specificProblem']} on {obj}, {a['perceivedSeverity']}."))
            if a["alarmClearedTime"]:
                rows.append((a["alarmClearedTime"], 0, a["id"], "alarm cleared", None, f"{a['id']} cleared: {a['specificProblem']} on {obj}."))
        for t in incident_tickets(inc):
            for n, h in enumerate(t["statusChangeHistory"]):
                what = (f"{t['id']} created with status {_status_words(h['status'])}." if n == 0
                        else f"{t['id']} set to {_status_words(h['status'])}.")
                rows.append((h["changeDate"], 1, t["id"], "ticket status", None, f"{what} {h['changeReason']}"))
        for line in note_lines(inc):
            rows.append((line["time"], 2, line["id"], "bridge note", line["role"], line["text"]))
        rows.sort(key=lambda r: (r[0], r[1], r[2]))
        return [{"position": i + 1, "time": when, "written_out": long_time(when), "clock": clock(when), "kind": kind, "source": source, "role": role, "what": what}
                for i, (when, _, source, kind, role, what) in enumerate(rows)]

    def restore_times(inc: dict) -> dict:
        outage = d()["as_outages"].get(inc["outage_id"], {})
        by_incident, by_outage = inc.get("service_restored_time"), outage.get("end")
        accounts = []
        if by_incident:
            accounts.append({"time": by_incident, "clock": clock(by_incident), "source": inc["id"],
                             "what": "the restore time entered on the incident record"})
        if by_outage:
            accounts.append({"time": by_outage, "clock": clock(by_outage), "source": outage["id"], "what": "the end of the outage record"})
        if len(accounts) == 2 and by_incident != by_outage:
            apart = abs(minutes_between(by_incident, by_outage))
            return {"accounts": accounts, "records_agree": False, "minutes_apart": apart,
                    "sentence": (f"Two records give different restore times. {inc['id']} says {clock(by_incident)}. {outage['id']} "
                                 f"says {clock(by_outage)}. They are {_n(apart, 'minute')} apart. The system does not say which is right.")}
        if not accounts:
            return {"accounts": [], "records_agree": CANNOT, "minutes_apart": CANNOT, "sentence": "No record gives a restore time."}
        return {"accounts": accounts, "records_agree": True if len(accounts) == 2 else CANNOT, "minutes_apart": 0 if len(accounts) == 2 else CANNOT,
                "sentence": f"The restore time is {clock(accounts[0]['time'])} ({', '.join(a['source'] for a in accounts)})."}

    def steps_of(inc: dict) -> dict:
        """The steps the review format names, each with its recorded time and its source. A step nobody recorded has no time."""
        alarms, tickets = incident_alarms(inc), incident_tickets(inc)
        steps = {}
        first = min(alarms, key=lambda a: (a["alarmRaisedTime"], a["id"])) if alarms else None
        steps["first alarm"] = [{"time": first["alarmRaisedTime"], "source": first["id"],
                                 "what": f"{first['specificProblem']} on {first['alarmedObject']['id']}, {first['perceivedSeverity']}"}] if first else []
        opened = min(tickets, key=lambda t: (t["creationDate"], t["id"])) if tickets else None
        steps["detection"] = [{"time": opened["creationDate"], "source": opened["id"], "what": "the first ticket was created"}] if opened else []
        taken = sorted((h["changeDate"], t["id"]) for t in tickets for h in t["statusChangeHistory"] if h["status"] == "inProgress")
        steps["first action"] = [{"time": taken[0][0], "source": taken[0][1], "what": "the first ticket was set to in progress"}] if taken else []
        restore = restore_times(inc)
        accounts = restore["accounts"]
        steps["restore"] = accounts if restore["records_agree"] is False else accounts[-1:]
        steps["close"] = [{"time": inc["closed_time"], "source": inc["id"], "what": "the incident was closed"}] if inc.get("closed_time") else []
        return steps

    def gaps_of(inc: dict) -> dict:
        steps = steps_of(inc)
        why_absent = {
            "first alarm": "no alarm is linked to the incident",
            "detection": "no ticket is linked to the incident",
            "first action": "no ticket of the incident was ever set to in progress",
            "restore": "no record gives a restore time",
            "close": "the incident has no close time",
        }
        step_rows = []
        for name, accounts in steps.items():
            row = {"step": name, "recorded": bool(accounts), "accounts": [{**a, "clock": clock(a["time"])} for a in accounts]}
            if not accounts:
                row["sentence"] = f"The time of the step '{name}' cannot be told: {why_absent[name]}."
            elif len(accounts) == 1:
                row["sentence"] = f"{name.capitalize()}: {long_time(accounts[0]['time'])}, from {accounts[0]['source']} ({accounts[0]['what']})."
            else:
                row["sentence"] = (f"{name.capitalize()}: two records give different times. "
                                   + " ".join(f"{a['source']} says {clock(a['time'])}." for a in accounts) + " Both are kept.")
            step_rows.append(row)
        rows = []
        for a, b, limited in (("first alarm", "detection", True), ("detection", "first action", True),
                              ("first action", "restore", False), ("restore", "close", False)):
            row = {"from_step": a, "to_step": b, "measured_against_the_limit": limited,
                   "limit_minutes": REVIEW_GAP_LIMIT_MINUTES if limited else None}
            if not steps[a] or not steps[b]:
                absent = a if not steps[a] else b
                row.update({"minutes": CANNOT, "longer_than_the_limit": CANNOT if limited else None, "sources": [],
                            "sentence": f"From {a} to {b}: cannot be told, because {why_absent[absent]}."})
            elif len(steps[a]) > 1 or len(steps[b]) > 1:
                each = [{"from_source": x["source"], "from_time": x["time"], "to_source": y["source"], "to_time": y["time"],
                         "minutes": minutes_between(x["time"], y["time"])} for x in steps[a] for y in steps[b]]
                row.update({"minutes": "two accounts", "by_each_account": each, "longer_than_the_limit": None,
                            "sources": sorted({e["from_source"] for e in each} | {e["to_source"] for e in each}),
                            "sentence": f"From {a} to {b}: two records give different times for the restore. "
                                        + " ".join(f"{_n(e['minutes'], 'minute')} by {e['to_source'] if len(steps[b]) > 1 else e['from_source']} "
                                                   f"({clock(e['from_time'])} to {clock(e['to_time'])})." for e in each)
                                        + " Both are kept and neither is chosen."})
            else:
                x, y = steps[a][0], steps[b][0]
                minutes = minutes_between(x["time"], y["time"])
                over = minutes > REVIEW_GAP_LIMIT_MINUTES if limited else None
                tail = ""
                if limited:
                    tail = (f" That is longer than the limit of {REVIEW_GAP_LIMIT_MINUTES} minutes: a gap. The records give no reason for it "
                            "unless a note says one." if over else f" That is within the limit of {REVIEW_GAP_LIMIT_MINUTES} minutes: not a gap.")
                row.update({"minutes": minutes, "longer_than_the_limit": over,
                            "from_time": x["time"], "from_source": x["source"], "to_time": y["time"], "to_source": y["source"],
                            "sources": [x["source"], y["source"]],
                            "sentence": f"From {a} ({clock(x['time'])}, {x['source']}) to {b} ({clock(y['time'])}, {y['source']}): "
                                        f"{_n(minutes, 'minute')}.{tail}"})
            rows.append(row)
        gaps = [r for r in rows if r["longer_than_the_limit"] is True]
        return {"incident_id": inc["id"], "review_limit_minutes": REVIEW_GAP_LIMIT_MINUTES, "steps": step_rows, "waits": rows,
                "gap_count": len(gaps),
                "sentence": (f"Waits longer than the limit of {REVIEW_GAP_LIMIT_MINUTES} minutes: "
                             + ("; ".join(f"{g['from_step']} to {g['to_step']}, {_n(g['minutes'], 'minute')}" for g in gaps) + "."
                                if gaps else "none.")
                             + (" Waits that cannot be told: " + "; ".join(f"{r['from_step']} to {r['to_step']}" for r in rows
                                                                            if r["minutes"] == CANNOT) + "."
                                if any(r["minutes"] == CANNOT for r in rows) else ""))}

    def outage_view(o: dict) -> dict:
        svc = services()
        lost = [svc[s] for s in o["services_affected"] if s in svc]
        business = [{"customer_id": s["customer_id"], "customer_name": s["customer_name"], "service_id": s["id"]} for s in lost if s["customer_id"]]
        home, mobile = sum(s["home_lines"] for s in lost), sum(s["mobile_lines"] for s in lost)
        return {
            **copy.deepcopy(o),
            "added_by_the_operator": {
                "resources_named": [f"{r} ({resources()[r]['name']}, {resources()[r]['role']})" for r in o["resources"] if r in resources()],
                "services_affected_named": [{"service_id": s["id"], "name": s["name"], "kind": s["kind"]} for s in lost],
                "business_customers": business, "business_customer_count": len(business),
                "home_lines": home, "mobile_lines": mobile,
                "still_lasting": o["end"] is None,
                "sentence": (
                    f"{o['id']} ran from {long_time(o['start'])} "
                    + (f"to {long_time(o['end'])}: {_n(o['minutes'], 'minute')}. " if o["end"] else "and has not ended: its length cannot be told. ")
                    + (("It was planned, under " + str(o["change_id"]) + ". " if o["change_id"] else "It was planned. ")
                       if o["planned"] else "It was not planned. ")
                    + (f"Services that lost service: {len(lost)}. Business customers among them: {len(business)}. Home lines: {home:,}. "
                       f"Mobile lines: {mobile:,}. " if "lines_out_at_peak" not in o else
                       f"Lines out at the peak, as the outage records them: {o['lines_out_at_peak']:,}, in {' and '.join(o['regions'])}. ")
                    + f"Services that stayed up on a second path: {', '.join(o['services_on_a_second_path']) or 'none'}."),
            },
        }

    def full_incident(inc: dict) -> dict:
        outage = d()["as_outages"].get(inc["outage_id"])
        linked = [c for c in changes() if c["id"] in inc["change_ids"]]
        return {
            **plain_incident(inc),
            "drafts_on_file": {"review_drafts": len(inc.get("review_drafts", []))},
            "bridge_note_lines": note_lines(inc),
            "outage": outage_view(outage) if outage else None,
            "tickets": [plain_ticket(t) for t in incident_tickets(inc)],
            "alarms": [alarm_view(a) for a in sorted(incident_alarms(inc), key=lambda a: (a["alarmRaisedTime"], a["id"]))],
            "changes_linked": {"count": len(linked), "items": linked,
                               "sentence": (f"Changes linked to {inc['id']}: {', '.join(c['id'] for c in linked)}." if linked
                                            else f"No change is linked to {inc['id']}.")},
            "timeline": timeline(inc),
            "restore_times_worked_out": restore_times(inc),
            "read_on": today(),
        }

    # ============================================================ operations: alarms
    @reg(app, "get", "/alarm-reference", "get_alarm_reference", "Get the alarm reference",
         "Read the operator's alarm reference, whole. For each specific problem an alarm can carry it gives: the layer it sits on "
         "(power, transmission, routing, service, or site for an alarm of the building and its cooling), the alarm type, its usual "
         "probable cause, the problems it usually follows, and the id and title of the runbook written for it (empty when none is). "
         "Use it to say what an alarm means and never guess. A specific problem that is not in the list is not held by the reference: "
         "say so. The reference does not say which alarm caused a fault.")
    def get_alarm_reference():
        items = list(d()["as_alarm_reference"].values())
        return listing(items, sentence=f"The alarm reference holds {len(items)} specific problems. A problem that is not listed here "
                                       "is not in the reference.")

    @reg(app, "get", "/resources/{resource_id}/alarms", "list_alarms_for_resource", "List the alarms on a piece of equipment and behind it",
         "Read the alarms raised in a window of time on one piece of equipment or one link, on the equipment at the ends of a link, "
         "on everything that loses its way to the core when it fails, and at its site. " + MARKING_NOTE + " This read leaves out the "
         "alarms marked elsewhere and gives only their count. Each alarm comes back as the network sent it (the standard's fields, "
         "with repeat_count, first_raised and last_raised: an alarm that fired again and again is one record), then "
         "added_by_the_operator (the name and role of what is alarmed, its sites and region, the minutes it stayed raised, whether "
         "the alarm reference holds its specific problem with the layer and the runbook, and whether it was raised while a change "
         "was being carried out on its own equipment, with the change's id), then marked_by_the_operator (the marking, a sentence, "
         "and minutes_from_anchor: the whole minutes from the anchor time to the time the alarm was raised, negative when the alarm "
         "came first). An alarm raised during planned work is labelled, never hidden. An alarm raised exactly on an edge of the "
         "window is inside. With no anchor time given, the anchor is the time the latest alarm on the equipment itself was raised. "
         "No alarm found answers with an empty list and a sentence. Equipment the inventory does not hold answers 404.")
    def list_alarms_for_resource(
            resource_id: str = res_p,
            around: str = Query("", description="The anchor time as YYYY-MM-DDTHH:MM, for example the time a ticket was created. "
                                                "A zone sent with it is not used. Leave empty to anchor on the latest alarm on the equipment itself."),
            minutes_before: int = Query(120, ge=0, le=10080, description="How many minutes before the anchor the window starts."),
            minutes_after: int = Query(120, ge=0, le=10080, description="How many minutes after the anchor the window ends.")):
        rid = resource_id.strip().upper()
        if rid not in resources():
            raise not_found("equipment or link", resource_id, "The inventory holds no equipment and no link with that id. Nothing was read.")
        anchor = around.strip()
        if anchor:
            try:
                anchor = datetime.fromisoformat(anchor).replace(tzinfo=None).isoformat(timespec="minutes")
            except ValueError:
                raise HTTPException(422, f"'{around}' is not a time. Write it as YYYY-MM-DDTHH:MM. Nothing was read.")
        else:
            own = sorted(a["alarmRaisedTime"] for a in d()["as_alarms"].values() if a["alarmedObject"]["id"] == rid)
            if not own:
                return listing([], resource_id=rid, alarms_elsewhere_in_the_window=CANNOT,
                               sentence=f"The assurance system holds no alarm on {rid}, and no anchor time was given, so there is no "
                                        "window to look in. Give an anchor time to see the alarms behind it and at its site.")
            anchor = own[-1]
        try:
            start, end = _shift(anchor, -minutes_before), _shift(anchor, minutes_after)
        except OverflowError:
            raise HTTPException(422, f"'{around}' is too near the first or the last day a date can have for a window around it. "
                                     "Nothing was read.")
        mark = marker([rid], False)
        rows = [marked(a, mark, anchor, [region_of(d(), rid)]) for a in alarms_between(start, end)]
        items = [a for a in rows if a["marked_by_the_operator"]["marking"] != "elsewhere"]
        note = (f"Alarms from {long_time(start)} to {long_time(end)} on {rid}, at its ends, behind it or at its site: {len(items)}. "
                f"Alarms elsewhere in the network in the same window, left out: {len(rows) - len(items)}.")
        if not items:
            note = (f"No alarm was raised from {long_time(start)} to {long_time(end)} on {rid}, at its ends, behind it or at its site. "
                    f"Alarms elsewhere in the network in the same window: {len(rows) - len(items)}.")
        return listing(items, resource_id=rid, window={"from": start, "to": end, "anchor_time": anchor},
                       alarms_elsewhere_in_the_window=len(rows) - len(items), sentence=note)

    @reg(app, "get", "/alarms/{alarm_id}", "get_alarm", "Get one alarm as the network sent it",
         "Read one alarm as the network sent it: the standard's fields (raised and cleared times, severity, alarm type, probable "
         "cause, specific problem, state, acknowledgement, the alarmed object and the services it names) with the details text, "
         "repeat_count, first_raised and last_raised. Nothing is added to it: no marking, no window, no reading of what it means. "
         "An alarm the system does not hold answers 404 with the id written out.")
    def get_alarm(alarm_id: str = Path(..., description="The alarm's id, for example ALM-5001.")):
        a = d()["as_alarms"].get(alarm_id.strip().upper())
        if a is None:
            raise not_found("alarm", alarm_id, "The assurance system holds no alarm with that id. Nothing was read.")
        return copy.deepcopy(a)

    def read_time(value: str, name: str) -> datetime:
        try:
            return datetime.fromisoformat(value.strip()).replace(second=0, microsecond=0)
        except ValueError:
            raise HTTPException(422, f"{name} '{value}' is not a time. Write it as YYYY-MM-DDTHH:MM. Nothing was read.")

    def when_or_422(value: str, name: str) -> str:
        return read_time(value, name).replace(tzinfo=None).isoformat(timespec="minutes")

    @reg(app, "get", "/alarms", "list_alarms_as_raised", "List the alarms raised on a piece of equipment, a link or a site",
         "Read the alarms raised on one piece of equipment, one link or one site, as the network sent them, oldest first: the "
         "standard's fields with the details text, repeat_count, first_raised and last_raised. Narrow them by a time from and a "
         "time to; an alarm raised exactly on either is inside. Nothing is added: no marking, no window around a ticket, no "
         "alarms behind the equipment or at its site unless the site itself is asked for, and no reading of what an alarm "
         "means. No alarm found answers with an empty list and a sentence.")
    def list_alarms_as_raised(
            object_id: str = Query(..., description="The id of the equipment, the link or the site, for example RES-2021 or SIT-104."),
            from_time: str = Query("", description="Only alarms raised at or after this time, as YYYY-MM-DDTHH:MM. "
                                                   "A zone sent with it is not used. Leave empty for no limit."),
            to_time: str = Query("", description="Only alarms raised at or before this time, as YYYY-MM-DDTHH:MM. "
                                                 "A zone sent with it is not used. Leave empty for no limit.")):
        oid = object_id.strip().upper()
        start = when_or_422(from_time, "from_time") if from_time.strip() else ""
        end = when_or_422(to_time, "to_time") if to_time.strip() else ""
        items = sorted((copy.deepcopy(a) for a in d()["as_alarms"].values() if a["alarmedObject"]["id"] == oid
                        and (not start or a["alarmRaisedTime"] >= start) and (not end or a["alarmRaisedTime"] <= end)),
                       key=lambda a: (a["alarmRaisedTime"], a["id"]))
        span = "".join(x for x in (f" from {long_time(start)}" if start else "", f" to {long_time(end)}" if end else ""))
        return listing(items, object_id=oid, sentence=f"Alarms raised on {oid}{span}: {len(items)}." if items else
                       f"The assurance system holds no alarm raised on {oid}{span}.")

    @reg(app, "get", "/equipment/{resource_id}/as-recorded", "get_equipment_as_recorded", "Get one piece of equipment or one link as the inventory records it",
         "Read one piece of equipment or one link as the inventory records it: its name, role, model, software version, site "
         "and region, and for a link the equipment at its two ends. Then the services whose recorded path holds it, each with "
         "its name, kind, customer, counts of home and mobile lines and its path as recorded. Nothing is worked out: not what "
         "loses its way to the core when it fails, not whether a service has a second path, not whether a service is affected. "
         "Equipment the inventory does not hold answers 404.")
    def get_equipment_as_recorded(resource_id: str = res_p):
        rid = resource_id.strip().upper()
        if rid not in resources():
            raise not_found("equipment or link", resource_id, "The inventory holds no equipment and no link with that id. Nothing was read.")
        on_path = [{"service_id": s["id"], "name": s["name"], "kind": s["kind"], "customer_id": s["customer_id"],
                    "customer_name": s["customer_name"], "home_lines": s["home_lines"], "mobile_lines": s["mobile_lines"],
                    "path": list(s["path"])} for s in services().values() if rid in s["path"]]
        return {**resource_view(d(), rid), "services_whose_path_holds_it": on_path,
                "sentence": (f"Services whose recorded path holds {rid}: {', '.join(s['service_id'] for s in on_path)}." if on_path
                             else f"No service's recorded path holds {rid}.")}

    @reg(app, "get", "/equipment/{resource_id}/changes", "list_changes_on_equipment", "List the change requests that name a piece of equipment or a link",
         "Read the change requests of the change system that name one piece of equipment or one link, each as it was recorded: "
         "its id, summary, status, the equipment it names, its planned start and end and its actual start and end, which are "
         "empty when the change has not been carried out. Nothing is worked out: they are not sorted into carried out or "
         "approved, and no hours are counted. A change was carried out only when it has an actual start. No change found "
         "answers with an empty list and a sentence. Equipment the inventory does not hold answers 404.")
    def list_changes_on_equipment(resource_id: str = res_p):
        rid = resource_id.strip().upper()
        if rid not in resources():
            raise not_found("equipment or link", resource_id, "The inventory holds no equipment and no link with that id. Nothing was read.")
        items = sorted((c for c in changes() if rid in c["resources"]), key=lambda c: c["id"])
        if not d().get("ch_requests"):
            return listing([], resource_id=rid, sentence="The change system holds no change request, so no change can be listed.")
        return listing(items, resource_id=rid, sentence=f"Change requests that name {rid}: {len(items)}." if items else
                       f"No change request names {rid}.")

    @reg(app, "get", "/time-between", "count_time_between", "Count the time between two times",
         "Count the whole minutes and the whole hours from one time to another, each rounded down, as the system counts them "
         "everywhere else. Negative when the second time is the earlier one. When both "
         "times carry a zone (Z or an offset), the zones are counted in, and each time comes back with its zone as an offset: from "
         "09:00Z to 10:00+05:00 on one day is 240 minutes back. When only one carries a zone, that zone is left out and both are "
         "read as the times they write. A time that cannot be read answers 422.")
    def count_time_between(
            from_time: str = Query(..., description="The first time, as YYYY-MM-DDTHH:MM."),
            to_time: str = Query(..., description="The second time, as YYYY-MM-DDTHH:MM.")):
        first, second = read_time(from_time, "from_time"), read_time(to_time, "to_time")
        if first.tzinfo is None or second.tzinfo is None:   # one zone alone cannot be compared with a time that has none
            first, second = first.replace(tzinfo=None), second.replace(tzinfo=None)
        start, end = first.isoformat(timespec="minutes"), second.isoformat(timespec="minutes")
        minutes, hours = minutes_between(start, end), hours_between(start, end)
        from_words, to_words = (long_time(t.isoformat()) + (f" {t.tzname()}" if t.tzinfo else "") for t in (first, second))
        return {"from_time": start, "to_time": end, "minutes": minutes, "whole_hours": hours,
                "sentence": f"From {from_words} to {to_words}: {minutes} minutes, {hours} whole hours."}

    # ============================================================ operations: trouble tickets
    @reg(app, "get", "/tickets", "list_trouble_tickets", "List the trouble tickets",
         "List trouble tickets, each as a whole record: id, name, description, status (acknowledged, pending, held and inProgress "
         "are open; resolved, closed, cancelled and rejected are not), severity, priority, the time it was created and resolved, the "
         "service or equipment it names, who reported it, its notes with the author's role and time, the history of its status, the "
         "site the ticket names where it names one, and for a closed ticket the recorded cause and fix. It can be narrowed by "
         "status, by open tickets only, by a piece of equipment or a service the ticket names, and by words: a ticket matches when "
         "its name or description holds any one of the words, never only when it holds all. With nothing given every ticket is "
         "listed. The list does not hold the alarms, the changes or what depends on the equipment: the read of one ticket gives "
         "those. Nothing found answers with an empty list and a sentence.")
    def list_trouble_tickets(
            status: str = Query("", description="Only tickets with this status, for example inProgress. Leave empty for any."),
            open_only: bool = Query(False, description="true for open tickets only."),
            entity_id: str = Query("", description="Only tickets that name this piece of equipment or service, for example RES-2021 or SVC-3008."),
            text: str = Query("", description="Words to look for in the name and description. Leave empty for every ticket.")):
        want, entity, words = _letters(status), entity_id.strip().upper(), _words(text)
        items = []
        for t in d()["as_tickets"].values():
            if want and _letters(t["status"]) != want:
                continue
            if open_only and not _is_open(t):
                continue
            if entity and not any(e["id"] == entity for e in t["relatedEntity"]):
                continue
            if words and not (set(words) & set(_words(t["name"] + " " + t["description"] + " " + t["id"]))):
                continue
            items.append({**plain_ticket(t), "is_open": _is_open(t)})
        asked = ", ".join(x for x in (f"status {_status_words(status)}" if status else "", "open only" if open_only else "",
                                      f"naming {entity}" if entity else "", f"words '{text}'" if words else "") if x) or "every ticket"
        return listing(items, sentence=f"Tickets found for {asked}: {len(items)}." if items else
                       f"The assurance system holds no ticket for {asked}.")

    @reg(app, "get", "/tickets/{ticket_id}", "get_trouble_ticket", "Get one trouble ticket with its whole case",
         "Read one trouble ticket with everything needed to prepare it for the engineer, in one call. It gives: the ticket as "
         "recorded; resources_named (each piece of equipment the ticket names, with depends_on_it_worked_out: the services that rest "
         "on it, whether each has a second path, the business customers by id and name, and the counts of home and mobile lines); "
         "services_named (each service the ticket names, with its path). anchor_worked_out says what the alarms are marked against: "
         "the equipment the ticket names, or for a ticket that names only a service, every piece of equipment and link on that "
         "service's path. window is from 120 minutes before the ticket was created to 60 minutes after; an alarm raised exactly on "
         "an edge is inside. alarms_in_window holds every alarm of the whole network raised in the window, so an alarm in another "
         "region is there to be left out. " + MARKING_NOTE + " Each alarm carries what the network sent, then added_by_the_operator "
         "(sites, region, whether the alarm reference holds it, and whether it was raised during planned work on its own equipment, "
         "with the change's id), then marked_by_the_operator (the marking, minutes_from_anchor counted from the time the ticket was "
         "created, negative when the alarm came first, and minutes_after_first_alarm). An alarm that fired again and again is one "
         "record with repeat_count. alarm_figures_worked_out counts the alarms by marking and names the first alarm on the ticket's "
         "equipment. site_check_worked_out compares the site the ticket names with the sites of the alarms and says whether the two "
         "records agree; when they do not it shows both and chooses neither. changes_carried_out_in_the_seven_days_before lists the "
         "changes on the same equipment that have an actual start and ran within the seven days before the ticket was created (a "
         "change that ended exactly seven days before is inside), each with hours_before_first_alarm, the whole hours from the end "
         "of the change to the first alarm, rounded down, or null with a sentence when the change had not ended at that time. "
         "changes_approved_and_not_carried_out lists apart the changes that are "
         "approved and have no actual start: an approved change is not a change that happened. services_depending_worked_out gives, "
         "for each service that rests on the ticket's equipment, the ids of the alarms, outages and open tickets that name it, the "
         "planned work on its equipment in the window, and standing_worked_out, one of: affected (it has an alarm, an outage or an "
         "open ticket of its own), checked, nothing found (it is watched and nothing names it), changed in the window for another "
         "reason (its equipment was under planned work), not checked (a block of home lines, for which the operator has no test). "
         "Being behind the faulty equipment is 'depends on it' and never by itself 'affected'. other_open_tickets lists the open "
         "tickets on the same equipment or services. similar_past_tickets gives at most five closed tickets matched by the system on "
         "the same equipment model and the same probable cause, each with its recorded cause and fix: that is the past ticket's "
         "cause, not this one's. Saved drafts are not part of the ticket: drafts_on_file only counts them. The system never says "
         "which alarm or change caused the fault. A ticket the system does not hold answers 404 with the id written out.")
    def get_trouble_ticket(ticket_id: str = ticket_p):
        return full_ticket(ticket_or_404(ticket_id))

    @reg(app, "get", "/tickets/{ticket_id}/as-recorded", "get_trouble_ticket_as_recorded", "Get one trouble ticket as it was recorded",
         "Read one trouble ticket as it was recorded and nothing more: id, name, description, status, severity, priority, the "
         "times it was created and resolved, the equipment or service it names, who reported it, its notes each with an id such "
         "as TT-6012 note 2, the author's role and the time, the history of its status, the site it names where it names one, and "
         "for a closed ticket the recorded cause and fix where one was entered. Nothing is worked out: no window of alarms, no "
         "marking, no services depending, no matched past tickets. Saved drafts are not part of it. A ticket the system does not "
         "hold answers 404 with the id written out.")
    def get_trouble_ticket_as_recorded(ticket_id: str = ticket_p):
        return plain_ticket(ticket_or_404(ticket_id))

    @reg(app, "get", "/tickets/{ticket_id}/enrichments", "list_ticket_enrichments", "List the enrichment drafts saved on a ticket",
         "Read every enrichment draft saved on one trouble ticket, each with its version number, who wrote it and when, the summary, "
         "the findings, the four groups of what depends on the equipment and the proposal. A draft is somebody's proposal, not a "
         "fact of the ticket. No draft saved answers with an empty list and a sentence. A ticket the system does not hold answers 404.")
    def list_ticket_enrichments(ticket_id: str = ticket_p):
        t = ticket_or_404(ticket_id)
        drafts = t.get("enrichment_drafts", [])
        return listing(copy.deepcopy(drafts), ticket_id=t["id"],
                       sentence=f"Enrichment drafts saved on {t['id']}: {len(drafts)}." if drafts else f"No enrichment draft is saved on {t['id']}.")

    @reg(app, "post", "/tickets/{ticket_id}/enrichments", "save_ticket_enrichment", "Save an enrichment of a trouble ticket (draft)",
         "Save the enrichment prepared for the engineer who owns a ticket: the summary, the findings (each with what was found, what "
         "the record shows, the id of the source and one of the seven marks), the four groups of what depends on the equipment as "
         "lists of service or customer ids, and the proposal: the engineer's next step, filled from the read of the ticket. Two "
         "parts are optional and are stored only when given: points, each with its kind (worth a look, contradicts or not done), "
         "what it says, the ids of its records and the words of its records; and notes for the engineer. This is a draft: stored with who wrote it, a time and a "
         "version number, earlier versions kept. It changes nothing else: not the ticket's status, not its notes. It names no cause "
         "as decided and closes nothing. A mark or a proposal may be written in plain words as in a reply; a leading 'Proposal:' is "
         "accepted. Refused with 422, with nothing saved, when a mark is not one of the fixed choices, when the proposal is not one the "
         "read of the ticket supports (the refusal lists those it supports), when an id in "
         "the four groups is not a service or business customer the read of the ticket returned, or when one id is in two groups. "
         "A ticket the system does not hold answers 404 and saves nothing.")
    def save_ticket_enrichment(body: TicketEnrichment, ticket_id: str = ticket_p):
        t = ticket_or_404(ticket_id)
        view = full_ticket(t)
        known = set()
        for s in view["services_depending_worked_out"]["items"]:
            known.add(s["service_id"])
            if s["customer_id"]:
                known.add(s["customer_id"])
        groups = {"affected": body.affected, "checked_nothing_found": body.checked_nothing_found,
                  "changed_for_another_reason": body.changed_for_another_reason, "not_checked": body.not_checked}
        groups = {name: [x.strip().upper() for x in ids if x.strip()] for name, ids in groups.items()}
        sent = [x for ids in groups.values() for x in ids]
        unknown = sorted({x for x in sent if x not in known})
        if unknown:
            raise HTTPException(422, f"Not a service or business customer the read of {t['id']} returned: {', '.join(unknown)}. The ids it "
                                     f"returned are: {', '.join(sorted(known)) or 'none'}. Nothing was saved.")
        twice = sorted({x for x in sent if sent.count(x) > 1})
        if twice:
            raise HTTPException(422, f"Each id goes in one group only. In more than one group: {', '.join(twice)}. Nothing was saved.")
        offered = ticket_proposals(view)
        sent_proposal = _letters(body.proposal)
        proposal = next((x for x in offered if _letters(x) in (sent_proposal, sent_proposal.removeprefix("proposal"))), None)
        if proposal is None:
            raise HTTPException(422, f"The proposal is not one the read of {t['id']} supports. It supports: "
                                     f"{'; '.join(offered)}. Nothing was saved.")
        payload = {"ticket_id": t["id"], "summary": body.summary, "findings": [f.model_dump() for f in body.findings],
                   **groups, "proposal": proposal}
        if body.points is not None:
            payload["points"] = [p.model_dump() for p in body.points]
        if body.notes is not None:
            payload["notes"] = body.notes
        v = st.add_draft(t, "enrichment_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "ticket_id": t["id"], "draft": v,
                "message": f"Version {v['version']} of the enrichment of {t['id']} was saved as a draft. The ticket itself is unchanged."}

    @reg(app, "post", "/tickets/{ticket_id}/notes", "add_trouble_ticket_note", "Add a note to a trouble ticket (change)",
         "Add a note to a trouble ticket. This is a change for a named person: added_by is required. Give the note one of two "
         "ways, never both: its text, or draft_version, the version of an enrichment saved on this ticket. With a version the "
         "system writes the note itself: a line that says which version of whose draft it is and who accepted it, then that "
         "version's summary as it was saved, word for word. The note becomes part of the ticket and is read by everyone after. "
         "The operator has no clock, so the note carries the operator date and no time of day. Refused with 422, with nothing "
         "changed, when neither or both are given. Refused with 409, with nothing changed, when the ticket is closed, cancelled "
         "or rejected, or when no enrichment with that version is saved on the ticket. A ticket the system does not hold "
         "answers 404. It changes no status and decides nothing.")
    def add_trouble_ticket_note(body: TicketNote, ticket_id: str = ticket_p):
        t = ticket_or_404(ticket_id)
        text = (body.text or "").strip()
        if bool(text) == (body.draft_version is not None):
            raise HTTPException(422, f"Give the text of the note or the version of an enrichment saved on {t['id']}, one of the two "
                                     "and not both. Nothing was changed.")
        if t["status"] in ("closed", "cancelled", "rejected"):
            raise conflict(f"{t['id']} is {t['status']}. A note is added only to a ticket that is not closed, cancelled or rejected. "
                           "Nothing was changed.")
        if body.draft_version is not None:
            draft = next((v for v in t.get("enrichment_drafts", []) if v["version"] == body.draft_version), None)
            if draft is None:
                raise conflict(f"{t['id']} has no saved enrichment with version {body.draft_version}. Nothing was changed.")
            text = (f"Version {draft['version']} of the enrichment of {t['id']}, drafted by {draft['drafted_by']}, accepted by "
                    f"{body.added_by}.\n{draft['summary']}")
        with st.lock:
            note = {"id": f"{t['id']} note {len(t['note']) + 1}", "author": body.author_role or "not stated", "added_by": body.added_by,
                    "date": today(), "text": text if body.draft_version is not None else body.text}
            t["note"].append(note)
            st.save()
        written = f": version {body.draft_version} of the enrichment, word for word" if body.draft_version is not None else ""
        return {"applied": True, "kind": "change", "ticket_id": t["id"], "note": note,
                "message": f"A note was added to {t['id']} by {body.added_by}{written}."}

    @reg(app, "post", "/tickets/{ticket_id}/status", "update_trouble_ticket_status", "Change the status of a trouble ticket (change)",
         "Change the status of a trouble ticket. This is a change for a named person: changed_by and a reason are required. The "
         "moves the operator allows: from acknowledged to inProgress, pending, held, cancelled or rejected; from pending to "
         "inProgress, held or cancelled; from held to inProgress, pending or cancelled; from inProgress to pending, held, resolved "
         "or cancelled; from resolved to closed or back to inProgress. A closed, cancelled or rejected ticket does not move. "
         "Refused with 409, with nothing changed, for any other move and for a move to the status the ticket already has. Setting "
         "resolved records the operator date as the resolution date. A ticket the system does not hold answers 404.")
    def update_trouble_ticket_status(body: TicketStatus, ticket_id: str = ticket_p):
        t = ticket_or_404(ticket_id)
        allowed = ALLOWED_MOVES.get(t["status"], ())
        if body.status == t["status"]:
            raise conflict(f"{t['id']} already has the status {_status_words(t['status'])}. Nothing was changed.")
        if body.status not in allowed:
            raise conflict(f"{t['id']} has the status {_status_words(t['status'])} and cannot move to {_status_words(body.status)}. "
                           f"From {_status_words(t['status'])} it may move to: "
                           f"{', '.join(_status_words(x) for x in allowed) or 'no other status'}. Nothing was changed.")
        with st.lock:
            before = t["status"]
            t["status"] = body.status
            t["statusChangeHistory"].append({"status": body.status, "changeDate": today(), "changeReason": body.reason,
                                             "changed_by": body.changed_by})
            if body.status == "resolved":
                t["resolutionDate"] = today()
            if body.status == "inProgress":
                t["resolutionDate"] = None
            st.save()
        return {"applied": True, "kind": "change", "ticket_id": t["id"], "status_before": before, "status": t["status"],
                "message": f"{t['id']} moved from {_status_words(before)} to {_status_words(t['status'])}, by {body.changed_by}."}

    # ============================================================ operations: outages
    @reg(app, "get", "/outages", "list_outages", "List the outages",
         "List the outages, each whole: id, a description, start and end (end is empty while it lasts), the equipment and links, the "
         "services that lost service, the services that stayed up on a second path, whether it was planned and then under which "
         "change, the minutes it lasted as the system counts them (empty while it lasts: the length cannot be told), and the "
         "incident it was run as, where there was one. added_by_the_operator names the equipment and the services and counts the "
         "business customers and the home and mobile lines that lost service. It can be narrowed to planned or unplanned outages "
         "and to one piece of equipment or one service. Nothing found answers with an empty list and a sentence.")
    def list_outages(
            planned: str = Query("", description="yes for planned outages only, no for unplanned only. Leave empty for both."),
            entity_id: str = Query("", description="Only outages on this piece of equipment, or that name this service, for example RES-2108.")):
        want, entity = _letters(planned), entity_id.strip().upper()
        if want not in ("", "yes", "no", "true", "false"):
            raise HTTPException(422, f"planned is yes, no or empty. '{planned}' is none of these. Nothing was read.")
        items = []
        for o in d()["as_outages"].values():
            if want and o["planned"] != (want in ("yes", "true")):
                continue
            if entity and entity not in o["resources"] + o["services_affected"] + o["services_on_a_second_path"]:
                continue
            items.append(outage_view(o))
        asked = ", ".join(x for x in (("planned" if want in ("yes", "true") else "unplanned") if want else "",
                                      f"naming {entity}" if entity else "") if x) or "every outage"
        return listing(items, sentence=f"Outages found for {asked}: {len(items)}." if items else f"The assurance system holds no outage for {asked}.")

    @reg(app, "get", "/outages/{outage_id}", "get_outage", "Get one outage",
         "Read one outage, whole: start and end, the minutes it lasted as the system counts them, the equipment and links, the "
         "services that lost service and those that stayed up on a second path, whether it was planned and under which change, and "
         "the incident it was run as. added_by_the_operator names the equipment and services and counts the business customers and "
         "the home and mobile lines that lost service. An outage that has not ended has no end and no minutes: its length cannot be "
         "told. An outage the system does not hold answers 404 with the id written out.")
    def get_outage(outage_id: str = outage_p):
        return outage_view(outage_or_404(outage_id))

    # ============================================================ operations: incidents
    @reg(app, "get", "/incidents", "list_incidents", "List the incidents",
         "List the incidents, each as recorded: id, name, status, the times it was opened and closed, the restore time the duty "
         "manager entered, the ids of its outage, tickets, alarms and changes, and the bridge notes as one text. The list does not "
         "hold the timeline or the waits: the read of one incident gives the timeline. Nothing found answers with an empty list and "
         "a sentence.")
    def list_incidents(status: str = Query("", description="Only incidents with this status, for example closed. Leave empty for all.")):
        want = _letters(status)
        items = [plain_incident(i) for i in d()["as_incidents"].values() if not want or _letters(i["status"]) == want]
        return listing(items, sentence=f"Incidents found: {len(items)}." if items else
                       f"The assurance system holds no incident with the status {_status_words(status)}.")

    @reg(app, "get", "/incidents/{incident_id}", "get_incident", "Get one incident with its timeline",
         "Read one incident with everything a review needs, in one call: the incident as recorded; the bridge notes as one text, the "
         "notes people typed during the incident call, each line starting with a time and a role; bridge_note_lines, the same notes "
         "line by line, each with an id such as INC-8001 note 4; the outage with its minutes and the business customers and lines "
         "that lost service, counted by the system; the tickets whole, with their notes and status history; the alarms, each with "
         "what the operator added; the changes linked to it; and timeline, which the system has put in order from three kinds of "
         "record: the times alarms were raised and cleared, the status changes of the tickets, and the bridge note lines. Each "
         "timeline entry has its time, its kind, its source id and its words. The system orders and does not interpret: it does not "
         "say what an entry means, which entry is the cause, or whether a note is right. restore_times_worked_out compares the "
         "restore time entered on the incident record with the end of the outage record and, when they differ, gives both with the "
         "minutes between them and chooses neither. Saved reviews are not part of the incident: drafts_on_file only counts them. "
         "An incident the system does not hold answers 404 with the id written out.")
    def get_incident(incident_id: str = incident_p):
        return full_incident(incident_or_404(incident_id))

    @reg(app, "get", "/incidents/{incident_id}/as-recorded", "get_incident_as_recorded", "Get one incident as it was recorded",
         "Read one incident as it was recorded: id, name, status, the times it was opened and closed, the restore time the duty "
         "manager entered (empty when none was entered) and who entered it, the ids of its outage, tickets, alarms and changes, "
         "and the bridge notes, the notes people typed during the incident call, as one text and line by line in bridge_note_lines, "
         "each line with an id such as INC-8001 note 4, its time, the role of who typed it and its words. Nothing is worked out: "
         "the records are not put in order, the restore times are not compared, no wait is measured and no gap is marked. The "
         "tickets, alarms and outage are not part of it: read each by its id. Saved reviews are not part of it. An incident the "
         "system does not hold answers 404 with the id written out.")
    def get_incident_as_recorded(incident_id: str = incident_p):
        inc = incident_or_404(incident_id)
        return {**plain_incident(inc), "bridge_note_lines": note_lines(inc), "read_on": today()}

    @reg(app, "get", "/incidents/{incident_id}/gaps", "get_incident_gaps", "Get the waits between the steps of an incident",
         "Read the minutes between the steps the review format names, worked out by the system. steps gives each step with its "
         "recorded time and source: first alarm (the earliest alarm linked to the incident), detection (the first ticket created), "
         "first action (the first time a ticket of the incident was set to inProgress; it is taken from the status history and not "
         "from the bridge notes, which the system does not interpret), restore (the restore time on the incident record and the end "
         "of the outage record), close (the time the incident was closed). waits gives four waits, each with its minutes and its two "
         "sources: first alarm to detection, detection to first action, first action to restore, restore to close. The first two "
         "are measured against the review format's limit of 30 minutes: longer than 30 is a gap, exactly 30 is not. The last two are "
         "reported and not measured against a limit. A step with no recorded time gives 'cannot be told', never zero. When two "
         "records give different restore times, the waits that touch the restore give the minutes by each record and choose "
         "neither. The system gives no reason for a gap. An incident the system does not hold answers 404.")
    def get_incident_gaps(incident_id: str = incident_p):
        return gaps_of(incident_or_404(incident_id))

    @reg(app, "get", "/review-format", "get_review_format", "Get the format of a post-incident review",
         "Read the operator's format for a post-incident review as seven numbered sections, RV-1 to RV-7, each with its title and "
         "what it must hold: RV-1 Summary, RV-2 Timeline, RV-3 What was affected, RV-4 Cause as the records show it, RV-5 Decisions "
         "taken, RV-6 Gaps, RV-7 Actions proposed. It also gives the three sentences section RV-4 may open with, and the limit in "
         "minutes that makes a wait a gap. The format does not say what a particular incident's cause was.")
    def get_review_format():
        items = list(d()["as_review_format"].values())
        return listing(items, cause_openings=list(CAUSE_OPENINGS), gap_limit_minutes=REVIEW_GAP_LIMIT_MINUTES,
                       sentence=f"The review format has {len(items)} sections. A wait longer than {REVIEW_GAP_LIMIT_MINUTES} minutes "
                                f"is a gap. Exactly {REVIEW_GAP_LIMIT_MINUTES} minutes is not.")

    @reg(app, "get", "/incidents/{incident_id}/reviews", "list_incident_reviews", "List the review drafts saved on an incident",
         "Read every post-incident review saved as a draft on one incident, each with its version number, who wrote it and when, "
         "the table rows, the seven sections, the cause statement and the proposal. A draft is somebody's proposal, not a fact of "
         "the incident. No draft saved answers with an empty list and a sentence. An incident the system does not hold answers 404.")
    def list_incident_reviews(incident_id: str = incident_p):
        inc = incident_or_404(incident_id)
        drafts = inc.get("review_drafts", [])
        return listing(copy.deepcopy(drafts), incident_id=inc["id"],
                       sentence=f"Review drafts saved on {inc['id']}: {len(drafts)}." if drafts else f"No review draft is saved on {inc['id']}.")

    @reg(app, "post", "/incidents/{incident_id}/reviews", "save_incident_review", "Save a post-incident review (draft)",
         "Save the post-incident review prepared for the incident manager: the table rows (each with a time, what happened, the id "
         "of the source and one of the four marks: recorded, gap, disagree, not stated), the seven sections RV-1 to RV-7 as text, "
         "the cause statement, which is exactly one of the three sentences of the review format, and one of the two proposals. Two "
         "parts are optional and are stored only when given: findings, each with its part of the review (cause, decision, gap, "
         "reason or ruled out), a mark, what it says and the words of its records; and notes for the incident manager. This "
         "is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It changes nothing else: not the "
         "incident, not a ticket. It sends the review to nobody. A choice may be written in plain words as in a reply; a closing "
         "full stop or colon and a leading 'Proposal:' make no difference. Refused with 422, with nothing saved, when a mark, a part, the "
         "cause statement or the proposal is not one of the fixed choices, or when section RV-1 or RV-4 is empty. An incident the "
         "system does not hold answers 404 and saves nothing.")
    def save_incident_review(body: IncidentReview, incident_id: str = incident_p):
        inc = incident_or_404(incident_id)
        optional = {name for name in ("findings", "notes") if getattr(body, name) is None}
        payload = {"incident_id": inc["id"], **body.model_dump(exclude={"drafted_by"} | optional)}
        v = st.add_draft(inc, "review_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "incident_id": inc["id"], "draft": v,
                "message": f"Version {v['version']} of the review of {inc['id']} was saved as a draft. The incident itself is unchanged."}

    # The security alerts are a part of this system kept in a file of its own.
    assurance_security.register(app, ctx)
    # The service tests, the diagnosis procedure and the two requests that wait are a part kept in a file of its own.
    assurance_tests.register(app, ctx)

    return app
