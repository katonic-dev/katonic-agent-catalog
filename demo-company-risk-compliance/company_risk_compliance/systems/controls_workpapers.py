"""Control testing, the workpaper part: the attributes of the three-way match test RX-WP-1 to RX-WP-5 and the workpapers
of the invoices sampled.

Two reads serve Control Test Workpaper Preparation. The question gives a workpaper's sample and the passages of its
evidence files, labelled, and asks for each attribute the passage that shows it. The review takes the model's answer,
one passage or none for each attribute with the words it rests on, and measures each pick: one of the passages or not,
its words in that passage or not, and the file dated within the test period or not. Nothing here passes or fails a
control.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, received_only, worked

MARKS = ("filled", "outside the period", "check the words", "not a choice", "possible exception")
PROPOSALS = ("for the control tester, a pick is missing or not one of the passages: fill the workpaper by hand",
             "for the control tester, check the words a pick rests on, then the workpaper",
             "for the control tester, evidence is dated outside the test period: find evidence of the period",
             "for the control tester, an attribute has no evidence: follow up the possible exception",
             "for the control tester, every attribute has its evidence: check each and conclude the test")
DRAFTS = {"workpaper_drafts": "test_workpapers"}
ITEMS = {"approval": ("RX-WP-1", "Order approved", "that the purchase order was approved before the invoice"),
         "receipt": ("RX-WP-2", "Goods received", "that the quantity of the order was received"),
         "price": ("RX-WP-3", "Price agrees", "that the invoice price agrees to the purchase order"),
         "release": ("RX-WP-4", "Payment released after the match", "that the payment was released after the match")}
ASKS = {"approval": "Which passage shows that the purchase order was approved before the invoice?",
        "receipt": "Which passage shows that the quantity of the order was received?",
        "price": "Which passage shows that the invoice price agrees to the price of the purchase order?",
        "release": "Which passage shows that the payment was released after the three-way match was cleared?"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def workpaper_or_404(ident: str) -> dict:
        r = d().get("ct_workpapers", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("workpaper", ident.strip().upper(),
                            "The control testing system holds no workpaper with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def passages(r: dict) -> list:
        return [{**p, "where": f"{p['file']}, dated {long_date(p['dated'])}"} for p in r["passages"]]

    def question_of(r: dict) -> dict:
        listed = choices(r["passages"])
        return {"workpaper": r["id"], "sample": r["sample"],
                "items": [{"item": i, "ask": ASKS[i] + " Where no passage shows it, answer none.", "choices": listed}
                          for i in ITEMS]}

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)

        def judge(p: dict):
            if not (r["period_from"] <= p["dated"] <= r["period_to"]):
                return ("outside the period",
                        f"{p['label']}, {p['file']}, is dated {long_date(p['dated'])}, outside the test period "
                        f"{long_date(r['period_from'])} to {long_date(r['period_to'])}, so it does not count (RX-WP-5).")
            return None

        rows = [measure_pick(rule, title, picks, item, passages(r), r["id"], ok_mark="filled", judge=judge,
                             none_mark="possible exception",
                             none_sentence=f"The answer says that no passage of the evidence shows {words}. It is a "
                                           "possible exception for the control tester (RX-WP-5).")
                for item, (rule, title, words) in ITEMS.items()]
        facts = [("control", "RXC-1 Three-way match before a supplier invoice is paid"), ("test", r["test_id"]),
                 ("sample", r["sample"]),
                 ("period tested", f"{long_date(r['period_from'])} to {long_date(r['period_to'])}"),
                 ("evidence passages", str(len(r["passages"]))), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system passes and fails nothing: the control tester concludes the test.")}

    @reg(app, "get", "/workpapers/rules", "get_workpaper_rules", "Get the attributes of the three-way match test",
         "Read the attributes of the three-way match test RX-WP-1 to RX-WP-4 and the rule on the evidence RX-WP-5, each "
         "with its id, title and words. It judges no workpaper.")
    def get_workpaper_rules():
        return listing(list(d().get("ct_workpaper_rules", {}).values()),
                       sentence="The attributes are RX-WP-1 to RX-WP-4, and RX-WP-5 is the rule on the evidence.")

    wid_p = Path(..., description="The workpaper's id, for example RXP-6101.")

    @reg(app, "get", "/workpapers/{workpaper_id}/question", "get_workpaper_question",
         "Get the workpaper question of one sampled invoice",
         "Read one workpaper of the three-way match test, in one call, with its question. First the workpaper as "
         "opened: the test, the control, the invoice sampled, the test period and the passages of its evidence files, "
         "each with its label, file, date and words. Then, under added_by_the_company: the day of the review and the "
         "question: the workpaper's id and sample, and four items (approval, receipt, price, release), each with what "
         "is asked and the closed list of the passages by label, each with its words. The question names no person. "
         "The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_workpaper_question(workpaper_id: str = wid_p):
        r = workpaper_or_404(workpaper_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/workpapers/{workpaper_id}/review", "get_workpaper_review",
         "Get one workpaper with an answer measured",
         "Read one workpaper whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "price", "choice": "F3", "quote": "words of that passage"}, ...]}, one pick for '
         'each of approval, receipt, price and release; "none" as the choice says no passage shows it. First the '
         "workpaper as opened. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(control, test, sample, period tested, evidence passages, status); and measures, one for each attribute "
         "RX-WP-1 to RX-WP-4 in order, each with a standing in the words of the marks (filled, outside the period, check "
         "the words, not a choice, possible exception), a sentence and a source. A pick is filled only when it is one of "
         "the passages, its words stand in that passage as whole words and its file is dated within the test period. The "
         "read changes nothing. An answer that is not one JSON object with a list of picks answers 422. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_workpaper_review(workpaper_id: str = wid_p,
                             answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                  '[{"item": "price", "choice": "F3", "quote": "the '
                                                                  'price of purchase order 7710"}]}.')):
        return whole(workpaper_or_404(workpaper_id), answer)

    draft_operations(app, st, path="/workpapers/{workpaper_id}/drafts", id_name="workpaper_id", id_example="RXP-6101",
                     record_or_404=workpaper_or_404, field="workpaper_drafts", label="test_workpapers",
                     what="test workpaper", list_op="list_test_workpapers", save_op="save_test_workpaper",
                     for_whom="control tester", marks=MARKS, proposals=PROPOSALS,
                     item_words="an attribute of the test", model_name="TestWorkpaper",
                     unchanged="The workpaper and the evidence are unchanged; no control is passed or failed.")
