"""Internal audit, the findings part: the finding rules RX-RP-1 to RX-RP-5 and the findings to be written up.

Two reads serve Audit Report Preparation. The question gives a finding's title and the passages of its workpapers,
labelled, and asks for the condition, the criteria, the cause and the effect, each to be picked as one passage. The
review takes the model's answer and measures each pick: one of the workpaper passages or not, and its words in that
passage or not, so that every part cites a workpaper. It reads the management response on file. Nothing here issues a
report or rates a finding.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, measure, received_only, worked

MARKS = ("cited", "check the words", "not a choice", "not in the workpapers", "response on file", "no response")
PROPOSALS = ("for the engagement lead, a pick is missing or not one of the workpaper passages: write the finding by hand",
             "for the engagement lead, check the words a pick rests on, then the finding",
             "for the engagement lead, a part is not in the workpapers: do the work or leave it out",
             "for the engagement lead, ask the area owner for the management response before the report goes on",
             "for the chief audit executive, check the finding and decide whether the report is issued")
DRAFTS = {"finding_drafts": "audit_report_findings"}
ITEMS = {"condition": ("RX-RP-1", "Condition", "what the auditor found"),
         "criteria": ("RX-RP-2", "Criteria", "the policy, procedure or control it is measured against"),
         "cause": ("RX-RP-3", "Cause", "why it arose"),
         "effect": ("RX-RP-4", "Effect", "what it leads to or could lead to")}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def finding_or_404(ident: str) -> dict:
        r = d().get("au_findings", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("finding", ident.strip().upper(),
                            "The internal audit system holds no finding with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def passages(r: dict) -> list:
        return [{**p, "where": f"the workpaper on {p['workpaper']}"} for p in r["passages"]]

    def question_of(r: dict) -> dict:
        listed = choices(r["passages"])
        return {"finding": r["id"], "title": r["title"],
                "items": [{"item": i, "ask": f"Which workpaper passage says {w}? Where no passage says it, answer none.",
                           "choices": listed} for i, (_, _, w) in ITEMS.items()]}

    def response_row(r: dict) -> dict:
        resp = r["response"]
        if not resp:
            area = d()["au_areas"][r["area_id"]]
            return measure("RX-RP-5", "Management response", "no response",
                           f"No management response is on file from the area owner, {named(d(), area['owner_id'])}. "
                           "The report does not go on without it (RX-RP-5).", r["id"])
        return measure("RX-RP-5", "Management response", "response on file",
                       f"{named(d(), resp['owner_id'])} responded on {long_date(resp['given_on'])}: \"{resp['text']}\"",
                       r["id"])

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, title, picks, item, passages(r), r["id"], ok_mark="cited",
                             none_mark="not in the workpapers",
                             none_sentence=f"The answer says that no workpaper passage says {words}.")
                for item, (rule, title, words) in ITEMS.items()]
        rows.append(response_row(r))
        area = d()["au_areas"][r["area_id"]]
        facts = [("finding", r["title"]), ("auditable area", f"{area['id']} {area['name']}"),
                 ("area owner", named(d(), area["owner_id"])), ("workpaper passages", str(len(r["passages"]))),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system issues no report and rates no finding: the chief audit executive decides.")}

    @reg(app, "get", "/findings/rules", "get_finding_rules", "Get the finding rules",
         "Read the finding rules RX-RP-1 to RX-RP-5, each with its id, title and words: the four parts of a finding, "
         "each resting on a workpaper, and the management response. It judges no finding.")
    def get_finding_rules():
        return listing(list(d().get("au_finding_rules", {}).values()), sentence="The finding rules are RX-RP-1 to RX-RP-5.")

    fid_p = Path(..., description="The finding's id, for example RXF-7101.")

    @reg(app, "get", "/findings/{finding_id}/question", "get_finding_question", "Get the question of one finding",
         "Read one finding to be written up, in one call, with its question. First the finding as raised: the auditable "
         "area, its title, the passages of its workpapers, each with its label, workpaper and words, and the management "
         "response on file, if any. Then, under added_by_the_company: the day of the review and the question: the "
         "finding's id and title, and four items (condition, criteria, cause, effect), each with what is asked and the "
         "closed list of the passages by label, each with its words. The question names no person. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_finding_question(finding_id: str = fid_p):
        r = finding_or_404(finding_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/findings/{finding_id}/review", "get_finding_review", "Get one finding with an answer measured",
         "Read one finding whole, in one call, with an answer to its question measured. The answer is one JSON object, "
         '{"picks": [{"item": "cause", "choice": "W3", "quote": "words of that passage"}, ...]}, one pick for each of '
         'condition, criteria, cause and effect; "none" as the choice says no passage says it. First the finding as '
         "raised. Then, under added_by_the_company: the day of the review; the facts the reply opens with (finding, "
         "auditable area, area owner, workpaper passages, status); and measures, one for each rule RX-RP-1 to RX-RP-5 in "
         "order, each with a standing in the words of the marks (cited, check the words, not a choice, not in the "
         "workpapers, response on file, no response), a sentence and a source. A part is cited only when its pick is "
         "one of the workpaper passages and its words stand in that passage as whole words. The read changes nothing. An "
         "answer that is not one JSON object with a list of picks answers 422. An id the system does not hold answers 404 with the "
         "id written out.")
    def get_finding_review(finding_id: str = fid_p,
                           answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                '[{"item": "cause", "choice": "W3", "quote": "the cover '
                                                                'clerk did not know"}]}.')):
        return whole(finding_or_404(finding_id), answer)

    draft_operations(app, st, path="/findings/{finding_id}/report-drafts", id_name="finding_id", id_example="RXF-7101",
                     record_or_404=finding_or_404, field="finding_drafts", label="audit_report_findings",
                     what="audit report finding", list_op="list_audit_report_findings",
                     save_op="save_audit_report_finding", for_whom="chief audit executive", marks=MARKS,
                     proposals=PROPOSALS, item_words="a part of the finding", model_name="AuditReportFinding",
                     unchanged="The finding and its workpapers are unchanged; no report is issued and no finding is rated.")
