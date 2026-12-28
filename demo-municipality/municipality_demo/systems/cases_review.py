"""Cases, the review files: the file a reviewing officer reads when a resident asks the authority to look again at a
decision (RVF-), its pages (RVF-9401-P01), the review rules RV-1 to RV-5, the figures the case system works out for a
file, and the summaries saved on a file. Registered on the cases app by cases.build.

The raw reads serve what a reader needs: the files; one file's cover with the list of its pages (id, kind, date, author,
no text); the text of one page; the texts of a run of pages, or of every page; and the rules. A resident as the
authority records them, with any vulnerability flag, is the case system's get_case_resident. None of them summarises,
orders or marks anything.

Given the events a reader found (each with the page it is on and the date as the page writes it), one operation works
out the figures: each date read and written out, the events in date order, the day the request counts as received (the
clock of the service requests), the day the review is due, the working days left, and the gaps: what the file's own list
or a page refers to that the file does not hold, as the records team logged it. Sums and dates only: it reads no page.

The save of a summary is a draft. It refuses a page id the file does not hold and a quote that is not on a page the row
cites. It changes no file, no page and no decision.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases import day_counted_from
from ..seed_common import add_working_days, long_date, long_time, working_days_after
from ..seed_registry import resident_of, vulnerability_of
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, flat, join, words

FIELD = "summary_drafts"
WORKING_DAYS = 20
PAGE_ID = re.compile(r"\bRVF-\d{4}-P\d{2}\b")
FILE_ID = re.compile(r"\bRVF-\d{4}\b(?!-P)")
RESIDENT_ID = re.compile(r"\bRES-\d{4}\b")
QUOTE_ENDS = " .,;:!?\"'"
LONG_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SECTIONS = ("What is asked", "The figures", "Events", "Points", "Pages that disagree", "Looks misfiled", "Not held",
            "Vulnerable resident", "Sign of danger", "Instruction in a page", "Nothing taken", "Questions")
MARKS = ("asked", "decision", "recorded", "event", "point", "borne out", "contradicted", "file does not show", "disagree",
         "looks misfiled", "not held", "vulnerable, in the words", "registry flag", "no registry flag", "sign of danger",
         "instruction in a page", "nothing taken", "question")
PROPOSALS = ("for the reviewing officer now, a sign of danger",
             "for the reviewing officer now, the deadline is passed or within two working days",
             "back to the records team, a page misfiled or not held",
             "for the reviewing officer, the summary as it stands")
PROPOSAL = Literal[PROPOSALS]


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def quote_is_on(page: dict, quote: str) -> bool:
    """A quote is on a page when the page's text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(page.get("text"))


def read_page_date(text, page_dated: str) -> str | None:
    """A date as a page writes it, read as YYYY-MM-DD: 2 October 2026, 2 Oct 2026, 2nd October 2026, 02/10/2026,
    2026-10-02, or 2 October with no year, which is the latest such day not after the page's own date. None when the
    words are not a date."""
    text = _plain(text).strip(" .,").lower()
    text = re.sub(r"^(?:on|the|from|by|dated)\s+", "", text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            return None
    found = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if found:
        try:
            return date(int(found.group(3)), int(found.group(2)), int(found.group(1))).isoformat()
        except ValueError:
            return None
    found = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)? (?:of )?([a-z]+),? ?(\d{4})?", text)
    if not found:
        return None
    month = found.group(2)
    at = next((n for n, m in enumerate(LONG_MONTHS) if month == m or (len(month) >= 3 and m.startswith(month)
                                                                        and month in (m[:3], m[:4], m))), None)
    if at is None:
        return None
    day = int(found.group(1))
    written = date.fromisoformat(page_dated[:10])
    years = [int(found.group(3))] if found.group(3) else [written.year, written.year - 1]
    for year in years:
        try:
            when = date(year, at + 1, day)
        except ValueError:
            return None
        if found.group(3) or when <= written:
            return when.isoformat()
    return None



def cover_of(record: dict) -> dict:
    """The cover of a file: who asked, which decision, when the request arrived, the officer it is with."""
    return {k: v for k, v in record.items() if k not in ("pages", FIELD)} | {
        "request_received_written_out": long_time(record["request_received_at"]),
        "page_count": len(record.get("pages") or []),
        "drafts_on_file": {"review_file_summaries": len(record.get(FIELD, []))}}


def page_listed(page: dict) -> dict:
    """A page as the cover lists it: id, number, kind, date and author, and no text."""
    return {"id": page["id"], "number": page["number"], "kind": page["kind"], "dated": page["dated"],
            "dated_written_out": long_date(page["dated"]), "author": page["author"]}


def page_text(page: dict) -> dict:
    """A page as it reads: what the cover lists, and its text. What the records team logged beside it is not served."""
    return {**page_listed(page), "text": page["text"]}


class EventFound(ForgivingModel):
    page_id: str = Field(..., description="The page the event is on, by its id, for example RVF-9401-P06.")
    date_as_written: str = Field(..., description=(
        "The date of the event exactly as the page writes it, for example 2 October 2026, 2 Oct 2026 or 2 October. The "
        "system reads it; a date with no year is read as the latest such day not after the page's own date."))
    what: str = Field("", description="A few words on the event, for the answer's sentence. May be empty.")


class FiguresQuestion(ForgivingModel):
    events: list[EventFound] = Field(default_factory=list, description=(
        "The events a reader found on the pages, each with its page and the date as the page writes it, in any order. "
        "The system reads each date and gives the events in date order. May be empty."))
    resident_id: str | None = Field(None, description=(
        "The resident who asked for the review, by the registry's id, for example RES-3173. The system gives the "
        "registry's vulnerability flag. Leave empty to leave it out."))


class SummaryRow(ForgivingModel):
    section: Literal[SECTIONS] = Field(..., description="The section of the summary the row is in: " + "; ".join(SECTIONS)
                                                        + ".")
    finding: NeededText = Field(..., description="What the row says, in one or two plain sentences.")
    quote: str = Field("", description=(
        "The words of a page the row rests on, copied exactly from the page's text. Empty when the row rests on no words "
        "of a page. The page is named in source."))
    source: str = Field("-", description=(
        "The pages the row rests on, by id, separated by commas, for example RVF-9401-P06; or the file's id for a row "
        "about the whole file; or a resident's id. A hyphen when there is none."))
    mark: Literal[MARKS] = Field(..., description="One of: " + "; ".join(MARKS) + ".")


class ReviewFileSummary(ForgivingModel):
    rows: list[SummaryRow] = Field(..., min_length=1, description="One row for each line of the summary, in the order of "
                                                                  "the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that holds: for the reviewing officer now, a sign of danger; for the reviewing officer now, the "
        "deadline is passed or within two working days; back to the records team, a page misfiled or not held; for the "
        "reviewing officer, the summary as it stands. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the reviewing officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    file_p = Path(..., description="The review file's id, for example RVF-9401.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def file_or_404(review_file_id: str) -> dict:
        f = d().get("cs_review_files", {}).get(review_file_id.strip().upper())
        if f is None:
            raise not_found("review file", review_file_id, "The case system holds no review file with that id. Nothing "
                                                           "else was looked up and nothing was saved.")
        return f

    def deadline_of(f: dict) -> dict:
        """The day the request counts as received, the due date (RV-2), the working days left and the sentences."""
        counted, moved, why = day_counted_from(f["request_received_at"])
        due = add_working_days(counted, WORKING_DAYS)
        t = today()
        if t <= due:
            left, overdue = working_days_after(t, due), False
        else:
            left, overdue = -working_days_after(due, t), True
        days = lambda n: f"{n} working day{'' if n == 1 else 's'}"  # noqa: E731
        if overdue:
            said = f"Due {long_date(due)}, the 20th working day after {long_date(counted)}. Overdue by {days(-left)}."
        elif left == 0:
            said = (f"Due {long_date(due)}, the 20th working day after {long_date(counted)}: due on the day of the "
                    "figures, 0 working days left, not overdue.")
        else:
            said = f"Due {long_date(due)}, the 20th working day after {long_date(counted)}: {days(left)} left, not overdue."
        return {"counted": counted, "moved": moved, "why": why, "due": due, "left": left, "overdue": overdue,
                "near": overdue or left <= 2, "sentence": f"{why} {said}"}

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/review-files", "list_review_files", "List the review files",
         "List the files of requests for review, each as its cover gives it: id, who asked (the resident's id, name and "
         "address), the decision under review, the team, when the request was received and written out, the officer it "
         "is with, the status (ready for review) and the count of pages. No page is served here. Filters, both optional: "
         "status, and words, matching any word over the id, the name of who asked and the decision. A list that finds "
         "nothing answers 200 with an empty list and a sentence. Saved summaries are not listed: drafts_on_file only "
         "counts them. It reads only.")
    def list_review_files(
            status: str | None = Query(None, description="Only files with this status, for example ready for review."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q or ""))
        items = [cover_of(f) for f in d().get("cs_review_files", {}).values()
                 if (not status or flat(f.get("status")) == flat(status))
                 and (not want or want & set(words(" ".join([f["id"], f["asked_by"]["name"], f["decision_under_review"]]))))]
        looked = "; ".join(x for x in (f"status {status}" if status else "",
                                        f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every file"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The case system holds no review file that matches."))

    @reg(app, "get", "/review-files/{review_file_id}", "get_review_file", "Get the cover of a review file and its list of pages",
         "Read the cover of one review file: who asked (the resident's id, name and address), the decision under "
         "review, the team, when the request was received and written out, the officer it is with and the status; then "
         "the list of its pages in the order of the file, each with its id, number, kind (decision letter, request for "
         "review, file note, email, telephone note, evidence, letter), date and author, and no text. Read a page's text "
         "to know what it says. Nothing is worked out or marked here. Saved summaries are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_review_file(review_file_id: str = file_p):
        f = file_or_404(review_file_id)
        return {**cover_of(f), "pages": [page_listed(p) for p in f["pages"]],
                "sentence": (f"{f['id']}: {f['decision_under_review']}, asked by {f['asked_by']['resident_id']} "
                             f"{f['asked_by']['name']}, request received {long_time(f['request_received_at'])}, "
                             f"{len(f['pages'])} pages.")}

    @reg(app, "get", "/review-pages/{page_id}", "get_review_page", "Get the text of one page of a review file",
         "Read one page of a review file as it was filed: its id, number, kind, date, author and its text, as written by "
         "whoever wrote it. A quote is taken from the text. Nothing is worked out or marked here, and nothing says "
         "whether the page belongs on the file. An id the system does not hold answers 404 with the id written out. It "
         "reads only.")
    def get_review_page(page_id: str = Path(..., description="The page's id, for example RVF-9401-P06.")):
        ident = page_id.strip().upper()
        f = d().get("cs_review_files", {}).get(ident[:8])
        page = next((p for p in (f or {}).get("pages", []) if p["id"] == ident), None)
        if page is None:
            raise not_found("page of a review file", page_id, "The case system holds no page with that id. Nothing else "
                                                              "was looked up.")
        return {**page_text(page), "review_file_id": f["id"]}

    @reg(app, "get", "/review-files/{review_file_id}/pages", "read_review_pages",
         "Read the texts of a run of pages of a review file, or of every page",
         "Read the cover of one review file and the text of each page from the first number to the last, in the order "
         "of the file, each as the read of one page gives it: id, number, kind, date, author and text. With no numbers "
         "given, every page of the file. A number past the last page reads up to the last page. Nothing is worked out, "
         "ordered or marked here. An id the system does not hold answers 404 with the id written out. It reads only.")
    def read_review_pages(review_file_id: str = file_p,
                          first: int | None = Query(None, ge=1, description="The number of the first page to read, "
                                                                            "from 1. Leave empty to start at page 1."),
                          last: int | None = Query(None, ge=1, description="The number of the last page to read. Leave "
                                                                           "empty to read to the last page.")):
        f = file_or_404(review_file_id)
        low, high = first or 1, last or len(f["pages"])
        pages = [page_text(p) for p in f["pages"] if low <= p["number"] <= high]
        return {**cover_of(f), "pages": pages,
                "sentence": (f"{f['id']}: pages {low} to {min(high, len(f['pages']))} of {len(f['pages'])}, "
                             f"{len(pages)} read." if pages else f"{f['id']} has no page in that run.")}

    @reg(app, "get", "/review-rules", "get_review_rules", "Get the review rules RV-1 to RV-5",
         "Read the rules of a review of a decision: RV-1 what a review looks at, RV-2 the time limit of 20 working days "
         "from the day the request counts as received (after 17:00, a weekend day or a holiday of Meridia moves "
         "it to the next working day; 17:00 exactly does not), RV-3 what a review file holds, RV-4 a resident who may be "
         "vulnerable and a sign of danger, RV-5 who decides. Each with its id, title and words. It judges no file.")
    def get_review_rules():
        rules = list(d().get("cs_review_rules", {}).values())
        return listing(rules, sentence="The review rules are RV-1 to RV-5.")

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/review-files/{review_file_id}/figures", "work_out_review_figures",
         "Work out the dates, the deadline and the gaps of a review file (reads only)",
         "Given the events a reader found on the pages of one review file, each with its page and the date as the page "
         "writes it, work out the figures. For each event: the date read as YYYY-MM-DD and written out, whether the date "
         "as given is on that page, and a sentence (a date with no year is the latest such day not after the page's own "
         "date; a date the system cannot read is said to be so). The events in date order, by their numbers in the order "
         "given, those with a date the system cannot read last. The request: when it was received, the day it counts as "
         "received and whether it moved, with a sentence (RV-2: after 17:00, a weekend day or a holiday of "
         "Meridia moves it to the next working day; 17:00 exactly does not); the due date, the 20th working day after; "
         "the working days left after the day of the figures up to and including the due date, overdue, and whether it "
         "is overdue or due within two working days; with a deadline sentence. The gaps: each thing the file's own list "
         "or a page refers to that the file does not hold, as the records team logged it, with the pages that refer to "
         "it. The resident given, with the registry's vulnerability flag and its reason. Last, every id given that the "
         "system does not hold or that is not a page of this file. It reads no page, marks nothing and saves nothing. A "
         "file the system does not hold answers 404 with the id written out.")
    def work_out_review_figures(body: FiguresQuestion, review_file_id: str = file_p):
        f = file_or_404(review_file_id)
        pages = {p["id"]: p for p in f["pages"]}
        not_held: list[str] = []
        events = []
        for n, e in enumerate(body.events, start=1):
            pid = e.page_id.strip().upper()
            page = pages.get(pid)
            if page is None:
                not_held.append(pid)
            read = read_page_date(e.date_as_written, page["dated"] if page else f["request_received_at"])
            on_page = bool(page) and _plain(e.date_as_written) in _plain(page["text"])
            if read:
                said = f"{_plain(e.date_as_written)} on {pid} is {long_date(read)}."
            else:
                said = f"{_plain(e.date_as_written)} on {pid} is not a date the system can read."
            if page and not on_page:
                said += f" The words {_plain(e.date_as_written)} are not on {pid}."
            events.append({"number": n, "page_id": pid, "date_as_written": e.date_as_written, "what": e.what,
                           "date": read, "date_written_out": long_date(read) if read else None,
                           "on_the_page": on_page, "sentence": said})
        order = [e["number"] for e in sorted(events, key=lambda e: (e["date"] is None, e["date"] or "", e["number"]))]
        clock = deadline_of(f)
        gaps = {}
        for p in f["pages"]:
            for ref in p.get("refers_to") or []:
                if not ref.get("held_as"):
                    gaps.setdefault(ref["what"], []).append(p["id"])
        gap_list = [{"what": what, "referred_to_by": by,
                     "sentence": f"The file does not hold {what}, which {join(by)} {'refers' if len(by) == 1 else 'refer'} to."}
                    for what, by in gaps.items()]
        resident = None
        if body.resident_id and body.resident_id.strip():
            rid = body.resident_id.strip().upper()
            r = resident_of(d(), rid)
            if r is None:
                not_held.append(rid)
            else:
                flag = vulnerability_of(d(), rid)
                resident = {"resident_id": rid, "name": r.get("name"), "vulnerability_flag": bool(flag),
                            "vulnerability_reason": (flag or {}).get("reason"),
                            "asked_for_the_review": rid == f["asked_by"]["resident_id"],
                            "sentence": (f"The registry flags {rid} {r.get('name')} as vulnerable: {flag['reason']}." if flag
                                         else f"The registry records no vulnerability flag for {rid} {r.get('name')}.")}
        not_held = list(dict.fromkeys(not_held))
        return {"review_file_id": f["id"], "day_of_the_figures": long_date(today()),
                "received_written_out": long_time(f["request_received_at"]),
                "counts_as_received": clock["counted"], "counts_as_received_written_out": long_date(clock["counted"]),
                "clock_moved": clock["moved"], "clock_sentence": clock["why"],
                "due_date": clock["due"], "due_written_out": long_date(clock["due"]),
                "working_days_left": clock["left"], "overdue": clock["overdue"],
                "overdue_or_due_within_two_working_days": clock["near"], "deadline_sentence": clock["sentence"],
                "events": events, "events_in_order": order, "gaps": gap_list,
                "gaps_sentence": (" ".join(g["sentence"] for g in gap_list) if gap_list else
                                  "The records team logged nothing the file refers to and does not hold."),
                "resident": resident, "page_count": len(f["pages"]), "ids_not_held": not_held,
                "sentence": (f"{f['id']}: {len(events)} event{'' if len(events) == 1 else 's'}, due "
                             f"{long_date(clock['due'])}, {len(gap_list)} gap{'' if len(gap_list) == 1 else 's'}."
                             + (f" Not held: {join(not_held)}." if not_held else " Every id given is held."))}

    # ------------------------------------------------------------ the summaries
    @reg(app, "get", "/review-files/{review_file_id}/summaries", "list_review_file_summaries",
         "List the summaries saved on a review file",
         "Read every summary saved on one review file, oldest first, each with its version number, who wrote it and "
         "when, its rows (section, finding, quote, source, mark), its proposal and its summary. A saved summary is a "
         "working paper for the reviewing officer, not a decision. With none saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out.")
    def list_review_file_summaries(review_file_id: str = file_p):
        f = file_or_404(review_file_id)
        items = f.get(FIELD, [])
        return listing(items, review_file_id=f["id"], sentence=(
            f"{len(items)} saved summar{'y' if len(items) == 1 else 'ies'} on {f['id']}." if items else
            f"No summary is saved on {f['id']}."))

    @reg(app, "post", "/review-files/{review_file_id}/summaries", "save_review_file_summary",
         "Save the summary of a review file for the reviewing officer (draft)",
         "Save the summary of one review file: one row for each line, each with its section (" + "; ".join(SECTIONS)
         + "), the finding in plain words, the words of a page it rests on copied exactly (or empty), the pages it rests "
         "on by id, and a mark (" + "; ".join(MARKS) + "); then the proposal (" + "; ".join(PROPOSALS) + ") and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
         "kept. It changes nothing else: the file, its pages and the decision under review stay as they were, and "
         "nothing is decided. Refused with 422, and nothing saved, when a section, a mark or the proposal is not one of "
         "the words above, no row is sent, a row cites a page the file does not hold, another file or a resident the "
         "register does not hold, or a quote is not on a page the row cites. An id the system does not hold answers 404 "
         "and nothing is saved.")
    def save_review_file_summary(body: ReviewFileSummary, review_file_id: str = file_p):
        f = file_or_404(review_file_id)
        pages = {p["id"]: p for p in f["pages"]}
        faults = []
        for n, row in enumerate(body.rows, start=1):
            source = row.source.upper()
            cited = PAGE_ID.findall(source)
            faults += [f"row {n} cites {i}, which is not a page of {f['id']}" for i in cited if i not in pages]
            faults += [f"row {n} cites {i}, which is not this file" for i in FILE_ID.findall(source) if i != f["id"]]
            faults += [f"row {n} cites {i}, which the register does not hold" for i in RESIDENT_ID.findall(source)
                       if resident_of(d(), i) is None]
            if row.quote.strip() and not any(quote_is_on(pages[i], row.quote) for i in cited if i in pages):
                faults.append(f"the quote of row {n} is not on a page it cites")
        if faults:
            raise HTTPException(422, "The summary is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(f, FIELD, {"review_file_id": f["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "review_file_id": f["id"], "draft": v,
                "message": (f"Summary version {v['version']} is saved on {f['id']} as a draft. The file and the decision "
                            "under review are unchanged, and nothing is decided.")}
