"""Outage: outages with their calls, the control system's device events, the crews sent, the estimates, the notices and the
restoration steps; the notice rules and templates; the post-outage review format. Part 2 (switching plans and the
switching rules) is added by outage_switching.register."""

from __future__ import annotations

import re
import string
from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..seed_common import clock, days_between, is_working_day, long_date, long_time, minutes_between, working_days_after
from ..seed_network import (customers_behind, downstream, lowest_common_device, transformers_behind, upstream_path,
                            usage_points_behind)
from ..store import now_iso
from . import decisions
from . import outage_switching
from . import outage_reliability

KEY = "outage"
TITLE = "Outage"
LINE = ("Outages with their calls, the control system's device events, the crews sent, the estimates of restoration, the "
        "notices and the restoration steps; the notice rules NR-1 to NR-6 and templates; the post-outage review format; "
        "switching plans and the switching rules.")

DRAFT_SETS = ("triage_drafts", "notice_drafts", "review_drafts")
DRAFTED_BY = Field("agent", description="Who wrote the draft. Free text.")
NOTICE_TERM_DAYS = 4
LIFE_SUPPORT_MINUTES = 30
UPDATE_MINUTES = 60
LOOK_BACK_MINUTES = 60
EARLIER_DAYS = 90
ESTIMATE_DAYS = 14
CONTROL_ROOM = ("control room engineer",)
WRITTEN_RULES = {"NR-1": ("TPL-U3", "letter"), "NR-3": ("TPL-U1", "each customer's chosen channel"),
                 "NR-4": ("TPL-U2", "each customer's chosen channel")}
# Who a written notice is for is read by two fixed forms and never guessed: the group as the notice case words it, or one usage
# point id with nothing beside it but its own premises and these words.
AREA = "the area"
WORDS_OF_ONE_CUSTOMER = {"THE", "CUSTOMER", "AT", "OF", "WHO", "ASKED", "LIFE", "SUPPORT", "PRIORITY"}

TRIAGE_MARK = Literal["related", "worth a look", "checked", "nothing found", "disagree", "not checked"]
TRIAGE_PROPOSAL = Literal["for the control room, one likely device", "for the control room, more than one device",
                          "for the control room, a single premises"]
NOTICE_MARK = Literal["due now", "inside the term", "term missed", "no notice needed", "not stated"]
NOTICE_PROPOSAL = Literal["for the duty manager to approve and send", "for the duty manager, a notice term is missed",
                          "for the duty manager, no area notice is needed"]
NOTICE_RULE = Literal["NR-1", "NR-2", "NR-3", "NR-4", "NR-5", "NR-6"]
TEMPLATE = Literal["TPL-U1", "TPL-U2", "TPL-U3", "TPL-U4"]
REVIEW_MARK = Literal["recorded", "gap", "disagree"]
REVIEW_PROPOSAL = Literal["for the network operations manager, ready for the review meeting",
                          "for the network operations manager, the records name no cause"]

WORDS_NOTE = ("The words follow the common information model of IEC 61968 and 61970: outage, usage point, end device event, "
              "switching plan, crew. The utility is not an implementation of that standard. The network model holds only each "
              "device's normal state; a device opened or closed during an outage is a record of this system (a device event or "
              "a restoration step), never a change to the network.")


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split() if w]


def shift(iso: str, minutes: int) -> str:
    return (datetime.fromisoformat(iso) + timedelta(minutes=minutes)).isoformat(timespec="minutes")


def last_day_to_send(start: str, n: int = NOTICE_TERM_DAYS) -> str:
    """The latest working day that leaves n working days after it, up to and including the day the work starts."""
    day = date.fromisoformat(start[:10]) - timedelta(days=1)
    while not (is_working_day(day) and working_days_after(day.isoformat(), start) >= n):
        day -= timedelta(days=1)
    return day.isoformat()


def read_time(text: str, what: str) -> str:
    """A time a caller gave, as YYYY-MM-DDTHH:MM, or a refusal with 422. `what` names it, for example: The time of the call."""
    found = text.strip()
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", found):
            raise ValueError
        return datetime.fromisoformat(found).isoformat(timespec="minutes")
    except ValueError:
        raise decisions.refused(422, f"{what} is a time of the calendar in the form YYYY-MM-DDTHH:MM, with no seconds and no "
                                     "zone.") from None


def from_start(minutes: int) -> str:
    return f"{_minutes(minutes)} after the start" if minutes >= 0 else f"{_minutes(-minutes)} before the start"


def was_answered(call: dict) -> bool:
    """A call counts as made unless it is recorded as not answered."""
    return call.get("answered") != "no"


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _plural(n: int, word: str) -> str:
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def _minutes(n: int) -> str:
    return f"{n} minute{'' if n == 1 else 's'}"


def moved_words(moved: int) -> str:
    """How far an estimate stands from the one before it."""
    return f"{_minutes(abs(moved))} {'later' if moved > 0 else 'earlier'}" if moved else "the same as the one before"


# ------------------------------------------------------------------ request bodies
class TriageRow(ForgivingModel):
    finding: str = Field(..., min_length=1, description="What the row is about, in a few words, for example: the device every call "
                         "is fed through; the lockout of REC-1211; life-support customer UP-4105.")
    what_the_record_shows: str = Field(..., min_length=1, description="What the records show, in one line, with the figures and "
                                       "times as the system gave them. Where nothing was found, say so in plain words, for example: "
                                       "no device event on TX-651 or its path.")
    source: str = Field("-", description="The id of the record the fact comes from: a call, a device event, a meter event, a meter, "
                        "a usage point, a device or another outage. A hyphen when there is no record to name.")
    mark: TRIAGE_MARK = Field(..., description="related: the record bears on the likely device. worth a look: an earlier outage or a "
                              "fact the control room may want to read. checked: the system looked and the row says what it found. "
                              "nothing found: the system looked and found nothing. disagree: two records say different things, "
                              "for example a call and a meter. not checked: the records do not let it be looked at.")


class OutageTriage(ForgivingModel):
    rows: list[TriageRow] = Field(..., min_length=1, description="One row for each finding, in the order of the reply's table.")
    likely_devices: list[str] = Field(default_factory=list, description="The device or devices the triage names as likely, by id, "
                                      "for example REC-1211. Leave empty for a single premises or when no device can be named.")
    proposal: TRIAGE_PROPOSAL = Field(..., description="for the control room, one likely device: every group of calls is fed through "
                                      "one device. for the control room, more than one device: the calls fall in groups with no "
                                      "device in common. for the control room, a single premises: the calls come from one premises "
                                      "and no device event bears on them. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = DRAFTED_BY

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, TRIAGE_PROPOSAL.__args__)


class NoticeRow(ForgivingModel):
    who_is_told: str = Field(..., min_length=1, description="Who is told, as the read of the notice case gave it: one usage point with "
                             "its id and premises, for example UP-4105 31 Kiln Street, or the group in the words of the read, for "
                             "example the 410 other customers behind REC-1211. One row holds one party: never two ids, and never a "
                             "group with an id beside it.")
    how: str = Field("-", description="How they are told, as the read gave it: phone call, written notice, each customer's chosen "
                     "channel, a call from the customer care team. A hyphen when it cannot be named.")
    rule_id: NOTICE_RULE = Field(..., description="The notice rule the row is for: one of NR-1 to NR-6.")
    last_time_to_send: str = Field("-", description="The last day or time to send as the system gave it, for example 27 Nov 2026 or "
                                   "30 Nov 2026 at 07:22, or now. A hyphen when there is none.")
    mark: NOTICE_MARK = Field(..., description="The standing the system gave for this row. due now: an unplanned outage notice or "
                              "call is owed now. inside the term: a planned notice whose last day has not passed. term missed: a "
                              "planned notice whose last day has passed. no notice needed: the rules ask for no notice to this "
                              "party. not stated: the records do not let it be told.")
    template_id: TEMPLATE | None = Field(None, description="The notice template used. Leave empty when no notice is written.")
    notice_text: str = Field("", description="The whole text of the notice or the call as it would go. Required when the mark is due "
                             "now, inside the term or term missed (a notice is drafted also when the term is missed). Leave empty "
                             "when the mark is no notice needed or not stated.")


class OutageNotices(ForgivingModel):
    rows: list[NoticeRow] = Field(..., min_length=1, description="One row for each party the read of the notice case lists.")
    proposal: NOTICE_PROPOSAL = Field(..., description="for the duty manager to approve and send: notices are due and no term is "
                                      "missed. for the duty manager, a notice term is missed: at least one row is term missed. for the "
                                      "duty manager, no area notice is needed: the fault is at one premises. Send the words without "
                                      "the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = DRAFTED_BY

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, NOTICE_PROPOSAL.__args__)


class SendNotices(decisions.ChangeRequest):
    sent_by: str = Field(..., min_length=1, description="The name of the duty manager who approved and sent the notices. Required. "
                         "Never an agent.")
    draft_version: int | None = Field(None, ge=1, description="The version of the saved set of notices to send, as the save returned "
                                      "it. Leave empty to send the latest saved version.")


TIME_WORDS = "in the form YYYY-MM-DDTHH:MM, with no zone, for example 2026-11-30T09:40"
NOTE = Field("", description="A remark to keep with the record. May be left empty.")


class RestorationStep(decisions.ChangeRequest):
    at: str = Field(..., description=f"When the step was done, {TIME_WORDS}. Not before the start of the outage or its last step, and "
                                     "not after the utility date.")
    action: str = Field(..., description="What was done, in one line, for example: REC-1299 closed by the control room.")
    customers_restored: int = Field(..., ge=0, description="The customers back on supply by this step alone, not the sum so far. 0 for "
                                    "a step that brings nobody back, such as a fuse opened to cut off a fault.")
    device_id: str | None = Field(None, description="The device opened or closed: one on the path of the outage's device or below it, "
                                  "or the outage's main for water. Leave empty when there is none to name.")
    recorded_by: str = decisions.staff_field("the control room engineer who records the step", "outage")
    note: str = NOTE

    @field_validator("customers_restored", mode="before")
    @classmethod
    def _a_number_not_a_yes(cls, value):
        if isinstance(value, bool):
            raise ValueError("a number of customers is needed")
        return value


class NoticeCall(decisions.ChangeRequest):
    usage_point_id: str = Field(..., description="The usage point called, for example UP-4199: one behind the outage that is registered "
                                                 "for life support, or, for water, a priority customer off supply.")
    called_at: str = Field(..., description=f"When the call was made, {TIME_WORDS}. For an unplanned outage not before its start; for a "
                                            "planned outage a time on the utility date.")
    called_by: str = decisions.staff_field("the control room engineer who made the call", "outage")
    answered: Literal["yes", "no"] = Field(..., description="yes when the customer was spoken to, no when nobody answered. A call "
                                           "nobody answered is recorded and does not meet NR-2 or NR-5.")
    draft_version: int | None = Field(None, ge=1, description="The version of the saved set of notices that holds the text of the call. "
                                      "May be left empty.")
    note: str = NOTE

    @field_validator("answered", mode="before")
    @classmethod
    def _yes_or_no(cls, value):
        return ("yes" if value else "no") if isinstance(value, bool) else value


class NewEstimate(decisions.ChangeRequest):
    estimated_restoration: str = Field(..., description=f"When supply is expected back, {TIME_WORDS}. Not before given_at, and at most "
                                                        f"{ESTIMATE_DAYS} days after it.")
    given_at: str = Field(..., description=f"When the estimate is given, {TIME_WORDS}. Not before the start of the outage, its last "
                                           "estimate or its last restoration step, and not after the utility date.")
    given_by: str = decisions.staff_field("the control room engineer who gives the estimate", "outage")
    next_update_at: str | None = Field(None, description=f"When customers are told more, {TIME_WORDS}. Not before given_at, and at most "
                                                         f"{ESTIMATE_DAYS} days after it. Left empty, the time on the outage stays.")
    note: str = NOTE


class ReviewRow(ForgivingModel):
    time: str = Field("-", description="The time of the event as the read wrote it, for example 27 Nov 2026 at 16:20. A hyphen when "
                      "the row has no time, for example a gap that is a missing record.")
    what_happened: str = Field(..., min_length=1, description="What happened, in one line, with the figures as the system gave them.")
    source: str = Field("-", description="The id of the record: a call, a device event, a crew, the outage's notices or estimates. "
                        "A hyphen when there is no record to name.")
    mark: REVIEW_MARK = Field(..., description="recorded: the event is in the records and no rule turns on it. gap: the system names "
                              "a gap against a rule or the format here. disagree: two records give different accounts.")


class PostOutageReview(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each timed event and each gap, in time order.")
    review_text: str = Field("", description="The review in the sections of the review format, as it would go to the review meeting. "
                             "May be left empty when only the table is saved.")
    proposal: REVIEW_PROPOSAL = Field(..., description="for the network operations manager, ready for the review meeting: the records "
                                      "name a cause as the crew recorded it. for the network operations manager, the records name no "
                                      "cause: no cause is recorded. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = DRAFTED_BY

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, REVIEW_PROPOSAL.__args__)


# ------------------------------------------------------------------ the system
def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The outage system of the simulated utility. It holds the outages of electricity and water, each with the calls that came "
        "in, the crews sent, the estimates of restoration with when each was given, the notices and life-support phone calls "
        "made, the restoration steps with the customers back at each, and the cause the crew recorded; the device events of the "
        "control system; the notice rules NR-1 to NR-6 and the notice templates; the format of a post-outage review; and the "
        "switching plans with the switching rules. For an outage it works out every figure a decision turns on, so that nobody "
        "has to count: the groups of calls and the lowest device each group is fed through, the customers and life-support "
        "customers behind it, the last day a planned notice may go, the minutes an estimate moved, the minutes from the start to "
        "each life-support call, and the customer minutes interrupted. A draft is saved with who wrote it, a time and a version "
        "number. Sending notices is a change for a named duty manager. Recording customers back on supply, a phone call to a "
        "life-support or priority customer and an estimate of restoration are changes for a named control room engineer. Each is "
        "a record: nothing here operates a device, makes a call or sends a real notice. No change is for an agent. " + outage_switching.ABOUT + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.utility_today

    out_p = Path(..., description="The outage's id, for example OUT-7099.")

    # ------------------------------------------------------------ look-ups
    def outage_or_404(outage_id: str) -> dict:
        o = d()["ou_outages"].get(outage_id.strip().upper())
        if o is None:
            raise not_found("outage", outage_id.strip().upper(), "The outage system holds no outage with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return o

    def received(o: dict) -> dict:
        """The outage as it is held, without the drafts saved on it."""
        return {**{k: v for k, v in o.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"outage_triages": len(o.get("triage_drafts", [])),
                                   "outage_notices": len(o.get("notice_drafts", [])),
                                   "post_outage_reviews": len(o.get("review_drafts", []))}}

    def devices() -> dict:
        return d().get("nw_devices", {})

    def up(uid: str) -> dict:
        return d().get("nw_usage_points", {}).get(uid, {})

    def premises(uid: str) -> str:
        return up(uid).get("premises", "premises not held in the network model")

    def calls_of(o: dict) -> list[dict]:
        return sorted((c for c in d()["ou_calls"].values() if c["outage_id"] == o["id"]), key=lambda c: (c["received_at"], c["id"]))

    def crew_name(crew_id: str) -> str | None:
        return d().get("am_crews", {}).get(crew_id, {}).get("name")

    def crew_words(crew_id: str) -> str:
        name = crew_name(crew_id)
        return f"{crew_id} ({name})" if name else crew_id

    def life_support_behind(device_id: str) -> list[dict]:
        return [u for u in usage_points_behind(d(), device_id) if u["life_support_registered"]]

    def ls_view(u: dict) -> dict:
        return {"usage_point_id": u["id"], "premises": u["premises"], "contact_by": u["contact_by"],
                "connected_to": u["connected_to"]}

    def earlier_outages(o: dict, device_id: str) -> list[dict]:
        found = []
        for x in sorted(d()["ou_outages"].values(), key=lambda x: x["start"]):
            if x["id"] == o["id"] or x.get("device_id") != device_id or x["start"] >= o["start"]:
                continue
            n = days_between(x["start"], o["start"])
            if n > EARLIER_DAYS:
                continue
            cause = x.get("cause_recorded_by_crew")
            found.append({"outage_id": x["id"], "kind": x["kind"], "status": x["status"], "start": x["start"], "end": x["end"],
                          "days_before_this_outage": n, "cause_recorded_by_the_crew_of_that_outage": cause,
                          "sentence": (f"{x['id']} on {device_id} started on {long_time(x['start'])}, {_plural(n, 'day')} before "
                                       f"this outage, and is {x['status']}. "
                                       + (f"The cause recorded by the crew of {x['id']}: {cause} That is the record of {x['id']}, "
                                          f"not of {o['id']}." if cause else f"No cause is recorded on {x['id']}."))})
        return found

    # ------------------------------------------------------------ who is owed a call, and what is on record
    def registered_off(o: dict) -> list[dict]:
        """The customers owed a phone call: life support behind the device (electricity), priority customers off supply (water)."""
        if o["service"] == "electricity":
            return life_support_behind(o["device_id"]) if o.get("device_id") else []
        return [u for u in d().get("nw_usage_points", {}).values()
                if u["id"] in o.get("usage_points_off", []) and u["life_support_registered"]]

    def answered_calls(o: dict) -> dict:
        return {c["usage_point_id"]: c for c in o.get("phone_calls", []) if was_answered(c)}

    def unanswered_at(o: dict, uid: str) -> list[str]:
        return [c["called_at"] for c in o.get("phone_calls", []) if c["usage_point_id"] == uid and not was_answered(c)]

    def unanswered_words(o: dict, uid: str) -> str:
        """A sentence on the calls nobody answered, empty when there is none."""
        times = unanswered_at(o, uid)
        return (f"The {'call' if len(times) == 1 else 'calls'} at {_and([clock(x) for x in times])} {'was' if len(times) == 1 else 'were'} "
                "not answered, which does not meet the rule. " if times else "")

    def last_on_record(o: dict) -> str:
        """The latest time the outage's own record holds: the start, a customer's call, an estimate, a notice, a phone call, a step."""
        return max([o["start"]] + [c["received_at"] for c in calls_of(o)] + [e["given_at"] for e in o.get("estimates", [])]
                   + [n["sent_at"] for n in o.get("notices_sent", [])] + [c["called_at"] for c in o.get("phone_calls", [])]
                   + [s["at"] for s in o.get("restoration_steps", [])])

    def customers_back(o: dict) -> int:
        return sum(s["customers_restored"] for s in o.get("restoration_steps", []))

    # ------------------------------------------------------------ triage
    def meter_reports(o: dict, calls: list[dict], since: str) -> list[dict]:
        out, seen = [], []
        for c in calls:
            uid = c["usage_point_id"]
            if uid in seen:
                continue
            seen.append(uid)
            mid = up(uid).get("meter_id")
            times = [x["received_at"] for x in calls if x["usage_point_id"] == uid]
            evs = sorted((e for e in d().get("md_events", {}).values() if e["meter_id"] == mid and e["at"] >= since),
                         key=lambda e: (e["at"], e["id"]))
            gasp = [e for e in evs if e["kind"] == "last gasp"]
            present = [e for e in evs if e["kind"] == "power present"]
            call_words = f"{uid} called at {_and([clock(t) for t in times])} to report no supply."
            if gasp:
                g = gasp[0]
                standing = "agrees with the call"
                sentence = (f"{call_words} {mid} at the same premises sent a last gasp at {clock(g['at'])} ({g['id']}), "
                            f"{minutes_between(g['at'], times[0])} minutes before the first call from that premises. The meter agrees with the call.")
            elif present:
                p = present[0]
                standing = "disagrees with the call"
                sentence = (f"{call_words} {mid} at the same premises reported power present at {clock(p['at'])} ({p['id']}). "
                            "The call and the meter disagree. Both are stated; neither is chosen.")
            else:
                standing = "cannot be told"
                sentence = (f"{call_words} {mid or 'No meter'} sent no event since {clock(since)}. That says nothing either way "
                            "about the supply at the premises.")
            out.append({"usage_point_id": uid, "premises": premises(uid), "meter_id": mid, "calls_at": times,
                        "meter_events": evs, "standing": standing, "sentence": sentence})
        return out

    def device_events_on(path: list[str], since: str, first_call: str, device_id: str) -> list[dict]:
        evs = sorted((e for e in d()["ou_device_events"].values() if e["device_id"] in path and e["at"] >= since),
                     key=lambda e: (e["at"], e["id"]))
        out = []
        for e in evs:
            before = minutes_between(e["at"], first_call)
            when = (f"{before} minutes before the first call of the group" if before > 0 else
                    "at the time of the first call of the group" if before == 0 else
                    f"{-before} minutes after the first call of the group")
            out.append({**e, "on": "the device itself" if e["device_id"] == device_id else "a device on its path",
                        "minutes_before_the_first_call": before,
                        "sentence": f"{e['id']}: {e['device_id']} {e['kind']} at {clock(e['at'])} on {long_date(e['at'])}, "
                                    f"{when}. {e['text']}"})
        return out

    def electricity_group(o: dict, feeder_id: str, cs: list[dict]) -> dict:
        ups = list(dict.fromkeys(c["usage_point_id"] for c in cs))
        txs = sorted({up(u).get("connected_to") for u in ups} - {None})
        lcd = lowest_common_device(d(), txs)
        first = cs[0]["received_at"]
        since = shift(first, -LOOK_BACK_MINUTES)
        dev = devices().get(lcd, {})
        path = upstream_path(d(), lcd) if lcd else []
        evs = device_events_on(path, since, first, lcd) if lcd else []
        ls = life_support_behind(lcd) if lcd else []
        custs = customers_behind(d(), lcd) if lcd else None
        feeder = d().get("nw_feeders", {}).get(feeder_id, {})
        behind = set(transformers_behind(d(), lcd)) if lcd else set()
        on_feeder = sorted(i for i, x in devices().items() if x["kind"] == "distribution transformer"
                           and x["feeder_id"] == feeder_id and i not in behind)
        call_rows = [{"call_id": c["id"], "usage_point_id": c["usage_point_id"], "premises": premises(c["usage_point_id"]),
                      "transformer_id": up(c["usage_point_id"]).get("connected_to"), "received_at": c["received_at"],
                      "life_support_registered": up(c["usage_point_id"]).get("life_support_registered", False)} for c in cs]
        ev_words = (f"Device events on {lcd} and its path ({', '.join(path)}) from {clock(since)}: "
                    + ("; ".join(f"{e['id']} {e['device_id']} {e['kind']} at {clock(e['at'])}" for e in evs) + "."
                       if evs else "none."))
        ls_words = ("Registered for life support behind it: " + "; ".join(f"{u['id']} ({u['premises']})" for u in ls) + "."
                    if ls else "No usage point registered for life support is behind it.")
        sentence = (f"{_plural(len(cs), 'call')} from {len(ups)} premises behind {', '.join(txs)} on {feeder_id} "
                    f"({feeder.get('name', 'feeder not held')}). "
                    + ((f"Every one of them is fed through {lcd} ({dev.get('kind')} at {dev.get('place')}), the lowest device they "
                        f"share. " if len(cs) > 1 else f"It is fed through {lcd} ({dev.get('kind')} at {dev.get('place')}). ")
                       + f"{custs:,} customers are behind {lcd}. " if lcd else "No device feeds all of them. ")
                    + ls_words + " " + ev_words)
        not_counted = (f"Not behind {lcd} on the same feeder, and not counted: "
                       + "; ".join(f"{t} ({devices()[t]['customers']} customers)" for t in on_feeder) + "."
                       if on_feeder and lcd else "")
        return {"group": feeder_id, "kind": "feeder", "feeder_id": feeder_id, "feeder_name": feeder.get("name"),
                "calls": call_rows, "call_count": len(cs), "premises_count": len(ups), "usage_points": ups,
                "transformers_called_from": txs, "lowest_common_device": lcd, "device_kind": dev.get("kind"),
                "device_place": dev.get("place"), "path_to_the_substation": path, "customers_behind_the_device": custs,
                "life_support_usage_points_behind_the_device": [ls_view(u) for u in ls],
                "first_call_at": first, "device_events_looked_at_from": since, "device_events": evs,
                "transformers_on_the_feeder_not_behind_the_device": on_feeder, "not_counted_sentence": not_counted,
                "earlier_outages_on_the_device": earlier_outages(o, lcd) if lcd else [],
                "sentence": sentence}

    def water_group(o: dict, zone_id: str, cs: list[dict]) -> dict:
        zone = d().get("nw_water_zones", {}).get(zone_id, {})
        main = d().get("nw_water_mains", {}).get(o.get("main_id") or "", {})
        ups = list(dict.fromkeys(c["usage_point_id"] for c in cs))
        priority = [u for u in d().get("nw_usage_points", {}).values()
                    if u["id"] in o.get("usage_points_off", []) and u["life_support_registered"]]
        sentence = (f"{_plural(len(cs), 'call')} from {len(ups)} premises in water supply zone {zone_id} "
                    f"({zone.get('name', 'zone not held')}). The outage names main {o.get('main_id') or 'none'}"
                    + (f" ({main.get('place')}, {main.get('material')}, {main.get('diameter_mm')} mm, laid {main.get('year_laid')})"
                       if main else "") + f". Properties off supply on the outage: {o.get('customers_affected')}. "
                    + ("Priority customers off supply: " + "; ".join(f"{u['id']} ({u['premises']})" for u in priority) + "."
                       if priority else "No priority customer is named off supply.")
                    + " The control system watches the electricity network only, so there are no device events for water.")
        return {"group": zone_id, "kind": "water supply zone", "zone_id": zone_id, "zone_name": zone.get("name"),
                "main": main or None, "calls": [{"call_id": c["id"], "usage_point_id": c["usage_point_id"],
                                                 "premises": premises(c["usage_point_id"]), "received_at": c["received_at"]}
                                                for c in cs],
                "call_count": len(cs), "premises_count": len(ups), "usage_points": ups,
                "properties_off_supply": o.get("customers_affected"),
                "priority_usage_points_off_supply": [ls_view(u) for u in priority], "device_events": [],
                "earlier_outages_on_the_device": [], "sentence": sentence}

    def triage_of(o: dict) -> dict:
        calls = calls_of(o)
        first = calls[0]["received_at"] if calls else o["start"]
        since = shift(first, -LOOK_BACK_MINUTES)
        groups: dict = {}
        for c in calls:
            conn = up(c["usage_point_id"]).get("connected_to")
            key = devices()[conn]["feeder_id"] if conn in devices() else (conn or "not in the network model")
            groups.setdefault(key, []).append(c)
        views = [electricity_group(o, k, cs) if k in d().get("nw_feeders", {}) else water_group(o, k, cs)
                 for k, cs in groups.items()]
        all_txs = sorted({t for v in views for t in v.get("transformers_called_from", [])})
        elec = [v for v in views if v["kind"] == "feeder"]
        shared = lowest_common_device(d(), all_txs) if all_txs else None
        ups = list(dict.fromkeys(c["usage_point_id"] for c in calls))
        n_events = sum(len(v["device_events"]) for v in views)
        single = (o["kind"] == "unplanned" and o["service"] == "electricity" and len(ups) == 1 and n_events == 0
                  and not o.get("device_id"))
        meters = meter_reports(o, calls, since)
        disagree = [m["sentence"] for m in meters if m["standing"] == "disagrees with the call"]
        if not calls:
            overall = f"No call is recorded on {o['id']}."
        elif single:
            overall = (f"Every call comes from one premises, {ups[0]} ({premises(ups[0])}), and no device event of the control "
                       f"system bears on it. The system reads this as a single premises.")
        elif len(elec) > 1 and shared is None:
            overall = (f"The calls fall in {len(elec)} groups on {len(elec)} feeders ({', '.join(v['feeder_id'] for v in elec)}). "
                       "No device feeds every group: they share no device.")
        elif len(elec) == 1:
            overall = f"Every call is fed through {elec[0]['lowest_common_device']}."
        elif elec:
            overall = f"Every call is fed through {shared}."
        else:
            overall = "The calls come from a water supply zone. No electricity device is involved."
        device_check = None
        if o.get("device_id") and o["service"] == "electricity" and all_txs:
            fed = [t for t in all_txs if o["device_id"] in upstream_path(d(), t)]
            device_check = {"device_id_on_the_outage": o["device_id"], "every_call_is_fed_through_it": len(fed) == len(all_txs),
                            "sentence": (f"The outage names {o['device_id']}. Every call is fed through it." if len(fed) == len(all_txs)
                                         else f"The outage names {o['device_id']}. Calls behind "
                                              f"{', '.join(t for t in all_txs if t not in fed)} are not fed through it.")}
        return {"outage_date": today().isoformat(), "first_call_at": first, "looked_back_from": since,
                "call_count": len(calls), "premises_count": len(ups), "groups": views, "group_count": len(views),
                "device_all_calls_share": shared if len(elec) > 1 else (elec[0]["lowest_common_device"] if elec else None),
                "single_premises": single, "device_event_count": n_events,
                "device_events_sentence": (f"{_plural(n_events, 'device event')} found on the devices and paths of the groups."
                                           if n_events else "The system checked the device events of the control system on the "
                                           "device of each group and its path from an hour before the first call: none found."),
                "outage_device_check": device_check, "meter_reports": meters, "disagreements": disagree,
                "sentence": overall}

    # ------------------------------------------------------------ notice case
    def group_words(o: dict) -> str | None:
        """The customers of an outage beside those owed a call, in the words of the notice case; none when no device is named."""
        named = len(registered_off(o))
        others = f"the {(o.get('customers_affected') or 0) - named:,}"
        if o["service"] == "water":
            return f"{others} other properties of {o.get('area_id')} off supply"
        return f"{others} {'other ' if named else ''}customers behind {o['device_id']}" if o.get("device_id") else None

    def estimates_of(o: dict) -> list[dict]:
        out, prev = [], None
        for e in o.get("estimates", []):
            moved = minutes_between(prev["estimated_restoration"], e["estimated_restoration"]) if prev else None
            big = None if moved is None else abs(moved) > UPDATE_MINUTES
            out.append({**e, "moved_minutes_from_the_one_before": moved, "moved_by_more_than_60_minutes": big,
                        "sentence": (f"Estimate {clock(e['estimated_restoration'])} on {long_date(e['estimated_restoration'])}, "
                                     f"given at {clock(e['given_at'])}." if moved is None else
                                     f"Estimate {clock(e['estimated_restoration'])} given again at {clock(e['given_at'])}, "
                                     f"{moved_words(0)}. NR-3 asks for no update." if not moved else
                                     f"Estimate moved from {clock(prev['estimated_restoration'])} to "
                                     f"{clock(e['estimated_restoration'])} at {clock(e['given_at'])}: "
                                     f"{moved_words(moved)}. "
                                     + (f"That is more than {UPDATE_MINUTES} minutes, so NR-3 asks for an update." if big else
                                        f"That is not more than {UPDATE_MINUTES} minutes, so NR-3 asks for no update."))})
            prev = e
        return out

    def last_notice(o: dict, rule_id: str, uid: str | None = None) -> dict | None:
        """The last notice recorded under a rule: to the area, or to the one customer whose usage point is given."""
        return next((n for n in reversed(sorted(o.get("notices_sent", []), key=lambda n: n["sent_at"]))
                     if n["rule_id"] == rule_id and n.get("usage_point_id") == uid), None)

    def estimate_told(o: dict, uid: str | None = None) -> str | None:
        """The estimate the last notice under NR-3 gave the area, or one customer: the one kept with the notice, else the one in
        force when it went. A notice to one customer tells nobody else."""
        last = last_notice(o, "NR-3", uid)
        if last is None:
            return None
        if "estimated_restoration" in last:
            return last["estimated_restoration"]
        return next((e["estimated_restoration"] for e in reversed(o.get("estimates", [])) if e["given_at"] <= last["sent_at"]), None)

    def already_told(o: dict, notice: dict) -> bool:
        """Whether the last notice under the same rule to the same customers says what this one says: under NR-3, the same estimate."""
        rid, uid = notice["rule_id"], notice.get("usage_point_id")
        return last_notice(o, rid, uid) is not None and (rid != "NR-3" or estimate_told(o, uid) == notice["estimated_restoration"])

    def notice_case(o: dict) -> dict:
        start, oid = o["start"], o["id"]
        rows, rules = [], {}
        templates = list(d()["ou_notice_templates"].values())
        ests = estimates_of(o)
        held = ests[-1] if ests else None
        sent = sorted(o.get("notices_sent", []), key=lambda n: n["sent_at"])
        calls_made = answered_calls(o)
        tri = triage_of(o)

        def row(who, uid, how, rule, last, standing, template, sentence):
            rows.append({"who_is_told": who, "usage_point_id": uid, "how": how, "rule_id": rule, "last_time_to_send": last,
                         "standing": standing, "template_id": template, "sentence": sentence})

        def called(u, rule, how, words):
            """The row of a customer whose call is made: the customer keeps a row, and no call is due."""
            row(f"{u['id']} {u['premises']}", u["id"], how, rule, "-", "no notice needed", None, words)

        def silent(rid, why):
            rules[rid] = {"rule_id": rid, "applies": False, "sentence": why}

        if o["status"] == "restored":
            for rid in ("NR-1", "NR-2", "NR-3", "NR-4", "NR-5", "NR-6"):
                silent(rid, f"{oid} is restored. No notice is due now under {rid}.")
            overall = f"{oid} is restored: supply was back on {long_time(o['end'])}. No notice is due now."
            return finish(o, rows, rules, ests, sent, templates, overall)

        if o["kind"] == "planned":
            tx = o.get("device_id")
            last = last_day_to_send(start)
            missed = today() > date.fromisoformat(last)
            standing = "term missed" if missed else "inside the term"
            ls = life_support_behind(tx) if tx else []
            n = o.get("customers_affected") or 0
            given = working_days_after(last, start)
            nr1_sent = [x for x in sent if x["rule_id"] == "NR-1"]
            left = 0 if missed else working_days_after(today().isoformat(), last)
            past = days_between(last, today().isoformat()) if missed else 0
            if missed:
                why = (f"The work starts on {long_time(start)}. NR-1 asks for a written notice at least {NOTICE_TERM_DAYS} working "
                       f"days before, so the last day to send was {long_date(last)}, which leaves {given} working days. The utility "
                       f"date {long_date(today().isoformat())} is past it by {_plural(past, 'day')}: the term is missed. "
                       + ("A written notice is recorded." if nr1_sent else "No written notice is recorded."))
            else:
                why = (f"The work starts on {long_time(start)}. NR-1 asks for a written notice at least {NOTICE_TERM_DAYS} working "
                       f"days before, so the last day to send is {long_date(last)}, which leaves {given} working days. From the "
                       f"utility date {long_date(today().isoformat())} to the last day there are {_plural(left, 'working day')}. "
                       "The notice is inside the term. " + ("A written notice is recorded." if nr1_sent else
                                                            "No written notice is recorded yet."))
            rules["NR-1"] = {"rule_id": "NR-1", "applies": True, "start": start, "last_day_to_send": last,
                             "last_day_to_send_written_out": long_date(last), "working_days_from_the_last_day_to_the_start": given,
                             "working_days_left_to_send": left, "days_past_the_last_day": past, "term_missed": missed,
                             "standing": standing, "notices_recorded": nr1_sent, "sentence": why}
            rules["NR-2"] = {"rule_id": "NR-2", "applies": bool(ls), "life_support_usage_points": [ls_view(u) for u in ls],
                             "last_day_to_call": last if ls else None, "standing": standing if ls else None,
                             "sentence": (f"Registered for life support behind {tx}: " + "; ".join(f"{u['id']} ({u['premises']})" for u in ls)
                                          + f". Each gets a phone call as well as the written notice, by {long_date(last)}: {standing}."
                                          + "".join(f" {u['id']} was called on {long_time(calls_made[u['id']]['called_at'])}."
                                                    for u in ls if u["id"] in calls_made)
                                          if ls else f"No usage point registered for life support is behind {tx}. NR-2 asks for nothing.")}
            for rid in ("NR-3", "NR-4", "NR-6"):
                silent(rid, f"{rid} is for unplanned outages. {oid} is planned.")
            silent("NR-5", f"NR-5 is for water interruptions. {oid} is an electricity outage.")
            told = {x.get("usage_point_id"): x for x in nr1_sent}

            def in_time(on):
                return (f"inside the term, whose last day is {long_date(last)}" if on[:10] <= last else
                        f"after the last day, {long_date(last)}, so the term was missed")

            def written_row(who, uid, sentence):
                if uid in told:
                    on = told[uid]["sent_at"]
                    row(who, uid, "written notice", "NR-1", "-", "no notice needed", None,
                        f"The written notice under NR-1 is recorded as sent on {long_date(on)}, {in_time(on)}. No other is asked for.")
                else:
                    row(who, uid, "written notice", "NR-1", long_date(last), standing, "TPL-U3", sentence)

            for u in ls:
                written_row(f"{u['id']} {u['premises']}", u["id"],
                            f"{u['id']} is registered for life support. Written notice under NR-1: {standing}.")
                if u["id"] in calls_made:
                    on = calls_made[u["id"]]["called_at"]
                    called(u, "NR-2", "phone call", f"{u['id']} is registered for life support. The phone call under NR-2 was made on "
                                                    f"{long_time(on)}, {in_time(on)}. No other is asked for.")
                    continue
                row(f"{u['id']} {u['premises']}", u["id"], "phone call", "NR-2", long_date(last), standing, "TPL-U4",
                    f"{u['id']} is registered for life support. {unanswered_words(o, u['id'])}"
                    f"A phone call as well under NR-2, by {long_date(last)}: {standing}.")
            others = n - len(ls)
            written_row(group_words(o), None,
                        f"Written notice under NR-1 to {others:,} customers: {standing}.")
            overall = why
            return finish(o, rows, rules, ests, sent, templates, overall)

        # unplanned
        silent("NR-1", f"NR-1 is for planned interruptions. {oid} is unplanned.")
        if o["service"] == "electricity" and tri["single_premises"]:
            uid = tri["groups"][0]["usage_points"][0]
            for rid in ("NR-2", "NR-3", "NR-4"):
                silent(rid, f"The fault is at one premises, so NR-6 applies and {rid} asks for no area notice.")
            silent("NR-5", f"NR-5 is for water interruptions. {oid} is an electricity outage.")
            rules["NR-6"] = {"rule_id": "NR-6", "applies": True, "usage_point_id": uid, "premises": premises(uid),
                             "sentence": f"Every call comes from {uid} ({premises(uid)}) and no device event bears on it: a fault "
                                         "at one premises. NR-6: no area notice; the customer care team calls the customer."}
            row(f"{uid} {premises(uid)}", uid, "a call from the customer care team", "NR-6", "-", "no notice needed",
                None, "NR-6: no area notice is needed. The customer care team calls the customer.")
            return finish(o, rows, rules, ests, sent, templates, rules["NR-6"]["sentence"])
        silent("NR-6", f"The calls of {oid} do not come from one premises alone, so NR-6 does not apply.")

        if o["service"] == "water":
            silent("NR-2", f"NR-2 is for customers registered for life support on the electricity network. {oid} is a water "
                           "outage: NR-5 covers its priority customers.")
            priority = registered_off(o)
            point = o.get("water_point")
            calls5 = []
            for u in priority:
                made = calls_made.get(u["id"])
                calls5.append({**ls_view(u), "called_at": made["called_at"] if made else None,
                               "minutes_from_the_start": minutes_between(start, made["called_at"]) if made else None})
                if made:
                    called(u, "NR-5", "phone call with the place of the bottled water point",
                           f"{u['id']} is a priority customer. The phone call under NR-5 was made at {clock(made['called_at'])}. No other "
                           "is asked for.")
                else:
                    missed_calls = unanswered_words(o, u["id"])
                    row(f"{u['id']} {u['premises']}", u["id"], "phone call with the place of the bottled water point", "NR-5", "now",
                        "due now", "TPL-U4", f"{u['id']} is a priority customer. {missed_calls or 'No phone call is recorded. '}NR-5: a phone call "
                        f"that gives the bottled water point ({point or 'no water point is recorded'}) is due now.")
            rules["NR-5"] = {"rule_id": "NR-5", "applies": True, "priority_usage_points": calls5, "water_point": point,
                             "sentence": ("Priority customers off supply: " + "; ".join(
                                 f"{c['usage_point_id']} ({c['premises']}), " + (f"called at {clock(c['called_at'])}" if c['called_at']
                                                                                 else "no answered phone call recorded" if unanswered_at(o, c['usage_point_id'])
                                                                                 else "no phone call recorded") for c in calls5)
                                          + f". The bottled water point: {point or 'none recorded'}." if calls5 else
                                          "No priority customer is named off supply. NR-5 asks for nothing.")}
        else:
            silent("NR-5", f"NR-5 is for water interruptions. {oid} is an electricity outage.")
            dev = o.get("device_id")
            if not dev:
                for rid in ("NR-2", "NR-3", "NR-4"):
                    rules[rid] = {"rule_id": rid, "applies": None, "sentence": f"No device is named on {oid}, so who is off supply "
                                  f"cannot be told from the records. The triage of the outage comes first. {rid} cannot be applied yet."}
                return finish(o, rows, rules, ests, sent, templates,
                              f"No device is named on {oid}, so who is off supply cannot be told. No row can be drafted until the "
                              "control room names the device.")
            ls = life_support_behind(dev)
            limit = shift(start, LIFE_SUPPORT_MINUTES)
            calls2 = []
            for u in ls:
                made = calls_made.get(u["id"])
                mins = minutes_between(start, made["called_at"]) if made else None
                calls2.append({**ls_view(u), "called_at": made["called_at"] if made else None, "minutes_from_the_start": mins,
                               "within_30_minutes": None if mins is None else mins <= LIFE_SUPPORT_MINUTES,
                               "last_time_to_call": limit})
                if made:
                    called(u, "NR-2", "phone call", f"{u['id']} is registered for life support. The phone call under NR-2 was made at "
                           f"{clock(made['called_at'])}, {from_start(mins)}, "
                           + (f"within the {LIFE_SUPPORT_MINUTES} minutes." if mins <= LIFE_SUPPORT_MINUTES else
                              f"later than the {LIFE_SUPPORT_MINUTES} minutes.") + " No other is asked for.")
                else:
                    missed_calls = unanswered_words(o, u["id"])
                    row(f"{u['id']} {u['premises']}", u["id"], "phone call", "NR-2", long_time(limit), "due now", "TPL-U4",
                        f"{u['id']} is registered for life support. {missed_calls or 'No phone call is recorded. '}NR-2 asks for one within "
                        f"{LIFE_SUPPORT_MINUTES} minutes of the start at {clock(start)}, that is by {clock(limit)}. The call is still owed "
                        "while the outage is open, so it is due now.")
            rules["NR-2"] = {"rule_id": "NR-2", "applies": bool(ls), "start": start, "last_time_to_call": limit,
                             "life_support_usage_points": calls2,
                             "sentence": ("Registered for life support behind " + dev + ": " + "; ".join(
                                 f"{c['usage_point_id']} ({c['premises']}), " + (
                                     f"called at {clock(c['called_at'])}, {from_start(c['minutes_from_the_start'])}"
                                     if c["called_at"] else "no answered phone call recorded" if unanswered_at(o, c["usage_point_id"])
                                     else "no phone call recorded") for c in calls2)
                                          + f". NR-2 asks for a call by {clock(limit)}, {LIFE_SUPPORT_MINUTES} minutes after the "
                                            f"start; a call exactly at {LIFE_SUPPORT_MINUTES} minutes is within the rule."
                                          if ls else f"No usage point registered for life support is behind {dev}. NR-2 asks for nothing.")}
            priority = ls

        # NR-3 and NR-4: the area notice. A notice to one customer does not stand for it.
        to_area = [n for n in sent if not n.get("usage_point_id")]
        area = " to the area" if len(to_area) < len(sent) else ""
        if held:
            silent("NR-4", f"An estimate is held on {oid}, so NR-3 applies and not NR-4.")
            last_move = ests[-1]["moved_minutes_from_the_one_before"]
            told = estimate_told(o)
            since = minutes_between(told, held["estimated_restoration"]) if told else None
            if not to_area:
                need, words = "first notice", (f"An estimate of {clock(held['estimated_restoration'])} is held and no notice{area} is "
                                                "recorded. NR-3: a notice by each customer's chosen channel is due now.")
            elif told is None:
                need, words = "first notice", (f"An estimate of {clock(held['estimated_restoration'])} is held and no notice{area} recorded "
                                                "gives a restoration time. NR-3: a notice by each customer's chosen channel is due now.")
            elif abs(since) > UPDATE_MINUTES and since == last_move:
                need, words = "update", (f"The estimate moved by {abs(since)} minutes at {clock(ests[-1]['given_at'])}, more "
                                         f"than {UPDATE_MINUTES}, and no notice{area} is recorded since. NR-3: an update by each "
                                         "customer's chosen channel is due now.")
            elif abs(since) > UPDATE_MINUTES:
                away = (f"{abs(since)} minutes from {clock(told)} on {long_date(told)}, the estimate customers were last told")
                need, words = "update", (f"The estimate held, {clock(held['estimated_restoration'])}, is {away}: more than "
                                         f"{UPDATE_MINUTES}. NR-3: an update by each customer's chosen channel is due now.")
                if not ests[-1]["moved_by_more_than_60_minutes"]:
                    ests[-1]["sentence"] = (f"Estimate {'moved to ' if last_move else ''}{clock(held['estimated_restoration'])} "
                                            f"{'' if last_move else 'given again '}at {clock(held['given_at'])}"
                                            f"{':' if last_move else ','} {moved_words(last_move)}. It is {away}. That is "
                                            f"more than {UPDATE_MINUTES} minutes, so NR-3 asks for an update.")
            else:
                need, words = None, ("A notice is recorded and the estimate has not moved by more than "
                                     f"{UPDATE_MINUTES} minutes since. NR-3 asks for nothing more now.")
            rules["NR-3"] = {"rule_id": "NR-3", "applies": True, "estimate_held": held["estimated_restoration"],
                             "last_move_minutes": last_move, "notice_due": need, "update_due": need == "update",
                             "notices_recorded": sent, "sentence": words}
            if since is not None and need == "update" and since != last_move:
                rules["NR-3"]["minutes_from_the_estimate_customers_were_last_told"] = since
            if need:
                row(group_words(o), None, "each customer's chosen channel", "NR-3", "now", "due now", "TPL-U1",
                    words + (f" The system's figure: {abs(since)} minutes." if need == "update" else ""))
            else:
                row(group_words(o), None, "each customer's chosen channel", "NR-3", "-", "no notice needed", None, words)
        else:
            silent("NR-3", f"No estimate of restoration is held on {oid}, so NR-4 applies and not NR-3.")
            nxt = o.get("next_update_at")
            if not to_area:
                words = (f"No estimate of restoration is held and no notice{area} is recorded. NR-4: the notice gives the time of the "
                         + (f"next update, {clock(nxt)} on {long_date(nxt)}, " if nxt else "next update (no time is recorded on the "
                            "outage), ") + "and no restoration time. It is due now.")
                row(group_words(o), None, "each customer's chosen channel", "NR-4", "now", "due now", "TPL-U2", words)
            else:
                words = "A notice without a restoration time is recorded. NR-4 asks for nothing more now."
                row(group_words(o), None, "each customer's chosen channel", "NR-4", "-", "no notice needed", None, words)
            rules["NR-4"] = {"rule_id": "NR-4", "applies": True, "next_update_at": nxt, "notices_recorded": sent, "sentence": words}
        due = sum(1 for r in rows if r["standing"] == "due now")
        overall = f"{_plural(due, 'row')} due now for {oid}."
        return finish(o, rows, rules, ests, sent, templates, overall)

    def area_words(o: dict) -> str:
        """The area of an outage in the words a customer knows: the places of the transformers, or the main's street."""
        region = o.get("region") or ""
        if o["service"] == "electricity" and o.get("device_id") in devices():
            places = list(dict.fromkeys(devices()[t]["place"] for t in transformers_behind(d(), o["device_id"])))
            return f"{_and(places)}, {region}" if places else region
        main = d().get("nw_water_mains", {}).get(o.get("main_id") or "")
        if main:
            return f"{main['place']}, {region}"
        return d().get("nw_water_zones", {}).get(o.get("area_id") or "", {}).get("name", region)

    def template_values(o: dict, row: dict) -> dict:
        """The value of every gap of the row's template, worked out from the records."""
        tpl = d()["ou_notice_templates"].get(row.get("template_id") or "")
        if not tpl:
            return {}
        gaps = [g for _, g, _, _ in string.Formatter().parse(tpl["text"]) if g]
        start, end = o["start"], o.get("end")
        uid = row.get("usage_point_id")
        place = up(uid).get("premises") if uid else area_words(o)
        ests = o.get("estimates", [])
        held = ests[-1]["estimated_restoration"] if ests else None
        nxt = o.get("next_update_at")
        at_words = lambda iso: f"{clock(iso)} on {long_date(iso)}"
        planned = o["kind"] == "planned"
        water = o["service"] == "water"
        if planned:
            happened = (f"Supply to your premises will be off on {long_date(start)} from {clock(start)} to "
                        f"{clock(end) if end else 'a time not yet set'} for {o.get('work_for_customers') or 'planned work'}.")
            time_line = f"Supply is planned to be back by {at_words(end)}." if end else "The end of the work is not yet set."
        else:
            main = d().get("nw_water_mains", {}).get(o.get("main_id") or "")
            happened = (f"The water supply to your premises has been off since {at_words(start)} while the main under "
                        f"{main['place']} is repaired." if water and main else
                        f"{'The water supply' if water else 'Supply'} to your premises has been off since {at_words(start)}.")
            time_line = (f"We expect supply back by {at_words(held)}." if held else
                         f"We cannot yet say when supply will be back. We will update you by {at_words(nxt)}." if nxt else
                         "We cannot yet say when supply will be back.")
        values = {
            "premises_or_area": place, "premises": place,
            "start_time": clock(start) if planned else at_words(start),
            "end_time": clock(end) if end else "a time not yet set",
            "date": long_date(start),
            "estimated_restoration": at_words(held) if held else "not held",
            "next_update_time": at_words(nxt) if nxt else "not recorded on the outage",
            "work": o.get("work_for_customers") or "planned work",
            "what_has_happened": happened, "time_line": time_line,
            "water_point_line": (f"Bottled water is available at {o['water_point']}." if water and o.get("water_point") else ""),
        }
        return {g: values.get(g, "cannot be told") for g in gaps}

    def finish(o, rows, rules, ests, sent, templates, overall) -> dict:
        order = ("NR-1", "NR-2", "NR-3", "NR-4", "NR-5", "NR-6")
        standings = {}
        for r in rows:
            r["template_values"] = template_values(o, r)
            tpl = d()["ou_notice_templates"].get(r.get("template_id") or "")
            r["template_text_with_the_values"] = (" ".join(tpl["text"].format_map(r["template_values"]).split())
                                                  if tpl else "")
            standings[r["standing"]] = standings.get(r["standing"], 0) + 1
        affected = []
        if o["service"] == "electricity" and o.get("device_id"):
            ls = life_support_behind(o["device_id"])
            affected.append({"group": f"customers behind {o['device_id']}", "customers": o.get("customers_affected"),
                             "life_support_usage_points": [ls_view(u) for u in ls]})
        elif o["service"] == "water":
            pr = [u for u in d().get("nw_usage_points", {}).values()
                  if u["id"] in o.get("usage_points_off", []) and u["life_support_registered"]]
            affected.append({"group": f"properties of {o.get('area_id')} off supply", "customers": o.get("customers_affected"),
                             "priority_usage_points": [ls_view(u) for u in pr]})
        return {**received(o), "added_by_the_utility": {
            "utility_date": today().isoformat(), "affected": affected, "estimates_worked_out": ests,
            "notices_recorded": sent, "phone_calls_recorded": o.get("phone_calls", []),
            "rule_measures": [rules[r] for r in order if r in rules], "rows": rows, "row_count": len(rows),
            "standings_counted": standings, "sentence": overall},
            "notice_rules": list(d()["ou_notice_rules"].values()), "notice_templates": templates}

    # ------------------------------------------------------------ timeline
    def timeline_of(o: dict) -> dict:
        start, oid = o["start"], o["id"]
        rows: list[dict] = []
        gaps: list[dict] = []
        dev = o.get("device_id")
        steps = sorted(o.get("restoration_steps", []), key=lambda s: s["at"])
        stepped_events = {s.get("device_event_id") for s in steps}
        end = o.get("end")

        def add(when, what, source, kind, gap=None):
            rows.append({"at": when, "time_written_out": long_time(when), "what_happened": what, "source": source, "kind": kind,
                         "mark_worked_out": "gap" if gap else "recorded", "gap": gap})

        for c in calls_of(o):
            add(c["received_at"], f"Call from {c['usage_point_id']} ({premises(c['usage_point_id'])}): {c['what_the_caller_said']}",
                c["id"], "call")
        if dev and dev in devices():
            near = set(upstream_path(d(), dev)) | set(downstream(d(), dev))
            lo = shift(start, -LOOK_BACK_MINUTES)
            for e in sorted(d()["ou_device_events"].values(), key=lambda e: e["at"]):
                if e["device_id"] in near and e["at"] >= lo and (end is None or e["at"] <= end) and e["id"] not in stepped_events:
                    add(e["at"], f"{e['device_id']} {e['kind']}. {e['text']}", e["id"], "device event")
        if not any(r["at"] == start for r in rows):
            add(start, f"Start of the outage as the control room recorded it: {o['title']}.", oid, "start")
        for cr in o.get("crews_sent", []):
            who = crew_words(cr["crew_id"])
            add(cr["sent_at"], f"Crew {who} sent. {cr.get('note', '')}".strip(), cr["crew_id"], "crew")
            if cr.get("on_site_at"):
                add(cr["on_site_at"], f"Crew {who} on site, {minutes_between(cr['sent_at'], cr['on_site_at'])} minutes after it "
                                      "was sent.", cr["crew_id"], "crew")
            if cr.get("finished_at"):
                add(cr["finished_at"], f"Crew {who} finished.", cr["crew_id"], "crew")
        for e in o.get("estimates", []):
            add(e["given_at"], f"Estimate of restoration {clock(e['estimated_restoration'])} given by {e['given_by']}.",
                f"{oid} estimates", "estimate")
        for n in o.get("notices_sent", []):
            add(n["sent_at"], f"Notice under {n['rule_id']} ({n['template_id']}) to {_plural(n['customers'], 'customer')} by "
                              f"{n['channel']}, {from_start(minutes_between(start, n['sent_at']))}. {n['what']}",
                f"{oid} notices", "notice")

        # life-support and priority calls
        who_ls = registered_off(o)
        made = answered_calls(o)
        ls_rows = []
        for u in who_ls:
            c = made.get(u["id"])
            mins = minutes_between(start, c["called_at"]) if c else None
            timed = o["service"] == "electricity"
            late = timed and mins is not None and mins > LIFE_SUPPORT_MINUTES
            gap = None
            if late:
                gap = (f"The phone call to {u['id']}, registered for life support, was made {mins} minutes after the start. NR-2 "
                       f"asks for it within {LIFE_SUPPORT_MINUTES} minutes.")
            elif c is None and unanswered_at(o, u["id"]):
                gap = (f"No answered phone call to {u['id']} ({u['premises']}), registered for {'life support' if timed else 'priority'}, is "
                       f"recorded. {unanswered_words(o, u['id'])}").strip()
            elif c is None:
                gap = f"No phone call to {u['id']} ({u['premises']}), registered for {'life support' if timed else 'priority'}, is recorded."
            ls_rows.append({**ls_view(u), "called_at": c["called_at"] if c else None, "minutes_from_the_start": mins,
                            "within_30_minutes": (mins <= LIFE_SUPPORT_MINUTES) if (timed and mins is not None) else None,
                            "rule_id": "NR-2" if timed else "NR-5"})
            if c:
                add(c["called_at"], f"Phone call to {u['id']} ({u['premises']}), registered for "
                                    f"{'life support' if timed else 'priority'}, {from_start(mins)}.",
                    f"{oid} phone calls", "phone call", gap)
            for when in unanswered_at(o, u["id"]):
                add(when, f"Phone call to {u['id']} ({u['premises']}), registered for {'life support' if timed else 'priority'}, "
                          f"{from_start(minutes_between(start, when))}: not answered.", f"{oid} phone calls", "phone call")
            if gap:
                gaps.append({"rule_id": "NR-2" if timed else "NR-5", "figure": mins, "sentence": gap})

        # restoration steps against the estimates
        ests = sorted(o.get("estimates", []), key=lambda e: e["given_at"])
        cmi, step_rows, back = 0, [], 0
        for s in steps:
            mins = minutes_between(start, s["at"])
            cm = s["customers_restored"] * mins
            cmi += cm
            back += s["customers_restored"]
            in_force = [e for e in ests if e["given_at"] <= s["at"]]
            est = in_force[-1]["estimated_restoration"] if in_force else None
            against = minutes_between(est, s["at"]) if est else None
            gap = None
            if est and s["customers_restored"] and against > 0:
                gap = (f"Supply to {_plural(s['customers_restored'], 'customer')} came back at {clock(s['at'])}, {_minutes(against)} after the "
                       f"estimate of {clock(est)}.")
                gaps.append({"rule_id": None, "figure": against, "sentence": gap})
            step_rows.append({**s, "minutes_from_the_start": mins, "customer_minutes": cm, "estimate_in_force": est,
                              "minutes_after_the_estimate": against})
            what = s["action"] + (f"; {_plural(s['customers_restored'], 'customer')} back, {from_start(mins)}"
                                  if s["customers_restored"] else "; no customer back at this step")
            add(s["at"], what + ".", s.get("device_event_id") or s["recorded_by"], "restoration step", gap)

        rows.sort(key=lambda r: (r["at"], r["kind"] != "device event"))
        last_back = steps[-1]["at"] if steps else None
        est_rows = [{**e, "last_customers_back_at": last_back,
                     "minutes_from_the_estimate_to_the_last_customers_back": minutes_between(e["estimated_restoration"], last_back)
                     if last_back else None,
                     "sentence": (f"Estimate {clock(e['estimated_restoration'])}, given at {clock(e['given_at'])}. The last "
                                  f"customers were back at {clock(last_back)}: "
                                  + (f"{_minutes(minutes_between(e['estimated_restoration'], last_back))} after the estimate."
                                     if minutes_between(e["estimated_restoration"], last_back) > 0 else
                                     f"{_minutes(-minutes_between(e['estimated_restoration'], last_back))} before the estimate."
                                     if minutes_between(e["estimated_restoration"], last_back) < 0 else "at the estimate.")
                                  if last_back else "No customer is recorded back yet.")} for e in ests]
        notices = sorted(o.get("notices_sent", []), key=lambda n: n["sent_at"])
        to_area = [n for n in notices if not n.get("usage_point_id")]
        first_notice = minutes_between(start, to_area[0]["sent_at"]) if to_area else None
        cause = o.get("cause_recorded_by_crew")
        restored = o["status"] == "restored"
        affected = o.get("customers_affected")
        counts_agree = (back == affected) if (restored and affected is not None) else None
        fmt = next(iter(d()["ou_review_format"].values()), {})
        crews = [{**cr, "crew_name": crew_name(cr["crew_id"]),
                  "minutes_from_sent_to_on_site": minutes_between(cr["sent_at"], cr["on_site_at"]) if cr.get("on_site_at") else None}
                 for cr in o.get("crews_sent", [])]
        if not restored:
            return {**received(o), "added_by_the_utility": {
                "utility_date": today().isoformat(), "restored": False, "timeline_so_far": rows,
                "sentence": (f"{oid} is not restored. A post-outage review is prepared once it is. The timeline so far is given; "
                             "the customer minutes interrupted cannot be told until supply is back.")},
                "review_format": fmt}
        steps_words = "; ".join(f"{_plural(s['customers_restored'], 'customer')} back at {clock(s['at'])} after "
                                f"{_minutes(s['minutes_from_the_start'])}, {_plural(s['customer_minutes'], 'customer minute')}" for s in step_rows if s["customers_restored"])
        return {**received(o), "added_by_the_utility": {
            "utility_date": today().isoformat(), "restored": True, "minutes_from_start_to_end": minutes_between(start, end),
            "timeline": rows, "restoration_steps_worked_out": step_rows,
            "customers_back_in_all": back, "customers_back_agrees_with_customers_affected": counts_agree,
            "customer_minutes_interrupted": cmi,
            "customer_minutes_sentence": f"Customer minutes interrupted: {cmi:,}, the sum over the restoration steps ({steps_words}).",
            "minutes_to_the_first_notice": first_notice,
            "first_notice_sentence": (f"The first notice went {first_notice} minutes after the start, at {clock(to_area[0]['sent_at'])}."
                                      if to_area else "No notice to the area is recorded on the outage, only to single customers."
                                      if notices else "No notice is recorded on the outage."),
            "life_support_calls": ls_rows, "estimates_against_restoration": est_rows, "crews": crews,
            "gaps": gaps, "gap_count": len(gaps),
            "cause_recorded_by_the_crew": cause, "crew_report": o.get("crew_report"),
            "cause_sentence": (f"The cause as the crew recorded it: {cause}" if cause else
                               f"The records name no cause. The crew's report: {o.get('crew_report') or 'none recorded'}"),
            "sentence": (f"{oid} started on {long_time(start)} and supply was fully back on {long_time(end)}. "
                         f"{_plural(len(gaps), 'gap')} found against the rules and the estimates.")},
            "review_format": fmt}

    # ------------------------------------------------------------ outages
    @reg(app, "get", "/outages", "list_outages", "List outages",
         "List the outages the system holds, as they were recorded: id, kind (unplanned or planned), service (electricity or "
         "water), status (open or restored; a planned outage that has not started is open), title, description, region, start, "
         "end (empty while open), the device (electricity) or water supply zone and main (water), the switching plan of a planned "
         "outage, customers_affected with the basis of that count, the estimates, the notices and phone calls recorded, the crews "
         "sent, the restoration steps and the cause the crew recorded. Four filters, all optional: status, kind, service and words. "
         "The words match any word, never all of them, over the id, the title, the description, the region and the device, zone "
         "and main ids; with no words everything is listed. A list that finds nothing answers with an empty list and a sentence. "
         "The list holds no saved draft: drafts_on_file only counts them. It reads only.")
    def list_outages(status: str | None = Query(None, description="open or restored."),
                     kind: str | None = Query(None, description="unplanned or planned."),
                     service: str | None = Query(None, description="electricity or water."),
                     q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        words = _words(q or "")
        want = {k: _flat(v or "") for k, v in (("status", status), ("kind", kind), ("service", service))}
        items = []
        for o in sorted(d()["ou_outages"].values(), key=lambda o: o["id"]):
            if any(v and o[k] != v for k, v in want.items()):
                continue
            if words:
                hay = set(_words(" ".join(str(x) for x in (o["id"], o["title"], o["description"], o["region"], o.get("device_id"),
                                                           o.get("area_id"), o.get("main_id")) if x)))
                if not hay & set(words):
                    continue
            items.append(received(o))
        looked = "; ".join([f"{k} {v}" for k, v in want.items() if v] + ([f"any of the words {', '.join(words)}"] if words else []))
        looked = looked or "every outage"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items
                                        else f"Looked for: {looked}. The outage system holds no outage that matches."))

    @reg(app, "get", "/outages/{outage_id}", "get_outage", "Get one outage as recorded, with its calls",
         "Read one outage as it was recorded: id, kind, service, status, title, description, region, start, end (empty while "
         "open), device_id (electricity) or area_id and main_id (water), switching_plan_id (empty when unplanned), "
         "customers_affected with customers_affected_basis (the customers behind the named device as the network model counts "
         "them, the properties off supply for water, or the premises that called when no device is named), the estimates with "
         "when each was given, next_update_at, the bottled water point, the notices sent, the phone calls made, the crews sent "
         "with their times, the restoration steps, and the cause the crew recorded (empty when none). calls lists the calls that "
         "came in, each with its usage point, time, channel and what the caller said. Saved drafts are not part of this read: "
         "drafts_on_file only counts them. For the worked-out triage, the notice case or the timeline, use the reads named for "
         "them. An id the system does not hold answers 404 with the id written out.")
    def get_outage(outage_id: str = out_p):
        o = outage_or_404(outage_id)
        return {**received(o), "calls": calls_of(o)}

    @reg(app, "get", "/outages/{outage_id}/triage", "get_outage_triage", "Get the whole triage case of an outage",
         "Read the whole triage case of one outage in one call. First the outage as recorded, then calls (every call with its usage "
         "point, time, channel and words). Under added_by_the_utility, what the system worked out: groups, one for each feeder the "
         "calls sit on (or each water supply zone), each with its calls (premises, transformer, whether the premises is registered "
         "for life support), the transformers called from, the lowest device every call of the group is fed through (for one "
         "transformer, the transformer itself), its kind, place and path to the substation, the customers behind it and the usage "
         "points registered for life support behind it, by name; the control system's device events on that device and on its "
         "path from 60 minutes before the first call of the group onward (an event exactly 60 minutes before is included), each "
         "with the minutes before the first call; the transformers on the same feeder that are not behind the device and are not "
         "counted; and earlier outages on the same device whose start is within the 90 days before this outage's start (exactly "
         "90 days is included), each with the cause its own crew recorded. Then for the outage as a whole: the device all the "
         "groups share (empty when they share none), whether the calls come from a single premises (one usage point, no device "
         "event, no device named), whether every call is fed through the device the outage names, meter_reports (for each calling "
         "premises, the meter's events from 60 minutes before the first call, and whether the meter agrees with the call, "
         "disagrees with it, or cannot be told: no event says nothing either way), the disagreements as sentences, and a sentence. "
         "The read names no cause and judges no device. An id the system does not hold answers 404 with the id written out.")
    def get_outage_triage(outage_id: str = out_p):
        o = outage_or_404(outage_id)
        return {**received(o), "calls": calls_of(o), "added_by_the_utility": triage_of(o)}

    @reg(app, "get", "/outages/{outage_id}/triages", "list_outage_triages", "List the triages saved on an outage",
         "Read every triage saved on one outage, oldest first, each with its version number, who wrote it and when, its rows "
         "(finding, what the record shows, source, mark), the likely devices, its proposal and its summary. A saved triage is a "
         "proposal for the control room, not a fact of the outage. With none saved the list is empty and a sentence says so.")
    def list_outage_triages(outage_id: str = out_p):
        o = outage_or_404(outage_id)
        items = o.get("triage_drafts", [])
        return listing(items, outage_id=o["id"], sentence=(f"{len(items)} saved triage(s) on {o['id']}." if items
                                                           else f"No triage is saved on {o['id']}."))

    @reg(app, "post", "/outages/{outage_id}/triages", "save_outage_triage", "Save a triage of an outage (draft)",
         "Save the triage of one outage: rows (finding, what the record shows, source, mark: related, worth a look, checked, "
         "nothing found, disagree, not checked), the likely devices by id, the proposal (for the control room, one likely device; "
         "for the control room, more than one device; for the control room, a single premises) and an optional summary. This is "
         "a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: "
         "the outage's status, device and counts stay as they were, and no device is operated. Refused with 422, and nothing "
         "saved, when no row is sent or a mark or proposal is not one of the choices. An id the system does not hold answers 404.")
    def save_outage_triage(body: OutageTriage, outage_id: str = out_p):
        o = outage_or_404(outage_id)
        v = st.add_draft(o, "triage_drafts", {"outage_id": o["id"], "rows": [r.model_dump() for r in body.rows],
                                              "likely_devices": [x.strip().upper() for x in body.likely_devices],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "outage_id": o["id"], "draft": v,
                "message": f"Triage version {v['version']} is saved on {o['id']} as a draft. The outage itself is unchanged."}

    # ------------------------------------------------------------ notices
    @reg(app, "get", "/outages/{outage_id}/notice-case", "get_outage_notice_case", "Get the whole notice case of an outage",
         "Read the whole notice case of one outage in one call: the outage as recorded, then under added_by_the_utility what the "
         "system worked out. affected: the customers behind the device (or the properties of the water zone off supply) with the "
         "usage points registered for life support or priority, by name. estimates_worked_out: each estimate with when it was "
         "given and the minutes it moved from the one before, and whether that is more than 60 minutes (exactly 60 needs no "
         "update). The notices and phone calls already recorded. rule_measures: one entry for each of NR-1 to NR-6 with whether "
         "it applies and a sentence; NR-1 gives the last day a planned notice may go, the latest working day that leaves 4 "
         "working days after it up to and including the day the work starts, counted with the public holidays of Meridia passed "
         "over, the working days left or the days past, and the standing (a notice on the last day itself is inside the term; the "
         "term is missed once the utility date is past it); NR-2 gives the last time for each life-support call, 30 minutes after "
         "an unplanned start (a call exactly at 30 minutes is within; a call nobody answered does not count), and the minutes from the "
         "start to each call made; NR-3 "
         "says whether a first notice or an update is due; NR-4 gives the next update time when no estimate is held; NR-5 the "
         "priority customers and the bottled water point; NR-6 whether the fault is at one premises. rows: who is to be told, "
         "how, under which rule, the last time to send, the standing (due now, inside the term, term missed, no notice needed, "
         "not stated), the template and a sentence; a life-support or priority customer always has a row of its own, marked no "
         "notice needed once an answered call, or for planned work the written notice, is recorded. NR-3 measures the estimate held "
         "against the one the last notice gave customers. Each row "
         "with a template also gives template_values, the value of every gap of its template worked out by the system (the "
         "premises, or the area in the places a customer knows, such as Mill Cross, Kiln Street and Cooper's Yard, Marlow "
         "Reach; times and dates written out, such as 06:52 on 30 Nov 2026; the work in customer words for a planned "
         "interruption; the next update time for NR-4; the bottled water point for NR-5, empty for electricity), and "
         "template_text_with_the_values, the template's text with those values put in. A row with no template has none. A restored "
         "outage has no rows. Then the notice rules and the templates. The read sends nothing. Saved notices are not part of it: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_outage_notice_case(outage_id: str = out_p):
        return notice_case(outage_or_404(outage_id))

    @reg(app, "get", "/notice-rules", "list_notice_rules", "List the notice rules NR-1 to NR-6",
         "Read the six notice rules in order. Each gives its id, a title, what it applies to, the rule as one sentence, its figure "
         "and unit where it has one, and which way a value exactly on the limit falls. The rules cover electricity and water "
         "outages. The operation judges no outage: the notice case of an outage applies the rules.")
    def list_notice_rules():
        return listing(list(d()["ou_notice_rules"].values()),
                       sentence="The notice rules are NR-1 to NR-6 and nothing else. A matter none of them speaks of is for the "
                                "duty manager to decide.")

    @reg(app, "get", "/notice-templates", "list_notice_templates", "List the notice templates",
         "Read the four notice templates: id, title, the rule each serves, the channel and the text with its gaps in braces, for "
         "example {estimated_restoration}. TPL-U1 an unplanned outage with an estimate; TPL-U2 an unplanned outage with no "
         "estimate (it gives the next update time); TPL-U3 a planned interruption; TPL-U4 a phone call to a life-support or "
         "priority customer. It reads only.")
    def list_notice_templates():
        return listing(list(d()["ou_notice_templates"].values()), sentence="Notice templates: TPL-U1 to TPL-U4.")

    @reg(app, "get", "/outages/{outage_id}/notices", "list_outage_notices", "List the sets of notices saved on an outage",
         "Read every set of notices saved on one outage, oldest first, each with its version number, who wrote it and when, its "
         "rows (who is told, how, the rule, the last time to send, the mark, the template and the text) and its proposal. The "
         "answer also holds each set a duty manager recorded as sent. A saved set is a draft for the duty manager, not a notice "
         "that went out. With nothing saved the list is empty and a sentence says so.")
    def list_outage_notices(outage_id: str = out_p):
        o = outage_or_404(outage_id)
        items = o.get("notice_drafts", [])
        return listing(items, outage_id=o["id"], notice_sets_sent=o.get("notice_sets_sent", []),
                       sentence=(f"{len(items)} saved set(s) of notices on {o['id']}." if items
                                 else f"No set of notices is saved on {o['id']}."))

    @reg(app, "post", "/outages/{outage_id}/notices", "save_outage_notices", "Save the customer notices of an outage (draft)",
         "Save the notices prepared for one outage: one row for each party told (who is told, how, the rule NR-1 to NR-6, the last "
         "time to send, the mark: due now, inside the term, term missed, no notice needed, not stated; the template and the whole "
         "text), then the proposal (for the duty manager to approve and send; for the duty manager, a notice term is missed; for "
         "the duty manager, no area notice is needed) and an optional summary. This is a draft: stored with who wrote it, a time "
         "and a version number, with earlier versions kept, and with the estimate of restoration held at that time. It sends "
         "nothing, tells no customer and changes no status. Refused "
         "with 409, and nothing saved, when the outage is restored: no notice is prepared for a restored outage. Refused with 422, "
         "and nothing saved, when a row marked due now, inside the term or term missed has no text, or when a written notice (a "
         "row with a text under NR-1, NR-3 or NR-4 that is no phone call) is not clearly for one party. The two forms are one "
         "usage point id, alone or with its premises, and the group in the words of the notice case, for example the 410 other "
         "customers behind REC-1211. A group with an id beside it, two ids in one row, and a premises with no id are refused.")
    def save_outage_notices(body: OutageNotices, outage_id: str = out_p):
        o = outage_or_404(outage_id)
        if o["status"] == "restored":
            raise conflict(f"{o['id']} is restored: supply was back on {long_time(o['end'])}. No notice is prepared for a restored "
                           "outage. Nothing was saved.")
        empty = [r.who_is_told for r in body.rows if r.mark in ("due now", "inside the term", "term missed") and not decisions.written(r.notice_text)]
        if empty:
            raise HTTPException(422, "A row marked due now, inside the term or term missed holds the whole text of its notice or "
                                     f"call. No text for: {'; '.join(empty)}. Nothing was saved.")
        unclear = rows_of_no_clear_party(o, body.model_dump()["rows"])
        if unclear:
            raise HTTPException(422, f"{unclear} Nothing was saved.")
        held = {"estimate_held": o["estimates"][-1]["estimated_restoration"]} if o.get("estimates") else {}
        v = st.add_draft(o, "notice_drafts", {"outage_id": o["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary, **held}, body.drafted_by)
        return {"applied": True, "kind": "draft", "outage_id": o["id"], "draft": v,
                "message": f"Version {v['version']} of the notices is saved on {o['id']} as a draft. Nothing was sent."}

    def is_written_notice(r: dict) -> bool:
        return bool(decisions.written(r["notice_text"]) and r["rule_id"] in WRITTEN_RULES and r["template_id"] != "TPL-U4"
                    and "phone" not in r["how"].lower())

    def words_of(text: str) -> list[str]:
        """The words of a text in capitals, each usage point id as one word, with every kind of dash read as a hyphen."""
        text = re.sub(r"(?<=[0-9]),(?=[0-9])", "", re.sub("[\u2010-\u2015\u2212]", "-", text.upper()))
        return re.findall(r"UP-[0-9]+|[^\W_]+", text)

    def party_of(o: dict, who: str) -> str | None:
        """Who a row is for: the id of one usage point, AREA for the group, or none when the words are of neither form."""
        words = words_of(who)
        group = words_of(group_words(o) or "")
        if group:
            short = group[:next(i for i, w in enumerate(group) if w in ("CUSTOMERS", "PROPERTIES")) + 1]
            if words in (group, group[1:], short, short[1:]):
                return AREA
        ids = {w for w in words if w.startswith("UP-")}
        if len(ids) != 1:
            return None
        uid = ids.pop()
        return uid if set(words) <= {uid, *WORDS_OF_ONE_CUSTOMER, *words_of(up(uid).get("premises", ""))} else None

    def rows_of_no_clear_party(o: dict, rows: list[dict]) -> str:
        """The reason a set is refused, empty when every written notice of it is for one customer or for the area."""
        unclear = [r["who_is_told"] for r in rows if is_written_notice(r) and party_of(o, r["who_is_told"]) is None]
        if not unclear:
            return ""
        group = group_words(o)
        return ("Who is told is not clear for: " + "; ".join(f'"{w}"' for w in unclear) + ". A row of a written notice is for one party, in "
                "one of two forms. One customer: one usage point id, alone or with its premises as the system names them, for example "
                "UP-4105 31 Kiln Street. The area: " + (f'"{group}", with no id beside it.' if group else
                f"the group as the notice case words it, and it words none for {o['id']} while no device is named."))

    def written_notices(o: dict, draft: dict) -> list[dict]:
        """The written notices of a saved set, as the outage's record holds a notice: one for each rule and each customer or
        group, however many rows of the set repeat it. A phone call is not one of them."""
        planned = o["kind"] == "planned"
        sent_at = f"{today().isoformat()}T00:00" if planned else last_on_record(o)
        out, held_already = [], set()
        for r in draft["rows"]:
            rid = r["rule_id"]
            if not is_written_notice(r):
                continue
            template, channel = WRITTEN_RULES[rid]
            held = draft.get("estimate_held") if rid == "NR-3" else None
            nxt = o.get("next_update_at")
            what = {"NR-1": f"Written notice of the planned interruption on {long_date(o['start'])}.",
                    "NR-3": f"Notice with the estimate of {clock(held)}." if held else "Notice of the loss of supply.",
                    "NR-4": "Notice with no restoration time" + (f" and the next update at {clock(nxt)}." if nxt else ".")}[rid]
            party = party_of(o, r["who_is_told"])
            if (rid, party) in held_already:
                continue
            held_already.add((rid, party))
            one = party != AREA
            out.append({"sent_at": sent_at, "rule_id": rid, "template_id": r["template_id"] or template,
                        "channel": r["how"] if any(c.isalnum() for c in r["how"]) else channel,
                        "customers": 1 if one else (o.get("customers_affected") or 0) - len(registered_off(o)), "what": what,
                        **({"usage_point_id": party} if one else {}),
                        **({"estimated_restoration": held} if rid == "NR-3" else {})})
        return out

    @reg(app, "post", "/outages/{outage_id}/notices/send", "send_outage_notices",
         "Record that the duty manager approved and sent the notices of an outage (change)",
         "Record that a named duty manager approved one saved set of notices and sent it. This is a change for a named person, "
         "held for the duty manager and not for an agent; the wrapper of Customer Outage Notification calls it only after the duty "
         "manager approves. The simulated utility sends nothing real: it records on the outage which version was sent, by whom, "
         "when, and to which parties. Each written notice of the set, under NR-1, NR-3 or NR-4, is also recorded among the notices "
         "of the outage, so the notice case asks for it no more. A notice to one customer, named by usage point, counts for that "
         "customer only, and two rows under one rule for the same customers are recorded as one notice. The utility has a date and no clock: a notice carries the latest "
         "time on the outage's record, and for planned work the utility date at 00:00. A phone call in the set is not recorded as "
         "made: record_notice_call does that. With no version given, the latest saved version is sent. Refused with 409, and nothing "
         "changed, when the outage is restored, when no set of notices is saved, when no saved set has the version given, when that version is already "
         "recorded as sent, when that version holds no notice to send, when a written notice of it is not clearly for one customer "
         "or for the area, or when every written notice of it is already recorded: the "
         "last notice under the same rule to the same customers, and under NR-3 with the same estimate. Refused with 422, and nothing changed, "
         "when no name of a person is given: blanks are not a name, and neither is agent, AI agent or assistant. It "
         "changes no status and restores nothing.")
    def send_outage_notices(body: SendNotices, outage_id: str = out_p):
        with st.lock:
            o = outage_or_404(outage_id)
            sent_by = decisions.person_named(body.sent_by)
            if not sent_by:
                raise HTTPException(422, "The send holds the name of the duty manager who approved and sent the notices, and no name of "
                                         "a person is given. Nothing was sent or changed.")
            if o["status"] == "restored":
                raise conflict(f"{o['id']} is restored: supply was back on {long_time(o['end'])}. No notice is sent for a restored "
                               "outage. Nothing was sent or changed.")
            drafts = o.get("notice_drafts", [])
            if not drafts:
                raise conflict(f"No set of notices is saved on {o['id']}. The notices are saved as a draft first and the duty manager "
                               "approves them. Nothing was sent or changed.")
            version = body.draft_version or len(drafts)
            if version > len(drafts):
                raise conflict(f"{o['id']} has no saved set of notices with version {version}. Nothing was sent or changed.")
            if any(s["draft_version"] == version for s in o.get("notice_sets_sent", [])):
                raise conflict(f"Version {version} of the notices of {o['id']} is already recorded as sent. Nothing was changed.")
            draft = drafts[version - 1]
            told = [r["who_is_told"] for r in draft["rows"] if decisions.written(r["notice_text"])]
            if not told:
                raise conflict(f"Version {version} of the notices of {o['id']} holds no notice to send. Nothing was sent or changed.")
            unclear = rows_of_no_clear_party(o, draft["rows"])
            if unclear:
                raise conflict(f"{unclear} Nothing was sent or changed.")
            notices = written_notices(o, draft)
            if notices and all(already_told(o, n) for n in notices):
                raise conflict(f"Every written notice of version {version} is already recorded on {o['id']}, for the same rule and the "
                               "same customers" + (", with the same estimate" if any(n["rule_id"] == "NR-3" for n in notices) else "")
                               + ". A phone call is recorded with record_notice_call. Nothing was sent or changed.")
            record = {"draft_version": version, "sent_by": sent_by, "role": "duty manager", "sent_at": now_iso(),
                      "parties_told": told, "notice_count": len(told), "written_notices_recorded": len(notices)}
            o.setdefault("notice_sets_sent", []).append(record)
            o["notices_sent"].extend(notices)
            st.save()
        return {"applied": True, "kind": "change", "outage_id": o["id"], "sent": record,
                "message": (f"Version {version} of the notices of {o['id']} is recorded as sent by {sent_by}: "
                            f"{_plural(len(told), 'notice')}. {_plural(len(notices), 'written notice')} recorded on the outage; a phone "
                            "call is recorded on its own once it is made. Nothing real was sent: the utility is simulated.")}

    # ------------------------------------------------------------ the record of an open outage, kept by the control room
    def still_open(o: dict, what: str) -> None:
        if o["status"] == "restored":
            raise decisions.refused(409, f"{o['id']} is restored: supply was back on {long_time(o['end'])}. {what} is not recorded on a "
                                         "restored outage.")

    def unplanned_only(o: dict, what: str) -> None:
        if o["kind"] == "planned":
            raise decisions.refused(409, f"{o['id']} is planned: its start and end stand in its switching plan. {what} is recorded on "
                                         "an unplanned outage only.")

    def not_too_late(when: str, what: str) -> None:
        if when[:10] > today().isoformat():
            raise decisions.refused(409, f"{what}, {long_time(when)}, is after the utility date {long_date(today().isoformat())}.")

    def not_before(when: str, what: str, first: str, first_words: str) -> None:
        if when < first:
            raise decisions.refused(409, f"{what}, {long_time(when)}, is before {first_words}, {long_time(first)}.")

    def noted(note: str) -> dict:
        return {"note": decisions.written(note)} if decisions.written(note) else {}

    def signed(person: dict, field: str) -> dict:
        """The name under the field the record has for it, then the staff id, the role and the utility date."""
        return {field: person["name"], "staff_id": person["staff_id"], "role": person["role"], "recorded_on": person["on"]}

    @reg(app, "post", "/outages/{outage_id}/restoration-steps", "record_restoration_step",
         "Record customers back on supply in an open outage (change)",
         "Record one restoration step of an open unplanned outage: when, what was done, the customers back by this step alone and the "
         "device. This is a change for a named control room engineer (AU-12), and not for an agent. It operates no device and "
         "changes nothing in the network model. While customers are still off, the outage stays open. When the steps reach the "
         "customers affected, the outage is restored with the time of this step as its end: the timeline then gives the customer "
         "minutes and a post-outage review can be saved. The answer gives the step, the customers back and still off, and the "
         "status. Refused, and nothing changed: with 404 when the outage, the member of staff or the device is not held; with 422 "
         "when a field is missing or not of its form, or the action is blank; with 409 when the person is not a control room "
         "engineer, when the outage is restored or planned, when the number of customers off is not known (no device is named on "
         "the outage), when the device is not on the outage's path or below it, when a step with the same time, action, device and "
         "number of customers is already recorded, when the time is before the start or the last step "
         "or after the utility date, when more customers are given than are still off, and when the last customers would be back "
         "before a call, an estimate or a notice already on the outage's record.")
    def record_restoration_step(body: RestorationStep, outage_id: str = out_p):
        with st.lock:
            o = outage_or_404(outage_id)
            oid = o["id"]
            when = read_time(body.at, "The time of the step")
            action = decisions.needed(body.action, "A step says what was done, and no action is given.").rstrip(".")
            person = decisions.holder(st, body.recorded_by, CONTROL_ROOM)
            still_open(o, "A restoration step")
            unplanned_only(o, "A restoration step")
            affected = o.get("customers_affected")
            if affected is None or (o["service"] == "electricity" and not o.get("device_id")):
                raise decisions.refused(409, f"No device is named on {oid}, so the number of customers off supply is not known. The "
                                             "triage of the outage comes first.")
            device = decisions.written(body.device_id).upper() or None
            if device:
                check_device(o, device)
            steps = o["restoration_steps"]
            if any((s["at"], _flat(s["action"]), s.get("device_id"), s["customers_restored"])
                   == (when, _flat(action), device, body.customers_restored) for s in steps):
                raise decisions.refused(409, f"The step at {long_time(when)}, {action}, with {_plural(body.customers_restored, 'customer')} "
                                             f"back, is already recorded on {oid}. A step is recorded once.")
            not_before(when, "The step", o["start"], f"the start of {oid}")
            if steps:
                not_before(when, "The step", max(s["at"] for s in steps), f"the last step on {oid}")
            not_too_late(when, "The step")
            off = affected - customers_back(o)
            if body.customers_restored > off:
                raise decisions.refused(409, f"{off:,} of the {affected:,} customers of {oid} are still off supply, and the step gives "
                                             "more than that.")
            left = off - body.customers_restored
            if not left:
                not_before(when, "The step that brings the last customers back", last_on_record(o), f"the last entry on the record of {oid}")
            step = {"at": when, "action": action, "device_id": device, "customers_restored": body.customers_restored,
                    **signed(person, "recorded_by"), "device_event_id": None, **noted(body.note)}
            steps.append(step)
            if not left:
                o["status"], o["end"] = "restored", when
            st.save()
        return {"applied": True, "kind": "change", "outage_id": oid, "restoration_step": step, "status": o["status"], "end": o["end"],
                "customers_back": affected - left, "customers_still_off": left,
                "message": (f"The step is recorded on {oid} by {person['name']}: {_plural(body.customers_restored, 'customer')} back at "
                            f"{clock(when)}. " + (f"{left:,} of {affected:,} are still off, and the outage stays open." if left else
                                                  f"All {affected:,} are back, and {oid} is restored on {long_time(when)}."))}

    def check_device(o: dict, device: str) -> None:
        """A step names the outage's main (water), or a device on the path of the outage's device or below it (electricity)."""
        water = o["service"] == "water"
        if device not in (d().get("nw_water_mains", {}) if water else devices()):
            raise decisions.refused(404, f"The network model holds no {'water main' if water else 'device'} with id {device}.")
        if water and device != o.get("main_id"):
            raise decisions.refused(409, f"{device} is not the main of {o['id']}, which is {o.get('main_id') or 'not named'}.")
        if not water and device not in set(upstream_path(d(), o["device_id"])) | set(downstream(d(), o["device_id"])):
            raise decisions.refused(409, f"{device} is not on the path of {o['device_id']}, the device of {o['id']}, or below it.")

    @reg(app, "post", "/outages/{outage_id}/phone-calls", "record_notice_call",
         "Record a phone call to a life-support or priority customer (change)",
         "Record one phone call made about an open outage to a customer registered for life support, or for water to a priority "
         "customer: who was called, when, and whether anyone answered. This is a change for a named control room engineer (AU-12), "
         "and not for an agent. It makes no call. An answered call meets NR-2 or NR-5: the customer's row in the notice case is then "
         "marked no notice needed, and the answer gives the minutes from the start (exactly 30 is within NR-2). A call nobody "
         "answered is recorded and does not meet the rule, so the row stays and a later call can be recorded. For a planned outage "
         "the call is recorded on the day it is made, the utility date. Refused, and nothing changed: with 404 when the outage, the "
         "member of staff or the usage point is not held; with 422 when a field is missing or not of its form; with 409 when the "
         "person is not a control room engineer, when no saved set of notices has the version given, when the outage is restored, "
         "when no device is named on it, when the usage point is not off supply in this outage, when it is registered neither for "
         "life support nor for priority, when an answered call to it is already recorded, when the time is before the start or not "
         "after the last call to it, when the time is after the utility date, and, for a planned outage, when the time is not on the "
         "utility date.")
    def record_notice_call(body: NoticeCall, outage_id: str = out_p):
        with st.lock:
            o = outage_or_404(outage_id)
            oid = o["id"]
            uid = decisions.needed(body.usage_point_id, "A call names the usage point called, and none is given.").upper()
            when = read_time(body.called_at, "The time of the call")
            person = decisions.holder(st, body.called_by, CONTROL_ROOM)
            decisions.saved_draft(o, "notice_drafts", body.draft_version, "set of notices")
            still_open(o, "A phone call")
            u = up(uid)
            if not u:
                raise decisions.refused(404, f"The network model holds no usage point with id {uid}.")
            water, planned = o["service"] == "water", o["kind"] == "planned"
            if not water and not o.get("device_id"):
                raise decisions.refused(409, f"No device is named on {oid}, so who is off supply cannot be told. The triage of the "
                                             "outage comes first.")
            off = o.get("usage_points_off", []) if water else [x["id"] for x in usage_points_behind(d(), o["device_id"])]
            if uid not in off:
                raise decisions.refused(409, f"{uid} ({u['premises']}) is not "
                                             + (f"among the usage points off supply in {oid}." if water else
                                                f"behind {o['device_id']}, the device of {oid}."))
            if uid not in [x["id"] for x in registered_off(o)]:
                raise decisions.refused(409, f"{uid} ({u['premises']}) is registered neither for life support nor for priority, so "
                                             "NR-2 and NR-5 ask for no phone call.")
            made = answered_calls(o).get(uid)
            if made:
                raise decisions.refused(409, f"The phone call to {uid} on {oid} is already recorded, made on {long_time(made['called_at'])}.")
            if planned and when[:10] != today().isoformat():
                raise decisions.refused(409, f"The call, {long_time(when)}, is not on the utility date {long_date(today().isoformat())}. "
                                             "A call about planned work is recorded on the day it is made.")
            if not planned:
                not_before(when, "The call", o["start"], f"the start of {oid}")
            not_too_late(when, "The call")
            earlier = unanswered_at(o, uid)
            if earlier and when <= max(earlier):
                raise decisions.refused(409, f"The call, {long_time(when)}, is not after the last call to {uid} on {oid}, "
                                             f"{long_time(max(earlier))}, which is recorded already.")
            call = {"usage_point_id": uid, "called_at": when, **signed(person, "called_by"), "answered": body.answered,
                    **({"draft_version": body.draft_version} if body.draft_version else {}), **noted(body.note)}
            o["phone_calls"].append(call)
            st.save()
        rule = "NR-5" if water else "NR-2"
        mins = minutes_between(o["start"], when)
        within = None
        if body.answered == "no":
            words = f"Nobody answered, so {rule} is not met and the call is still owed."
        elif water:
            words = "NR-5 is met."
        elif planned:
            last = last_day_to_send(o["start"])
            within = when[:10] <= last
            words = f"NR-2's last day for the call is {long_date(last)}: " + ("the call is inside the term." if within else "the term was missed.")
        else:
            within = mins <= LIFE_SUPPORT_MINUTES
            words = f"That is {from_start(mins)}: " + (
                f"within the {LIFE_SUPPORT_MINUTES} minutes of NR-2." if within else f"later than the {LIFE_SUPPORT_MINUTES} minutes of NR-2.")
        return {"applied": True, "kind": "change", "outage_id": oid, "phone_call": call, "rule_id": rule,
                "minutes_from_the_start": None if planned else mins, "within_the_term": within,
                "message": f"The call to {uid} ({u['premises']}) at {clock(when)} is recorded on {oid} by {person['name']}. {words}"}

    @reg(app, "post", "/outages/{outage_id}/estimates", "set_outage_estimate",
         "Give an estimate of restoration for an open outage (change)",
         "Record an estimate of restoration for an open unplanned outage, with when it is given and, where there is one, the time of "
         "the next update. This is a change for a named control room engineer (AU-12), and not for an agent. Earlier estimates "
         "are kept. It tells no customer: the answer says whether NR-3 asks for a notice. NR-3 asks for one when no notice has given "
         "customers a restoration time, and for an update when the estimate is more than 60 minutes from the one the last notice "
         "gave (exactly 60 needs none). With an estimate held, the area row of the notice case stands under NR-3 "
         "in place of NR-4. Refused, and nothing changed: with 404 when the outage or the member of staff is not held; with 422 when a "
         "field is missing or not of its form; with 409 when the person is not a control room engineer, when the outage is restored "
         "or planned, when the time it is given is before the start, the last estimate or the last restoration step or after the "
         "utility date, when the estimate or the next update is before the time the estimate is given or more than 14 days after it, "
         "and when the same estimate given at the same time is already recorded.")
    def set_outage_estimate(body: NewEstimate, outage_id: str = out_p):
        with st.lock:
            o = outage_or_404(outage_id)
            oid = o["id"]
            estimate = read_time(body.estimated_restoration, "The estimate")
            given = read_time(body.given_at, "The time the estimate is given")
            update = read_time(body.next_update_at, "The time of the next update") if decisions.written(body.next_update_at) else None
            person = decisions.holder(st, body.given_by, CONTROL_ROOM)
            still_open(o, "An estimate")
            unplanned_only(o, "An estimate")
            what = "The time the estimate is given"
            not_before(given, what, o["start"], f"the start of {oid}")
            if o["estimates"]:
                last = o["estimates"][-1]
                not_before(given, what, last["given_at"], f"the last estimate on {oid}")
                if (last["estimated_restoration"], last["given_at"]) == (estimate, given):
                    raise decisions.refused(409, f"The estimate of {clock(estimate)} given at {clock(given)} is already recorded on {oid}.")
            if o["restoration_steps"]:
                not_before(given, what, max(s["at"] for s in o["restoration_steps"]), f"the last restoration step on {oid}")
            not_too_late(given, what)
            for value, name in ((estimate, "The estimate"), (update, "The next update")):
                if value:
                    not_before(value, name, given, "the time the estimate is given")
                    if minutes_between(given, value) > ESTIMATE_DAYS * 24 * 60:
                        raise decisions.refused(409, f"{name}, {long_time(value)}, is more than {ESTIMATE_DAYS} days after the time the "
                                                     f"estimate is given, {long_time(given)}.")
            record = {"estimated_restoration": estimate, "given_at": given, **signed(person, "given_by"), **noted(body.note)}
            o["estimates"].append(record)
            if update:
                o["next_update_at"] = update
            st.save()
            worked = notice_case(o)["added_by_the_utility"]
        nr3 = next(r for r in worked["rule_measures"] if r["rule_id"] == "NR-3")
        moved = worked["estimates_worked_out"][-1]["moved_minutes_from_the_one_before"]
        return {"applied": True, "kind": "change", "outage_id": oid, "estimate": record, "next_update_at": o["next_update_at"],
                "moved_minutes_from_the_one_before": moved, "notice_due": nr3.get("notice_due"),
                "message": (f"The estimate of {clock(estimate)} on {long_date(estimate)}, given at {clock(given)}, is recorded on {oid} by "
                            f"{person['name']}. " + ("" if moved is None else f"It is {moved_words(moved)}. " if not moved else
                                                     f"It is {moved_words(moved)} than the one before. ") + nr3["sentence"] + " No customer was told.")}

    # ------------------------------------------------------------ timeline and review
    @reg(app, "get", "/outages/{outage_id}/timeline", "get_outage_timeline", "Get the timeline of an outage for its review",
         "Read the whole timeline of one outage in one call: the outage as recorded, then under added_by_the_utility what the "
         "system worked out. timeline: every timed event in time order with its time written out, what happened, its source (a "
         "call, a device event, a crew, the outage's estimates, notices or phone calls, or the restoration step's recorder) and "
         "mark_worked_out, recorded or gap, with the gap as a sentence. Device events are those on the outage's device, its path "
         "and the devices below it, from 60 minutes before the start to the end. restoration_steps_worked_out: each step with the "
         "minutes from the start, the customers back, the customer minutes (customers times minutes) and the estimate in force "
         "with the minutes after it. customer_minutes_interrupted: the sum over the steps. minutes_to_the_first_notice: to the first "
         "notice to the area, and empty when none is recorded; a notice to one customer is not counted, and first_notice_sentence says so. "
         "life_support_calls: each life-support (or, for water, priority) customer with the time of the call and the minutes from "
         "the start; for electricity more than 30 minutes is a gap under NR-2 (exactly 30 is not), and no call is a gap. "
         "estimates_against_restoration: each estimate against the time the last customers were back. A step that brings "
         "customers back later than the estimate in force is a gap, with the minutes. The crews with names and minutes from sent "
         "to on site, the cause as the crew recorded it (empty when none, with the sentence that the records name no cause), and "
         "the review format with its sections. For an open outage it refuses nothing: restored is false, a sentence says the "
         "outage is not restored, and the timeline so far is given without customer minutes. Saved reviews are not part of this "
         "read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_outage_timeline(outage_id: str = out_p):
        return timeline_of(outage_or_404(outage_id))

    @reg(app, "get", "/review-format", "get_post_outage_review_format", "Get the post-outage review format",
         "Read the format of a post-outage review: its id, title and sections in order, each with its number, title and what goes "
         "in it. It reads only.")
    def get_post_outage_review_format():
        return next(iter(d()["ou_review_format"].values()))

    @reg(app, "get", "/outages/{outage_id}/reviews", "list_post_outage_reviews", "List the post-outage reviews saved on an outage",
         "Read every post-outage review saved on one outage, oldest first, each with its version number, who wrote it and when, "
         "its rows (time, what happened, source, mark), the review text, its proposal and its summary. A saved review is a draft "
         "for the network operations manager. With none saved the list is empty and a sentence says so.")
    def list_post_outage_reviews(outage_id: str = out_p):
        o = outage_or_404(outage_id)
        items = o.get("review_drafts", [])
        return listing(items, outage_id=o["id"], sentence=(f"{len(items)} saved review(s) on {o['id']}." if items
                                                           else f"No review is saved on {o['id']}."))

    @reg(app, "post", "/outages/{outage_id}/reviews", "save_post_outage_review", "Save a post-outage review (draft)",
         "Save the post-outage review of one restored outage: rows (time, what happened, source, mark: recorded, gap, disagree), "
         "the review text in the sections of the format, the proposal (for the network operations manager, ready for the review "
         "meeting; for the network operations manager, the records name no cause) and an optional summary. This is a draft: "
         "stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else. Refused "
         "with 409, and nothing saved, when the outage is not restored: a review is prepared once it is. Refused with 422 when no "
         "row is sent or a mark or proposal is not one of the choices.")
    def save_post_outage_review(body: PostOutageReview, outage_id: str = out_p):
        o = outage_or_404(outage_id)
        if o["status"] != "restored":
            raise conflict(f"{o['id']} is not restored. A post-outage review is prepared once it is. Nothing was saved.")
        v = st.add_draft(o, "review_drafts", {"outage_id": o["id"], "rows": [r.model_dump() for r in body.rows],
                                              "review_text": body.review_text, "proposal": body.proposal,
                                              "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "outage_id": o["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {o['id']} as a draft. The outage itself is unchanged."}

    decisions.rules_read(app, ctx, KEY, "One change is not among them: send_outage_notices takes the name of the duty manager who "
                                        "approved the notices, and no staff id. ")
    outage_switching.register(app, ctx)
    outage_reliability.register(app, ctx)
    return app
