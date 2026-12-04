"""Internal audit, the workpaper review part: the review rules RX-WR-1 to RX-WR-6 and the workpapers put up for review.

Two reads serve Audit Workpaper Review Notes. The question gives a workpaper's passages, labelled, and asks for the
passage that shows each step of the audit method: the objective, the procedure, the sample, the evidence and the
conclusion. The review takes the model's answer and measures each pick: one of the passages or not, and its words in
it or not. It checks the sample against the size the method asks, the documents named against the evidence on file,
and the conclusion against the exceptions the test sheet recorded, and says a step no passage shows is missing.
Nothing here signs a workpaper off.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, join, received_only, worked

MARKS = ("noted", "check the words", "not a choice", "missing step", "short sample", "evidence gap",
         "unsupported conclusion")
PROPOSALS = ("for the reviewer, a pick is missing or not one of the passages: review the workpaper by hand",
             "for the reviewer, check the words a pick rests on, then the notes",
             "for the reviewer, the conclusion does not agree with the exceptions recorded: send it back to the preparer",
             "for the reviewer, a document named as evidence is not on file: ask the preparer for it",
             "for the reviewer, the sample is smaller than the method asks: send it back to the preparer",
             "for the reviewer, a step of the method is missing: ask the preparer to add it",
             "for the reviewer, every step of the method is shown: read the workpaper and decide on sign-off")
DRAFTS = {"note_drafts": "workpaper_review_notes"}
ITEMS = {"objective": ("RX-WR-1", "Objective", "Which passage says what the test sets out to show?"),
         "procedure": ("RX-WR-2", "Procedure", "Which passage says what was done, step by step?"),
         "sample": ("RX-WR-3", "Sample", "Which passage gives the sample tested?"),
         "evidence": ("RX-WR-4", "Evidence", "Which passage names the evidence the test rests on?"),
         "conclusion": ("RX-WR-5", "Conclusion", "Which passage gives the conclusion of the test?")}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def workpaper_or_404(ident: str) -> dict:
        r = d().get("au_workpapers", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("workpaper", ident.strip().upper(),
                            "The internal audit system holds no workpaper with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def question_of(r: dict) -> dict:
        c = d()["ct_controls"][r["control_id"]]
        listed = choices(r["passages"])
        return {"workpaper": r["id"], "control": f"{c['id']} {c['title']}",
                "items": [{"item": i, "ask": f"{ask} Where no passage shows it, answer none.", "choices": listed}
                          for i, (_, _, ask) in ITEMS.items()]}

    def judge_for(r: dict, rule: str):
        def check(p: dict):
            f = p.get("facts", {})
            if rule == "RX-WR-3" and "sample" in f and f["sample"] < r["sample_asked"]:
                return ("short sample", f"{p['label']} gives a sample of {f['sample']}; the method asks at least "
                                        f"{r['sample_asked']} for this control (RX-WR-3).")
            if rule == "RX-WR-4":
                gone = [x for x in f.get("documents", []) if x not in r["evidence_on_file"]]
                if gone:
                    return ("evidence gap", f"{p['label']} names {join(gone)} as evidence, and the file holds only "
                                            f"{join(r['evidence_on_file'])} (RX-WR-4).")
            if rule == "RX-WR-5" and f.get("works") and r["exceptions_recorded"]:
                return ("unsupported conclusion", f"{p['label']} concludes the control operates, and the test sheet "
                                                  f"recorded {r['exceptions_recorded']} exception"
                                                  f"{'s' if r['exceptions_recorded'] != 1 else ''} (RX-WR-5).")
            return None
        return check

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, title, picks, item, r["passages"], r["id"], ok_mark="noted",
                             none_mark="missing step",
                             none_sentence=f"The answer says no passage shows the {title.lower()}: a missing step "
                                           f"({rule}).",
                             judge=judge_for(r, rule))
                for item, (rule, title, _) in ITEMS.items()]
        c = d()["ct_controls"][r["control_id"]]
        area = d()["au_areas"][r["area_id"]]
        facts = [("workpaper", r["id"]), ("area", f"{area['id']} {area['name']}"),
                 ("control", f"{c['id']} {c['title']}, {c['frequency']}"),
                 ("preparer", named(d(), r["preparer_id"])), ("prepared on", long_date(r["prepared_on"])),
                 ("sample the method asks", str(r["sample_asked"])),
                 ("exceptions on the test sheet", str(r["exceptions_recorded"]) if r["exceptions_recorded"] else "none"),
                 ("evidence on file", join(r["evidence_on_file"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system signs nothing off: the reviewer decides.")}

    @reg(app, "get", "/workpaper-review/rules", "get_review_rules", "Get the workpaper review rules",
         "Read the workpaper review rules RX-WR-1 to RX-WR-6, each with its id, title and words: the objective, the "
         "procedure, the sample, the evidence, the conclusion, and that the reviewer signs off. It signs nothing off.")
    def get_review_rules():
        return listing(list(d().get("au_review_rules", {}).values()),
                       sentence="The workpaper review rules are RX-WR-1 to RX-WR-6.")

    wid_p = Path(..., description="The workpaper's id, for example RXWR-9601.")

    @reg(app, "get", "/audit-workpapers/{workpaper_id}/question", "get_audit_workpaper_question",
         "Get the question of one workpaper",
         "Read one workpaper, in one call, with its question. First the workpaper as put up: the area, the control, the "
         "preparer, the day prepared, the sample the method asks, the exceptions on the test sheet, the evidence on "
         "file and its passages, each with its label and words. Then, under added_by_the_company: the day of the review "
         "and the question: the workpaper's id and control, and five items (objective, procedure, sample, evidence, "
         "conclusion), each with what is asked and the closed list of the passages by label, each with its words. The "
         "read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_audit_workpaper_question(workpaper_id: str = wid_p):
        r = workpaper_or_404(workpaper_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/audit-workpapers/{workpaper_id}/review", "get_audit_workpaper_review",
         "Get one workpaper with an answer measured",
         "Read one workpaper whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "sample", "choice": "W3", "quote": "words of that passage"}, ...]}, one pick for '
         'each of objective, procedure, sample, evidence and conclusion; "none" as the choice says no passage shows '
         "it. First the workpaper as put up. Then, under added_by_the_company: the day of the review; the facts the "
         "reply opens with (workpaper, area, control and its frequency, preparer, prepared on, sample the method asks, "
         "exceptions on the test sheet, evidence on file, status); and measures, one for each rule RX-WR-1 to RX-WR-5 in "
         "order, each with a standing in the words of the marks (noted, check the words, not a choice, missing step, "
         "short sample, evidence gap, unsupported conclusion), a sentence and a source. The sample, the evidence and "
         "the conclusion are checked by the system. The read changes nothing and signs nothing off. An answer that is "
         "not one JSON object with a list of picks answers 422. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_audit_workpaper_review(workpaper_id: str = wid_p,
                             answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                  '[{"item": "sample", "choice": "W3", "quote": "25 '
                                                                  'changes picked at random"}]}.')):
        return whole(workpaper_or_404(workpaper_id), answer)

    draft_operations(app, st, path="/audit-workpapers/{workpaper_id}/notes", id_name="workpaper_id", id_example="RXWR-9601",
                     record_or_404=workpaper_or_404, field="note_drafts", label="workpaper_review_notes",
                     what="workpaper review notes", list_op="list_workpaper_review_notes",
                     save_op="save_workpaper_review_notes", for_whom="reviewer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a step of the audit method", model_name="WorkpaperReviewNotes",
                     unchanged="The workpaper is unchanged; nothing is signed off.")
