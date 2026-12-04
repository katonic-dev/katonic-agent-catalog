"""Identity, the reset part: the reset rules IT-CR-1 to IT-CR-6 and the credential reset requests. One read measures
every rule for one request. Nothing here resets a password, sets up a sign-in method or unlocks an account.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_identity import account_of, memberships_of
from ..seed_identity_resets import APPROVED_METHODS, INSIDE, STOPGAP_DAYS
from ..seed_register import employee_of, named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("met", "not met", "missing", "rules silent", "does not apply")
PROPOSALS = ("for the service desk lead, the rules do not cover it",
             "for the service desk analyst, no reset while a rule is not met",
             "for the service desk analyst, complete what is missing before any reset",
             "for the service desk analyst, every rule met")
DRAFTS = {"check_drafts": "reset_request_checks"}
PRIVILEGED = ("GRP-60", "GRP-61", "GRP-62", "GRP-63", "GRP-64")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("id_reset_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("credential reset request", ident.strip().upper(),
                            "The identity system holds no credential reset request with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["id_reset_rules"][rid]["title"], standing, sentence, source, **facts)

    def kind_words(a: dict) -> str:
        return {"employee": "an employee account", "admin": "an admin account", "service": "a service account",
                "contractor": "a contractor account"}.get(a.get("kind"), "an account")

    def is_admin(a: dict) -> bool:
        return a.get("kind") == "admin" or any(mm["group_id"] in PRIVILEGED for mm in memberships_of(d(), a["id"]))

    def cr1(r, a):
        if a is None:
            return m("IT-CR-1", "not met", f"The directory holds no account {r['account_id']}, the account the request "
                                           "names.", r["id"])
        if a.get("status") != "enabled":
            return m("IT-CR-1", "not met", f"{a['id']} is {a['status']}, so it is not an enabled account.", a["id"])
        if a.get("kind") == "service":
            if a.get("owner_id") == r["request_for"]:
                return m("IT-CR-1", "met", f"{a['id']} {a['name']} is {kind_words(a)} the directory holds, enabled, owned "
                                           f"by {named(d(), a['owner_id'])}, the person the request is for.", a["id"])
            return m("IT-CR-1", "not met", f"{a['id']} is owned by {named(d(), a.get('owner_id'))}, not by "
                                           f"{named(d(), r['request_for'])}, the person the request is for.", a["id"])
        if a.get("employee_id") != r["request_for"]:
            return m("IT-CR-1", "not met", f"{a['id']} belongs to {named(d(), a.get('employee_id'))}, not to "
                                           f"{named(d(), r['request_for'])}, the person the request is for.", a["id"])
        return m("IT-CR-1", "met", f"{a['id']} is {kind_words(a)} the directory holds, enabled, of "
                                   f"{named(d(), a['employee_id'])}, the person the request is for.", a["id"])

    def cr2(r, a):
        asker = r["requested_by"]
        if a is not None and a.get("kind") == "service":
            return m("IT-CR-2", "rules silent", f"The request comes from {named(d(), asker)}. The reset rules speak of an "
                                                f"account holder and the holder's line manager. {a['id']} is a service "
                                                "account with an owner and no holder, so the rules hold nothing for who "
                                                "may ask.", r["id"])
        holder = r["request_for"]
        if asker == holder:
            return m("IT-CR-2", "met", f"The request comes from {named(d(), asker)}, the account holder.", r["id"])
        manager = (employee_of(d(), holder) or {}).get("manager_id")
        if asker == manager:
            return m("IT-CR-2", "met", f"The request comes from {named(d(), asker)}, the line manager of "
                                       f"{named(d(), holder)}, on the holder's behalf.", r["id"])
        return m("IT-CR-2", "not met", f"The request comes from {named(d(), asker)}, who is neither the account holder, "
                                       f"{named(d(), holder)}, nor the holder's line manager, {named(d(), manager)}.",
                 r["id"])

    def cr3(r):
        c = r.get("confirmation")
        if not c:
            return m("IT-CR-3", "missing", f"No confirmation of the person is on {r['id']}.", r["id"])
        if c["method"] in APPROVED_METHODS:
            return m("IT-CR-3", "met", f"{named(d(), c['by'])} confirmed the person by {c['method']}, on "
                                       f"{long_time(c['at'])}, one of the three methods the rules allow.", r["id"])
        return m("IT-CR-3", "not met", f"{named(d(), c['by'])} confirmed the person by {c['method']}, on "
                                       f"{long_time(c['at'])}, which the rules never accept: the three methods are a "
                                       "prompt in the registered authenticator app, a video call with the photo identity "
                                       "card on the staff register, or a recorded call with the line manager.", r["id"])

    def cr4(r):
        to = r["deliver_to"]
        if to in INSIDE:
            return m("IT-CR-4", "met", f"The new password is to go to {to}.", r["id"])
        return m("IT-CR-4", "not met", f"The request asks for the new password to go to {to}, which is not the account "
                                       "holder in the call or through the sign-in page.", r["id"])

    def cr5(r, a):
        if a is None or not is_admin(a):
            return m("IT-CR-5", "does not apply", f"{r['account_id']} is not an admin account, so no second analyst is "
                                                  "needed.", r["account_id"])
        second = r.get("second_confirmation")
        if second:
            return m("IT-CR-5", "met", f"{a['id']} is an admin account, and a second analyst, {named(d(), second['by'])}, "
                                       f"confirmed the person as well on {long_time(second['at'])}.", r["id"])
        return m("IT-CR-5", "missing", f"{a['id']} is an admin account, and no second analyst's confirmation is on "
                                       f"{r['id']}.", r["id"])

    def cr6(r):
        days = r.get("stopgap_days")
        if r["asked_for"] == "password reset" or days is None:
            return m("IT-CR-6", "does not apply", f"{r['id']} asks for a {r['asked_for']} and no text message, so the "
                                                  "stopgap rule does not reach it.", r["id"])
        if days == STOPGAP_DAYS:
            return m("IT-CR-6", "met", f"{r['id']} asks for a text message as a stopgap for {days} days, exactly the most "
                                       f"of {STOPGAP_DAYS} days, which keeps to it.", r["id"], days=days)
        if days < STOPGAP_DAYS:
            return m("IT-CR-6", "met", f"{r['id']} asks for a text message as a stopgap for {plural(days, 'day')}, within "
                                       f"the most of {STOPGAP_DAYS} days.", r["id"], days=days)
        return m("IT-CR-6", "not met", f"{r['id']} asks for a text message as a stopgap for {days} days, "
                                       f"{plural(days - STOPGAP_DAYS, 'day')} more than the most of {STOPGAP_DAYS} days.",
                 r["id"], days=days)

    def whole(r: dict) -> dict:
        a = account_of(d(), r["account_id"])
        measures = [cr1(r, a), cr2(r, a), cr3(r), cr4(r), cr5(r, a), cr6(r)]
        account_words = (f"{a['id']} {a['name']}, {kind_words(a)}, {a['status']}" if a else f"{r['account_id']}, not held")
        facts = [("account", account_words), ("for", named(d(), r["request_for"])),
                 ("asked by", named(d(), r["requested_by"])), ("asked for", r["asked_for"]), ("came in by", r["came_in"]),
                 ("received", long_time(r["received_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            account=a, waited_in_days=days_between(r["received_at"], st.settings.company_today.isoformat()),
            decision_note="The system resets nothing and unlocks nothing: the service desk analyst decides.")}

    @reg(app, "get", "/reset-requests/rules", "get_reset_rules", "Get the reset rules",
         "Read the reset rules IT-CR-1 to IT-CR-6, each with its id, title and words and the clause of the IT policy it "
         "comes from, the three methods of confirming a person the rules allow, and the most days a text message may be a "
         "stopgap. It judges no request.")
    def get_reset_rules():
        return listing(list(d().get("id_reset_rules", {}).values()), approved_methods=list(APPROVED_METHODS),
                       stopgap_days_at_most=STOPGAP_DAYS, sentence="The reset rules are IT-CR-1 to IT-CR-6.")

    rid_p = Path(..., description="The credential reset request's id, for example PWR-5001.")

    @reg(app, "get", "/reset-requests/{reset_request_id}/review", "get_reset_request_review",
         "Get one credential reset request with every rule measured",
         "Read one credential reset request whole, in one call, with each of IT-CR-1 to IT-CR-6 measured. First the request "
         "as logged: the account, who it is for, who asked and how it came in, what was asked for, any stopgap days, where "
         "the new password is to go, how the person was confirmed and by whom, any second confirmation, the requester's own "
         "words and the status. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(account, for, asked by, asked for, came in by, received, status); the account as the directory holds it; and "
         "measures, one for each rule with a standing in the words of the marks (met, not met, missing, rules silent, does "
         "not apply), a sentence, a source and the facts. A stopgap of exactly 30 days keeps to the most. The read resets "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_reset_request_review(reset_request_id: str = rid_p):
        return whole(request_or_404(reset_request_id))

    draft_operations(app, st, path="/reset-requests/{reset_request_id}/checks", id_name="reset_request_id",
                     id_example="PWR-5001", record_or_404=request_or_404, field="check_drafts",
                     label="reset_request_checks", what="reset request check", list_op="list_reset_request_checks",
                     save_op="save_reset_request_check", for_whom="service desk analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="a reset rule", model_name="ResetRequestCheck",
                     unchanged="The reset request and the account are unchanged; nothing is reset or unlocked.")
