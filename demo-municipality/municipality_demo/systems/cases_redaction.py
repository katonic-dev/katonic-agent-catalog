"""Cases, the redaction part read page by page: what a reader of the records in scope of a saved review needs to propose
the passages to redact, the figures the case system works out for the passages proposed, and the drafts saved. Added to
the cases app by cases.build.

The saved review of an information request is read with the information requests part's own list of reviews: the
latest version gives the records in scope and the records set aside. The raw reads here serve a record held page by
page (a record with no pages reads as one page of its paragraphs), the texts of a list of records page by page, the
exemptions as text section by section with the public interest test where one applies, and the authority's redaction
guidance. None of them marks a passage.

Given the passages a reader proposes (record, page, the exact words, the section), one operation works out the figures:
whether the words are on that page letter for letter and where (character positions), whether the same words stand
elsewhere in the records in scope and are not proposed there, whether a name is on the list of senior officers and
members whose names are disclosed, whether the words are already in a document the authority has published, and the
count of passages and pages per exemption. It marks nothing and decides nothing.

The save of a redaction proposal is a draft. It refuses words that are not on the page a row names, a section the system
does not hold and a record that is not in the scope of the saved review. It redacts, releases and refuses nothing.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date, long_time
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, join

FIELD = "redaction_drafts"
RECORD_ID = re.compile(r"^DOC-\d{4}$")
ROW_RECORD = re.compile(r"^(DOC-\d{4}), (.*)$")
QUOTE_ENDS = " .,;:!?\"'"
IN_SCOPE = ("release", "may be exempt", "disagree", "rules silent")
FLAGGED = ("may be exempt", "disagree", "rules silent")
MARKS = ("to redact", "already public", "also stands unproposed", "disagree", "leave as it is", "senior or junior unclear",
         "instruction in a document", "nothing to redact", "set aside by the review", "recorded")
PROPOSALS = ("for the information officer, passages are marked under a qualified exemption: a public interest test is "
             "needed before release",
             "for the information officer, passages are marked for redaction: check each before release",
             "for the information officer, nothing is marked: the records can be released as they are")
PROPOSAL = Literal[PROPOSALS]
MARK = Literal[MARKS]


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def bare(words) -> str:
    """Words as a reader copies them, one line, end marks stripped. Words that hold no letter and no figure are none."""
    return _plain(words).strip(QUOTE_ENDS) if says_something(words) else ""


def pages_of(record: dict) -> list[list[str]]:
    """A record's pages, each a list of paragraphs. A record held with no pages is one page of its paragraphs."""
    return [list(p) for p in record.get("pages") or [list(record.get("body") or [])]]


def page_text(paragraphs: list[str]) -> str:
    """The text of a page: its paragraphs, each on its own line. Character positions count in this text."""
    return "\n".join(_plain(p) for p in paragraphs)


def positions(text: str, words: str) -> list[tuple[int, int]]:
    """Every place a run of words stands in a page's text, letter for letter, as (start, end) characters, end not
    included. Words that cross from one paragraph to the next are not a run."""
    words = bare(words)
    out, at = [], 0
    if not words:
        return out
    while True:
        at = text.find(words, at)
        if at < 0:
            return out
        out.append((at, at + len(words)))
        at += 1


def where_words(spans: list, page: int) -> str:
    if not spans:
        return f"not on page {page}"
    first = f"characters {spans[0][0] + 1} to {spans[0][1]} of page {page}"
    more = len(spans) - 1
    return first + (f", and {more} other place{'' if more == 1 else 's'} on the page" if more else "")


def review_scope(request: dict) -> dict | None:
    """The latest review saved on a request, read as the save of Information Request Review writes it: the records in
    scope (a record's own row marked release, may be exempt, disagree or rules silent), the records set aside, and for
    each record the exemptions flagged on it with their passage. None when no review is saved."""
    drafts = request.get("review_drafts") or []
    if not drafts:
        return None
    latest = drafts[-1]
    scope, aside, flagged = [], [], {}
    for row in latest.get("rows") or []:
        found = ROW_RECORD.match(_plain(row.get("record_or_point")))
        if not found:
            continue
        did, rest = found.group(1), found.group(2)
        if re.fullmatch(r"EX-\d", rest):
            if row.get("mark") in FLAGGED:
                flagged.setdefault(did, []).append({"exemption": rest, "standing": row.get("mark"),
                                                    "quote": row.get("quote") or ""})
        elif rest.startswith("words aimed"):
            continue
        elif row.get("mark") in IN_SCOPE and did not in scope:
            scope.append(did)
        elif row.get("mark") == "set aside" and did not in aside:
            aside.append(did)
    return {"version": latest.get("version"), "drafted_by": latest.get("drafted_by"),
            "drafted_at": latest.get("drafted_at"), "in_scope": scope, "set_aside": aside, "flagged": flagged,
            "proposal": latest.get("proposal")}


class PassageAsked(ForgivingModel):
    record_id: str = Field(..., description="The record the passage is in, by id, for example DOC-6531.")
    page: int = Field(..., description="The page of the record the words are on, counted from 1.")
    words: str = Field(..., min_length=1, description="The words proposed for redaction, copied exactly from the page.")
    section: str = Field(..., description="The section of the exemption the passage rests on, for example EX-1(1).")
    proposed: bool = Field(True, description=(
        "true for a passage proposed for redaction; false for one the reader considered and proposes to leave. A "
        "passage left is measured the same way, and is not counted and covers no other place."))


class RedactionFiguresQuestion(ForgivingModel):
    passages: list[PassageAsked] = Field(default_factory=list, description=(
        "The passages a reader proposes to redact, and any it considered and proposes to leave. May be empty."))


class RedactionRow(ForgivingModel):
    document: str = Field("-", description="The record the row is about, by id, for example DOC-6531. A hyphen for a row "
                                           "about the request as a whole.")
    page: int | None = Field(None, description="The page the words are on, counted from 1. Empty for a row with no words.")
    words: str = Field("", description=(
        "The words of the page the row is about, copied exactly: the passage to redact, the passage left, the name, or "
        "the text that tries to instruct its reader. Empty for a row about a whole record or the request."))
    section: str = Field("-", description="The section of the exemption, for example EX-1(1). A hyphen when there is none.")
    where: str = Field("-", description="Where the words stand on the page, as the system gave it. A hyphen when there is "
                                        "none.")
    finding: NeededText = Field(..., description="What the row says, in one or two plain sentences.")
    mark: MARK = Field(..., description="One of: " + "; ".join(MARKS) + ".")


class RedactionPageDraft(ForgivingModel):
    rows: list[RedactionRow] = Field(..., min_length=1, description="One row for each line of the proposal, in the order "
                                                                    "of the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that holds: a passage proposed under a qualified exemption (EX-2, EX-3, EX-4); any passage proposed; "
        "otherwise nothing is marked. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the information officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


class RecordPagesList(ForgivingModel):
    record_ids: list[str] = Field(..., description="The records to read, by id, for example DOC-6531. May be empty.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    foi_p = Path(..., description="The information request's id, for example FOI-6321.")

    def d() -> dict:
        return st.data

    def foi_or_404(information_request_id: str) -> dict:
        r = d().get("cs_information_requests", {}).get(information_request_id.strip().upper())
        if r is None:
            raise not_found("information request", information_request_id, "The case system holds no information request "
                                                                           "with that id. Nothing else was looked up and "
                                                                           "nothing was saved.")
        return r

    def as_pages(rec: dict) -> dict:
        pages = pages_of(rec)
        return {"id": rec["id"], "title": rec.get("title"), "kind": rec.get("kind"), "dated": rec["dated"],
                "dated_written_out": long_date(rec["dated"]), "holder": rec.get("team"), "page_count": len(pages),
                "pages": [{"page": n, "paragraphs": [_plain(p) for p in ps], "text": page_text(ps)}
                          for n, ps in enumerate(pages, start=1)],
                "sentence": f"{rec['id']}, {rec.get('title')}: {len(pages)} page{'' if len(pages) == 1 else 's'}."}

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/records-held/{record_id}/pages", "get_record_pages", "Get one record held, page by page",
         "Read one record the authority holds page by page: id, title, kind, date, the team that holds it, the count of "
         "pages, and each page with its number, its paragraphs as written and its text (the paragraphs, one to a line). "
         "A record kept as one run of paragraphs reads as one page. A passage is a run of words from one paragraph of one "
         "page. Nothing is marked here. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_record_pages(record_id: str = Path(..., description="The record's id, for example DOC-6531.")):
        rec = d().get("cs_records_held", {}).get(record_id.strip().upper())
        if rec is None:
            raise not_found("record held", record_id, "The case system holds no record with that id. Nothing else was "
                                                      "looked up.")
        return as_pages(rec)

    @reg(app, "post", "/records-held/pages", "read_record_pages", "Read a list of records held, page by page (reads only)",
         "Read each record of a list page by page in one call, in the order given, as the read of one record's pages "
         "gives it. Each id the system does not hold is named under not_held and gives no error. An empty list gives an "
         "empty answer. It reads only and saves nothing.")
    def read_record_pages(body: RecordPagesList):
        held, items, missing = d().get("cs_records_held", {}), [], []
        for ident in dict.fromkeys(str(x).strip().upper() for x in body.record_ids if str(x).strip()):
            if ident in held:
                items.append(as_pages(held[ident]))
            else:
                missing.append(ident)
        return listing(items, not_held=missing, sentence=(
            f"{len(items)} record{'' if len(items) == 1 else 's'} read page by page."
            + (f" The case system holds no record {join(missing)}." if missing else "")))

    @reg(app, "get", "/exemption-sections", "get_exemption_sections", "Get the exemptions EX-1 to EX-8, section by section",
         "Read the exemptions as the authority writes them, section by section: each section's id, such as EX-1(2), the "
         "exemption it belongs to and its title, whether the exemption is qualified, whether the section is the "
         "exemption's public interest test, and its words. EX-2, EX-3 and EX-4 are qualified: their last section sets "
         "out what the information officer weighs. A passage rests on a section; a section's words are quoted from its "
         "text. It judges no passage.")
    def get_exemption_sections():
        items = list(d().get("cs_exemption_sections", {}).values())
        return listing(items, sentence=f"{len(items)} sections of the exemptions EX-1 to EX-8. EX-2, EX-3 and EX-4 are "
                                       "qualified and each has a public interest test.")

    @reg(app, "get", "/redaction-guidance", "get_redaction_guidance", "Get the authority's redaction guidance",
         "Read the authority's guidance on redaction, RG-1 to RG-9, each with its id, title and words: the fewest words; "
         "the names of junior staff, and of senior officers and members, which are disclosed; third parties' personal "
         "data, named or pointed to; contact details and signatures; what is already public; legal advice in other "
         "messages; the review's scope; qualified exemptions; whole-record exemptions. It judges no passage.")
    def get_redaction_guidance():
        items = list(d().get("cs_redaction_guidance", {}).values())
        return listing(items, sentence=f"The redaction guidance has {len(items)} parts, RG-1 to RG-{len(items)}.")

    # ------------------------------------------------------------ the figures
    def disclosed_in(words: str) -> list[dict]:
        """The names on the list of senior officers and members that the words hold: in full, or by a first name or a
        surname standing as a word of its own."""
        tokens = set(re.findall(r"[A-Za-z']+", words))
        out = []
        for p in d().get("cs_disclosed_names", {}).values():
            if p["name"] in words or tokens & set(p["name"].split()):
                out.append({"name": p["name"], "role": p["role"], "kind": p["kind"],
                            "sentence": f"{p['name']}, {p['role']}, is on the list of senior officers and members whose "
                                        "names are disclosed."})
        return out

    def published_with(words: str) -> list[dict]:
        out = []
        for p in d().get("cs_published_documents", {}).values():
            if bare(words) and bare(words) in _plain(p["text"]):
                out.append({"published_id": p["id"], "title": p["title"], "where": p["where"],
                            "published_on": p["published_on"], "published_on_written_out": long_date(p["published_on"]),
                            "sentence": f"The words are in {p['id']}, {p['title']}, published on "
                                        f"{long_date(p['published_on'])} in {p['where']}."})
        return out

    @reg(app, "post", "/information-requests/{information_request_id}/redaction-figures", "work_out_redaction_figures",
         "Work out where each passage proposed for redaction stands, and the counts (reads only)",
         "Given the passages a reader proposes to redact on one information request (each with its record, its page, the "
         "exact words and the section of the exemption), and any it considered and proposes to leave, work out from the "
         "latest saved review and the pages: whether the record is held and in the review's scope, whether the page is "
         "held, whether the section is held and its exemption; whether the words are on that page letter for letter and "
         "where, as character positions in the page's text counted from 1 in the sentence and from 0 in start and end; "
         "every other place the same words stand in the records in scope and no passage proposed covers; each name on "
         "the list of senior officers and members whose names are disclosed that the words hold; each document the "
         "authority has published that holds the words; and for the passages proposed, the count of passages and of "
         "pages per exemption. Last, every id given that the system does not hold. It marks no passage, redacts nothing "
         "and saves nothing. A request the system does not hold answers 404 with the id written out.")
    def work_out_redaction_figures(body: RedactionFiguresQuestion, information_request_id: str = foi_p):
        req = foi_or_404(information_request_id)
        scope = review_scope(req)
        in_scope = scope["in_scope"] if scope else []
        held = d().get("cs_records_held", {})
        sections = d().get("cs_exemption_sections", {})
        texts = {did: [page_text(ps) for ps in pages_of(held[did])] for did in in_scope if did in held}
        asked = [(n, p, str(p.record_id).strip().upper(), _plain(p.section).upper()) for n, p in
                 enumerate(body.passages, start=1)]
        covered = {}  # (record, page) -> the spans the passages proposed cover
        for _, p, did, _ in asked:
            if p.proposed and did in texts and 1 <= p.page <= len(texts[did]):
                covered.setdefault((did, p.page), []).extend(positions(texts[did][p.page - 1], p.words))
        not_held, out, counts = [], [], {}
        for n, p, did, sid in asked:
            rec = held.get(did)
            if rec is None and did not in not_held:
                not_held.append(did)
            section = sections.get(sid)
            if section is None and sid not in not_held:
                not_held.append(sid)
            pages = [page_text(ps) for ps in pages_of(rec)] if rec else []
            page_held = 1 <= p.page <= len(pages)
            spans = positions(pages[p.page - 1], p.words) if page_held else []
            elsewhere = []
            for other, other_pages in texts.items():
                for k, text in enumerate(other_pages, start=1):
                    for start, end in positions(text, p.words):
                        if (other, k) == (did, p.page) and (start, end) in spans:
                            continue  # the passage itself
                        if any(a <= start and end <= b for a, b in covered.get((other, k), [])):
                            continue  # a place a passage proposed covers
                        elsewhere.append({"record_id": other, "page": k, "start": start, "end": end})
            names = disclosed_in(_plain(p.words))
            public = published_with(p.words)
            exemption = section["exemption"] if section else None
            if p.proposed and exemption:
                c = counts.setdefault(exemption, {"exemption": exemption, "sections": [], "passages": 0, "pages": set()})
                c["passages"] += 1
                c["pages"].add((did, p.page))
                if sid not in c["sections"]:
                    c["sections"].append(sid)
            said = [f"Passage {n}, {did} page {p.page}, {sid}: " + (
                f"on the page at {where_words(spans, p.page)}." if spans else
                ("the words are not on that page." if page_held else "the record has no such page." if rec else
                 "the case system holds no such record."))]
            if rec and did not in in_scope:
                said.append(f"{did} is not in the scope of the saved review.")
            if elsewhere:
                said.append("The same words stand unproposed at " + join(
                    [f"{e['record_id']} page {e['page']}, characters {e['start'] + 1} to {e['end']}" for e in elsewhere])
                    + ".")
            said += [x["sentence"] for x in names] + [x["sentence"] for x in public]
            out.append({"n": n, "record_id": did, "page": p.page, "words": _plain(p.words), "section": sid,
                        "exemption": exemption, "proposed": p.proposed, "record_held": rec is not None,
                        "in_scope": did in in_scope, "page_held": page_held, "section_held": section is not None,
                        "on_page": bool(spans), "positions": [{"start": a, "end": b} for a, b in spans],
                        "where": where_words(spans, p.page) if page_held else "-",
                        "elsewhere_unproposed": elsewhere, "names_disclosed": names, "already_public": public,
                        "sentence": " ".join(said)})
        by_exemption = [{"exemption": c["exemption"], "sections": c["sections"], "passages": c["passages"],
                         "pages": len(c["pages"]),
                         "sentence": f"{c['exemption']}: {c['passages']} passage{'' if c['passages'] == 1 else 's'} on "
                                     f"{len(c['pages'])} page{'' if len(c['pages']) == 1 else 's'}."}
                        for c in sorted(counts.values(), key=lambda c: int(c["exemption"][3:]))]
        review = None if scope is None else {
            "version": scope["version"], "drafted_by": scope["drafted_by"], "drafted_at": scope["drafted_at"],
            "drafted_at_written_out": long_time(scope["drafted_at"]) if scope["drafted_at"] else None,
            "in_scope": scope["in_scope"], "set_aside": scope["set_aside"]}
        return {"information_request_id": req["id"], "review": review, "passages": out, "by_exemption": by_exemption,
                "ids_not_held": not_held,
                "sentence": (f"{req['id']}: {len(out)} passage{'' if len(out) == 1 else 's'} measured"
                             + (f" against version {scope['version']} of the review." if scope else
                                "; no review is saved, so no record is in scope.")
                             + (f" Not held: {join(not_held)}." if not_held else ""))}

    # ------------------------------------------------------------ the drafts
    def drafts_of(fid: str) -> dict:
        return d().setdefault("cs_redaction_page_drafts", {}).setdefault(fid, {"information_request_id": fid})

    @reg(app, "get", "/information-requests/{information_request_id}/redaction-drafts", "list_redaction_drafts",
         "List the redaction proposals read page by page and saved on an information request",
         "Read every redaction proposal saved on one information request from the reading of its pages, oldest first, "
         "each with its version number, who wrote it and when, the version of the review it rests on, its rows "
         "(document, page, words, section, where, finding, mark), its proposal and its summary. A saved proposal is a "
         "working paper for the information officer, not a decision. With none saved the list is empty and a sentence "
         "says so. An id the system does not hold answers 404 with the id written out.")
    def list_redaction_drafts(information_request_id: str = foi_p):
        r = foi_or_404(information_request_id)
        items = d().get("cs_redaction_page_drafts", {}).get(r["id"], {}).get(FIELD, [])
        return listing(items, information_request_id=r["id"], sentence=(
            f"{len(items)} saved redaction proposal{'' if len(items) == 1 else 's'} on {r['id']}." if items else
            f"No redaction proposal is saved on {r['id']}."))

    @reg(app, "post", "/information-requests/{information_request_id}/redaction-drafts", "save_redaction_draft",
         "Save the passages proposed for redaction on an information request, page by page, for the information officer "
         "(draft)",
         "Save the redaction proposal of one information request, read from the pages of the records in scope of its "
         "latest saved review: one row for each line, each with the document, the page, the words copied exactly, the "
         "section of the exemption, where the words stand, the finding in plain words and a mark (" + "; ".join(MARKS)
         + "); then the proposal (" + "; ".join(PROPOSALS) + ") and an optional summary. This is a draft: stored with "
         "who wrote it, a time and a version number, earlier versions kept. It changes nothing else: no record is "
         "redacted, released or refused, the review stays as it was and the request stays open. Refused with 422, and "
         "nothing saved, when no review is saved on the request, a mark or the proposal is not one of the words above, "
         "no row is sent, a row names a record the system does not hold or one that is not in the scope of the saved "
         "review, a page the record does not have, words that are not on the page the row names, no words for a passage "
         "to redact, or a section the system does not hold. An id the system does not hold answers 404 and nothing is saved.")
    def save_redaction_draft(body: RedactionPageDraft, information_request_id: str = foi_p):
        r = foi_or_404(information_request_id)
        scope = review_scope(r)
        if scope is None:
            raise HTTPException(422, f"The redaction proposal is not saved: no review is saved on {r['id']}, and the "
                                     "review comes first. Nothing was saved.")
        held, sections = d().get("cs_records_held", {}), d().get("cs_exemption_sections", {})
        faults = []
        for n, row in enumerate(body.rows, start=1):
            doc, words, sid = _plain(row.document).upper(), bare(row.words), _plain(row.section).upper()
            if sid not in ("", "-") and sid not in sections:
                faults.append(f"row {n} names the section {sid}, which the system does not hold")
            if _plain(row.words) and not words:
                faults.append(f"the words of row {n} hold no letter and no figure")
            if row.mark == "to redact" and not words:
                faults.append(f"row {n} is marked to redact and gives no words")
            if doc in ("", "-"):
                if words:
                    faults.append(f"row {n} gives words and names no record")
                continue
            if not RECORD_ID.match(doc) or doc not in held:
                faults.append(f"row {n} names {doc}, which the system does not hold")
                continue
            if doc not in scope["in_scope"] and not (row.mark == "set aside by the review" and not words):
                faults.append(f"row {n} names {doc}, which is not in the scope of the review of {r['id']}")
                continue
            if words or row.page is not None:
                pages = pages_of(held[doc])
                if row.page is None or not 1 <= row.page <= len(pages):
                    faults.append(f"row {n} names page {row.page} of {doc}, which {doc} does not have")
                elif words and not positions(page_text(pages[row.page - 1]), words):
                    faults.append(f"the words of row {n} are not on page {row.page} of {doc}")
        if faults:
            raise HTTPException(422, "The redaction proposal is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(drafts_of(r["id"]), FIELD, {
            "information_request_id": r["id"], "review_version": scope["version"],
            "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal, "summary": body.summary},
            body.drafted_by)
        return {"applied": True, "kind": "draft", "information_request_id": r["id"], "draft": v,
                "message": (f"Redaction proposal version {v['version']} is saved on {r['id']} as a draft. The request, its "
                            "review and its records are unchanged, and nothing is redacted or released.")}
