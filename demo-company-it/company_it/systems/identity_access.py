"""Identity, the access part: the access rules IT-AR-1 to IT-AR-7 and the access requests. One read measures every rule
for one request. Nothing here grants access, adds anyone to a group or approves a request.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_identity import account_of, accounts_of_employee, group_of, memberships_of
from ..seed_identity_access import IT_MANAGER, KEPT_APART
from ..seed_register import employee_of, named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("met", "not met", "missing", "rules silent", "does not apply")
PROPOSALS = ("for the IT compliance lead, the rules do not cover it",
             "for the identity administrator, do not grant while a rule is not met",
             "for the identity administrator, an approval is missing",
             "for the identity administrator, every rule met")
DRAFTS = {"preparation_drafts": "access_request_preparations"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("id_access_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("access request", ident.strip().upper(),
                            "The identity system holds no access request with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["id_access_rules"][rid]["title"], standing, sentence, source, **facts)

    def group_words(g: dict | None, gid: str) -> str:
        return f"{g['id']} {g['name']}" if g else gid

    def owner_of(g: dict | None) -> tuple[str | None, str]:
        system = d().get("id_business_systems", {}).get((g or {}).get("business_system_id") or "")
        return (system or {}).get("owner_id"), (f"{system['id']} {system['name']}" if system else "no business system")

    def held_by(emp_id: str) -> dict:
        """Every group the person holds, on any of their accounts: group id -> the membership."""
        out = {}
        for a in accounts_of_employee(d(), emp_id):
            for mm in memberships_of(d(), a["id"]):
                out.setdefault(mm["group_id"], {**mm, "on": a["id"]})
        return out

    def ar1(r, a, g):
        person = named(d(), r["for"])
        if a is None:
            return m("IT-AR-1", "not met", f"The directory holds no account {r['account_id']}, the account the request "
                                           "names.", r["id"])
        if a.get("employee_id") != r["for"]:
            return m("IT-AR-1", "not met", f"{a['id']} belongs to {named(d(), a.get('employee_id'))}, not to {person}, the "
                                           "person the request is for.", a["id"])
        if a.get("status") != "enabled":
            return m("IT-AR-1", "not met", f"{a['id']} is {a['status']}, so it is not an enabled account.", a["id"])
        privileged = (g or {}).get("sensitivity") == "privileged"
        if privileged and a.get("kind") != "admin":
            admins = [x["id"] for x in accounts_of_employee(d(), r["for"]) if x.get("kind") == "admin"]
            held = (f"{person} holds a separate admin account, {join(admins)}, and the request names the everyday one"
                    if admins else f"{person} holds no separate admin account")
            return m("IT-AR-1", "not met", f"{group_words(g, r['group_id'])} is a privileged group, and {a['id']} is the "
                                           f"everyday account of {person}. Privileged access goes only to a separate "
                                           f"admin account, and {held}.", a["id"])
        if not privileged and a.get("kind") == "admin":
            return m("IT-AR-1", "not met", f"{a['id']} is an admin account, which holds privileged groups only, and "
                                           f"{group_words(g, r['group_id'])} is not privileged.", a["id"])
        kind = "separate admin account" if privileged else "everyday account"
        return m("IT-AR-1", "met", f"{a['id']} is the {kind} of {person}, enabled.", a["id"])

    def ar2(r, g):
        person = named(d(), r["for"])
        held = held_by(r["for"])
        emp = employee_of(d(), r["for"]) or {}
        profile = next((p for p in d().get("id_role_profiles", {}).values()
                        if p["department_id"] == emp.get("department_id")), None)
        profile_words = f"the role profile {profile['id']} {profile['name']}" if profile else "no role profile"
        mm = held.get(r["group_id"])
        if mm and mm.get("access_request_id") == r["id"]:
            return m("IT-AR-2", "met", f"{person} holds {group_words(g, r['group_id'])} on {mm['on']} through this "
                                       f"request, {mm['id']}, and {profile_words} does not give it.", mm["id"])
        if mm:
            how = f"given by {profile_words}" if mm.get("added_by") == "the role profile" else f"given by {mm['added_by']}"
            return m("IT-AR-2", "not met", f"{person} already holds {group_words(g, r['group_id'])} on {mm['on']}, {how}, "
                                           f"since {long_date(mm['added_on'])}. Only access beyond the role profile needs "
                                           "a request.", mm["id"], since=mm["added_on"])
        return m("IT-AR-2", "met", f"{person} does not hold {group_words(g, r['group_id'])}, and {profile_words} does "
                                   "not give it.", profile["id"] if profile else r["id"])

    def ar3(r):
        person = named(d(), r["for"])
        manager = (employee_of(d(), r["for"]) or {}).get("manager_id")
        as_manager = [x for x in r.get("approvals", []) if x["as"] == "line manager"]
        if any(x["by"] == manager for x in as_manager):
            x = next(x for x in as_manager if x["by"] == manager)
            return m("IT-AR-3", "met", f"{named(d(), manager)}, the line manager of {person}, approved on "
                                       f"{long_time(x['at'])}.", r["id"])
        if as_manager:
            x = as_manager[0]
            who = ("the person the access is for, not the line manager" if x["by"] == r["for"]
                   else f"who is not the line manager of {person}")
            return m("IT-AR-3", "not met", f"The approval as line manager is by {named(d(), x['by'])}, {who}. The line "
                                           f"manager is {named(d(), manager)}.", r["id"])
        return m("IT-AR-3", "missing", f"No approval by the line manager of {person}, {named(d(), manager)}, is on "
                                       f"{r['id']}.", r["id"])

    def ar4(r, g):
        gw = group_words(g, r["group_id"])
        sensitivity = (g or {}).get("sensitivity")
        if sensitivity != "sensitive":
            why = ("a privileged group, which IT-AR-5 covers" if sensitivity == "privileged" else "a standard group")
            return m("IT-AR-4", "does not apply", f"{gw} is {why}, so no owner's approval is needed.", r["group_id"])
        owner, system = owner_of(g)
        approvals = r.get("approvals", [])
        if any(x["by"] == owner and x["as"] == "business system owner" for x in approvals):
            x = next(x for x in approvals if x["by"] == owner and x["as"] == "business system owner")
            return m("IT-AR-4", "met", f"{gw} is a sensitive group of {system}, and its owner, {named(d(), owner)}, "
                                       f"approved on {long_time(x['at'])}.", r["id"])
        manager = (employee_of(d(), r["for"]) or {}).get("manager_id")
        if owner == manager and any(x["by"] == owner for x in approvals):
            return m("IT-AR-4", "rules silent", f"{gw} is a sensitive group of {system}. Its owner, {named(d(), owner)}, is "
                                                f"also the line manager of {named(d(), r['for'])}, and gave one approval, "
                                                "as line manager. The rules ask for the owner's approval as well, and say "
                                                "nothing of whether one approval stands for both when one person holds "
                                                "both roles.", r["id"])
        return m("IT-AR-4", "missing", f"{gw} is a sensitive group of {system}, and no approval by its owner, "
                                       f"{named(d(), owner)}, is on {r['id']}.", r["id"])

    def ar5(r, g):
        gw = group_words(g, r["group_id"])
        if (g or {}).get("sensitivity") != "privileged":
            return m("IT-AR-5", "does not apply", f"{gw} is not a privileged group, so no IT manager's approval is "
                                                  "needed.", r["group_id"])
        x = next((x for x in r.get("approvals", []) if x["by"] == IT_MANAGER), None)
        if x:
            return m("IT-AR-5", "met", f"{gw} is a privileged group, and the IT manager, {named(d(), IT_MANAGER)}, "
                                       f"approved on {long_time(x['at'])}.", r["id"])
        return m("IT-AR-5", "missing", f"{gw} is a privileged group, and no approval by the IT manager, "
                                       f"{named(d(), IT_MANAGER)}, is on {r['id']}.", r["id"])

    def ar6(r):
        own = [x for x in r.get("approvals", []) if x["by"] in (r["for"], r["asked_by"])]
        if own:
            x = own[0]
            who = "the person the access is for" if x["by"] == r["for"] else "the person who asked"
            return m("IT-AR-6", "not met", f"The approval as {x['as']} is by {named(d(), x['by'])}, {who}.", r["id"])
        if not r.get("approvals"):
            return m("IT-AR-6", "met", f"No approval is on {r['id']} yet, so none comes from the person it is for.", r["id"])
        return m("IT-AR-6", "met", f"No approval comes from {named(d(), r['for'])} or from the person who asked.", r["id"])

    def ar7(r, g):
        gw = group_words(g, r["group_id"])
        pair = next((p for p in KEPT_APART if r["group_id"] in p), None)
        if pair is None:
            return m("IT-AR-7", "met", f"{gw} is not one of a pair kept apart.", r["group_id"])
        other = pair[1] if pair[0] == r["group_id"] else pair[0]
        og = group_of(d(), other)
        held = held_by(r["for"])
        if other in held:
            return m("IT-AR-7", "not met", f"{named(d(), r['for'])} holds {group_words(og, other)} on {held[other]['on']}, "
                                           f"and {gw} is the other of a pair kept apart, so with it the person would hold "
                                           "both.", held[other]["id"])
        return m("IT-AR-7", "met", f"{gw} is one of a pair kept apart with {group_words(og, other)}, which "
                                   f"{named(d(), r['for'])} does not hold.", r["group_id"])

    def approvals_words(r: dict) -> str:
        items = [f"{x['as']}: {named(d(), x['by'])}, on {long_time(x['at'])}" for x in r.get("approvals", [])]
        return "; ".join(items) if items else "none yet"

    def whole(r: dict) -> dict:
        a = account_of(d(), r["account_id"])
        g = group_of(d(), r["group_id"])
        measures = [ar1(r, a, g), ar2(r, g), ar3(r), ar4(r, g), ar5(r, g), ar6(r), ar7(r, g)]
        owner, system = owner_of(g)
        group_line = (f"{g['id']} {g['name']}, a {g['sensitivity']} group of {system}" if g
                      else f"{r['group_id']}, not held")
        manager = (employee_of(d(), r["for"]) or {}).get("manager_id")
        facts = [("for", named(d(), r["for"])), ("account", f"{a['id']} {a['name']}, {a['status']}" if a
                                                  else f"{r['account_id']}, not held"),
                 ("group", group_line), ("line manager", named(d(), manager)),
                 ("asked by", named(d(), r["asked_by"])), ("asked on", long_time(r["asked_on"])),
                 ("approvals so far", approvals_words(r)), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            account=a, group=g, business_system_owner=owner,
            waited_in_days=days_between(r["asked_on"], st.settings.company_today.isoformat()),
            decision_note="The system grants nothing: the approvers decide, and the identity administrator grants only "
                          "once they have.")}

    @reg(app, "get", "/access-requests/rules", "get_access_rules", "Get the access rules",
         "Read the access rules IT-AR-1 to IT-AR-7, each with its id, title and words and the clause of the IT policy it "
         "comes from, and the pairs of groups kept apart. It judges no request.")
    def get_access_rules():
        return listing(list(d().get("id_access_rules", {}).values()),
                       kept_apart=[{"groups": list(p)} for p in KEPT_APART], it_manager=IT_MANAGER,
                       sentence="The access rules are IT-AR-1 to IT-AR-7.")

    rid_p = Path(..., description="The access request's id, for example ARQ-6001.")

    @reg(app, "get", "/access-requests/{access_request_id}/review", "get_access_request_review",
         "Get one access request with every rule measured",
         "Read one access request whole, in one call, with each of IT-AR-1 to IT-AR-7 measured. First the request as "
         "logged: who the access is for, the account it is to go to, the group, who asked and when, the reason in the "
         "requester's words, the approvals given so far (as whom, by whom and when) and the status. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (for, account, group, line manager, "
         "asked by, asked on, approvals so far, status); the account and the group as the directory holds them; and "
         "measures, one for each rule with a standing in the words of the marks (met, not met, missing, rules silent, does "
         "not apply), a sentence, a source and the facts. The read grants nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_access_request_review(access_request_id: str = rid_p):
        return whole(request_or_404(access_request_id))

    draft_operations(app, st, path="/access-requests/{access_request_id}/preparations", id_name="access_request_id",
                     id_example="ARQ-6001", record_or_404=request_or_404, field="preparation_drafts",
                     label="access_request_preparations", what="access request preparation",
                     list_op="list_access_request_preparations", save_op="save_access_request_preparation",
                     for_whom="identity administrator", marks=MARKS, proposals=PROPOSALS, item_words="an access rule",
                     model_name="AccessRequestPreparation",
                     unchanged="The access request and the account are unchanged; no access is granted.")
