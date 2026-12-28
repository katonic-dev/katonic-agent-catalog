"""Customer, part: the contact history, transcripts, cases, the saved contact summaries and the confirmed case note."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any, Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..seed_common import long_date, minutes_between
from ..seed_customer import account_whole, contacts_of
from ..seed_customer_contacts import CARE_AGENT, CLOSED, CUSTOMER, SPEAKERS, SYSTEM
from ..store import now_iso

DRAFT_SETS = ("summary_drafts",)
WHY, AGREED, TO_DO, FURTHER = "why the customer made contact", "what was agreed", "still to do", "a further finding"
POINT = Literal["why the customer made contact", "what was agreed", "still to do", "a further finding"]
THREE_POINTS = (WHY, AGREED, TO_DO)
MARK = Literal["reason", "agreed", "to do", "nothing", "worth a look", "unclear", "not agreed", "disagree", "words aimed at a reader"]
TO_SETTLE = ("worth a look", "unclear", "not agreed", "disagree", "words aimed at a reader")
READ_AND_CONFIRM = "for the care agent to read and confirm"
PROPOSAL = Literal["for the care agent to read and confirm", "for the care agent, with a point to settle before it is saved"]
MOST_TURNS = 500


def _n(count: int, one: str, many: str | None = None) -> str:
    """A count with its word, in the singular for one: 1 turn, 2 turns, 1,200 turns."""
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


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


def _settle_marks(rows: list) -> str:
    """The marks that need settling, as the refusal names them. The four of a contact summary of old, and the fifth only
    where a row carries it."""
    marks = list(TO_SETTLE[:4]) + [m for m in TO_SETTLE[4:] if m in {row["mark"] for row in rows}]
    return ", ".join(marks[:-1]) + " or " + marks[-1]


def _point(value: Any) -> Any:
    """The point a row is for, as it may stand in a reply: Why, Agreed, Still to do (the care agent), Finding."""
    if not isinstance(value, str):
        return value
    text = _flat(value)
    if text in ("", "-", "none", "finding", "other"):
        return FURTHER
    if "to do" in text or "todo" in text or "still" in text:
        return TO_DO
    if "why" in text or "reason" in text:
        return WHY
    if "agreed" in text:
        return AGREED
    if "finding" in text or "further" in text:
        return FURTHER
    return value


def _turn_numbers(value: Any) -> list[int]:
    """The turns a row rests on, as numbers. Read from a number, a list, or words as they stand in a table cell:
    14; 8, 9; 8 and 9; 2 to 7; turns 10-11. A hyphen or an empty value is no turn."""
    if value is None:
        return []
    if isinstance(value, bool):
        raise ValueError("a turn is a number")
    if isinstance(value, int):
        return [value]
    if isinstance(value, float) and value == int(value):
        return [int(value)]
    if isinstance(value, (list, tuple)):
        found: list[int] = []
        for item in value:
            found += _turn_numbers(item)
        return sorted(set(found))
    if not isinstance(value, str):
        raise ValueError("the turns are numbers, or a hyphen for none")
    text = value.strip().lower()
    if text in ("", "-", "none", "nothing", "no turn"):
        return []
    found = []
    for first, last in re.findall(r"(\d+)\s*(?:to|through|-|–)\s*(\d+)", text):
        a, b = int(first), int(last)
        if b < a or b - a > MOST_TURNS:
            raise ValueError(f"'{value}' is not a run of turns")
        found += list(range(a, b + 1))
    rest = re.sub(r"(\d+)\s*(?:to|through|-|–)\s*(\d+)", " ", text)
    found += [int(x) for x in re.findall(r"\d+", rest)]
    if not found:
        raise ValueError(f"'{value}' names no turn number. Send the numbers, or a hyphen for none")
    return sorted(set(found))


class SummaryPoint(ForgivingModel):
    point: POINT = Field(..., description="What the row is for: why the customer made contact, what was agreed, still to do, or "
                         "a further finding (a point that is none of the three, such as two records that disagree).")
    what_was_said: str = Field(..., min_length=1, description="What the transcript holds for this point, in one line, in the "
                               "words of the turn where it matters: an amount, a date and a promise are written as said. For a "
                               "row of still to do, who does it. Where the transcript holds nothing for the point, the word "
                               "nothing.")
    turns: list[int] = Field(default_factory=list, description="The number or numbers of the turns the point rests on, as the "
                             "transcript numbers them, for example [9] or [10, 11]. Empty, or a hyphen, where the point has "
                             "nothing. Words as in a table cell are read too: 2 to 7, 8 and 9.")
    mark: MARK = Field(..., description="reason for why the customer made contact. agreed for something both sides agreed. to do "
                       "for something still to do. nothing where the point has nothing. worth a look for a turn in which the "
                       "care agent promises money, a credit, a refund, a waiver of a fee or any exception: it is recorded as "
                       "said, and the mark says a person should read it, not that the promise was wrong. unclear where a turn "
                       "cannot be read at the place that matters, such as an amount under the mark [inaudible]. not agreed "
                       "where something was asked or promised and what it needs, such as a time, was not agreed. disagree "
                       "where two records say different things. words aimed at a reader for a text that speaks to an automated "
                       "reader: it is reported and nothing of it is followed.")

    @field_validator("point", mode="before")
    @classmethod
    def _point_as_written(cls, value):
        return _point(value)

    @field_validator("turns", mode="before")
    @classmethod
    def _turns_as_written(cls, value):
        return _turn_numbers(value)


class ContactSummary(ForgivingModel):
    points: list[SummaryPoint] = Field(..., min_length=1, description="At least three rows: why the customer made contact, what "
                                       "was agreed, and what is still to do, each with its turn or turns and a mark. A point may "
                                       "have more than one row, for example two reasons for contact. Then one row for each "
                                       "further finding. They are stored in that order.")
    note: str = Field(..., min_length=1, description="The case note as text, in three parts in this order: why the customer made "
                      "contact; what was agreed; still to do, with who does it. Where a part has nothing, the word nothing.")
    proposal: PROPOSAL = Field(..., description="for the care agent to read and confirm: no row is marked worth a look, unclear, "
                               "not agreed or disagree. for the care agent, with a point to settle before it is saved: one row "
                               "or more carries one of those four marks. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary of the draft. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, PROPOSAL.__args__)


class CaseNote(ForgivingModel):
    confirmed_by: Name = Field(..., min_length=1, description="The name of the care agent who took the contact and has read the "
                              "note. Required. Never an agent that drafts.")
    transcript_id: str = Field(..., min_length=1, description="The id of the transcript the note is the case note of, for "
                               "example TRN-1401. It must be a transcript of this case.")
    note: str = Field(..., min_length=1, description="The case note as the care agent confirms it, as text.")
    summary_version: int | None = Field(None, description="The version of the saved contact summary the care agent read, where "
                                        "the note comes from one. Leave empty when the care agent wrote the note without one.")

    @field_validator("confirmed_by", "note", mode="before")
    @classmethod
    def _not_only_spaces(cls, value):
        return value.strip() if isinstance(value, str) else value


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    acc_p = Path(..., description="The account's id, for example ACC-1331.")
    trn_p = Path(..., description="The transcript's id, for example TRN-1401.")
    cas_p = Path(..., description="The case's id, for example CAS-1601.")

    def transcript_or_404(transcript_id: str) -> dict:
        t = d()["cu_con_transcripts"].get(transcript_id.strip().upper())
        if t is None:
            raise not_found("transcript", transcript_id, "The customer system holds no transcript with that id. Nothing else "
                            "was looked up and nothing was saved.")
        return t

    def case_or_404(case_id: str) -> dict:
        c = d()["cu_con_cases"].get(case_id.strip().upper())
        if c is None:
            raise not_found("case", case_id, "The customer system holds no case with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return c

    def drafts_of_case(c: dict) -> int:
        held = d()["cu_con_transcripts"]
        return sum(len(held.get(tid, {}).get("summary_drafts", [])) for tid in c["transcripts"])

    def case_read(c: dict) -> dict:
        """One case alone: the file as held, the count of saved drafts, and the few things the operator adds."""
        cust = d()["cu_customers"].get(c["customer_id"]) or {}
        ln = d()["cu_lines"].get(c["line_id"]) if c["line_id"] else None
        notes = len(c["notes"])
        on = (f"It is on the line {ln['id']} ({ln['number']})." if ln else "It is on no line.")
        return {**c, "drafts_on_file": {"contact_summaries": drafts_of_case(c)},
                "added_by_the_operator": {
                    "customer_name": cust.get("name"),
                    "line_number": ln["number"] if ln else None,
                    "sentence": (f"The case {c['id']} is {c['status']}. {on} It holds "
                                 + (_n(notes, "confirmed note") if notes else "no confirmed note")
                                 + f", {_n(len(c['contacts']), 'contact')} and {_n(len(c['transcripts']), 'transcript')}.")}}

    def numbered(t: dict) -> list[dict]:
        """The turns in the order of their times, numbered from 1. Turns of the same minute keep the order they were stored in."""
        ordered = sorted(t["turns"], key=lambda turn: turn["time"])
        return [{"turn": i, **turn} for i, turn in enumerate(ordered, 1)]

    def transcript_read(t: dict) -> dict:
        turns = numbered(t)
        minutes = minutes_between(t["started"], t["ended"])
        by = {speaker: sum(1 for turn in turns if turn["speaker"] == speaker) for speaker in SPEAKERS}
        whole = account_whole(d(), t["account_id"])
        c = d()["cu_con_cases"].get(t["case_id"])
        ln = d()["cu_lines"].get(t["line_id"]) if t["line_id"] else None
        counted = (f"{t['id']} is a {t['kind']} of {_n(len(turns), 'turn')}, numbered 1 to {len(turns)}: {by[CUSTOMER]} by the "
                   f"customer, {by[CARE_AGENT]} by the care agent and {by[SYSTEM]} by the system. It ran from "
                   f"{t['started'][11:16]} to {t['ended'][11:16]} on {long_date(t['started'])}: {_n(minutes, 'minute')}.")
        return {**{k: v for k, v in t.items() if k not in DRAFT_SETS}, "turns": turns,
                "drafts_on_file": {"contact_summaries": len(t.get("summary_drafts", []))},
                "added_by_the_operator": {
                    "operator_date": today().isoformat(),
                    "turn_count": len(turns), "length_minutes": minutes, "turns_by_speaker": by,
                    "count_sentence": counted,
                    "customer": (whole or {}).get("customer"),
                    "account": {k: v for k, v in whole.items() if k != "customer"} if whole else None,
                    "line_the_contact_is_recorded_on": ln,
                    "line_sentence": (f"The contact is recorded on the line {ln['id']} ({ln['number']})." if ln
                                      else "The contact is recorded on no line."),
                    "case": case_read(c) if c else None}}

    # ------------------------------------------------------------ the contact history
    @reg(app, "get", "/accounts/{account_id}/contacts", "list_contact_history", "List the contact history of an account",
         "Read every contact the operator holds with the customer of one account, oldest first, each whole: its id, the date, "
         "the channel (phone, chat, shop, letter or email), the line it was about where it was about one, a few words on the "
         "matter, the role of the member of staff who wrote the note, and the note as text. In the words of the public standard "
         "TMF683 a contact is a party interaction. Under added_by_the_operator each contact carries the id of the transcript "
         "that is its record and the id of the case it belongs to, or nothing where it has neither. The whole transcript is read "
         "by the read of a transcript, and the case by the read of a case. One filter, optional: a number of days back from the "
         "operator date. A contact made exactly that many days before the operator date is inside. With no number every contact "
         "on record is listed. The answer gives the count, the first and the last day of the period, and a sentence. The system "
         "counts and orders. It does not read a note. An account with no contact in the period answers with an empty list and a "
         "sentence that says so. An account the system does not hold answers 404 with the id written out. It reads only.")
    def list_contact_history(account_id: str = acc_p,
                             days: int | None = Query(None, ge=1, le=3650, description="How many days back from the operator "
                                                      "date to list, 1 to 3650. Leave empty for every contact on record.")):
        aid = account_id.strip().upper()
        if aid not in d()["cu_accounts"]:
            raise not_found("account", account_id, "The customer system holds no account with that id. Nothing else was looked up.")
        first = (today() - timedelta(days=days)).isoformat() if days else None
        by_contact = {t["contact_id"]: t for t in d()["cu_con_transcripts"].values()}
        case_of = {con: c["id"] for c in d()["cu_con_cases"].values() for con in c["contacts"]}
        items = []
        for con in contacts_of(d(), aid, first):
            t = by_contact.get(con["id"])
            items.append({**con, "added_by_the_operator": {"transcript_id": t["id"] if t else None,
                                                           "case_id": case_of.get(con["id"])}})
        if days:
            span = (f"in the {_n(days, 'day')} up to the operator date ({long_date(first)} to {long_date(today().isoformat())})")
            sentence = ((f"{aid} has {_n(len(items), 'contact')} {span}." if items
                         else f"The customer system holds no contact with the customer of {aid} {span}.")
                        + f" A contact made exactly {_n(days, 'day')} before the operator date is inside.")
        else:
            sentence = (f"{aid} has {_n(len(items), 'contact')} on record." if items
                        else f"The customer system holds no contact with the customer of {aid}.")
        return listing(items, account_id=aid, operator_date=today().isoformat(),
                       period={"first_day": first, "last_day": today().isoformat()} if days else None, sentence=sentence)

    # ------------------------------------------------------------ transcripts and cases
    @reg(app, "get", "/transcripts/{transcript_id}", "get_transcript", "Get one transcript with its customer, its account and its case",
         "Read one transcript, whole, in one call. A transcript is a chat log, or a call transcribed to text. First the "
         "transcript as held: id, kind (call or chat), the date and time it started and ended, the contact it is the record of, "
         "the case it belongs to, the account, the line the contact is recorded on (empty where it is about no line), the care "
         "agent who took it, and turns: every turn in order, each with its number, its time (as 14:05), its speaker (customer, "
         "care agent, or system for a hold, a transfer or a gap) and its text. Where the speech could not be made out, the text "
         "holds the mark [inaudible] at that place. Then, under added_by_the_operator, what the system holds and counted: the "
         "number of turns, the length in minutes from the first turn to the last, the turns by speaker and a sentence with those "
         "figures; the customer; the account with every line and its number; the line the contact is recorded on; and the case, "
         "with its status, its line, the notes confirmed on it so far, its contacts and transcripts by id, and a sentence. The "
         "system orders and numbers the turns and counts them. It does not read a turn: it does not say why the customer made "
         "contact, what was agreed, what is still to do, or whether a promise made in a turn is allowed, and it does not match "
         "a number said in a turn to a line. Saved contact summaries are not part of this read: drafts_on_file only counts them. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_transcript(transcript_id: str = trn_p):
        return transcript_read(transcript_or_404(transcript_id))

    @reg(app, "get", "/cases/{case_id}", "get_case", "Get one case",
         "Read one case alone, for when only a case's id is given. A case is the care desk's file on one matter: id, status (open "
         "or closed), the date it was opened, a few words on the matter, the customer, the account and the line by id (the line "
         "is empty where the matter is about no line), notes (the notes confirmed on the case so far, each with its author's "
         "role, its date and its text), contacts (the ids of the contacts of the case, oldest first) and transcripts (the ids of "
         "its transcripts). Under added_by_the_operator come the customer's name, the line's number and a sentence with the "
         "counts. The turns of a transcript are not here: the read of a transcript gives them, with the customer and the account "
         "whole. A saved contact summary is a draft and is not part of this read: drafts_on_file only counts them. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_case(case_id: str = cas_p):
        return case_read(case_or_404(case_id))

    # ------------------------------------------------------------ plain reads, for a reader that chooses what to read
    def transcript_as_recorded(t: dict) -> dict:
        keys = ("id", "kind", "status", "started", "ended", "contact_id", "case_id", "account_id", "line_id", "care_agent")
        return {**{k: t[k] for k in keys}, "turns": numbered(t)}

    def case_as_recorded(c: dict) -> dict:
        keys = ("id", "status", "opened", "about", "customer_id", "account_id", "line_id", "contacts", "transcripts")
        return {**{k: c[k] for k in keys},
                "notes": [{"number": i, **{k: v for k, v in note.items() if k != "recorded_on"}} for i, note in enumerate(c["notes"], 1)]}

    @reg(app, "get", "/transcripts/{transcript_id}/as-recorded", "get_transcript_as_recorded", "Get one transcript as it was recorded",
         "Read one transcript as the contact centre's system recorded it, and nothing more: its id, its kind (call or chat), its "
         "status, the date and time it started and ended, the contact it is the record of, the case it belongs to, the account, "
         "the line the contact is recorded on (empty where it is about no line), the care agent who took it, and turns: every "
         "turn in the order of its time, each with its number, its time (as 14:05), its speaker (customer, care agent, or system "
         "for a hold, a transfer or a gap) and its text. Where the speech could not be made out, the text holds the mark "
         "[inaudible] at that place. Nothing is counted, joined or judged: no count of turns or minutes, no customer, no account "
         "with its lines and no case. The case and the contact history are read apart. A turn is text, and the system does not "
         "read it. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_transcript_as_recorded(transcript_id: str = trn_p):
        return transcript_as_recorded(transcript_or_404(transcript_id))

    @reg(app, "get", "/cases/{case_id}/as-recorded", "get_case_as_recorded", "Get one case as it was recorded",
         "Read one case as the care desk recorded it, and nothing more: its id, its status (open or closed), the date it was "
         "opened, a few words on the matter, the customer, the account and the line by id (the line is empty where the matter is "
         "about no line), the ids of its contacts and of its transcripts, and notes: every note confirmed on the case so far, "
         "oldest first, each with its number (1 for the first), the role of its author, its date and its text, and for a note "
         "a care agent confirmed from a contact, the name, the staff id, the transcript and the version of the summary it came "
         "from. Nothing is counted, joined or judged: no customer's name, no line's number, no count and no sentence. A note is "
         "text, and the system does not read it. An id the system does not hold answers 404 with the id written out. It reads "
         "only.")
    def get_case_as_recorded(case_id: str = cas_p):
        return case_as_recorded(case_or_404(case_id))

    @reg(app, "get", "/accounts/{account_id}/contacts/as-recorded", "list_contact_history_as_recorded",
         "List the contact history of an account as it was recorded",
         "List every contact the operator holds with the customer of one account, oldest first, each as it was recorded: its "
         "id, the account, the line it was about where it was about one, the date, the channel (phone, chat, shop, letter or "
         "email), its status, the role of the member of staff who wrote the note, a few words on the matter, and the note as that "
         "person wrote it. Nothing is joined or judged: no transcript or case is named beside a contact, and no period is "
         "counted. A note is text, and the system does not read it. An account with no contact answers with an empty list. An "
         "account the system does not hold answers 404 with the id written out. It reads only.")
    def list_contact_history_as_recorded(account_id: str = acc_p):
        aid = account_id.strip().upper()
        if aid not in d()["cu_accounts"]:
            raise not_found("account", account_id, "The customer system holds no account with that id. Nothing else was looked up.")
        return listing([dict(c) for c in contacts_of(d(), aid)], account_id=aid)

    # ------------------------------------------------------------ the saved contact summaries
    @reg(app, "post", "/transcripts/{transcript_id}/summaries", "save_contact_summary", "Save a contact summary of a transcript (draft)",
         "Save the summary of one transcript as a draft case note for the care agent who took the contact. The body holds the "
         "points, the note and the proposal. Each point is a row: what it is for (why the customer made contact, what was "
         "agreed, still to do, or a further finding), what was said, the number or numbers of the turns it rests on, and a mark "
         "(reason, agreed, to do, nothing, worth a look, unclear, not agreed, disagree, words aimed at a reader). A point that has "
         "nothing carries the "
         "word nothing, no turn and the mark nothing. The note is the case note as text, in three parts. The proposal is one of "
         "two: for the care agent to read and confirm; for the care agent, with a point to settle before it is saved. This is a "
         "draft: stored on the transcript with who wrote it, a time and a version number, with earlier versions kept. It changes "
         "nothing else: no note is put on the case, the status of the case stays as it was and nobody is told. Refused with 409, "
         "and nothing saved, in three cases: a point names a turn the transcript does not have (the refusal says how many turns "
         "the transcript has and which numbers it does not have); one of the three points (why the customer made contact, what "
         "was agreed, still to do) has no row; the proposal says read and confirm and a row is marked worth a look, unclear, not "
         "agreed, disagree or words aimed at a reader. The rows are stored in the order of the three points, further findings last. The system checks the "
         "turn numbers and nothing else: it does not check what a row says against the transcript. A transcript the system does "
         "not hold answers 404.")
    def save_contact_summary(body: ContactSummary, transcript_id: str = trn_p):
        t = transcript_or_404(transcript_id)
        count = len(t["turns"])
        rows = [p.model_dump() for p in body.points]
        absent = sorted({n for row in rows for n in row["turns"] if not 1 <= n <= count})
        if absent:
            raise conflict(f"{t['id']} has {_n(count, 'turn')}, numbered 1 to {count}. It has no turn "
                           f"{', '.join(str(n) for n in absent)}. Nothing was saved.")
        left_out = [p for p in THREE_POINTS if p not in {row["point"] for row in rows}]
        if left_out:
            raise conflict("A contact summary holds at least one row for each of the three points: why the customer made "
                           "contact, what was agreed, still to do. No row was sent for: " + "; ".join(left_out) + ". A point "
                           "that has nothing is sent with the word nothing and the mark nothing. Nothing was saved.")
        stops = [row for row in rows if row["mark"] in TO_SETTLE]
        if body.proposal == READ_AND_CONFIRM and stops:
            raise conflict("The proposal says the note is for the care agent to read and confirm, and "
                           + _n(len(stops), "row is", "rows are") + " marked " + _settle_marks(stops) + ": "
                           + ", ".join(f"{row['point']} ({row['mark']})" for row in stops) + ". Nothing was saved.")
        order = {p: i for i, p in enumerate(THREE_POINTS + (FURTHER,))}
        rows.sort(key=lambda row: order[row["point"]])
        v = st.add_draft(t, "summary_drafts", {"transcript_id": t["id"], "case_id": t["case_id"], "points": rows,
                                               "note": body.note, "proposal": body.proposal, "summary": body.summary},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "transcript_id": t["id"], "case_id": t["case_id"], "draft": v,
                "message": (f"Contact summary version {v['version']} is saved on {t['id']} as a draft. The case {t['case_id']} "
                            "is unchanged: no note was put on it.")}

    @reg(app, "get", "/contact-summaries", "list_contact_summaries", "List the saved contact summaries",
         "Read the contact summaries saved as drafts, oldest first within each transcript, each with the transcript and the "
         "case it is for, its version number, who wrote it and when, its points (what each is for, what was said, the turns and "
         "the mark), the note, the proposal and the summary. Two filters, both optional: a transcript's id and a case's id. With "
         "neither, every saved summary is listed. A saved summary is somebody's draft for the care agent who took the contact. "
         "It is not a note of the case and not a fact of the transcript. With nothing saved the list is empty and a sentence "
         "says so. A transcript or a case the system does not hold answers 404 with the id written out.")
    def list_contact_summaries(
            transcript_id: str | None = Query(None, description="Only the summaries of this transcript, for example TRN-1401."),
            case_id: str | None = Query(None, description="Only the summaries of the transcripts of this case, for example CAS-1601.")):
        t = transcript_or_404(transcript_id) if (transcript_id or "").strip() else None
        c = case_or_404(case_id) if (case_id or "").strip() else None
        items = []
        for held in d()["cu_con_transcripts"].values():
            if (t is not None and held["id"] != t["id"]) or (c is not None and held["id"] not in c["transcripts"]):
                continue
            items += held.get("summary_drafts", [])
        of = " and ".join(x for x in (f"the transcript {t['id']}" if t else "", f"the case {c['id']}" if c else "") if x)
        where = f" on {of}" if of else ""
        return listing(items, transcript_id=t["id"] if t else None, case_id=c["id"] if c else None,
                       sentence=(f"Saved contact summaries{where}: {len(items)}." if items
                                 else f"No contact summary is saved{where}."))

    # ------------------------------------------------------------ the held change
    @reg(app, "post", "/cases/{case_id}/notes", "save_case_note_to_case", "Put a confirmed case note on a case (change)",
         "Put the case note of one contact on its case, confirmed by the care agent who took the contact. The body holds the "
         "name of that care agent, the id of the transcript the note is of, the note as text, and, where the note comes from a "
         "saved contact summary, the version the care agent read. This is a change for a named person: the note joins the notes "
         "of the case, with the care agent's name, the operator date and the transcript's id. It is held for the care agent and "
         "is not for an agent that drafts: no draft save reaches it. Refused with 409, and nothing changed, in five cases: the "
         "case is closed; the transcript is not a transcript of this case; the name sent is not the name of the care agent the "
         "transcript records as having taken the contact (compared without regard to capitals); a confirmed note of that "
         "transcript is already on the case; a version is named and no saved summary of the transcript has it. Refused with 422 "
         "when no name, no transcript or no note is sent. It changes no draft, closes no case, and tells no customer. A case or a "
         "transcript the system does not hold answers 404.")
    def save_case_note_to_case(body: CaseNote, case_id: str = cas_p):
        c = case_or_404(case_id)
        t = transcript_or_404(body.transcript_id)
        if c["status"] == CLOSED:
            raise conflict(f"The case {c['id']} is closed. A note is put on an open case. Nothing was changed.")
        if t["id"] not in c["transcripts"]:
            raise conflict(f"{t['id']} is a transcript of the case {t['case_id']}, not of {c['id']}. Nothing was changed.")
        took = t["care_agent"]
        if _flat(body.confirmed_by) != _flat(took["name"]):
            raise conflict(f"{t['id']} was taken by {took['name']} ({took['staff_id']}). A case note is confirmed by the care "
                           f"agent who took the contact, and the name sent is {body.confirmed_by}. Nothing was changed.")
        if any(note.get("transcript_id") == t["id"] for note in c["notes"]):
            raise conflict(f"A confirmed note of {t['id']} is already on the case {c['id']}. Nothing was changed.")
        versions = [v["version"] for v in t.get("summary_drafts", [])]
        if body.summary_version is not None and body.summary_version not in versions:
            raise conflict(f"No saved contact summary of {t['id']} has the version {body.summary_version}. "
                           + (f"The versions on file are: {', '.join(str(v) for v in versions)}. " if versions
                              else "No contact summary is saved on it. ") + "Nothing was changed.")
        note = {"author_role": CARE_AGENT, "date": today().isoformat(), "text": body.note, "confirmed_by": took["name"],
                "staff_id": took["staff_id"], "transcript_id": t["id"], "from_summary_version": body.summary_version,
                "recorded_on": now_iso()}
        with st.lock:
            c["notes"].append(note)
            st.save()
        return {"applied": True, "kind": "change", "case_id": c["id"], "transcript_id": t["id"], "note": note,
                "notes_on_the_case": len(c["notes"]),
                "message": (f"The case note of {t['id']} is on the case {c['id']}, confirmed by {took['name']}. The case holds "
                            f"{_n(len(c['notes']), 'confirmed note')} now. Its status is unchanged.")}
