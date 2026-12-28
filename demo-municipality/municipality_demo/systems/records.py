"""Records: the retention schedule RS-1 to RS-7 and the file series the authority keeps, each with its files.

For a series the system works out, for each file, the day it falls due under its class of the schedule (the years kept
counted from the day the file was closed) and what is due on the day of the check: disposal, review, nothing yet, a file
on hold, or that it cannot be told. A file past its day is on hold while a legal hold stands on it, or while an
information request or an ombudsman enquiry that names it is open. Nothing here destroys, transfers or reviews a record.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import long_date
from ..seed_registry import months_back
from . import records_files  # the file samples, the schedule as text, the figures of a reading and its save
from . import records_legacy  # the legacy records read off their scans, the data standards, their figures and data drafts
from .given_text import DraftedBy, NeededText
from .licensing_shared import clean_proposal, join, received_only

KEY = "records"
TITLE = "Records"
LINE = ("The retention schedule RS-1 to RS-7 and the file series the authority keeps, each with its files and a sample of "
        "each file's contents.")

DRAFTS = {"check_drafts": "retention_checks", records_files.FIELD: "records_classifications"}
STANDINGS = ("due for disposal", "due for review", "not yet due", "on hold", "cannot tell")
MARK = Literal["recorded", "due for disposal", "due for review", "not yet due", "on hold", "cannot tell"]
PROPOSAL = Literal["for the records manager, nothing in the series is due", "for the records manager, files are due for disposal",
                   "for the records manager, files are due for review", "for the records manager, the schedule cannot settle a file"]


def due_on(closed_on: str, years: int) -> str:
    """The same date the given number of years after the day the file was closed."""
    return months_back(date.fromisoformat(closed_on), -12 * years)


class RetentionRow(ForgivingModel):
    file: NeededText = Field(..., description="The series, or a file by its id and title.")
    what_the_schedule_says: NeededText = Field(..., description="What the schedule and the file show, in one line.")
    source: str = Field("-", description="The class of the schedule or the record the fact comes from. A hyphen when there is none.")
    mark: MARK = Field(..., description="recorded for the series; for a file: due for disposal, due for review, not yet due, "
                                        "on hold or cannot tell.")


class RetentionCheck(ForgivingModel):
    rows: list[RetentionRow] = Field(..., min_length=1, description="The series, then one row for each file, in order.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the records manager, the schedule cannot settle a file; for the records manager, files "
        "are due for disposal; for the records manager, files are due for review; for the records manager, nothing in the "
        "series is due. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the records manager. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The records system of the simulated authority. It holds the retention schedule RS-1 to RS-7, each class with the "
        "years a file is kept, the day they are counted from and what happens then, and the file series the authority keeps "
        "(FSR-), each with its class and its files (RCF-) with the day each was closed, any legal hold and the information "
        "requests and ombudsman enquiries that name it. One read of a "
        "series works out what is due for each file on the day of the check. Raw reads serve each file's label, its "
        "dates as recorded and a sample of its pages as text, the schedule as text and the legal holds; one operation "
        "works out the dates of a reading of the files. The saves are drafts for the records manager: "
        "nothing here destroys, transfers, relabels or reviews a record."))
    st = ctx.store

    def d() -> dict:
        return st.data

    series_p = Path(..., description="The file series' id, for example FSR-4601.")

    def series_or_404(series_id: str) -> dict:
        s = d().get("rc_series", {}).get(series_id.strip().upper())
        if s is None:
            raise not_found("file series", series_id, "The records system holds no file series with that id. Nothing else "
                                                      "was looked up and nothing was saved.")
        return s

    def named(ident: str) -> dict:
        """The information request or ombudsman enquiry that names a file, and whether it is open. A request is open
        while its status says so; an enquiry is open until a response is recorded on it; an id the cases system does
        not hold is taken as open, so that nothing is destroyed on a record that cannot be read."""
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

    def file_measure(s, cls, f, today):
        asked = [named(i) for i in f.get("named_in", [])]
        out = {"file": f["id"], "title": f["title"], "closed_on": f["closed_on"], "legal_hold": f["legal_hold"],
               "named_in": asked}
        if not cls:
            return {**out, "standing": "cannot tell", "due_on": None, "source": s["id"], "sentence": (
                "The series has no class of the retention schedule, so when the file falls due cannot be told.")}
        if not f["closed_on"]:
            return {**out, "standing": "not yet due", "due_on": None, "source": cls["id"], "sentence": (
                f"The file is open; its {cls['keep_years']} years under {cls['id']} have not started.")}
        due = due_on(f["closed_on"], cls["keep_years"])
        closed = f"Closed {long_date(f['closed_on'])}; under {cls['id']} it"
        if due > today:
            return {**out, "standing": "not yet due", "due_on": due, "source": cls["id"], "sentence": (
                f"{closed} falls due for {'disposal' if cls['then'] == 'destroy' else 'review'} on {long_date(due)}.")}
        what = "disposal" if cls["then"] == "destroy" else "review"
        on_the_day = ", the day of the check, which is due" if due == today else ""
        if f["legal_hold"]:
            return {**out, "standing": "on hold", "due_on": due, "source": cls["id"], "sentence": (
                f"{closed} fell due for {what} on {long_date(due)}{on_the_day}, and it is held for {f['legal_hold']}: "
                f"no {what} while the hold stands.")}
        still_open = [a for a in asked if a["open"]]
        if still_open:
            a = still_open[0]
            return {**out, "standing": "on hold", "due_on": due, "source": f"{cls['id']}, {a['id']}", "sentence": (
                f"{closed} fell due for {what} on {long_date(due)}{on_the_day}, and it is named in {a['kind']} {a['id']}, "
                f"which is open: no {what} while the {a['kind'].split()[-1]} is open.")}
        if asked:
            a = asked[0]
            return {**out, "standing": f"due for {what}", "due_on": due, "source": cls["id"], "sentence": (
                f"{closed} fell due for {what} on {long_date(due)}{on_the_day}. The {a['kind']} {a['id']}, which names "
                f"it, is {a['status']} and holds nothing back.")}
        return {**out, "standing": f"due for {what}", "due_on": due, "source": cls["id"], "sentence": (
            f"{closed} fell due for {what} on {long_date(due)}{on_the_day}.")}

    def check(s: dict) -> dict:
        today = st.settings.municipality_today.isoformat()
        cls = d().get("rc_schedule", {}).get(s.get("schedule_class") or "")
        files = [file_measure(s, cls, f, today) for f in s["files"]]
        counts = {k: sum(1 for f in files if f["standing"] == k) for k in STANDINGS}
        if cls:
            then = "destroy" if cls["then"] == "destroy" else cls["then"]
            series_sentence = (f"{s['title']}, kept by {s['kept_by']}, under {cls['id']} {cls['title']}: keep "
                               f"{cls['keep_years']} years after {cls['counted_from']}, then {then}.")
        else:
            series_sentence = f"{s['title']}, kept by {s['kept_by']}, under no class of the retention schedule."
        return {**received_only(s, DRAFTS), "added_by_the_authority": {
            "day_of_the_check": long_date(today),
            "series_sentence": series_sentence,
            "schedule_class": cls,
            "file_measures": files,
            "counts": counts,
            "counts_sentence": "; ".join(f"{k}: {join([f['file'] for f in files if f['standing'] == k])}"
                                         for k in STANDINGS if counts[k]) + ".",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/retention-schedule", "get_retention_schedule", "Get the retention schedule RS-1 to RS-7",
         "Read the retention schedule: each class RS-1 to RS-7 with its title, the years a file is kept, the day they are "
         "counted from and what happens then (destroy, or review). On a limit: a file falls due on the same date the given "
         "years after the day it was closed, and a file that falls due on the day of the check is due. It judges no file.")
    def get_retention_schedule():
        return listing(list(d().get("rc_schedule", {}).values()), sentence="The retention schedule has the classes RS-1 to RS-7.")

    @reg(app, "get", "/series", "list_file_series", "List the file series",
         "List the file series the authority keeps: id, title, the team that keeps it, its class of the retention schedule "
         "(empty where none was given) and its files. Saved checks are not listed: drafts_on_file only counts them.")
    def list_file_series():
        items = [received_only(s, DRAFTS) for s in d().get("rc_series", {}).values()]
        return listing(items, sentence=f"Found {len(items)}.")

    @reg(app, "get", "/series/{series_id}", "get_file_series", "Get one file series as kept",
         "Read one file series as it is kept: id, title, the team that keeps it, its class of the retention schedule (empty "
         "where none was given), and each file with its id, title, the day it was closed (empty while it is open), any "
         "legal hold with its reason and the ids of the information requests and ombudsman enquiries that name it. "
         "Nothing is worked out here. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_file_series(series_id: str = series_p):
        return received_only(series_or_404(series_id), DRAFTS)

    @reg(app, "get", "/series/{series_id}/retention-check", "get_retention_check",
         "Get one file series with what is due for each file",
         "Read one file series whole, in one call. First the series as kept. Then, under added_by_the_authority: the day of "
         "the check, a sentence that gives the series and its class, the class itself, and file_measures, one for each file "
         "with the day it falls due and a standing (due for disposal, due for review, not yet due, on hold, cannot tell) and "
         "a sentence; and the count of files of each standing. A file past its day stands as on hold while a legal hold "
         "stands on it, or while an information request or an ombudsman enquiry that names it is open; a series with no "
         "class stands as cannot tell for every file. It destroys nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_retention_check(series_id: str = series_p):
        return check(series_or_404(series_id))

    @reg(app, "get", "/series/{series_id}/retention-checks", "list_retention_checks", "List the checks saved on a file series",
         "Read every retention check saved on one file series, oldest first, each with its version number, who wrote it and "
         "when, its rows (file, what the schedule says, source, mark), its proposal and its summary. A saved check is a "
         "draft for the records manager, not a decision. With none saved the list is empty and a sentence says so. An id "
         "the system does not hold answers 404 with the id written out.")
    def list_retention_checks(series_id: str = series_p):
        s = series_or_404(series_id)
        items = s.get("check_drafts", [])
        return listing(items, series_id=s["id"], sentence=(
            f"{len(items)} saved check{'' if len(items) == 1 else 's'} on {s['id']}." if items else
            f"No retention check is saved on {s['id']}."))

    @reg(app, "post", "/series/{series_id}/retention-checks", "save_retention_check",
         "Save a retention check of a file series for the records manager (draft)",
         "Save the retention check of one file series: a row for the series and one for each file, each with what the "
         "schedule says, the source and a mark (recorded, due for disposal, due for review, not yet due, on hold, cannot "
         "tell), the proposal (for the records manager, nothing in the series is due; files are due for disposal; files are "
         "due for review; the schedule cannot settle a file) and an optional summary. This is a draft: stored with who wrote "
         "it, a time and a version number, earlier versions kept. It destroys, transfers and reviews nothing and leaves the "
         "series as it was. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or "
         "no row is sent. An id the system does not hold answers 404 and nothing is saved.")
    def save_retention_check(body: RetentionCheck, series_id: str = series_p):
        s = series_or_404(series_id)
        v = st.add_draft(s, "check_drafts", {"series_id": s["id"], "rows": [r.model_dump() for r in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "series_id": s["id"], "draft": v,
                "message": (f"Check version {v['version']} is saved on {s['id']} as a draft. The series is unchanged and "
                            "no record was destroyed, transferred or reviewed.")}

    records_files.register(app, ctx)
    records_legacy.register(app, ctx)
    return app
