"""Internal audit, the engagement planning part: the planning rules RX-EP-1 to RX-EP-5, the prior workpapers and the
engagements to plan.

Two reads serve Audit Engagement Planning Memo. The question gives an engagement's process document paragraphs (D1
onwards) and the conclusions of the area's prior workpapers (P1 onwards), and asks for the paragraph that describes
the process in scope, the one that says what changed since the last audit, and the prior work to rely on. The review
takes the model's answer and measures each pick: one of the passages or not, and its words in it or not. It checks the
kind of each passage, and the age, the conclusion and the open issues of the prior work, and builds the preliminary
risk and control matrix from the risks linked to the area. Nothing here approves a memo or a scope.
"""

from datetime import date

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_audit_engagements import OLDEST_DAYS
from ..seed_common import long_date
from ..seed_register import named
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, join, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none found", "check the source", "retest", "too old")
PROPOSALS = ("for the engagement lead, a pick is missing or not one of the passages: plan the engagement by hand",
             "for the engagement lead, check the words a pick rests on, then the memo",
             "for the engagement lead, a pick is not the kind of passage the step needs: complete that step by hand",
             "for the engagement lead, the prior work picked cannot be relied on: plan to test that control again",
             "for the engagement lead, the prior work picked is more than three years old: plan to test that control "
             "again",
             "for the engagement lead, the documents give no passage for a step: complete that part of the memo",
             "for the engagement lead, the scope, the change and the prior work have sources: read the memo and approve "
             "the scope")
DRAFTS = {"memo_drafts": "planning_memos"}
KINDS = {"process": "a paragraph of the process documents", "prior": "a prior workpaper's conclusion"}
ITEMS = {"scope": ("RX-EP-1", "Scope", "Which paragraph describes the process in scope?", "process",
                   "The answer says no paragraph describes the process: the lead writes the scope (RX-EP-1)."),
         "change": ("RX-EP-2", "Change", "Which paragraph says what changed in the process since the last audit?",
                    "process", "The answer says no paragraph says what changed: the lead asks the area owner "
                               "(RX-EP-2)."),
         "reliance": ("RX-EP-3", "Reliance on prior work", "Which prior workpaper could the engagement rely on?",
                      "prior", "The answer says no prior work can be relied on: every control is tested (RX-EP-3).")}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def engagement_or_404(ident: str) -> dict:
        r = d().get("au_engagements", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("engagement", ident.strip().upper(),
                            "The internal audit system holds no engagement with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def priors(r: dict) -> list:
        mine = sorted((p for p in d()["au_prior_workpapers"].values() if p["area_id"] == r["area_id"]),
                      key=lambda p: int(p["id"].split("-")[1]))
        return mine

    def passages(r: dict) -> list:
        out = [{"label": p["label"], "text": p["text"], "kind": "process", "where": "a paragraph of the process "
                                                                                    "documents"}
               for p in r["process_documents"]]
        out += [{"label": f"P{i}", "text": p["conclusion"], "kind": "prior", "prior": p["id"],
                 "where": f"the conclusion of {p['id']} on {p['control_id']}, {long_date(p['audited_on'])}"}
                for i, p in enumerate(priors(r), 1)]
        return out

    def open_issues(control_ids) -> list:
        return [i for i in d().get("ct_issues", {}).values() if i["status"] == "open" and i["control_id"] in control_ids]

    def matrix(r: dict) -> tuple[list, list]:
        risk_ids = [k["risk_id"] for k in d()["au_area_risks"].values() if k["area_id"] == r["area_id"]]
        risks = [d()["rk_risks"][x] for x in risk_ids if x in d().get("rk_risks", {})]
        controls = []
        for risk in risks:
            controls += [c for c in risk["control_ids"] if c not in controls]
        return risks, controls

    def question_of(r: dict) -> dict:
        area = d()["au_areas"][r["area_id"]]
        listed = choices(passages(r))
        return {"engagement": r["id"], "area": f"{area['id']} {area['name']}",
                "items": [{"item": i, "ask": f"{ask} Where no passage does, answer none.", "choices": listed}
                          for i, (_, _, ask, _, _) in ITEMS.items()]}

    def judge_for(r: dict, kind: str):
        today = st.settings.company_today

        def check(p: dict):
            if p["kind"] != kind:
                return ("check the source", f"{p['label']} is {p['where']}, not {KINDS[kind]}.")
            if kind != "prior":
                return None
            prior = d()["au_prior_workpapers"][p["prior"]]
            if not prior["operated"]:
                return ("retest", f"{p['label']} is {p['where']}, which concluded the control did not operate: the "
                                  "memo plans to test it again (RX-EP-3).")
            issues = open_issues([prior["control_id"]])
            if issues:
                return ("retest", f"{p['label']} is {p['where']}, and {prior['control_id']} has the open issue "
                                  f"{join([i['id'] for i in issues])}: the memo plans to test it again (RX-EP-3).")
            age = (today - date.fromisoformat(prior["audited_on"])).days
            if age > OLDEST_DAYS:
                return ("too old", f"{p['label']} is {p['where']}, {age // 365} years before the company date; prior "
                                   "work is relied on for three years at most (RX-EP-3).")
            return None
        return check

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, title, picks, item, passages(r), r["id"], ok_mark="proposed",
                             none_mark="none found", none_sentence=none_sentence, judge=judge_for(r, kind))
                for item, (rule, title, _, kind, none_sentence) in ITEMS.items()]
        area = d()["au_areas"][r["area_id"]]
        risks, controls = matrix(r)
        tests = [t for t in d().get("ct_test_results", {}).values() if t["control_id"] in controls]
        issues = open_issues(controls)
        facts = [("engagement", r["id"]), ("area", f"{area['id']} {area['name']}"),
                 ("area owner", named(d(), area["owner_id"])), ("engagement lead", named(d(), r["lead_id"])),
                 ("planned start", long_date(r["planned_start"])),
                 ("risks in the matrix (RX-EP-4)", join([f"{k['id']} {k['title']}" for k in risks]) or "none linked"),
                 ("controls in the matrix", join(controls) or "none"),
                 ("last tests", join([f"{t['id']} on {t['control_id']}, {t['result'].split(':')[0]}" for t in tests])
                  or "none on file"),
                 ("open issues", join([f"{i['id']} on {i['control_id']}" for i in issues]) or "none"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system approves no memo and no scope: the engagement lead decides.")}

    @reg(app, "get", "/engagement-planning/rules", "get_engagement_planning_rules", "Get the engagement planning rules",
         "Read the engagement planning rules RX-EP-1 to RX-EP-5, each with its id, title and words: the scope, the "
         "change, reliance on prior work, the preliminary matrix, and that the engagement lead approves. It approves "
         "nothing.")
    def get_engagement_planning_rules():
        return listing(list(d().get("au_planning_rules", {}).values()),
                       sentence="The engagement planning rules are RX-EP-1 to RX-EP-5.")

    @reg(app, "get", "/prior-workpapers", "list_prior_workpapers", "List the prior workpapers",
         "List the prior workpapers: id, area_id, control_id, audited_on, whether the control operated, and the "
         "conclusion. No filter. It reads only.")
    def list_prior_workpapers():
        items = list(d().get("au_prior_workpapers", {}).values())
        return listing(items, sentence=f"The internal audit system holds {len(items)} prior workpapers.")

    eid_p = Path(..., description="The engagement's id, for example RXEP-9101.")

    @reg(app, "get", "/engagements/{engagement_id}/question", "get_engagement_question",
         "Get the question of one engagement to plan",
         "Read one engagement to plan, in one call, with its question. First the engagement as opened: the area, the "
         "lead, the planned start and the paragraphs of the process documents. Then, under added_by_the_company: the "
         "day of the review and the question: the engagement's id and area, and three items (scope, change, "
         "reliance), each with what is asked and the closed list of passages: the process document paragraphs D1 "
         "onwards and the conclusions of the area's prior workpapers P1 onwards, each with its words. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_engagement_question(engagement_id: str = eid_p):
        r = engagement_or_404(engagement_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/engagements/{engagement_id}/review", "get_engagement_review",
         "Get one engagement to plan with an answer measured",
         "Read one engagement to plan whole, in one call, with an answer to its question measured. The answer is one "
         'JSON object, {"picks": [{"item": "scope", "choice": "D1", "quote": "words of that passage"}, ...]}, one pick '
         'for each of scope, change and reliance; "none" as the choice says no passage does. First the engagement as '
         "opened. Then, under added_by_the_company: the day of the review; the facts the reply opens with (engagement, "
         "area, area owner, engagement lead, planned start, the risks and controls of the preliminary matrix, the last "
         "tests, the open issues, status); and measures, one for each rule RX-EP-1 to RX-EP-3 in order, each with a "
         "standing in the words of the marks (proposed, check the words, not a choice, none found, check the source, "
         "retest, too old), a sentence and a source. The matrix, and the age, conclusion and open issues of prior "
         "work, are the system's. The read changes nothing and approves nothing. An answer that is not one JSON object "
         "with a list of picks answers 422. An id the system does not hold answers 404 with the id written out.")
    def get_engagement_review(engagement_id: str = eid_p,
                              answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                   '[{"item": "scope", "choice": "D2", "quote": '
                                                                   '"matched to the order"}]}.')):
        return whole(engagement_or_404(engagement_id), answer)

    draft_operations(app, st, path="/engagements/{engagement_id}/memos", id_name="engagement_id",
                     id_example="RXEP-9101", record_or_404=engagement_or_404, field="memo_drafts",
                     label="planning_memos", what="planning memo", list_op="list_planning_memos",
                     save_op="save_planning_memo", for_whom="engagement lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a part of the memo", model_name="PlanningMemo",
                     unchanged="The engagement is unchanged; no memo or scope is approved.")
