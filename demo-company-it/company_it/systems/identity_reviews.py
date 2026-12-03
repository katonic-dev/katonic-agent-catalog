"""Identity, the access review part: the access review rules IT-RV-1 to IT-RV-6 and the access reviews of the quarter, one
for each sensitive or privileged group. One read measures every account that holds the group. Nothing here removes
access, disables an account or signs a review off.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_identity import account_of, accounts, profile_of
from ..seed_identity_reviews import IT_MANAGER, KEPT_APART, SIGN_IN_DAYS
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("in order", "for the owner", "for the IT manager", "rules silent")
PROPOSALS = ("for the IT compliance lead, the rules do not cover a holding",
             "for the business system owner, decide on the marked holdings",
             "for the IT manager, review the owner's own access",
             "for the business system owner, every holding in order")
DRAFTS = {"preparation_drafts": "access_review_preparations"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def review_or_404(ident: str) -> dict:
        r = d().get("id_access_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("access review", ident.strip().upper(),
                            "The identity system holds no access review with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def memberships() -> list[dict]:
        return [m for k, v in sorted(d().items()) if (k == "id_memberships" or k.startswith("id_memberships_"))
                and isinstance(v, dict) for m in v.values()]

    def group_words(gid: str) -> str:
        return f"{gid} {d()['id_groups'][gid]['name']}"

    def leaver_record(emp_id) -> dict | None:
        found = sorted((r for r in d().get("id_leaver_records", {}).values() if r["employee_id"] == emp_id),
                       key=lambda r: r["id"])
        return found[0] if found else None

    def holds(emp_id: str, gid: str) -> dict | None:
        """The membership by which a person holds a group through any of their accounts."""
        mine = {a["id"] for a in accounts(d()) if a.get("employee_id") == emp_id}
        return next((m for m in memberships() if m["group_id"] == gid and m["account_id"] in mine), None)

    def reasons(a: dict, m: dict, gid: str) -> tuple[list[str], str]:
        """What marks the holding for the owner's decision, and how the holding is given."""
        out = []
        last = a.get("last_sign_in") or a["created_on"]
        days = days_between(last[:10], today())
        if days > SIGN_IN_DAYS:
            out.append(f"{a['id']} last signed in on {long_date(last[:10])}, {days} days before the review")
        elif days == SIGN_IN_DAYS:
            out.append(f"{a['id']} last signed in on {long_date(last[:10])}, exactly {SIGN_IN_DAYS} days before the "
                       f"review, which counts as no sign-in for {SIGN_IN_DAYS} days")
        emp_id = a.get("employee_id")
        lv = leaver_record(emp_id)
        if lv:
            gone = ("; the account is disabled and still holds the group" if a["status"] == "disabled" else "")
            out.append(f"{a['id']} is an account of a leaver: {lv['id']} gives the last working day, "
                       f"{long_date(lv['last_working_day'])}{gone}")
        emp = d()["rg_employees"].get(emp_id or "", {})
        profile = profile_of(emp["department_id"]) if emp else None
        if profile and gid in profile[3] and a["kind"] == "employee":
            given = f"through the role profile {profile[0]} {profile[1]}"
        elif m.get("added_by") == "an approved access request":
            given = ("through " + (f"the approved access request {m['access_request_id']}" if m.get("access_request_id")
                                   else "an approved access request"))
        else:
            given = ""
            where = f"the role profile {profile[0]} {profile[1]}" if profile else "a role profile"
            out.append(f"neither {where} nor an approved access request gives {gid}; the directory shows it "
                       f"added by {m.get('added_by', 'no one on record').replace('an administrator, by hand', 'hand')} "
                       f"on {long_date(m['added_on'])}")
        for pair in KEPT_APART:
            if gid in pair and emp_id:
                other = pair[1] if gid == pair[0] else pair[0]
                both = holds(emp_id, other)
                if both:
                    out.append(f"{named(d(), emp_id)} also holds {group_words(other)} through {both['account_id']}, and "
                               "the two groups are kept apart")
        return out, given

    def holding(a: dict, m: dict, gid: str, owner: str, bsy: dict) -> dict:
        title = a["name"]
        last = a.get("last_sign_in") or a["created_on"]
        days = days_between(last[:10], today())
        seen = f"last signed in on {long_date(last[:10])}" + (
            f", {days} days before the review, within the {SIGN_IN_DAYS} days" if days >= 60 else "")
        if a["kind"] == "service":
            owner_of = f", owned by {named(d(), a['owner_id'])}" if a.get("owner_id") else ""
            return measure(a["id"], title, "rules silent",
                           f"{a['id']} is a service account{owner_of}, and holds {group_words(gid)}. The rules are written "
                           "for the account of a person: a service account has no role profile, and the rules say nothing "
                           "of one holding a sensitive group.", m["id"])
        out, given = reasons(a, m, gid)
        why = "; ".join(out)
        if a.get("employee_id") == owner:
            if owner == IT_MANAGER:
                return measure(a["id"], title, "rules silent",
                               f"{a['id']} is an account of {named(d(), owner)}, who owns {bsy['id']} {bsy['name']} and is the IT "
                               "manager. The rules have the IT manager review an owner's own access, and say nothing of "
                               "who reviews it when the owner is the IT manager." + (f" Also: {why}." if why else ""),
                               m["id"])
            return measure(a["id"], title, "for the IT manager",
                           f"{a['id']} is an account of {named(d(), owner)}, the owner of {bsy['id']} {bsy['name']}. The owner does not "
                           "review their own access: the IT manager does." + (f" Also: {why}." if why else ""), m["id"])
        if out:
            return measure(a["id"], title, "for the owner", f"{why[0].upper()}{why[1:]}.", m["id"],
                           reasons=len(out))
        return measure(a["id"], title, "in order", f"{a['id']} holds {gid} {given}, and {seen}.", m["id"])

    def whole(r: dict) -> dict:
        gid = r["group_id"]
        group = d()["id_groups"][gid]
        bsy = d()["id_business_systems"][group["business_system_id"]]
        owner = bsy["owner_id"]
        held = sorted(((account_of(d(), m["account_id"]), m) for m in memberships() if m["group_id"] == gid),
                      key=lambda x: x[0]["id"])
        measures = [holding(a, m, gid, owner, bsy) for a, m in held]
        facts = [("group", f"{group_words(gid)} ({group['sensitivity']})"),
                 ("business system", f"{bsy['id']} {bsy['name']}"), ("owner", named(d(), owner)),
                 ("quarter", r["quarter"]), ("opened on", long_date(r["opened_on"])), ("due by", long_date(r["due_by"])),
                 ("accounts holding the group", str(len(held))), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, owner_id=owner,
            decision_note="The system removes no access and signs nothing off: the business system owner decides.")}

    @reg(app, "get", "/access-reviews/rules", "get_access_review_rules", "Get the access review rules",
         "Read the access review rules IT-RV-1 to IT-RV-6, each with its id, title and words and the clause of the IT "
         "policy it comes from, the days without a sign-in after which an account is marked, and the pairs of groups kept "
         "apart. It judges no review.")
    def get_access_review_rules():
        return listing(list(d().get("id_review_rules", {}).values()), no_sign_in_days=SIGN_IN_DAYS,
                       kept_apart=[list(p) for p in KEPT_APART],
                       sentence="The access review rules are IT-RV-1 to IT-RV-6.")

    rid_p = Path(..., description="The access review's id, for example UAR-6401.")

    @reg(app, "get", "/access-reviews/{access_review_id}/holdings", "get_access_review_holdings",
         "Get one access review with every holding measured",
         "Read one access review whole, in one call, with each account that holds the group measured against the access "
         "review rules. First the review as opened: the group, the quarter, the day it opened and the day it is due. Then, "
         "under added_by_the_company: the day of the review; the facts the reply opens with (group, business system, "
         "owner, quarter, opened on, due by, accounts holding the group, status); the owner's id; and measures, one for "
         "each account that holds the group, in the order of the account ids, each with a standing in the words of the "
         "marks (in order, for the owner, for the IT manager, rules silent), a sentence, the membership it "
         "comes from and the facts. An account last signed in exactly 90 days before the review counts as no sign-in for "
         "90 days. The read removes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_access_review_holdings(access_review_id: str = rid_p):
        return whole(review_or_404(access_review_id))

    draft_operations(app, st, path="/access-reviews/{access_review_id}/preparations", id_name="access_review_id",
                     id_example="UAR-6401", record_or_404=review_or_404, field="preparation_drafts",
                     label="access_review_preparations", what="access review preparation",
                     list_op="list_access_review_preparations", save_op="save_access_review_preparation",
                     for_whom="business system owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="an account that holds the group", model_name="AccessReviewPreparation",
                     unchanged="The access review, the accounts and the groups are unchanged; no access is removed and "
                               "nothing is signed off.")
