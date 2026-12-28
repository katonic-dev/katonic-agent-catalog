"""Licensing, premises licences as written: the raw reads a reader of the complaints about a licensed premises needs, the
operation that works out the figures of a complaint review, and the check the save of a review makes on every quote.
Registered by licensing_premises.

The raw reads: a premises licence as issued, with its hours and its conditions as text and the list of what is on its
file (the complaints, the records of its history, the noise readings, the notes of other bodies) with no text; one
complaint as the resident wrote it, with the address it gives; the licence's history (variations, reviews, warnings,
temporary event notices); the noise team's readings as recorded; the notes of the police and other bodies; the licensing
policy on reviews, section by section; and the texts of a list of these in one call. None of them says whether a
complaint is borne out, which condition it touches or which complaints come from one household.

Given what a reader found, one operation works out the figures: for each complaint, the night its date names, the day of
the week, the licence's hours that night with any temporary event notice in force, and whether its time falls inside
them; each reading against the level a condition sets, and whether it was taken on the night the complaint names; the
complaints and readings inside the 12 months the policy counts; the households the counted complaints come from; the
days since the last warning; and the steps the policy's table lists for that count. Sums, dates and look-ups only: it
judges nothing and chooses no step.
"""

from __future__ import annotations

import re
from datetime import date as _date

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_registry import premises_of
from .cases_review import read_page_date
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import join, same_date_months_before

QUOTE_ENDS = " .,;:!?\"'"
TEXT_ID = re.compile(r"\b(?:PLN|LPC|PLH|NTR|PAN)-\d{4}\b|\bLP-\d{1,2}\b")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
PERIOD_MONTHS = 12
COUNTED = ("condition", "policy")
WORDS = "lc_premises_complaint_words"


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def words_of(data: dict) -> dict:
    return data.get(WORDS, {})


def hours_text(hours: list) -> str:
    """The hours of a licence by the day of the week, as a licence writes them."""
    said = ["closed" if h is None else f"{h[0]} to {h[1]}" for h in hours]
    if len(set(said)) == 1:
        return f"{said[0]} every day"
    runs, start = [], 0
    for n in range(1, 8):
        if n == 7 or said[n] != said[start]:
            days = DAYS[start] if n - 1 == start else (f"{DAYS[start]} and {DAYS[n - 1]}" if n - 1 == start + 1
                                                       else f"{DAYS[start]} to {DAYS[n - 1]}")
            runs.append(f"{days} {said[start]}" if said[start] != "closed" else f"{days} closed")
            start = n
    return "; ".join(runs)


def read_time(text) -> str | None:
    """A time as a complaint writes it, read as HH:MM: 23:15, 23.15, midnight, half past midnight. None otherwise."""
    t = _plain(text).lower().strip(" .,")
    t = re.sub(r"^(?:at|about|around|until|till|after)\s+", "", t)
    if t in ("midnight", "half past midnight"):
        return "00:00" if t == "midnight" else "00:30"
    found = re.fullmatch(r"(\d{1,2})[:.](\d{2})", t)
    if found and int(found.group(1)) < 24 and int(found.group(2)) < 60:
        return f"{int(found.group(1)):02d}:{found.group(2)}"
    return None


def _night_minutes(hhmm: str) -> int:
    """Minutes from the start of the night's day: a time before 06:00 is after midnight of that night."""
    h, m = (int(x) for x in hhmm.split(":"))
    t = h * 60 + m
    return t + 1440 if t < 360 else t


def inside(day_hours, until, hhmm) -> bool:
    """Whether a time of a night falls inside the hours of that day, to the later hour of a notice in force."""
    t = _night_minutes(hhmm)
    if day_hours is None and until is None:
        return False
    opens = _night_minutes(day_hours[0]) if day_hours else 0
    closes = _night_minutes(day_hours[1]) if day_hours else 0
    if day_hours and closes <= opens:
        closes += 1440
    if until:
        closes = max(closes, _night_minutes(until))
    return opens <= t <= closes


def text_parts(item: dict) -> list[str]:
    """The fields of a record a quote may come from, each on its own."""
    kind = item.get("kind_of_record")
    if kind == "complaint":
        return [_plain(x) for x in (item.get("text"), item.get("address_given")) if x]
    if kind == "noise reading":
        return [_plain(x) for x in (item.get("place"), item.get("level"), item.get("note")) if x]
    if kind == "policy section":
        return [_plain(x) for x in [item.get("title")] + list(item.get("paragraphs") or []) if x]
    if kind == "premises licence":
        return [_plain(x) for x in [item.get("premises_name"), item.get("address"), item.get("described"),
                                    item.get("hours")] + [c["text"] for c in item.get("conditions", [])] if x]
    return [_plain(item.get("text"))] if item.get("text") else []


def quote_is_in(item: dict, quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and any(bare in part for part in text_parts(item))


def licence_file(data: dict, lic: dict) -> dict:
    """A premises licence as issued, with the list of what is on its file and no text of it."""
    w = words_of(data)
    extra = w.get("licences", {}).get(lic["id"], {})
    place = premises_of(data, lic.get("premises_id")) or {}
    address = place.get("address") or extra.get("address", "")
    history = sorted([(i, h) for i, h in w.get("history", {}).items() if h["licence_id"] == lic["id"]],
                     key=lambda x: (x[1]["dated"], x[0]))
    readings = sorted([(i, r) for i, r in w.get("readings", {}).items() if r["licence_id"] == lic["id"]],
                      key=lambda x: (x[1]["taken_on"], x[0]))
    notes = sorted([(i, n) for i, n in w.get("notes", {}).items() if n["licence_id"] == lic["id"]],
                   key=lambda x: (x[1]["dated"], x[0]))
    complaints = [{"id": c["id"], "received_on": c["received_on"], "received_written_out": long_date(c["received_on"]),
                   "channel": w.get("complaints", {}).get(c["id"], {}).get("channel"), "text_held": c["text"] is not None}
                  for c in lic["complaints"]]
    n, k = len(lic["conditions"]), len(complaints)
    return {"id": lic["id"], "kind_of_record": "premises licence", "kind": lic["kind"],
            "premises_name": lic["premises_name"], "premises_id": lic.get("premises_id"), "address": address,
            "holder": extra.get("holder"), "hours": hours_text(extra["hours_by_day"]) if extra.get("hours_by_day")
            else lic["hours"], "described": extra.get("described", ""),
            "conditions": [{"number": c["number"], "text": c["text"]} for c in lic["conditions"]],
            "complaints": complaints,
            "history": [{"id": i, "kind": h["kind"], "dated": h["dated"], "dated_written_out": long_date(h["dated"])}
                        for i, h in history],
            "readings": [{"id": i, "taken_on": r["taken_on"], "taken_written_out": long_date(r["taken_on"])}
                         for i, r in readings],
            "notes": [{"id": i, "from": x["from"], "dated": x["dated"], "dated_written_out": long_date(x["dated"])}
                      for i, x in notes],
            "case_line": (f"{lic['id']}, the {lic['kind']} of {lic['premises_name']}" + (f", {address}" if address else "")
                          + "."),
            "sentence": (f"{n} condition{'' if n == 1 else 's'} on the licence and {k} complaint{'' if k == 1 else 's'} "
                         f"about the premises; on file, {len(history)} record{'' if len(history) == 1 else 's'} of its "
                         f"history, {len(readings)} noise reading{'' if len(readings) == 1 else 's'} and {len(notes)} "
                         f"note{'' if len(notes) == 1 else 's'} of other bodies.")}


def complaint_as_written(data: dict, ident: str) -> dict | None:
    for lic in data.get("lc_premises_licences", {}).values():
        for c in lic["complaints"]:
            if c["id"] == ident:
                given = words_of(data).get("complaints", {}).get(ident, {})
                return {"id": ident, "kind_of_record": "complaint", "licence_id": lic["id"],
                        "received_on": c["received_on"], "received_written_out": long_date(c["received_on"]),
                        "channel": given.get("channel"), "address_given": given.get("address_given") or None,
                        "text": c["text"], "text_held": c["text"] is not None}
    return None


def history_as_written(data: dict, ident: str) -> dict | None:
    h = words_of(data).get("history", {}).get(ident)
    if h is None:
        return None
    out = {"id": ident, "kind_of_record": h["kind"], "licence_id": h["licence_id"], "dated": h["dated"],
           "dated_written_out": long_date(h["dated"]), "text": h["text"]}
    return out


def reading_as_recorded(data: dict, ident: str) -> dict | None:
    r = words_of(data).get("readings", {}).get(ident)
    if r is None:
        return None
    return {"id": ident, "kind_of_record": "noise reading", "licence_id": r["licence_id"], "taken_on": r["taken_on"],
            "taken_written_out": long_date(r["taken_on"]), "time": r["time"], "place": r["place"], "level": r["level"],
            "officer": r["officer"], "note": r["note"]}


def note_as_written(data: dict, ident: str) -> dict | None:
    x = words_of(data).get("notes", {}).get(ident)
    if x is None:
        return None
    return {"id": ident, "kind_of_record": "note of another body", "licence_id": x["licence_id"], "from": x["from"],
            "dated": x["dated"], "dated_written_out": long_date(x["dated"]), "text": x["text"]}


def section_as_written(data: dict, ident: str) -> dict | None:
    s = words_of(data).get("policy", {}).get(ident)
    if s is None:
        return None
    return {"id": ident, "kind_of_record": "policy section", "title": s["title"], "paragraphs": list(s["paragraphs"])}


def text_of(data: dict, ident: str) -> dict | None:
    """The words of one licence, complaint, history record, reading, note or policy section, by its id."""
    ident = ident.strip().upper()
    if ident.startswith("PLN-"):
        lic = data.get("lc_premises_licences", {}).get(ident)
        return licence_file(data, lic) if lic else None
    if ident.startswith("LPC-"):
        return complaint_as_written(data, ident)
    if ident.startswith("PLH-"):
        return history_as_written(data, ident)
    if ident.startswith("NTR-"):
        return reading_as_recorded(data, ident)
    if ident.startswith("PAN-"):
        return note_as_written(data, ident)
    return section_as_written(data, ident)


class TextList(ForgivingModel):
    ids: list[str] = Field(..., description=(
        "The licences (PLN-), complaints (LPC-), records of a licence's history (PLH-), noise readings (NTR-), notes of "
        "other bodies (PAN-) and sections of the licensing policy on reviews (LP-) to read, by id, for example LPC-5951 "
        "or LP-4. May be empty."))


class ComplaintFound(ForgivingModel):
    complaint_id: str = Field(..., description="The complaint, by its id, for example LPC-5951.")
    mark: str = Field("", description=(
        "What the reader found the complaint touches: condition, policy (a matter the policy names and no condition "
        "covers), none, person (about a person as a person) or no text."))
    date_as_written: str = Field("", description=(
        "The date of the night the complaint names, exactly as written, for example 19 November. Empty when it gives "
        "none."))
    time_as_written: str = Field("", description=(
        "The time the complaint gives, exactly as written, for example 00:40 or half past midnight. Empty when it gives "
        "none."))
    household: str = Field("", description=(
        "The id of an earlier complaint the reader found to come from the same household, for example LPC-5961. Empty "
        "when it is the first of its household."))


class ReadingFound(ForgivingModel):
    reading_id: str = Field(..., description="The noise reading, by its id, for example NTR-6602.")
    complaint_id: str = Field("", description="The complaint the reader cites it under, by id. Empty when none.")


class ComplaintFiguresQuestion(ForgivingModel):
    complaints: list[ComplaintFound] = Field(default_factory=list, description=(
        "Each complaint the reader read, with the mark it found, the date and time as written and its household."))
    readings: list[ReadingFound] = Field(default_factory=list, description=(
        "Each noise reading the reader read, with the complaint it cites it under. May be empty."))
    last_warning: str = Field("", description=(
        "The latest warning the reader found in the licence's history, by id, for example PLH-6801. Empty where none "
        "was found."))


STANDING = ("on file", "complaints beside it", "none beside it", "set apart", "no text", "records disagree", "cannot tell")
PROPOSALS = ("for the licensing officer, complaints have no text held: get them before the file is read",
             "for the licensing officer, the records disagree: settle them before any step is decided",
             "for the licensing officer, complaints bear on the licence's conditions: read each beside its condition "
             "before any step is decided",
             "for the licensing officer, no complaint bears on a condition of the licence: the complaints are set apart")


def draft_model(st):
    """The body of the save of a complaint review. It holds every quote to a record the row cites, and every id of the
    row to the records the system holds."""
    from typing import Literal

    from .licensing_shared import clean_proposal

    class ReviewRow(ForgivingModel):
        part: NeededText = Field(..., description=(
            "The part of the review the row is about: the licence; each condition as Condition and its number; Set "
            "apart; each complaint with no text held, by its id; each complaint; each record read; records that "
            "disagree; words aimed at a reader; the period counted; the last warning; the steps in the policy's table; "
            "a question for the licensing officer."))
        what_the_records_show: NeededText = Field(..., description=(
            "What the records show for the part, in one line, with the figures and dates as the system gave them."))
        source: str = Field("-", description="The records the fact comes from, by id. A hyphen when there is none.")
        standing: Literal[STANDING] = Field(..., description="One of: " + "; ".join(STANDING) + ".")
        quote: str = Field("", description=(
            "The words of a licence, complaint, record or policy section the row rests on, copied exactly from one "
            "field or one paragraph. Empty when the row rests on no words. The record is named in source."))

    class PremisesComplaintReviewDraft(ForgivingModel):
        rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each part of the review, in order.")
        proposal: Literal[PROPOSALS] = Field(..., description=(
            "The first that applies: a complaint with no text held (any row is no text); the records disagree (any row "
            "is records disagree); a complaint bears on a condition (any row is complaints beside it); otherwise the "
            "complaints are set apart. Send the words without the word Proposal in front."))
        summary: str = Field("", description="The few lines of summary for the licensing officer. May be left empty.")
        drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

        @model_validator(mode="before")
        @classmethod
        def _proposal_as_written(cls, data):
            if isinstance(data, dict):
                data = {**data, "proposal": clean_proposal(data.get("proposal"), PROPOSALS)}
            return data

        @model_validator(mode="after")
        def _quotes_and_ids_held(self):
            faults = []
            for n, row in enumerate(self.rows, start=1):
                cited = list(dict.fromkeys(TEXT_ID.findall(row.source.upper())))
                held = {i: text_of(st.data, i) for i in cited}
                faults += [f"row {n} cites {i}, which the licensing system does not hold" for i, t in held.items() if t is None]
                if row.quote.strip() and not any(t and quote_is_in(t, row.quote) for t in held.values()):
                    faults.append(f"the words of row {n} are not in a licence, complaint, record or section it cites")
            if faults:
                raise ValueError("The complaint review is not saved: " + "; ".join(faults) + ". Nothing was saved.")
            return self

    return PremisesComplaintReviewDraft


# The operations register() adds to the licensing system.
OPERATIONS = {"get_premises_licence_file", "get_premises_complaint_as_written", "get_premises_licence_history",
              "list_premises_noise_readings", "get_premises_agency_notes", "get_licensing_review_policy",
              "read_premises_file_texts", "work_out_complaint_figures"}


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    lid_p = Path(..., description="The premises licence's id, for example PLN-5905.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def licence_or_404(licence_id: str) -> dict:
        lic = d().get("lc_premises_licences", {}).get(licence_id.strip().upper())
        if lic is None:
            raise not_found("premises licence", licence_id, "The licensing system holds no premises licence with that "
                                                            "id. Nothing else was looked up and nothing was saved.")
        return lic

    def of_licence(kind: str, lic: dict, read) -> list:
        found = [i for i, x in words_of(d()).get(kind, {}).items() if x["licence_id"] == lic["id"]]
        return sorted((read(d(), i) for i in found), key=lambda x: (x.get("dated") or x.get("taken_on"), x["id"]))

    @reg(app, "get", "/premises-licences/{licence_id}/file", "get_premises_licence_file",
         "Get a premises licence as issued, with the list of what is on its file",
         "Read one premises licence for the sale of alcohol and recorded music as issued: the premises by name and "
         "address, the holder as the licence names them, the hours as the licence writes them, a description of the "
         "premises, and each condition by its number in the words of the licence. Then the list of what is on its file, "
         "with no text: each complaint about the premises by id with the day it was received, the channel and whether its "
         "text is held; each record of the licence's history by id, kind and date; each noise reading by id and date; "
         "and each note of the police or another body by id, author and date. Read each to know what it says. Nothing is "
         "worked out or marked here. A licence the system does not hold answers 404 with the id written out. It reads "
         "only.")
    def get_premises_licence_file(licence_id: str = lid_p):
        return licence_file(d(), licence_or_404(licence_id))

    @reg(app, "get", "/premises-complaints/{complaint_id}", "get_premises_complaint_as_written",
         "Get one complaint about a licensed premises as the resident wrote it",
         "Read one complaint about a licensed premises as it was received: its id, the licence it is filed on, the day "
         "received, the channel, the address the complainant gave as written, and the text in the resident's own words, "
         "or text null and text_held false where it was taken by phone and no text is held. Nothing says what the "
         "complaint is about, whether it is borne out or whether it is about the premises it is filed on. A quote is taken "
         "from the text or the address. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_premises_complaint_as_written(complaint_id: str = Path(..., description="The complaint's id, for example "
                                                                                     "LPC-5951.")):
        c = complaint_as_written(d(), complaint_id.strip().upper())
        if c is None:
            raise not_found("complaint", complaint_id, "The licensing system holds no complaint with that id. Nothing "
                                                       "else was looked up.")
        return c

    @reg(app, "get", "/premises-licences/{licence_id}/history", "get_premises_licence_history",
         "Get the history of a premises licence as written",
         "Read every record of one premises licence's history, oldest first: variations, reviews by the licensing "
         "committee, warnings and temporary event notices, each with its id, kind, date and its words as written. Raw "
         "records: no date is counted and nothing says which complaint a record bears on. A licence with none gives an "
         "empty list and a sentence. A licence the system does not hold answers 404 with the id written out. It reads "
         "only.")
    def get_premises_licence_history(licence_id: str = lid_p):
        lic = licence_or_404(licence_id)
        items = of_licence("history", lic, history_as_written)
        return listing(items, licence_id=lic["id"], sentence=(
            f"{len(items)} record{'' if len(items) == 1 else 's'} of the history of {lic['id']}." if items else
            f"No record of the history of {lic['id']} is held."))

    @reg(app, "get", "/premises-licences/{licence_id}/noise-readings", "list_premises_noise_readings",
         "List the noise team's readings at a licensed premises as recorded",
         "Read every reading the noise team took about one premises licence, oldest first: its id, the day and time it "
         "was taken, the place of measurement, the level as recorded, the officer and the officer's note. Raw records: "
         "no level is compared to a limit and nothing says which complaint a reading bears on. None gives an empty list "
         "and a sentence. A licence the system does not hold answers 404 with the id written out. It reads only.")
    def list_premises_noise_readings(licence_id: str = lid_p):
        lic = licence_or_404(licence_id)
        items = of_licence("readings", lic, reading_as_recorded)
        return listing(items, licence_id=lic["id"], sentence=(
            f"{len(items)} noise reading{'' if len(items) == 1 else 's'} on {lic['id']}." if items else
            f"No noise reading is held on {lic['id']}."))

    @reg(app, "get", "/premises-licences/{licence_id}/agency-notes", "get_premises_agency_notes",
         "Get the notes of the police and other bodies on a premises licence",
         "Read every note the police or another body sent about one premises licence, oldest first: its id, who it is "
         "from, its date and its words as written. Raw records: nothing says which complaint a note bears on. None gives "
         "an empty list and a sentence. A licence the system does not hold answers 404 with the id written out. It reads "
         "only.")
    def get_premises_agency_notes(licence_id: str = lid_p):
        lic = licence_or_404(licence_id)
        items = of_licence("notes", lic, note_as_written)
        return listing(items, licence_id=lic["id"], sentence=(
            f"{len(items)} note{'' if len(items) == 1 else 's'} of other bodies on {lic['id']}." if items else
            f"No note of the police or another body is held on {lic['id']}."))

    @reg(app, "get", "/licensing-review-policy", "get_licensing_review_policy",
         "Get the licensing policy on reviews, section by section",
         "Read the part of the licensing policy on the complaints about a licensed premises and reviews of its licence, "
         "section by section: LP-1 to LP-8, each with its id, title and paragraphs. LP-2 gives the period counted, LP-3 "
         "what is counted, LP-4 the matters it names beyond the conditions, LP-5 complaints about a person, LP-6 "
         "temporary event notices, LP-7 noise readings and LP-8 the table of steps. A quote is taken from a title or one "
         "paragraph. It judges no licence.")
    def get_licensing_review_policy():
        items = [section_as_written(d(), i) for i in words_of(d()).get("policy", {})]
        return listing(items, sentence=f"The licensing policy on reviews has {len(items)} sections.")

    @reg(app, "post", "/premises-file-texts", "read_premises_file_texts",
         "Read the words of a list of licences, complaints, records and policy sections (reads only)",
         "Read the words of each premises licence (PLN-), complaint (LPC-), record of a licence's history (PLH-), noise "
         "reading (NTR-), note of another body (PAN-) and section of the licensing policy on reviews (LP-) of a list in "
         "one call, in the order given, as the read of each gives it. Each id the system does not hold is named under "
         "not_held and gives no error. An empty list gives an empty answer. It reads only and saves nothing.")
    def read_premises_file_texts(body: TextList):
        items, missing = [], []
        for ident in dict.fromkeys(str(x).strip().upper() for x in body.ids if str(x).strip()):
            found = text_of(d(), ident)
            if found is None:
                missing.append(ident)
            else:
                items.append(found)
        return listing(items, not_held=missing, sentence=(f"{len(items)} read." + (
            f" The licensing system holds no {join(missing)}." if missing else "")))

    @reg(app, "post", "/premises-licences/{licence_id}/complaint-figures", "work_out_complaint_figures",
         "Work out the figures of a complaint review from what a reader found (reads only)",
         "Given what a reader found in the complaints about one premises licence (each complaint with the mark it found, "
         "the date and time it gives as written and the earlier complaint of the same household; each noise reading with "
         "the complaint it is cited under; the latest warning found), work out the figures. For each complaint: the day "
         "received and whether it falls in the period LP-2 counts (the 12 months up to the authority date); the night its "
         "date names (a date with no year is the latest such day not after the day received), its day of the week, the "
         "licence's hours that night and any temporary event notice in force that night; and whether its time falls "
         "inside those hours (a time before 06:00 is after midnight of that night). The complaints counted (marked "
         "condition or policy, with text, in the period) and the households they come from, a household counted once. "
         "For each reading: the level against the level a condition of the licence sets, by how many dB, whether it is in "
         "the period, and whether it was taken on the night its complaint names. The days from the latest warning to the "
         "authority date, whether it is in the 12 months, and whether it is the latest warning the system holds. The "
         "steps the policy's table (LP-8) lists for that count of households and warning. Last, every id given that the "
         "system does not hold or that is not of this licence. It judges nothing, chooses no step and saves nothing. A "
         "licence the system does not hold answers 404.")
    def work_out_complaint_figures(body: ComplaintFiguresQuestion, licence_id: str = lid_p):
        data, t = d(), today()
        lic = licence_or_404(licence_id)
        w = words_of(data)
        extra = w.get("licences", {}).get(lic["id"], {})
        hours = extra.get("hours_by_day") or [None] * 7
        start = same_date_months_before(t, PERIOD_MONTHS)
        own = {c["id"]: c for c in lic["complaints"]}
        notices = {i: h for i, h in w.get("history", {}).items()
                   if h["licence_id"] == lic["id"] and h["kind"] == "temporary event notice"}
        not_held: list[str] = []
        complaints, nights = [], {}
        for c in body.complaints:
            cid = _plain(c.complaint_id).upper()
            rec = own.get(cid)
            if rec is None:
                not_held.append(cid)
                continue
            mark = _plain(c.mark).lower()
            in_period = rec["received_on"] >= start
            counted = mark in COUNTED and rec["text"] is not None and in_period
            said = [f"{cid}, received {long_date(rec['received_on'])}, "
                    + ("inside the period." if in_period else "before the period, so it is not counted.")]
            night = read_page_date(c.date_as_written, rec["received_on"]) if _plain(c.date_as_written) else None
            nights[cid] = night
            notice = None
            day_hours = None
            if _plain(c.date_as_written) and not night:
                said.append(f"The date written, {_plain(c.date_as_written)}, is not a date the system can read.")
            elif night:
                weekday = _date.fromisoformat(night).weekday()
                day_hours = hours[weekday]
                notice = next(({"id": i, "until": h["until"]} for i, h in sorted(notices.items())
                               if h["event_on"] == night), None)
                said.append(f"The night of {long_date(night)}, a {DAYS[weekday]}: the licence's hours that night are "
                            + (f"{day_hours[0]} to {day_hours[1]}" if day_hours else "closed")
                            + (f", and {notice['id']}, a temporary event notice, is in force that night until "
                               f"{notice['until']}." if notice else "."))
            else:
                said.append("No date is written.")
            time = read_time(c.time_as_written) if _plain(c.time_as_written) else None
            within = None
            if _plain(c.time_as_written) and not time:
                said.append(f"The time written, {_plain(c.time_as_written)}, is not a time the system can read.")
            elif time and night:
                within = inside(day_hours, notice["until"] if notice else None, time)
                said.append(f"The time written, {_plain(c.time_as_written)}, is {'inside' if within else 'outside'} the hours of "
                            + ("the notice." if notice and not inside(day_hours, None, time) and within else
                               "the licence that night."))
            elif time:
                every = {inside(h, None, time) for h in hours}
                if len(every) == 1:
                    within = every.pop()
                    said.append(f"The time written, {_plain(c.time_as_written)}, is {'inside' if within else 'outside'} the licence's "
                                f"hours on every day of the week, {hours_text(hours)}.")
                else:
                    said.append(f"With no date, whether {_plain(c.time_as_written)} falls inside the licence's hours is "
                                "not known: they differ by the day of the week.")
            else:
                said.append("No time is written.")
            household = _plain(c.household).upper()
            if household and household not in own:
                not_held.append(household)
                household = ""
            complaints.append({"complaint_id": cid, "mark": mark, "received_written_out": long_date(rec["received_on"]),
                               "in_the_period": in_period, "counted": counted, "night": night,
                               "night_written_out": long_date(night) if night else None,
                               "day_of_the_week": DAYS[_date.fromisoformat(night).weekday()] if night else None,
                               "notice": notice, "time": time, "inside_the_hours": within, "household": household,
                               "sentence": " ".join(said)})

        # The households: each complaint joined to the earlier one the reader gives, a household counted once.
        root = {c["complaint_id"]: c["complaint_id"] for c in complaints}

        def find(x):
            while root.get(x, x) != x:
                x = root[x]
            return x
        for c in complaints:
            if c["household"] and c["household"] in root:
                root[find(c["complaint_id"])] = find(c["household"])
        groups: dict = {}
        for c in complaints:
            groups.setdefault(find(c["complaint_id"]), []).append(c["complaint_id"])
        counted = [c["complaint_id"] for c in complaints if c["counted"]]
        households = [g for g in groups.values() if any(x in counted for x in g)]
        count = len(households)
        counted_sentence = (
            f"{len(counted)} complaint{'' if len(counted) == 1 else 's'} counted in the period from {long_date(start)} to "
            f"{long_date(t)}" + (f" ({join(counted)}), from {count} household{'' if count == 1 else 's'}: "
                                 + "; ".join(join(g) for g in households) + "." if counted else "."))

        limit = next(iter(sorted((int(k), v) for k, v in extra.get("limits", {}).items())), None)
        readings = []
        for r in body.readings:
            rid = _plain(r.reading_id).upper()
            rec = w.get("readings", {}).get(rid)
            if rec is None or rec["licence_id"] != lic["id"]:
                not_held.append(rid)
                continue
            cid = _plain(r.complaint_id).upper()
            if cid and cid not in own:
                not_held.append(cid)
                cid = ""
            in_period = rec["taken_on"] >= start
            said = (f"{rid}, {rec['level']} at {rec['time']} on {long_date(rec['taken_on'])}, {rec['place']}, "
                    + ("inside the period" if in_period else "before the period"))
            above = by = None
            if limit:
                above, by = rec["level_db"] > limit[1], rec["level_db"] - limit[1]
                said += (f"; {'above' if above else 'not above'} the {limit[1]} dB of condition {limit[0]}"
                         + (f" by {by} dB." if above else "."))
            else:
                said += "; no condition of the licence sets a level."
            same = None
            if cid:
                night = nights.get(cid)
                if night:
                    same = rec["taken_on"] == night
                    said += (f" It was taken on the night {cid} names." if same else
                             f" It was taken on another night than the one {cid} names, {long_date(night)}.")
                else:
                    said += f" {cid} names no night the system can read."
            readings.append({"reading_id": rid, "complaint_id": cid or None, "taken_written_out": long_date(rec["taken_on"]),
                             "time": rec["time"], "level_db": rec["level_db"], "limit_db": limit[1] if limit else None,
                             "condition": limit[0] if limit else None, "above": above, "by_db": by,
                             "in_the_period": in_period, "same_night": same, "sentence": said})
        seen = list(dict.fromkeys(x["reading_id"] for x in readings))
        in_period = [x for x in seen if next(r for r in readings if r["reading_id"] == x)["in_the_period"]]
        above = [x for x in in_period if next(r for r in readings if r["reading_id"] == x)["above"]]
        readings_sentence = (f"{len(in_period)} noise reading{'' if len(in_period) == 1 else 's'} in the period"
                             + (f", {len(above)} above the level a condition sets ({join(above)})." if above else
                                ", none above the level a condition sets." if limit and in_period else "."))

        warnings = sorted([(h["dated"], i) for i, h in w.get("history", {}).items()
                           if h["licence_id"] == lic["id"] and h["kind"] == "warning"])
        latest = warnings[-1][1] if warnings else None
        given = _plain(body.last_warning).upper()
        warning = {"given": given or None, "latest": latest, "given_is_latest": (given or None) == latest}
        if given:
            h = w.get("history", {}).get(given)
            if h is None or h["licence_id"] != lic["id"] or h["kind"] != "warning":
                not_held.append(given)
        if latest:
            h = w["history"][latest]
            days = days_between(h["dated"], t)
            inside_12 = h["dated"] >= start
            warning.update({"dated_written_out": long_date(h["dated"]), "days_since": days, "in_the_12_months": inside_12,
                            "sentence": (f"The latest warning on {lic['id']}, {latest} of {long_date(h['dated'])}, was "
                                         f"{days} day{'' if days == 1 else 's'} before {long_date(t)}, "
                                         + ("inside the 12 months." if inside_12 else "before the 12 months."))})
            if given and given != latest:
                warning["sentence"] += f" The warning given, {given}, is not the latest."
            elif not given:
                warning["sentence"] += " No warning was given."
        else:
            warning.update({"days_since": None, "in_the_12_months": False,
                            "sentence": f"No warning is held on {lic['id']}."
                                        + (f" The warning given, {given}, is not held." if given else "")})

        rows = w.get("table", [])
        warned = bool(warning["in_the_12_months"])
        row = 0 if count < 3 else (2 if warned else 1)
        chosen = rows[row] if rows else {"words": "", "steps": []}
        table = {"section": "LP-8", "row": row, "households": count, "warning_in_the_12_months": warned,
                 "words": chosen["words"], "steps": list(chosen["steps"]),
                 "sentence": (f"LP-8, for {count} household{'' if count == 1 else 's'} in the period and "
                              f"{'a warning' if warned else 'no warning'} in the 12 months, lists: "
                              f"{'; '.join(chosen['steps'])}. Each is for the licensing officer to consider.")}
        return {"licence_id": lic["id"], "day_of_the_figures": long_date(t), "period_starts": start,
                "period_starts_written_out": long_date(start),
                "period_sentence": (f"The period counted runs from {long_date(start)} to {long_date(t)}, the "
                                    f"{PERIOD_MONTHS} months of LP-2."),
                "complaints": complaints, "counted": counted, "households": households, "household_count": count,
                "counted_sentence": counted_sentence, "readings": readings, "readings_sentence": readings_sentence,
                "warning": warning, "table": table, "ids_not_held": list(dict.fromkeys(not_held))}
