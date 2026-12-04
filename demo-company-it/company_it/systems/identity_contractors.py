"""Identity, the contractor part: the contractor rules IT-CT-1 to IT-CT-4 and the weekly contractor scans, one for each
department that sponsors contractors. One read measures every enabled contractor account the department sponsors.
Nothing here disables or extends an account, or writes to a sponsor.
"""

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, working_day_back, working_days_after
from ..seed_identity import accounts
from ..seed_identity_contractors import ASK_WORKING_DAYS, MONTHS, add_months
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("in order", "ask the sponsor", "disable", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover an account",
             "for the identity administrator, disable the accounts past their end date",
             "for the identity administrator, ask the sponsors",
             "for the identity administrator, every account in order")
DRAFTS = {"review_drafts": "contractor_expiry_reviews"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def scan_or_404(ident: str) -> dict:
        r = d().get("id_contractor_scans", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("contractor scan", ident.strip().upper(),
                            "The identity system holds no contractor scan with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def leaver_record(emp_id) -> dict | None:
        found = sorted((r for r in d().get("id_leaver_records", {}).values() if r["employee_id"] == emp_id),
                       key=lambda r: r["id"])
        return found[0] if found else None

    def account_measure(a: dict) -> dict:
        cid, title, end = a["id"], a["name"], a["ends_on"]
        sponsor = a.get("sponsor_id")
        who = named(d(), sponsor) if sponsor else "no one"
        if not sponsor or sponsor not in d()["rg_employees"]:
            return measure(cid, title, "rules silent", f"{cid} has no sponsor in the register. The rules say an account "
                                                       "has a sponsor who is an employee, and say nothing of one without.",
                           cid)
        lv = leaver_record(sponsor)
        if lv and lv["last_working_day"] < end:
            return measure(cid, title, "rules silent",
                           f"The sponsor of {cid}, {who}, is a leaver: {lv['id']} gives the last working day, "
                           f"{long_date(lv['last_working_day'])}, before the account's end date of {long_date(end)}. The "
                           "rules say an account has a sponsor who is an employee, and say nothing of a sponsor who leaves.",
                           lv["id"], ends_on=end)
        ext = a.get("extension")
        if ext:
            if ext["asked_on"] >= end and today() >= end:
                return measure(cid, title, "disable",
                               f"{cid} ended on {long_date(end)} and is still enabled. The sponsor's extension came on "
                               f"{long_date(ext['asked_on'])}, after the end date, and an account is disabled on its end "
                               "date unless it was extended before then.", cid, ends_on=end)
            limit = add_months(end, MONTHS)
            if ext["to"] > limit:
                return measure(cid, title, "ask the sponsor",
                               f"The extension of {cid} that {who} asked for on {long_date(ext['asked_on'])} runs from "
                               f"{long_date(end)} to {long_date(ext['to'])}, more than {MONTHS} months; an extension is at "
                               f"most {MONTHS} months, to {long_date(limit)}.", cid, ends_on=end, limit=limit)
            length = (f"exactly {MONTHS} months, which is at most {MONTHS} months" if ext["to"] == limit
                      else f"within the {MONTHS} months")
            return measure(cid, title, "in order",
                           f"{who} extended {cid} on {long_date(ext['asked_on'])}, before its end date of {long_date(end)}, "
                           f"to {long_date(ext['to'])}: {length}.", cid, ends_on=ext["to"])
        if today() >= end:
            on = "ends on the day of the review" if today() == end else f"ended on {long_date(end)}"
            return measure(cid, title, "disable", f"{cid} {on} and is still enabled, with no extension on file. An account "
                                                  "is disabled on its end date.", cid, ends_on=end)
        limit = add_months(a["end_date_set_on"], MONTHS)
        if end > limit:
            return measure(cid, title, "ask the sponsor",
                           f"{cid} ends on {long_date(end)}, more than {MONTHS} months after its end date was set on "
                           f"{long_date(a['end_date_set_on'])}; an end date is at most {MONTHS} months ahead, to "
                           f"{long_date(limit)}.", cid, ends_on=end, limit=limit)
        days = working_days_after(today(), end)
        if days <= ASK_WORKING_DAYS:
            exact = (f"exactly {ASK_WORKING_DAYS} working days after the review, which is when the sponsor is asked"
                     if days == ASK_WORKING_DAYS else f"{days} working days after the review")
            return measure(cid, title, "ask the sponsor",
                           f"{cid} ends on {long_date(end)}, {exact}, and no extension is on file. The sponsor, {who}, is "
                           f"asked {ASK_WORKING_DAYS} working days before the end date.", cid, ends_on=end,
                           working_days_left=days)
        ask = working_day_back(date.fromisoformat(end), ASK_WORKING_DAYS)
        return measure(cid, title, "in order", f"{cid} ends on {long_date(end)}, within {MONTHS} months of the day its end "
                                               f"date was set, {long_date(a['end_date_set_on'])}; the sponsor, {who}, is "
                                               f"asked on {long_date(ask)}.", cid, ends_on=end)

    def whole(s: dict) -> dict:
        dep = s["department_id"]
        found = sorted((a for a in accounts(d()) if a.get("kind") == "contractor" and a.get("status") == "enabled"
                        and a.get("department_id") == dep), key=lambda a: a["id"])
        measures = [account_measure(a) for a in found]
        sponsors = sorted({a["sponsor_id"] for a in found if a.get("sponsor_id")})
        facts = [("department", f"{dep} {d()['rg_departments'][dep]['name']}"), ("scanned at", long_time(s["scanned_at"])),
                 ("enabled contractor accounts", str(len(found))),
                 ("sponsors", join(named(d(), e) for e in sponsors)), ("status", s["status"])]
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system disables and extends nothing: the identity administrator decides.")}

    @reg(app, "get", "/contractor-scans/rules", "get_contractor_rules", "Get the contractor rules",
         "Read the contractor rules IT-CT-1 to IT-CT-4, each with its id, title and words and the clause of the IT policy it "
         "comes from, the months an end date or an extension may run, and the working days before the end date the "
         "sponsor is asked. It judges no account.")
    def get_contractor_rules():
        return listing(list(d().get("id_contractor_rules", {}).values()), months_at_most=MONTHS,
                       ask_working_days_before=ASK_WORKING_DAYS, sentence="The contractor rules are IT-CT-1 to IT-CT-4.")

    sid_p = Path(..., description="The contractor scan's id, for example CXS-6701.")

    @reg(app, "get", "/contractor-scans/{contractor_scan_id}/accounts", "get_contractor_scan_accounts",
         "Get one contractor scan with every account measured",
         "Read one contractor scan whole, in one call, with each enabled contractor account the department sponsors "
         "measured against the contractor rules. First the scan as run: the department and when it ran. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (department, scanned at, enabled "
         "contractor accounts, sponsors, status); and measures, one for each account in the order of the account ids, "
         "each with a standing in the words of the marks (in order, ask the sponsor, disable, rules silent), a sentence, "
         "a source and the facts. An account ending exactly 10 working days after the review is for the sponsor to be "
         "asked; an extension of exactly 6 months is at most 6 months. The read changes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_contractor_scan_accounts(contractor_scan_id: str = sid_p):
        return whole(scan_or_404(contractor_scan_id))

    draft_operations(app, st, path="/contractor-scans/{contractor_scan_id}/expiry-reviews", id_name="contractor_scan_id",
                     id_example="CXS-6701", record_or_404=scan_or_404, field="review_drafts",
                     label="contractor_expiry_reviews", what="contractor expiry review",
                     list_op="list_contractor_expiry_reviews", save_op="save_contractor_expiry_review",
                     for_whom="identity administrator", marks=MARKS, proposals=PROPOSALS,
                     item_words="a contractor account the department sponsors", model_name="ContractorExpiryReview",
                     unchanged="The scan and the accounts are unchanged; nothing is disabled or extended, and no sponsor "
                               "is asked.")
