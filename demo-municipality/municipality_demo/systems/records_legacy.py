"""Records, the legacy records: the raw reads a reader needs to turn an old scanned record into data, the figures the
records system works out from a reading, and the data drafts saved on a record. Registered on the records app by
records.build.

The raw reads serve: one legacy record as catalogued, with every page as text read off the scan; one page; and the
authority's data standards for planning decisions (LDS-1) and licences (LDS-2), field by field, with each field's
format, the pattern of a well formed value and its code list. None of them reads a value, measures or marks anything.

Given the value a reader reads for each field and the words of the scan it rests on, one operation works out the
figures: each date, amount, number and reference as a well formed value, whether the words as written read the same,
whether each is possible (a decision before its application, a licence that ends before it is issued, a date or a
reference year before the authority was constituted, a parcel reference whose check figure fails), and whether the
same reference is already in the modern register, with every field where the register differs. Dates and table
look-ups only: it reads no page, and it enters nothing in the register.

The save of a data record is a draft. It refuses a page not of the record and a quote that is not on a page the row
cites. It writes nothing to the modern register.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, flat, join, received_only

FIELD = "data_drafts"
DRAFTS = {FIELD: "legacy_data_drafts"}
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
          "december")
PAGE_ID = re.compile(r"\bLGR-\d{4}-P\d{2}\b")
RECORD_ID = re.compile(r"\bLGR-\d{4}\b(?!-P)")
QUOTE_ENDS = " .,;:!?\"'"
FIGURE_KINDS = ("date", "amount", "number", "reference", "parcel")
MARKS = ("recorded", "read", "doubtful", "not on the scan", "condition", "two records", "for the officer",
         "instruction in the record", "disagree", "not possible", "register", "records differ")
PROPOSALS = ("for the records officer, two records were scanned together: split them before entry",
             "for the records officer, the records differ: check the modern register before entry",
             "for the records officer, the reading and the figures differ: check the scan before entry",
             "for the records officer, answer the questions before entry",
             "for the records officer, ready to check")
PROPOSAL = Literal[PROPOSALS]
# The field of the modern register that holds each field of a standard, where the names differ.
REGISTER_FIELD = {"kind": "licence_kind"}


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def is_in(text: str, quote: str) -> bool:
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(text)


def read_date(words: str) -> str | None:
    """The first date the words give: 9 May 1985, 9th May, 1985, 19 APR 1988 or 19.4.1988. None where there is none a
    plain reading finds, such as a year with a letter in it."""
    text = _plain(words)
    m = re.search(r"(?<![\w])(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})(?!\d)", text)
    if m:
        name = m.group(2).lower()
        month = next((n for n, full in enumerate(MONTHS, start=1) if full == name or full[:3] == name), None)
        if month:
            try:
                return date(int(m.group(3)), month, int(m.group(1))).isoformat()
            except ValueError:
                return None
    m = re.search(r"(?<![\w.])(\d{1,2})[./](\d{1,2})[./](\d{4})(?!\d)", text)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def check_figure(parcel: str) -> int:
    """The check figure of a parcel's five figures: each figure times its place, 1 to 5, summed; the last figure."""
    return sum(int(c) * n for n, c in enumerate(parcel[:5], start=1)) % 10


class Reading(ForgivingModel):
    field: str = Field(..., description="The field of the record's data standard, for example decided.")
    value: str = Field(..., description=(
        "The value the reader reads, in the standard's format: a date as 9 May 1985, an amount as 6.00, a number in "
        "figures, a reference as the standard writes it."))
    as_written: str = Field("", description="The words of the scan the value rests on, exactly as the scan has them.")


class FiguresQuestion(ForgivingModel):
    readings: list[Reading] = Field(..., description="One reading for each field the reader gives a value, in any order.")


class DataRow(ForgivingModel):
    field: NeededText = Field(..., description="The record (The record), a field of the standard by its words, a "
                                              "condition, or what the row is about.")
    value: str = Field("", description="The value read, or the finding in plain words. Empty when there is none.")
    note: str = Field("", description="What is doubtful, or the system's sentence. Empty when there is none.")
    quote: str = Field("", description=(
        "The words of the scan the row rests on, copied exactly from the page named in source. Empty when the row rests "
        "on no words."))
    source: str = Field("-", description="The page or the record the row rests on, by id, for example LGR-4701-P01. A "
                                         "hyphen when there is none.")
    mark: Literal[MARKS] = Field(..., description="One of: " + "; ".join(MARKS) + ".")


class DataDraft(ForgivingModel):
    rows: list[DataRow] = Field(..., min_length=1, description="The record, then the rows of the field table in order.")
    questions: list[str] = Field(default_factory=list, description="The questions for the records officer, in order.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that holds: " + "; ".join(PROPOSALS) + ". Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the records officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    record_p = Path(..., description="The legacy record's id, for example LGR-4701.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def record_or_404(record_id: str) -> dict:
        r = d().get("rc_legacy_records", {}).get(record_id.strip().upper())
        if r is None:
            raise not_found("legacy record", record_id, "The records system holds no legacy record with that id. Nothing "
                                                        "else was looked up and nothing was saved.")
        return r

    def standard_of(r: dict) -> dict:
        return d().get("rc_legacy_standards", {})[r["standard_id"]]

    def as_read(r: dict) -> dict:
        return {**received_only(r, DRAFTS), "page_count": len(r["pages"]),
                "sentence": (f"{r['id']}: {r['title']}, catalogued as a {r['catalogued_as']} in {r['box']}, read against "
                             f"{r['standard_id']}; {len(r['pages'])} page{'' if len(r['pages']) == 1 else 's'}.")}

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/legacy-records/{record_id}", "get_legacy_record",
         "Get one legacy record with every page as read off the scan",
         "Read one old paper record as the scanning bureau gave it: its id, title, what it is catalogued as (planning "
         "decision or licence), the data standard it is read against (LDS-1 or LDS-2), its box, the day it was scanned, "
         "the bureau's note on how the text was read (a mark it could not read is ?, a stamp, a struck word, "
         "handwriting and a margin note are in square brackets), and every page in the order scanned, each with its id, "
         "number and text as read off the scan, line breaks kept. A quote is taken from a page's text. Nothing is read "
         "into fields, worked out or marked here. Saved data drafts are not part of this read: drafts_on_file only "
         "counts them. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_legacy_record(record_id: str = record_p):
        return as_read(record_or_404(record_id))

    @reg(app, "get", "/legacy-pages/{page_id}", "get_legacy_record_page", "Get one page of a legacy record",
         "Read one page of a legacy record as read off the scan: the page's id, its number in the order scanned, the "
         "record's id and the page's text, line breaks kept. Nothing is worked out or marked here. An id the system does "
         "not hold answers 404 with the id written out. It reads only.")
    def get_legacy_record_page(page_id: str = Path(..., description="The page's id, for example LGR-4703-P03.")):
        pid = page_id.strip().upper()
        r = d().get("rc_legacy_records", {}).get(pid[:8])
        page = next((p for p in (r or {}).get("pages", []) if p["id"] == pid), None)
        if page is None:
            raise not_found("page of a legacy record", page_id, "The records system holds no such page. Nothing else was "
                                                                "looked up.")
        return {**page, "record_id": r["id"], "page_count": len(r["pages"])}

    @reg(app, "get", "/legacy-data-standards", "get_legacy_data_standards",
         "Get the data standards for legacy records",
         "Read the authority's data standards for entering old records: LDS-1 for planning decisions and LDS-2 for "
         "licences. Each with its id, title, what it is for, its whole text, and its fields, each with its name, words, "
         "kind (reference, text, date, code, number, amount, parcel), the format in words, the pattern a well formed "
         "value has, the code list where there is one (for example granted, granted with conditions, refused), whether "
         "it is required and what it holds. A note says how a doubtful scan is read. It judges no record. It reads only.")
    def get_legacy_data_standards():
        from ..seed_records_legacy import STANDARDS_NOTE
        items = list(d().get("rc_legacy_standards", {}).values())
        return listing(items, note=STANDARDS_NOTE, sentence=f"{len(items)} data standards: {join([s['id'] for s in items])}.")

    # ------------------------------------------------------------ the figures
    def founded() -> str:
        return d().get("rc_authority_constituted", "0001-01-01")

    def figure_of(kind: str, std: dict, value: str, written: str):
        """The well formed value, how it is written out, and what the words as written read as (None where a plain
        reading of them finds nothing)."""
        value = _plain(value)
        pattern = std.get("pattern") or ""
        well = written_out = reads_as = None
        if kind == "date":
            well = read_date(value) if (not pattern or re.match(pattern, value)) else None
            written_out = long_date(well) if well else None
            reads_as = read_date(written)
        elif kind == "amount":
            well = value if re.fullmatch(r"\d+\.\d{2}", value) else None
            written_out = f"USD {well}" if well else None
            m = re.search(r"(?<![\w.])(\d+\.\d{2})(?![\d])", _plain(written))
            reads_as = m.group(1) if m else None
        elif kind == "number":
            well = str(int(value)) if re.fullmatch(r"\d+", value) else None
            written_out = well
            m = re.search(r"(?<![\w.])(\d+)(?![\d])", _plain(written))
            reads_as = str(int(m.group(1))) if m else None
        elif kind in ("reference", "parcel"):
            well = value if pattern and re.match(pattern, value) else None
            written_out = well
            shape = pattern.strip("^$") if pattern else ""
            m = re.search(shape, _plain(written)) if shape else None
            reads_as = m.group(0) if m else None
        return well, written_out, reads_as

    def reading_figures(std_field: dict, x: Reading) -> dict:
        kind = std_field["kind"]
        out = {"field": std_field["field"], "label": std_field["label"], "kind": kind, "value": x.value,
               "as_written": x.as_written, "well_formed": None, "written_out": None, "readable": None,
               "as_written_reads_as": None, "agrees": None, "possible": True}
        if kind not in FIGURE_KINDS:
            return {**out, "sentence": f"{std_field['label']}: words, not a figure; nothing to work out."}
        well, written_out, reads_as = figure_of(kind, std_field, x.value, x.as_written)
        out.update(well_formed=well, written_out=written_out, readable=well is not None, as_written_reads_as=reads_as,
                   agrees=None if (well is None or reads_as is None) else well == reads_as)
        if well is None:
            return {**out, "possible": None,
                    "sentence": f"{std_field['label']}: {x.value} is not well formed: {std_field['format']}"}
        said = f"{std_field['label']}: {x.value} is read as {written_out}."
        if out["agrees"] is False:
            shown = long_date(reads_as) if kind == "date" else reads_as
            said += f" The words of the scan, {_plain(x.as_written)}, read as {shown}."
        elif reads_as is None and _plain(x.as_written):
            said += " A plain reading of the words of the scan finds no such figure in them."
        if kind == "date" and well < founded():
            out["possible"] = False
            said += f" It is before the authority was constituted on {long_date(founded())}."
        elif kind == "date" and well > today():
            out["possible"] = False
            said += f" It is after the day of the check, {long_date(today())}."
        elif kind == "reference" and int(re.search(r"\d{4}", well).group(0)) < int(founded()[:4]):
            out["possible"] = False
            said += f" Its year is before the authority was constituted in {founded()[:4]}."
        elif kind == "parcel" and int(well[-1]) != check_figure(well):
            out["possible"] = False
            said += f" Its check figure should be {check_figure(well)}: the parcel reference fails its check."
        return {**out, "sentence": said}

    def cross_checks(std_id: str, by: dict) -> list:
        def two(first, second, same_day_too, sentence):
            a, b = by.get(first) or {}, by.get(second) or {}
            start, end = a.get("well_formed"), b.get("well_formed")
            if start and end and (end <= start if same_day_too else end < start):
                return [{"fields": [first, second], "possible": False,
                         "sentence": sentence % (b["written_out"], a["written_out"])}]
            return []
        if std_id == "LDS-1":
            return two("received", "decided", False, "The decision date, %s, is before the application was received, "
                                                     "%s: a decision cannot come before its application.")
        return two("issued", "expires", True, "The licence expires on %s, not after it was issued on %s: a licence "
                                              "cannot end before it starts.")

    def register_check(std_id: str, by: dict) -> dict:
        ref = (by.get("reference") or {}).get("well_formed")
        entry = d().get("rc_modern_register", {}).get(ref or "")
        if not ref:
            return {"reference": None, "held": False, "entry": None, "differs": [],
                    "sentence": "No well formed reference was read, so the modern register was not looked up."}
        if entry is None:
            return {"reference": ref, "held": False, "entry": None, "differs": [],
                    "sentence": f"{ref} is not in the modern register."}
        differs = []
        for name, x in by.items():
            if name == "reference":
                continue
            held = entry.get(REGISTER_FIELD.get(name, name))
            if held is None:
                continue
            mine = x["well_formed"] if x["kind"] in FIGURE_KINDS else _plain(x["value"])
            if mine is None:
                continue
            same = flat(mine) == flat(held) if x["kind"] not in ("number",) else str(held) == str(mine)
            if not same:
                shown = long_date(held) if x["kind"] == "date" else str(held)
                differs.append({"field": name, "register": held, "reading": mine, "sentence": (
                    f"{x['label']}: the scan gives {x['written_out'] or mine} and the modern register holds {shown}.")})
        return {"reference": ref, "held": True, "entry": entry, "differs": differs, "sentence": (
            f"{ref} is already in the modern register, entered on {long_date(entry['entered_on'])}"
            + (f"; it differs from the reading on {join([x['field'] for x in differs])}." if differs else
               "; it holds the same values as the reading."))}

    @reg(app, "post", "/legacy-records/{record_id}/figures", "work_out_legacy_figures",
         "Work out the figures of a reading of a legacy record (reads only)",
         "Given, for each field of the record's data standard that a reader gives a value, the value in the standard's "
         "format and the words of the scan it rests on, work out the figures. For each date, amount, number, reference "
         "and parcel: the well formed value and how it is written out, whether it is well formed, what a plain reading of "
         "the words as written gives and whether the two agree (empty where a plain reading finds nothing, such as a year "
         "written with a letter), and whether it is possible: a date or a reference year before the authority was "
         "constituted, a date after the day of the check, or a parcel reference whose check figure fails is not, with a "
         "sentence. Then the checks across fields (a decision dated before its application was received; a licence that "
         "expires before it is issued), whether the reference is already in the modern register and every field where "
         "the register differs from the reading, and every field given that the standard does not hold or that is given "
         "twice. It reads no page, marks nothing, enters nothing in the register and saves nothing. A record the system "
         "does not hold answers 404 with the id written out.")
    def work_out_legacy_figures(body: FiguresQuestion, record_id: str = record_p):
        r = record_or_404(record_id)
        std = standard_of(r)
        fields = {f["field"]: f for f in std["fields"]}
        not_held, by = [], {}
        for x in body.readings:
            name = flat(x.field)
            if name not in fields or name in by:
                not_held.append(x.field)
                continue
            by[name] = reading_figures(fields[name], x)
        readings = [by[f] for f in fields if f in by]
        across = cross_checks(std["id"], by)
        reg_check = register_check(std["id"], by)
        not_possible = list(dict.fromkeys([x["field"] for x in readings if x["possible"] is False]
                                          + [f for c in across for f in c["fields"]]))
        return {"record_id": r["id"], "standard_id": std["id"], "day_of_the_check": long_date(today()),
                "authority_constituted": long_date(founded()), "record_sentence": as_read(r)["sentence"],
                "readings": readings, "across": across, "register": reg_check, "not_possible": not_possible,
                "disagree": [x["field"] for x in readings if x["agrees"] is False],
                "fields_not_held": not_held,
                "sentence": (f"{r['id']}: {len(readings)} readings worked out on {long_date(today())}."
                             + (f" Not possible: {join(not_possible)}." if not_possible else " Every figure is possible.")
                             + (f" Not fields of {std['id']}: {join(not_held)}." if not_held else ""))}

    # ------------------------------------------------------------ the data drafts
    @reg(app, "get", "/legacy-records/{record_id}/data-drafts", "list_legacy_data_drafts",
         "List the data drafts saved on a legacy record",
         "Read every data draft saved on one legacy record, oldest first, each with its version number, who wrote it and "
         "when, its rows (field, value, note, quote, source, mark), the questions for the records officer, its proposal "
         "and its summary. A saved draft is for the records officer to check, not an entry in the modern register. With "
         "none saved the list is empty and a sentence says so. An id the system does not hold answers 404 with the id "
         "written out.")
    def list_legacy_data_drafts(record_id: str = record_p):
        r = record_or_404(record_id)
        items = r.get(FIELD, [])
        return listing(items, record_id=r["id"], sentence=(
            f"{len(items)} saved data draft{'' if len(items) == 1 else 's'} on {r['id']}." if items else
            f"No data draft is saved on {r['id']}."))

    @reg(app, "post", "/legacy-records/{record_id}/data-drafts", "save_legacy_data_draft",
         "Save the data read off a legacy record for the records officer (draft)",
         "Save the field table of one legacy record: one row for each line, each with the field (The record, a field of "
         "the standard, a condition or what the row is about), the value or the finding, a note, the words of the scan "
         "it rests on copied exactly (or empty), the page or the record by id, and a mark (" + "; ".join(MARKS) + "); "
         "then the questions for the records officer, the proposal (" + "; ".join(PROPOSALS) + ") and an optional "
         "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
         "enters nothing in the modern register and leaves the record as it was. Refused with 422, and nothing saved, "
         "when a mark or the proposal is not one of the words above, no row is sent, a row cites a page that is not of "
         "this record or another record, or a quote is not on a page the row cites. An id the system does not hold "
         "answers 404 and nothing is saved.")
    def save_legacy_data_draft(body: DataDraft, record_id: str = record_p):
        r = record_or_404(record_id)
        pages = {p["id"]: p for p in r["pages"]}
        faults = []
        for n, row in enumerate(body.rows, start=1):
            source = f"{row.source} {row.field}".upper()
            cited = PAGE_ID.findall(source)
            faults += [f"row {n} cites {i}, which is not a page of {r['id']}" for i in cited if i not in pages]
            faults += [f"row {n} cites {i}, which is not this record" for i in RECORD_ID.findall(source) if i != r["id"]]
            if row.quote.strip() and not any(is_in(pages[i]["text"], row.quote) for i in cited if i in pages):
                faults.append(f"the quote of row {n} is not on a page it cites")
        if faults:
            raise HTTPException(422, "The data draft is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(r, FIELD, {"record_id": r["id"], "rows": [x.model_dump() for x in body.rows],
                                    "questions": list(body.questions), "proposal": body.proposal,
                                    "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "record_id": r["id"], "draft": v,
                "message": (f"Data draft version {v['version']} is saved on {r['id']} as a draft. Nothing was entered in "
                            "the modern register and the record is unchanged.")}
