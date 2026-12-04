"""Finance, the withdrawals part: the withdrawal fee rules WFR-1 to WFR-3, the terms and the withdrawals. One read sets
out a withdrawal's fee liability, the fee owed or the refund, and any award to return. Nothing here changes an account
or pays a refund: the student finance officer decides.
"""

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, usd
from ..seed_records import student_of
from ..seed_withdrawals import FREE_DAYS
from .shared import draft_operations, measure, received_only, worked

MARKS = ("liable", "no liability", "fee owed", "refund due", "settled", "award to return", "no award to return",
         "cannot tell")
PROPOSALS = ("for the student finance officer, a withdrawal day to confirm",
             "for the student finance officer, a refund to consider",
             "for the student finance officer, a fee owed to confirm",
             "for the student finance officer, the account settled")
DRAFTS = {"check_drafts": "withdrawal_fee_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def wdl_or_404(ident: str) -> dict:
        w = d().get("fn_withdrawals", {}).get(ident.strip().upper())
        if w is None:
            raise not_found("withdrawal", ident.strip().upper(),
                            "The finance system holds no withdrawal with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return w

    def m(rid, standing, sentence, source):
        return measure(rid, d()["fn_withdrawal_rules"][rid]["title"], standing, sentence, source)

    def terms() -> list:
        return d()["fn_terms"]

    def term_of(day: str):
        return next(((t["term"], t["first_day"], t["share_owed"]) for t in terms()
                     if t["first_day"] <= day <= t["last_day"]), None)

    def begun(term: str, day: str) -> bool:
        return next(t["first_day"] for t in terms() if t["term"] == term) <= day

    def whole(w: dict) -> dict:
        stu = student_of(d(), w["student_id"]) or {}
        fee, on = w["fee_for_the_year"], w["withdrew_on"]
        paid = sum(p["amount"] for p in w["payments_posted"])
        if on is None:
            measures = [m("WFR-1", "cannot tell", "The registry records no last day of attendance, so the day of "
                                                  "withdrawal and the liability cannot be told.", w["id"]),
                        m("WFR-2", "cannot tell", f"Payments of {usd(paid)} are posted; without the liability, the fee "
                                                  "owed or the refund cannot be told.", w["id"])]
        else:
            free_until = (date.fromisoformat(terms()[0]["first_day"]) + timedelta(days=FREE_DAYS - 1)).isoformat()
            if on <= free_until:
                liability = 0.0
                day_n = (date.fromisoformat(on) - date.fromisoformat(terms()[0]["first_day"])).days + 1
                one = m("WFR-1", "no liability", f"The student withdrew on {long_date(on)}, day {day_n} of the autumn "
                                                 f"term, on or before day {FREE_DAYS}, so none of the year's fee of "
                                                 f"{usd(fee)} is owed.", w["id"])
            else:
                term, _, share = term_of(on) or (None, None, 1.0)
                liability = round(fee * share, 2)
                one = m("WFR-1", "liable", f"The student withdrew on {long_date(on)}, in the {term}, so {int(share * 100)}% "
                                           f"of the year's fee of {usd(fee)} is owed: {usd(liability)}.", w["id"])
            counted = [a for a in w["awards_credited"] if begun(a["term"], on)]
            credit = sum(a["amount"] for a in counted)
            net = round(liability - paid - credit, 2)
            parts = f"A liability of {usd(liability)} less payments of {usd(paid)}" + (
                f" and awards of {usd(credit)} for terms begun" if counted else "")
            if net > 0:
                two = m("WFR-2", "fee owed", f"{parts} leaves {usd(net)} owed. No account is changed.", w["id"])
            elif net < 0:
                two = m("WFR-2", "refund due", f"{parts} leaves {usd(-net)} paid over, a refund for the student finance "
                                               "officer to consider. No refund is paid.", w["id"])
            else:
                two = m("WFR-2", "settled", f"{parts} leaves exactly zero, so the account is settled.", w["id"])
            measures = [one, two]
        later = [a for a in w["awards_credited"] if on is None or not begun(a["term"], on)]
        if on is None and w["awards_credited"]:
            three = m("WFR-3", "cannot tell", "Without the day of withdrawal, whether an award is for a later term "
                                              "cannot be told.", w["id"])
        elif later:
            three = m("WFR-3", "award to return", "; ".join(f"{a['award']} of {usd(a['amount'])} for the {a['term']}, "
                                                            "which had not begun, is returned to the award in full"
                                                            for a in later) + ". No award is changed.", w["id"])
        else:
            three = m("WFR-3", "no award to return", "No award is credited for a term that had not begun." if
                      w["awards_credited"] else "No award is credited to the account.", w["id"])
        measures.append(three)
        facts = [("student", f"{w['student_id']} {stu.get('name')}"), ("year", w["year"]),
                 ("billed", f"{w['billed_fee_status']} {w['billed_mode']}, {usd(fee)}"),
                 ("withdrew", long_date(on) if on else "not recorded"), ("status:", w["status"])]
        return {**received_only(w, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            terms=terms(),
            decision_note="The system changes no account and pays no refund: the student finance officer decides.")}

    @reg(app, "get", "/withdrawals/rules", "get_withdrawal_fee_rules", "Get the withdrawal fee rules",
         "Read the withdrawal fee rules WFR-1 to WFR-3, each with its id, title and words. It judges no withdrawal.")
    def get_withdrawal_fee_rules():
        return listing(list(d().get("fn_withdrawal_rules", {}).values()),
                       sentence="The withdrawal fee rules are WFR-1 to WFR-3.")

    wdl_p = Path(..., description="The withdrawal's id, for example WDL-7801.")

    @reg(app, "get", "/withdrawals/{withdrawal_id}/review", "get_withdrawal_fee_review",
         "Get one withdrawal with its fee liability worked out",
         "Read one withdrawal whole, in one call. First the withdrawal as held: the student, the year, the fee status and "
         "mode billed, the fee for the year, the day the student withdrew, the payments posted and the awards credited "
         "with their terms. Then, under added_by_the_university: the day of the review; the facts the reply opens with "
         "(student, year, billed, withdrew, status); the terms; and measures, one for each rule WFR-1 to WFR-3 in order, "
         "each with a standing in the words of the marks (liable, no liability or cannot tell for WFR-1; fee owed, refund "
         "due, settled or cannot tell for WFR-2; award to return, no award to return or cannot tell for WFR-3), a "
         "sentence with every day and amount, and a source. A withdrawal on the 14th day of the autumn term carries no "
         "fee. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_withdrawal_fee_review(withdrawal_id: str = wdl_p):
        return whole(wdl_or_404(withdrawal_id))

    draft_operations(app, st, path="/withdrawals/{withdrawal_id}/checks", id_name="withdrawal_id",
                     id_example="WDL-7801", record_or_404=wdl_or_404, field="check_drafts", label="withdrawal_fee_checks",
                     what="withdrawal fee liability check", list_op="list_withdrawal_fee_checks",
                     save_op="save_withdrawal_fee_check", for_whom="student finance officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a withdrawal fee rule", model_name="WithdrawalFeeCheck",
                     unchanged="The account is unchanged; no charge is changed and no refund is paid.")
