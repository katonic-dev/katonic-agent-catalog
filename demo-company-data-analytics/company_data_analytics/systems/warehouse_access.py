"""Data warehouse, the access part: the check rules DT-AR-1 to DT-AR-4, the access policy and the access requests. One
read gives the whole check of a request: whether the policy allows it, the least access that meets the need, whether its
duration is within the policy, and the approvals required. Nothing here grants or changes access.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import employee_of, named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("allowed", "not allowed", "as asked", "narrower", "within", "too long", "listed")
PROPOSALS = ("for the data owner, the policy does not allow this access: decline it or ask the data governance lead "
             "for an exception",
             "for the data owner, if granted, grant no more than the least access set out",
             "for the data owner, if granted, shorten the access to the most the policy allows",
             "for the data owner, decide on the access as asked")
DRAFTS = {"check_drafts": "access_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("wh_access_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("access request", ident.strip().upper(),
                            "The data warehouse holds no access request with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def policy_of(classification: str) -> dict:
        return next(p for p in d().get("wh_access_policy", {}).values() if p["classification"] == classification)

    def whole(r: dict) -> dict:
        t = d()["ca_tables"][r["table_id"]]
        p = policy_of(t["classification"])
        who = employee_of(d(), r["requested_by"]) or {}
        dep = who.get("department_id")
        tw = table_words(d(), r["table_id"])
        rows = []
        if p["departments"] == "every department" or dep in p["departments"]:
            allowed = "every department" if p["departments"] == "every department" else join(
                named(d(), x) for x in p["departments"])
            rows.append(measure("DT-AR-1", "Policy", "allowed",
                                f"{tw} is classified {t['classification']}, and the policy ({p['id']}) allows read "
                                f"access to {allowed}; the requester's department, {named(d(), dep)}, is among them.",
                                p["id"]))
        else:
            rows.append(measure("DT-AR-1", "Policy", "not allowed",
                                f"{tw} is classified {t['classification']}, and the policy ({p['id']}) allows read "
                                f"access only to {join(named(d(), x) for x in p['departments'])}; the requester's "
                                f"department, {named(d(), dep)}, is not among them.", p["id"]))
        asked = r["columns"] or [c["name"] for c in t["columns"]]
        personal = {c["name"] for c in t["columns"] if c["personal"]}
        needed = set((p.get("purposes") or {}).get(r["purpose"], []))
        cut = [c for c in asked if c in personal and c not in needed]
        least = [c for c in asked if c not in cut]
        asked_words = "all of the table's columns" if r["columns"] is None else join(asked)
        if cut:
            rows.append(measure("DT-AR-2", "Least access", "narrower",
                                f"The request asks for {asked_words}, for {r['purpose']}. {join(cut)} "
                                f"{'is a personal column' if len(cut) == 1 else 'are personal columns'} that "
                                f"{r['purpose']} does not need, so the least access is {join(least)}.",
                                f"{r['id']}; {p['id']}", least=least))
        else:
            rows.append(measure("DT-AR-2", "Least access", "as asked",
                                f"The request asks for {asked_words}, for {r['purpose']}; "
                                + (f"the personal columns it asks for, {join(sorted(personal & set(asked)))}, are ones "
                                   f"{r['purpose']} needs, so " if personal & set(asked) else
                                   "it asks for no personal column, so ")
                                + "the least access is what was asked.", f"{r['id']}; {p['id']}", least=least))
        if r["days"] > p["most_days"]:
            rows.append(measure("DT-AR-3", "Duration", "too long",
                                f"The request asks for {r['days']} days; the policy allows at most {p['most_days']} days "
                                f"for {t['classification']} data.", p["id"]))
        else:
            exact = ", exactly the most, which is within" if r["days"] == p["most_days"] else ""
            rows.append(measure("DT-AR-3", "Duration", "within",
                                f"The request asks for {r['days']} days; the policy allows at most {p['most_days']} days "
                                f"for {t['classification']} data{exact}.", p["id"]))
        approvers = [f"the data owner, {named(d(), t['owner_id'])}"]
        for a in p["approvers"]:
            role = "the data governance lead" if t["classification"] == "restricted" else "the privacy steward"
            approvers.append(f"{role}, {named(d(), a)}")
        rows.append(measure("DT-AR-4", "Approvals", "listed",
                            "The approvals required are: " + "; ".join(approvers) + ".", p["id"]))
        facts = [("requester", f"{named(d(), r['requested_by'])}, {who.get('title', 'role not on file')}, "
                               f"{named(d(), dep)}"),
                 ("table", f"{tw}, classified {t['classification']}"), ("purpose", r["purpose"]),
                 ("asked", f"{long_time(r['requested_at'])}, for {r['days']} days"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system grants nothing: the data owner decides.")}

    @reg(app, "get", "/access-requests/rules", "get_access_check_rules", "Get the rules of an access request check",
         "Read the rules of an access request check, DT-AR-1 to DT-AR-4, each with its id, title and words: policy, "
         "least access, duration and approvals. It judges no request.")
    def get_access_check_rules():
        return listing(list(d().get("wh_access_rules", {}).values()),
                       sentence="The rules of an access request check are DT-AR-1 to DT-AR-4.")

    @reg(app, "get", "/access-policy", "list_access_policy", "List the access policy by classification",
         "List the access policy, one row for each classification: id, classification (internal, restricted or "
         "personal), departments (the departments that may be granted read access), most_days, approvers (beyond the "
         "data owner) and purposes (for personal data, the personal columns each purpose needs). No filter. It reads "
         "only.")
    def list_access_policy():
        items = list(d().get("wh_access_policy", {}).values())
        return listing(items, sentence=f"The access policy has {len(items)} rows.")

    rid_p = Path(..., description="The access request's id, for example DTY-801.")

    @reg(app, "get", "/access-requests/{access_request_id}/review", "get_access_request_review",
         "Get one access request with its check worked out",
         "Read one access request whole, in one call, with its check worked out. First the request as made: the "
         "requester, the table, the columns asked (null for all), the purpose, the days asked, when, and its status. "
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (requester, table, "
         "purpose, asked, status); and measures, one for each rule DT-AR-1 to DT-AR-4 in order, each with a standing in "
         "the words of the marks (allowed, not allowed, as asked, narrower, within, too long, listed), a sentence and a "
         "source. Days exactly at the most the policy allows are within. A request decided "
         "on also gives approvals, one for each person who approved, and decision, once it is made. The read grants nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_access_request_review(access_request_id: str = rid_p):
        return whole(request_or_404(access_request_id))

    draft_operations(app, st, path="/access-requests/{access_request_id}/checks", id_name="access_request_id",
                     id_example="DTY-801", record_or_404=request_or_404, review_of=whole,
                     field="check_drafts", label="access_checks",
                     what="access request check", list_op="list_access_checks", save_op="save_access_check",
                     for_whom="data owner", marks=MARKS, proposals=PROPOSALS, item_words="a rule of the check",
                     model_name="AccessCheck",
                     unchanged="The request, the table and every grant are unchanged; nothing is granted and no one is "
                               "told.")
