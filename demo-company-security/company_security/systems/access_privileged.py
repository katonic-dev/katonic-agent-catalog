"""Access security, the privileged access part: the review rules SE-PA-1 to SE-PA-4 and the quarterly privileged access
reviews. One read works out a keep or remove proposal for each assignment of a review's role, for the role's owner to
certify. Nothing here removes an assignment, disables an account or certifies a review.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_access_privileged import NEVER_USED_DAYS, UNUSED_DAYS
from ..seed_common import days_between, long_date
from ..seed_register import department_of, employee_of, named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("propose remove", "owner to confirm", "propose keep")
PROPOSALS = ("for the role's owner, certify the review with the assignments marked propose remove taken away",
             "for the role's owner, confirm each service account's assignment, then certify the review",
             "for the role's owner, certify the review with every assignment kept")
DRAFTS = {"pack_drafts": "review_packs"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def review_or_404(ident: str) -> dict:
        r = d().get("ac_privileged_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("privileged access review", ident.strip().upper(),
                            "Access security holds no privileged access review with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def measured(review: dict, a: dict) -> dict:
        acc = d()["ac_accounts"][a["account_id"]]
        emp = employee_of(d(), acc["employee_id"]) or {}
        dep = department_of(d(), emp.get("department_id")) or {}
        holder = named(d(), acc["employee_id"])
        allowed = [department_of(d(), x)["name"] for x in review["departments_allowed"]]
        head = f"{a['id']}: {acc['user_name']}"
        used = (f"last used {long_date(a['last_used_on'])}, {plural(days_between(a['last_used_on'], today()), 'day')} "
                "before the review" if a["last_used_on"] else "never used")
        title = f"{acc['user_name']}, {holder}" if acc["kind"] != "service" else f"{acc['user_name']}, owned by {holder}"

        def m(standing, sentence):
            return measure(a["id"], title, standing, sentence, f"{a['id']}; {acc['id']}", account=acc["user_name"])

        if acc["kind"] == "service":
            return m("owner to confirm", f"{head}, a service account owned by {holder}, {used}. A service account's "
                                         "assignment is confirmed by its owner each quarter.")
        head += f", held by {holder} of {dep.get('name', 'no department')}, assigned {long_date(a['assigned_on'])}, {used}"
        if dep.get("id") not in review["departments_allowed"]:
            return m("propose remove", f"{head}. {dep.get('name')} is not a department the review names "
                                       f"({join(allowed)}): propose remove.")
        if not a["last_used_on"]:
            age = days_between(a["assigned_on"], today())
            if age > NEVER_USED_DAYS:
                return m("propose remove", f"{head}. Never used and assigned {age} days before, more than 30: propose "
                                           "remove.")
            limit = " Exactly 30 days is not more than 30." if age == NEVER_USED_DAYS else ""
            return m("propose keep", f"{head}. Never used, but assigned only {plural(age, 'day')} before.{limit} Propose keep.")
        idle = days_between(a["last_used_on"], today())
        if idle >= UNUSED_DAYS:
            limit = "exactly the 90 days at which an assignment counts as unused" if idle == UNUSED_DAYS else "90 days or more"
            return m("propose remove", f"{head}, {limit}: propose remove.")
        return m("propose keep", f"{head}, within 90 days. Propose keep.")

    def whole(r: dict) -> dict:
        role = d()["ac_privileged_roles"][r["role_id"]]
        found = sorted((a for a in d().get("ac_privileged_assignments", {}).values() if a["role_id"] == role["id"]),
                       key=lambda a: a["id"])
        measures = [measured(r, a) for a in found]
        facts = [("role", f"{role['id']} {role['name']}, over {role['scope']}"), ("quarter", r["quarter"]),
                 ("role's owner", named(d(), role["owner_id"])),
                 ("departments named", join(department_of(d(), x)["name"] for x in r["departments_allowed"])),
                 ("assignments", str(len(found))), ("opened on", long_date(r["opened_on"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system removes nothing and certifies nothing: the role's owner decides.")}

    @reg(app, "get", "/privileged-reviews/rules", "get_privileged_review_rules", "Get the privileged access review rules",
         "Read the review rules SE-PA-1 to SE-PA-4 of the access control standard, each with its id, title and words, "
         "with the days after which an assignment counts as unused or never used. It proposes nothing.")
    def get_privileged_review_rules():
        return listing(list(d().get("ac_privileged_review_rules", {}).values()), unused_days=UNUSED_DAYS,
                       never_used_days=NEVER_USED_DAYS,
                       sentence="The review rules are SE-PA-1 to SE-PA-4: unused at 90 days, never used after 30.")

    rid_p = Path(..., description="The review's id, for example SEPV-8401.")

    @reg(app, "get", "/privileged-reviews/{review_id}/proposals", "get_privileged_review_proposals",
         "Get one privileged access review with a proposal for each assignment",
         "Read one quarterly privileged access review whole, in one call, with a keep or remove proposal worked out for "
         "each assignment of its role. First the review as held: the role, the quarter and the departments whose people "
         "may hold it. Then, under added_by_the_company: the day of the review; the facts the reply opens with (role, "
         "quarter, role's owner, departments named, assignments, opened on, status); and measures, one for each "
         "assignment, each with the account and its holder, a standing in the words of the marks (propose remove, owner "
         "to confirm, propose keep), a sentence with the holder's department, the day assigned and the last use, a "
         "source and the facts. Exactly 90 days unused counts; exactly 30 days never used does not. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_privileged_review_proposals(review_id: str = rid_p):
        return whole(review_or_404(review_id))

    draft_operations(app, st, path="/privileged-reviews/{review_id}/packs", id_name="review_id",
                     id_example="SEPV-8401", record_or_404=review_or_404, field="pack_drafts", label="review_packs",
                     what="review pack", list_op="list_privileged_review_packs", save_op="save_privileged_review_pack",
                     for_whom="role's owner", marks=MARKS, proposals=PROPOSALS, item_words="a privileged assignment",
                     model_name="PrivilegedReviewPack",
                     unchanged="The review and its assignments are unchanged; nothing is removed and nothing is "
                               "certified.")
