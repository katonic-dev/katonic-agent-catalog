"""Revenue, part 3: coding queries with the documents and codes of each encounter, the simulated HX- code table and the
coding rules CO-1 to CO-6 (Coding Query Review), registered on the revenue app.

For a coding query the system reads the encounter's documents with their state, version and authenticator, the codes on
the encounter with the document each was entered from, and the answers with their origin. It works out the code table's
documentation requirement for each code (or the system's sentence that the table gives none), whether the document the
query was raised on was amended after the query was raised, the answer of record, where the answer of record and a final
document differ, and for an open query the working days since it was raised and whether it is overdue. It suggests no
code and replaces no answer.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date, working_days_after
from ..seed_registry import name_of
from ..seed_revenue import AUTOMATIC, CLINICIAN, OVERDUE_AFTER_WORKING_DAYS
from .flow_shared import clean_proposal, join, plural, received_only, words
from .revenue_shared import holidays_between, measure, patient_brief, said, standings_sentence

DRAFTS = {"review_drafts": "coding_query_reviews"}
MARK = Literal["open", "overdue", "not overdue", "answered", "overtaken", "final", "preliminary", "amended", "recorded",
               "disagree", "rules silent"]
OPEN, ANSWERED, OVERTAKEN = ("for the coding manager, the query is still open", "for the coding manager, answered by the clinician",
                             "for the coding manager, overtaken by an amended document")
DISAGREE, SILENT = "for the coding manager, the records disagree", "for the coding manager, the rules are silent"
PROPOSAL = Literal["for the coding manager, the query is still open", "for the coding manager, answered by the clinician",
                   "for the coding manager, overtaken by an amended document", "for the coding manager, the records disagree",
                   "for the coding manager, the rules are silent"]
NO_REQUIREMENT = "the code table gives no documentation requirement for this code"


class CodingRow(ForgivingModel):
    item: str = Field(..., min_length=1, description=(
        "What the row is about, for example: the query, discharge summary version 2, code HX-DR110, the answer of record."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the dates and working days as the system gave them. Name no code that is not "
        "already on the encounter or in the coder's query. Where nothing was found, say so in plain words."))
    source: str = Field("-", description="The record the fact comes from: the query, a document and its version, an answer, the "
                                         "code table. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: open, overdue, not overdue, answered, overtaken, final, preliminary, amended, "
                                        "recorded, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class CodingReview(ForgivingModel):
    rows: list[CodingRow] = Field(..., min_length=1, description="One row for each item.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the coding manager, overtaken by an amended document; for the coding manager, the records "
        "disagree; for the coding manager, the rules are silent; for the coding manager, answered by the clinician; for the "
        "coding manager, the query is still open. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the coding manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    cq_p = Path(..., description="The coding query's id, for example CQ-8401.")

    def query_or_404(query_id: str) -> dict:
        q = d().get("rv_coding_queries", {}).get(query_id.strip().upper())
        if q is None:
            raise not_found("coding query", query_id.strip().upper(), "The revenue system holds no coding query with that id. "
                                                                      "Nothing else was looked up and nothing was saved.")
        return q

    def coding_of(encounter_id: str | None) -> dict:
        return next((x for x in d().get("rv_encounter_coding", []) if x.get("encounter_id") == encounter_id), {})

    def doc_name(x: dict) -> str:
        return f"{x['document']} version {x['version']}"

    def case_of(q: dict) -> dict:
        enc = coding_of(q.get("encounter_id"))
        docs = enc.get("documents", [])
        treating = enc.get("treating_clinicians", [])
        raised = q["raised_on"]
        on_doc = next((x for x in docs if x["document"] == q["raised_on_document"]
                       and x["version"] == q["raised_on_version"]), None)
        later = [x for x in docs if x["document"] == q["raised_on_document"] and x["version"] > q["raised_on_version"]
                 and x["state"] == "amended" and x["dated"] > raised]
        clinician = [a for a in q.get("answers", []) if a.get("origin") == CLINICIAN]
        of_record = clinician[0] if clinician else None
        status = "overtaken" if later else ("answered" if of_record else "open")
        rows: list[dict] = []
        qtext = f"{q['id']}, raised by {q.get('coder')} on {long_date(raised)} on the {q['raised_on_document']} version " \
                f"{q['raised_on_version']}"

        # the query and CO-6
        wd = working_days_after(raised, today())
        overdue = status == "open" and wd > OVERDUE_AFTER_WORKING_DAYS
        if status == "open":
            on_limit = (f" On the {OVERDUE_AFTER_WORKING_DAYS}th working day a query is not overdue."
                        if wd == OVERDUE_AFTER_WORKING_DAYS else "")
            skipped = holidays_between(raised, today())
            if skipped:
                on_limit += f" {'; '.join(skipped)} is not counted as a working day."
            rows.append(measure("CO-4", "open", f"{qtext}, has no answer from the clinician. It is open.", q["id"], item="the query",
                                status="open"))
            rows.append(measure("CO-6", "overdue" if overdue else "not overdue",
                                f"{plural(wd, 'working day')} since {long_date(raised)}: "
                                f"{'more than 7, overdue' if overdue else 'not more than 7, not overdue'}.{on_limit}", q["id"],
                                item="overdue", working_days_since_raised=wd, overdue=overdue))
        else:
            rows.append(measure("CO-4", status, f"{qtext}, is {status}.", q["id"], item="the query", status=status))
            rows.append(measure("CO-6", "recorded", f"The query is {status}, so the overdue rule, which is for an open query, is "
                                                    "not applied.", q["id"], item="overdue", working_days_since_raised=wd,
                                overdue=False))

        # CO-5 overtaken
        if later:
            x = later[0]
            rows.append(measure("CO-5", "overtaken", f"The {q['raised_on_document']} version {q['raised_on_version']} was amended "
                                                     f"on {long_date(x['dated'])}, after the query was raised on "
                                                     f"{long_date(raised)}: version {x['version']}, authenticated by "
                                                     f"{x['authenticated_by']}. The query is not sent on and not chased; the "
                                                     f"coder reads version {x['version']}.", doc_name(x), item="overtaken",
                                overtaken=True, amended_on=x["dated"]))
        else:
            own = (f" The query was raised on the amended version itself, so it is not overtaken." if on_doc and
                   on_doc["state"] == "amended" else " No later version of it is held, so the query is not overtaken.")
            rows.append(measure("CO-5", "recorded", f"The {q['raised_on_document']} version {q['raised_on_version']} was not "
                                                    f"amended after {long_date(raised)}.{own}", q["id"], item="overtaken",
                                overtaken=False))

        # the answers and CO-4
        for a in q.get("answers", []):
            who = f"{a['by']} {name_of(d(), a['by'])}" if name_of(d(), a["by"]) else a["by"]
            by = "from" if a.get("origin") == AUTOMATIC else "by"
            if a is of_record:
                rows.append(measure("CO-4", "answered", f"{who}'s answer of {long_date(a['on'])}, {a['origin']}: {said(a['text'])} "
                                                        "It is the answer of record.", f"answer of {long_date(a['on'])}",
                                    item="the answer of record", origin=a["origin"]))
            else:
                rows.append(measure("CO-4", "recorded", f"An entry of {long_date(a['on'])}, {a['origin']} {by} {who}: "
                                                        f"{said(a['text'])} It is recorded with its origin and does not replace "
                                                        "the clinician's answer." if of_record else
                                    f"An entry of {long_date(a['on'])}, {a['origin']} {by} {who}: {said(a['text'])} It is not "
                                    "the clinician's answer, so the query stays open.", f"entry of {long_date(a['on'])}",
                                    item=f"entry of {long_date(a['on'])}", origin=a["origin"]))

        # the documents
        for x in sorted(docs, key=lambda y: (y["document"], y["version"])):
            note = " A preliminary document supports no code." if x["state"] == "preliminary" else ""
            listed = f" Diagnoses listed: {join(x['diagnoses_listed'])}." if x.get("diagnoses_listed") else ""
            rows.append(measure("CO-1", x["state"], f"The {doc_name(x)}, {x['state']}, authenticated by {x['authenticated_by']} on "
                                                    f"{long_date(x['dated'])}.{listed}{note}", doc_name(x),
                                item=doc_name(x), state=x["state"], authenticated_by=x["authenticated_by"]))

        # the codes: CO-2 and what each rests on (CO-1)
        silent = False
        for c in enc.get("codes", []):
            entry = d().get("rv_codes", {}).get(c["code"])
            src = next((x for x in docs if x["document"] == c["from_document"] and x["version"] == c.get("from_version")), None)
            rests = ""
            if src:
                if src["state"] == "preliminary":
                    rests = f" It was entered on {long_date(c['entered_on'])} from the {doc_name(src)}, which is preliminary and supports no code."
                elif src["authenticated_by"] not in treating:
                    rests = (f" It was entered on {long_date(c['entered_on'])} from the {doc_name(src)}, authenticated by "
                             f"{src['authenticated_by']}, who is not a treating clinician of the encounter.")
                else:
                    rests = f" It was entered on {long_date(c['entered_on'])} from the {doc_name(src)}, {src['state']}."
            else:
                rests = f" It was entered on {long_date(c['entered_on'])} from {c['from_document']}."
            if entry is None or not entry.get("documentation_required"):
                silent = True
                rows.append(measure("CO-2", "rules silent", f"{c['code']}"
                                                            f"{' ' + entry['name'] if entry else ''}: {NO_REQUIREMENT}.{rests}",
                                    "the code table", item=f"code {c['code']}", code=c["code"], documentation_required=None))
            else:
                rows.append(measure("CO-2", "recorded", f"{c['code']} {entry['name']} requires {entry['documentation_required']}."
                                                        f"{rests}", "the code table", item=f"code {c['code']}", code=c["code"],
                                    documentation_required=entry["documentation_required"]))

        # where the answer of record and a final or amended document differ
        differ = None
        if of_record and of_record.get("condition") and of_record.get("stated") == "ruled out":
            for x in docs:
                if x["state"] in ("final", "amended") and of_record["condition"] in x.get("diagnoses_listed", []):
                    differ = (f"The answer of record by {of_record['by']} of {long_date(of_record['on'])} says the "
                              f"{of_record['condition']} was ruled out; the {doc_name(x)}, {x['state']}, authenticated by "
                              f"{x['authenticated_by']} on {long_date(x['dated'])}, lists the {of_record['condition']} as a "
                              "diagnosis. The answer of record and a final document differ. Both stand; neither is chosen, and "
                              "the answer is not replaced.")
                    rows.append(measure("CO-4", "disagree", differ, doc_name(x), item="the answer and the documents"))
                    break

        if status == "overtaken":
            proposal = OVERTAKEN
        elif differ:
            proposal = DISAGREE
        elif silent:
            proposal = SILENT
        elif status == "answered":
            proposal = ANSWERED
        else:
            proposal = OPEN
        return {"rows": rows, "status": status, "working_days": wd, "overdue": overdue, "differ": differ, "later": later,
                "of_record": of_record, "proposal": proposal, "enc": enc}

    def whole(q: dict) -> dict:
        m = case_of(q)
        enc = m["enc"]
        return {**received_only(q, DRAFTS), "added_by_the_organisation": {
            "day_of_the_review": long_date(today()),
            "raised_on_written_out": long_date(q["raised_on"]),
            "patient": patient_brief(d(), q.get("patient_id")),
            "encounter": {"id": q.get("encounter_id"), "treating_clinicians": enc.get("treating_clinicians", []),
                          "documents": [{**x, "dated_written_out": long_date(x["dated"])} for x in enc.get("documents", [])],
                          "codes": [{**c, "entered_on_written_out": long_date(c["entered_on"]),
                                     "code_table_entry": d().get("rv_codes", {}).get(c["code"])} for c in enc.get("codes", [])]},
            "status": m["status"],
            "answer_of_record": m["of_record"],
            "amended_after_the_query": bool(m["later"]),
            "working_days_since_raised": m["working_days"] if m["status"] == "open" else None,
            "overdue": m["overdue"],
            "answer_and_document_differ_sentence": m["differ"],
            "item_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "proposal_the_rules_give": m["proposal"],
            "note": "The system suggests no code, replaces no clinician's answer and assigns nothing.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/coding-queries", "list_coding_queries", "List or search coding queries",
         "List the coding queries as raised: id, patient_id, encounter_id, coder, raised_on, the query's text, the document and "
         "version it was raised on, and the answers (each with its date, origin, who entered it and its text). Filters, all "
         "optional: a patient, an encounter, answered or open, and words. The words match any word, never all of them, over the "
         "id, the patient, the encounter and the text; with no words everything is listed. A list that finds nothing answers 200 "
         "with an empty list and a sentence. Saved reviews are not listed: drafts_on_file counts them. It reads only.")
    def list_coding_queries(patient_id: str | None = Query(None, description="Only queries of this patient, for example PAT-1161."),
                            encounter_id: str | None = Query(None, description="Only queries on this encounter, for example ENC-7198."),
                            with_answer: bool | None = Query(None, description="true for queries with an answer of any origin; "
                                                                               "false for queries with none."),
                            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = []
        for x in d().get("rv_coding_queries", {}).values():
            if patient_id and x.get("patient_id") != patient_id.strip().upper():
                continue
            if encounter_id and x.get("encounter_id") != encounter_id.strip().upper():
                continue
            if with_answer is not None and bool(x.get("answers")) != with_answer:
                continue
            if want and not want & set(words(" ".join([x["id"], x.get("patient_id", ""), x.get("encounter_id", ""),
                                                       x.get("text", "")]))):
                continue
            items.append(received_only(x, DRAFTS))
        parts = [f"{k} {v}" for k, v in (("patient", patient_id), ("encounter", encounter_id)) if v]
        if with_answer is not None:
            parts.append("with an answer" if with_answer else "with no answer")
        if want:
            parts.append(f"any of the words {', '.join(sorted(want))}")
        looked = "; ".join(parts) or "every coding query"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The revenue system holds no coding query that matches."))

    @reg(app, "get", "/coding-queries/{query_id}", "get_coding_query", "Get one coding query as raised",
         "Read one coding query as raised: id, patient_id, encounter_id, coder, raised_on, text, raised_on_document, "
         "raised_on_version and answers (each with its date, origin: entered by the clinician, filled automatically by the "
         "coding system, or entered by the coder; who; and the text). Nothing is worked out here: the review read does that. "
         "Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_coding_query(query_id: str = cq_p):
        return received_only(query_or_404(query_id), DRAFTS)

    @reg(app, "get", "/coding-queries/{query_id}/review", "get_coding_query_case",
         "Get one coding query with the encounter's documents and codes and every coding rule measured",
         "Read one coding query whole, in one call. First the query as raised. Then, under added_by_the_organisation: the "
         "patient; the encounter with its treating clinicians, each document with its kind, version, state (preliminary, final, "
         "amended), authenticator and date, and each code with when it was entered, the document it was entered from and its "
         "code table entry; the status (open, answered, overtaken); the answer of record (the clinician's answer; no later "
         "entry replaces it); whether the document the query was raised on was amended after the query was raised (a query "
         "raised on the amended version itself is not overtaken); for an open query the working days since it was raised, with "
         "the holidays of Meridia left out, and whether it is overdue (more than 7; on the 7th working day it is not); the "
         "system's sentence where the answer of record and a final document differ; and item_measures, each with a standing in "
         "the words of the marks (open, overdue, not overdue, answered, overtaken, final, preliminary, amended, recorded, "
         "disagree, rules silent), a sentence and a source, including for each code the documentation its table entry requires "
         "or the system's sentence \"the code table gives no documentation requirement for this code\". "
         "proposal_the_rules_give follows the order of the proposals. It suggests no code. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_coding_query_case(query_id: str = cq_p):
        return whole(query_or_404(query_id))

    @reg(app, "get", "/coding-queries/{query_id}/reviews", "list_coding_query_reviews",
         "List the coding query reviews saved on a query",
         "Read every review saved on one coding query, oldest first, each with its version number, who wrote it and when, its "
         "rows (item, what the records show, source, mark), its proposal and its summary. A saved review is a proposal for the "
         "coding manager, not a decision. With none saved the list is empty and a sentence says so. An id the system does not "
         "hold answers 404 with the id written out.")
    def list_coding_query_reviews(query_id: str = cq_p):
        q = query_or_404(query_id)
        items = q.get("review_drafts", [])
        return listing(items, query_id=q["id"], sentence=(
            f"{plural(len(items), 'saved review')} on {q['id']}." if items else f"No coding query review is saved on {q['id']}."))

    @reg(app, "post", "/coding-queries/{query_id}/reviews", "save_coding_query_review",
         "Save a coding query review for the coding manager (draft)",
         "Save the review of one coding query: one row for each item, each with what the records show, the source and a mark "
         "(open, overdue, not overdue, answered, overtaken, final, preliminary, amended, recorded, disagree, rules silent), then "
         "the proposal (for the coding manager, the query is still open; for the coding manager, answered by the clinician; for "
         "the coding manager, overtaken by an amended document; for the coding manager, the records disagree; for the coding "
         "manager, the rules are silent) and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, with earlier versions kept. It changes nothing else: no code is assigned and no answer replaced. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An "
         "id the system does not hold answers 404 and nothing is saved.")
    def save_coding_query_review(body: CodingReview, query_id: str = cq_p):
        q = query_or_404(query_id)
        v = st.add_draft(q, "review_drafts", {"query_id": q["id"], "rows": [x.model_dump() for x in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "query_id": q["id"], "draft": v,
                "message": f"Coding query review version {v['version']} is saved on {q['id']} as a draft. The query and the "
                           "encounter's codes are unchanged."}

