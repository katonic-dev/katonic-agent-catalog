"""Privacy, the impact assessment part: the assessment rules RX-DP-1 to RX-DP-5 and the impact assessments asked for.

Two reads serve Data Protection Impact Assessment Preparation. The question gives a project's brief (B1 onwards) and
the vendor's documents (V1 onwards), and asks for the passage that fills each section of the template: the purpose,
the personal data, the processor and location, and the retention. The review takes the model's answer and measures
each pick: one of the passages or not, and its words in it or not. It checks the kind of each passage, names special
category data and a transfer outside Meridia, lists a section no passage fills as an open question, and gives the
processing records of the system the project runs in. Nothing here concludes an assessment.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_privacy_dpia import HOME
from ..seed_register import named
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "open question", "check the source", "special category",
         "transfer")
PROPOSALS = ("for the data protection officer, a pick is missing or not one of the passages: fill the template by hand",
             "for the data protection officer, check the words a pick rests on, then the assessment",
             "for the data protection officer, a pick is not the kind of passage the section needs: fill that section "
             "by hand",
             "for the data protection officer, the project uses special category data: weigh the safeguards before "
             "concluding",
             "for the data protection officer, the data leaves Meridia: weigh the transfer before concluding",
             "for the data protection officer, a section has no passage: ask the project the open question",
             "for the data protection officer, every section has a source: read the assessment and conclude it")
DRAFTS = {"assessment_drafts": "impact_assessments"}
KINDS = {"B": "a passage of the project brief", "V": "a passage of the vendor's documents"}
ITEMS = {"purpose": ("RX-DP-1", "Purpose", "Which passage says what the project uses personal data for?", "B"),
         "data": ("RX-DP-2", "Personal data", "Which passage says what personal data the project uses?", "B"),
         "processor": ("RX-DP-3", "Processor and location", "Which passage says where the vendor holds the data?",
                       "V"),
         "retention": ("RX-DP-4", "Retention", "Which passage says how long the data is kept?", "B")}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("pv_dpia_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("impact assessment", ident.strip().upper(),
                            "The privacy system holds no impact assessment with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def passages(r: dict) -> list:
        return [{**p, "where": KINDS[p["label"][0]]} for p in r["passages"]]

    def question_of(r: dict) -> dict:
        listed = choices(passages(r))
        return {"assessment": r["id"], "project": r["project"],
                "items": [{"item": i, "ask": f"{ask} Where no passage does, answer none.", "choices": listed}
                          for i, (_, _, ask, _) in ITEMS.items()]}

    def judge_for(kind: str, item: str):
        def check(p: dict):
            if p["label"][0] != kind:
                return ("check the source", f"{p['label']} is {p['where']}, not {KINDS[kind]}.")
            f = p.get("facts", {})
            if item == "data" and f.get("special"):
                return ("special category", f"{p['label']} shows {f['special']}, special category data (RX-DP-2).")
            if item == "processor" and f.get("location") and f["location"] != HOME:
                return ("transfer", f"{p['label']} holds the data in {f['location']}, outside {HOME}: a transfer "
                                    "(RX-DP-3).")
            return None
        return check

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, title, picks, item, passages(r), r["id"], ok_mark="proposed",
                             none_mark="open question",
                             none_sentence=f"The answer says no passage gives the {title.lower()}: an open question "
                                           f"for the project ({rule}).",
                             judge=judge_for(kind, item))
                for item, (rule, title, _, kind) in ITEMS.items()]
        system = d().get("pv_systems", {}).get(r["system_id"], {})
        records = [f"{p['id']} {p['purpose']}" for p in d().get("pv_processing_records", {}).values()
                   if r["system_id"] in p["system_ids"]]
        facts = [("assessment", r["id"]), ("project", r["project"]),
                 ("runs in", f"{r['system_id']} {system.get('name', '')}".strip()),
                 ("processing records of that system", ", ".join(records) if records else "none"),
                 ("asked by", named(d(), r["asked_by"])), ("asked on", long_date(r["asked_on"])),
                 ("conclusion (RX-DP-5)", "by the data protection officer"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system concludes nothing: the data protection officer concludes the assessment.")}

    @reg(app, "get", "/impact-assessments/rules", "get_impact_assessment_rules", "Get the impact assessment rules",
         "Read the impact assessment rules RX-DP-1 to RX-DP-5, each with its id, title and words: the purpose, the "
         "personal data, the processor and location, the retention, and that the data protection officer concludes. "
         "It concludes nothing.")
    def get_impact_assessment_rules():
        return listing(list(d().get("pv_dpia_rules", {}).values()),
                       sentence="The impact assessment rules are RX-DP-1 to RX-DP-5.")

    aid_p = Path(..., description="The impact assessment's id, for example RXDA-9301.")

    @reg(app, "get", "/impact-assessments/{assessment_id}/question", "get_impact_assessment_question",
         "Get the question of one impact assessment",
         "Read one impact assessment asked for, in one call, with its question. First the assessment as asked: the "
         "project, the system it runs in, who asked, the day asked and the passages of the brief and the vendor's "
         "documents, each with its label and words. Then, under added_by_the_company: the day of the review and the "
         "question: the id, the project and four items (purpose, data, processor, retention), each with what is asked "
         "and the closed list of passages: the brief B1 onwards and the vendor's documents V1 onwards. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_impact_assessment_question(assessment_id: str = aid_p):
        r = request_or_404(assessment_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/impact-assessments/{assessment_id}/review", "get_impact_assessment_review",
         "Get one impact assessment with an answer measured",
         "Read one impact assessment whole, in one call, with an answer to its question measured. The answer is one "
         'JSON object, {"picks": [{"item": "data", "choice": "B2", "quote": "words of that passage"}, ...]}, one pick '
         'for each of purpose, data, processor and retention; "none" as the choice says no passage does. First the '
         "assessment as asked. Then, under added_by_the_company: the day of the review; the facts the reply opens "
         "with (assessment, project, runs in, the processing records of that system, asked by, asked on, conclusion, "
         "status); and measures, one for each rule RX-DP-1 to RX-DP-4 in order, each with a standing in the words of "
         "the marks (proposed, check the words, not a choice, open question, check the source, special category, "
         "transfer), a sentence and a source. Special category data and the location are the system's. The read "
         "changes nothing and concludes nothing. An answer that is not one JSON object with a list of picks answers "
         "422. An id the system does not hold answers 404 with the id written out.")
    def get_impact_assessment_review(assessment_id: str = aid_p,
                                     answer: str = Query(..., description='The answer as JSON text, for example '
                                                                          '{"picks": [{"item": "retention", "choice": '
                                                                          '"B3", "quote": "kept for 30 days"}]}.')):
        return whole(request_or_404(assessment_id), answer)

    draft_operations(app, st, path="/impact-assessments/{assessment_id}/drafts", id_name="assessment_id",
                     id_example="RXDA-9301", record_or_404=request_or_404, field="assessment_drafts",
                     label="impact_assessments", what="impact assessment", list_op="list_impact_assessments",
                     save_op="save_impact_assessment", for_whom="data protection officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a section of the template", model_name="ImpactAssessment",
                     unchanged="The project is unchanged; no assessment is concluded.")
