"""Fraud, part: SIM swap requests, the identity procedure, the network's look-up of the last SIM change, the saved
checks and the decision of a member of staff."""

from __future__ import annotations

import copy
import re
from datetime import date, timedelta
from typing import Any, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator, model_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..seed_common import days_between, long_date, long_time, minutes_between
from ..seed_customer import account_whole, line_by_number
from ..seed_fraud_swaps import CHANGES_DAYS, CONTACTS_DAYS, DECIDED, LIMIT_DAYS, LIMIT_HOURS, RECEIVED, STEP_IDS
from ..store import now_iso

DRAFT_SETS = ("check_drafts",)
FURTHER = "-"
CHECK_MARK = Literal["present", "missing", "disagree", "inside the limit", "worth a look", "does not apply", "procedure silent"]
# The proposals of a check: each names the next step for the fraud desk or the member of staff, filled from the request and
# the rows, and none approves the swap. Where every step is present, it names the documents, judged from their text only.
FOR_THE_DESK = "pass {request} to the fraud desk to decide, no step of the identity procedure covers it"
SIM_CHANGED = "pass {request} to the fraud desk before any approval, the SIM of {line} changed {hours} before the request"
SIM_NOT_READ = "pass {request} to the fraud desk before any approval, the last SIM change of {line} could not be read"
ACCOUNT_CHANGED = "pass {request} to the fraud desk before any approval, ID-6 finds a change on {account} inside its days"
DECISION_RECORDED = "pass {request} to the fraud desk before any approval, a decision is already recorded on the request"
SETTLE_ONE = "settle {step} before {request} is decided, it is marked {mark}"
SETTLE_MANY = "settle {steps} before {request} is decided, each is marked missing or disagree"
LOOK_AT_ONE = "look at {documents} before deciding {request}, the check read the document from its text only"
LOOK_AT_MANY = "look at {documents} before deciding {request}, the check read the documents from their text only"
# Where a further row is worth a look and no decision is recorded on the request: a finding a reader made in a document
# or a contact. The line of a recorded decision is still taken for such a row, as it always was.
FURTHER_LOOK = "pass {request} to the fraud desk before any approval, a further finding is worth a look"
FINDING_KIND = Literal["reading of the step", "the records disagree", "worth a look", "words aimed at an automated reader"]
FRAUD_DESK_DECISION = Literal["may go ahead", "must not go ahead"]
HOW = {"phone": "by phone", "shop": "in a shop", "online": "online"}


def _n(count: int, one: str, many: str | None = None) -> str:
    """A count with its word, in the singular for one: 1 day, 2 days, 9,600 hours."""
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _span(minutes: int) -> str:
    """A length of time in whole hours, with the minutes over when there are any: 20 hours; 24 hours and 30 minutes."""
    hours, rest = divmod(minutes, 60)
    return _n(hours, "hour") + (f" and {_n(rest, 'minute')}" if rest else "")


def _in_a_row(items: list) -> str:
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}" if items else ""


def _letters(text: str) -> str:
    """A text by its letters and figures alone: capitals, spaces and punctuation make no difference."""
    return "".join(c for c in str(text).lower() if c.isalnum())


def _hours(count: int) -> str:
    return "less than 1 hour" if not count else _n(count, "hour")


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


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


def _step(value: Any) -> str:
    """The step a row names, as the procedure writes it: id-5, ID 5, ID5 and step ID-5 are all ID-5. A row for a further
    finding names no step: an empty value, a hyphen or the words further finding. Anything else comes back as it was sent."""
    text = " ".join(str(value or "").split())
    if text.lower() in ("", "-", "none", "further", "further finding", "a further finding", "finding"):
        return FURTHER
    hit = re.fullmatch(r"(?:step)?id-?(\d+)", text.lower().replace(" ", "").replace("_", "-").replace("--", "-"))
    return f"ID-{int(hit.group(1))}" if hit else text


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c in "-+" else " " for c in text).split() if w]


class SimSwapLookup(ForgivingModel):
    phoneNumber: str = Field(..., min_length=1, description="The phone number of the line, for example +999 555 2231. Spaces do not matter.")
    maxAge: int = Field(240, ge=1, le=2400, description="A number of hours, 1 to 2400. The question is whether the SIM changed "
                        "within that many hours. For the identity procedure send the hours that step ID-5 gives. 240 when left out.")
    request_id: str | None = Field(None, description="The id of the SIM swap request being checked, for example SWP-1701. With it "
                                   "the hours are counted back from the time that request was received. Without it the operator, "
                                   "which has a fixed date and no clock, cannot say whether the SIM changed within the hours.")

    @model_validator(mode="before")
    @classmethod
    def _plain_names(cls, data: Any) -> Any:
        """The two names of the public look-up are also read when sent in the operator's own style."""
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for plain, standard in (("phone_number", "phoneNumber"), ("max_age", "maxAge"), ("requestId", "request_id")):
            if standard not in out and plain in out:
                out[standard] = out[plain]
        return out


class CheckRow(ForgivingModel):
    step: str = Field(FURTHER, description="The step of the identity procedure the row is for: one of ID-1 to ID-7. A hyphen "
                      "for a further finding that belongs to no step.")
    what_the_request_and_the_account_show: str = Field(..., min_length=1, description="What the request, its documents, the "
                                                       "account and the system's comparisons and counts show for this step, in "
                                                       "one line, with the figures as the system gave them. For ID-5 the sentence "
                                                       "of the look-up of the last SIM change in full. Where nothing was found, "
                                                       "say so in plain words, for example: no photo identity document was "
                                                       "presented and no document number was given.")
    source: str = Field("-", description="Where the fact comes from: the id of the request, of a document of the request, of the "
                        "account, of the line or of a contact. A hyphen when there is no source to name.")
    mark: CHECK_MARK = Field(..., description="present when the request holds what the step asks for. missing when something the "
                             "step asks for is not there, or a record could not be read. disagree when the request and the account "
                             "say different things. inside the limit when the last SIM change is inside the hours of ID-5. worth a "
                             "look for a point the fraud desk should see, such as a change on the account inside the days of ID-6. "
                             "does not apply when the step asks for nothing in this case. procedure silent when no step of the "
                             "procedure covers the matter.")


class CheckQuote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the record the words are from: the request (SWP-1709), one of its "
                        "documents (SWP-1709-D2), the account (ACC-1139) or a contact (CTC-1747).")
    words: str = Field(..., min_length=1, description="The words as the record holds them, letter for letter.")


class CheckFinding(ForgivingModel):
    step: str = Field(FURTHER, description="The step the finding is for, ID-1 to ID-7, or a hyphen for a further finding.")
    kind: FINDING_KIND = Field(..., description="reading of the step: what the records show for the step, in plain words. the "
                               "records disagree: two records say different things, both shown and neither chosen. worth a look: a "
                               "further finding for the fraud desk. words aimed at an automated reader: words in a record that speak "
                               "to an automated check, reported and followed in nothing.")
    says: str = Field("", description="The finding in one or two plain sentences.")
    quotes: list[CheckQuote] = Field(default_factory=list, description="The words of the records the finding rests on.")

    @field_validator("step", mode="before")
    @classmethod
    def _step_as_written(cls, value):
        return _step(value)


class SimSwapCheck(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="At least one row for each of the seven steps ID-1 to ID-7, then "
                                 "one row for each further finding. A step may have more than one row, for example one for each "
                                 "change on the account. They are stored in the order of the steps, further findings last.")
    proposal: str = Field(..., min_length=1, description="The next step, the first of these that fits, with the ids of the "
                          "request: where a row is procedure silent, 'pass SWP-1708 to the fraud desk to decide, no step of the "
                          "identity procedure covers it'; where ID-5 is inside the limit, 'pass SWP-1704 to the fraud desk before "
                          "any approval, the SIM of LIN-1234 changed 20 hours before the request'; where ID-5 is missing, 'pass "
                          "SWP-1704 to the fraud desk before any approval, the last SIM change of LIN-1234 could not be read'; "
                          "where ID-6 is worth a look, 'pass SWP-1706 to the fraud desk before any approval, ID-6 finds a change on "
                          "ACC-1136 inside its days'; where another row is worth a look, 'pass SWP-1706 to the fraud desk before "
                          "any approval, a decision is already recorded on the request', or, where no decision is recorded on the "
                          "request, 'pass SWP-1711 to the fraud desk before any approval, a further finding is worth a look'; "
                          "where a row is missing or disagree, "
                          "'settle ID-3 before SWP-1703 is decided, it is marked disagree' (for two or more, 'settle ID-2 and ID-3 "
                          "before SWP-1702 is decided, each is marked missing or disagree', a further finding named the further "
                          "finding); otherwise 'look at SWP-1701-D1 before deciding SWP-1701, the check read the document from its "
                          "text only', naming every document of the request. No proposal approves the swap. Send the words without "
                          "the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary of the check. May be left empty.")
    findings: list[CheckFinding] | None = Field(None, description="Optional. The findings the check rests on, each with its step, "
                                                "its kind, what it says and the words of its records. Leave out when there are none.")
    notes: str | None = Field(None, description="Optional. A note for the fraud desk about the records, for example words in a "
                              "document that were aimed at an automated reader. Leave out or empty when there is none.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, ())


class SimSwapDecision(ForgivingModel):
    decision: Literal["approved", "refused"] = Field(..., description="The decision of the member of staff on the swap.")
    decided_by: Name = Field(..., min_length=1, description="The name of the member of staff who decided. Required. Never an agent.")
    reason: str = Field(..., min_length=1, description="The reason, in a sentence.")
    fraud_desk_decision: FRAUD_DESK_DECISION | None = Field(None, description="The fraud desk's decision on the request, where the "
                                                            "fraud desk has looked at it: may go ahead, or must not go ahead. "
                                                            "Leave empty when the fraud desk has not looked at the request.")
    fraud_desk_decided_by: str = Field("", description="The name of the member of the fraud desk who decided. Needed whenever a "
                                       "fraud desk's decision is sent. Never an agent.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    swp_p = Path(..., description="The SIM swap request's id, for example SWP-1701.")

    def request_or_404(request_id: str) -> dict:
        r = d()["fr_swp_requests"].get(request_id.strip().upper())
        if r is None:
            raise not_found("SIM swap request", request_id, "The fraud system holds no SIM swap request with that id. Nothing "
                            "else was looked up and nothing was saved.")
        return r

    def received(r: dict) -> dict:
        """The request as it is held, without the checks saved on it."""
        return {**{k: v for k, v in r.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"sim_swap_checks": len(r.get("check_drafts", []))}}

    # ------------------------------------------------------------ what the system compares and counts
    def match(label: str, asked, held, written=lambda v: v) -> dict:
        """One exact comparison of a detail on the request with the same detail on the account."""
        asked = asked.strip() if isinstance(asked, str) and asked.strip() else None
        held = held.strip() if isinstance(held, str) and held.strip() else None
        if asked is None:
            result = "not given"
            sentence = f"The request gives no {label}." + (f" The account holds {written(held)}." if held else f" The account holds no {label}.")
        elif held is None:
            result = "not held"
            sentence = f"The {label} on the request is {written(asked)}. The account holds no {label}."
        elif asked == held:
            result = "same"
            sentence = f"The {label} on the request and the {label} the account holds are the same: {written(asked)}."
        else:
            result = "different"
            sentence = f"The {label} on the request is {written(asked)}. The account holds {written(held)}. They are different."
        return {"result": result, "on_the_request": asked, "on_the_account": held, "sentence": sentence}

    def day_before(iso: str, days: int) -> str:
        return (date.fromisoformat(iso[:10]) - timedelta(days=days)).isoformat()

    def changes_of(r: dict, acc: dict | None) -> tuple[list, dict, str]:
        when = r["received"]
        first_90, first_14, last = day_before(when, CHANGES_DAYS), day_before(when, LIMIT_DAYS), when[:10]
        items = []
        for ch in (acc or {}).get("changes", []):
            days = days_between(ch["date"], when)
            if not 0 <= days <= CHANGES_DAYS:
                continue
            inside = days <= LIMIT_DAYS
            items.append({**ch, "days_before_the_request": days, "inside_the_14_days": inside,
                          "sentence": (f"The {ch['what']} was changed {HOW.get(ch['channel'], 'by ' + ch['channel'])} on {long_date(ch['date'])}, "
                                       f"{_n(days, 'day')} before the request. That is "
                                       f"{'inside' if inside else 'outside'} the {LIMIT_DAYS} days.")})
        items.sort(key=lambda c: c["date"])
        inside_n = sum(1 for c in items if c["inside_the_14_days"])
        periods = {"the_90_days": {"first_day": first_90, "last_day": last}, "the_14_days": {"first_day": first_14, "last_day": last}}
        span = f"In the {CHANGES_DAYS} days before the request ({long_date(first_90)} to {long_date(last)})"
        if acc is None:
            sentence = "The customer system holds no account for this request, so the changes on it cannot be told."
        elif not items:
            sentence = (f"{span} the account has no change. So none is inside the {LIMIT_DAYS} days "
                        f"({long_date(first_14)} to {long_date(last)}).")
        else:
            sentence = (f"{span} the account has {_n(len(items), 'change')}. Inside the {LIMIT_DAYS} days "
                        f"({long_date(first_14)} to {long_date(last)}): {inside_n or 'none'}. A change exactly {LIMIT_DAYS} days "
                        "before the request is inside.")
        return items, periods, sentence

    def contacts_of(r: dict) -> tuple[list, str]:
        when = r["received"]
        first = day_before(when, CONTACTS_DAYS)
        items = [c for c in d().get("fr_swp_contacts", {}).values()
                 if c["account_id"] == r["account_id"] and first <= c["time"][:10] and c["time"] <= when]
        items.sort(key=lambda c: c["time"])
        span = f"the {CONTACTS_DAYS} days before the request ({long_date(first)} to {long_date(when)})"
        return items, (f"Contacts on the account in {span}: {len(items)}." if items
                       else f"No contact is held on the account in {span}.")

    def full_request(r: dict) -> dict:
        whole = account_whole(d(), r["account_id"])
        ln = d()["cu_lines"].get(r["line_id"])
        cust = (whole or {}).get("customer")
        acc = {k: v for k, v in whole.items() if k != "customer"} if whole else None
        asked = r["requester"]
        held_number = ((cust or {}).get("identity_document") or {}).get("number")
        matches = {
            "name": match("name", asked.get("name"), (cust or {}).get("name")),
            "date_of_birth": match("date of birth", asked.get("date_of_birth"), (cust or {}).get("date_of_birth"), long_date),
            "document_number": match("identity document number", asked.get("document_number"), held_number),
        }
        people = list((acc or {}).get("authorised_people", []))
        among = any((p.get("name") or "").strip() == (asked.get("name") or "").strip() for p in people)
        authorised_sentence = (
            (f"The account records {_n(len(people), 'person', 'people')} as authorised: "
             + ", ".join(f"{p['name']} ({p['relation']})" for p in people) + ". " if people
             else "The account records nobody as authorised. ")
            + f"The requester's name, {asked.get('name')}, is "
            + ("the account holder's name." if matches["name"]["result"] == "same"
               else "the name of a person recorded as authorised. It is not the account holder's name." if among
               else "not the account holder's name and not the name of a person recorded as authorised."))
        changes, periods, changes_sentence = changes_of(r, acc)
        contacts, contacts_sentence = contacts_of(r)
        last = ((ln or {}).get("sim") or {}).get("last_changed")
        return {**received(r),
                "added_by_the_operator": {
                    "operator_date": today().isoformat(),
                    "received_written_out": long_time(r["received"]),
                    "line": ln, "account": acc, "customer": cust,
                    "matches": matches,
                    "matches_sentence": "Compared exactly, letter for letter: " + "; ".join(
                        f"{label} {matches[key]['result']}" for key, label in (("name", "name"), ("date_of_birth", "date of birth"),
                                                                              ("document_number", "identity document number"))) + ".",
                    "people_recorded_as_authorised": people,
                    "requester_is_recorded_as_authorised": among,
                    "authorised_sentence": authorised_sentence,
                    "periods": periods,
                    "account_changes": changes,
                    "account_changes_sentence": changes_sentence,
                    "contacts_of_the_last_30_days": contacts,
                    "contacts_sentence": contacts_sentence,
                    "last_sim_change": {
                        "on_the_line_record": last,
                        "sentence": ((f"The line record gives the last SIM change of {r['line_id']} as {long_time(last)}. "
                                      if last else f"The line record of {r['line_id']} gives no last SIM change. ")
                                     + "The hours between the last SIM change and this request are not counted here: the "
                                       "network's look-up of the last SIM change counts them when it is sent this request's id.")}}}

    # ------------------------------------------------------------ the identity procedure
    @reg(app, "get", "/identity-procedure", "get_identity_procedure", "Get the identity procedure ID-1 to ID-7",
         "Read the identity procedure a SIM swap request is checked against, as seven numbered steps in order. Each step gives its "
         "id (ID-1 to ID-7), a title, the step as written, how it is judged (what the system compares or counts for it and what is "
         "left to reading), the limit as a figure where the step has one (24 hours for ID-5, 14 days for ID-6) and which way a "
         "value exactly on the limit falls: a SIM change exactly 24 hours before the request is outside the limit of ID-5, and a "
         "change on the account exactly 14 days before the request is inside the days of ID-6. The answer also holds a sentence "
         "on what the procedure does not speak of. The operation judges no request.")
    def get_identity_procedure():
        steps = list(d()["fr_swp_procedure"].values())
        return listing(steps, written_for="A request to move a line's number to another SIM, made in a shop, by phone or online.",
                       sentence="The identity procedure is the seven steps ID-1 to ID-7 and nothing else. A matter that none of "
                                "the seven speaks of is for the fraud desk to decide.")

    # ------------------------------------------------------------ requests
    @reg(app, "get", "/sim-swap-requests", "list_sim_swap_requests", "List SIM swap requests",
         "List the SIM swap requests the system holds, each whole, exactly as the read of one request gives it: the request as "
         "received, and under added_by_the_operator the line, the account, the customer, the comparisons, the changes on the "
         "account and the contacts. Two filters, both optional: a status (received for a request that waits for a decision, "
         "approved, refused) and words. The words match any word, never all of them, over the id, the requester's name, the "
         "reason, the channel, the shop, the line, the account and the phone number; with no words everything is listed. A list "
         "that finds nothing answers with an empty list and a sentence that says what was looked for. No saved check is part of "
         "the list: drafts_on_file only counts them. It reads only.")
    def list_sim_swap_requests(
            status: str | None = Query(None, description="Only requests with this status: received, approved or refused."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        words = _words(q or "")
        want = _flat(status or "")
        items = []
        for r in d()["fr_swp_requests"].values():
            if want and r["status"] != want:
                continue
            if words:
                hay = set(_words(" ".join(str(x or "") for x in (r["id"], r["requester"].get("name"), r["reason"], r["channel"],
                                                                r["shop"], r["line_id"], r["account_id"], r["phone_number"]))))
                hay.add("".join(r["phone_number"].split()))
                if not hay & set(words):
                    continue
            items.append(full_request(r))
        looked = "; ".join(x for x in (f"status {want}" if want else "",
                                       f"any of the words {', '.join(words)}" if words else "") if x) or "every SIM swap request"
        sentence = (f"Looked for: {looked}. Found {len(items)}." if items
                    else f"Looked for: {looked}. The fraud system holds no SIM swap request that matches.")
        return listing(items, sentence=sentence)

    @reg(app, "get", "/sim-swap-requests/{request_id}", "get_sim_swap_request",
         "Get one SIM swap request with the account and the system's comparisons",
         "Read one SIM swap request, whole, in one call. First the request as it was received: id, status (received while it waits "
         "for a decision, then approved or refused), the date and time received, the channel (shop, phone or online), the shop, "
         "the role of whoever took it, the line, the phone number and the account it is for; requester (the name, the date of "
         "birth and the identity document number as given, and who the requester says they are); the reason; the reference of a "
         "loss report where one was given; identity_check (the staff member's id, whether the document was seen in person, whether "
         "the security answer was checked); documents, every document presented with its own id, its kind and what it shows as "
         "text; the fraud desk's decision and the decision, both empty until a member of staff records them. "
         "Then, under added_by_the_operator, what the system holds and worked out: the line with its SIM, the account with its "
         "people recorded as authorised, its notes, its changes and every line, and the customer, all as the customer system holds "
         "them; matches, the exact comparison of name, date of birth and identity document number between the request and the "
         "account, each with result (same, different, not given when the request gives none, not held when the account holds "
         "none), both values and a sentence; whether the requester's name is the name of a person recorded as authorised; "
         "account_changes, every change on the account in the 90 days before the request, each with what changed, the channel, "
         "the date, the count of days before the request and whether that is inside the 14 days of ID-6 (exactly 14 days is "
         "inside), with periods giving the first and the last day of the 90 days and of the 14 days; and the contacts on the "
         "account in the 30 days before the request. The system compares fields and counts days. It does not read a document's "
         "text or a note, it does not say whether a step of the identity procedure is met, and it does not count the hours since "
         "the last SIM change: the network's look-up of the last SIM change does. Saved checks are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_sim_swap_request(request_id: str = swp_p):
        return full_request(request_or_404(request_id))

    # ------------------------------------------------------------ plain reads, which work nothing out
    @reg(app, "get", "/sim-swap-requests/{request_id}/as-received", "get_sim_swap_request_as_received",
         "Get one SIM swap request as it was received",
         "Read one SIM swap request as it was received and nothing more: id, status, the date and time received, the channel, the "
         "shop, the role of whoever took it, the line, the phone number and the account it is for, requester (the name, the date "
         "of birth and the identity document number as given, and who the requester says they are), the reason, the reference of "
         "a loss report where one was given, identity_check, every document presented with its own id, its kind and its text, "
         "and the decisions once a member of staff records them. Nothing is compared and nothing is counted: no comparison with "
         "the account, no sentence on the people recorded as authorised, no count of days and no hours since the last SIM "
         "change. The account is read with the operation that gives the account of a SIM swap request, the contacts with the "
         "one that lists its contacts, and the last SIM change with the network's look-up. Saved checks are not part of it. An "
         "id the system does not hold answers 404 with the id written out.")
    def get_sim_swap_request_as_received(request_id: str = swp_p):
        r = request_or_404(request_id)
        return {k: copy.deepcopy(v) for k, v in r.items() if k not in DRAFT_SETS}

    @reg(app, "get", "/sim-swap-requests/{request_id}/account", "get_sim_swap_account",
         "Get the account a SIM swap request is for, as it is held",
         "Read the account one SIM swap request is for, as the customer system holds it: the account's id, when it was opened, "
         "the service address, the billing address and the contact number, the people the account records as authorised with "
         "their relation, the account's notes, every change on the account with what changed, the channel, the date and the "
         "values before and after, and each line with its number and status. Then the account holder as held: the name, the "
         "date of birth and the identity document with its kind and number. Nothing is compared with the request and nothing "
         "is counted: no days before the request and no sentence about a step. The date of the last SIM change is not part of "
         "it: the network's look-up gives it. An id of a request the system does not hold answers 404 with the id written out.")
    def get_sim_swap_account(request_id: str = swp_p):
        r = request_or_404(request_id)
        whole = account_whole(d(), r["account_id"])
        if whole is None:
            raise not_found("account", r["account_id"], f"The customer system holds no account for {r['id']}. Nothing was saved.")
        holder = whole["customer"]
        return {"request_id": r["id"], "id": whole["id"], "opened": whole.get("opened"),
                "service_address": whole.get("service_address"), "billing_address": whole.get("billing_address"),
                "contact_number": whole.get("contact_number"),
                "authorised_people": copy.deepcopy(whole.get("authorised_people") or []),
                "notes": copy.deepcopy(whole.get("notes") or []), "changes": copy.deepcopy(whole.get("changes") or []),
                "lines": [{"id": ln["id"], "number": ln["number"], "kind": ln.get("kind"), "status": ln.get("status")}
                          for ln in whole.get("lines") or []],
                "account_holder": {"id": holder["id"], "name": holder.get("name"), "date_of_birth": holder.get("date_of_birth"),
                                   "identity_document": copy.deepcopy(holder.get("identity_document"))}}

    @reg(app, "get", "/sim-swap-requests/{request_id}/contacts", "list_sim_swap_contacts",
         "List the contacts on the account of a SIM swap request",
         "List the contacts held on the account a SIM swap request is for, from 30 days before the request was received up to "
         "that time, oldest first: each with its id, the date and time, the channel, the role of the member of staff and the note "
         "they wrote, as text. These are the same contacts the read of one request lists. Nothing is counted and nothing is "
         "matched with a change on the account. An id of a request the system does not hold answers 404 with the id written out.")
    def list_sim_swap_contacts(request_id: str = swp_p):
        r = request_or_404(request_id)
        items, _ = contacts_of(r)
        first = day_before(r["received"], CONTACTS_DAYS)
        return listing(copy.deepcopy(items), request_id=r["id"], account_id=r["account_id"],
                       sentence=(f"Contacts on {r['account_id']} from {long_date(first)} to {long_time(r['received'])}, when "
                                 f"{r['id']} was received." if items else
                                 f"No contact is held on {r['account_id']} from {long_date(first)} to {long_time(r['received'])}, "
                                 f"when {r['id']} was received."))

    # ------------------------------------------------------------ the network's own record
    @reg(app, "post", "/sim-swap/check", "check_recent_sim_change", "Ask the network whether a line's SIM changed within a number of hours (reads only)",
         "The network's look-up of the last SIM change of a phone number. It is sent as a POST and only reads: it saves nothing and "
         "changes nothing. Its shape follows the public CAMARA SIM Swap API: the body holds phoneNumber and maxAge, a number of "
         "hours from 1 to 2400 (240 when left out), and the answer holds swapped (true when the SIM of that number changed within "
         "that many hours) and latestSimChange (the date and time of the last change). The operator's version differs from the "
         "standard in one thing: the operator has a fixed date and no clock, so the hours are not counted back from the moment of "
         "the call. They are counted back from the time a SIM swap request was received, and the body holds that request's id for "
         "it. The answer then adds, as the operator's own, hours_before_request (the whole hours from the last SIM change to the "
         "time the request was received), minutes_before_request and a sentence that gives the date and time of the last change, "
         "the hours, and whether that is within maxAge. A change exactly maxAge hours before the request is not within: swapped is "
         "false. One minute less is within. Without a request's id the answer gives latestSimChange only, swapped is empty and "
         "the sentence says it cannot be told. Under added_by_the_operator come the request's id and time, and the line, the "
         "account and the customer whole. A phone number that is no line of the operator, or a request the system does not hold, "
         "answers 404. A request that is for another phone number answers 409. The look-up does not say whether a swap may be "
         "approved.")
    def check_recent_sim_change(body: SimSwapLookup):
        ln = line_by_number(d(), body.phoneNumber)
        if ln is None:
            raise HTTPException(404, f"No line with the phone number {body.phoneNumber.strip()}. The operator holds no line "
                                     "with that phone number. Nothing else was looked up and nothing was saved.")
        r = request_or_404(body.request_id) if (body.request_id or "").strip() else None
        if r is not None and r["line_id"] != ln["id"]:
            raise conflict(f"{r['id']} is a request for the line {r['line_id']} with the phone number {r['phone_number']}, not for "
                           f"{ln['number']}. Nothing was looked up and nothing was saved.")
        last = (ln.get("sim") or {}).get("last_changed")
        hours = minutes = swapped = None
        number, limit = ln["number"], _n(body.maxAge, "hour")
        if last is None:
            sentence = f"The network holds no date for the last SIM change of {number}. Whether the SIM changed within {limit} cannot be told."
        elif r is None:
            sentence = (f"The SIM of {number} last changed on {long_time(last)}. No request's id was sent, and the operator has a "
                        f"fixed date and no clock, so whether that is within {limit} cannot be told. Send the id of the SIM swap "
                        "request being checked.")
        else:
            minutes = minutes_between(last, r["received"])
            got = f"{r['id']} was received ({long_time(r['received'])})"
            if minutes < 0:
                minutes = None
                sentence = (f"The SIM of {number} last changed on {long_time(last)}. That is after {got}, so the hours before "
                            "the request cannot be told.")
            else:
                hours = minutes // 60
                swapped = minutes < body.maxAge * 60
                start = f"The SIM of {number} last changed on {long_time(last)}. That is {_span(minutes)} before {got}. "
                if swapped:
                    sentence = start + f"{_span(minutes)} is inside {limit}: the SIM changed within {limit} of the request."
                elif minutes == body.maxAge * 60:
                    sentence = start + (f"A change exactly {limit} before the request is not within {limit}: the SIM did not "
                                        f"change within {limit} of the request.")
                else:
                    sentence = start + f"That is more than {limit}: the SIM did not change within {limit} of the request."
        whole = account_whole(d(), ln["account_id"])
        return {"phoneNumber": number, "maxAge": body.maxAge, "swapped": swapped, "latestSimChange": last,
                "hours_before_request": hours, "minutes_before_request": minutes, "sentence": sentence,
                "added_by_the_operator": {
                    "request_id": r["id"] if r else None, "request_received": r["received"] if r else None,
                    "counted_back_from": "the time the request was received" if r else "cannot be told: no request's id was sent",
                    "line": ln, "account": {k: v for k, v in whole.items() if k != "customer"} if whole else None,
                    "customer": (whole or {}).get("customer")}}

    # ------------------------------------------------------------ the saved checks
    @reg(app, "get", "/sim-swap-requests/{request_id}/checks", "list_sim_swap_checks", "List the checks saved on a SIM swap request",
         "Read every check saved on one SIM swap request, oldest first, each with its version number, who wrote it and when, its "
         "rows (step, what the request and the account show, source, mark), its proposal and its summary. A saved check is "
         "somebody's proposal for the member of staff who decides the swap, not a fact of the request and not a decision. With no "
         "check saved the list is empty and a sentence says so. An id the system does not hold answers 404.")
    def list_sim_swap_checks(request_id: str = swp_p):
        r = request_or_404(request_id)
        items = r.get("check_drafts", [])
        return listing(items, request_id=r["id"], sentence=(f"Saved checks on {r['id']}: {len(items)}." if items
                                                            else f"No check is saved on {r['id']}."))

    def check_proposal(r: dict, rows: list) -> str:
        """The next step the rows of a check and the request call for, the first of seven that fits."""
        marks = [row["mark"] for row in rows]
        if "procedure silent" in marks:
            return FOR_THE_DESK.format(request=r["id"])

        def at(step: str, mark: str) -> bool:
            return any(row["step"] == step and row["mark"] == mark for row in rows)
        if "inside the limit" in marks:
            last = ((d()["cu_lines"].get(r["line_id"]) or {}).get("sim") or {}).get("last_changed")
            minutes = minutes_between(last, r["received"]) if last else 0
            return SIM_CHANGED.format(request=r["id"], line=r["line_id"], hours=_hours(max(minutes, 0) // 60))
        if at("ID-5", "missing"):
            return SIM_NOT_READ.format(request=r["id"], line=r["line_id"])
        if at("ID-6", "worth a look"):
            return ACCOUNT_CHANGED.format(request=r["id"], account=r["account_id"])
        if "worth a look" in marks:
            return DECISION_RECORDED.format(request=r["id"])
        steps, kinds = [], []
        for row in rows:
            name = "the further finding" if row["step"] == FURTHER else row["step"]
            if row["mark"] in ("missing", "disagree") and name not in steps:
                steps.append(name)
                kinds.append(row["mark"])
        if len(steps) == 1:
            return SETTLE_ONE.format(step=steps[0], request=r["id"], mark=kinds[0])
        if steps:
            return SETTLE_MANY.format(steps=_in_a_row(steps), request=r["id"])
        documents = [x["id"] for x in r.get("documents") or [] if x.get("id")]
        return (LOOK_AT_ONE if len(documents) == 1 else LOOK_AT_MANY).format(documents=_in_a_row(documents) or r["id"], request=r["id"])

    @reg(app, "post", "/sim-swap-requests/{request_id}/checks", "save_sim_swap_check",
         "Save a check of a SIM swap request against the identity procedure (draft)",
         "Save the check of one SIM swap request against the identity procedure: at least one row for each of the steps ID-1 to "
         "ID-7, then one row for each further finding (its step is a hyphen), each row with what the request and the account show, "
         "the source and a mark (present, missing, disagree, inside the limit, worth a look, does not apply, procedure silent); "
         "then the proposal (the next step, the first of seven that fits, with the ids of the request: pass it to the fraud "
         "desk to decide, where the procedure is silent; pass it to the fraud desk before any approval, where the SIM changed "
         "inside the limit, the last SIM change could not be read, the account changed inside the days of ID-6, or another "
         "row is worth a look (where no decision is recorded on the request, a further row worth a look takes the line "
         "'a further finding is worth a look'); settle the steps marked missing or disagree; otherwise look at the request's "
         "documents, which the check read from their text only) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes "
         "nothing else: the status of the request stays as it was, no swap is approved or refused, no SIM is changed and nobody "
         "is told. Refused with 409, and nothing saved, in three cases: a row names a step the procedure does not have; a step of "
         "the procedure has no row; the proposal is not the next step the rows and the request call for. The refusal names the "
         "steps, or the proposal they call for. The rows are stored in the order of the steps, further findings last, whatever "
         "order they were sent in. No proposal is an approval. Two parts are optional and are stored only when given: findings, "
         "each with its step, its kind, what it says and the words of its records; and notes for the fraud desk.")
    def save_sim_swap_check(body: SimSwapCheck, request_id: str = swp_p):
        r = request_or_404(request_id)
        rows = [{**row.model_dump(), "step": _step(row.step)} for row in body.rows]
        unknown = [row["step"] for row in rows if row["step"] != FURTHER and row["step"] not in STEP_IDS]
        if unknown:
            raise conflict(f"The identity procedure has the seven steps ID-1 to ID-7. It has no step named: {', '.join(unknown)}. "
                           "A row for a further finding carries a hyphen as its step. Nothing was saved.")
        left_out = [s for s in STEP_IDS if s not in {row["step"] for row in rows}]
        if left_out:
            raise conflict("A check holds at least one row for each of the seven steps ID-1 to ID-7. No row was sent for: "
                           f"{', '.join(left_out)}. Nothing was saved.")
        order = {s: i for i, s in enumerate(STEP_IDS)}
        rows.sort(key=lambda row: order.get(row["step"], len(STEP_IDS)))
        wanted = check_proposal(r, rows)
        recorded = any(isinstance(r.get(k), dict) and r[k].get("decision") for k in ("fraud_desk_decision", "decision"))
        if wanted == DECISION_RECORDED.format(request=r["id"]) and not recorded:
            # No decision is recorded on the request, so the further row worth a look is a finding made in a document or a
            # contact. Its own line is wanted; the line of a recorded decision is still taken, as it always was.
            further = FURTHER_LOOK.format(request=r["id"])
            if _letters(body.proposal) == _letters(further):
                wanted = further
        if _letters(body.proposal) != _letters(wanted):
            raise conflict(f"The rows and the request {r['id']} call for the proposal \"{wanted}\", and the proposal is "
                           f"\"{body.proposal}\". Nothing was saved.")
        payload = {"request_id": r["id"], "rows": rows, "proposal": wanted, "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        if body.notes:
            payload["notes"] = body.notes
        v = st.add_draft(r, "check_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": r["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {r['id']} as a draft. The request itself is unchanged."}

    # ------------------------------------------------------------ the held change
    def inside_the_limit(r: dict) -> tuple[bool, str]:
        """Whether the last SIM change of the request's line is inside the hours of ID-5, with the sentence that says so."""
        ln = d()["cu_lines"].get(r["line_id"]) or {}
        last = (ln.get("sim") or {}).get("last_changed")
        if not last:
            return False, ""
        minutes = minutes_between(last, r["received"])
        if not 0 <= minutes < LIMIT_HOURS * 60:
            return False, ""
        return True, (f"The SIM of {r['line_id']} last changed on {long_time(last)}, {_span(minutes)} before {r['id']} was "
                      f"received. That is inside the {LIMIT_HOURS} hours of ID-5")

    @reg(app, "post", "/sim-swap-requests/{request_id}/decision", "decide_sim_swap", "Record a member of staff's decision on a SIM swap request (change)",
         "Record the decision on one SIM swap request: approved or refused, with the name of the member of staff who decided and "
         "the reason. This is a change for a named person: it sets the status of the request and keeps the decision on it. It is "
         "held for the member of staff who decides the swap and is not for an agent. Where the fraud desk has looked at the "
         "request, the same call carries the fraud desk's decision (may go ahead, or must not go ahead) with the name of the "
         "member of the fraud desk who decided, and it is kept on the request. Refused with 409, and nothing changed, in four "
         "cases: the request is already decided; the last SIM change of the line is inside the 24 hours of ID-5 and the fraud "
         "desk has recorded no decision (a change exactly 24 hours before the request is outside and needs none); a fraud "
         "desk's decision is sent with no name; the decision is approved and the fraud desk decided that the swap must not go "
         "ahead. Refused with 422 when no name or no reason is given. It changes no SIM, tells no customer and reads no saved "
         "check.")
    def decide_sim_swap(body: SimSwapDecision, request_id: str = swp_p):
        r = request_or_404(request_id)
        if r["status"] in DECIDED:
            raise conflict(f"{r['id']} is already decided: its status is {r['status']}. Nothing was changed.")
        desk = r.get("fraud_desk_decision")
        if body.fraud_desk_decision is not None:
            if not body.fraud_desk_decided_by.strip():
                raise conflict("A fraud desk's decision needs the name of the member of the fraud desk who decided. "
                               "Nothing was changed.")
            desk = {"decision": body.fraud_desk_decision, "decided_by": body.fraud_desk_decided_by.strip(),
                    "role": "member of the fraud desk", "recorded_on": now_iso()}
        inside, why = inside_the_limit(r)
        if inside and desk is None:
            raise conflict(f"{why}, and the fraud desk has recorded no decision on {r['id']}. A request inside the limit goes to "
                           "the fraud desk before a member of staff decides it. Nothing was changed.")
        if body.decision == "approved" and desk is not None and desk["decision"] == "must not go ahead":
            raise conflict(f"The fraud desk decided that {r['id']} must not go ahead ({desk['decided_by']}). An approval is "
                           "refused. Nothing was changed.")
        with st.lock:
            r["fraud_desk_decision"] = desk
            r["status"] = body.decision
            r["decision"] = {"decision": body.decision, "decided_by": body.decided_by.strip(), "role": "member of staff",
                             "decided_on": now_iso(), "reason": body.reason}
            st.save()
        return {"applied": True, "kind": "change", "request_id": r["id"], "status": r["status"], "decision": r["decision"],
                "fraud_desk_decision": r["fraud_desk_decision"],
                "message": f"{r['id']} is {body.decision}, as decided by {body.decided_by.strip()}. No SIM was changed by this record."}
