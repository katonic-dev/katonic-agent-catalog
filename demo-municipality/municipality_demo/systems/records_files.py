"""Records, the file samples: the raw reads a reader needs to say which class of the retention schedule a file belongs
to, the figures the records system works out from a reading, and the classifications saved on a series. Registered on
the records app by records.build.

The raw reads serve: one series with its files (ids, titles, labels and dates as recorded, no text); one file's sample
pages; the samples of a run of files of a series, or of every file; the schedule as text, class by class (what each
covers and does not cover, the trigger, the period, what happens at the end); and the legal holds as recorded. None of
them classifies, measures or marks anything.

Given, for each file, the class a reader puts it under and the trigger date it found with the words, one operation
works out the figures: each date read, the day the period ends, whether that day has passed on the day of the check,
the class that governs where a file holds two, the files under a hold, the files whose label names another class than
the reading, and the count of each standing. Dates and table look-ups only: it reads no page.

The save of a classification is a draft. It refuses a class the schedule does not hold, a page or a file not of the
series, and a quote that is not on a page or in a class the row cites. It destroys, transfers and relabels nothing.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from ..seed_registry import months_back
from .cases_review import read_page_date
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, join

FIELD = "classification_drafts"
STANDINGS = ("due for disposal", "due for review", "not yet due", "on hold", "cannot tell")
OUTCOMES = ("classified", "not settled", "not covered")
PAGE_ID = re.compile(r"\bRCF-\d{4}-P\d{2}\b")
FILE_ID = re.compile(r"\bRCF-\d{4}\b(?!-P)")
SERIES_ID = re.compile(r"\bFSR-\d{4}\b")
CLASS_ID = re.compile(r"\bRS-\d{1,2}\b")
QUOTE_ENDS = " .,;:!?\"'"
TRIGGER_PHRASE = {"closure": "closure", "end of contract": "the end of the contract", "leaving": "leaving",
                  "last action": "the last action", "date of birth": "the date of birth"}
MARKS = ("recorded", "kind of record", "schedule's words", "trigger date", "not settled", "not covered", "label differs",
         "for the records manager", "instruction in a file", "disagree") + STANDINGS
PROPOSALS = ("for the records manager, the schedule cannot settle a file",
             "for the records manager, the reading and the records differ",
             "for the records manager, files are due for disposal",
             "for the records manager, files are due for review",
             "for the records manager, nothing in the series is due")
PROPOSAL = Literal[PROPOSALS]


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def is_in(text: str, quote: str) -> bool:
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(text)


def years_after(iso: str, years: int) -> str:
    """The same date the given number of years later (the last day of the month where the day does not exist)."""
    return months_back(date.fromisoformat(iso), -12 * years)


def file_listed(f: dict, sample: dict) -> dict:
    """A file as the series lists it: id, title, label and dates as recorded, and no text."""
    return {"file_id": f["id"], "title": f["title"], "label": sample.get("label"), "opened_on": sample.get("opened_on"),
            "closed_on": f.get("closed_on"), "page_count": len(sample.get("pages") or [])}


def page_listed(page: dict) -> dict:
    return {"id": page["id"], "number": page["number"], "kind": page["kind"], "dated": page["dated"],
            "dated_written_out": long_date(page["dated"]), "author": page["author"]}


class Reading(ForgivingModel):
    class_id: str = Field(..., description="The class of the schedule the reader puts the file under, for example RS-2.")
    page_id: str = Field("", description=(
        "The page the trigger date is on, by its id, for example RCF-4661-P04. Empty where the reader found no trigger "
        "date, such as a file that is still open."))
    date_as_written: str = Field("", description=(
        "The trigger date exactly as the page writes it, for example 30 May 2024. The system reads it. Empty where the "
        "reader found none."))


class FileReading(ForgivingModel):
    file_id: str = Field(..., description="The file, by its id, for example RCF-4661.")
    outcome: Literal[OUTCOMES] = Field(..., description=(
        "classified, where the reader puts the file under a class; not settled, where the sample does not settle it; not "
        "covered, where the schedule covers no class for it."))
    readings: list[Reading] = Field(default_factory=list, description=(
        "For a classified file, one reading for each kind of record it holds, each with its class and trigger date. "
        "Empty otherwise."))


class FiguresQuestion(ForgivingModel):
    files: list[FileReading] = Field(..., description="One entry for each file of the series, in any order.")


class ClassificationRow(ForgivingModel):
    file: NeededText = Field(..., description="The series (The series), or a file by its id.")
    finding: NeededText = Field(..., description="What the row says, in one or two plain sentences.")
    quote: str = Field("", description=(
        "The words the row rests on, copied exactly from a page or from the schedule's text of a class. Empty when the "
        "row rests on no words. The page or the class is named in source."))
    source: str = Field("-", description=(
        "The pages, files, classes or the series the row rests on, by id, separated by commas, for example "
        "RCF-4661-P02, RS-2. A hyphen when there is none."))
    mark: Literal[MARKS] = Field(..., description="One of: " + "; ".join(MARKS) + ".")


class Classification(ForgivingModel):
    rows: list[ClassificationRow] = Field(..., min_length=1, description="The series, then the rows of each file, in "
                                                                         "the order of the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that holds: " + "; ".join(PROPOSALS) + ". Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the records manager. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    series_p = Path(..., description="The file series' id, for example FSR-4606.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def series_or_404(series_id: str) -> dict:
        s = d().get("rc_series", {}).get(series_id.strip().upper())
        if s is None:
            raise not_found("file series", series_id, "The records system holds no file series with that id. Nothing else "
                                                      "was looked up and nothing was saved.")
        return s

    def sample(fid: str) -> dict:
        return d().get("rc_samples", {}).get(fid) or {"file_id": fid, "pages": []}

    def schedule() -> dict:
        return {c["id"]: c for c in d().get("rc_schedule_text", [])}

    def class_of_label(label) -> dict | None:
        return next((c for c in schedule().values() if _plain(c["title"]).lower() == _plain(label).lower()), None)

    def series_head(s: dict) -> dict:
        cls = schedule().get(s.get("schedule_class") or "")
        return {"id": s["id"], "title": s["title"], "kept_by": s["kept_by"],
                "filed_under": f"{cls['id']} {cls['title']}" if cls else None,
                "drafts_on_file": {"records_classifications": len(s.get(FIELD, []))}}

    def named(ident: str) -> dict:
        """The information request or ombudsman enquiry that names a file, and whether it is open. An id the cases
        system does not hold is taken as open, so that nothing is destroyed on a record that cannot be read."""
        request = d().get("cs_information_requests", {}).get(ident)
        if request:
            return {"id": ident, "kind": "information request", "status": request.get("status"),
                    "open": request.get("status") == "open"}
        enquiry = d().get("cs_ombudsman_enquiries", {}).get(ident)
        if enquiry:
            answered = bool(enquiry.get("responded_on"))
            return {"id": ident, "kind": "ombudsman enquiry", "status": "answered" if answered else "open",
                    "open": not answered}
        return {"id": ident, "kind": "request", "status": "not held by the cases system", "open": True}

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/series/{series_id}/files", "get_series_files", "Get one file series with its files, no text",
         "Read one file series: its id, title, the team that keeps it and the class it is filed under, then each file in "
         "the order kept with its id, title, the label it was filed under, the day it was opened and the day it was "
         "closed as recorded (empty while it is open) and its count of sample pages. No page text, no hold and nothing "
         "worked out. Read a file's sample to know what it holds. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_series_files(series_id: str = series_p):
        s = series_or_404(series_id)
        files = [file_listed(f, sample(f["id"])) for f in s["files"]]
        return {**series_head(s), "files": files,
                "sentence": f"{s['id']}: {s['title']}, {len(files)} file{'' if len(files) == 1 else 's'}."}

    @reg(app, "get", "/files/{file_id}/sample", "get_file_sample", "Get the sample pages of one file",
         "Read the sample of one file as it was filed: its id, the series, the label it was filed under, its dates as "
         "recorded, and three to six pages, each with its id, number, kind (cover sheet, letter, email, form, file note, "
         "certificate, register, slip, index), date, author and text as written. A quote is taken from a page's text. "
         "Nothing is worked out or marked here. An id the system does not hold answers 404 with the id written out. It "
         "reads only.")
    def get_file_sample(file_id: str = Path(..., description="The file's id, for example RCF-4661.")):
        fid = file_id.strip().upper()
        s = next((x for x in d().get("rc_series", {}).values() if fid in [f["id"] for f in x["files"]]), None)
        if s is None:
            raise not_found("file", file_id, "The records system holds no file with that id. Nothing else was looked up.")
        f = next(x for x in s["files"] if x["id"] == fid)
        smp = sample(fid)
        return {**file_listed(f, smp), "series_id": s["id"], "pages": [{**page_listed(p), "text": p["text"]}
                                                                        for p in smp.get("pages") or []]}

    @reg(app, "get", "/series/{series_id}/samples", "read_file_samples",
         "Read the samples of a run of files of a series, or of every file",
         "Read one file series and the sample of each of its files from the first number to the last, in the order "
         "kept, each as the read of one file's sample gives it: id, title, label, dates as recorded, and each page with "
         "its id, number, kind, date, author and text. With no numbers given, every file of the series. A number past the "
         "last file reads up to the last file. Nothing is worked out or marked here. An id the system does not hold "
         "answers 404 with the id written out. It reads only.")
    def read_file_samples(series_id: str = series_p,
                          first: int | None = Query(None, ge=1, description="The number of the first file to read, in "
                                                                            "the order kept, from 1. Leave empty to "
                                                                            "start at the first."),
                          last: int | None = Query(None, ge=1, description="The number of the last file to read. Leave "
                                                                           "empty to read to the last file.")):
        s = series_or_404(series_id)
        low, high = first or 1, last or len(s["files"])
        files = []
        for n, f in enumerate(s["files"], start=1):
            if low <= n <= high:
                smp = sample(f["id"])
                files.append({**file_listed(f, smp), "number": n,
                              "pages": [{**page_listed(p), "text": p["text"]} for p in smp.get("pages") or []]})
        return {**series_head(s), "files": files,
                "sentence": (f"{s['id']}: files {low} to {min(high, len(s['files']))} of {len(s['files'])}, "
                             f"{len(files)} read." if files else f"{s['id']} has no file in that run.")}

    @reg(app, "get", "/retention-schedule/text", "get_retention_schedule_text", "Get the retention schedule as text",
         "Read the retention schedule as it is written, class by class: each class with its id, title, what it covers, "
         "what it does not cover, the trigger that starts the clock (closure, end of contract, leaving, last action, date "
         "of birth) and its words, the period in years, what happens at the end (destroy, review, review for transfer to "
         "the archive), and the whole text of the class. A note says what the schedule does where no class covers a "
         "record and where one file holds two. It judges no file. It reads only.")
    def get_retention_schedule_text():
        from ..seed_records_files import SCHEDULE_NOTE
        classes = list(schedule().values())
        return listing(classes, note=SCHEDULE_NOTE,
                       sentence=f"The retention schedule has the classes {classes[0]['id']} to {classes[-1]['id']}.")

    @reg(app, "get", "/legal-holds", "list_legal_holds", "List the legal holds as recorded",
         "List every legal hold the records system records on a file: the file's id and title, the series, and the "
         "reason as recorded. Filter, optional: series_id. A file under no hold is not listed. Information requests and "
         "ombudsman enquiries that name a file are not holds of this list. It reads only.")
    def list_legal_holds(series_id: str | None = Query(None, description="Only the holds on files of this series, for "
                                                                         "example FSR-4607. Leave empty for every "
                                                                         "series.")):
        items = [{"file_id": f["id"], "title": f["title"], "series_id": s["id"], "reason": f["legal_hold"]}
                 for s in d().get("rc_series", {}).values() for f in s["files"] if f.get("legal_hold")
                 and (not series_id or s["id"] == series_id.strip().upper())]
        return listing(items, sentence=(f"{len(items)} legal hold{'' if len(items) == 1 else 's'} recorded." if items else
                                        "No legal hold is recorded on these files."))

    # ------------------------------------------------------------ the figures
    def reading_figures(f: dict, smp: dict, r: Reading, not_held: list) -> dict:
        cid = r.class_id.strip().upper()
        cls = schedule().get(cid)
        if cls is None:
            not_held.append(cid)
        pid = r.page_id.strip().upper()
        pages = {p["id"]: p for p in smp.get("pages") or []}
        page = pages.get(pid)
        if pid and page is None:
            not_held.append(pid)
        words = _plain(r.date_as_written)
        out = {"class_id": cid, "page_id": pid, "date_as_written": r.date_as_written, "date": None,
               "date_written_out": None, "on_the_page": False, "ends_on": None, "ends_written_out": None,
               "end_action": cls["at_the_end"] if cls else None, "passed": None, "trigger": cls["trigger"] if cls else None}
        if not words:
            out["sentence"] = f"No trigger date was given for {cid}."
            return out
        read = read_page_date(words, page["dated"] if page else today())
        out["on_the_page"] = bool(page) and is_in(page["text"], words)
        if not read:
            out["sentence"] = f"{words} on {pid or 'no page'} is not a date the system can read."
            return out
        out.update(date=read, date_written_out=long_date(read))
        said = f"{words} on {pid} is read as {long_date(read)}"
        if cls:
            ends = years_after(read, cls["period_years"])
            out.update(ends_on=ends, ends_written_out=long_date(ends), passed=ends <= today())
            said += (f"; under {cid} {cls['title']}, {cls['period_years']} years from "
                     f"{TRIGGER_PHRASE.get(cls['trigger'], cls['trigger'])}, the period ends on {long_date(ends)}")
        out["sentence"] = said + "." + ("" if out["on_the_page"] or not page else f" The words {words} are not on {pid}.")
        return out

    def file_figures(s: dict, f: dict, given: FileReading | None, not_held: list) -> dict:
        smp = sample(f["id"])
        label_cls = class_of_label(smp.get("label"))
        out = {"file_id": f["id"], "title": f["title"], "label": smp.get("label"),
               "label_class": label_cls["id"] if label_cls else None, "recorded_closure": f.get("closed_on"),
               "outcome": given.outcome if given else None, "readings": [], "governing": None, "ends_on": None,
               "passed": None, "legal_hold": f.get("legal_hold"), "named_in": [named(i) for i in f.get("named_in", [])],
               "closure_differs": False, "no_trigger_date": False, "label_differs": False, "source": f["id"]}
        if given is None:
            return {**out, "standing": "cannot tell", "sentence": "No reading was given for the file, so when it falls due "
                                                                  "cannot be told."}
        if given.outcome == "not covered":
            out["label_differs"] = bool(label_cls)
            if label_cls:
                out["label_sentence"] = (f"The label names {label_cls['id']} {label_cls['title']}; the reading puts the "
                                         f"file under no class of the schedule.")
            return {**out, "standing": "cannot tell",
                    "sentence": "The schedule covers no class for this file, so no period is given."}
        if given.outcome == "not settled":
            return {**out, "standing": "cannot tell",
                    "sentence": "The sample does not settle the class of the file, so no period is given."}
        readings = [reading_figures(f, smp, r, not_held) for r in given.readings]
        out["readings"] = readings
        classes = [r["class_id"] for r in readings]
        if label_cls and label_cls["id"] not in classes:
            out["label_differs"] = True
            out["label_sentence"] = (f"The label names {label_cls['id']} {label_cls['title']}; the reading puts the file "
                                     f"under {join(classes)}.")
        for r in readings:
            if r["trigger"] == "closure" and r["date"] and f.get("closed_on") and r["date"] != f["closed_on"]:
                out["closure_differs"] = True
                out["closure_sentence"] = (f"The date read for closure under {r['class_id']} is {r['date_written_out']}, "
                                           f"and the records hold the file closed on {long_date(f['closed_on'])}.")
        if not readings:
            return {**out, "standing": "cannot tell", "sentence": "No class was given for the file, so when it falls due "
                                                                  "cannot be told."}
        undated = [r for r in readings if not r["date"]]
        if undated:
            cls = schedule().get(undated[0]["class_id"])
            if not _plain(undated[0]["date_as_written"]) and not f.get("closed_on") and cls:
                return {**out, "standing": "not yet due", "source": cls["id"], "sentence": (
                    f"The file is open; its {cls['period_years']} years under {cls['id']} have not started.")}
            out["no_trigger_date"] = not _plain(undated[0]["date_as_written"]) and bool(f.get("closed_on"))
            return {**out, "standing": "cannot tell", "source": undated[0]["class_id"], "sentence": (
                f"{undated[0]['sentence']} When the file falls due under {undated[0]['class_id']} cannot be told.")}
        if any(r["ends_on"] is None for r in readings):
            return {**out, "standing": "cannot tell", "sentence": "A class given is not in the schedule, so when the file "
                                                                  "falls due cannot be told."}
        gov = max(readings, key=lambda r: r["ends_on"])
        cls = schedule()[gov["class_id"]]
        out.update(governing=gov["class_id"], ends_on=gov["ends_on"], passed=gov["passed"], source=gov["class_id"])
        lead = ""
        if len(readings) > 1:
            others = [r for r in readings if r is not gov]
            lead = (f"Two kinds of record: {gov['class_id']} runs to {gov['ends_written_out']} and "
                    + " and ".join(f"{r['class_id']} to {r['ends_written_out']}" for r in others)
                    + f"; the longer, {gov['class_id']}, governs. ")
        what = "disposal" if cls["at_the_end"] == "destroy" else "review"
        counted = f"Under {cls['id']}, counted from {TRIGGER_PHRASE[cls['trigger']]} on {gov['date_written_out']}, it"
        if not gov["passed"]:
            return {**out, "standing": "not yet due",
                    "sentence": f"{lead}{counted} falls due for {what} on {gov['ends_written_out']}."}
        on_the_day = ", the day of the check, which is due" if gov["ends_on"] == today() else ""
        fell = f"{lead}{counted} fell due for {what} on {gov['ends_written_out']}{on_the_day}"
        if f.get("legal_hold"):
            return {**out, "standing": "on hold", "sentence": (
                f"{fell}, and it is held for {f['legal_hold']}: no {what} while the hold stands.")}
        still_open = [a for a in out["named_in"] if a["open"]]
        if still_open:
            a = still_open[0]
            return {**out, "standing": "on hold", "source": f"{cls['id']}, {a['id']}", "sentence": (
                f"{fell}, and it is named in {a['kind']} {a['id']}, which is open: no {what} while the "
                f"{a['kind'].split()[-1]} is open.")}
        if out["named_in"]:
            a = out["named_in"][0]
            return {**out, "standing": f"due for {what}", "sentence": (
                f"{fell}. The {a['kind']} {a['id']}, which names it, is {a['status']} and holds nothing back.")}
        return {**out, "standing": f"due for {what}", "sentence": f"{fell}."}

    @reg(app, "post", "/series/{series_id}/retention-figures", "work_out_retention_figures",
         "Work out the retention dates of a file series from a reading (reads only)",
         "Given, for each file of one series, the outcome of a reading (classified, not settled, not covered) and, for a "
         "classified file, each class the reader puts it under with the trigger date as the page writes it and the page "
         "it is on, work out the figures. For each reading: the date read and written out, whether the words are on that "
         "page, the day the period ends (the same date the class's years later) and whether that day has passed on the "
         "day of the check (a period that ends on the day of the check has passed), with a sentence. For each file: the "
         "class that governs (the later end, where a file holds two), the legal hold as recorded, the information "
         "requests and ombudsman enquiries that name it and whether each is open, whether the label names another class "
         "than the reading, whether a closure date read differs from the closure the records hold, and a standing (due "
         "for disposal, due for review, not yet due, on hold, cannot tell) with a sentence. A file past its end stands as "
         "on hold while a legal hold stands or a request or an enquiry that names it is open. A file not settled or not "
         "covered stands as cannot tell, with no period. Then the counts of each standing and every id given that the "
         "system does not hold or that is not of this series. It reads no page, marks nothing and saves nothing. A series "
         "the system does not hold answers 404 with the id written out.")
    def work_out_retention_figures(body: FiguresQuestion, series_id: str = series_p):
        s = series_or_404(series_id)
        mine = {f["id"] for f in s["files"]}
        not_held: list[str] = []
        given: dict[str, FileReading] = {}
        for x in body.files:
            fid = x.file_id.strip().upper()
            if fid not in mine:
                not_held.append(fid)
            else:
                given.setdefault(fid, x)
        files = [file_figures(s, f, given.get(f["id"]), not_held) for f in s["files"]]
        counts = {k: sum(1 for f in files if f["standing"] == k) for k in STANDINGS}
        cls = schedule().get(s.get("schedule_class") or "")
        series_sentence = (f"{s['title']}, kept by {s['kept_by']}, filed under {cls['id']} {cls['title']}." if cls else
                           f"{s['title']}, kept by {s['kept_by']}, filed under no class of the retention schedule.")
        not_held = list(dict.fromkeys(not_held))
        return {"series_id": s["id"], "day_of_the_check": long_date(today()), "series_sentence": series_sentence,
                "files": files, "counts": counts,
                "counts_sentence": "; ".join(f"{k}: {join([f['file_id'] for f in files if f['standing'] == k])}"
                                             for k in STANDINGS if counts[k]) + ".",
                "label_differs": [f["file_id"] for f in files if f["label_differs"]],
                "on_hold": [f["file_id"] for f in files if f["standing"] == "on hold"],
                "ids_not_held": not_held,
                "sentence": (f"{s['id']}: {len(files)} files worked out on {long_date(today())}."
                             + (f" Not held: {join(not_held)}." if not_held else " Every id given is held."))}

    # ------------------------------------------------------------ the classifications
    @reg(app, "get", "/series/{series_id}/classifications", "list_records_classifications",
         "List the classifications saved on a file series",
         "Read every classification and retention check saved on one file series, oldest first, each with its version "
         "number, who wrote it and when, its rows (file, finding, quote, source, mark), its proposal and its summary. A "
         "saved classification is a draft for the records manager, not a decision. With none saved the list is empty and "
         "a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_records_classifications(series_id: str = series_p):
        s = series_or_404(series_id)
        items = s.get(FIELD, [])
        return listing(items, series_id=s["id"], sentence=(
            f"{len(items)} saved classification{'' if len(items) == 1 else 's'} on {s['id']}." if items else
            f"No classification is saved on {s['id']}."))

    @reg(app, "post", "/series/{series_id}/classifications", "save_records_classification",
         "Save a classification and retention check of a file series for the records manager (draft)",
         "Save the classification and retention check of one file series: one row for each line, each with the file (The "
         "series, or a file's id), the finding in plain words, the words of a page or of the schedule it rests on copied "
         "exactly (or empty), the pages, files and classes it rests on by id, and a mark (" + "; ".join(MARKS) + "); "
         "then the proposal (" + "; ".join(PROPOSALS) + ") and an optional summary. This is a draft: stored with who "
         "wrote it, a time and a version number, earlier versions kept. It destroys, transfers and relabels nothing and "
         "leaves the series and its files as they were. Refused with 422, and nothing saved, when a mark or the proposal "
         "is not one of the words above, no row is sent, a row cites a class the schedule does not hold, a file or a page "
         "that is not of this series, or another series, or a quote is not on a page or in a class the row cites. An id "
         "the system does not hold answers 404 and nothing is saved.")
    def save_records_classification(body: Classification, series_id: str = series_p):
        s = series_or_404(series_id)
        files = {f["id"] for f in s["files"]}
        pages = {p["id"]: p for fid in files for p in sample(fid).get("pages") or []}
        faults = []
        for n, row in enumerate(body.rows, start=1):
            source = f"{row.source} {row.file}".upper()
            cited_pages = PAGE_ID.findall(source)
            cited_classes = CLASS_ID.findall(source)
            faults += [f"row {n} cites {i}, which is not a page of a file of {s['id']}" for i in cited_pages
                       if i not in pages]
            faults += [f"row {n} cites {i}, which is not a file of {s['id']}" for i in FILE_ID.findall(source)
                       if i not in files]
            faults += [f"row {n} cites {i}, which is not this series" for i in SERIES_ID.findall(source) if i != s["id"]]
            faults += [f"row {n} cites {i}, which the schedule does not hold" for i in cited_classes
                       if i not in schedule()]
            texts = [pages[i]["text"] for i in cited_pages if i in pages]
            texts += [schedule()[i]["text"] for i in cited_classes if i in schedule()]
            if row.quote.strip() and not any(is_in(t, row.quote) for t in texts):
                faults.append(f"the quote of row {n} is not on a page or in a class it cites")
        if faults:
            raise HTTPException(422, "The classification is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(s, FIELD, {"series_id": s["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "series_id": s["id"], "draft": v,
                "message": (f"Classification version {v['version']} is saved on {s['id']} as a draft. The series and its "
                            "files are unchanged and no record was destroyed, transferred or relabelled.")}
