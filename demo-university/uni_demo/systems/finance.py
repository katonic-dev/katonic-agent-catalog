"""Finance: the fee schedule with the fee rules FE-1 to FE-6 and the student fee accounts, and (in finance_grants) the
research grants with their budgets and spend.

For a fee account the system measures each rule: the fee charged against the schedule, the fee status against the
register, the awards notified against the credits, the bank's payments against those posted, the balance, and any
change of mode. That read changes nothing. The entries on an account, and the changes that write one, are in
finance_ledger.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, reg
from ..seed_common import long_date, usd
from ..seed_finance import SCHEDULE
from ..seed_records import student_of
from .decisions import decision_rules_read
from .shared import draft_operations, join, measure, received_only, worked

KEY = "finance"
TITLE = "Finance"
LINE = ("Student fee accounts with the fee schedule and the fee rules FE-1 to FE-6; research grants with their budgets, "
        "spend and the funders' rules.")

MARKS = ("agrees", "differs", "records disagree", "rules silent", "does not apply")
PROPOSALS = ("for the student finance officer, the rules do not cover it",
             "for the student finance officer, the records disagree",
             "for the student finance officer, a difference to correct",
             "for the student finance officer, the account agrees")
DRAFTS = {"review_drafts": "fee_account_reviews"}

# The parts of the finance system after fee accounts, each a module with install(app, ctx).
from . import finance_enquiries, finance_grants, finance_ledger, finance_proposals, finance_withdrawals  # noqa: E402

PARTS: list = [finance_ledger, finance_grants, finance_enquiries, finance_proposals, finance_withdrawals]


def scheduled_fee(status: str, mode: str) -> float | None:
    full = SCHEDULE.get((status, "full-time"))
    if full is None:
        return None
    return full if mode == "full-time" else full / 2


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The finance system of the simulated university. It holds the fee schedule and the fee rules FE-1 to FE-6, and "
        "each student's fee account for the year with the tuition charged, the credits, the awards notified, the payments "
        "posted, the bank lines received and the balance shown. For an account one read measures every rule, under "
        "added_by_the_university. Beside the accounts it holds the research grants with their approved budgets, the "
        "transactions charged and the funders' rules. The saves are drafts for a named member of staff and change nothing "
        "else. The student finance officer posts a bank payment, credits a notified award, sends a saved reply and "
        "settles a withdrawal, and the student finance manager reverses an entry: each is a change made in the name of a "
        "member of staff the register holds, under the decision rules FDR-1 to FDR-6. Nothing here pays money out."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def acc_or_404(ident: str) -> dict:
        return finance_ledger.account_or_404(d(), ident)

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["fn_fee_rules"][rid]["title"], standing, sentence, source, **facts)

    def fe1(a):
        due = scheduled_fee(a["billed_fee_status"], a["billed_mode"])
        got = a["tuition_charged"]
        on = f"the {a['billed_fee_status']} fee status and {a['billed_mode']} study the account is billed on"
        if got == due:
            return m("FE-1", "agrees", f"{a['id']} is charged {usd(got)}, the schedule's fee for {on}.", a["id"], due=due)
        return m("FE-1", "differs", f"{a['id']} is charged {usd(got)}; the schedule's fee for {on} is {usd(due)}, a "
                                    f"difference of {usd(abs(got - due))}.", a["id"], due=due)

    def fe2(a, stu):
        if stu.get("fee_status") == a["billed_fee_status"]:
            return m("FE-2", "agrees", f"{a['id']} is billed on the {a['billed_fee_status']} fee status, as the register "
                                       f"gives for {a['student_id']}.", a["student_id"])
        return m("FE-2", "records disagree", f"{a['id']} is billed on the {a['billed_fee_status']} fee status, and the "
                                             f"register gives {a['student_id']} the {stu.get('fee_status')} fee status. "
                                             "The two records disagree, and the system does not say which is right.",
                 f"{a['id']}, {a['student_id']}")

    def fe3(a):
        if not a["awards_notified"]:
            return m("FE-3", "does not apply", f"No award is notified for {a['id']} for {a['year']}, so the rule does not "
                                               "apply.", a["id"])
        short = []
        for n in a["awards_notified"]:
            credited = sum(c["amount"] for c in a["credits"] if c["award"] == n["award"])
            if credited != n["amount"]:
                short.append(f"the {n['award']} of {usd(n['amount'])} is credited at {usd(credited)}, "
                             f"{usd(n['amount'] - credited)} short")
        if short:
            return m("FE-3", "differs", f"On {a['id']}, {join(short)}.", a["id"])
        return m("FE-3", "agrees", f"Every award notified for {a['id']} is credited in full: "
                                   f"{join(n['award'] + ' ' + usd(n['amount']) for n in a['awards_notified'])}.", a["id"])

    def fe4(a):
        posted = {p["reference"] for p in a["payments_posted"]}
        missing = [b for b in a["bank_lines"] if b["reference"] not in posted]
        if missing:
            return m("FE-4", "differs", f"{join(b['reference'] + ' for ' + usd(b['amount']) + ', received on ' + long_date(b['received_on']) for b in missing)}: "
                                        f"received by the bank and not posted to {a['id']}.",
                     ", ".join(b["reference"] for b in missing))
        return m("FE-4", "agrees", f"Every payment the bank received for {a['id']} is posted: "
                                   f"{join(b['reference'] + ' ' + usd(b['amount']) for b in a['bank_lines'])}.", a["id"])

    def fe5(a):
        worked_out = round(a["tuition_charged"] - sum(c["amount"] for c in a["credits"]) - sum(
            p["amount"] for p in a["payments_posted"]), 2)
        if worked_out == a["balance_shown"]:
            return m("FE-5", "agrees", f"The balance shown on {a['id']}, {usd(a['balance_shown'])}, is the fee charged "
                                       "less the credits and the payments posted.", a["id"], balance=worked_out)
        return m("FE-5", "differs", f"The balance shown on {a['id']} is {usd(a['balance_shown'])}; the fee charged less the "
                                    f"credits and the payments posted is {usd(worked_out)}.", a["id"], balance=worked_out)

    def fe6(a):
        c = a.get("mode_change")
        if not c:
            return m("FE-6", "does not apply", f"{a['student_id']} has not changed mode of study in {a['year']}, so the rule "
                                               "does not apply.", a["student_id"])
        return m("FE-6", "rules silent", f"{a['student_id']} changed from {c['from']} to {c['to']} study on "
                                         f"{long_date(c['on'])}, partway through {a['year']}. The fee schedule sets one fee "
                                         "for the year and says nothing of a change partway through, so it holds nothing "
                                         "for the case.", a["student_id"])

    def whole(a: dict) -> dict:
        stu = student_of(d(), a["student_id"]) or {}
        measures = [fe1(a), fe2(a, stu), fe3(a), fe4(a), fe5(a), fe6(a)]
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"), ("year", a["year"]),
                 ("billed on", f"{a['billed_fee_status']} fee status, {a['billed_mode']}"),
                 ("balance shown", usd(a["balance_shown"])), ("status:", a["status"])]
        return {**received_only(a, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            student={k: stu.get(k) for k in ("id", "name", "mode", "fee_status")},
            decision_note="This read changes no account and moves no money: the student finance officer decides.")}

    @reg(app, "get", "/fees/rules", "get_fee_rules", "Get the fee rules and the fee schedule",
         "Read the fee rules FE-1 to FE-6, each with its id, title and words, and the fee schedule's full-time fee for "
         "each fee status. It judges no account.")
    def get_fee_rules():
        return listing(list(d().get("fn_fee_rules", {}).values()),
                       schedule=[{"fee_status": s, "mode": mo, "fee": f} for (s, mo), f in SCHEDULE.items()],
                       sentence="The fee rules are FE-1 to FE-6.")

    fee_p = Path(..., description="The fee account's id, for example FEE-5701.")

    @reg(app, "get", "/fees/accounts/{fee_account_id}/review", "get_fee_account_review",
         "Get one fee account with every rule measured",
         "Read one student's fee account for the year whole, in one call, with each of FE-1 to FE-6 measured. First the "
         "account as held: the student, the year, the fee status and mode it is billed on, the tuition charged, the "
         "credits, the awards notified, the payments posted, the bank lines received, the balance shown and any change of "
         "mode. Then, under added_by_the_university: the day of the review; the facts the reply opens with (student, year, "
         "billed on, balance shown, status); the student as the register holds them; and measures, one for each rule with "
         "a standing in the words of the marks (agrees, differs, records disagree, rules silent, does not apply), a "
         "sentence with every amount, and a source. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_fee_account_review(fee_account_id: str = fee_p):
        return whole(acc_or_404(fee_account_id))

    draft_operations(app, st, path="/fees/accounts/{fee_account_id}/reviews", id_name="fee_account_id",
                     id_example="FEE-5701", record_or_404=acc_or_404, field="review_drafts", label="fee_account_reviews",
                     what="fee account review", list_op="list_fee_account_reviews", save_op="save_fee_account_review",
                     for_whom="student finance officer", marks=MARKS, proposals=PROPOSALS, item_words="a fee rule",
                     model_name="FeeAccountReview",
                     unchanged="The fee account is unchanged; nothing is charged, credited, refunded or posted.")

    decision_rules_read(app, st, path="/decisions/rules", op="get_finance_decision_rules",
                        rule_set="fn_decision_rules", of_what="finance")

    for part in PARTS:
        part.install(app, ctx)
    return app
