"""Access security, the dormant account part: the account rules SE-DA-1 to SE-DA-4, the leaver list and the account
checks. One read measures each account of a check: holder has left, no owner, dormant, already disabled or active, with
the proposed action. Nothing here disables an account or changes an owner.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_access_dormant import PERSON_DAYS, SERVICE_DAYS
from ..seed_common import days_between, long_date
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("holder has left", "no owner", "dormant", "already disabled", "active")
PROPOSALS = (
    "for the identity security engineer, raise the disabling of each account marked holder has left with the service "
    "desk",
    "for the identity security engineer, find an owner for each account marked no owner before anything else is done",
    "for the identity security engineer, ask the holder or owner of each account marked dormant whether it is still "
    "needed, then decide",
    "for the identity security engineer, close the check with nothing to do")
DRAFTS = {"check_drafts": "account_check_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def check_or_404(ident: str) -> dict:
        r = d().get("ac_account_checks", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("account check", ident.strip().upper(),
                            "Access security holds no account check with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def leaver(emp) -> dict | None:
        return next((x for x in d().get("ac_leavers", {}).values() if x["employee_id"] == emp), None)

    def measured(acc: dict) -> dict:
        service = acc["kind"] == "service"
        person = named(d(), acc["employee_id"]) if acc["employee_id"] else "no one"
        head = (f"{acc['id']}: {acc['user_name']}, a service account owned by {person}" if service else
                f"{acc['id']}: {acc['user_name']}, held by {person}")
        title = acc["user_name"]
        last = acc["last_sign_in_on"]
        since = days_between(last, today()) if last else None
        ago = "on the day of the review" if since == 0 else f"{plural(since or 0, 'day')} before"
        used = (f"last signed in {long_date(last)}, {ago}" if last else
                f"never signed in, made {long_date(acc['created_on'])}")

        def m(standing, sentence):
            return measure(acc["id"], title, standing, sentence, acc["id"], user_name=acc["user_name"],
                           last_sign_in_on=last or "")

        if not acc["enabled"]:
            return m("already disabled", f"{head}, {used}, is already disabled. Nothing is proposed.")
        gone = leaver(acc["employee_id"]) if acc["employee_id"] else None
        if gone and not service:
            return m("holder has left", f"{head}, who left on {long_date(gone['left_on'])} ({gone['id']}), is still "
                                        f"enabled, {used}. Propose disabling it.")
        if service and (not acc["employee_id"] or gone):
            why = (f"its owner left on {long_date(gone['left_on'])} ({gone['id']})" if gone else
                   "the directory names no owner")
            return m("no owner", f"{head}: {why}. It is enabled, {used}. Find an owner before anything else is done.")
        limit = SERVICE_DAYS if service else PERSON_DAYS
        if last is None:
            age = days_between(acc["created_on"], today())
            if age >= PERSON_DAYS:
                edge = f", exactly the {PERSON_DAYS} days that count" if age == PERSON_DAYS else ""
                return m("dormant", f"{head}, {used}, {plural(age, 'day')} before{edge}: dormant. Propose asking "
                                    "whether it is still needed.")
            return m("active", f"{head}, {used}, {plural(age, 'day')} before, less than {PERSON_DAYS}: new, not "
                               "dormant.")
        if since >= limit:
            kind = "service account" if service else "person's account"
            edge = f", exactly the {limit} days that count for a {kind}" if since == limit else \
                f", {limit} days or more"
            return m("dormant", f"{head}, {used}{edge}: dormant. Propose asking whether it is still needed.")
        return m("active", f"{head}, {used}, within {limit} days: active.")

    def whole(c: dict) -> dict:
        accounts = [d()["ac_accounts"][a] for a in c["account_ids"]]
        measures = [measured(a) for a in accounts]
        measures.sort(key=lambda m: (MARKS.index(m["standing"]), m["item"]))
        facts = [("scope", c["scope"]), ("accounts", str(len(accounts))), ("opened on", long_date(c["opened_on"])),
                 ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system disables no account and changes no owner: the identity security engineer "
                          "decides.")}

    @reg(app, "get", "/account-checks/rules", "get_account_check_rules", "Get the account check rules",
         "Read the account rules SE-DA-1 to SE-DA-4 of the access control standard, each with its id, title and words, "
         "with the days after which a person's or a service account is dormant. It proposes nothing.")
    def get_account_check_rules():
        return listing(list(d().get("ac_account_rules", {}).values()), person_days=PERSON_DAYS,
                       service_days=SERVICE_DAYS,
                       sentence="The account rules are SE-DA-1 to SE-DA-4: dormant at 60 days for a person's account "
                                "and 90 for a service account.")

    cid_p = Path(..., description="The account check's id, for example SEAK-8601.")

    @reg(app, "get", "/account-checks/{check_id}/accounts", "get_account_check_accounts",
         "Get one account check with each account measured",
         "Read one account check whole, in one call, with each account of its scope measured. First the check as held: "
         "its scope and its accounts. Then, under added_by_the_company: the day of the review; the facts the reply opens "
         "with (scope, accounts, opened on, status); and measures, one for each account, the ones to act on first, each "
         "with the account's user name, a standing in the words of the marks (holder has left, no owner, dormant, "
         "already disabled, active), a sentence with the holder or owner, the leaver list where it names them and the "
         "last sign-in, a source and the facts. Exactly 60 days counts for a person's account and exactly 90 for a "
         "service account. The read changes nothing. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_account_check_accounts(check_id: str = cid_p):
        return whole(check_or_404(check_id))

    draft_operations(app, st, path="/account-checks/{check_id}/lists", id_name="check_id", id_example="SEAK-8601",
                     record_or_404=check_or_404, field="check_drafts", label="account_check_lists",
                     what="account check list", list_op="list_account_check_lists",
                     save_op="save_account_check_list", for_whom="identity security engineer", marks=MARKS,
                     proposals=PROPOSALS, item_words="an account", model_name="AccountCheckList",
                     unchanged="The check and its accounts are unchanged; no account is disabled and no owner is "
                               "changed.")
