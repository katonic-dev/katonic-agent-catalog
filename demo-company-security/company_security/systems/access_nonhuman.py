"""Access security, the non-human identity part: the identity rules SE-NH-1 to SE-NH-4, the permissions, the app
registrations, AI agents and tokens, and the identity reviews. One read lists each identity of a review with its owner,
its last use and its broad grants: no owner, broad and unused, broad grant, unused or in order. Nothing here revokes a
grant, disables an identity or changes an owner.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_access_nonhuman import UNUSED_DAYS
from ..seed_common import days_between, long_date
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("no owner", "broad and unused", "broad grant", "unused", "in order")
PROPOSALS = (
    "for the identity security engineer, find an owner for each identity marked no owner before anything else is done",
    "for the identity security engineer, propose to the owner of each identity marked broad and unused that its broad "
    "grants are revoked",
    "for the identity security engineer, ask the owner of each identity marked broad grant whether the broad grant is "
    "needed",
    "for the identity security engineer, ask the owner of each identity marked unused whether it is still needed",
    "for the identity security engineer, close the review with every identity in order")
DRAFTS = {"review_drafts": "identity_review_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def review_or_404(ident: str) -> dict:
        r = d().get("ac_identity_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("identity review", ident.strip().upper(),
                            "Access security holds no non-human identity review with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def leaver(emp) -> dict | None:
        return next((x for x in d().get("ac_leavers", {}).values() if x["employee_id"] == emp), None)

    def measured(i: dict) -> dict:
        perms = [d()["ac_permissions"][p] for p in i["permission_ids"]]
        broad = [p for p in perms if p["broad"]]
        grants = join(f"{p['id']} {p['name']}{' (broad)' if p['broad'] else ''}" for p in perms)
        gone = leaver(i["owner_id"]) if i["owner_id"] else None
        owner = (f"owned by {named(d(), i['owner_id'])}, who left on {long_date(gone['left_on'])} ({gone['id']})" if gone
                 else f"owned by {named(d(), i['owner_id'])}" if i["owner_id"] else "with no owner")
        last = i["last_used_on"]
        idle = days_between(last, today()) if last else days_between(i["made_on"], today())
        used = (("used on the day of the review" if idle == 0 else f"last used {long_date(last)}, "
                 f"{plural(idle, 'day')} before") if last else
                f"never used, made {long_date(i['made_on'])}, {plural(idle, 'day')} before")
        unused = idle >= UNUSED_DAYS
        edge = f", exactly the {UNUSED_DAYS} days that count" if idle == UNUSED_DAYS else \
            (f", {UNUSED_DAYS} days or more" if unused else f", within {UNUSED_DAYS} days")
        article = "an" if i["kind"][0] in "aeiouAEIOU" else "a"
        head = f"{i['id']}: {i['name']}, {article} {i['kind']} {owner}, {used}{edge}. Grants: {grants}."

        def m(standing, tail):
            return measure(i["id"], i["name"], standing, f"{head} {tail}", i["id"], kind=i["kind"],
                           broad_grants=len(broad))

        if not i["owner_id"] or gone:
            return m("no owner", "Find an owner before anything else is done.")
        if broad and unused:
            return m("broad and unused", f"Unused with {plural(len(broad), 'broad grant')}: propose to the owner that it "
                                         "is revoked.")
        if broad:
            return m("broad grant", f"{plural(len(broad), 'broad grant')}: ask the owner whether it is needed.")
        if unused:
            return m("unused", "Ask the owner whether it is still needed.")
        return m("in order", "An owner, in use, and no broad grant.")

    def whole(r: dict) -> dict:
        ids = [d()["ac_nonhuman_identities"][x] for x in r["identity_ids"]]
        measures = sorted((measured(i) for i in ids), key=lambda m: (MARKS.index(m["standing"]), m["item"]))
        facts = [("scope", r["scope"]), ("identities", str(len(ids))), ("opened on", long_date(r["opened_on"])),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system revokes no grant, disables no identity and changes no owner: the identity "
                          "security engineer decides, with each owner.")}

    @reg(app, "get", "/identity-reviews/rules", "get_identity_review_rules", "Get the non-human identity rules",
         "Read the identity rules SE-NH-1 to SE-NH-4 of the access control standard, each with its id, title and words, "
         "with the permissions and which are broad, and the days after which an identity is unused. It proposes nothing.")
    def get_identity_review_rules():
        return listing(list(d().get("ac_identity_rules", {}).values()), unused_days=UNUSED_DAYS,
                       permissions=list(d().get("ac_permissions", {}).values()),
                       sentence="The identity rules are SE-NH-1 to SE-NH-4: unused at 90 days.")

    rid_p = Path(..., description="The identity review's id, for example SENR-8801.")

    @reg(app, "get", "/identity-reviews/{review_id}/identities", "get_identity_review_identities",
         "Get one non-human identity review with each identity measured",
         "Read one non-human identity review whole, in one call, with each identity of its scope measured: app "
         "registrations, AI agents or tokens. First the review as held: its scope and its identities. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (scope, identities, opened on, "
         "status); and measures, one for each identity, the ones to act on first, each with its name, a standing in the "
         "words of the marks (no owner, broad and unused, broad grant, unused, in order), a sentence with its owner, its "
         "last use and its grants, broad ones named, a source and the facts. Exactly 90 days unused counts. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_identity_review_identities(review_id: str = rid_p):
        return whole(review_or_404(review_id))

    draft_operations(app, st, path="/identity-reviews/{review_id}/lists", id_name="review_id",
                     id_example="SENR-8801", record_or_404=review_or_404, field="review_drafts",
                     label="identity_review_lists", what="identity review list",
                     list_op="list_identity_review_lists", save_op="save_identity_review_list",
                     for_whom="identity security engineer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a non-human identity", model_name="IdentityReviewList",
                     unchanged="The review and its identities are unchanged; no grant is revoked and no identity is "
                               "disabled.")
