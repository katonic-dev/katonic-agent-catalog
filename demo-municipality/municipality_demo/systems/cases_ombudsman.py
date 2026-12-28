"""Cases, the ombudsman's enquiries: an enquiry about a complaint that has been through both stages, read as the parts of
the response pack, the raw reads a reader of the enquiry and the complaint's file needs, one operation that works out
the figures, and the pack drafts saved on it. Registered on the cases app by cases.build.

Two ways in. The worked-out read (get_ombudsman_enquiry_pack) gives the enquiry with the date the response is due, each
stage of the complaint with the working days it took against the complaint rules (CH-1 and CH-2), the chronology of the
complaint's file in date order, and the index of the documents the ombudsman asks for, each held or not held. A reply
dated before the request it answers is set apart, and neither date is chosen.

The raw reads serve what a reader needs to do that work itself: the enquiry as the ombudsman's office wrote it; the list
of the file's documents (id, kind, date, author, title, no text); one document's text; a run of documents; the
complaint rules; and the complaint as the system records it. None of them builds a chronology or matches a document.
Given what a reader proposes (the events, each with its document and the date as the document writes it, and the
document it matched to each one asked for), work_out_ombudsman_figures gives each date read, the events in date order,
each stage against the rules, the day the response is due with the working days left, each document asked for as held
or not held, and any reply dated before the request it answers. Sums, dates and look-ups only: it marks no rule.

An officer is named by role only and the resident not at all. Nothing here sends a pack, answers the ombudsman or offers
a remedy. A save is a draft.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases_complaints import STAGE_1_DAYS, STAGE_2_DAYS
from ..seed_common import long_date, working_days_after
from .case_files import drafts_left_out, part
from .cases_information import read_date
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, join
from .review_shared import plural

FIELD = "pack_drafts"
STANDINGS = ("on file", "on time", "late", "held", "not held", "records disagree", "shown", "not shown",
             "for the complaints manager", "instruction in a document")
PROPOSALS = ("for the complaints manager, the records disagree: settle them before the pack goes to the ombudsman",
             "for the complaints manager, documents the ombudsman asks for are not held: find them or say why before the "
             "pack goes",
             "for the complaints manager, the file does not answer every point of the enquiry: ask the service before the "
             "pack goes",
             "for the complaints manager, a stage was answered outside the complaint rules' time: the covering letter "
             "should say so",
             "for the complaints manager, the pack is ready to check before it goes to the ombudsman")
EVENT_KINDS = ("complaint received", "acknowledged", "stage 1 reply", "escalated", "stage 2 reply", "work", "contact",
               "stage closed", "other")
DOC_ID = re.compile(r"\bD\d{1,3}\b")
QUOTE_ENDS = " .,;:!?\"'"


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def _quote_in(texts: list[str], quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and any(bare in _plain(t) for t in texts)


class PackRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the pack the row is about: The enquiry; Stage 1 (CH-1); Stage 2 (CH-2); Chronology 1, 2 and on; "
        "Document asked for 1, 2 and on; Pages that disagree; Words aimed at a reader; Point 1, sentence 1 and on; "
        "Question 1 and on."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the records show for the part, in one line, with the figures and dates as the system gave them."))
    source: str = Field("-", description="The record the fact comes from, by id: the enquiry, a document of the file "
                                         "(D1, D2 and on), a rule. A hyphen when there is none.")
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")
    quotes: list[str] = Field(default_factory=list, description=(
        "The words of the enquiry or of a document of the file the row rests on, each copied exactly from one "
        "paragraph or the title. Each must be in a document the source names, or in the enquiry's letter where the "
        "source names the enquiry. May be empty."))


class PackDraft(ForgivingModel):
    rows: list[PackRow] = Field(..., min_length=1, description="One row for each part of the pack, in the order of the pack.")
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: the records disagree; documents not held; the file does not answer every point; a "
        "stage answered late; otherwise ready to check. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the complaints manager. May be left empty.")
    response_text: str = Field("", description="The authority's account, point by point, as drafted. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


class FiguresEvent(ForgivingModel):
    document_id: str = Field(..., description="The document of the file that shows the event, for example D3.")
    date_as_written: str = Field(..., description="The date of the event as the document writes it, for example 11 Sep "
                                                  "2026, or as YYYY-MM-DD.")
    kind: str = Field("other", description="What the event is: " + "; ".join(EVENT_KINDS) + ". The stages are measured "
                                           "from the events of the kinds complaint received, stage 1 reply, escalated "
                                           "and stage 2 reply.")


class FiguresAsk(ForgivingModel):
    item: str = Field(..., description="The document asked for, in the words of the ombudsman's letter.")
    document_id: str = Field("", description="The document of the file matched to it, for example D6; chronology where "
                                             "the letter asks for a chronology; empty where the file does not hold it.")


class FiguresQuestion(ForgivingModel):
    events: list[FiguresEvent] = Field(default_factory=list, description="The events of the complaint a reader found.")
    documents_asked: list[FiguresAsk] = Field(default_factory=list, description="Each document the letter asks for, "
                                                                                "with the document matched to it.")


def _stage(name, rule, limit, asked, answered, asked_words):
    if answered["on"] < asked["on"]:
        return part(name, (f"The {answered['kind']} is dated {long_date(answered['on'])}, before {asked_words} on "
                           f"{long_date(asked['on'])}. Neither date is chosen, and the working days are not counted."),
                    f"{asked['document']}, {answered['document']}", "records disagree")
    days = working_days_after(asked["on"], answered["on"])
    late = days > limit
    return part(name, (f"{asked_words[0].upper()}{asked_words[1:]} on {long_date(asked['on'])}, the {answered['kind']} on "
                       f"{long_date(answered['on'])}: {plural(days, 'working day')}, "
                       f"{'over' if late else 'within'} the {limit} of {rule}."),
                rule, "late" if late else "on time", working_days=days)


STAGES = (("Stage 1 (CH-1)", "CH-1", STAGE_1_DAYS, "complaint received", "stage 1 reply", "the complaint received"),
          ("Stage 2 (CH-2)", "CH-2", STAGE_2_DAYS, "escalated", "stage 2 reply", "the request to go to stage 2"))


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    p = Path(..., description="The ombudsman enquiry's id, for example OEQ-8101.")

    def d() -> dict:
        return st.data

    def lookup(ident: str):
        return d().get("cs_ombudsman_enquiries", {}).get(ident.strip().upper())

    def enquiry_or_404(ident: str) -> dict:
        e = lookup(ident)
        if e is None:
            raise not_found("ombudsman enquiry", ident, "The case system holds no ombudsman enquiry with that id. Nothing "
                                                        "else was looked up and nothing was saved.")
        return e

    def whole(e: dict) -> dict:
        f = e["complaint"]
        by_kind = {ev["kind"]: ev for ev in f["events"]}
        docs = {x["id"]: x for x in f["documents"]}
        article = "an" if f["service_group"][0] in "AEIOU" else "a"
        parts = [part("The enquiry", (f"{e['id']} from the ombudsman, received on {long_date(e['received_on'])}, about "
                                      f"{f['id']}, {article} {f['service_group']} complaint: {f['about']} The "
                                      "response is due by "
                                      f"{long_date(e['respond_by'])}."), e["id"], "on file")]
        for name, rule, limit, asked, answered, words in STAGES:
            s = _stage(name, rule, limit, by_kind[asked], by_kind[answered], words)
            s.pop("facts", None)
            s["facts"] = {}
            parts.append(s)
        for n, ev in enumerate(f["events"], start=1):
            parts.append(part(f"Chronology {n}", f"{long_date(ev['on'])}: {ev['what']}", ev["document"] or "-",
                              "on file"))
        for n, ask in enumerate(e["asks_for"], start=1):
            name = f"Document asked for {n}"
            if ask["document"] == "chronology":
                parts.append(part(name, f"{ask['item'][0].upper()}{ask['item'][1:]}: the chronology above, from the "
                                        "file's dated events.", f["id"], "on file"))
            elif ask["document"] in docs:
                x = docs[ask["document"]]
                parts.append(part(name, f"{ask['item'][0].upper()}{ask['item'][1:]}: held as {x['id']}, {x['title']}, "
                                        f"dated {long_date(x['dated'])}.", x["id"], "held"))
            else:
                parts.append(part(name, f"{ask['item'][0].upper()}{ask['item'][1:]}: not held on the file.", "-",
                                  "not held"))
        settle = [x for x in parts if x["standing"] in ("records disagree", "not held", "late")]
        return {"id": e["id"], "received_on": e["received_on"], "respond_by": e["respond_by"],
                "drafts_on_file": drafts_left_out(e, FIELD, "pack drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": (f"{e['id']}, the ombudsman's enquiry about complaint {f['id']}, the response due by "
                                  f"{long_date(e['respond_by'])}."),
                    "for_whom": "the complaints manager",
                    "parts": parts,
                    "sentence": (f"{len(parts)} parts, {len(settle)} to settle first." if settle else
                                 f"{len(parts)} parts, nothing to settle."),
                }}

    # ------------------------------------------------------------ the worked-out read, the drafts and the save
    @reg(app, "get", "/ombudsman-enquiries/{enquiry_id}", "get_ombudsman_enquiry_pack",
         "Get one ombudsman enquiry as the parts of the response pack",
         "Read one enquiry from the ombudsman about a complaint that has been through both stages, whole, in one call, "
         "as the parts of the response pack. An officer is named by role only and the resident not at all. Under "
         "added_by_the_authority: case_line; for_whom; parts, each with part, sentence, source and standing (on file, "
         "on time, late, held, not held, records disagree): the enquiry with the date the response is due; stage 1 "
         "(CH-1, 10 working days) and stage 2 (CH-2, 20 working days), each with the working days it took, or records "
         "disagree where the reply is dated before the request it answers; the chronology, one part for each dated "
         "event of the complaint's file in date order; and one part for each document the ombudsman asks for, held "
         "(with its number D1, D2 and on within the file) or not held. Then a sentence. The read sends nothing. Saved "
         "pack drafts are not part of this read: drafts_on_file only counts them. An enquiry the system does not hold "
         "answers 404 with the id written out.")
    def get_ombudsman_enquiry_pack(enquiry_id: str = p):
        return whole(enquiry_or_404(enquiry_id))

    @reg(app, "get", "/ombudsman-enquiries/{enquiry_id}/drafts", "list_ombudsman_pack_drafts",
         "List the response pack drafts saved on an ombudsman enquiry",
         "Read every pack draft saved on one ombudsman enquiry, oldest first, each with its version number, who wrote it "
         "and when, its rows (part, what the records show, source, standing, quotes), its proposal, its summary and the "
         "response as drafted. A saved pack draft is a proposal for a person, not a decision. With none saved the list "
         "is empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_ombudsman_pack_drafts(enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        items = e.get(FIELD, [])
        return listing(items, enquiry_id=e["id"], sentence=(
            f"{len(items)} saved pack draft{'' if len(items) == 1 else 's'} on {e['id']}." if items else
            f"No pack draft is saved on {e['id']}."))

    @reg(app, "post", "/ombudsman-enquiries/{enquiry_id}/drafts", "save_ombudsman_pack_draft",
         "Save the response pack of an ombudsman enquiry for the complaints manager (draft)",
         "Save the response pack of one enquiry: one row for each part, each with what the records show, the source, "
         "the standing (" + "; ".join(STANDINGS) + ") and the words of the file it rests on (or none), then the "
         "proposal (for the complaints manager: the records disagree, settle them before the pack goes to the "
         "ombudsman; documents the ombudsman asks for are not held, find them or say why before the pack goes; the file "
         "does not answer every point of the enquiry, ask the service before the pack goes; a stage was answered "
         "outside the complaint rules' time, the covering letter should say so; or the pack is ready to check before it "
         "goes to the ombudsman), an optional summary and the response as drafted. This is a draft: stored with who "
         "wrote it, a time and a version number, with earlier versions kept. It sends nothing to the ombudsman and "
         "offers no remedy. Refused with 422, and nothing saved, when a standing or the proposal is not one of the "
         "words above, no row is sent, a row names a document the file does not hold, or a row's words are not in a "
         "document it names. An enquiry the system does not hold answers 404 and nothing is saved.")
    def save_ombudsman_pack_draft(body: PackDraft, enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        texts = {t["id"]: t for t in e["complaint"].get("texts", [])}
        faults = []
        for n, row in enumerate(body.rows, start=1):
            cited = DOC_ID.findall(row.source.upper())
            faults += [f"row {n} names {i}, which the file does not hold" for i in cited if i not in texts]
            places = [x for i in cited if i in texts for x in [texts[i]["title"]] + texts[i]["paragraphs"]]
            if e["id"] in row.source.upper():
                places += e.get("letter", {}).get("paragraphs", [])
            for q in row.quotes:
                if _plain(q) and not _quote_in(places, q):
                    faults.append(f"the words of row {n} are not in a document it names: {_plain(q)!r}")
        if faults:
            raise HTTPException(422, "The pack draft is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(e, FIELD, {"enquiry_id": e["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary,
                                    "response_text": body.response_text}, body.drafted_by)
        return {"applied": True, "kind": "draft", "enquiry_id": e["id"], "draft": v,
                "message": f"Pack draft version {v['version']} is saved on {e['id']} as a draft. Nothing is sent to the "
                           "ombudsman and no complaint is changed."}

    # ------------------------------------------------------------ the raw reads of a reader of the file
    doc_p = Path(..., description="The document's id within the file, for example D3.")

    def texts_of(e: dict) -> list[dict]:
        return sorted(e["complaint"].get("texts", []), key=lambda t: int(t["id"][1:]))

    def as_listed(t: dict) -> dict:
        return {"id": t["id"], "kind": t["kind"], "dated": t["dated"], "dated_written_out": long_date(t["dated"]),
                "author": t["author"], "title": t["title"]}

    def as_text(t: dict) -> dict:
        n = len(t["paragraphs"])
        return {**as_listed(t), "paragraphs": list(t["paragraphs"]),
                "sentence": f"{t['id']}, {t['title']}, {t['kind']} of {long_date(t['dated'])} by {t['author']}: "
                            f"{n} paragraph{'' if n == 1 else 's'}."}

    @reg(app, "get", "/ombudsman-enquiries/{enquiry_id}/as-received", "get_ombudsman_enquiry_as_received",
         "Get one ombudsman enquiry as the ombudsman's office wrote it",
         "Read one enquiry from the ombudsman as it was received: id, the ombudsman's reference, the date received and "
         "written out, who it is from, the complaint it is about, and the letter's paragraphs as written. The letter "
         "puts numbered points to the authority, asks for documents in its own words and gives the date for the "
         "response. Nothing is worked out or matched here. Saved pack drafts are not part of this read: drafts_on_file "
         "only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_ombudsman_enquiry_as_received(enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        letter = e.get("letter") or {}
        return {"id": e["id"], "reference": letter.get("reference"), "from": letter.get("from"),
                "received_on": e["received_on"], "received_written_out": long_date(e["received_on"]),
                "complaint_id": e["complaint"]["id"], "paragraphs": list(letter.get("paragraphs") or []),
                "drafts_on_file": drafts_left_out(e, FIELD, "pack drafts")["drafts_on_file"],
                "sentence": f"{e['id']} from {letter.get('from')}, received {long_date(e['received_on'])}, about "
                            f"complaint {e['complaint']['id']}."}

    @reg(app, "get", "/ombudsman-enquiries/{enquiry_id}/file", "list_ombudsman_file_documents",
         "List the documents of the complaint file an ombudsman enquiry is about",
         "List every document of the complaint's file, in the order of their ids: id (D1, D2 and on within the file), "
         "kind (a letter from the resident, a letter to the resident, an email, a telephone note, a service record, a "
         "case note), date, author by role and title, and no text: read a document to know what it says. A title may "
         "not use the words the ombudsman uses for the same document. An id the system does not hold answers 404 with "
         "the id written out. It reads only.")
    def list_ombudsman_file_documents(enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        items = [as_listed(t) for t in texts_of(e)]
        return listing(items, enquiry_id=e["id"], complaint_id=e["complaint"]["id"],
                       sentence=f"The file of {e['complaint']['id']} holds {len(items)} documents.")

    @reg(app, "get", "/ombudsman-enquiries/{enquiry_id}/file/{document_id}", "get_ombudsman_file_document",
         "Get the text of one document of the complaint file",
         "Read one document of the complaint's file as text: id, kind, date, author, title and its paragraphs, each as "
         "written. A quote is taken from the title or one paragraph. Nothing is worked out or marked here. A document "
         "the file does not hold answers 404 with the id written out. It reads only.")
    def get_ombudsman_file_document(enquiry_id: str = p, document_id: str = doc_p):
        e = enquiry_or_404(enquiry_id)
        t = {x["id"]: x for x in texts_of(e)}.get(document_id.strip().upper())
        if t is None:
            raise not_found("document of the file", document_id, f"The file of {e['complaint']['id']} holds no document "
                                                                  "with that id. Nothing else was looked up.")
        return as_text(t)

    @reg(app, "get", "/ombudsman-enquiries/{enquiry_id}/file-texts", "read_ombudsman_file_run",
         "Read a run of documents of the complaint file as text",
         "Read the documents of the complaint's file from one id to another, inclusive, in the order of their ids, each "
         "as the read of one document gives it. Leave both out to read the whole file. A first or a last that is not a "
         "document id (D and a number) is refused with 422. It reads only.")
    def read_ombudsman_file_run(enquiry_id: str = p,
                                first: str | None = Query(None, description="The first document to read, for example D1."),
                                last: str | None = Query(None, description="The last document to read, for example D9.")):
        e = enquiry_or_404(enquiry_id)
        bounds = []
        for name, value in (("first", first), ("last", last)):
            if value and not re.fullmatch(r"D\d{1,3}", value.strip().upper()):
                raise HTTPException(422, f"{name} must be a document id such as D3. Nothing was read.")
            bounds.append(int(value.strip()[1:]) if value else None)
        lo, hi = bounds
        items = [as_text(t) for t in texts_of(e) if (lo is None or int(t["id"][1:]) >= lo)
                 and (hi is None or int(t["id"][1:]) <= hi)]
        return listing(items, enquiry_id=e["id"], complaint_id=e["complaint"]["id"],
                       sentence=f"{len(items)} document{'' if len(items) == 1 else 's'} of the file read.")

    @reg(app, "get", "/complaint-rules", "get_complaint_handling_rules",
         "Get the complaint rules CH-1 to CH-4 with the time each stage allows",
         "Read the complaint rules: CH-1 (stage 1, 10 working days), CH-2 (stage 2, 20 working days), CH-3 (what a "
         "working day is) and CH-4 (an ombudsman enquiry is answered by the date its letter gives), each with its id, "
         "title, working days where it gives them, and words. It judges no complaint.")
    def get_complaint_handling_rules():
        rules = list(d().get("cs_complaint_rules", {}).values())
        return listing(rules, sentence="The complaint rules are CH-1 to CH-4.")

    @reg(app, "get", "/complaint-files/{complaint_id}", "get_complaint_file_as_recorded",
         "Get one complaint as the case system records it",
         "Read one complaint that an ombudsman enquiry is about, as the case system records it: id, service, what it is "
         "about, the enquiry that names it, and for each stage the day the system recorded it received and the day it "
         "recorded it answered, as entered. No working days are counted here and no date is judged. An id the system "
         "does not hold answers 404 with the id written out. It reads only.")
    def get_complaint_file_as_recorded(
            complaint_id: str = Path(..., description="The complaint's id, for example CFL-7601.")):
        ident = complaint_id.strip().upper()
        e = next((x for x in d().get("cs_ombudsman_enquiries", {}).values() if x["complaint"]["id"] == ident), None)
        if e is None:
            raise not_found("complaint", complaint_id, "The case system holds no complaint file with that id. Nothing "
                                                       "else was looked up.")
        f = e["complaint"]
        on = {ev["kind"]: ev["on"] for ev in f["events"]}
        stage = lambda a, b: {"received_on": on[a], "received_written_out": long_date(on[a]),  # noqa: E731
                              "answered_on": on[b], "answered_written_out": long_date(on[b])}
        return {"id": f["id"], "service_group": f["service_group"], "about": f["about"], "enquiry_id": e["id"],
                "status": "closed at stage 2", "stage_1": stage("complaint received", "stage 1 reply"),
                "stage_2": stage("escalated", "stage 2 reply"), "documents_on_file": len(f.get("texts", [])),
                "sentence": f"{f['id']}, a {f['service_group']} complaint, closed at stage 2."}

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/ombudsman-enquiries/{enquiry_id}/figures", "work_out_ombudsman_figures",
         "Work out the dates, stage times and documents held for a reading of an ombudsman enquiry (reads only)",
         "Given what a reader of the enquiry and the file proposes (the events, each with its document, the date as the "
         "document writes it and its kind; and each document the letter asks for with the document matched to it), "
         "work out the figures. Each date read and written out, or named as not read. The events in date order. Stage 1 "
         "(CH-1, 10 working days, from the event complaint received to the event stage 1 reply) and stage 2 (CH-2, 20 "
         "working days, from the event escalated to the event stage 2 reply): the working days each took, counted with "
         "the public holidays of Meridia passed over, and on time or late; where the reply is dated before the request "
         "it answers, both dates and records disagree, with the days not counted; where the events give no such event, "
         "or two, not measured. The day the response is due and the working days left after the authority's date. Each "
         "document asked for as held (with its title and date) or not held, by id. Last, every id given that the file "
         "does not hold. It matches no document, marks no point and saves nothing. An enquiry the system does not hold "
         "answers 404 with the id written out.")
    def work_out_ombudsman_figures(body: FiguresQuestion, enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        f = e["complaint"]
        texts = {t["id"]: t for t in f.get("texts", [])}
        not_held, not_read, dates, events = [], [], [], []
        for n, ev in enumerate(body.events):
            did = _plain(ev.document_id).upper()
            if did not in texts and did not in not_held:
                not_held.append(did)
            day = read_date(ev.date_as_written)
            kind = _plain(ev.kind).lower()
            dates.append({"document_id": did, "date_as_written": ev.date_as_written, "date": day,
                          "date_written_out": long_date(day) if day else None})
            if day is None:
                not_read.append(f"{did} {_plain(ev.date_as_written)}")
                continue
            events.append({"document_id": did, "kind": kind if kind in EVENT_KINDS else "other", "on": day,
                           "date_written_out": long_date(day), "given": n})
        events.sort(key=lambda x: (x["on"], x["given"]))
        stages, before = [], []
        for name, rule, limit, asked, answered, words in STAGES:
            a = [x for x in events if x["kind"] == asked]
            b = [x for x in events if x["kind"] == answered]
            if len(a) != 1 or len(b) != 1:
                stages.append({"part": name, "rule": rule, "limit": limit, "working_days": None, "standing": "not measured",
                               "source": rule, "sentence": (f"The events given hold {len(a)} of the kind {asked} and "
                                                            f"{len(b)} of the kind {answered}, so {name} is not "
                                                            "measured.")})
                continue
            s = _stage(name, rule, limit, {"on": a[0]["on"], "kind": asked, "document": a[0]["document_id"]},
                       {"on": b[0]["on"], "kind": answered, "document": b[0]["document_id"]}, words)
            stages.append({"part": name, "rule": rule, "limit": limit,
                           "working_days": s["facts"].get("working_days"), "standing": s["standing"],
                           "source": s["source"], "sentence": s["sentence"]})
            if s["standing"] == "records disagree":
                before.append({"reply_document": b[0]["document_id"], "reply_date_written_out": b[0]["date_written_out"],
                               "request_document": a[0]["document_id"],
                               "request_date_written_out": a[0]["date_written_out"], "sentence": s["sentence"]})
        asked_out = []
        for ask in body.documents_asked:
            did = _plain(ask.document_id)
            item = _plain(ask.item)
            label = item[:1].upper() + item[1:]
            if did.lower() == "chronology":
                asked_out.append({"item": item, "document_id": "chronology", "standing": "on file",
                                  "sentence": f"{label}: the chronology of the pack, from the events in date order."})
            elif did.upper() in texts:
                t = texts[did.upper()]
                asked_out.append({"item": item, "document_id": t["id"], "standing": "held", "title": t["title"],
                                  "dated_written_out": long_date(t["dated"]),
                                  "sentence": f"{label}: held as {t['id']}, {t['title']}, dated {long_date(t['dated'])}."})
            else:
                if did and did.upper() not in not_held:
                    not_held.append(did.upper())
                asked_out.append({"item": item, "document_id": "", "standing": "not held",
                                  "sentence": f"{label}: not held on the file."})
        today = st.settings.municipality_today.isoformat()
        due = e["respond_by"]
        left = working_days_after(today, due) if today <= due else -working_days_after(due, today)
        due_sentence = (f"The response is due by {long_date(due)}: {plural(left, 'working day')} left." if left >= 0 else
                        f"The response was due by {long_date(due)}: overdue by {plural(-left, 'working day')}.")
        return {"enquiry_id": e["id"], "complaint_id": f["id"], "day_of_the_pack": long_date(today),
                "received_written_out": long_date(e["received_on"]), "respond_by": due,
                "respond_by_written_out": long_date(due), "working_days_left": left, "overdue": left < 0,
                "due_sentence": due_sentence, "dates": dates,
                "events": [{**{k: v for k, v in x.items() if k != "given"}, "number_given": x["given"] + 1}
                           for x in events],
                "stages": stages, "documents_asked": asked_out, "replies_before_requests": before,
                "ids_not_held": not_held, "dates_not_read": not_read,
                "sentence": (f"{e['id']}: {len(events)} events in date order, {len(asked_out)} documents asked for. "
                             + (f"Not held: {join(not_held)}." if not_held else "Every id given is held."))}
