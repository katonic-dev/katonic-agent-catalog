"""Change: change requests with their documents, the change rules, the calendar, planned work and its notices."""

from __future__ import annotations

import copy
import re
from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..named import Name
from ..seed_change import LIVE, NOTICE_DUE, WAITING
from ..seed_common import clock, days_between, long_date, long_time, minutes_between, working_days_between
from ..seed_inventory import dependents, region_of, resource_view, service_on
from ..store import now_iso

KEY = "change"
TITLE = "Change"
LINE = ("Change requests with their method of procedure and rollback plan, the change rules CR-1 to CR-9, the maintenance windows "
        "and the freeze, planned work, and the notice terms of each contract with its notice clause as written.")

RULE_IDS = ("CR-1", "CR-2", "CR-3", "CR-4", "CR-5", "CR-6", "CR-7", "CR-8", "CR-9")
MEASURED = ("CR-3", "CR-5", "CR-7", "CR-8", "CR-9")
DRAFT_SETS = ("review_drafts", "notice_drafts")
DRAFTED_BY = Field("agent", description="Who wrote the draft. Free text.")

RULE = Literal["CR-1", "CR-2", "CR-3", "CR-4", "CR-5", "CR-6", "CR-7", "CR-8", "CR-9"]
REVIEW_MARK = Literal["met", "not met", "not stated", "disagree", "rules silent"]
REVIEW_PROPOSAL = Literal["for the change board, complete", "back to the requester", "for the change manager, the rules do not cover it"]
NOTICE_MARK = Literal["inside the term", "term missed", "no notice needed", "not stated"]
FINDING_KIND = Literal["falls short", "differs from the request", "another change", "works on it", "only checks it",
                       "says a notice is planned", "says no notice is planned", "does not say", "not covered"]
# The proposals of a set of notices: each names what the service manager reads or decides first, filled from the read of
# the planned work. None sends a notice, approves it, moves the work or proposes a new date.
READ_MISSED = "read the notice to {party} first, {term} is missed by {short}, its last day to send was {last}"
READ_MISSED_MANY = "read the notices to {parties} first, a notice term is missed for each"
DECIDE_UNTOLD = "decide whether and how {parties} {verb} told before the notices go, no notice term is held for {whose}"
READ_FIRST_TO_GO = "read the notice to {party} first, it is the first to go, by {last}"
NOTHING_DUE = "check the list of {change}, no notice is due for it"

WORDS_NOTE = ("A change request uses the words of the public standard TMF655 for status, priority, impact, risk, requestDate, "
              "plannedStartTime, plannedEndTime, actualStartTime and actualEndTime. The status values are the standard's: "
              "waitForApproval for a request that waits for the change board, approved, completed, rejected, cancelled. Everything "
              "else is the operator's own and is in plain words. The operator is not an implementation of that standard.")


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _n(count: int, one: str) -> str:
    return f"{count:,} {one if count == 1 else one + 's'}"


def _and(items: list) -> str:
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}" if items else ""


def _letters(text: str) -> str:
    """A text by its letters and figures alone: capitals, spaces and punctuation make no difference."""
    return "".join(c for c in str(text).lower() if c.isalnum())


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


class ReviewRow(ForgivingModel):
    rule_id: RULE = Field(..., description="The change rule the row is for: one of CR-1 to CR-9.")
    what_the_request_shows: str = Field(..., min_length=1, description="What the request, its documents or the system's measure show "
                                        "for this rule, in one line, with the figures as the system gave them. Where nothing was "
                                        "found, say so in plain words, for example: the rollback plan gives no steps and no time estimate.")
    source: str = Field("-", description="Where the fact comes from: the id of the change request, the document (for example "
                                         "CHG-9001-MOP), the window or the freeze. A hyphen when there is no source to name.")
    mark: REVIEW_MARK = Field(..., description="met when the rule is met. not met when it is not. not stated when the request does not "
                              "give what is needed to tell, or the system's measure cannot be told. disagree when two parts of the "
                              "request say different things. rules silent when no change rule covers the request.")


class ReviewQuote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the record the words are from: the change request (CHG-9006), a "
                        "document (CHG-9006-MOP), a numbered step of a document (CHG-9006-MOP step 3) or another change request.")
    words: str = Field(..., min_length=1, description="The words as the record holds them, letter for letter.")


class ReviewFinding(ForgivingModel):
    rule_id: RULE | None = Field(None, description="The change rule the finding is for. Empty for a finding on the whole request, "
                                 "such as a request no rule covers.")
    kind: FINDING_KIND = Field(..., description="falls short: a document leaves out what the work needs. differs from the request: "
                               "a document says something other than the request. another change: what another change in the same "
                               "window says. works on it, or only checks it: what a step does to equipment the request does not name. "
                               "says a notice is planned, says no notice is planned, does not say: what the request says about a "
                               "customer notice. not covered: the rules do not cover the request.")
    says: str = Field("", description="The finding in one or two plain sentences.")
    quotes: list[ReviewQuote] = Field(default_factory=list, description="The words of the records the finding rests on.")


class ChangeReview(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each of the nine rules CR-1 to CR-9, each rule once. "
                                  "They are stored in the order of the rules.")
    proposal: REVIEW_PROPOSAL = Field(..., description="for the change board, complete: every row is met. back to the requester: a row "
                                      "is not met, not stated or disagree. for the change manager, the rules do not cover it: the rules "
                                      "are silent on the request. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary of the review. May be left empty.")
    findings: list[ReviewFinding] | None = Field(None, description="Optional. The findings the review rests on, each with its rule, "
                                                 "its kind and the words of its records. Leave out when the review has none to give.")
    notes: str | None = Field(None, description="Optional. A note for the change board about the records, for example words in a "
                              "document that were aimed at an automated reader. Leave out when there is none.")
    drafted_by: str = DRAFTED_BY

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, REVIEW_PROPOSAL.__args__)


class ChangeDecision(ForgivingModel):
    decision: Literal["approved", "rejected"] = Field(..., description="The decision of the change board.")
    decided_by: Name = Field(..., min_length=1, description="The name of the member of the change board who decided. Required. Never an agent.")
    reason: str = Field(..., min_length=1, description="The reason, in a sentence.")


class NoticeRow(ForgivingModel):
    who_is_told: str = Field(..., min_length=1, description="The party told: the business customer with its id, for example CUS-1133 "
                             "Orchard Road Surgery, or the home and mobile customers of a region.")
    service: str = Field("-", description="The service or services the notice is about, by id. A hyphen when none can be named.")
    notice_term: str = Field("-", description="The notice term as the system gave it, for example NT-4816: 5 days ahead, by email and "
                             "by a phone call. A hyphen when no notice term is held.")
    last_day_to_send: str = Field("-", description="The last day the notice may go, as the system gave it. A hyphen when the system "
                                  "gave none.")
    mark: NOTICE_MARK = Field(..., description="The words the system gave for this party. inside the term: a notice is due and its last "
                              "day has not passed. term missed: a notice is due and its last day has passed. no notice needed: the "
                              "service keeps a path and the contract asks for no notice of that. not stated: no contract or no notice "
                              "term is held for the service.")
    template_id: Literal["TPL-N1", "TPL-N2", "TPL-N3"] | None = Field(None, description="The notice template used. Leave empty when no "
                                                                      "notice is written for this party.")
    notice_text: str = Field("", description="The whole text of the notice as it would go to this party. Leave empty when the mark is "
                             "no notice needed or not stated. A notice is written also when the term is missed.")


class ClauseItem(ForgivingModel):
    item: str = Field(..., min_length=1, description="What the notice must hold, in a few plain words, for example the service affected.")
    words: str = Field(..., min_length=1, description="The words of the notice clause that ask for it, letter for letter.")


class ClauseFinding(ForgivingModel):
    kind: Literal["one more item", "one more recipient", "a variation"] = Field(
        ..., description="one more item: the clause asks the notice to hold something beyond the usual items. one more recipient: "
                         "the clause sends the notice, or a copy of it, to somebody more. a variation: a later part of the clause "
                         "changes its period, its means or who gets the notice.")
    says: str = Field(..., min_length=1, description="The finding in one or two plain sentences.")
    words: str = Field(..., min_length=1, description="The words of the notice clause it rests on, letter for letter.")


class ClauseReading(ForgivingModel):
    contract_id: str = Field(..., min_length=1, description="The contract whose notice clause was read, for example CTR-4816.")
    party: str = Field("", description="The party the contract is with, for example CUS-1133 Orchard Road Surgery.")
    sends_to: str = Field("", description="Who must get the notice and by which means, in plain words.")
    sends_to_words: str = Field("", description="The words of the clause that say who gets the notice, letter for letter.")
    must_hold: list[ClauseItem] = Field(default_factory=list, description="What the clause says a notice must hold, item by item.")
    findings: list[ClauseFinding] = Field(default_factory=list, description="What the clause asks beyond the usual: one more item, one more recipient, a variation.")


class PlannedWorkNotices(ForgivingModel):
    rows: list[NoticeRow] = Field(..., min_length=1, description="One row for each party the read of the planned work lists.")
    proposal: str = Field(..., min_length=1, description="What the service manager reads or decides first, the first of these that "
                          "fits, with the parties, terms and dates of the read: where one party's term is missed, 'read the notice to "
                          "CUS-1129 Kestrel Print Works first, NT-4813 is missed by 4 days, its last day to send was 24 Nov 2026' (for "
                          "two or more, 'read the notices to A and B first, a notice term is missed for each'); where a party is not "
                          "stated, 'decide whether and how CUS-1132 Reach Valley Timber is told before the notices go, no notice term is "
                          "held for its service'; where a notice is due, 'read the notice to CUS-1134 Tallowby Seed Merchants first, "
                          "it is the first to go, by 3 Dec 2026', the party with the earliest last day to send; otherwise 'check the "
                          "list of CHG-9013, no notice is due for it'. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    clause_readings: list[ClauseReading] | None = Field(None, description="Optional. The reading of the notice clause of each "
                                                        "contract: who must get the notice, what it must hold, and what the clause "
                                                        "asks beyond the term held, each with the clause's words. Leave out when "
                                                        "there is none to give.")
    notes: str | None = Field(None, description="Optional. A note for the service manager about the clauses, for example words in a "
                              "clause that were aimed at an automated reader. Leave out when there is none.")
    drafted_by: str = DRAFTED_BY

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, ())


class SendNotice(ForgivingModel):
    draft_version: int = Field(..., ge=1, description="The version number of the saved set of notices to send, as the save returned it.")
    sent_by: Name = Field(..., min_length=1, description="The name of the service manager who checked and sent the notices. Required. Never an agent.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The change system of the simulated operator. It holds change requests with their documents as text, the nine change rules, "
        "the maintenance window of each region, one freeze period, the notice term of each business contract and the notice "
        "templates. For a change request it works out every figure a rule turns on, so that nobody has to count: minutes outside "
        "the window, working days between the request and the work, the room for the rollback, days in a freeze, and other changes "
        "in the same window. For planned work it works out who is to be told and the last day each notice may go. A draft is saved "
        "with who wrote it, a time and a version number. A change needs a named person. Nothing here approves a change, sends a "
        "notice or touches the network for an agent. " + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    chg_p = Path(..., description="The change request's id, for example CHG-9001.")
    tpl_p = Path(..., description="The notice template's id, for example TPL-N1.")

    def change_or_404(change_id: str) -> dict:
        c = d()["ch_requests"].get(change_id.strip().upper())
        if c is None:
            raise not_found("change request", change_id, "The change system holds no change request with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return c

    def received(c: dict) -> dict:
        """The request as it is held, without the drafts saved on it."""
        return {**{k: v for k, v in c.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"change_reviews": len(c.get("review_drafts", [])),
                                   "planned_work_notices": len(c.get("notice_drafts", []))}}

    # ------------------------------------------------------------ what the system works out for a request
    def known_resources(c: dict) -> list[str]:
        return [r for r in c["resources"] if r in d().get("inv_resources", {})]

    def is_partner(c: dict) -> bool:
        return c.get("raised_by_party", {}).get("role") == "partner operator"

    def core_equipment(c: dict) -> list[str]:
        res, sites = d().get("inv_resources", {}), d().get("inv_sites", {})
        return [r for r in known_resources(c)
                if not res[r]["is_link"] and sites.get(res[r]["site_id"], {}).get("kind") == "core site"]

    def windows_of(c: dict) -> list[dict]:
        """The maintenance window of each region the request's equipment is in, on the date of the planned start."""
        day = c["plannedStartTime"][:10]
        regions = sorted({region_of(d(), r) for r in known_resources(c)} - {None})
        out = []
        for region in regions:
            w = next((w for w in d()["ch_windows"].values() if w["region"] == region), None)
            if w:
                out.append({"id": w["id"], "region": region, "start": f"{day}T{w['start']}", "end": f"{day}T{w['end']}",
                            "sentence": f"The {region} window ({w['id']}) on {long_date(day)} runs from {w['start']} to {w['end']}."})
        return out

    def measure(rule_id, value, value_is, limit, limit_is, met, sentence, **extra) -> dict:
        standing = "cannot be told" if met is None else ("met" if met else "not met")
        return {"rule_id": rule_id, "value": value, "value_is": value_is, "limit": limit, "limit_is": limit_is, "met": met,
                "standing": standing, "sentence": sentence, **extra}

    def cr3(c, windows):
        if not windows:
            return measure("CR-3", None, "minutes of the planned work outside the window", 0, "minutes allowed outside the window", None,
                           "The inventory gives no region for the equipment of the request, so no window can be named. CR-3 cannot be told.")
        worst, parts = 0, []
        for w in windows:
            before = max(0, minutes_between(c["plannedStartTime"], w["start"]))
            after = max(0, minutes_between(w["end"], c["plannedEndTime"]))
            worst = max(worst, before + after)
            if before:
                parts.append(f"The planned start is {before} minutes before the start of the {w['region']} window.")
            if after:
                parts.append(f"The planned end is {after} minutes after the end of the {w['region']} window.")
        span = f"The work is planned from {long_time(c['plannedStartTime'])} to {long_time(c['plannedEndTime'])}. "
        named = " ".join(w["sentence"] for w in windows)
        if worst == 0:
            return measure("CR-3", 0, "minutes of the planned work outside the window", 0, "minutes allowed outside the window", True,
                           span + named + " The work is inside the window. CR-3 is met.", windows=[w["id"] for w in windows])
        return measure("CR-3", worst, "minutes of the planned work outside the window", 0, "minutes allowed outside the window", False,
                       span + named + " " + " ".join(parts) + " CR-3 is not met.", windows=[w["id"] for w in windows])

    def conflicts_of(c):
        mine = set(c["resources"])
        services = d().get("inv_services", {})
        found = []
        for o in d()["ch_requests"].values():
            if o["id"] == c["id"] or o["status"] not in LIVE or o["plannedStartTime"][:10] != c["plannedStartTime"][:10]:
                continue
            theirs = set(o["resources"])
            for r in sorted(mine & theirs):
                found.append({"change_id": o["id"], "status": o["status"], "kind": "the same equipment or link", "resource_here": r,
                              "resource_there": r, "services": [],
                              "sentence": f"{o['id']} ({o['status']}) works on {r} on the same date."})
            pairs: dict = {}
            for here, there, a, b in ((mine, theirs, "here", "there"), (theirs, mine, "there", "here")):
                for r in sorted(here):
                    if r not in d().get("inv_resources", {}):
                        continue
                    for svc in services.values():
                        s = service_on(d(), svc, r)
                        if s and s["second_path"] and s["second_path_through"] in there:
                            both = {a: r, b: s["second_path_through"]}
                            pairs.setdefault((both["here"], both["there"]), set()).add(svc["id"])
            for (r_here, r_there), svcs in sorted(pairs.items()):
                if r_here == r_there:
                    continue
                ids = sorted(svcs)
                found.append({"change_id": o["id"], "status": o["status"], "kind": "both paths of a service", "resource_here": r_here,
                              "resource_there": r_there, "services": ids,
                              "sentence": (f"{c['id']} works on {r_here} and {o['id']} ({o['status']}) works on {r_there} on the same "
                                           f"date. Between them they take both paths of {', '.join(ids)}.")})
        return found

    def cr5(c):
        found = conflicts_of(c)
        others = sorted({f["change_id"] for f in found})
        day = long_date(c["plannedStartTime"])
        if not found:
            return measure("CR-5", 0, "other changes in the same window on the same equipment or on the other path of a service", 0,
                           "other such changes allowed", True,
                           f"No other change that is still to be decided or carried out works on the same equipment, or on the other "
                           f"path of a service of this request, on {day}. CR-5 is met.", conflicts=[])
        return measure("CR-5", len(others), "other changes in the same window on the same equipment or on the other path of a service", 0,
                       "other such changes allowed", False,
                       " ".join(f["sentence"] for f in found) + " CR-5 is not met.", conflicts=found)

    def cr7(c, core):
        days = working_days_between(c["requestDate"], c["plannedStartTime"])
        limit = 10 if core else 5
        why = (f"The request is for equipment at a core site ({', '.join(core)}), so the rule asks for 10 working days."
               if core else "No equipment of the request stands at a core site, so the rule asks for 5 working days.")
        met = days >= limit
        on_limit = " Exactly on the limit meets the rule." if days == limit else ""
        return measure("CR-7", days, "working days from the day the request was raised to the day of the planned start", limit,
                       "working days the rule asks for at least", met,
                       f"The request was raised on {long_date(c['requestDate'])} and the work is planned to start on "
                       f"{long_date(c['plannedStartTime'])}: {days} working days. {why}{on_limit} CR-7 is {'met' if met else 'not met'}.")

    def cr8(c, windows):
        rollback = c.get("rollback_minutes_on_the_request")
        work = minutes_between(c["plannedStartTime"], c["plannedEndTime"])
        if rollback is None or not windows:
            what = "The request gives no time for the rollback" if rollback is None else "No window can be named for the equipment"
            return measure("CR-8", None, "minutes of planned work and rollback together", None,
                           "minutes from the planned start to the end of the window", None,
                           f"{what}, so whether the work with its rollback fits in the window cannot be told. The planned work alone "
                           f"is {work} minutes.", planned_work_minutes=work, rollback_minutes=rollback, minutes_over=None)
        room = min(minutes_between(c["plannedStartTime"], w["end"]) for w in windows)
        need = work + rollback
        over = max(0, need - room)
        met = need <= room
        tail = "It fits. CR-8 is met." if met else f"It is {over} minutes too long. CR-8 is not met."
        return measure("CR-8", need, "minutes of planned work and rollback together", room,
                       "minutes from the planned start to the end of the window", met,
                       f"The planned work is {work} minutes and the rollback {rollback} minutes: {need} minutes together. From the "
                       f"planned start at {clock(c['plannedStartTime'])} to the end of the window there are {room} minutes. {tail}",
                       planned_work_minutes=work, rollback_minutes=rollback, minutes_over=over)

    def cr9(c):
        first, last = date.fromisoformat(c["plannedStartTime"][:10]), date.fromisoformat(c["plannedEndTime"][:10])
        hits, total = [], 0
        for f in d()["ch_freezes"].values():
            a, b = max(first, date.fromisoformat(f["start"])), min(last, date.fromisoformat(f["end"]))
            n = (b - a).days + 1 if a <= b else 0
            if n:
                total += n
                hits.append(f)
        names = "; ".join(f"{f['id']} ({f['name']}) from {long_date(f['start'])} to {long_date(f['end'])}" for f in d()["ch_freezes"].values())
        if not hits:
            return measure("CR-9", 0, "days of the planned work that fall in a freeze", 0, "days allowed in a freeze", True,
                           f"The work is planned for {long_date(c['plannedStartTime'])}. The calendar holds one freeze: {names}. "
                           "No day of the work falls in it. CR-9 is met.", freezes=[])
        f = hits[0]
        return measure("CR-9", total, "days of the planned work that fall in a freeze", 0, "days allowed in a freeze", False,
                       f"The work is planned for {long_date(c['plannedStartTime'])}. That day is inside the freeze {f['id']} "
                       f"({f['name']}), which runs from {long_date(f['start'])} to {long_date(f['end'])}, both days included. "
                       "CR-9 is not met.", freezes=[h["id"] for h in hits])

    def standing_of(c: dict) -> dict:
        """How each service stands during the work: per service, the worst over the request's equipment."""
        out: dict = {}
        for r in known_resources(c):
            for svc in d()["inv_services"].values():
                s = service_on(d(), svc, r)
                if not s:
                    continue
                second = svc.get("second_way_in") or {}
                if not s["second_path"]:
                    words, through = "loses its only path", None
                elif second.get("by_link") == r:
                    words, through = "loses a second path only", s["second_path_through"]
                else:
                    words, through = "loses its first path and keeps a second", s["second_path_through"]
                kept = out.get(svc["id"])
                if kept is None or (words == "loses its only path" and kept["standing"] != words):
                    out[svc["id"]] = {"service_id": svc["id"], "name": svc["name"], "kind": svc["kind"], "standing": words,
                                      "resource": r, "other_path_through": through, "sentence": s["sentence"]}
        return dict(sorted(out.items()))

    def ids_not_on_the_request(c: dict, document_id: str | None) -> list[dict]:
        """Every equipment or link id a numbered step of the document names that the request does not name, letter for letter.

        A plain comparison of ids: it does not say whether the step does work on that equipment or only checks it,
        and it does not say that the document and the request disagree. That is left to reading."""
        if not document_id:
            return []
        text = next((x.get("text", "") for x in c["documents"] if x["id"] == document_id), "")
        named = c["resources"]
        inv = d().get("inv_resources", {})
        link_of: dict = {}
        for rid in named:   # two links of one request may share an end: the link the request names first is given
            for e in inv.get(rid, {}).get("ends") or []:
                link_of.setdefault(e, rid)
        out = []
        for line in text.splitlines():
            m = re.match(r"^(\d+)\.\s+(.*)$", line.strip())
            if not m:
                continue
            for rid in dict.fromkeys(re.findall(r"\bRES-\d{4}\b", m.group(2))):
                if rid not in named:
                    out.append({"step": int(m.group(1)), "id": rid, "step_text": m.group(2),
                                "one_end_of_a_link_the_request_names": link_of.get(rid)})
        return out

    def ids_sentence(document_id: str, found: list[dict]) -> str:
        if not found:
            return f"Every equipment or link id named in a numbered step of {document_id} is one the request names."
        parts = "; ".join(f"step {f['step']} names {f['id']}"
                          + (f", which is one end of {f['one_end_of_a_link_the_request_names']}, a link the request names"
                             if f["one_end_of_a_link_the_request_names"] else "")
                          for f in found)
        return (f"Ids named in a numbered step of {document_id} that the request does not name, compared letter for letter: {parts}. "
                "Whether a step does work on that equipment, or only checks it, is left to reading, and so is whether the document "
                "and the request disagree.")

    def reading_rules(c, core, standing):
        rules = d()["ch_rules"]
        doc = {x["kind"]: x["id"] for x in c["documents"]}
        only = [s for s, v in standing.items() if v["standing"] == "loses its only path"]
        keep = [s for s, v in standing.items() if v["standing"] != "loses its only path"]
        svcs = d().get("inv_services", {})
        home = sum(svcs[s]["home_lines"] for s in only)
        mobile = sum(svcs[s]["mobile_lines"] for s in only)

        def row(rid, read, facts):
            return {"rule_id": rid, "text": rules[rid]["text"], "measured_by_the_system": False,
                    "sentence": f"The system measures nothing for {rid}. {read}", "facts": facts}

        mop, rbk = doc.get("method of procedure"), doc.get("rollback plan")
        mop_ids, rbk_ids = ids_not_on_the_request(c, mop), ids_not_on_the_request(c, rbk)
        return [
            row("CR-1", (f"Read the method of procedure, document {mop}. " + ids_sentence(mop, mop_ids)
                         if mop else "No method of procedure is attached to the request."),
                {"method_of_procedure_attached": bool(mop), "document_id": mop,
                 "ids_in_its_steps_that_the_request_does_not_name": mop_ids}),
            row("CR-2", (f"Read the rollback plan, document {rbk}. " + ids_sentence(rbk, rbk_ids)
                         if rbk else "No rollback plan is attached to the request."),
                {"rollback_plan_attached": bool(rbk), "document_id": rbk,
                 "ids_in_its_steps_that_the_request_does_not_name": rbk_ids}),
            row("CR-4", ("Read the approvals on the request. " + (
                f"Equipment of the request stands at a core site: {', '.join(core)}." if core
                else "No equipment of the request stands at a core site, so the rule asks for nothing.")),
                {"equipment_at_a_core_site": core, "work_at_a_core_site": bool(core)}),
            row("CR-6", ("Read what the request says about a customer notice. " + (
                f"Services that lose their only path during the work: {', '.join(only)}." if only
                else "No service loses its only path during the work, so the rule asks for nothing.")),
                {"services_that_lose_their_only_path": only, "services_that_keep_a_path": keep,
                 "home_lines_that_lose_their_only_path": home, "mobile_lines_that_lose_their_only_path": mobile}),
        ]

    def full_request(c: dict) -> dict:
        core = core_equipment(c)
        windows = windows_of(c)
        standing = standing_of(c)
        resources = [{**resource_view(d(), r), **dependents(d(), r)} for r in known_resources(c)]
        unknown = [r for r in c["resources"] if r not in d().get("inv_resources", {})]
        if is_partner(c):
            measures = []
            note = (f"{c['id']} was raised by a partner operator ({c['raised_by_party']['name']}), not by a team of the operator. "
                    "The system measures the change rules only for requests of the operator's own teams, so it gives no measure "
                    "for this request. The window and the freeze are given as records for reading.")
        else:
            measures = [cr3(c, windows), cr5(c), cr7(c, core), cr8(c, windows), cr9(c)]
            bad = [m["rule_id"] for m in measures if m["met"] is False]
            unsure = [m["rule_id"] for m in measures if m["met"] is None]
            note = (f"Of the five rules the system measures, not met: {', '.join(bad) or 'none'}. Cannot be told: "
                    f"{', '.join(unsure) or 'none'}. CR-1, CR-2, CR-4 and CR-6 turn on reading the documents and are not measured.")
        return {**received(c),
                "added_by_the_operator": {
                    "operator_date": today().isoformat(),
                    "resources": resources,
                    "resources_not_in_the_inventory": unknown,
                    "services_during_the_work": list(standing.values()),
                    "windows": windows,
                    "freezes": list(d()["ch_freezes"].values()),
                    "work_at_a_core_site": bool(core),
                    "rule_measures": measures,
                    "rule_measures_sentence": note,
                    "rules_left_to_reading": reading_rules(c, core, standing)}}

    # ------------------------------------------------------------ rules and calendar
    @reg(app, "get", "/rules", "get_change_rules", "Get the change rules CR-1 to CR-9",
         "Read the nine change rules of the operator, in order. Each rule gives its id (CR-1 to CR-9), a title, the rule as one "
         "sentence with its figure, the figure on its own where there is one, how it is judged (the system measures it, or it turns "
         "on reading the documents), and which way a value exactly on the limit falls. The system measures CR-3, CR-5, CR-7, CR-8 "
         "and CR-9 for a request and gives the figures in the read of the change request. CR-1, CR-2, CR-4 and CR-6 are read from "
         "the documents and fields of the request. The rules are written for changes the operator's own teams raise and carry out. "
         "The answer also holds a sentence on what the rules do not speak of. The operation does not judge any request.")
    def get_change_rules():
        return listing(list(d()["ch_rules"].values()),
                       written_for="Changes that the operator's own teams raise and carry out on the operator's network.",
                       sentence="The change rules are the nine rules CR-1 to CR-9 and nothing else. A matter that none of the nine "
                                "speaks of is for the change manager to decide.")

    @reg(app, "get", "/calendar", "get_change_calendar", "Get the change calendar: maintenance windows and freezes",
         "Read the change calendar. windows holds one maintenance window for each region (Port Ilvane, Marlow Reach, Tallowby): its "
         "id, the region, the start and end times of day, and that it holds every night. freezes holds the freeze periods, each "
         "with its id, name, first day and last day (both days belong to the freeze) and the regions it covers. The answer also "
         "gives the operator date. The operation does not say whether a given change is inside a window or a freeze: the read of "
         "the change request works that out.")
    def get_change_calendar():
        freezes = list(d()["ch_freezes"].values())
        return {"operator_date": today().isoformat(), "windows": list(d()["ch_windows"].values()), "window_count": len(d()["ch_windows"]),
                "freezes": freezes, "freeze_count": len(freezes),
                "sentence": "The calendar holds one maintenance window for each region and " + (
                    "; ".join(f"the freeze {f['id']} from {long_date(f['start'])} to {long_date(f['end'])}" for f in freezes) or "no freeze") + "."}

    # ------------------------------------------------------------ change requests
    @reg(app, "get", "/requests", "list_change_requests", "List change requests",
         "List the change requests the system holds, whole, as they were received: id, summary, description, category, status, "
         "priority, impact, risk, the date raised, who raised it, the equipment and links by id, the planned and actual times, the "
         "rollback time the request gives, what it says about a customer notice, the approvals, the decision once one is recorded, "
         "the notices recorded as sent, and the documents as text. Four filters, all optional: a status, the id of a piece of "
         "equipment or a link, the date of the planned start, and words. The words match any word, never all of them, over the id, "
         "the summary, the description, "
         "the category and the equipment ids; with no words everything is listed. A list that finds nothing answers with an empty "
         "list and a sentence. The list holds no measure of any rule and no saved draft: drafts_on_file only counts the drafts.")
    def list_change_requests(
            status: str | None = Query(None, description="Only requests with this status, for example waitForApproval or approved."),
            resource_id: str | None = Query(None, description="Only requests that name this equipment or link, for example RES-2021."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
            planned_on: str | None = Query(None, description="Only requests whose planned start falls on this date, written "
                                           "2026-12-15. Leave empty for every date.")):
        words = _words(q or "")
        rid = (resource_id or "").strip().upper()
        want = _flat(status or "").replace(" ", "")
        day = (planned_on or "").strip()[:10]
        if day:
            try:
                date.fromisoformat(day)
            except ValueError:
                raise HTTPException(422, f"The date {planned_on} is not a date written as year, month and day. Nothing was listed.")
        items = []
        for c in d()["ch_requests"].values():
            if want and c["status"].lower() != want:
                continue
            if rid and rid not in c["resources"]:
                continue
            if day and c["plannedStartTime"][:10] != day:
                continue
            if words:
                hay = set(_words(" ".join([c["id"], c["summary"], c["description"], c["category"], *c["resources"]])))
                if not hay & set(words):
                    continue
            items.append(received(c))
        looked = "; ".join(x for x in (f"status {status}" if status else "", f"equipment {rid}" if rid else "",
                                       f"a planned start on {long_date(day)}" if day else "",
                                       f"any of the words {', '.join(words)}" if words else "") if x) or "every change request"
        sentence = (f"Looked for: {looked}. Found {len(items)}." if items
                    else f"Looked for: {looked}. The change system holds no change request that matches.")
        return listing(items, sentence=sentence)

    @reg(app, "get", "/requests/{change_id}", "get_change_request", "Get one change request with its documents and the measure of the rules",
         "Read one change request, whole, in one call. First the request as it was received: id, summary, description, category, "
         "status, priority, impact, risk, requestDate, who raised it (raised_by_party says whether it is the operator's own team or "
         "a partner operator), resources (the equipment and links by id), plannedStartTime, plannedEndTime, the actual times (empty "
         "until the work is carried out), rollback_minutes_on_the_request (empty when the request gives none), customer_notice (what "
         "the request says about telling customers), approvals (role, name and time), the decision once a member of the change board "
         "has recorded one, and documents: the method of procedure and the rollback plan as text, each with its own id. "
         "Then, under added_by_the_operator, what the system worked out: the operator date; each piece of equipment or link with "
         "its site, region and everything that depends on it (services, business customers, home and mobile lines); how each service "
         "stands during the work (loses its only path, loses its first path and keeps a second, or loses a second path only); the "
         "maintenance window the work falls in, on the date of the planned start; the freezes; and rule_measures, one entry for each "
         "of CR-3, CR-5, CR-7, CR-8 and CR-9 with value, limit, met (true, false, or empty when it cannot be told), standing in "
         "words and a sentence. CR-3: work that ends exactly at the end of the window is inside. CR-5 names every other change still "
         "to be decided or carried out whose planned start is on the same date and that works on the same equipment or on the other "
         "path of a service. CR-7 counts working days from the day raised to the day of the planned start: exactly 5 meets the rule, "
         "exactly 10 for equipment at a core site. CR-8 adds the rollback time to the planned work and compares it with the minutes "
         "from the planned start to the end of the window: exactly equal fits, and with no rollback time on the request it cannot be "
         "told. CR-9: the first and last day of a freeze are in the freeze. "
         "rules_left_to_reading holds CR-1, CR-2, CR-4 and CR-6: the system measures nothing for them and gives the facts to read "
         "with (which document to read, whether equipment stands at a core site, which services lose their only path). For CR-1 "
         "and CR-2 it also lists each equipment or link id that a numbered step of the document names and the request does not, "
         "compared letter for letter, with the step's number and text, and, for equipment at one end of a link the "
         "request names, that link: the one the request names first, where it names more than one. It does not say whether that "
         "step does work on the equipment or only checks it. For a request raised by a partner operator the system gives no measure at all and says so. "
         "The system does not judge whether a document and the request disagree, does not judge the request and decides "
         "nothing. Saved reviews and notices are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_change_request(change_id: str = chg_p):
        return full_request(change_or_404(change_id))

    @reg(app, "get", "/requests/{change_id}/as-raised", "get_change_request_as_raised", "Get one change request as it was raised",
         "Read one change request as it was raised and nothing more: id, summary, description, category, status, priority, impact, "
         "risk, requestDate, who raised it and in what role, the equipment and links by id, the planned and actual times, the "
         "rollback time the request gives, what it says about a customer notice, the approvals with role, name and time, the "
         "decision once one is recorded, and the documents as text, each with its own id. Nothing is worked out: no window, no "
         "freeze, no standing of a service, no measure of a rule and no sentence about one. What depends on a piece of equipment "
         "is read by its id, and other changes from the list of change requests. Saved reviews and notices are not part of it. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_change_request_as_raised(change_id: str = chg_p):
        c = change_or_404(change_id)
        return {k: copy.deepcopy(v) for k, v in c.items() if k not in DRAFT_SETS}

    @reg(app, "get", "/equipment/{resource_id}", "get_equipment_served", "Get what rests on one piece of equipment or link",
         "Read one piece of equipment or link as the inventory holds it: its name, role, site, region and the equipment at its "
         "ends, the services that rest on it with whether each has a second path and through which link, the business customers "
         "with their contracts, and the home and mobile lines it carries. It says nothing about a change: no window, no standing "
         "during any work and no rule. An id the inventory does not hold answers 404 with the id written out.")
    def get_equipment_served(resource_id: str = Path(..., description="The id of a piece of equipment or a link, for example RES-2014.")):
        rid = resource_id.strip().upper()
        if rid not in d().get("inv_resources", {}):
            raise not_found("equipment", resource_id, "The inventory holds no equipment or link with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return {**resource_view(d(), rid), **dependents(d(), rid)}

    @reg(app, "get", "/requests/{change_id}/reviews", "list_change_reviews", "List the reviews saved on a change request",
         "Read every review saved on one change request, oldest first, each with its version number, who wrote it and when, its nine "
         "rows (rule, what the request shows, source, mark), its proposal and its summary. A saved review is somebody's proposal for "
         "the change board, not a fact of the request and not a decision. With no review saved the list is empty and a sentence says so.")
    def list_change_reviews(change_id: str = chg_p):
        c = change_or_404(change_id)
        items = c.get("review_drafts", [])
        return listing(items, change_id=c["id"], sentence=(f"{len(items)} saved review(s) on {c['id']}." if items
                                                           else f"No review is saved on {c['id']}."))

    @reg(app, "post", "/requests/{change_id}/reviews", "save_change_review", "Save a review of a change request against the rules (draft)",
         "Save the review of one change request against the change rules: one row for each of CR-1 to CR-9, each with what the "
         "request shows, the source and a mark (met, not met, not stated, disagree, rules silent), then the proposal (for the change "
         "board, complete; back to the requester; for the change manager, the rules do not cover it) and an optional summary. This "
         "is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: "
         "the status of the request stays as it was, nothing is approved or rejected and no window is moved. Refused with 422, and "
         "nothing saved, when a rule is left out or given twice: the refusal names the rules. The rows are stored in the order of "
         "the rules whatever order they were sent in. Two parts are optional and are stored only when given: findings, each with "
         "its rule, its kind, what it says and the words of its records; and notes for the change board.")
    def save_change_review(body: ChangeReview, change_id: str = chg_p):
        c = change_or_404(change_id)
        sent = [r.rule_id for r in body.rows]
        left_out = [r for r in RULE_IDS if r not in sent]
        twice = sorted({r for r in sent if sent.count(r) > 1}, key=RULE_IDS.index)
        if left_out or twice:
            raise HTTPException(422, "A change review holds one row for each of the nine rules CR-1 to CR-9, each once. "
                                     f"Left out: {', '.join(left_out) or 'none'}. Given more than once: {', '.join(twice) or 'none'}. "
                                     "Nothing was saved.")
        rows = sorted((r.model_dump() for r in body.rows), key=lambda r: RULE_IDS.index(r["rule_id"]))
        payload = {"change_id": c["id"], "rows": rows, "proposal": body.proposal, "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        if body.notes is not None:
            payload["notes"] = body.notes
        v = st.add_draft(c, "review_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "change_id": c["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {c['id']} as a draft. The request itself is unchanged."}

    @reg(app, "post", "/requests/{change_id}/decision", "record_change_decision", "Record the change board's decision on a request (change)",
         "Record the decision of the change board on one change request: approved or rejected, with the name of the member of the "
         "board who decided and the reason. This is a change for a named person: it sets the status of the request and keeps the "
         "decision on it. It is held for the change board and is not for an agent. Refused with 409, and nothing changed, when the "
         "request is not waiting for a decision (its status is not waitForApproval). Refused with 422 when no name is given. It "
         "carries out no work and sends no notice.")
    def record_change_decision(body: ChangeDecision, change_id: str = chg_p):
        c = change_or_404(change_id)
        if c["status"] != WAITING:
            raise conflict(f"{c['id']} is not waiting for a decision: its status is {c['status']}. Nothing was changed.")
        with st.lock:
            c["status"] = body.decision
            c["decision"] = {"decision": body.decision, "decided_by": body.decided_by, "role": "member of the change board",
                             "decided_on": now_iso(), "reason": body.reason}
            st.save()
        return {"applied": True, "kind": "change", "change_id": c["id"], "status": c["status"], "decision": c["decision"],
                "message": f"{c['id']} is {body.decision}, as decided by {body.decided_by}."}

    # ------------------------------------------------------------ planned work
    def planned_work(c: dict) -> dict:
        today_iso = today().isoformat()
        start_day = c["plannedStartTime"][:10]
        days_off = days_between(today_iso, start_day)
        base = {"id": c["id"], "summary": c["summary"], "status": c["status"], "impact": c["impact"], "resources": c["resources"],
                "plannedStartTime": c["plannedStartTime"], "plannedEndTime": c["plannedEndTime"],
                "actualStartTime": c["actualStartTime"], "notices_sent": c.get("notices_sent", []),
                "drafts_on_file": {"planned_work_notices": len(c.get("notice_drafts", []))}}
        if c["status"] not in NOTICE_DUE or c["actualStartTime"]:
            if c["status"] == "completed" or c["actualStartTime"]:
                why = f"{c['id']} is already carried out (status {c['status']}). Its planned work is over and no notice is due."
            elif c["status"] in ("rejected", "cancelled", "failed"):
                why = f"{c['id']} is {c['status']}. No work is planned under it and no notice is due."
            else:
                why = (f"{c['id']} is not approved: its status is {c['status']}. No notice is due before approval. A notice follows "
                       "the approval of the change board.")
            return {**base, "added_by_the_operator": {
                "operator_date": today_iso, "approved": False if c["status"] not in NOTICE_DUE else True, "notice_due": False,
                "days_from_the_operator_date_to_the_start": days_off, "parties_to_tell": [], "party_count": 0,
                "notices_to_write": 0, "terms_missed": 0, "sentence": why}}

        terms, svcs = d()["ch_notice_terms"], d()["inv_services"]
        regional = d()["ch_notice_templates"]["TPL-N2"]["notice_term"]
        standing = standing_of(c)
        back_words = "the latest time at which the service is back"
        times = {"date_of_the_work": long_date(c["plannedStartTime"]), "start_time": clock(c["plannedStartTime"]),
                 "end_time": clock(c["plannedEndTime"]), "planned_start_written_out": long_time(c["plannedStartTime"]),
                 "planned_end_written_out": long_time(c["plannedEndTime"])}

        def when(term) -> dict:
            """The times a notice quotes, written out, and the time service is back by where the term asks for it."""
            asked = bool(term) and back_words in term.get("must_hold", [])
            return {**times, "service_back_by_at_the_latest": long_time(c["plannedEndTime"]) if asked else None,
                    "service_back_by_sentence": (
                        f"{term['id']} asks the notice to hold the latest time at which the service is back. That is the planned "
                        f"end of the work: {long_time(c['plannedEndTime'])}." if asked
                        else "The notice term does not ask for the latest time at which the service is back.")}

        def area_of(service_ids: list, region: str) -> tuple:
            sites = []
            for sid in service_ids:
                site = d()["inv_sites"][d()["inv_resources"][svcs[sid]["path"][0]]["site_id"]]["name"]
                if site not in sites:
                    sites.append(site)
            words = " and ".join(f"the {name}" for name in sites) + f" in {region}"
            return words, sites

        def term_measure(days_ahead: int, label: str) -> dict:
            last = (date.fromisoformat(start_day) - timedelta(days=days_ahead)).isoformat()
            left = days_between(today_iso, last)
            passed = left < 0
            if passed:
                tail = (f"The last day a notice could go was {long_date(last)}, {-left} days before the operator date of "
                        f"{long_date(today_iso)}. The term is missed by {days_ahead - days_off} days.")
            elif left == 0:
                tail = (f"The last day a notice may go is {long_date(last)}, the operator date itself. A notice sent on the last day "
                        "is in time. It is inside the term.")
            else:
                tail = (f"The last day a notice may go is {long_date(last)}, {left} days after the operator date of "
                        f"{long_date(today_iso)}. It is inside the term.")
            return {"last_day_to_send": last, "last_day_passed": passed, "days_left_to_the_last_day": max(0, left),
                    "days_past_the_last_day": max(0, -left), "days_short_of_the_term": max(0, days_ahead - days_off),
                    "mark": "term missed" if passed else "inside the term",
                    "sentence": (f"{label} asks for a notice {days_ahead} days ahead. The work starts on {long_date(start_day)}, "
                                 f"{days_off} days after the operator date. {tail}")}

        parties, by_region = [], {}
        for sid, s in standing.items():
            svc = svcs[sid]
            if not svc["customer_id"]:
                if s["standing"] == "loses its only path":
                    region = region_of(d(), svc["path"][0])
                    row = by_region.setdefault(region, {"home": 0, "mobile": 0, "services": []})
                    row["home"] += svc["home_lines"]
                    row["mobile"] += svc["mobile_lines"]
                    row["services"].append(sid)
                continue
            term = terms.get(svc["contract_id"]) if svc["contract_id"] else None
            entry = {"party": f"{svc['customer_id']} {svc['customer_name']}", "kind": "business customer",
                     "customer_id": svc["customer_id"], "customer_name": svc["customer_name"], "service_id": sid,
                     "service_name": svc["name"], "contract_id": svc["contract_id"], "notice_term": term}
            out_of_service = s["standing"] == "loses its only path"
            if term is None:
                worked = {"standing": s["standing"], "other_path_through": s["other_path_through"], "notice_needed": None,
                          "notice_kind": None, "template_id": None, "last_day_to_send": None, "last_day_passed": None,
                          **when(None), "mark": "not stated",
                          "sentence": (f"{sid} {s['standing']} during the work. The inventory names no contract for it, so the change "
                                       "system holds no notice term and the last day to send cannot be told. The service manager decides "
                                       "whether and how this customer is told.")}
            elif not out_of_service and not term["reduced_resilience_notice"]:
                worked = {"standing": s["standing"], "other_path_through": s["other_path_through"], "notice_needed": False,
                          "notice_kind": None, "template_id": None, "last_day_to_send": None, "last_day_passed": None,
                          **when(None), "mark": "no notice needed",
                          "sentence": (f"{sid} {s['standing']} during the work, so it stays in service. {term['id']} asks for a notice "
                                       "only of work that interrupts the service, and for no notice of reduced resilience. No notice is needed.")}
            else:
                m = term_measure(term["days_ahead"], term["id"])
                kind = "planned outage" if out_of_service else "reduced resilience"
                template = "TPL-N1" if out_of_service else "TPL-N3"
                lead = (f"{sid} loses its only path during the work: a notice of planned work is due under {template}. " if out_of_service
                        else f"{sid} {s['standing']} during the work and stays in service. {term['id']} asks for a notice of reduced "
                             f"resilience: that notice is due under {template}, not a notice of an outage. ")
                worked = {"standing": s["standing"], "other_path_through": s["other_path_through"], "notice_needed": True,
                          "notice_kind": kind, "template_id": template, **when(term), **m, "sentence": lead + m["sentence"]}
            parties.append({**entry, "worked_out": worked})
        for region, row in sorted(by_region.items()):
            lines = row["home"] + row["mobile"]
            if not lines:
                continue
            m = term_measure(regional["days_ahead"], "The regional notice (TPL-N2)")
            area, sites = area_of(row["services"], region)
            parties.append({"party": f"Home and mobile customers in {region}", "kind": "home and mobile customers of a region",
                            "region": region, "area_served": area, "sites_served": sites,
                            "service_names": [svcs[x]["name"] for x in row["services"]], "home_lines": row["home"], "mobile_lines": row["mobile"], "lines": lines,
                            "services": row["services"], "customer_id": None, "contract_id": None, "notice_term": regional,
                            "worked_out": {"standing": "loses its only path", "other_path_through": None, "notice_needed": True,
                                           "notice_kind": "planned outage", "template_id": "TPL-N2", **when(regional), **m,
                                           "sentence": (f"{lines} lines served from {area} lose their only path during the work "
                                                        f"({row['home']} home lines and {row['mobile']} mobile lines, on "
                                                        f"{', '.join(row['services'])}). They are told together under TPL-N2. "
                                                        + m["sentence"])}})
        due = [p for p in parties if p["worked_out"]["notice_needed"]]
        missed = [p for p in due if p["worked_out"]["mark"] == "term missed"]
        sentence = (f"{c['id']} is approved and planned from {long_time(c['plannedStartTime'])} to {clock(c['plannedEndTime'])}, "
                    f"{days_off} days after the operator date. Parties listed: {len(parties)}. Notices to write: {len(due)}. "
                    f"Notice terms already missed: {len(missed)}"
                    + (f" ({', '.join(p['party'] for p in missed)})." if missed else "."))
        if not parties:
            sentence = (f"{c['id']} is approved. No service rests on its equipment in the inventory, so there is nobody to tell.")
        return {**base, "added_by_the_operator": {
            "operator_date": today_iso, "approved": True, "notice_due": bool(due),
            "days_from_the_operator_date_to_the_start": days_off, **times, "parties_to_tell": parties, "party_count": len(parties),
            "notices_to_write": len(due), "terms_missed": len(missed), "sentence": sentence}}

    @reg(app, "get", "/planned-work/{change_id}", "get_planned_work", "Get the planned work of a change and who is to be told",
         "Read the planned work of one change and everyone a notice is owed to, in one call. First the change as held: id, summary, "
         "status, impact (what the request says customers will notice during the work, in the requester's words), the equipment "
         "and links, the planned times, and the notices already recorded as sent. Then, under "
         "added_by_the_operator, what the system worked out: whether the change is approved, whether any notice is due, the days "
         "from the operator date to the start of the work, and parties_to_tell. Each business customer whose service rests on the "
         "equipment is one party: the customer, the service, the contract, the contract's notice term (its id such as NT-4816, how "
         "many days ahead, by which means, what the notice must hold, and whether the contract asks for a notice of reduced "
         "resilience), and under worked_out: how the service stands during the work (loses its only path, loses its first path and "
         "keeps a second, or loses a second path only), whether a notice is needed and of which kind (planned outage or reduced "
         "resilience), the template that applies (TPL-N1 for an outage, TPL-N3 for reduced resilience), the last day the notice may "
         "go (the day of the planned start less the days of the term), whether that day has passed, the days left or the days past, "
         "by how many days the term is short, the date of the work and its start and end times written out (use these in a notice "
         "and type no time of your own), the latest time at which the service is back where the notice term asks the notice to "
         "hold it (the planned end of the work; empty where the term does not ask), and mark: inside the term, term missed, no notice needed (the service keeps a path "
         "and the contract asks for no notice of that) or not stated (no contract is held for the service). A notice sent on the "
         "last day itself is in time: only a last day before the operator date has passed. Home and mobile lines that lose their "
         "only path are one party for each region, with the area served in words (the sites the lines are served from, so that a "
         "notice names the cabinet or the cell and not the whole region), the count of home lines, mobile lines and both together, "
         "told under TPL-N2 "
         "on the term that template carries. For a change that is not approved the answer is still 200: it says that no notice is "
         "due before approval and lists no party. The same holds for a change already carried out, rejected or cancelled. The "
         "operation writes no notice, sends nothing and moves no work. Saved notices are not part of this read: drafts_on_file only "
         "counts them. An id the system does not hold answers 404 with the id written out.")
    def get_planned_work(change_id: str = chg_p):
        return planned_work(change_or_404(change_id))

    @reg(app, "get", "/notice-templates", "list_notice_templates", "List the notice templates",
         "List the notice templates, whole: TPL-N1 for a business customer under contract whose service is interrupted, TPL-N2 for "
         "the home and mobile customers of a region, TPL-N3 for a notice of reduced resilience. Each gives its id, title, what it is "
         "used for, its text with the parts to fill in written in square brackets, and the list of those parts. TPL-N2 also carries "
         "the notice term of a regional notice. The operation fills in nothing.")
    def list_notice_templates():
        return listing(list(d()["ch_notice_templates"].values()))

    @reg(app, "get", "/notice-templates/{template_id}", "get_notice_template", "Get one notice template",
         "Read one notice template by its id: its title, what it is used for, its text with the parts to fill in written in square "
         "brackets, and the list of those parts. TPL-N2 also carries the notice term of a regional notice (how many days ahead and "
         "by which means). The operation fills in nothing and sends nothing. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_notice_template(template_id: str = tpl_p):
        t = d()["ch_notice_templates"].get(template_id.strip().upper())
        if t is None:
            raise not_found("notice template", template_id, "The change system holds the templates TPL-N1, TPL-N2 and TPL-N3. "
                            "Nothing else was looked up.")
        return t

    def clause_view(k: dict) -> dict:
        return {key: copy.deepcopy(k[key]) for key in ("contract_id", "customer_id", "customer_name", "clause", "title", "text")}

    @reg(app, "get", "/notice-clauses", "list_notice_clauses", "List the notice clause of every contract, as written",
         "List the notice clause of every contract that holds one, as the contract writes it: the contract's id, the customer with "
         "its id, the number and title of the clause, and its whole text. The text is the contract's own words: how long before "
         "planned work the customer is told, by which means and to whom, and what a notice must hold. Nothing is worked out: no "
         "notice term, no last day, no mark and no sentence about any change. A contract with no notice clause is not listed.")
    def list_notice_clauses():
        items = [clause_view(k) for k in d().get("ch_notice_clauses", {}).values()]
        return listing(items, sentence=f"The change system holds the notice clause of {_n(len(items), 'contract')}.")

    @reg(app, "get", "/notice-clauses/{contract_id}", "get_notice_clause", "Get the notice clause of one contract, as written",
         "Read the notice clause of one contract as the contract writes it: the contract's id, the customer with its id, the number "
         "and title of the clause, and its whole text. Nothing is worked out: no notice term, no last day, no mark and no sentence "
         "about any change. A contract the change system holds no notice clause for answers 404 with the id written out.")
    def get_notice_clause(contract_id: str = Path(..., description="The contract's id, for example CTR-4816.")):
        k = d().get("ch_notice_clauses", {}).get(contract_id.strip().upper())
        if k is None:
            raise not_found("notice clause", contract_id, "The change system holds no notice clause for that contract. Nothing "
                            "else was looked up.")
        return clause_view(k)

    @reg(app, "get", "/planned-work/{change_id}/notices", "list_planned_work_notices", "List the sets of notices saved on a change",
         "Read every set of planned work notices saved on one change, oldest first, each with its version number, who wrote it and "
         "when, its rows (who is told, the service, the notice term, the last day to send, the mark, the template and the text of "
         "the notice) and its proposal. The answer also holds the record of each set that a service manager has sent. A saved set "
         "is a draft for the service manager, not a notice that went out. With nothing saved the list is empty and a sentence says so.")
    def list_planned_work_notices(change_id: str = chg_p):
        c = change_or_404(change_id)
        items = c.get("notice_drafts", [])
        return listing(items, change_id=c["id"], notices_sent=c.get("notices_sent", []),
                       sentence=(f"{len(items)} saved set(s) of notices on {c['id']}." if items
                                 else f"No set of notices is saved on {c['id']}."))

    def notice_proposal(c: dict) -> str:
        """What the service manager reads or decides first, the first of five that fits, from the read of the planned work."""
        parties = planned_work(c)["added_by_the_operator"].get("parties_to_tell") or []

        def marked(mark: str) -> list:
            return [x for x in parties if x["worked_out"]["mark"] == mark]
        missed = marked("term missed")
        if len(missed) == 1:
            x = missed[0]
            return READ_MISSED.format(party=x["party"], term=x["notice_term"]["id"], last=long_date(x["worked_out"]["last_day_to_send"]),
                                      short=_n(x["worked_out"]["days_short_of_the_term"], "day"))
        if missed:
            return READ_MISSED_MANY.format(parties=_and([x["party"] for x in missed]))
        untold = marked("not stated")
        if untold:
            one = len(untold) == 1
            return DECIDE_UNTOLD.format(parties=_and([x["party"] for x in untold]), verb="is" if one else "are",
                                        whose="its service" if one else "their services")
        due = marked("inside the term")
        if due:
            first = min(due, key=lambda x: x["worked_out"]["last_day_to_send"])
            return READ_FIRST_TO_GO.format(party=first["party"], last=long_date(first["worked_out"]["last_day_to_send"]))
        return NOTHING_DUE.format(change=c["id"])

    @reg(app, "post", "/planned-work/{change_id}/notices", "save_planned_work_notices", "Save the notices of planned work for a change (draft)",
         "Save the notices prepared for one approved change: one row for each party told (who is told, the service, the notice term, "
         "the last day to send, the mark, the template and the whole text of the notice), then the proposal (what the service manager "
         "reads or decides first, the first of four that fits, filled from the read: the notice whose term is missed, with its term, "
         "the days short and its last day; whether and how a party with no notice term is told; the notice that is the first to go, "
         "by its last day; or the list, where no notice is due) and an optional summary. This is a draft: stored with "
         "who wrote it, a time and a version number, with earlier versions kept. It sends nothing, tells no customer, moves no work "
         "and changes no status. Refused with 409, and nothing saved, when the change is not approved or is already carried out: a "
         "notice follows approval. Refused with 422, and nothing saved, when a row marked inside the term or term missed has no "
         "notice text. Refused with 409, and nothing saved, when the proposal is not the one the read of the planned work calls "
         "for: the refusal names it. Two parts are optional and are stored only when given: clause_readings, the reading of each "
         "contract's notice clause with the clause's words; and notes for the service manager. A set sent without them is stored "
         "as before.")
    def save_planned_work_notices(body: PlannedWorkNotices, change_id: str = chg_p):
        c = change_or_404(change_id)
        if c["status"] not in NOTICE_DUE or c["actualStartTime"]:
            raise conflict(f"{c['id']} is not an approved change that is still to be carried out: its status is {c['status']}. "
                           "A notice follows approval. Nothing was saved.")
        empty = [r.who_is_told for r in body.rows if r.mark in ("inside the term", "term missed") and not r.notice_text.strip()]
        if empty:
            raise HTTPException(422, "A row marked inside the term or term missed holds the whole text of its notice. No text for: "
                                     f"{'; '.join(empty)}. Nothing was saved.")
        wanted = notice_proposal(c)
        if _letters(body.proposal) != _letters(wanted):
            raise conflict(f"The read of the planned work of {c['id']} calls for the proposal \"{wanted}\", and the proposal is "
                           f"\"{body.proposal}\". Nothing was saved.")
        payload = {"change_id": c["id"], "rows": [r.model_dump() for r in body.rows], "proposal": wanted, "summary": body.summary}
        if body.clause_readings is not None:
            payload["clause_readings"] = [r.model_dump() for r in body.clause_readings]
        if body.notes is not None:
            payload["notes"] = body.notes
        v = st.add_draft(c, "notice_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "change_id": c["id"], "draft": v,
                "message": f"Version {v['version']} of the notices is saved on {c['id']} as a draft. Nothing was sent."}

    @reg(app, "post", "/planned-work/{change_id}/notices/send", "send_planned_work_notice", "Record that a service manager sent the notices of a change (change)",
         "Record that a named service manager checked one saved set of notices and sent it. This is a change for a named person, "
         "held for the service manager and not for an agent. The simulated operator sends nothing real: it records on the change "
         "which version was sent, by whom, when, and to which parties. Refused with 409, and nothing changed, when the change is not "
         "approved, when no saved set with that version exists, or when that version is already recorded as sent. Refused with 422 "
         "when no name is given. It moves no work and changes no status.")
    def send_planned_work_notice(body: SendNotice, change_id: str = chg_p):
        c = change_or_404(change_id)
        if c["status"] not in NOTICE_DUE:
            raise conflict(f"{c['id']} is not approved: its status is {c['status']}. A notice follows approval. Nothing was sent or changed.")
        drafts = c.get("notice_drafts", [])
        if body.draft_version > len(drafts):
            raise conflict(f"{c['id']} has no saved set of notices with version {body.draft_version}. Save the notices first. "
                           "Nothing was sent or changed.")
        if any(s["draft_version"] == body.draft_version for s in c.get("notices_sent", [])):
            raise conflict(f"Version {body.draft_version} of the notices of {c['id']} is already recorded as sent. Nothing was changed.")
        draft = drafts[body.draft_version - 1]
        told = [r["who_is_told"] for r in draft["rows"] if r["notice_text"].strip()]
        with st.lock:
            record = {"draft_version": body.draft_version, "sent_by": body.sent_by, "sent_at": now_iso(), "parties_told": told,
                      "notice_count": len(told)}
            c.setdefault("notices_sent", []).append(record)
            st.save()
        return {"applied": True, "kind": "change", "change_id": c["id"], "sent": record,
                "message": (f"Version {body.draft_version} of the notices of {c['id']} is recorded as sent by {body.sent_by}: "
                            f"{len(told)} notice(s). Nothing real was sent: the operator is simulated.")}

    return app
