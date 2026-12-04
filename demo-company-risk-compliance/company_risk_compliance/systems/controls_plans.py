"""Control testing, the remediation plan part: the plan rules RX-IR-1 to RX-IR-5, the past remediation plans and the
plan requests.

Two reads serve Issue Remediation Plan Draft. The question gives the issue's notes (N1 onwards) and the actions and
evidence of the past plans (P1 onwards), and asks for the note that says why the issue arose, and the past action and
evidence that would fit it. The review takes the model's answer and measures each pick: one of the passages or not,
and its words in it or not. It checks that a cause is the issue's own note, that a past action or evidence comes from
a plan for the same control or a control on the same topic, and names a plan whose finding was raised again. Nothing
here sets a date or commits anyone.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_controls_plans import TOPICS
from ..seed_register import named
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none found", "check the source", "not similar",
         "did not hold")
PROPOSALS = ("for the issue owner, a pick is missing or not one of the passages: write the plan by hand",
             "for the issue owner, check the words a pick rests on, then the plan",
             "for the issue owner, a pick is not the kind of passage the step needs: write that step by hand",
             "for the issue owner, a past plan picked is for a control on another topic: write that step by hand",
             "for the issue owner, a past plan picked did not hold: choose a stronger action",
             "for the issue owner, no past plan fits a step: write it, then set the dates and commit",
             "for the issue owner, every step has a source: set the dates and commit to the plan")
DRAFTS = {"plan_drafts": "remediation_plans"}
ITEMS = {"cause": ("RX-IR-1", "Cause", "Which note of the issue says why it arose?", "note"),
         "action": ("RX-IR-2", "Action", "Which past plan's action would fix this issue?", "action"),
         "evidence": ("RX-IR-3", "Evidence of done",
                      "Which past plan's evidence would show this issue's action done?", "evidence")}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("ct_plan_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("plan request", ident.strip().upper(),
                            "The control testing system holds no plan request with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def passages(r: dict) -> list:
        out = [{"label": n["label"], "text": n["text"], "kind": "note", "plan": None, "where": "a note of the issue"}
               for n in r["notes"]]
        plans = sorted(d()["ct_past_plans"].values(), key=lambda p: int(p["id"].split("-")[1]))
        for i, p in enumerate(plans):
            for j, kind in enumerate(("action", "evidence")):
                out.append({"label": f"P{2 * i + j + 1}", "text": p[kind], "kind": kind, "plan": p["id"],
                            "where": f"the {kind} of {p['id']}, for {p['control_id']}, {p['outcome']}"})
        return out

    def question_of(r: dict) -> dict:
        c = d()["ct_controls"][r["control_id"]]
        listed = choices(passages(r))
        return {"request": r["id"], "issue": r["title"], "control": f"{c['id']} {c['title']}",
                "items": [{"item": i, "ask": f"{ask} Where no passage fits, answer none.", "choices": listed}
                          for i, (_, _, ask, _) in ITEMS.items()]}

    def judge_for(r: dict, kind: str):
        topic = TOPICS.get(r["control_id"])

        def check(p: dict):
            if p["kind"] != kind:
                return ("check the source", f"{p['label']} is {p['where']}, not {'a note of the issue' if kind == 'note' else f'the {kind} of a past plan'}.")
            if kind == "note":
                return None
            plan = d()["ct_past_plans"][p["plan"]]
            if plan["control_id"] != r["control_id"] and TOPICS.get(plan["control_id"]) != topic:
                return ("not similar", f"{p['label']} is {p['where']}, a control on the topic "
                                       f"{TOPICS.get(plan['control_id'])}; this issue's control {r['control_id']} is on "
                                       f"{topic} (RX-IR-2).")
            if plan["outcome"] == "raised again":
                return ("did not hold", f"{p['label']} is {p['where']}: its finding, {plan['finding'].lower()}, was "
                                        "raised again after the plan (RX-IR-4).")
            return None
        return check

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, title, picks, item, passages(r), r["id"], ok_mark="proposed", none_mark="none found",
                             none_sentence=f"The answer says no passage fits the {title.lower()}: the owner writes it.",
                             judge=judge_for(r, kind))
                for item, (rule, title, _, kind) in ITEMS.items()]
        c = d()["ct_controls"][r["control_id"]]
        facts = [("issue", f"{r['raised_as']} {r['title']}" if r["raised_as"] else r["title"]),
                 ("control", f"{c['id']} {c['title']}, on the topic {TOPICS.get(c['id'])}"),
                 ("issue owner", named(d(), r["owner_id"])), ("opened on", long_date(r["opened_on"])),
                 ("dates and commitment (RX-IR-5)", "set by the issue owner"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system sets no date and commits no one: the issue owner sets the dates and commits.")}

    @reg(app, "get", "/remediation-plans/rules", "get_remediation_plan_rules", "Get the remediation plan rules",
         "Read the remediation plan rules RX-IR-1 to RX-IR-5, each with its id, title and words: the cause, the action, "
         "the evidence of done, plans that did not hold, and that the owner commits. It commits no one.")
    def get_remediation_plan_rules():
        return listing(list(d().get("ct_plan_rules", {}).values()),
                       sentence="The remediation plan rules are RX-IR-1 to RX-IR-5.")

    @reg(app, "get", "/remediation-plans/past", "list_past_plans", "List the past remediation plans",
         "List the past remediation plans: id, control_id, finding, outcome (stayed closed or raised again), action and "
         "evidence. No filter. It reads only.")
    def list_past_plans():
        items = list(d().get("ct_past_plans", {}).values())
        return listing(items, sentence=f"The control testing system holds {len(items)} past remediation plans.")

    rid_p = Path(..., description="The plan request's id, for example RXIR-9501.")

    @reg(app, "get", "/plan-requests/{plan_request_id}/question", "get_plan_question",
         "Get the question of one plan request",
         "Read one plan request, in one call, with its question. First the request as raised: the issue, the control, "
         "the owner, the day opened and the issue's notes. Then, under added_by_the_company: the day of the review and "
         "the question: the request's id, the issue and the control, and three items (cause, action, evidence), each "
         "with what is asked and the closed list of passages: the issue's notes N1 onwards and the past plans' actions "
         "and evidence P1 onwards, each with its words. The read changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_plan_question(plan_request_id: str = rid_p):
        r = request_or_404(plan_request_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/plan-requests/{plan_request_id}/review", "get_plan_review",
         "Get one plan request with an answer measured",
         "Read one plan request whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "action", "choice": "P1", "quote": "words of that passage"}, ...]}, one pick for '
         'each of cause, action and evidence; "none" as the choice says no passage fits. First the request as raised. '
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (issue, control and "
         "its topic, issue owner, opened on, dates and commitment, status); and measures, one for each rule RX-IR-1 to "
         "RX-IR-3 in order, each with a standing in the words of the marks (proposed, check the words, not a choice, "
         "none found, check the source, not similar, did not hold), a sentence and a source. The topics and outcomes "
         "of the past plans are checked by the system. The read changes nothing and commits no one. An answer that is "
         "not one JSON object with a list of picks answers 422. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_plan_review(plan_request_id: str = rid_p,
                        answer: str = Query(..., description='The answer as JSON text, for example {"picks": [{"item": '
                                                             '"action", "choice": "P1", "quote": "brief every cover '
                                                             'clerk"}]}.')):
        return whole(request_or_404(plan_request_id), answer)

    draft_operations(app, st, path="/plan-requests/{plan_request_id}/plans", id_name="plan_request_id",
                     id_example="RXIR-9501", record_or_404=request_or_404, field="plan_drafts",
                     label="remediation_plans", what="remediation plan", list_op="list_remediation_plans",
                     save_op="save_remediation_plan", for_whom="issue owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="a step of the plan", model_name="RemediationPlan",
                     unchanged="The issue and the past plans are unchanged; no date is set and no one is committed.")
