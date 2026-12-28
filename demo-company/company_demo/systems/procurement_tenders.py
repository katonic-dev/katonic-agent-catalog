"""Procurement, part 5: Tender Clarification Log (TC-1 to TC-6).

A tender (TND-) with its documents sentence by sentence and the bidders' questions (TCQ-), each question measured for
time and for the bidder, and the log saved as a draft for the category manager. Which sentence answers a question is
read from the bidder's words, not worked out here. Nothing here answers a bidder or sends anything.

register(app, ctx) adds the operations to the procurement app.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_registry import cost_centre_of, named, vendor_of
from .procurement_checks_shared import (AUTHOR, NOTE, SUMMARY, cents, helpers, mark_validator, proposal_validator, qty,
                                        result, sentences_of, vendor_name)
from .procurement_contracts import read_review_month, review_line
from .procurement_shared import (Author, NeededText,
                                 amt, c, days_between, dec, flat, found, join, long_date, long_time, looked_for, measure,
                                 money, money_c, plural, received_only, standings_sentence, two, upper)
from .procurement_suppliers import month_words

# ------------------------------------------------------------------ words of the area file
TCL_MARK = Literal["answered", "not in the documents", "late", "control point", "cannot tell"]
TCL_CANNOT = "for the category manager, the record cannot tell"
TCL_CONTROL = "for the category manager, a control point first"
TCL_NOT_IN = "for the category manager, questions the documents do not answer"
TCL_LATE = "for the category manager, a late question to decide on"
TCL_ALL = "for the category manager, every answer drawn from the tender documents"
TCL_PROPOSAL = Literal["for the category manager, the record cannot tell", "for the category manager, a control point first",
                       "for the category manager, questions the documents do not answer",
                       "for the category manager, a late question to decide on",
                       "for the category manager, every answer drawn from the tender documents"]
TCL_ORDER = [(("cannot tell",), TCL_CANNOT), (("control point",), TCL_CONTROL), (("not in the documents",), TCL_NOT_IN),
             (("late",), TCL_LATE)]


# ------------------------------------------------------------------ request body
class LogRow(ForgivingModel):
    question: NeededText = Field(..., min_length=1, description="The question's id and the bidder's words. Never a hyphen.")
    group: str = Field("-", description="The section of the documents that answers it, by its id and title.")
    drafted_answer: NeededText = Field(..., min_length=1, description=(
        "The whole sentence of the tender documents that answers it, with the section's id; or the system's sentence."))
    mark: TCL_MARK = Field(..., description="One of: answered, not in the documents, late, control point, cannot tell.")
    check_mark = mark_validator(TCL_MARK.__args__)


class ClarificationLog(ForgivingModel):
    rows: list[LogRow] = Field(..., min_length=1, description="One row per question, grouped by section (TC-6).")
    proposal: TCL_PROPOSAL = Field(..., description=(
        "The first that applies: for the category manager, the record cannot tell; a control point first; questions the "
        "documents do not answer; a late question to decide on; every answer drawn from the tender documents."))
    summary: str = SUMMARY
    drafted_by: Author = AUTHOR
    check_proposal = proposal_validator(TCL_PROPOSAL.__args__)



# ------------------------------------------------------------------ the rules worked out
def clarification_measures(d: dict, tender: dict, questions: list) -> dict:
    deadline = tender["clarification_deadline"]
    rows = []
    for q in questions:
        who = f"{vendor_name(d, q['vendor_id'])} ({q['vendor_id']})"
        if q["vendor_id"] not in tender["bidders_invited"]:
            rows.append(measure(q["id"], "TC-2", "control point",
                                f"{q['id']} was received from {who}, which is not among the bidders invited to "
                                f"{tender['id']}; it is not answered (TC-2). The row names the records and no motive.",
                                "the question and the tender", vendor_id=q["vendor_id"]))
        elif not q.get("received_at"):
            rows.append(measure(q["id"], "TC-5", "cannot tell",
                                f"{q['id']} was received {q.get('how_received') or 'with no time recorded'}; whether it came "
                                f"by the clarification deadline of {long_time(deadline)} cannot be told (TC-5).",
                                "the question", vendor_id=q["vendor_id"]))
        elif q["received_at"] > deadline:
            rows.append(measure(q["id"], "TC-1", "late",
                                f"{q['id']} was received on {long_time(q['received_at'])}, after the clarification deadline "
                                f"of {long_time(deadline)}; it is listed and not answered, and the category manager decides "
                                "whether to answer it (TC-1).", "the question", vendor_id=q["vendor_id"]))
        else:
            exact = q["received_at"] == deadline
            rows.append(measure(q["id"], "TC-1, TC-3", "to answer",
                                f"{q['id']} was received on {long_time(q['received_at'])}, "
                                + ("exactly at the clarification deadline, in time" if exact else
                                   f"by the clarification deadline of {long_time(deadline)}")
                                + "; it is answered from the tender documents (TC-1, TC-3).", "the question",
                                vendor_id=q["vendor_id"]))
    return {"rows": rows, "standings_sentence": standings_sentence(rows) if rows else "",
            "questions_to_answer": [r["item"] for r in rows if r["standing"] == "to answer"]}



# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d, today, held, closed, versions = helpers(st)

    # ---------------------------------------------------------------- agent 2
    tnd_p = Path(..., description="The tender's id, for example TND-9101.")
    TND_DRAFTS = {"log_drafts": "clarification_logs"}

    @reg(app, "get", "/tender-clarifications/{tender_id}", "get_tender_clarifications",
         "Get a tender's documents and the bidders' questions, with every clarification rule the system can work out",
         "Read one tender whole, in one call: the tender (TND-) with its category, category manager, the clarification "
         "deadline, the closing time and the bidders invited; its documents, section by section, each with its id "
         "(TDS-), title, text and the text split into its sentences; and every question bidders sent (TCQ-), in the "
         "bidder's words, with who sent it and when. Then under added_by_the_company: rule_measures, one row per question "
         "in the order of their ids, each with a standing (to answer, late, control point, cannot tell) and a sentence "
         "(TC-1: a question received exactly at the deadline is in time, after it is late; TC-2: a question from a "
         "supplier not invited is a control point; TC-5: no time of receipt recorded cannot be told), "
         "questions_to_answer, and the order the proposals are taken in. Which sentence of the documents answers a "
         "question is not worked out here: it is read from the bidder's words. A tender not held answers 404 with the id "
         "written out. It answers no bidder and sends nothing.")
    def get_tender_clarifications(tender_id: str = tnd_p):
        tnd = held("pc_tenders", "tender", tender_id)
        qs = sorted((q for q in d().get("pc_tender_questions", {}).values() if q["tender_id"] == tnd["id"]),
                    key=lambda q: q["id"])
        r = clarification_measures(d(), tnd, qs)
        return {**received_only({k: v for k, v in tnd.items() if k != "documents"}, TND_DRAFTS),
                "category_manager_name": named(d(), tnd["category_manager_id"]),
                "deadline_written_out": long_time(tnd["clarification_deadline"]),
                "bidders_invited_named": [f"{vendor_name(d(), v)} ({v})" for v in tnd["bidders_invited"]],
                "documents": [{**s, "sentences": sentences_of(s["text"])} for s in tnd["documents"]],
                "questions": [{**q, "supplier_name": vendor_name(d(), q["vendor_id"]),
                               "invited": q["vendor_id"] in tnd["bidders_invited"]} for q in qs],
                "added_by_the_company": {
                    "rule_measures": r["rows"], "standings_sentence": r["standings_sentence"],
                    "questions_to_answer": r["questions_to_answer"],
                    "proposal_order": [TCL_CANNOT, TCL_CONTROL, TCL_NOT_IN, TCL_LATE, TCL_ALL],
                    "note": NOTE + " Which sentence of the documents answers a question is read from the bidder's words "
                                   "and is not worked out here. It answers no bidder. The category manager decides."}}

    @reg(app, "get", "/tender-clarifications/{tender_id}/logs", "list_tender_clarification_logs",
         "List the clarification logs saved on a tender",
         "Read every clarification log saved on one tender, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved log is sent to no bidder. With none saved the list is empty "
         "and a sentence says so. A tender not held answers 404. It reads only.")
    def list_tender_clarification_logs(tender_id: str = tnd_p):
        tnd = held("pc_tenders", "tender", tender_id)
        return {"count": len(tnd["log_drafts"]), "items": tnd["log_drafts"], "id": tnd["id"],
                "sentence": (f"{plural(len(tnd['log_drafts']), 'clarification log')} saved on {tnd['id']}."
                             if tnd["log_drafts"] else f"No clarification log is saved on {tnd['id']}.")}

    @reg(app, "post", "/tender-clarifications/{tender_id}/logs", "save_tender_clarification_log",
         "Save a tender clarification log for the category manager (draft)",
         "Save the clarification log of one tender: one row per question, grouped by the section that answers it in the "
         "order of the sections, then the questions the documents do not answer, then the late, the control points and "
         "those that cannot be told, each with the question, the group, the drafted answer (the whole sentence of the "
         "documents with its section's id, or the system's sentence) and a mark (answered, not in the documents, late, "
         "control point, cannot tell), then the proposal (for the category manager, the record cannot tell; a control "
         "point first; questions the documents do not answer; a late question to decide on; every answer drawn from the "
         "tender documents) and an optional summary. This is a draft, kept on the tender with who wrote it, a time and a "
         "version number, earlier versions kept. It is sent to no bidder. Refused with 422, and nothing saved, when a mark "
         "or the proposal is not one of the words above, no row is sent, or a "
         "text a row needs is blank; 404 for a tender not held.")
    def save_tender_clarification_log(body: ClarificationLog, tender_id: str = tnd_p):
        tnd = held("pc_tenders", "tender", tender_id)
        ver = st.add_draft(tnd, "log_drafts", {"tender_id": tnd["id"], "rows": [x.model_dump() for x in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "tender_id": tnd["id"], "draft": ver,
                "message": f"Clarification log version {ver['version']} is saved on {tnd['id']}. No bidder was answered and "
                           "nothing was sent."}
