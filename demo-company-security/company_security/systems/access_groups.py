"""Access security, the group change part: the group change rules SE-GC-1 to SE-GC-4, the groups, the directory audit
log of group changes, the access tickets and the group change reviews. One read matches each change to an administrator
group in a review's window to its ticket: matched, ticket does not match, or no ticket. Nothing here reverses a change
or changes a ticket.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_access_groups import WINDOW_DAYS
from ..seed_common import long_date, long_time, minutes_between
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("no ticket", "ticket does not match", "matched")
PROPOSALS = (
    "for the identity security engineer, ask who made each change marked no ticket, and decide whether it stands",
    "for the identity security engineer, check each change marked ticket does not match against its ticket, and decide "
    "whether it stands",
    "for the identity security engineer, close the review with every change matched")
DRAFTS = {"review_drafts": "group_change_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def review_or_404(ident: str) -> dict:
        r = d().get("ac_group_change_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("group change review", ident.strip().upper(),
                            "Access security holds no group change review with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def account(aid: str) -> dict:
        return d()["ac_accounts"][aid]

    def holder(aid: str) -> str:
        acc = account(aid)
        return f"{acc['user_name']}, held by {named(d(), acc['employee_id'])}," if acc["employee_id"] else             acc["user_name"]

    def span(minutes: int) -> str:
        days, rest = divmod(minutes, 1440)
        hours, mins = divmod(rest, 60)
        return join(plural(n, w) for n, w in ((days, "day"), (hours, "hour"), (mins, "minute")) if n) or "0 minutes"

    def measured(c: dict) -> dict:
        g = d()["ac_groups"][c["group_id"]]
        made = account(c["made_by"])["user_name"]
        verb = "added" if c["action"] == "added" else "removed"
        head = (f"{c['id']}: on {long_time(c['at'])}, {made} {verb} {holder(c['account_id'])} "
                f"{'to' if c['action'] == 'added' else 'from'} {g['id']} {g['name']}")

        def m(standing, sentence, source=c["id"]):
            return measure(c["id"], f"{g['name']}, {c['action']} {account(c['account_id'])['user_name']}", standing,
                           sentence, source, group=g["id"], ticket=c["ticket_id"] or "")

        t = d().get("ac_access_tickets", {}).get(c["ticket_id"] or "")
        if not t:
            return m("no ticket", f"{head}. The change names no ticket" + (
                f"; {c['ticket_id']} is not on record." if c["ticket_id"] else "."))
        src = f"{c['id']}; {t['id']}"
        wrong = []
        if t["group_id"] != c["group_id"]:
            wrong.append(f"{t['id']} is for {t['group_id']} {d()['ac_groups'][t['group_id']]['name']}, not {g['id']}")
        if t["account_id"] != c["account_id"]:
            wrong.append(f"{t['id']} is for {account(t['account_id'])['user_name']}")
        if t["action"] != c["action"]:
            wrong.append(f"{t['id']} asks for the member to be {t['action']}")
        if t["status"] != "approved":
            wrong.append(f"{t['id']} is {t['status']}, not approved")
        gap = minutes_between(t["approved_at"], c["at"])
        if gap < 0:
            wrong.append(f"the change came before {t['id']} was approved on {long_time(t['approved_at'])}")
        elif gap > WINDOW_DAYS * 1440:
            wrong.append(f"the change came {span(gap)} after {t['id']} was approved on "
                         f"{long_time(t['approved_at'])}, more than {WINDOW_DAYS} days")
        member = account(c["account_id"])["employee_id"]
        if member and member == t["approved_by"]:
            wrong.append(f"{t['id']} was approved by {named(d(), t['approved_by'])}, whose own account is added")
        if wrong:
            return m("ticket does not match", f"{head}, naming {t['id']}: " + "; ".join(wrong) + ".", src)
        edge = f", exactly the {WINDOW_DAYS} days that count" if gap == WINDOW_DAYS * 1440 else ""
        return m("matched", f"{head}, matching {t['id']}, approved by {named(d(), t['approved_by'])} on "
                            f"{long_time(t['approved_at'])}, {span(gap)} before the change{edge}.", src)

    def whole(r: dict) -> dict:
        changes = sorted((c for c in d().get("ac_group_changes", {}).values()
                          if r["window_from"] <= c["at"][:10] <= r["window_to"]), key=lambda c: (c["at"], c["id"]))
        admin = [c for c in changes if d()["ac_groups"][c["group_id"]]["administrator"]]
        other = [c for c in changes if c not in admin]
        measures = [measured(c) for c in admin]
        if not measures:
            measures.append(measure(r["id"], "No change", "matched", "No change to an administrator group in the "
                                                                    "window: nothing to match.", r["id"]))
        facts = [("window", f"{long_date(r['window_from'])} to {long_date(r['window_to'])}"),
                 ("changes to administrator groups", str(len(admin))),
                 ("changes to other groups, not reviewed", join(c["id"] for c in other) if other else "none"),
                 ("opened on", long_date(r["opened_on"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system reverses no change and changes no ticket: the identity security engineer "
                          "decides.")}

    @reg(app, "get", "/group-change-reviews/rules", "get_group_change_rules", "Get the group change rules",
         "Read the group change rules SE-GC-1 to SE-GC-4 of the access control standard, each with its id, title and "
         "words, with the days after a ticket's approval within which a change counts. It matches nothing.")
    def get_group_change_rules():
        return listing(list(d().get("ac_group_change_rules", {}).values()), window_days=WINDOW_DAYS,
                       groups=list(d().get("ac_groups", {}).values()),
                       sentence="The group change rules are SE-GC-1 to SE-GC-4: a change within 7 days of its "
                                "ticket's approval.")

    rid_p = Path(..., description="The group change review's id, for example SEGR-8701.")

    @reg(app, "get", "/group-change-reviews/{review_id}/changes", "get_group_change_review_changes",
         "Get one group change review with each change matched",
         "Read one group change review whole, in one call, with each change to an administrator group in its window "
         "matched to its ticket. First the review as held: its window. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (window, changes to administrator groups, changes to other groups, "
         "opened on, status); and measures, one for each change in time order, each with the group and the member, a "
         "standing in the words of the marks (no ticket, ticket does not match, matched), a sentence with the change, the "
         "ticket and what does not match, a source and the facts. Exactly 7 days after approval counts. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_group_change_review_changes(review_id: str = rid_p):
        return whole(review_or_404(review_id))

    draft_operations(app, st, path="/group-change-reviews/{review_id}/lists", id_name="review_id",
                     id_example="SEGR-8701", record_or_404=review_or_404, field="review_drafts",
                     label="group_change_lists", what="group change list", list_op="list_group_change_lists",
                     save_op="save_group_change_list", for_whom="identity security engineer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a group change", model_name="GroupChangeList",
                     unchanged="The review, its changes and its tickets are unchanged; no change is reversed.")
