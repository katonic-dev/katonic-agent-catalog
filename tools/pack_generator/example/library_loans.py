"""Document library, the loans part: the loan rules ZZ-LN-1 and ZZ-LN-2 and the loan checks, the monthly look at one
shelf. One read measures every loan a check found. Nothing here calls a document back or reminds anyone.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_library_loans import DAYS
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("call back", "remind first", "on time")
PROPOSALS = ("for the records keeper, call back the documents marked call back",
             "for the records keeper, remind the borrowers first",
             "for the records keeper, no document to call back")
DRAFTS = {"list_drafts": "call_back_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def check_or_404(ident: str) -> dict:
        c = d().get("lb_loan_checks", {}).get(ident.strip().upper())
        if c is None:
            raise not_found("loan check", ident.strip().upper(),
                            "The document library holds no loan check with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return c

    def today() -> str:
        return st.settings.company_today.isoformat()

    def loan_measure(loan: dict) -> dict:
        days = days_between(loan["lent_on"], today())
        lent = (f"Lent to {named(d(), loan['borrower_id'])} on {long_date(loan['lent_on'])}, {plural(days, 'day')} before "
                "the review")

        def m(standing, sentence):
            return measure(loan["id"], loan["title"], standing, sentence, loan["id"], days_on_loan=days)

        if days <= DAYS:
            limit = (f", exactly the {DAYS} days, which is still within the {DAYS} days" if days == DAYS
                     else f", within the {DAYS} days")
            return m("on time", f"{lent}{limit}.")
        reminded = loan.get("reminded_on")
        if not reminded:
            return m("remind first", f"{lent}, past the {DAYS} days, and no reminder to the borrower is on file.")
        return m("call back", f"{lent}, past the {DAYS} days. The borrower was reminded on {long_date(reminded)}.")

    def whole(c: dict) -> dict:
        shelf = d()["lb_shelves"][c["shelf_id"]]
        loans = [d()["lb_loans"][i] for i in c["loans_found"] if i in d()["lb_loans"]]
        measures = [loan_measure(loan) for loan in loans]
        back = [m for m in measures if m["standing"] == "call back"]
        facts = [("shelf", f"{shelf['id']} {shelf['name']}"), ("keeper", named(d(), shelf["keeper_id"])),
                 ("checked on", long_date(c["checked_on"])), ("loans the check found", str(len(loans))),
                 ("documents marked call back", str(len(back)) if back else "none"), ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, shelf=shelf,
            decision_note="The system calls no document back and reminds no one: the records keeper decides.")}

    @reg(app, "get", "/loans/rules", "get_loan_rules", "Get the loan rules",
         "Read the loan rules ZZ-LN-1 and ZZ-LN-2, each with its id, title and words, and the days a loan may last. It "
         "judges no loan.")
    def get_loan_rules():
        return listing(list(d().get("lb_loan_rules", {}).values()), days_a_loan_may_last=DAYS,
                       sentence=f"The loan rules are ZZ-LN-1 and ZZ-LN-2. A document on loan is due back {DAYS} days "
                                "after it was lent, and is called back only after its borrower has been reminded.")

    cid_p = Path(..., description="The loan check's id, for example ZZC-7001.")

    @reg(app, "get", "/loan-checks/{loan_check_id}/review", "get_loan_check_review",
         "Get one loan check with every loan it found measured",
         "Read one loan check whole, in one call, with each loan it found measured against the loan rules. First the "
         "check as made: the shelf, the day of the check and the loans it found. Then, under added_by_the_company: the "
         "day of the review; the facts the reply opens with (shelf, keeper, checked on, loans the check found, documents "
         "marked call back, status); the shelf; and measures, one for each loan in the check's order, with the "
         "document's title, a standing in the words of the marks (call back, remind first, on time), a sentence with the "
         "days on loan, a source and the facts. A document lent exactly 30 days before is still within the 30 days. The "
         "read calls nothing back. An id the system does not hold answers 404 with the id written out.")
    def get_loan_check_review(loan_check_id: str = cid_p):
        return whole(check_or_404(loan_check_id))

    draft_operations(app, st, path="/loan-checks/{loan_check_id}/lists", id_name="loan_check_id",
                     id_example="ZZC-7001", record_or_404=check_or_404, field="list_drafts", label="call_back_lists",
                     what="call back list", list_op="list_call_back_lists", save_op="save_call_back_list",
                     for_whom="records keeper", marks=MARKS, proposals=PROPOSALS, item_words="a loan",
                     model_name="CallBackList",
                     unchanged="The check and the loans are unchanged; no document is called back and no one is reminded.")
