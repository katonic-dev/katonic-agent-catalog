"""Control testing, the sufficiency part: the sufficiency rules RX-ES-1 to RX-ES-5 and the evidence submissions.

Two reads serve Control Evidence Sufficiency Check. The question gives a submission's evidence files, labelled, and asks
for the file that supports each test step: the procedure, the performance, the review and the follow-up. The review
takes the model's answer and measures each pick: one of the files or not, and its words in that file or not. It checks
the file's date against the test period and its system against the system the control runs in, and says a step no file
supports has no evidence. Nothing here gives a pass or fail.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_controls_sufficiency import DATED_STEPS, STEP_RULE
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, received_only, worked

MARKS = ("placed", "check the words", "not a choice", "no evidence", "outside the period", "wrong system")
PROPOSALS = ("for the tester, a pick is missing or not one of the files: place the files by hand",
             "for the tester, check the words a pick rests on, then the placing",
             "for the tester, a file comes from another system than the one the control runs in: ask the owner for "
             "the right one",
             "for the tester, a file is dated outside the test period: ask the owner for one from the period",
             "for the tester, a step has no evidence: ask the control owner for it",
             "for the tester, every step has a file placed beside it: test the control")
DRAFTS = {"check_drafts": "evidence_sufficiency_checks"}
ASKS = {"procedure": "Which file sets out how the control is done?",
        "performance": "Which file shows the control done?",
        "review": "Which file shows a second person reviewed the control's result?",
        "follow-up": "Which file shows what the control found was followed up, or that it found nothing?"}
def low(t: str) -> str:
    return t[:1].lower() + t[1:]


TITLES = {"RX-ES-1": "Procedure", "RX-ES-2": "Performance", "RX-ES-3": "Review", "RX-ES-4": "Follow-up"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def submission_or_404(ident: str) -> dict:
        r = d().get("ct_evidence_submissions", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("evidence submission", ident.strip().upper(),
                            "The control testing system holds no evidence submission with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def readable(r: dict) -> list:
        return [{**f, "where": f"the {low(f['title'])} dated {long_date(f['dated'])}"} for f in r["files"]]

    def question_of(r: dict) -> dict:
        c = d()["ct_controls"][r["control_id"]]
        listed = choices(readable(r))
        return {"submission": r["id"], "control": f"{c['id']} {c['title']}",
                "items": [{"item": i, "ask": f"{a} Where no file shows it, answer none.", "choices": listed}
                          for i, a in ASKS.items()]}

    def judge_for(r: dict, rule: str):
        host = d()["pv_systems"].get(r["runs_in"], {}).get("name", r["runs_in"])

        def check(f: dict):
            if f["system_id"] != r["runs_in"]:
                other = d()["pv_systems"].get(f["system_id"], {}).get("name", f["system_id"])
                return ("wrong system", f"{f['label']}, the {low(f['title'])}, comes from {f['system_id']} {other}; "
                                        f"the control runs in {r['runs_in']} {host} (RX-ES-5).")
            if rule in DATED_STEPS and not (r["period_from"] <= f["dated"] <= r["period_to"]):
                return ("outside the period", f"{f['label']}, the {low(f['title'])}, is dated "
                                              f"{long_date(f['dated'])}, outside the test period from "
                                              f"{long_date(r['period_from'])} to {long_date(r['period_to'])} ({rule}).")
            return None
        return check

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, TITLES[rule], picks, item, readable(r), r["id"], ok_mark="placed",
                             none_mark="no evidence",
                             none_sentence=f"The answer says no file of the submission supports this step ({rule}).",
                             judge=judge_for(r, rule))
                for item, rule in STEP_RULE.items()]
        c = d()["ct_controls"][r["control_id"]]
        host = d()["pv_systems"].get(r["runs_in"], {}).get("name", r["runs_in"])
        facts = [("control", f"{c['id']} {c['title']}"), ("runs in", f"{r['runs_in']} {host}"),
                 ("test period", f"{long_date(r['period_from'])} to {long_date(r['period_to'])}"),
                 ("files sent", str(len(r["files"]))), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system gives no pass or fail: the tester decides.")}

    @reg(app, "get", "/sufficiency/rules", "get_sufficiency_rules", "Get the evidence sufficiency rules",
         "Read the evidence sufficiency rules RX-ES-1 to RX-ES-5, each with its id, title and words: the procedure, the "
         "performance, the review, the follow-up, and the right system with no pass or fail label. It tests nothing.")
    def get_sufficiency_rules():
        return listing(list(d().get("ct_sufficiency_rules", {}).values()),
                       sentence="The evidence sufficiency rules are RX-ES-1 to RX-ES-5.")

    sid_p = Path(..., description="The evidence submission's id, for example RXES-9401.")

    @reg(app, "get", "/evidence-submissions/{submission_id}/question", "get_sufficiency_question",
         "Get the question of one evidence submission",
         "Read one evidence submission, in one call, with its question. First the submission as sent: the control, the "
         "system it runs in, the test period, and its files, each with its label, title, date, system and words. Then, "
         "under added_by_the_company: the day of the review and the question: the submission's id and control, and "
         "four items (procedure, performance, review, follow-up), each with what is asked and the closed list of the "
         "files by label, each with its words. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_sufficiency_question(submission_id: str = sid_p):
        r = submission_or_404(submission_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/evidence-submissions/{submission_id}/review", "get_sufficiency_review",
         "Get one evidence submission with an answer measured",
         "Read one evidence submission whole, in one call, with an answer to its question measured. The answer is one "
         'JSON object, {"picks": [{"item": "review", "choice": "E3", "quote": "words of that file"}, ...]}, one pick '
         'for each of procedure, performance, review and follow-up; "none" as the choice says no file supports it. '
         "First the submission as sent. Then, under added_by_the_company: the day of the review; the facts the reply "
         "opens with (control, runs in, test period, files sent, status); and measures, one for each rule RX-ES-1 to "
         "RX-ES-4 in order, each with a standing in the words of the marks (placed, check the words, not a choice, no "
         "evidence, outside the period, wrong system), a sentence and a source. The dates and the systems are checked "
         "by the system. The read changes nothing and gives no pass or fail. An answer that is not one JSON object "
         "with a list of picks answers 422. An id the system does not hold answers 404 with the id written out.")
    def get_sufficiency_review(submission_id: str = sid_p,
                               answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                    '[{"item": "review", "choice": "E3", "quote": '
                                                                    '"agree with them"}]}.')):
        return whole(submission_or_404(submission_id), answer)

    draft_operations(app, st, path="/evidence-submissions/{submission_id}/checks", id_name="submission_id",
                     id_example="RXES-9401", record_or_404=submission_or_404, field="check_drafts",
                     label="evidence_sufficiency_checks", what="evidence sufficiency check",
                     list_op="list_evidence_sufficiency_checks", save_op="save_evidence_sufficiency_check",
                     for_whom="tester", marks=MARKS, proposals=PROPOSALS, item_words="a test step",
                     model_name="EvidenceSufficiencyCheck",
                     unchanged="The submission and its files are unchanged; no pass or fail is given.")
