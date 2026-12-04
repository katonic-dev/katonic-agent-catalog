"""Third-party risk, the due diligence part: the due diligence rules RX-DD-1 to RX-DD-6 and the due diligence files.

Two reads serve Third-Party Due Diligence Summary. The question gives a file's non-security documents, labelled, and
asks for the passage that says each point of the file: ownership, financial statements, continuity plan,
subcontractors, the audit clause and the exit clause. The review takes the model's answer and measures each pick: one
of the passages or not, and its words in that passage or not. It checks the company number against the vendor master
and the dates of the statements and the plan, and says a point no passage holds is a gap. Security documents are left
for the security team. Nothing here rates a third party or recommends anything.
"""

from datetime import date

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_thirdparty_diligence import PLAN_DAYS, STATEMENTS_DAYS
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, received_only, worked

MARKS = ("cited", "check the words", "not a choice", "gap", "out of date", "check the entity")
PROPOSALS = ("for the third-party risk analyst, a pick is missing or not one of the documents: read the file by hand",
             "for the third-party risk analyst, check the words a pick rests on, then the summary",
             "for the third-party risk analyst, the entity in the file is not the one in the vendor master: check it "
             "before anything else",
             "for the third-party risk analyst, ask the third party for what the file lacks or holds out of date",
             "for the third-party risk analyst, every point is cited: read the summary and rate the third party")
DRAFTS = {"summary_drafts": "diligence_summaries"}
ITEMS = {"ownership": ("RX-DD-1", "Ownership and legal entity", "who owns the third party and its legal entity"),
         "financial statements": ("RX-DD-2", "Financial statements", "the third party's financial statements"),
         "continuity plan": ("RX-DD-3", "Continuity plan", "how the service goes on if the third party is disrupted"),
         "subcontractors": ("RX-DD-4", "Subcontractors", "who else delivers any part of the service, or that no one does"),
         "audit clause": ("RX-DD-5", "Audit clause", "the company's right to audit the third party"),
         "exit clause": ("RX-DD-6", "Exit clause", "how the service is handed back or moved at the end")}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def file_or_404(ident: str) -> dict:
        r = d().get("tp_diligence_files", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("due diligence file", ident.strip().upper(),
                            "The third-party risk system holds no due diligence file with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def party(r: dict) -> dict:
        return d()["tp_parties"][r["third_party_id"]]

    def readable(r: dict) -> list:
        return [{**p, "where": f"the {p['document']} dated {long_date(p['dated'])}"} for p in r["documents"]
                if p["kind"] != "security"]

    def security(r: dict) -> list:
        return [p for p in r["documents"] if p["kind"] == "security"]

    def question_of(r: dict) -> dict:
        listed = choices(readable(r))
        return {"file": r["id"], "third_party": f"{party(r)['id']} {party(r)['name']}",
                "items": [{"item": i, "ask": f"Which passage says {w}? Where no passage says it, answer none.",
                           "choices": listed} for i, (_, _, w) in ITEMS.items()]}

    def age(p: dict) -> int:
        return (st.settings.company_today - date.fromisoformat(p["dated"])).days

    def judge_for(r: dict, rule: str):
        v = party(r)

        def entity(p: dict):
            if v["company_number"] not in p["text"]:
                return ("check the entity", f"{p['label']}, the {p['document']}, does not give company number "
                                            f"{v['company_number']}, the number the vendor master holds for {v['id']} "
                                            f"{v['name']}.")
            return None

        def dated(limit: int):
            def check(p: dict):
                if age(p) > limit:
                    return ("out of date", f"{p['label']}, the {p['document']}, is dated {long_date(p['dated'])}, "
                                           f"{age(p)} days before the review, more than the {limit} days of {rule}.")
                return None
            return check

        return {"RX-DD-1": entity, "RX-DD-2": dated(STATEMENTS_DAYS), "RX-DD-3": dated(PLAN_DAYS)}.get(rule)

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, title, picks, item, readable(r), r["id"], ok_mark="cited", none_mark="gap",
                             none_sentence=f"The answer says no document of the file says {words}: a gap.",
                             judge=judge_for(r, rule))
                for item, (rule, title, words) in ITEMS.items()]
        v, held = party(r), security(r)
        left = ", ".join(f"{p['label']} {p['document']}" for p in held) or "none"
        facts = [("third party", f"{v['id']} {v['name']}"), ("tier", v["tier"]),
                 ("company number in the vendor master", v["company_number"]),
                 ("received on", long_date(r["received_on"])), ("documents read", str(len(readable(r)))),
                 ("left for the security team", left), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system rates no third party and recommends nothing: the third-party risk analyst "
                          "decides.")}

    @reg(app, "get", "/diligence/rules", "get_diligence_rules", "Get the due diligence rules",
         "Read the due diligence rules RX-DD-1 to RX-DD-6, each with its id, title and words: the six points of a "
         "non-security due diligence file. It rates no third party.")
    def get_diligence_rules():
        return listing(list(d().get("tp_diligence_rules", {}).values()),
                       sentence="The due diligence rules are RX-DD-1 to RX-DD-6.")

    fid_p = Path(..., description="The due diligence file's id, for example RXG-9101.")

    @reg(app, "get", "/diligence/{file_id}/question", "get_diligence_question",
         "Get the question of one due diligence file",
         "Read one due diligence file, in one call, with its question. First the file as completed: the third party, "
         "the day received, and its documents, each with its label, kind, document, date and words. Then, under "
         "added_by_the_company: the day of the review and the question: the file's id and third party, and six items "
         "(ownership, financial statements, continuity plan, subcontractors, audit clause, exit clause), each with "
         "what is asked and the closed list of the documents by label, each with its words. A security document is "
         "no choice: it is left for the security team. The read changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_diligence_question(file_id: str = fid_p):
        r = file_or_404(file_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/diligence/{file_id}/review", "get_diligence_review",
         "Get one due diligence file with an answer measured",
         "Read one due diligence file whole, in one call, with an answer to its question measured. The answer is one "
         'JSON object, {"picks": [{"item": "exit clause", "choice": "D6", "quote": "words of that document"}, ...]}, '
         "one pick for each of ownership, financial statements, continuity plan, subcontractors, audit clause and exit "
         'clause; "none" as the choice says no document says it. First the file as completed. Then, under '
         "added_by_the_company: the day of the review; the facts the reply opens with (third party, tier, company "
         "number in the vendor master, received on, documents read, left for the security team, status); and "
         "measures, one for each rule RX-DD-1 to RX-DD-6 in order, each with a standing in the words of the marks "
         "(cited, check the words, not a choice, gap, out of date, check the entity), a sentence and a source. The "
         "company number and the dates are checked by the system. The read changes nothing and rates no third party. "
         "An answer that is not one JSON object with a list of picks answers 422. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_diligence_review(file_id: str = fid_p,
                             answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                  '[{"item": "exit clause", "choice": "D6", "quote": '
                                                                  '"returns all payroll data"}]}.')):
        return whole(file_or_404(file_id), answer)

    draft_operations(app, st, path="/diligence/{file_id}/summaries", id_name="file_id", id_example="RXG-9101",
                     record_or_404=file_or_404, field="summary_drafts", label="diligence_summaries",
                     what="due diligence summary", list_op="list_diligence_summaries",
                     save_op="save_diligence_summary", for_whom="third-party risk analyst", marks=MARKS,
                     proposals=PROPOSALS, item_words="a due diligence rule", model_name="DiligenceSummary",
                     unchanged="The due diligence file and the vendor master are unchanged; no third party is rated.")
