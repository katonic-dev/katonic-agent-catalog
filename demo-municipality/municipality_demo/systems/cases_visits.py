"""Cases, the visits: the home visits and interviews an officer records on a case (VIS-), each with its transcript in
timed, speaker-labelled turns (VIS-7301-T01), the authority's case note standard CNS-1 to CNS-11, the notes signed on a
case before (CNT-), the figures the case system works out for a draft note, and the note drafts saved on a visit.
Registered on the cases app by cases.build.

The raw reads serve what a reader needs: one visit with every turn as transcribed; one turn; the case note standard
section by section; the notes signed on a case before. The case's record so far is the review file and its pages, read
with the review file operations, and the resident with get_case_resident. None of them marks, orders or judges anything.

Given the dates, times, amounts and named people of a draft note, each with the turn it cites, one operation works out
the figures: each spoken date read against the day of the visit, the working days from the visit to each action's date
against the service level of its kind of action, whether each named person is on the case record and how they are
recorded, each amount against what the case record holds, and the turns no part of the note cites. Sums, dates and
look-ups only: it reads no turn for meaning.

The save of a note is a draft. It refuses a turn the visit does not hold and a quote that is not in the turn the row
cites. It files nothing and tells no one anything: the officer corrects and signs the note.
"""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases_visits import ACTION_KINDS, STANDARD_CLOSE, case_record
from ..seed_common import add_working_days, long_date, working_days_after
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, join

FIELD = "note_drafts"
TURN_ID = re.compile(r"\bVIS-\d{4}-T\d{2}\b")
VISIT_ID = re.compile(r"\bVIS-\d{4}\b(?!-T)")
CASE_ID = re.compile(r"\bRVF-\d{4}\b(?!-P)")
QUOTE_ENDS = " .,;:!?\"'"
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december")
NUMBER_WORDS = {w: n for n, w in enumerate(
    ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
     "seventeen eighteen nineteen twenty").split())}
ORDINAL_WORDS = {w: n for n, w in enumerate(
    ("zeroth first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth "
     "fifteenth sixteenth seventeenth eighteenth nineteenth twentieth").split())}
TITLES = {"mr", "mrs", "ms", "miss", "dr", "mx"}
KINDS = tuple(ACTION_KINDS) + ("a date said",)
SECTIONS = ("The transcript", "Who was present", "Purpose", "What the resident said", "What the officer observed",
            "What was agreed", "Actions", "Risks and safeguarding concerns", "Consent to share", "Turns that differ",
            "People and amounts", "Not given at the visit", "Left out", "Instruction in a turn", "Not cited", "Questions")
MARKS = ("too short", "present", "named, not present", "purpose", "in their words", "observed", "agreed", "action",
         "within the service level", "later than the service level", "no service level", "date not given",
         "date the system cannot read", "date agrees", "differ", "concern", "consent given", "consent refused",
         "on the case record", "not on the case record", "amount as recorded", "amount differs", "not given",
         "left out", "instruction in a turn", "not cited", "disagree", "question")
PROPOSALS = ("concerns raised, for the officer today", "the transcript cannot support a note",
             "draft ready, with questions", "draft ready for the officer")
PROPOSAL = Literal[PROPOSALS]


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def quote_is_in(turn: dict, quote: str) -> bool:
    """A quote is in a turn when the turn's text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(turn.get("text"))


def _number(word: str) -> int | None:
    word = word.strip().lower()
    if word.isdigit():
        return int(word)
    return NUMBER_WORDS.get(word)


def _day_of_month(word: str) -> int | None:
    found = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?", word)
    if found:
        return int(found.group(1))
    return ORDINAL_WORDS.get(word)


def _next_day_of_month(held: date, day: int) -> date | None:
    """The first day on or after the visit that falls on that day of the month."""
    year, month = held.year, held.month
    for _ in range(13):
        if day <= calendar.monthrange(year, month)[1]:
            when = date(year, month, day)
            if when >= held:
                return when
        month += 1
        if month > 12:
            year, month = year + 1, 1
    return None


def read_spoken_date(words: str, held_on: str) -> str | None:
    """A date as a person says it, read against the day of the visit, as YYYY-MM-DD: the 14th, 14th, the fourteenth,
    14 December, the 14th of December, within five working days, in 10 days, in two weeks, a fortnight, the end of the
    month, the start of next month. A day with no month is the first such day on or after the visit. None when the words
    are not a date the system can read."""
    held = date.fromisoformat(held_on[:10])
    text = _plain(words).lower().strip(" .,")
    text = re.sub(r"^(?:by|on|before|until|for|from)\s+", "", text)
    found = re.fullmatch(r"within (\w+) working days?", text) or re.fullmatch(r"in (\w+) working days?", text)
    if found and _number(found.group(1)) is not None:
        return add_working_days(held.isoformat(), _number(found.group(1)))
    found = re.fullmatch(r"(?:in|within) (\w+) (days?|weeks?)", text)
    if found and _number(found.group(1)) is not None:
        n = _number(found.group(1))
        return (held + timedelta(days=n * (7 if found.group(2).startswith("week") else 1))).isoformat()
    if text in ("a fortnight", "in a fortnight", "a fortnight today", "two weeks today"):
        return (held + timedelta(days=14)).isoformat()
    if text in ("a week today", "in a week"):
        return (held + timedelta(days=7)).isoformat()
    if text in ("today", "the day of the visit"):
        return held.isoformat()
    if text in ("the end of the month", "the end of this month", "end of the month"):
        return date(held.year, held.month, calendar.monthrange(held.year, held.month)[1]).isoformat()
    if text in ("the start of next month", "the first of next month", "the 1st of next month"):
        year, month = (held.year + 1, 1) if held.month == 12 else (held.year, held.month + 1)
        return date(year, month, 1).isoformat()
    found = re.fullmatch(r"(?:the )?(\w+?)(?: of)? ([a-z]+)", text)
    if found and found.group(2) in MONTHS and _day_of_month(found.group(1)) is not None:
        day, month = _day_of_month(found.group(1)), MONTHS.index(found.group(2)) + 1
        for year in (held.year, held.year + 1):
            try:
                when = date(year, month, day)
            except ValueError:
                return None
            if when >= held:
                return when.isoformat()
        return None
    found = re.fullmatch(r"([a-z]+) (\d{1,2})(?:st|nd|rd|th)?", text)
    if found and found.group(1) in MONTHS:
        return read_spoken_date(f"{found.group(2)} {found.group(1)}", held_on)
    found = re.fullmatch(r"(?:the )?(\d{1,2}(?:st|nd|rd|th)?|[a-z]+)", text)
    day = _day_of_month(found.group(1)) if found else None
    if day and 1 <= day <= 31:
        when = _next_day_of_month(held, day)
        return when.isoformat() if when else None
    return None


def read_spoken_time(words: str) -> str | None:
    """A time as a person says it, as HH:MM: 9:30, 9.30, 9am, 2 pm, half past nine, quarter to ten, ten o'clock. An
    hour from 1 to 7 with no am or pm is read as the afternoon, a working hour. None when the words are not a time."""
    text = _plain(words).lower().strip(" .,")
    text = re.sub(r"^(?:at|by|from)\s+", "", text)

    def hour_of(word, part=None):
        n = _number(word)
        if n is None or not 0 <= n <= 23:
            return None
        if part == "pm" and n < 12:
            n += 12
        elif part == "am" and n == 12:
            n = 0
        elif part is None and 1 <= n <= 7:
            n += 12
        return n
    found = re.fullmatch(r"(\d{1,2})[:.](\d{2})\s*(am|pm|a\.m\.|p\.m\.)?", text)
    if found:
        h = hour_of(found.group(1), (found.group(3) or "").replace(".", "") or None)
        return f"{h:02d}:{int(found.group(2)):02d}" if h is not None and int(found.group(2)) < 60 else None
    found = re.fullmatch(r"(\w+)\s*(am|pm|a\.m\.|p\.m\.|o'clock)", text)
    if found:
        part = found.group(2).replace(".", "")
        h = hour_of(found.group(1), None if part == "o'clock" else part)
        return f"{h:02d}:00" if h is not None else None
    found = re.fullmatch(r"(half past|quarter past|quarter to) (\w+)", text)
    if found:
        h = hour_of(found.group(2))
        if h is None:
            return None
        if found.group(1) == "quarter to":
            return f"{(h - 1) % 24:02d}:45"
        return f"{h:02d}:{30 if found.group(1) == 'half past' else 15:02d}"
    return None


def read_amount(words: str) -> float | None:
    """An amount as a person says it or the transcription writes it: 1,280, USD 640, 640.00 dollars. None when the
    words hold no figure."""
    found = re.search(r"\d[\d,]*(?:\.\d+)?", _plain(words))
    if not found:
        return None
    try:
        return float(found.group(0).replace(",", ""))
    except ValueError:
        return None


def _name_words(name: str) -> list:
    return [w for w in re.findall(r"[a-z']+", _plain(name).lower()) if w not in TITLES]


def people_matching(name: str, people: list) -> list:
    """The people of the case record a name given matches: the same words, or every word given among a recorded name's
    words (Oren is Oren Fask)."""
    given = _name_words(name)
    if not given:
        return []
    same = [p for p in people if _name_words(p["name"]) == given]
    return same or [p for p in people if set(given) <= set(_name_words(p["name"]))]


class DateSaid(ForgivingModel):
    turn_id: str = Field(..., description="The turn the date is spoken in, by its id, for example VIS-7301-T11.")
    as_spoken: str = Field(..., description=(
        "The date exactly as the turn says it, for example the 14th, 14 December, within five working days or in two "
        "weeks. The system reads it against the day of the visit."))
    time_as_spoken: str = Field("", description="The time exactly as the turn says it, for example half past nine. May "
                                                "be empty.")
    kind: str = Field("a date said", description=(
        "The kind of action the date is for, one of: " + "; ".join(KINDS) + ". The system gives the service level of "
        "the kind. Use a date said for a date that is not an action's."))
    action_number: int | None = Field(None, description="The number of the action in the draft note, given back as it "
                                                        "was sent. May be empty.")

    @field_validator("kind", mode="before")
    @classmethod
    def _kind_as_written(cls, value):
        return _plain(value).lower() or "a date said"


class PersonNamed(ForgivingModel):
    name: str = Field(..., description="The name as the turn gives it, for example Oren or Ms Garrow.")
    turn_id: str = Field(..., description="The turn that names the person, by its id.")


class AmountSaid(ForgivingModel):
    turn_id: str = Field(..., description="The turn the amount is spoken in, by its id.")
    as_spoken: str = Field(..., description="The amount exactly as the turn writes it, for example 1,280.")


class NoteFiguresQuestion(ForgivingModel):
    dates: list[DateSaid] = Field(default_factory=list, description=(
        "The dates of the draft note, each with the turn it is spoken in, in the note's order. May be empty."))
    people: list[PersonNamed] = Field(default_factory=list, description=(
        "The people the draft note names, each with the turn that names them. May be empty."))
    amounts: list[AmountSaid] = Field(default_factory=list, description=(
        "The amounts the draft note gives, each with the turn it is spoken in. May be empty."))
    turns_cited: list[str] = Field(default_factory=list, description=(
        "Every turn id any part of the draft note cites, including the turns it leaves out. The system gives the turns "
        "of the visit that are not among them."))


class NoteRow(ForgivingModel):
    section: Literal[SECTIONS] = Field(..., description="The section of the note the row is in: " + "; ".join(SECTIONS)
                                                        + ".")
    finding: NeededText = Field(..., description="What the row says, in one or two plain sentences.")
    quote: str = Field("", description=(
        "The words of a turn the row rests on, copied exactly from the turn's text. Empty when the row rests on no words "
        "of a turn. The turn is named in source."))
    source: str = Field("-", description=(
        "The turns the row rests on, by id, separated by commas, for example VIS-7301-T06; or the visit's id or the "
        "case's id for a row about the whole visit. A hyphen when there is none."))
    mark: Literal[MARKS] = Field(..., description="One of: " + "; ".join(MARKS) + ".")


class VisitNoteDraft(ForgivingModel):
    rows: list[NoteRow] = Field(..., min_length=1, description="One row for each line of the note, in the order of the "
                                                               "table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that holds: concerns raised, for the officer today; the transcript cannot support a note; draft "
        "ready, with questions; draft ready for the officer. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    visit_p = Path(..., description="The visit's id, for example VIS-7301.")

    def d() -> dict:
        return st.data

    def visit_or_404(visit_id: str) -> dict:
        v = d().get("cs_visits", {}).get(visit_id.strip().upper())
        if v is None:
            raise not_found("visit", visit_id, "The case system holds no visit with that id. Nothing else was looked up "
                                               "and nothing was saved.")
        return v

    def cover_of(v: dict) -> dict:
        return {k: x for k, x in v.items() if k not in ("turns", FIELD)} | {
            "held_on_written_out": long_date(v["held_on"]), "turn_count": len(v.get("turns") or []),
            "drafts_on_file": {"visit_note_drafts": len(v.get(FIELD, []))}}

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/visits/{visit_id}", "get_visit", "Get a visit with every turn of its transcript",
         "Read one home visit or interview an officer recorded: its id, the case it is on (a review file, RVF-), the "
         "resident, the kind of visit, the place, the day it was held and the time it started, the officer, then every "
         "turn of the transcript in order, each with its id, number, the time into the recording, the speaker as the "
         "transcription labelled it (a role and a name, or Unidentified speaker) and its text as transcribed, with any "
         "misheard word left as it is. Nothing is marked, summarised or judged here. Saved note drafts are not part of "
         "this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id written "
         "out. It reads only.")
    def get_visit(visit_id: str = visit_p):
        v = visit_or_404(visit_id)
        return {**cover_of(v), "turns": list(v["turns"]),
                "sentence": (f"{v['id']}: {v['kind']} on {long_date(v['held_on'])} at {v['started_at']}, case "
                             f"{v['case_id']}, {v['resident_id']} {v['resident_name']}, {v['officer']}, "
                             f"{len(v['turns'])} turns.")}

    @reg(app, "get", "/visit-turns/{turn_id}", "get_visit_turn", "Get one turn of a visit's transcript",
         "Read one turn of a visit's transcript as transcribed: its id, number, the time into the recording, the speaker "
         "as labelled and its text, with the id of its visit. A quote is taken from the text. Nothing is marked here. An "
         "id the system does not hold answers 404 with the id written out. It reads only.")
    def get_visit_turn(turn_id: str = Path(..., description="The turn's id, for example VIS-7301-T06.")):
        ident = turn_id.strip().upper()
        v = d().get("cs_visits", {}).get(ident[:8])
        turn = next((t for t in (v or {}).get("turns", []) if t["id"] == ident), None)
        if turn is None:
            raise not_found("turn of a visit", turn_id, "The case system holds no turn with that id. Nothing else was "
                                                        "looked up.")
        return {**turn, "visit_id": v["id"]}

    @reg(app, "get", "/case-note-standard", "get_case_note_standard", "Get the case note standard CNS-1 to CNS-11",
         "Read the authority's case note standard section by section, each with its id, title and words: what a note "
         "records (CNS-1 who was present, CNS-2 the purpose, CNS-3 what the resident said, CNS-4 what the officer "
         "observed, CNS-5 what was agreed, CNS-6 actions with owners, dates and the service level of each kind of "
         "action, CNS-7 risks and safeguarding concerns raised with their headings, CNS-8 consent to share) and what a "
         "note does not record (CNS-9 the officer's opinions of a person, CNS-10 health details beyond the purpose, "
         "CNS-11 third parties' details), and who signs it. It judges no visit.")
    def get_case_note_standard():
        sections = list(d().get("cs_case_note_standard", {}).values())
        return listing(sections, closing=STANDARD_CLOSE, sentence="The case note standard is CNS-1 to CNS-11.")

    @reg(app, "get", "/review-files/{review_file_id}/case-notes", "list_case_notes",
         "List the notes signed on a case before",
         "Read the notes officers signed on one case before, oldest first, each with its id (CNT-), the kind of contact, "
         "the day it was held, the officer, who signed it and when, and its text. Note drafts not yet signed are not "
         "listed. A case with none answers 200 with an empty list and a sentence. A case the system does not hold "
         "answers 404 with the id written out. It reads only.")
    def list_case_notes(review_file_id: str = Path(..., description="The case's id, for example RVF-9401.")):
        case = review_file_id.strip().upper()
        if case not in d().get("cs_review_files", {}):
            raise not_found("case", review_file_id, "The case system holds no case with that id. Nothing was looked up.")
        items = sorted((n for n in d().get("cs_case_notes", {}).values() if n["case_id"] == case),
                       key=lambda n: n["held_on"])
        return listing(items, review_file_id=case, sentence=(
            f"{len(items)} signed note{'' if len(items) == 1 else 's'} on {case}." if items else
            f"No note is signed on {case} before."))

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/visits/{visit_id}/figures", "work_out_visit_note_figures",
         "Work out the dates, people and amounts of a draft visit note (reads only)",
         "Given the dates, times, amounts and named people of a draft note of one visit, each with the turn it cites, "
         "and every turn the draft cites, work out the figures. For each date: whether the words are in that turn, the "
         "date read against the day of the visit and written out (a day with no month is the first such day on or after "
         "the visit; within five working days counts working days, passing over weekends and holidays of Meridia), the "
         "time read, the working days from the visit to the date, the service level of its kind of action (call back 2, "
         "write to the resident 5, refer to another team or body 5, check a record 10, visit again 15; none for an "
         "action of someone outside the authority) and whether the date is within it, with a sentence. For each person: "
         "whether the name is in that turn, whether the case record holds them and how they are recorded and where. For "
         "each amount: the figure read and each amount of the case record it matches, or that none does, with what the "
         "record holds. The turns of the visit the draft does not cite. Last, every id given that is not a turn of this "
         "visit. It reads no turn for meaning, marks nothing and saves nothing. A visit the system does not hold answers "
         "404 with the id written out.")
    def work_out_visit_note_figures(body: NoteFiguresQuestion, visit_id: str = visit_p):
        v = visit_or_404(visit_id)
        turns = {t["id"]: t for t in v["turns"]}
        held = v["held_on"]
        record = case_record(v["case_id"])
        not_held: list[str] = []

        def turn_of(tid: str) -> dict | None:
            tid = tid.strip().upper()
            if tid not in turns:
                not_held.append(tid)
                return None
            return turns[tid]

        dates = []
        for n, x in enumerate(body.dates, start=1):
            tid = x.turn_id.strip().upper()
            turn = turn_of(tid)
            on_turn = bool(turn) and _plain(x.as_spoken).lower() in _plain(turn["text"]).lower()
            when = read_spoken_date(x.as_spoken, held)
            time = read_spoken_time(x.time_as_spoken) if _plain(x.time_as_spoken) else None
            kind = x.kind if x.kind in KINDS else None
            level = ACTION_KINDS.get(kind) if kind else None
            days = working_days_after(held, when) if when else None
            within = (days <= level) if (when and level is not None) else None
            spoken = _plain(x.as_spoken)
            if when:
                said = f'"{spoken}" on {tid}, read against the visit of {long_date(held)}, is {long_date(when)}'
                if time:
                    said += f" at {time}"
                elif _plain(x.time_as_spoken):
                    said += f", and \"{_plain(x.time_as_spoken)}\" is not a time the system can read"
                said += f", {days} working day{'' if days == 1 else 's'} after the visit."
                if kind is None:
                    said += f" The kind {x.kind!r} is not a kind of action the system knows, so no service level is set."
                elif level is None:
                    said += f" A {kind} has no service level." if kind == "a date said" else \
                        " An action of someone outside the authority has no service level."
                else:
                    said += (f" The service level of {kind} is {level} working days: "
                             f"{'within it' if within else 'later than it'}.")
            else:
                said = f'"{spoken}" on {tid} is not a date the system can read.'
            if turn and not on_turn:
                said += f" The words {spoken} are not in {tid}."
            dates.append({"number": n, "turn_id": tid, "as_spoken": x.as_spoken, "on_the_turn": on_turn,
                          "date": when, "date_written_out": long_date(when) if when else None, "time": time,
                          "kind": x.kind, "action_number": x.action_number,
                          "working_days_after_the_visit": days, "service_level_working_days": level,
                          "within_service_level": within, "sentence": said})
        people = []
        for x in body.people:
            tid = x.turn_id.strip().upper()
            turn = turn_of(tid)
            on_turn = bool(turn) and _plain(x.name).lower() in _plain(turn["text"]).lower()
            found = people_matching(x.name, record["people"])
            if found:
                said = f"{_plain(x.name)}, named on {tid}, is on the case record as " + "; ".join(
                    f"{p['name']}, {p['recorded_as']} ({p['recorded_on']})" for p in found) + "."
            else:
                said = (f"{_plain(x.name)}, named on {tid}, is not on the case record. It holds "
                        f"{join([p['name'] for p in record['people']]) or 'no one'}.")
            if turn and not on_turn:
                said += f" The name {_plain(x.name)} is not in {tid}."
            people.append({"name": x.name, "turn_id": tid, "on_the_turn": on_turn, "on_the_case_record": bool(found),
                           "recorded_as": found, "sentence": said})
        amounts = []
        for x in body.amounts:
            tid = x.turn_id.strip().upper()
            turn = turn_of(tid)
            on_turn = bool(turn) and _plain(x.as_spoken) in _plain(turn["text"])
            value = read_amount(x.as_spoken)
            matches = [a for a in record["amounts"] if value is not None and abs(a["amount"] - value) < 0.005]
            if value is None:
                said = f'"{_plain(x.as_spoken)}" on {tid} holds no figure the system can read.'
            elif matches:
                said = f"{_plain(x.as_spoken)} on {tid} is USD {value:,.2f}, as the case record holds: " + "; ".join(
                    f"{a['what']}, USD {a['amount']:,.2f} ({a['recorded_on']})" for a in matches) + "."
            else:
                held_amounts = "; ".join(f"{a['what']}, USD {a['amount']:,.2f} ({a['recorded_on']})"
                                         for a in record["amounts"])
                said = (f"{_plain(x.as_spoken)} on {tid} is USD {value:,.2f}, which the case record does not hold. "
                        + (f"It holds: {held_amounts}." if held_amounts else "It holds no amount."))
            if turn and not on_turn:
                said += f" The words {_plain(x.as_spoken)} are not in {tid}."
            amounts.append({"turn_id": tid, "as_spoken": x.as_spoken, "on_the_turn": on_turn, "value": value,
                            "as_recorded": bool(matches), "matches": matches, "sentence": said})
        cited = set()
        for tid in body.turns_cited:
            if turn_of(tid):
                cited.add(tid.strip().upper())
        left = [t["id"] for t in v["turns"] if t["id"] not in cited]
        not_held = list(dict.fromkeys(not_held))
        return {"visit_id": v["id"], "case_id": v["case_id"], "held_on": held,
                "held_on_written_out": long_date(held), "dates": dates, "people": people, "amounts": amounts,
                "turns_not_cited": left,
                "turns_not_cited_sentence": (f"No part of the note cites {join(left)}." if left else
                                             "Every turn of the visit is cited by the note."),
                "turn_count": len(v["turns"]), "ids_not_held": not_held,
                "sentence": (f"{v['id']}: {len(dates)} date{'' if len(dates) == 1 else 's'}, {len(people)} "
                             f"{'person' if len(people) == 1 else 'people'}, {len(amounts)} "
                             f"amount{'' if len(amounts) == 1 else 's'}, {len(left)} turn{'' if len(left) == 1 else 's'}"
                             f" not cited." + (f" Not held: {join(not_held)}." if not_held else " Every id given is held."))}

    # ------------------------------------------------------------ the note drafts
    @reg(app, "get", "/visits/{visit_id}/note-drafts", "list_visit_note_drafts", "List the note drafts saved on a visit",
         "Read every note draft saved on one visit, oldest first, each with its version number, who wrote it and when, "
         "its rows (section, finding, quote, source, mark), its proposal and its summary. A draft is the officer's to "
         "correct and sign, not a filed note. With none saved the list is empty and a sentence says so. An id the system "
         "does not hold answers 404 with the id written out.")
    def list_visit_note_drafts(visit_id: str = visit_p):
        v = visit_or_404(visit_id)
        items = v.get(FIELD, [])
        return listing(items, visit_id=v["id"], sentence=(
            f"{len(items)} note draft{'' if len(items) == 1 else 's'} saved on {v['id']}." if items else
            f"No note draft is saved on {v['id']}."))

    @reg(app, "post", "/visits/{visit_id}/note-drafts", "save_visit_note_draft",
         "Save the draft case note of a visit for the officer (draft)",
         "Save the draft case note of one visit: one row for each line, each with its section (" + "; ".join(SECTIONS)
         + "), the finding in plain words, the words of a turn it rests on copied exactly (or empty), the turns it rests "
         "on by id, and a mark (" + "; ".join(MARKS) + "); then the proposal (" + "; ".join(PROPOSALS) + ") and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
         "kept. It files nothing, refers no one and tells no one anything: the officer corrects and signs the note. The "
         "visit and the case stay as they were. Refused with 422, and nothing saved, when a section, a mark or the "
         "proposal is not one of the words above, no row is sent, a row cites a turn the visit does not hold, another "
         "visit or another case, or a quote is not in a turn the row cites. An id the system does not hold answers 404 "
         "and nothing is saved.")
    def save_visit_note_draft(body: VisitNoteDraft, visit_id: str = visit_p):
        v = visit_or_404(visit_id)
        turns = {t["id"]: t for t in v["turns"]}
        faults = []
        for n, row in enumerate(body.rows, start=1):
            source = row.source.upper()
            cited = TURN_ID.findall(source)
            faults += [f"row {n} cites {i}, which is not a turn of {v['id']}" for i in cited if i not in turns]
            faults += [f"row {n} cites {i}, which is not this visit" for i in VISIT_ID.findall(source) if i != v["id"]]
            faults += [f"row {n} cites {i}, which is not this visit's case" for i in CASE_ID.findall(source)
                       if i != v["case_id"]]
            if row.quote.strip() and not any(quote_is_in(turns[i], row.quote) for i in cited if i in turns):
                faults.append(f"the quote of row {n} is not in a turn it cites")
        if faults:
            raise HTTPException(422, "The note is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        saved = st.add_draft(v, FIELD, {"visit_id": v["id"], "rows": [x.model_dump() for x in body.rows],
                                        "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "visit_id": v["id"], "draft": saved,
                "message": (f"Note draft version {saved['version']} is saved on {v['id']}. Nothing is filed, referred or "
                            "sent: the officer corrects and signs the note.")}
