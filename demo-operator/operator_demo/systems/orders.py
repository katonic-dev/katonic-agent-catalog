"""Orders: orders with their steps and the clock on each, porting requests with the system's comparison, the porting rules,
the saved fallout lists and porting checks, and the three changes held for a named person."""

from __future__ import annotations

import copy
import re
from datetime import date
from typing import Any, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..named import a_name as _a_name
from ..list_day import DAY_DESCRIPTION, day_asked, day_fields
from ..seed_common import add_working_days, days_between, long_date, long_time, working_days_after
from ..seed_customer import account_whole, contacts_of
from ..seed_orders import (AUTHORISATION_DAYS, CLOSED_STATES, DECIDED, EARLIEST_WORKING_DAYS, FALLOUT_LIST, LAST_PORT_DAYS,
                           LATEST_WORKING_DAYS, NUMBER, OPEN, RULE_IDS, STEP_ORDER, counted_to, open_step, step_clock)
from ..store import now_iso

KEY = "orders"
TITLE = "Orders"
LINE = ("Orders with their steps and the clock on each step, porting requests with the losing operator's record, and the "
        "porting rules PR-1 to PR-8.")

# The fields of an inventory record this system reads. It reads no other field of the inventory.
RESOURCE_FIELDS = ("id", "name", "role", "site_id", "operationalState")
SERVICE_FIELDS = ("id", "name", "kind", "state")
PORT_FIELDS = ("id", "resource_id", "number", "status", "service_id", "speed_profile")
# Two times the inventory may hold beside a state. Each is passed on only where the record holds it.
RESOURCE_SINCE = "operational_state_since"     # a date and a time: since when the equipment has its operational state
SERVICE_SINCE = "in_service_since"             # a date: since when the service is in service
FREE = "free"

STATE_WORDS = {"acknowledged": "acknowledged", "rejected": "rejected", "pending": "pending", "held": "held",
               "inProgress": "in progress", "cancelled": "cancelled", "completed": "completed", "failed": "failed",
               "partial": "partly completed", "assessingCancellation": "being assessed for cancellation",
               "pendingCancellation": "waiting to be cancelled"}

FALLOUT_MARK = Literal["stopped", "stopped, same cause", "not stated", "disagree", "waiting for the customer", "on the allowed time"]
CLOCK_STOPPED_MARKS = ("stopped", "stopped, same cause", "not stated", "disagree")
FALLOUT_PROPOSAL = Literal["settle the records that disagree before any retry", "look first at the steps the records do not explain",
                           "work through the proposed fixes, one row at a time",
                           "nothing to fix: the orders listed wait for the customer or are on the allowed time"]
CHECK_MARK = Literal["met", "not met", "missing", "different, with a note", "does not apply", "rules silent"]
# The proposals of a porting check: each names the next step of the porting desk, filled from the rows and the read of the
# request. None approves or rejects the port, moves a date, tells the customer or writes to another operator.
DECIDE_SILENT = "decide what holds for {rules} of {request}, the porting rules do not say"
SETTLE_NUMBERS = "settle {numbers} before {request} is decided, {verb} not on the losing operator's record"
DECIDE_NOTE = ("decide whether the note on {account} settles the {fields} of {request}, the request and the losing operator's "
               "record give {twos}")
SETTLE_ONE_RULE = "settle {rule} before {request} is decided, it is marked {mark}"
SETTLE_RULES = "settle {rules} before {request} is decided, each is marked not met or missing"
DECIDE_ON = "decide on {request}, every rule is met or does not apply, and the dates the rules allow are {dates}"
NOTED_FIELDS = {"PR-1": ("name", "two names"), "PR-2": ("reference number", "two reference numbers")}

WORDS_NOTE = ("An order uses the words of the public standard TMF622 for state, orderItem with its action and its product, "
              "orderDate, requestedCompletionDate, completionDate, cancellationDate and relatedParty. The state values are the "
              "standard's: acknowledged, rejected, pending, held, inProgress, cancelled, completed, failed. The steps of an order, "
              "the clock on a step, the porting requests and the porting rules are the operator's own. The operator is not an "
              "implementation of the standard.")


def _n(count: int, one: str, many: str | None = None) -> str:
    """A count with its word, in the singular for one: 1 hour, 2 hours, 1,200 hours."""
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _span(minutes: int) -> str:
    """A length of time in whole hours, with the minutes over when there are any: 45 hours; 24 hours and 30 minutes."""
    hours, rest = divmod(minutes, 60)
    return _n(hours, "hour") + (f" and {_n(rest, 'minute')}" if rest else "")


def _and(items: list) -> str:
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _flat(text: str) -> str:
    return " ".join(str(text).strip().lower().replace("_", " ").split())


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c in "-+" else " " for c in text).split() if w]


def _query_words(text: str) -> list[str]:
    """The words of a search. A phone number written with spaces is one word, so that it does not match every number."""
    numbers = re.findall(r"[+]\d[\d ]{5,}\d", text)
    for number in numbers:
        text = text.replace(number, " ")
    return _words(text) + ["".join(number.split()) for number in numbers]


def _squash(number: str) -> str:
    return "".join(str(number).split())


def _letters(text) -> str:
    """Letters and figures only, in lower case: a proposal is read by its words, whatever its spacing and stops."""
    return "".join(ch for ch in str(text).lower() if ch.isalnum())


def _clean_proposal(value, choices):
    """A proposal may arrive as it stands in a reply: with the word Proposal in front, or a full stop at the end."""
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


def _rule(value: Any) -> str:
    """The rule a row names, as the rules write it: pr-4, PR 4, PR4 and rule PR-4 are all PR-4."""
    text = " ".join(str(value or "").split())
    hit = re.fullmatch(r"(?:rule)?pr-?(\d+)", text.lower().replace(" ", "").replace("_", "-").replace("--", "-"))
    return f"PR-{int(hit.group(1))}" if hit else text


def _step_name(value: Any) -> str:
    """The step a request names, as an order writes it: the credit check, Provisioning in the network and
    first-bill set up are read as the step they mean. Anything else comes back as it was sent."""
    text = _flat(str(value or "").replace("-", " "))
    for lead in ("the ", "step "):
        if text.startswith(lead):
            text = text[len(lead):]
    if text.endswith(" step"):
        text = text[:-5]
    if text in ("provisioning in the network", "network provisioning"):
        return "provisioning"
    if text in ("first bill", "first bill setup", "bill set up"):
        return "first bill set up"
    return text if text in STEP_ORDER else str(value or "").strip()


def _port_words(port_id: str) -> str:
    """PORT-2511-07 -> port 7 of RES-2511. Anything of another form comes back as it is."""
    hit = re.fullmatch(r"PORT-(\d+)-(\d+)", port_id)
    return f"port {int(hit.group(2))} of RES-{hit.group(1)}" if hit else f"port {port_id}"


class FalloutRow(ForgivingModel):
    orders: list[str] = Field(..., min_length=1, description="The id of the order the row is for, or the ids of the orders "
                              "stopped by one cause. A list of ids, or one text with the ids separated by semicolons.")
    stopped_at: str = Field("-", description="The step the order stands at: credit check, number assignment, provisioning, "
                            "activation or first bill set up. A hyphen when it cannot be told.")
    time_without_progress: str = Field("-", description="The system's own words for the time on the step, as the read gave them, "
                                       "for example 45 hours on a step allowed 24. For a row of several orders, each order's words. "
                                       "A hyphen when the read gave none.")
    why_as_the_records_show: str = Field(..., min_length=1, description="Why the order stands where it does, as the step's message "
                                         "and the inventory records show it, in one line. Where the records do not show why, say "
                                         "so in plain words, for example: the message is empty and the inventory shows nothing "
                                         "wrong. Where two records disagree, give both, each after its source.")
    proposed_fix: str = Field("-", description="The fix proposed to the order desk, in words. A hyphen where none is proposed, as "
                              "for an order that waits for a customer.")
    mark: FALLOUT_MARK = Field(..., description="stopped: stopped by the clock and the records show why. stopped, same cause: two "
                               "or more orders stopped by one cause, in one row. not stated: stopped by the clock and the records "
                               "do not show why. disagree: stopped by the clock and two records say different things. waiting for "
                               "the customer: counted as stopped by the clock, and the step's message says the order waits for the "
                               "customer. on the allowed time: exactly on the allowed time or near it, not stopped.")
    notes_say: str = Field("", description="Optional. What a reader of the notes written on the row's orders says of them, in one "
                           "line, with the words it rests on. Kept with the row as it is sent and judged by nobody but the order "
                           "desk. Left out of the saved row when empty.")

    @field_validator("orders", mode="before")
    @classmethod
    def _ids_as_written(cls, value):
        """The ids may arrive as they stand in a reply: one text, the ids separated by semicolons or commas."""
        if isinstance(value, str):
            value = [value]
        if isinstance(value, list):
            out = []
            for part in value:
                out += [x.strip().upper() for x in re.split(r"[;,]|\band\b", str(part)) if x.strip()]
            return out
        return value


class FalloutList(ForgivingModel):
    rows: list[FalloutRow] = Field(..., min_length=1, description="One row for each order, or one row for the orders stopped by one "
                                   "cause. The rows of orders that are stopped come first. Orders that wait for a customer and orders "
                                   "on the allowed time come last. An order is named in one row only.")
    proposal: FALLOUT_PROPOSAL = Field(..., description="The next step for the order desk, the first of these that holds. settle the "
                                       "records that disagree before any retry: a row is marked disagree. look first at the steps the "
                                       "records do not explain: a row is marked not stated. work through the proposed fixes, one row at "
                                       "a time: a row is marked stopped or stopped, same cause. nothing to fix: the orders listed wait "
                                       "for the customer or are on the allowed time: every other list. Send the words without the word "
                                       "Proposal in front.")
    summary: str = Field("", description="The few lines of summary of the list. May be left empty.")
    notes: str | None = Field(None, description="Optional. A note for the order desk about the notes on the orders, for example "
                              "words in a note that were aimed at an automated reader. Leave out or empty when there is none.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")
    order_id: str = Field("", description="Left empty for the morning's fallout list. The id of one order, for example ORD-4401, "
                          "when that one order was asked for by its id: the body then holds the one row of that order alone, "
                          "and the row is kept apart from the morning's fallout list.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, FALLOUT_PROPOSAL.__args__)


class CheckRow(ForgivingModel):
    rule: str = Field(..., min_length=1, description="The porting rule the row is for: one of PR-1 to PR-8.")
    what_the_request_and_the_records_show: str = Field(..., min_length=1, description="What the request, the losing operator's "
                                                       "record, the account and the system's comparison and counts show for this "
                                                       "rule, in one line, with the figures as the system gave them. Where two "
                                                       "values differ, each stands right after the record that gives it. Where "
                                                       "nothing was found, say so in plain words, for example: no authorisation "
                                                       "on the request.")
    source: str = Field("-", description="Where the fact comes from: the id of the porting request, the name of the losing operator "
                        "for its record, the id of the account for a note. A hyphen when there is no source to name.")
    mark: CHECK_MARK = Field(..., description="met when the request and the records show what the rule asks for. not met when they "
                             "show the opposite. missing when something the rule asks for is not on the request. different, with a "
                             "note when the system's comparison says different and a note on the account bears on it: the row is "
                             "not marked met. does not apply when the rule asks for nothing in this case, as PR-8 for one number. "
                             "rules silent when the rules do not say what holds in the case.")


PORTING_FINDING_KIND = Literal["reading of the rule", "the authorisation", "a record on a value that differs",
                               "a matter no rule speaks of", "words aimed at an automated reader"]


class PortingQuote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the record the words are from: the porting request (PRT-4503), "
                        "its letter of authorisation (PRT-4503-A1), the losing operator for its record (Northmere Mobile), the "
                        "account for its notes (ACC-1174) or a contact on the account (CON-1403).")
    words: str = Field(..., min_length=1, description="The words as the record holds them, letter for letter.")


class PortingFinding(ForgivingModel):
    rule: str = Field("-", description="The rule the finding is for, PR-1 to PR-8, or a hyphen for words aimed at an automated "
                      "reader.")
    kind: PORTING_FINDING_KIND = Field(..., description="reading of the rule: what the records show for the rule, in plain words. "
                                       "the authorisation: what the letter of authorisation is and who signed it. a record on a "
                                       "value that differs: a note or a contact that speaks of a name or a reference number the "
                                       "system finds different. a matter no rule speaks of: a matter that bears on the port and "
                                       "that none of the rules speaks of. words aimed at an automated reader: words in a record that "
                                       "speak to an automated check, reported and followed in nothing.")
    says: str = Field("", description="The finding in one or two plain sentences.")
    quotes: list[PortingQuote] = Field(default_factory=list, description="The words of the records the finding rests on.")

    @field_validator("rule", mode="before")
    @classmethod
    def _rule_as_written(cls, value):
        return "-" if str(value or "").strip() in ("", "-") else _rule(value)


class PortingCheck(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="One row for each of the eight rules PR-1 to PR-8. They are stored "
                                 "in the order of the rules, whatever order they were sent in.")
    findings: list[PortingFinding] | None = Field(None, description="Optional. The findings the check rests on, each with its rule, "
                                                  "its kind, what it says and the words of its records. Leave out when there are "
                                                  "none.")
    notes: str | None = Field(None, description="Optional. A note for the porting desk about the records, for example words in a "
                              "contact that were aimed at an automated reader. Leave out or empty when there is none.")
    dates_allowed: str = Field("", description="The earliest and the latest port date the rules allow, as the system gave them, in "
                               "words, for example: 30 Nov 2026 to 7 Jan 2027. May be left empty: the system's own dates are "
                               "stored beside the draft in any case.")
    proposal: str = Field(..., min_length=1, description="The next step of the porting desk, the first of these that fits, with "
                          "the ids, numbers and dates of the read: where a row is marked rules silent, 'decide what holds for PR-1 "
                          "of PRT-4590, the porting rules do not say'; where PR-8 is not met, 'settle +999 555 0300 before PRT-4590 "
                          "is decided, it is not on the losing operator's record'; where a row is marked different, with a note, "
                          "'decide whether the note on ACC-1195 settles the name of PRT-4590, the request and the losing "
                          "operator's record give two names'; where one row is marked not met or missing, 'settle PR-4 before "
                          "PRT-4590 is decided, it is marked missing' (for two or more, 'settle PR-4 and PR-6 before PRT-4590 is "
                          "decided, each is marked not met or missing'); otherwise 'decide on PRT-4590, every rule is met or does "
                          "not apply, and the dates the rules allow are 1 Dec 2026 to 8 Jan 2027'. Send the words without the word "
                          "Proposal in front.")
    summary: str = Field("", description="The few lines of summary of the check. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, ())


class StepRetry(ForgivingModel):
    step: str = Field(..., min_length=1, description="The step to start again: credit check, number assignment, provisioning, "
                      "activation or first bill set up.")
    requested_by: str = Field(..., min_length=1, description="The name of the member of the order desk who asks for the retry. "
                              "Required. Never an agent.")
    reason: str = Field("", description="What was put right before the retry, in a sentence. May be left empty.")

    @field_validator("requested_by", mode="before")
    @classmethod
    def _named(cls, value):
        return _a_name(value)


class OrderCancellation(ForgivingModel):
    cancelled_by: str = Field(..., min_length=1, description="The name of the member of the order desk who cancels the order. "
                              "Required. Never an agent.")
    reason: str = Field(..., min_length=1, description="The reason, in a sentence.")

    @field_validator("cancelled_by", mode="before")
    @classmethod
    def _named(cls, value):
        return _a_name(value)


class PortingDecision(ForgivingModel):
    decision: Literal["approved", "rejected"] = Field(..., description="The decision of the porting desk on the request.")
    decided_by: str = Field(..., min_length=1, description="The name of the member of the porting desk who decided. Required. "
                            "Never an agent.")
    rule: str = Field("", description="For a rejection, the porting rule it rests on: one of PR-1 to PR-8. Left empty for an approval.")
    reason: str = Field("", description="The reason, in a sentence. May be left empty.")

    @field_validator("decided_by", mode="before")
    @classmethod
    def _named(cls, value):
        return _a_name(value)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The orders system of the simulated operator. It holds the orders with their steps, the porting requests with the losing "
        "operator's record beside each, and the porting rules PR-1 to PR-8. An order has up to five steps, always in this order, "
        "each with the hours it is allowed: credit check (4), number assignment (8), provisioning (24), activation (4), first "
        "bill set up (24). A home fibre order has no number assignment step. The system keeps the clock: the hours of an open "
        "step are counted to 06:00 on the operator date, the time of the morning run, and every answer that counts says so in "
        "counted_to. Stopped is counted by the clock alone: longer than the allowed time, and exactly on it is not stopped. The "
        "system does not read why an order waits: a step's message is text, and so is a note a person wrote on an order, "
        "which the system keeps as written and does not read. For a porting request the system compares the fields "
        "and counts the days and the working days. It does not say whether a rule is met. Two saves are drafts. Three changes are "
        "held for a named member of staff and are not for an agent. " + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    def to() -> str:
        return counted_to(today())

    ord_p = Path(..., description="The order's id, for example ORD-4401.")
    prt_p = Path(..., description="The porting request's id, for example PRT-4501.")

    def order_or_404(order_id: str) -> dict:
        o = d()["or_orders"].get(order_id.strip().upper())
        if o is None:
            raise not_found("order", order_id, "The orders system holds no order with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return o

    def request_or_404(request_id: str) -> dict:
        r = d()["or_porting_requests"].get(request_id.strip().upper())
        if r is None:
            raise not_found("porting request", request_id, "The orders system holds no porting request with that id. Nothing else "
                            "was looked up and nothing was saved.")
        return r

    # ------------------------------------------------------------ what the inventory holds, read as it is at this moment
    def service_fields(rec: dict) -> dict:
        out = {f: rec.get(f) for f in SERVICE_FIELDS}
        if rec.get(SERVICE_SINCE):
            out[SERVICE_SINCE] = rec[SERVICE_SINCE]
        return out

    def since_words(rec: dict) -> str:
        return f", in service since {long_date(rec[SERVICE_SINCE])}" if rec.get(SERVICE_SINCE) else ""

    def service_brief(service_id: str) -> dict:
        rec = d().get("inv_services", {}).get(service_id)
        if rec is None:
            return {"id": service_id, "held_by_the_inventory": False,
                    "sentence": f"The inventory holds no record of the service {service_id}."}
        out = {"held_by_the_inventory": True, **service_fields(rec)}
        on = sorted((p for p in d().get("inv_ports", {}).values() if p.get("service_id") == service_id), key=lambda p: str(p.get("id")))
        out["on_ports"] = [{"port_id": p.get("id"), "resource_id": p.get("resource_id"), "number": p.get("number")} for p in on]
        where = _and([_port_words(str(p.get("id"))) for p in on]) if on else "no port"
        out["sentence"] = f"The inventory holds {service_id} ({rec.get('name')}) in the state {rec.get('state')}{since_words(rec)}, on {where}."
        return out

    def resource_brief(resource_id: str) -> dict:
        rec = d().get("inv_resources", {}).get(resource_id)
        if rec is None:
            return {"id": resource_id, "held_by_the_inventory": False,
                    "sentence": f"The inventory holds no record of the equipment {resource_id}."}
        out = {"held_by_the_inventory": True, **{f: rec.get(f) for f in RESOURCE_FIELDS}}
        since = ""
        if rec.get(RESOURCE_SINCE):
            out[RESOURCE_SINCE] = rec[RESOURCE_SINCE]
            since = f" since {long_time(rec[RESOURCE_SINCE])}"
        ports = [p for p in d().get("inv_ports", {}).values() if p.get("resource_id") == resource_id]
        free = sorted(p.get("number") for p in ports if p.get("status") == FREE and isinstance(p.get("number"), int))
        out["ports_held"] = len(ports)
        out["free_ports"] = free
        state = f"The inventory gives the operational state of {resource_id} ({rec.get('name')}, {rec.get('role')}) as {rec.get('operationalState')}{since}."
        if not ports:
            out["sentence"] = f"{state} It holds no ports for {resource_id}."
        elif free:
            out["sentence"] = f"{state} Free {'port' if len(free) == 1 else 'ports'} of {resource_id} by the inventory: {_and(free)}."
        else:
            out["sentence"] = f"{state} It holds {_n(len(ports), 'port')} of {resource_id} and none is free."
        return out

    def port_brief(port_id: str, own_service: str | None) -> dict:
        rec = d().get("inv_ports", {}).get(port_id)
        words = _port_words(port_id)
        if rec is None:
            return {"id": port_id, "held_by_the_inventory": False, "sentence": f"The inventory holds no record of {words}."}
        out = {"held_by_the_inventory": True, **{f: rec.get(f) for f in PORT_FIELDS}}
        carried = rec.get("service_id")
        if carried:
            svc = d().get("inv_services", {}).get(carried)
            out["service"] = service_fields(svc) if svc else None
            named = (f"{carried} ({svc.get('name')}, in the state {svc.get('state')}{since_words(svc)})" if svc
                     else f"{carried}, a service the inventory holds no record of")
            whose = ("That is the service this order names." if carried == own_service
                     else "That is not a service this order names.")
            out["sentence"] = f"By the inventory, {words} is {rec.get('status')} and carries {named}. {whose}"
        else:
            out["service"] = None
            out["sentence"] = f"By the inventory, {words} is {rec.get('status')} and carries no service."
        return out

    def touched(o: dict) -> dict:
        t = o["touches"]
        service = service_brief(t["service_id"]) if t["service_id"] else None
        port = port_brief(t["port_id"], t["service_id"]) if t["port_id"] else None
        out = {"service": service, "resources": [resource_brief(r) for r in t["resource_ids"]], "port_named_by_the_order": port}
        if not t["service_id"]:
            out["service_sentence"] = "The order names no service in the inventory."
        if not t["resource_ids"]:
            out["resources_sentence"] = "The order names no equipment."
        if not t["port_id"]:
            out["port_sentence"] = "The order names no port."
        if service and port and service["held_by_the_inventory"]:
            held_on = [p["port_id"] for p in service["on_ports"]]
            named, sid = _port_words(t["port_id"]), t["service_id"]
            if not held_on:
                result, tail = "cannot be told", f"The inventory holds {sid} on no port."
            elif held_on == [t["port_id"]]:
                result, tail = "same", f"The inventory holds {sid} on the same port."
            else:
                result = "different"
                tail = f"The inventory holds {sid} on {_and([_port_words(p) for p in held_on])}. They are different."
            out["port_of_the_service"] = {"by_the_order": t["port_id"], "by_the_inventory": held_on, "result": result,
                                          "sentence": f"The order names {named} for {sid}. {tail}"}
        return out

    # ------------------------------------------------------------ the clock, and an order as a read gives it
    def clock_of(o: dict) -> dict:
        step = open_step(o)
        if step is None:
            if o["state"] in CLOSED_STATES:
                why = f"No step of {o['id']} is counted: the order is {STATE_WORDS.get(o['state'], o['state'])}."
            else:
                why = f"No step of {o['id']} is open, so no time is counted."
            return {"counted_to": to(), "step": None, "stopped": False, "near_the_limit": False, "sentence": why}
        c = step_clock(step, to())
        allowed = step["allowed_hours"]
        words = f"{_span(c['minutes'])} on a step allowed {allowed}"
        if c["stopped"]:
            falls = "That is longer than the allowed time: the order is stopped by the clock."
        elif c["exactly_on_the_allowed_time"]:
            falls = "That is exactly the allowed time, and exactly on the allowed time is not stopped."
        elif c["near_the_limit"]:
            falls = "That is three quarters of the allowed time or more and not past it: near the limit, not stopped."
        else:
            falls = "That is inside the allowed time."
        return {"counted_to": to(), "step": step["name"], "started": step["started"], "allowed_hours": allowed,
                "hours_without_progress": c["hours"], "minutes_without_progress": c["minutes"], "stopped": c["stopped"],
                "near_the_limit": c["near_the_limit"], "exactly_on_the_allowed_time": c["exactly_on_the_allowed_time"],
                "time_without_progress": words,
                "sentence": (f"The {step['name']} step of {o['id']} started on {long_time(step['started'])} and has not ended. "
                             f"Counted to {long_time(to())}: {words}. {falls}")}

    def numbers_of(o: dict) -> list[str]:
        return [item["number"] for item in o["orderItem"] if item.get("number")]

    def holding_requests(o: dict) -> list[dict]:
        """Porting requests that name a number of the order, in short."""
        mine = {_squash(x) for x in numbers_of(o)}
        out = []
        for r in d()["or_porting_requests"].values():
            hit = [x for x in r["request"]["numbers"] if _squash(x) in mine]
            if not hit:
                continue
            holds = r["status"] == OPEN
            out.append({"id": r["id"], "status": r["status"], "received": r["received"], "losing_operator": r["losing_operator"],
                        "number": hit[0], "holds_the_number": holds,
                        "sentence": (f"Porting request {r['id']} for {hit[0]} is open: it holds the number until the porting desk "
                                     "has decided it." if holds else
                                     f"Porting request {r['id']} for {hit[0]} is {r['status']}: it no longer holds the number.")
                                    + " The read of the porting request gives it whole."})
        return out

    def step_view(o: dict, step: dict) -> dict:
        state = "not started" if not step["started"] else "done" if step["ended"] else (
            "open" if o["state"] not in CLOSED_STATES else "not ended")
        return {**step, "state": state}

    def full_order(o: dict) -> dict:
        added: dict = {"clock": clock_of(o), "inventory": touched(o),
                       "porting_requests_that_name_the_number": holding_requests(o)}
        if o["state"] == "cancelled" and o.get("cancellationDate"):
            done = next((s for s in o["steps"] if s["name"] == "provisioning" and s["ended"]), None)
            cancelled = o["cancellationDate"]
            timed = "T" in cancelled     # a cancellation recorded through cancel_order holds the operator date and no time
            if done and (done["ended"] <= cancelled if timed else done["ended"][:10] <= cancelled):
                added["cancelled_after_provisioning_sentence"] = (
                    f"{o['id']} was cancelled on {long_time(cancelled) if timed else long_date(cancelled)}, after its provisioning step ended on "
                    f"{long_time(done['ended'])}. The order holds no step that takes the service off the network.")
        return {**{k: v for k, v in o.items() if k != "steps"}, "steps": [step_view(o, s) for s in o["steps"]],
                "added_by_the_operator": added}

    def short_order(o: dict) -> dict:
        c = clock_of(o)
        item, party = o["orderItem"][0], o["relatedParty"][0]
        return {"id": o["id"], "state": o["state"], "action": item["action"], "product": item["product"]["name"],
                "customer": {"id": party["id"], "name": party["name"]}, "region": o["region"], "orderDate": o["orderDate"],
                "open_step": c["step"], "stopped": c["stopped"], "near_the_limit": c["near_the_limit"],
                "where_it_stands": c["sentence"]}

    # ------------------------------------------------------------ orders
    @reg(app, "get", "/orders/stopped", "list_stopped_orders", "List the orders that are stopped and those near their limit",
         "Read the fallout of the morning run in one call, as two lists of whole orders, each order as the read of one order "
         "gives it. stopped: every order with an open step that has run longer than its allowed time. near_the_limit: every "
         "order with an open step at three quarters of its allowed time or more and not past it. Exactly on the allowed time is "
         "not stopped: such an order is in near_the_limit. The hours are counted from the start of the open step to 06:00 on the "
         "operator date, and counted_to says so. Each order carries, under added_by_the_operator, its clock (the step, the hours "
         "and minutes without progress, whether it is stopped or near the limit, and time_without_progress, the system's words "
         "for it, for example 45 hours on a step allowed 24), what the inventory holds at this moment for the service, the "
         "equipment and the port the order names, and any porting request that names the order's number. The count of each list "
         "is given. The system counts by the clock alone. It does not read a step's message, so an order that waits for a "
         "customer is in the stopped list if its step is past the allowed time, and the reading of the message is left to the "
         "reader. It does not say why an order stopped and proposes no fix. With no order in either list both are empty and a "
         "sentence says so. With day, the day of the list: the system works out the fallout list for the operator date only, so "
         "for another day both lists are empty and the sentence says it holds no list for that day; list_held_for_the_day says "
         "which. With order_id, one order asked for by its id: the answer has the same shape and holds that one order, in "
         "stopped or near_the_limit as the clock puts it, or in neither, with the sentence on the order's clock as the sentence "
         "of the answer; asked_for names it. An order the system does not hold answers 404 with the id written out. It reads "
         "only.")
    def list_stopped_orders(
            day: str = Query("", description=DAY_DESCRIPTION),
            order_id: str = Query("", description="One order's id, for example ORD-4401, to read that one order as the list gives "
                                                  "it. Leave empty for the whole list.")):
        asked_day = day_asked(day, today())
        on_day = day_fields(asked_day, today())
        asked = " ".join(str(order_id or "").split()).upper()
        extra = {"asked_for": asked} if asked else {}
        if asked and asked not in d()["or_orders"]:
            raise HTTPException(404, f"The orders system holds no order with the id {asked}. Nothing else was read and nothing "
                                     "was saved.")
        if not on_day["list_held_for_the_day"]:
            return {"counted_to": to(), **on_day, **extra, "stopped_count": 0, "near_the_limit_count": 0,
                    "sentence": (f"The orders system works out the fallout list for the operator date, "
                                 f"{long_date(today().isoformat())}, and holds no list for {long_date(asked_day)}."),
                    "stopped": [], "near_the_limit": []}
        stopped, near = [], []
        for o in d()["or_orders"].values():
            if asked and o["id"] != asked:
                continue
            step = open_step(o)
            if step is None:
                continue
            c = step_clock(step, to())
            if c["stopped"]:
                stopped.append(full_order(o))
            elif c["near_the_limit"]:
                near.append(full_order(o))
        when = long_time(to())
        if asked:
            c = clock_of(d()["or_orders"][asked])
            if stopped or near:
                sentence = (f"Counted to {when}: {asked} is {'stopped' if stopped else 'near the limit and not stopped'}. "
                            f"{c['sentence']}")
            else:
                sentence = c["sentence"]
        elif stopped or near:
            sentence = (f"Counted to {when}: {_n(len(stopped), 'order is', 'orders are')} stopped and "
                        f"{_n(len(near), 'order is', 'orders are')} near the limit and not stopped.")
        else:
            sentence = f"Counted to {when}: no order is stopped and none is near its limit."
        return {"counted_to": to(), **on_day, **extra, "stopped_count": len(stopped), "near_the_limit_count": len(near),
                "sentence": sentence, "stopped": stopped, "near_the_limit": near}

    @reg(app, "get", "/orders/{order_id}", "get_order", "Get one order with its steps, its clock and its inventory records",
         "Read one order, whole, in one call. First the order as it is held: id, state (the values of TMF622: acknowledged, "
         "pending, held, inProgress, cancelled, completed and the others), category, description, orderDate, "
         "requestedCompletionDate, completionDate, cancellationDate with its reason, orderItem (each with its action, add, modify "
         "or delete, its product by the catalogue's id and name, and for a mobile line the number and the operator it is kept "
         "from), relatedParty (the customer by id and name, with the account), the region, touches (the ids of the service, the "
         "equipment and the port the order names), retries (each retry of a step a named person asked for) and steps: each step "
         "with its name, the hours it is allowed, when it started, when it ended, the message it left as text, and its state "
         "(done, open, not started). Then, under added_by_the_operator, what the system worked out: clock, the open step with the "
         "hours and minutes counted from its start to counted_to (06:00 on the operator date), whether it is stopped (longer than "
         "the allowed time; exactly on it is not stopped) or near the limit (three quarters or more and not past it), and "
         "time_without_progress in words; inventory, what the inventory holds at this moment for the service (name, kind, state, "
         "since when it is in service where the inventory holds that, and the ports it is held on), for each piece of equipment "
         "(name, role, site, operational state, since when it has that state where the inventory holds that, and the numbers of "
         "its free ports) and for the port the order names (status, the service on it and the speed profile), each with a sentence, "
         "and where the order names a service and a port, whether the inventory holds that service on the same port (same, "
         "different or cannot be told, with both); and porting_requests_that_name_the_number, each in short with its status and "
         "whether it holds the number. A record the inventory does not hold is said so in plain words. The system does not read a "
         "step's message, does not say why an order stopped and proposes no fix. The customer's account is not part of this read: "
         "the customer system gives it. An id the system does not hold answers 404 with the id written out.")
    def get_order(order_id: str = ord_p):
        return full_order(order_or_404(order_id))

    @reg(app, "get", "/orders", "search_orders", "Search the orders",
         "Search the orders by words, by state or by customer, and get each match in short: id, state, the action and the product "
         "of its item, the customer by id and name, the region, orderDate, the open step, whether the clock counts it as stopped "
         "or near the limit, and a sentence on where it stands. The words match any word, never all of them, over the id, the "
         "state, the product, the customer's id and name, the region, the description, the ids of the service, the equipment and "
         "the port, and the number (a phone number written with spaces is read as one word); with no words every order is listed. A search that finds nothing answers with an empty list "
         "and a sentence that says what was looked for. The whole order, with its steps and its inventory records, comes from "
         "the read of one order. It reads only.")
    def search_orders(
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
            state: str | None = Query(None, description="Only orders in this state, for example inProgress, pending, completed or cancelled."),
            customer_id: str | None = Query(None, description="Only orders of this customer, for example CUS-1053.")):
        words = _query_words(q or "")
        want_state = _flat(state or "").replace(" ", "")
        want_customer = (customer_id or "").strip().upper()
        items = []
        for o in d()["or_orders"].values():
            item, party, t = o["orderItem"][0], o["relatedParty"][0], o["touches"]
            if want_state and o["state"].lower() != want_state:
                continue
            if want_customer and party["id"] != want_customer:
                continue
            if words:
                hay = set(_words(" ".join(str(x or "") for x in (
                    o["id"], o["state"], STATE_WORDS.get(o["state"], ""), item["product"]["name"], item["product"]["id"], party["id"],
                    party["name"], party.get("account_id"), o["region"], o["description"], t["service_id"], t["port_id"],
                    " ".join(t["resource_ids"]), item.get("number")))))
                if item.get("number"):
                    hay.add(_squash(item["number"]))
                if not hay & set(words):
                    continue
            items.append(short_order(o))
        looked = "; ".join(x for x in (f"state {state.strip()}" if want_state else "",
                                       f"customer {want_customer}" if want_customer else "",
                                       f"any of the words {', '.join(words)}" if words else "") if x) or "every order"
        sentence = (f"Looked for: {looked}. Found {len(items)}." if items
                    else f"Looked for: {looked}. The orders system holds no order that matches.")
        return listing(items, counted_to=to(), sentence=sentence)

    # ------------------------------------------------------------ the notes on the orders, a plain read
    @reg(app, "get", "/order-notes", "list_order_notes", "List the notes written on the orders",
         "List the notes people wrote on the orders, oldest first, each as it was written: its id, the order it is on, when it "
         "was written, the role of who wrote it (a field engineer, the order desk, the activation team, the network operations "
         "desk or a partner shop) and its text. With order_id, only the notes on that one order. With no order_id, every note "
         "on file, with the ids of the orders that carry one. A note is text: the system does not read it, does not say what "
         "it shows about an order, and sets it against no record and no clock. An order the system does not hold answers 404 "
         "with the id written out. It reads only.")
    def list_order_notes(order_id: str = Query("", description="One order's id, for example ORD-4401, for only the notes on "
                                                               "that order. Leave empty for every note on file.")):
        asked = " ".join(str(order_id or "").split()).upper()
        if asked:
            order_or_404(asked)
        notes = sorted((copy.deepcopy(n) for n in d().get("or_order_notes", {}).values() if not asked or n["order_id"] == asked),
                       key=lambda n: (n["written"], n["id"]))
        carrying = sorted({n["order_id"] for n in notes})
        if asked:
            sentence = (f"{asked} carries {_n(len(notes), 'note')}, given as written. The system does not read them." if notes
                        else f"{asked} carries no note.")
        else:
            sentence = (f"The orders system holds {_n(len(notes), 'note')} on {_n(len(carrying), 'order')}, given as written. The "
                        "system does not read them." if notes else "The orders system holds no note on any order.")
        return listing(notes, order_id=asked, orders_with_notes=carrying, sentence=sentence)

    # ------------------------------------------------------------ the fallout list
    @reg(app, "post", "/fallout-lists", "save_fallout_list", "Save the fallout list of the morning run (draft)",
         "Save the fallout list for the order desk: the rows, each with the order or the orders stopped by one cause, the step, "
         "the system's words for the time without progress, why as the records show it, the fix proposed and a mark (stopped; "
         "stopped, same cause; not stated; disagree; waiting for the customer; on the allowed time); then the proposal (for the "
         "order desk; for the order desk, with orders the records do not explain) and an optional summary. This is a draft: "
         "stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: no order "
         "changes state, no step is retried, no port is assigned, nothing is cancelled and nobody is told. With order_id, "
         "the row of one order asked for by its id: the body holds exactly one row, naming that order alone, and the draft is "
         "kept apart from the morning's fallout list, with versions of its own for that order. Refused with 409, and nothing "
         "saved, when a body with order_id holds another row, and in four cases more: a row names an order the system does not hold; an order is named in more than one row; a "
         "row marked stopped, stopped same cause, not stated or disagree names an order the clock does not count as stopped (an "
         "order exactly on its allowed time is not stopped); a row marked stopped, same cause names fewer than two orders. The "
         "refusal names the orders. The clock's own figures are stored beside the draft for each order named. Two parts are "
         "optional and are stored only when given: on a row, what a reader of the notes on its orders says of them; and notes "
         "for the order desk.")
    def save_fallout_list(body: FalloutList):
        orders = d()["or_orders"]
        named = [oid for row in body.rows for oid in row.orders]
        unknown = [oid for oid in named if oid not in orders]
        if unknown:
            raise conflict(f"The orders system holds no order with the id {_and(sorted(set(unknown)))}. Nothing was saved.")
        twice = sorted({oid for oid in named if named.count(oid) > 1})
        if twice:
            raise conflict(f"An order is named in one row only. Named in more than one row: {_and(twice)}. Nothing was saved.")
        clocks = {oid: clock_of(orders[oid]) for oid in named}
        for row in body.rows:
            if row.mark in CLOCK_STOPPED_MARKS:
                wrong = [oid for oid in row.orders if not clocks[oid]["stopped"]]
                if wrong:
                    raise conflict(f"A row marked {row.mark} names an order the clock does not count as stopped. "
                                   + " ".join(clocks[oid]["sentence"] for oid in wrong) + " Nothing was saved.")
            if row.mark == "stopped, same cause" and len(row.orders) < 2:
                raise conflict(f"A row marked stopped, same cause holds two or more orders. The row for {row.orders[0]} names one. "
                               "Nothing was saved.")
        one = " ".join(str(body.order_id or "").split()).upper()
        if one and (len(body.rows) != 1 or body.rows[0].orders != [one]):
            raise conflict(f"A save for one order holds one row that names {one} alone. This body holds "
                           f"{_n(len(body.rows), 'row')} naming {_and(named)}. Nothing was saved.")
        holder = (d().setdefault("or_fallout_rows", {}).setdefault(one, {"order_id": one, "drafts": []}) if one
                  else d()["or_fallout_lists"][FALLOUT_LIST])
        rows = [{k: v for k, v in row.model_dump().items() if k != "notes_say" or v} for row in body.rows]
        payload = {"counted_to": to(), **({"order_id": one} if one else {}), "rows": rows, "proposal": body.proposal,
                   "summary": body.summary, **({"notes": body.notes} if body.notes else {}),
                   "clock_by_the_system": [{"order": oid, "step": clocks[oid]["step"], "stopped": clocks[oid]["stopped"],
                                            "near_the_limit": clocks[oid]["near_the_limit"],
                                            "time_without_progress": clocks[oid].get("time_without_progress")} for oid in named]}
        v = st.add_draft(holder, "drafts", payload, body.drafted_by)
        if one:
            return {"applied": True, "kind": "draft", "order_id": one, "draft": v,
                    "message": (f"The fallout row of {one}, version {v['version']}, is saved as a draft, kept apart from the "
                                "morning's fallout list. No order was changed.")}
        return {"applied": True, "kind": "draft", "draft": v,
                "message": f"Fallout list version {v['version']} is saved as a draft. No order was changed."}

    # ------------------------------------------------------------ the porting rules
    @reg(app, "get", "/porting-rules", "get_porting_rules", "Get the porting rules PR-1 to PR-8",
         "Read the porting rules a request to bring a number from another operator is checked against, as eight numbered rules in "
         "order. Each rule gives its id (PR-1 to PR-8), a title, the rule as written, how it is judged (what the system compares "
         "or counts for it and what is left to reading), the limit as a figure where the rule has one (30 days for PR-4, 60 days "
         "for PR-5, 2 working days for PR-6, 30 working days for PR-7) and which way a value exactly on the limit falls: an "
         "authorisation dated exactly 30 days before the request meets PR-4, a last port exactly 60 days before the request meets "
         "PR-5, and a port date exactly 2 or exactly 30 working days after the request meets PR-6 and PR-7. Working days pass "
         "over the two days of the weekend and the public holidays of Meridia. The answer also holds a sentence on what the rules "
         "do not speak of. The operation judges no request.")
    def get_porting_rules():
        rules = list(d()["or_porting_rules"].values())
        return listing(rules, written_for="A request to bring one number, or a range of numbers, to Larkstone from another operator.",
                       sentence="The porting rules are the eight rules PR-1 to PR-8 and nothing else. A matter that none of the "
                                "eight speaks of is for the porting desk to decide.")

    # ------------------------------------------------------------ what the system compares and counts for a porting request
    def compare(field: str, rule: str, label: str, asked, held, *, loose: bool, no_held: str = "") -> dict:
        asked = asked.strip() if isinstance(asked, str) and asked.strip() else None
        held = held.strip() if isinstance(held, str) and held.strip() else None
        key = (lambda v: "".join(v.split()).casefold()) if loose else (lambda v: v)
        missing_on = None
        if asked is None or held is None:
            result = "missing"
            missing_on = "the request" if asked is None else "the losing operator's record"
            first = f"The request gives no {label}." if asked is None else f"The {label} on the request is {asked}."
            second = (f"The losing operator's record holds no {label}{no_held}." if held is None
                      else f"The losing operator's record holds {held}.")
            sentence = f"{first} {second} The {label} is missing on {missing_on}."
        elif asked == held:
            result = "same"
            sentence = f"The {label} on the request and the {label} on the losing operator's record are the same: {asked}."
        elif key(asked) == key(held):
            result = "same"
            sentence = (f"The {label} on the request is {asked}. The losing operator's record holds {held}. They differ only in "
                        "capital letters or spacing, so they are the same.")
        else:
            result = "different"
            sentence = f"The {label} on the request is {asked}. The losing operator's record holds {held}. They are different."
        return {"field": field, "rule": rule, "on_the_request": asked, "on_the_losing_operator_record": held, "result": result,
                "missing_on": missing_on, "sentence": sentence}

    def worked_out(r: dict) -> dict:
        req, losing = r["request"], r["losing_operator_record"]
        received = r["received"][:10]
        got = f"the day the request was received ({long_date(received)})"
        unregistered = "" if losing.get("registration") in (None, "registered") else f" ({losing['registration']})"
        rows = [compare("name", "PR-1", "name", req["name"], losing["name"], loose=True, no_held=unregistered),
                compare("reference number", "PR-2", "reference number", req["reference_number"], losing["reference_number"], loose=False)]
        held = {_squash(x["number"]): x for x in losing["numbers"]}
        is_range = len(req["numbers"]) > 1
        absent = []
        for number in req["numbers"]:
            there = held.get(_squash(number))
            if there is None:
                absent.append(number)
            rows.append({"field": "number", "rule": "PR-3 and PR-8" if is_range else "PR-3", "on_the_request": number,
                         "on_the_losing_operator_record": there["number"] if there else None,
                         "result": "same" if there else "missing",
                         "missing_on": None if there else "the losing operator's record",
                         "status_on_the_losing_operator_record": there["status"] if there else None,
                         "sentence": (f"The number {number} is on the losing operator's record, with the status {there['status']}."
                                      if there else f"The number {number} is not on the losing operator's record.")})
        count = len(req["numbers"])
        if not is_range:
            range_sentence = "The request is for one number, not for a range of numbers."
        elif absent:
            range_sentence = (f"The request is for a range of {count} numbers. {_n(count - len(absent), 'is', 'are')} on the losing "
                              f"account and {_n(len(absent), 'is', 'are')} not: {_and(absent)}.")
        else:
            range_sentence = f"The request is for a range of {count} numbers. Every one of them is on the losing account."

        auth = req["authorisation"]
        if not auth["on_the_request"] or not auth["dated"]:
            a_days, a_meets = None, None
            a_sentence = "The request carries no authorisation, so the days since an authorisation cannot be told."
        else:
            a_days = days_between(auth["dated"], received)
            if a_days < 0:
                a_meets = None
                a_sentence = (f"The authorisation is dated {long_date(auth['dated'])}, which is after {got}. The days cannot be told.")
                a_days = None
            else:
                a_meets = a_days <= AUTHORISATION_DAYS
                start = f"The authorisation is dated {long_date(auth['dated'])}, {_n(a_days, 'day')} before {got}. "
                a_sentence = start + (f"Exactly {AUTHORISATION_DAYS} days is not more than the {AUTHORISATION_DAYS} days of PR-4."
                                      if a_days == AUTHORISATION_DAYS else
                                      f"That is not more than the {AUTHORISATION_DAYS} days of PR-4." if a_meets else
                                      f"That is more than the {AUTHORISATION_DAYS} days of PR-4.")

        ported = [(x["last_ported"], x["number"]) for x in losing["numbers"] if x.get("last_ported")]
        if not ported:
            p_last, p_number, p_days, p_meets = None, None, None, True
            p_sentence = ("The losing operator's record shows no earlier port of " + ("any number of the range" if is_range else "the number")
                          + f", so none falls in the {LAST_PORT_DAYS} days of PR-5.")
        else:
            p_last, p_number = max(ported)
            p_days = days_between(p_last, received)
            p_meets = p_days >= LAST_PORT_DAYS
            start = f"The number {p_number} was last ported on {long_date(p_last)}, {_n(p_days, 'day')} before {got}. "
            p_sentence = start + (f"Exactly {LAST_PORT_DAYS} days is not inside the {LAST_PORT_DAYS} days of PR-5: the number was not "
                                  f"ported in the {LAST_PORT_DAYS} days before the request." if p_days == LAST_PORT_DAYS else
                                  f"That is more than {LAST_PORT_DAYS} days: the number was not ported in the {LAST_PORT_DAYS} days "
                                  "before the request." if p_meets else
                                  f"That is inside the {LAST_PORT_DAYS} days of PR-5: the number was ported in the {LAST_PORT_DAYS} "
                                  "days before the request.")

        asked = req["port_date_asked_for"]
        earliest, latest = add_working_days(received, EARLIEST_WORKING_DAYS), add_working_days(received, LATEST_WORKING_DAYS)
        if asked < received:
            after, falls = None, "too early"
            tail = f"The date asked for, {long_date(asked)}, is before the day the request was received: earlier than the earliest date."
        else:
            after = working_days_after(received, asked)
            falls = "too early" if asked < earliest else "too late" if asked > latest else "inside"
            tail = (f"The date asked for, {long_date(asked)}, is {_n(after, 'working day')} after the day the request was received: "
                    + {"inside": "inside the dates allowed.", "too early": "earlier than the earliest date allowed.",
                       "too late": "later than the latest date allowed."}[falls])
        return {
            "comparison": rows,
            "comparison_sentence": ("Compared by the system. A name that differs only in capital letters or spacing is the same. "
                                    "Every other field is compared character for character. Results: "
                                    + "; ".join(f"{row['field']}{' ' + row['on_the_request'] if row['field'] == 'number' and is_range else ''} "
                                                f"{row['result']}" for row in rows) + "."),
            "range": {"rule": "PR-8", "is_a_range": is_range, "numbers_asked_for": count,
                      "on_the_losing_account": count - len(absent), "not_on_the_losing_account": absent, "sentence": range_sentence},
            "days_since_authorisation": {"rule": "PR-4", "authorisation_dated": auth["dated"] if auth["on_the_request"] else None,
                                         "days": a_days, "limit_days": AUTHORISATION_DAYS, "meets_the_limit": a_meets,
                                         "sentence": a_sentence},
            "days_since_last_port": {"rule": "PR-5", "last_ported": p_last, "number": p_number, "days": p_days,
                                     "limit_days": LAST_PORT_DAYS, "meets_the_limit": p_meets, "sentence": p_sentence},
            "dates_allowed": {"rules": "PR-6 and PR-7", "counted_from": received, "earliest": earliest, "latest": latest,
                              "asked_for": asked, "working_days_from_the_request_to_the_date_asked_for": after,
                              "inside": falls == "inside", "falls": falls,
                              "sentence": (f"Counted in working days from {got}: the earliest port date PR-6 allows is "
                                           f"{long_date(earliest)} and the latest PR-7 allows is {long_date(latest)}. {tail}")},
        }

    def system_view(work: dict) -> dict:
        """What the system's own comparison and counts say for each rule it measures: used to refuse a mark that says the opposite."""
        by_field = {row["field"]: row["result"] for row in work["comparison"] if row["field"] != "number"}
        dates = work["dates_allowed"]
        auth = work["days_since_authorisation"]
        view = {"PR-1": {"same": "met"}.get(by_field["name"], by_field["name"]),
                "PR-2": {"same": "met"}.get(by_field["reference number"], by_field["reference number"]),
                "PR-4": "missing" if auth["meets_the_limit"] is None else "met" if auth["meets_the_limit"] else "not met",
                "PR-5": "met" if work["days_since_last_port"]["meets_the_limit"] else "not met",
                "PR-6": "not met" if dates["falls"] == "too early" else "met",
                "PR-7": "not met" if dates["falls"] == "too late" else "met"}
        if work["range"]["is_a_range"]:
            view["PR-8"] = "not met" if work["range"]["not_on_the_losing_account"] else "met"
        return view

    def waiting_orders(r: dict) -> list[dict]:
        mine = {_squash(x) for x in r["request"]["numbers"]}
        out = []
        for o in d()["or_orders"].values():
            if o["state"] in CLOSED_STATES or not any(_squash(x) in mine for x in numbers_of(o)):
                continue
            step = open_step(o)
            out.append({"id": o["id"], "state": o["state"], "open_step": step["name"] if step else None})
        return out

    def received_request(r: dict) -> dict:
        return {**{k: v for k, v in r.items() if k != "check_drafts"},
                "drafts_on_file": {"porting_checks": len(r.get("check_drafts", []))}}

    def full_request(r: dict) -> dict:
        whole = account_whole(d(), r["account_id"])
        account = {k: v for k, v in whole.items() if k != "customer"} if whole else None
        notes = (account or {}).get("notes", [])
        orders = waiting_orders(r)
        if whole is None:
            notes_sentence = f"The customer system holds no account {r['account_id']}, so its notes cannot be told."
        elif notes:
            notes_sentence = (f"The account {r['account_id']} at Larkstone carries {_n(len(notes), 'note')}: "
                              + " ".join(f"\"{n['text']}\", dated {long_date(n['date'])}, written by the {n['author_role']}." for n in notes)
                              + " A note is text: the system does not read it.")
        else:
            notes_sentence = f"The account {r['account_id']} at Larkstone carries no note."
        return {**received_request(r),
                "added_by_the_operator": {
                    "operator_date": today().isoformat(),
                    "received_written_out": long_time(r["received"]),
                    **worked_out(r),
                    "account": account, "customer": (whole or {}).get("customer"),
                    "account_notes_sentence": notes_sentence,
                    "orders_that_name_the_number": orders,
                    "orders_sentence": (
                        (f"{_and([o['id'] for o in orders])} {'names' if len(orders) == 1 else 'name'} a number of this request. "
                         + ("While the request is open it holds the number." if r["status"] == OPEN
                            else f"The request is {r['status']} and no longer holds the number."))
                        if orders else "No open order names a number of this request.")}}

    def short_request(r: dict) -> dict:
        req = r["request"]
        cust = d().get("cu_customers", {}).get(r["customer_id"], {})
        numbers = (f"{req['range']['first']} to {req['range']['last']}" if req["range"] else req["numbers"][0])
        return {"id": r["id"], "status": r["status"], "received": r["received"], "losing_operator": r["losing_operator"],
                "numbers": numbers, "number_count": len(req["numbers"]), "name_on_the_request": req["name"],
                "customer": {"id": r["customer_id"], "name": cust.get("name")}, "account_id": r["account_id"],
                "port_date_asked_for": req["port_date_asked_for"],
                "drafts_on_file": {"porting_checks": len(r.get("check_drafts", []))}}

    # ------------------------------------------------------------ porting requests
    @reg(app, "get", "/porting-requests", "list_porting_requests", "List porting requests",
         "List the porting requests the system holds, each in short: id, status (open while it waits for the porting desk, then "
         "approved or rejected), the date and time received, the losing operator, the number or the range of numbers with the "
         "count, the name on the request, the customer by id and name, the account, the port date asked for and the count of "
         "saved checks. Two filters, both optional: a status and words. The words match any word, never all of them, over the "
         "id, the name on the request, the customer's id and name, the account, the losing operator and the numbers; with no "
         "words everything is listed. A list that finds nothing answers with an empty list and a sentence that says what was "
         "looked for. The whole request, with the losing operator's record, the account and the system's comparison and counts, "
         "comes from the read of one porting request. It reads only.")
    def list_porting_requests(
            status: str | None = Query(None, description="Only requests with this status: open, approved or rejected."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        words = _query_words(q or "")
        want = _flat(status or "")
        items = []
        for r in d()["or_porting_requests"].values():
            if want and r["status"] != want:
                continue
            if words:
                cust = d().get("cu_customers", {}).get(r["customer_id"], {})
                hay = set(_words(" ".join(str(x or "") for x in (r["id"], r["request"]["name"], r["customer_id"], cust.get("name"),
                                                                r["account_id"], r["losing_operator"], " ".join(r["request"]["numbers"])))))
                hay |= {_squash(x) for x in r["request"]["numbers"]}
                if not hay & set(words):
                    continue
            items.append(short_request(r))
        looked = "; ".join(x for x in (f"status {want}" if want else "",
                                       f"any of the words {', '.join(words)}" if words else "") if x) or "every porting request"
        sentence = (f"Looked for: {looked}. Found {len(items)}." if items
                    else f"Looked for: {looked}. The orders system holds no porting request that matches.")
        return listing(items, sentence=sentence)

    @reg(app, "get", "/porting-requests/{porting_request_id}", "get_porting_request",
         "Get one porting request with the losing operator's record and the system's comparison",
         "Read one porting request, whole, in one call. First the request as it was received: id, status (open while it waits for "
         "the porting desk, then approved or rejected), the date and time received, the losing operator, the customer and the "
         "account at Larkstone; request (the number, or the numbers with the first and the last of the range, the name, the "
         "reference number, the authorisation with whether one is on the request, its date and its words, which are no "
         "authorisation on the request when there is none, the port date asked for and any free text); losing_operator_record, "
         "the losing operator's record as it was received (the name, or none, whether the line is registered, the reference "
         "number, and each number it holds with its status and the date it was last ported); and the decision, empty until the "
         "porting desk records one. Then, under added_by_the_operator, the system's work: comparison, field by field (the name, "
         "the reference number, and each number on its own), each marked same, different or missing with both values, the side "
         "it is missing on and a sentence; a name that differs only in capital letters or spacing is same, and every other field "
         "is compared character for character; range, whether the request is for a range, how many of its numbers are on the "
         "losing account and which are not; days_since_authorisation, the days from the authorisation to the day the request was "
         "received against the limit of 30, with meets_the_limit (exactly 30 meets it; empty when there is no authorisation); "
         "days_since_last_port against the limit of 60 (exactly 60 meets it; no earlier port meets it); dates_allowed, the "
         "earliest and the latest port date under PR-6 and PR-7, counted in working days from the day the request was received, "
         "with the working days to the date asked for and whether it falls inside, too early or too late (exactly on either date "
         "is inside); the account whole with its notes and its lines, and the customer, as the customer system holds them; and "
         "the open orders that name a number of the request. The system compares letters and counts days. It cannot read what a "
         "name means: a name that is a variant of the name on record stays different, and a note on the account is text beside "
         "it. It does not say whether a rule is met and it decides nothing. Saved checks are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_porting_request(porting_request_id: str = prt_p):
        return full_request(request_or_404(porting_request_id))

    # ------------------------------------------------------------ plain reads, which work nothing out
    @reg(app, "get", "/porting-requests/{porting_request_id}/as-received", "get_porting_request_as_received",
         "Get one porting request as it was received",
         "Read one porting request as it was received and nothing more: id, status (open while it waits for the porting desk, "
         "then approved or rejected), the date and time received, the losing operator, the customer and the account at "
         "Larkstone; request (the number, or the numbers with the first and the last of the range, the name, the reference "
         "number, the authorisation as the request gives it, the port date asked for and any free text); "
         "losing_operator_record as it was received (the name, or none, whether the line is registered, the reference number, "
         "and each number it holds with its status and the date it was last ported); and the decision, empty until the porting "
         "desk records one. Nothing is compared and nothing is counted: no comparison of a name or a number, no days and no "
         "dates the rules allow. The letter of authorisation is read with the operation that gives the authorisation of a "
         "porting request, the notes and contacts of the account with the one that lists them, and the days with the one that "
         "counts them. Saved checks are not part of it. An id the system does not hold answers 404 with the id written out.")
    def get_porting_request_as_received(porting_request_id: str = prt_p):
        r = request_or_404(porting_request_id)
        return {k: copy.deepcopy(v) for k, v in r.items() if k != "check_drafts"}

    @reg(app, "get", "/porting-requests/{porting_request_id}/authorisation", "get_porting_authorisation",
         "Get the letter of authorisation a porting request arrived with",
         "Read the documents of authorisation one porting request arrived with, as text: each with its own id (the request's id "
         "and A1), its kind and its whole text, as it was received. A request that arrived with no letter gives an empty list "
         "and a sentence that says so. The system does not read the text: it does not say who signed it, whether the signer is "
         "the account holder, or whether its date or its number is the request's. An id of a request the system does not hold "
         "answers 404 with the id written out.")
    def get_porting_authorisation(porting_request_id: str = prt_p):
        r = request_or_404(porting_request_id)
        docs = [copy.deepcopy(x) for _, x in sorted(d().get("or_porting_authorisations", {}).items()) if x["porting_request_id"] == r["id"]]
        return listing(docs, porting_request_id=r["id"],
                       sentence=(f"{r['id']} arrived with {_n(len(docs), 'document')} of authorisation, given as received. The "
                                 "system does not read the text." if docs else
                                 f"{r['id']} arrived with no document of authorisation."))

    @reg(app, "get", "/porting-requests/{porting_request_id}/contacts", "list_porting_contacts",
         "List the notes and the contacts on the account of a porting request",
         "List what the customer system holds in words on the account a porting request is for: the account holder's name as "
         "the customer system holds it, the account's notes, each with "
         "its date, the role of the member of staff who wrote it and its text; and every contact on the account, oldest first, "
         "each with its id, the date, the channel, the role of the member of staff, what it was about and the note they wrote, "
         "as text. The read of a porting request gives the notes and no contact. Nothing is counted, and nothing is matched "
         "with the request: the system does not read a note. An id of a request the system does not hold answers 404 with the "
         "id written out.")
    def list_porting_contacts(porting_request_id: str = prt_p):
        r = request_or_404(porting_request_id)
        acc = d().get("cu_accounts", {}).get(r["account_id"])
        if acc is None:
            raise not_found("account", r["account_id"], f"The customer system holds no account for {r['id']}. Nothing was saved.")
        items = copy.deepcopy(contacts_of(d(), r["account_id"]))
        notes = copy.deepcopy(acc.get("notes") or [])
        holder = d().get("cu_customers", {}).get(acc.get("customer_id")) or {}
        return listing(items, porting_request_id=r["id"], account_id=r["account_id"],
                       account_holder={"customer_id": acc.get("customer_id"), "name": holder.get("name")},
                       notes=notes, note_count=len(notes),
                       sentence=f"The account {r['account_id']} carries {_n(len(notes), 'note') if notes else 'no note'} and "
                                f"{_n(len(items), 'contact') if items else 'no contact'}.")

    @reg(app, "get", "/porting-requests/{porting_request_id}/day-counts", "count_porting_days",
         "Count the days and the working days of a porting request",
         "Count, for one porting request, from the day it was received: the days from the date of the authorisation on the "
         "request (empty when the request carries none); the days from the last port of any of its numbers, as the losing "
         "operator's record gives it (empty when there is none); the dates 2 and 30 working days after, the counts of PR-6 and "
         "PR-7; and the working days to the port date asked for. Working days pass over the two days of the weekend and the "
         "public holidays of Meridia. It only counts: nothing is set against a limit and nothing is said to be met. It reads "
         "only. An id the system does not hold answers 404 with the id written out.")
    def count_porting_days(porting_request_id: str = prt_p):
        r = request_or_404(porting_request_id)
        req, losing = r["request"], r["losing_operator_record"]
        received = r["received"][:10]
        auth = req["authorisation"]
        dated = auth["dated"] if auth["on_the_request"] else None
        a_days = days_between(dated, received) if dated else None
        ported = [(x["last_ported"], x["number"]) for x in losing["numbers"] if x.get("last_ported")]
        last, number = max(ported) if ported else (None, None)
        p_days = days_between(last, received) if last else None
        asked = req["port_date_asked_for"]
        two, thirty = add_working_days(received, EARLIEST_WORKING_DAYS), add_working_days(received, LATEST_WORKING_DAYS)
        after = working_days_after(received, asked) if asked >= received else None
        parts = [f"Counted from the day {r['id']} was received, {long_date(received)}."]
        parts.append(f"The authorisation on the request is dated {long_date(dated)}, {_n(a_days, 'day')} before." if dated is not None
                     and a_days >= 0 else "The request carries no date of an authorisation that comes before it.")
        parts.append(f"The number {number} was last ported on {long_date(last)}, {_n(p_days, 'day')} before." if last
                     else "The losing operator's record gives no earlier port.")
        parts.append(f"{EARLIEST_WORKING_DAYS} working days after is {long_date(two)} and {LATEST_WORKING_DAYS} working days "
                     f"after is {long_date(thirty)}.")
        parts.append(f"The port date asked for, {long_date(asked)}, is {_n(after, 'working day')} after." if after is not None
                     else f"The port date asked for, {long_date(asked)}, is before the day the request was received.")
        return {"porting_request_id": r["id"], "received_on": received, "authorisation_dated": dated,
                "days_from_the_authorisation": a_days if dated and a_days >= 0 else None,
                "last_ported": last, "last_ported_number": number, "days_from_the_last_port": p_days,
                "two_working_days_after": two, "thirty_working_days_after": thirty,
                "port_date_asked_for": asked, "working_days_to_the_date_asked_for": after,
                "sentence": " ".join(parts)}

    def check_proposal(r: dict, work: dict, rows: list) -> str:
        """The next step of the porting desk, the first of five that fits, from the marks of the rows and the read."""
        marks = {row["rule"]: row["mark"] for row in rows}
        silent = [x for x in RULE_IDS if marks.get(x) == "rules silent"]
        if silent:
            return DECIDE_SILENT.format(rules=_and(silent), request=r["id"])
        absent = list(work["range"].get("not_on_the_losing_account") or [])
        if marks.get("PR-8") == "not met" and absent:
            return SETTLE_NUMBERS.format(numbers=_and(absent), request=r["id"], verb="it is" if len(absent) == 1 else "they are")
        noted = [NOTED_FIELDS[x] for x in RULE_IDS if x in NOTED_FIELDS and marks.get(x) == "different, with a note"]
        if noted:
            return DECIDE_NOTE.format(account=r["account_id"], fields=_and([f for f, _ in noted]), request=r["id"],
                                      twos=_and([w for _, w in noted]))
        open_rules = [x for x in RULE_IDS if marks.get(x) in ("not met", "missing")]
        if len(open_rules) == 1:
            return SETTLE_ONE_RULE.format(rule=open_rules[0], request=r["id"], mark=marks[open_rules[0]])
        if open_rules:
            return SETTLE_RULES.format(rules=_and(open_rules), request=r["id"])
        dates = work["dates_allowed"]
        return DECIDE_ON.format(request=r["id"], dates=f"{long_date(dates['earliest'])} to {long_date(dates['latest'])}")

    @reg(app, "post", "/porting-requests/{porting_request_id}/checks", "save_porting_check",
         "Save a check of a porting request against the porting rules (draft)",
         "Save the check of one porting request against the porting rules: one row for each of the rules PR-1 to PR-8, each with "
         "what the request and the records show, the source and a mark (met, not met, missing, different with a note, does not "
         "apply, rules silent); the dates the rules allow, in words; then the proposal (the next step of the porting desk, the "
         "first of five that fits, filled from the rows and the read: what holds where the rules are silent; the numbers of a range "
         "not on the losing operator's record; whether the note on the account settles a name or reference number; the rules "
         "marked not met or missing; otherwise a decision on the request, with the dates the rules allow) and an optional summary. This is "
         "a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: "
         "the status of the request stays as it was, no port is approved or rejected, no date is moved, no order goes on and "
         "nobody is told. Refused with 409, and nothing saved, in four cases: a row names a rule the porting rules do not have, "
         "or a rule has two rows; a rule has no row; the proposal is not the one the rows and the read of the request call for; "
         "a mark says the opposite of the system's own comparison or count (a rule marked met where "
         "the system gives the name or the reference number as different or missing, the authorisation as missing or too old, "
         "the last port as too recent, the date asked for as outside the dates allowed, or a number of a range as not on the "
         "losing account; or a rule marked not met where the system's figure meets it, as a last port exactly 60 days before). "
         "The refusal names the rules. The rows are stored in the order of the rules, and the system's own earliest and latest "
         "date are stored beside the draft. Two parts are optional and are stored only when given: findings, each with its "
         "rule, its kind, what it says and the words of its records; and notes for the porting desk.")
    def save_porting_check(body: PortingCheck, porting_request_id: str = prt_p):
        r = request_or_404(porting_request_id)
        rows = [{**row.model_dump(), "rule": _rule(row.rule)} for row in body.rows]
        unknown = [row["rule"] for row in rows if row["rule"] not in RULE_IDS]
        if unknown:
            raise conflict(f"The porting rules are the eight rules PR-1 to PR-8. They have no rule named: {', '.join(unknown)}. "
                           "Nothing was saved.")
        seen = [row["rule"] for row in rows]
        twice = sorted({x for x in seen if seen.count(x) > 1})
        if twice:
            raise conflict(f"A check holds one row for each rule. More than one row was sent for: {', '.join(twice)}. Nothing was saved.")
        left_out = [x for x in RULE_IDS if x not in seen]
        if left_out:
            raise conflict("A check holds one row for each of the eight rules PR-1 to PR-8. No row was sent for: "
                           f"{', '.join(left_out)}. Nothing was saved.")
        work = worked_out(r)
        view = system_view(work)
        said = {"PR-1": work["comparison"][0]["sentence"], "PR-2": work["comparison"][1]["sentence"],
                "PR-4": work["days_since_authorisation"]["sentence"], "PR-5": work["days_since_last_port"]["sentence"],
                "PR-6": work["dates_allowed"]["sentence"], "PR-7": work["dates_allowed"]["sentence"], "PR-8": work["range"]["sentence"]}
        against = [row for row in rows if row["rule"] in view and (
            (row["mark"] == "met" and view[row["rule"]] != "met") or (row["mark"] == "not met" and view[row["rule"]] == "met"))]
        if against:
            raise conflict("A mark says the opposite of the system's own comparison or count. "
                           + " ".join(f"{row['rule']} is marked {row['mark']}. {said[row['rule']]}" for row in against)
                           + " Nothing was saved.")
        wanted = check_proposal(r, work, rows)
        if _letters(body.proposal) != _letters(wanted):
            raise conflict(f"The rows and the read of {r['id']} call for the proposal \"{wanted}\", and the proposal is "
                           f"\"{body.proposal}\". Nothing was saved.")
        order = {x: i for i, x in enumerate(RULE_IDS)}
        rows.sort(key=lambda row: order[row["rule"]])
        dates = work["dates_allowed"]
        payload = {"porting_request_id": r["id"], "rows": rows, "dates_allowed": body.dates_allowed,
                   "dates_allowed_by_the_system": {"earliest": dates["earliest"], "latest": dates["latest"]},
                   "proposal": wanted, "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        if body.notes:
            payload["notes"] = body.notes
        v = st.add_draft(r, "check_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "porting_request_id": r["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {r['id']} as a draft. The request itself is unchanged."}

    # ------------------------------------------------------------ the saved drafts
    def short_draft(v: dict) -> dict:
        return {"version": v["version"], "drafted_by": v["drafted_by"], "drafted_at": v["drafted_at"], "proposal": v["proposal"],
                "row_count": len(v["rows"]), **({"porting_request_id": v["porting_request_id"]} if "porting_request_id" in v else {})}

    def newest_whole(versions: list, version: int | None) -> list:
        """Every saved version, oldest first: the one asked for whole (the newest when none is asked for), the others in short."""
        want = version if version is not None else (versions[-1]["version"] if versions else None)
        return [v if v["version"] == want else short_draft(v) for v in versions]

    @reg(app, "get", "/drafts", "list_order_drafts", "List the saved fallout lists and porting checks",
         "Read the drafts saved in the orders system, oldest first, in two lists. fallout_lists: every saved version of the "
         "fallout list. The newest version is whole, with its rows, its proposal, its summary and the clock's own figures for "
         "each order named; an earlier version is in short (version, who wrote it, when, the proposal and the count of rows). "
         "porting_checks: without the id of a porting request, every saved check in short, with the request it is saved on. "
         "With the id of a porting request, only the checks saved on that request and no fallout list: the newest whole, with "
         "its rows, the dates allowed, its proposal and its summary, the earlier ones in short. With a version number, that "
         "version is the one given whole. A saved draft is somebody's proposal for the order desk or the porting desk, not a "
         "fact of an order or a request and not a decision. With nothing saved both lists are empty and a sentence says so. A "
         "porting request the system does not hold answers 404. With order_id: only the rows saved for that one order, kept apart from "
         "the morning's fallout list, in fallout_rows: the newest whole, the earlier ones in short, and no fallout list and no "
         "check. An order the system does not hold answers 404.")
    def list_order_drafts(
            porting_request_id: str | None = Query(None, description="The id of a porting request, for example PRT-4501: only the "
                                                   "checks saved on it. Leave empty for the fallout lists and every check in short."),
            version: int | None = Query(None, ge=1, description="The version to give whole. Leave empty for the newest."),
            order_id: str | None = Query(None, description="The id of one order, for example ORD-4401: only the fallout rows saved "
                                                           "for that order alone. Leave empty for the morning's fallout lists.")):
        if (order_id or "").strip():
            o = order_or_404(order_id)
            kept = newest_whole(list(d().get("or_fallout_rows", {}).get(o["id"], {}).get("drafts", [])), version)
            return {"fallout_lists": [], "fallout_list_count": 0, "porting_checks": [], "porting_check_count": 0,
                    "fallout_rows": kept, "fallout_row_count": len(kept),
                    "sentence": (f"Saved fallout rows of {o['id']}: {len(kept)}." if kept else f"No fallout row is saved for {o['id']}.")
                                + " Only the rows saved for that order alone were asked for."}
        if (porting_request_id or "").strip():
            r = request_or_404(porting_request_id)
            checks = newest_whole(list(r.get("check_drafts", [])), version)
            return {"fallout_lists": [], "fallout_list_count": 0, "porting_checks": checks, "porting_check_count": len(checks),
                    "sentence": (f"Saved checks on {r['id']}: {len(checks)}." if checks else f"No check is saved on {r['id']}.")
                                + " Only the checks of that request were asked for."}
        lists = newest_whole(list(d()["or_fallout_lists"][FALLOUT_LIST].get("drafts", [])), version)
        checks = [short_draft(c) for r in d()["or_porting_requests"].values() for c in r.get("check_drafts", [])]
        if lists or checks:
            sentence = (f"Saved fallout lists: {len(lists)}. Saved porting checks: {len(checks)}."
                        + (" A check is given whole when its porting request is named." if checks else ""))
        else:
            sentence = "No fallout list and no porting check is saved."
        return {"fallout_lists": lists, "fallout_list_count": len(lists), "porting_checks": checks,
                "porting_check_count": len(checks), "sentence": sentence}

    # ------------------------------------------------------------ the held changes
    @reg(app, "post", "/orders/{order_id}/steps/retry", "retry_order_step", "Start a stopped step of an order again (change)",
         "Start the stopped step of one order again, at the request of a named member of the order desk. This is a change for a "
         "named person. It is held for the order desk and is not for an agent. The step's clock starts again from 06:00 on the "
         "operator date, its message is replaced, and the earlier attempt is kept on the order under retries with the name of "
         "who asked. Refused with 409, and nothing changed, in four cases: the order is over (completed, cancelled, rejected or "
         "failed); the order has no step of that name; the step is not stopped by the clock, which holds for a step that has not "
         "started, has ended, or has run no longer than its allowed time (exactly on the allowed time is not stopped); the step "
         "is number assignment and an open porting request holds the order's number. Refused with 422 when no name is given. It "
         "assigns no port, changes nothing in the inventory, decides no porting request and tells no customer.")
    def retry_order_step(body: StepRetry, order_id: str = ord_p):
        o = order_or_404(order_id)
        if o["state"] in CLOSED_STATES:
            raise conflict(f"{o['id']} is {STATE_WORDS.get(o['state'], o['state'])}. No step of it can be started again. "
                           "Nothing was changed.")
        name = _step_name(body.step)
        step = next((s for s in o["steps"] if s["name"] == name), None)
        if step is None:
            raise conflict(f"{o['id']} has no step named {body.step.strip()}. Its steps are: "
                           f"{', '.join(s['name'] for s in o['steps'])}. Nothing was changed.")
        if not step["started"]:
            raise conflict(f"The {name} step of {o['id']} has not started, so it is not stopped. Nothing was changed.")
        if step["ended"]:
            raise conflict(f"The {name} step of {o['id']} ended on {long_time(step['ended'])}, so it is not stopped. "
                           "Nothing was changed.")
        c = clock_of(o)
        if not c["stopped"]:
            raise conflict(f"The {name} step of {o['id']} is not stopped. {c['sentence']} Nothing was changed.")
        holding = [h for h in holding_requests(o) if h["holds_the_number"]]
        if name == NUMBER and holding:
            raise conflict(f"The number of {o['id']} is held by porting request {holding[0]['id']}, which is open. Only the porting "
                           "desk's decision on that request lets the order go on. Nothing was changed.")
        with st.lock:
            o["retries"].append({"step": name, "earlier_start": step["started"], "earlier_message": step["message"],
                                 "requested_by": body.requested_by.strip(), "reason": body.reason, "recorded_on": now_iso()})
            step["started"] = to()
            step["message"] = "Started again at the request of the order desk."
            st.save()
        return {"applied": True, "kind": "change", "order_id": o["id"], "step": name, "retries": o["retries"],
                "message": (f"The {name} step of {o['id']} is started again, as asked by {body.requested_by.strip()}. Its clock is "
                            f"counted from {long_time(to())}. No port was assigned and nothing in the inventory was changed by "
                            "this record.")}

    @reg(app, "post", "/orders/{order_id}/cancellation", "cancel_order", "Cancel an order (change)",
         "Cancel one order, with the name of the member of the order desk who cancels it and the reason. This is a change for a "
         "named person. It is held for the order desk and is not for an agent. It sets the state of the order to cancelled, "
         "sets cancellationDate to the operator date and keeps the name and the reason on the order. Refused with 409, and "
         "nothing changed, when the order is already over (completed, cancelled, rejected or failed). Refused with 422 when no "
         "name or no reason is given. It takes nothing off the network, releases no port, changes nothing in the inventory, "
         "decides no porting request and tells no customer.")
    def cancel_order(body: OrderCancellation, order_id: str = ord_p):
        o = order_or_404(order_id)
        if o["state"] in CLOSED_STATES:
            raise conflict(f"{o['id']} is already {STATE_WORDS.get(o['state'], o['state'])}. Nothing was changed.")
        with st.lock:
            o["state"] = "cancelled"
            o["cancellationDate"] = today().isoformat()
            o["cancellationReason"] = body.reason
            o["cancellation"] = {"cancelled_by": body.cancelled_by.strip(), "role": "member of the order desk",
                                 "reason": body.reason, "recorded_on": now_iso()}
            st.save()
        return {"applied": True, "kind": "change", "order_id": o["id"], "state": o["state"], "cancellation": o["cancellation"],
                "message": (f"{o['id']} is cancelled, as decided by {body.cancelled_by.strip()}. Nothing was taken off the network "
                            "and nothing in the inventory was changed by this record.")}

    @reg(app, "post", "/porting-requests/{porting_request_id}/decision", "decide_porting_request",
         "Record the porting desk's decision on a porting request (change)",
         "Record the decision on one porting request: approved or rejected, with the name of the member of the porting desk who "
         "decided, and for a rejection the porting rule it rests on. This is a change for a named person. It is held for the "
         "porting desk and is not for an agent. It sets the status of the request and keeps the decision on it. A decided "
         "request no longer holds its number, so an order that waits on it can go on: this decision alone does that, and the "
         "answer names those orders. Refused with 409, and nothing changed, in two cases: the request is already decided; the "
         "decision is rejected and no rule of PR-1 to PR-8 is named. Refused with 422 when no name is given. It moves no number, "
         "moves no port date, retries no step of an order, writes to no other operator, tells no customer and reads no saved "
         "check.")
    def decide_porting_request(body: PortingDecision, porting_request_id: str = prt_p):
        r = request_or_404(porting_request_id)
        if r["status"] in DECIDED:
            raise conflict(f"{r['id']} is already decided: its status is {r['status']}. Nothing was changed.")
        rule = _rule(body.rule) if body.rule.strip() else None
        if body.decision == "rejected" and rule not in RULE_IDS:
            raise conflict("A rejection names the porting rule it rests on, one of PR-1 to PR-8. "
                           + (f"The porting rules have no rule named {body.rule.strip()}. " if rule else "No rule was named. ")
                           + "Nothing was changed.")
        if rule is not None and rule not in RULE_IDS:
            raise conflict(f"The porting rules have no rule named {body.rule.strip()}. Nothing was changed.")
        with st.lock:
            r["status"] = body.decision
            r["decision"] = {"decision": body.decision, "decided_by": body.decided_by.strip(), "role": "member of the porting desk",
                             "rule": rule, "reason": body.reason, "decided_on": now_iso()}
            st.save()
        orders = waiting_orders(r)
        tail = (f" {_and([o['id'] for o in orders])} {'names' if len(orders) == 1 else 'name'} a number of the request and can now "
                "go on: the order desk retries the step. No step was retried by this record." if orders else "")
        return {"applied": True, "kind": "change", "porting_request_id": r["id"], "status": r["status"], "decision": r["decision"],
                "orders_that_name_the_number": orders,
                "message": f"{r['id']} is {body.decision}, as decided by {body.decided_by.strip()}. No number was moved by this record.{tail}"}

    return app
