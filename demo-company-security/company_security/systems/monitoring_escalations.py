"""Security monitoring, the escalation part: the escalation rules SE-ES-1 to SE-ES-5 and the escalations.

Two reads serve Security Case Escalation Summary. The question gives one escalation with the analyst's note in the
analyst's words, and three closed lists a model picks from: the reasons for escalation, the response steps of the
case's playbook and the open questions. The review takes the model's answer, measures each pick against its list and
the note's words, and lists the evidence the case holds and the evidence its playbook still requires. Nothing here takes
a case over or closes one.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_monitoring_escalations import QUESTIONS, REASONS
from ..seed_register import named
from .shared import draft_operations, measure, pick_fault, pick_for, picks_of, plain, plural, received_only, worked

MARKS = ("not a choice", "check the words", "missing", "none stated", "stated", "held", "complete")
PROPOSALS = (
    "for the senior analyst, a pick is missing or not on its list: read the analyst's note for that part",
    "for the senior analyst, check the words a pick rests on against the analyst's note, then take the case",
    "for the senior analyst, take the case, with the missing evidence to collect first",
    "for the senior analyst, take the case")
DRAFTS = {"summary_drafts": "escalation_summaries"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def escalation_or_404(ident: str) -> dict:
        eid = ident.strip().upper()
        r = d().get("mo_escalations", {}).get(eid)
        if r is None:
            raise not_found("escalation", eid, "Security monitoring holds no escalation with that id. Nothing else "
                                               "was looked up and nothing was saved.")
        return r

    def question_of(e: dict) -> dict:
        pb = d()["mo_playbooks"][d()["mo_cases"][e["case_id"]]["playbook_id"]]
        said = f'The analyst wrote: "{e["analyst_note"]}"'
        return {"escalation": e["id"], "items": [
            {"item": "reason",
             "ask": f"Why does the analyst hand the case up? {said} Pick the one reason the note gives.",
             "choices": [{"choice": r, "means": f"The note says: {r}."} for r in REASONS]},
            {"item": "tried",
             "ask": f"Which response step of the playbook does the note say the analyst took? {said} Pick the one "
                    "step. Where the note says no step was taken, answer none.",
             "choices": [{"choice": s["code"], "means": s["words"]} for s in pb["response_steps"]]},
            {"item": "question",
             "ask": f"What question does the note leave for the senior analyst? {said} Pick the one question. Where "
                    "the note leaves none, answer none.",
             "choices": [{"choice": q, "means": f"The note asks {q}."} for q in QUESTIONS]}]}

    def picked_row(picks, item, rule, title, listed, said, source, none_words, words_of):
        state, what, quote, raw = pick_for(picks, item, listed, said)
        fault = pick_fault(state, item, len(listed), quote, raw, "analyst's note")
        if fault:
            return measure(rule, title, fault[0], fault[1], source)
        if state == "none":
            return measure(rule, title, "none stated", none_words, source)
        return measure(rule, title, "stated", f'{words_of(what)} The analyst wrote: "{quote}".', source,
                       picked=raw, quote=quote)

    def whole(e: dict, answer: str) -> dict:
        picks, said = picks_of(answer), e["analyst_note"]
        case = d()["mo_cases"][e["case_id"]]
        pb = d()["mo_playbooks"][case["playbook_id"]]
        rows = [
            picked_row(picks, "reason", "SE-ES-1", "Why it is escalated", {plain(r): r for r in REASONS}, said,
                       e["id"], "The note gives none of the reasons for escalation, by the answer given.",
                       lambda r: f"{r[0].upper()}{r[1:]}."),
            picked_row(picks, "tried", "SE-ES-2", "What was tried",
                       {plain(s["code"]): s for s in pb["response_steps"]}, said, pb["id"],
                       f"The note says no response step of {pb['id']} was taken, by the answer given.",
                       lambda s: f"{s['code']} of {pb['id']}: {s['words']}."),
            picked_row(picks, "question", "SE-ES-3", "The open question", {plain(q): q for q in QUESTIONS}, said,
                       e["id"], "The note leaves no question for the senior analyst, by the answer given.",
                       lambda q: f"The note asks {q}."),
        ]
        held = {x["code"]: x for x in case["evidence"]}
        needed = pb["evidence_required"]
        have = [f"{i['code']}, {i['what'][0].lower()}{i['what'][1:]} ({held[i['code']]['source']})"
                for i in needed if i["code"] in held]
        lack = [f"{i['code']}, {i['what'][0].lower()}{i['what'][1:]}" for i in needed if i["code"] not in held]
        rows.append(measure("SE-ES-4", "Evidence held", "held",
                            (f"The case holds {plural(len(have), 'piece')} of the {len(needed)} the playbook "
                             f"{pb['id']} requires: {'; '.join(have)}." if have else
                             f"The case holds none of the {len(needed)} pieces the playbook {pb['id']} requires."),
                            case["id"], held=sorted(held)))
        rows.append(measure("SE-ES-5", "Evidence missing", "missing" if lack else "complete",
                            (f"Missing from the case: {'; '.join(lack)}." if lack else
                             f"Nothing the playbook {pb['id']} requires is missing from the case."),
                            pb["id"], missing=[i["code"] for i in needed if i["code"] not in held]))
        facts = [("case", f"{case['id']}, from the alert {case['alert_id']}, {pb['alert_type']}"),
                 ("raised", long_time(e["raised_at"])), ("raised by", named(d(), e["raised_by_id"])),
                 ("escalated to", named(d(), e["escalated_to_id"])), ("status", e["status"])]
        return {**received_only(e, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system hands no case over and closes none: the senior analyst decides.")}

    @reg(app, "get", "/escalations/rules", "get_escalation_rules", "Get the escalation rules",
         "Read the escalation rules SE-ES-1 to SE-ES-5, each with its id, title and words, with the company's reasons "
         "for escalation and the open questions a note may leave. It summarises no escalation.")
    def get_escalation_rules():
        return listing(list(d().get("mo_escalation_rules", {}).values()), reasons=list(REASONS),
                       open_questions=list(QUESTIONS),
                       sentence="The escalation rules are SE-ES-1 to SE-ES-5.")

    eid_p = Path(..., description="The escalation's id, for example SEES-9101.")

    @reg(app, "get", "/escalations/{escalation_id}/question", "get_escalation_question",
         "Get the question of one escalation",
         "Read one escalation, in one call, with the question of its summary. First the escalation as held: the case, "
         "who raised it and to whom, and the analyst's note in the analyst's words. Then, under added_by_the_company: "
         "the day of the review and the question: three items (reason, tried, question), each with what is asked and "
         "a closed list of choices: the reasons for escalation, the response steps of the case's playbook by code, and "
         "the open questions. The read changes nothing. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_escalation_question(escalation_id: str = eid_p):
        e = escalation_or_404(escalation_id)
        return {**received_only(e, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(e)}}

    @reg(app, "get", "/escalations/{escalation_id}/review", "get_escalation_review",
         "Get one escalation with an answer measured",
         "Read one escalation whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "reason", "choice": "evidence cannot be collected", "quote": "words of the '
         'note"}, {"item": "tried", "choice": "S1", "quote": "..."}, {"item": "question", "choice": "how far it has '
         'spread", "quote": "..."}]}; "none" says the note states none. First the escalation as held. Then, under '
         "added_by_the_company: the day of the review; the facts the reply opens with (case, raised, raised by, "
         "escalated to, status); and measures, one for each rule SE-ES-1 to SE-ES-5 in order (why it is escalated, "
         "what was tried, the open question, evidence held, evidence missing), each with a standing in the words of "
         "the marks (not a choice, check the words, missing, none stated, stated, held, complete), a sentence, a "
         "source and the facts. The read changes nothing. An answer that is not one JSON object with a list of picks "
         "answers 422; an id the system does not hold answers 404 with the id written out.")
    def get_escalation_review(escalation_id: str = eid_p,
                              answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                   '[{"item": "tried", "choice": "S1", "quote": "I '
                                                                   'asked the incident lead"}]}.')):
        return whole(escalation_or_404(escalation_id), answer)

    draft_operations(app, st, path="/escalations/{escalation_id}/summaries", id_name="escalation_id",
                     id_example="SEES-9101", record_or_404=escalation_or_404, field="summary_drafts",
                     label="escalation_summaries", what="escalation summary",
                     list_op="list_escalation_summaries", save_op="save_escalation_summary",
                     for_whom="senior analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="an escalation rule", model_name="EscalationSummary",
                     unchanged="The escalation and its case are unchanged; the case is not handed over or closed.")
