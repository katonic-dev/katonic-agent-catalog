"""Identity, the joiner part: the joiner rules IT-JN-1 to IT-JN-5 and the joiner requests. One read measures every rule
for one starter and gives what is to be made, given and issued. Nothing here makes an account, gives a group, assigns a
seat or issues a device.
"""

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import devices, models_for, seats
from ..seed_common import is_working_day, long_date, working_days_after
from ..seed_identity import ENTITY_GROUP, account_of, group_of, profile_of
from ..seed_identity_joiners import WORKING_DAYS_AHEAD
from ..seed_register import employee_of, named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("met", "not met", "missing", "rules silent", "does not apply")
PROPOSALS = ("for the IT manager, the rules do not cover it",
             "for the identity administrator, put right what is not met before the start date",
             "for the identity administrator, complete what is missing before the start date",
             "for the identity administrator, every rule met")
DRAFTS = {"pack_drafts": "joiner_packs"}


def earliest_day(start: str, n: int) -> str:
    """The day n working days before the start date."""
    day = date.fromisoformat(start[:10])
    while n > 0:
        day -= timedelta(days=1)
        if is_working_day(day):
            n -= 1
    return day.isoformat()


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def request_or_404(ident: str) -> dict:
        r = d().get("id_joiner_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("joiner request", ident.strip().upper(),
                            "The identity system holds no joiner request with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["id_joiner_rules"][rid]["title"], standing, sentence, source, **facts)

    def gw(gid: str) -> str:
        g = group_of(d(), gid)
        return f"{gid} {g['name']}" if g else gid

    def product_words(pid: str) -> str:
        p = d()["as_software"].get(pid)
        return f"{pid} {p['name']}" if p else pid

    def profile_record(emp: dict) -> dict | None:
        p = profile_of(emp["department_id"])
        return d()["id_role_profiles"].get(p[0]) if p else None

    def groups_to_give(emp: dict) -> list[str]:
        profile = profile_record(emp)
        base = ["GRP-1", ENTITY_GROUP[emp["entity_id"]], f"GRP-{int(emp['department_id'].split('-')[1])}"]
        return base + [g for g in (profile["groups"] if profile else []) if g not in base]

    def free_seats(pid: str) -> int:
        p = d()["as_software"][pid]
        return p["seats_bought"] - len([s for s in seats(d()) if s["product_id"] == pid])

    def set_aside_on_others(r: dict, same_starter: bool) -> dict:
        """The devices set aside on the other joiner requests, each with its request: those of the same starter, or those
        of anyone else. A device set aside on another request of the starter is not set aside for anyone else."""
        return {dv: other["id"] for other in d().get("id_joiner_requests", {}).values()
                if other["id"] != r["id"] and (other["employee_id"] == r["employee_id"]) == same_starter
                for dv in other.get("devices_set_aside", [])}

    def jn1(r, emp):
        start = emp["start_date"]
        first = earliest_day(start, WORKING_DAYS_AHEAD)
        a = account_of(d(), r["account_id"]) if r.get("account_id") else None
        if a is None:
            if today() >= start:
                return m("IT-JN-1", "missing", f"No account is made yet, and the start date, {long_date(start)}, has come.",
                         r["id"])
            return m("IT-JN-1", "met", f"No account is made yet, and none may be made before {long_date(first)}, "
                                       f"{WORKING_DAYS_AHEAD} working days before the start date, {long_date(start)}.",
                     r["id"], earliest=first)
        ahead = working_days_after(a["created_on"], start)
        if ahead > WORKING_DAYS_AHEAD:
            return m("IT-JN-1", "not met", f"{a['id']} was made on {long_date(a['created_on'])}, {ahead} working days "
                                           f"before the start date, {long_date(start)}: more than the "
                                           f"{WORKING_DAYS_AHEAD}.", a["id"], working_days_ahead=ahead)
        if a["status"] == "enabled" and today() < start:
            return m("IT-JN-1", "not met", f"{a['id']} is enabled, and the start date, {long_date(start)}, has not come: "
                                           "the account stays disabled until then.", a["id"])
        exact = (f", exactly the {WORKING_DAYS_AHEAD} working days, which keeps to it" if ahead == WORKING_DAYS_AHEAD
                 else "")
        return m("IT-JN-1", "met", f"{a['id']} was made on {long_date(a['created_on'])}, {ahead} working days before "
                                   f"the start date, {long_date(start)}{exact}, and is {a['status']}.", a["id"],
                 working_days_ahead=ahead)

    def extras_of(r, kind):
        return [x for x in r.get("extras_asked", []) if x["kind"] == kind]

    def jn2(r, emp):
        profile = profile_record(emp)
        asked = extras_of(r, "group")
        bad = [x for x in asked if not x.get("access_request_id")]
        if bad:
            return m("IT-JN-2", "not met", f"The hiring manager, {named(d(), r['hiring_manager_id'])}, asked for "
                                           f"{join(gw(x['id']) for x in bad)} as well, which {profile['id']} "
                                           f"{profile['name']} does not give, and no access request is on {r['id']}.",
                     r["id"])
        extra = (f" The extras asked, {join(gw(x['id']) + ' with ' + x['access_request_id'] for x in asked)}, have an "
                 "access request." if asked else " Nothing else is asked.")
        return m("IT-JN-2", "met", f"The groups to give are those of {profile['id']} {profile['name']}: "
                                   f"{join(gw(g) for g in groups_to_give(emp))}.{extra}", profile["id"])

    def jn3(r, emp):
        profile = profile_record(emp)
        bad = [x for x in extras_of(r, "software") if not x.get("access_request_id")]
        if bad:
            return m("IT-JN-3", "not met", f"The hiring manager, {named(d(), r['hiring_manager_id'])}, asked for "
                                           f"{join(product_words(x['id']) for x in bad)} as well, which {profile['id']} "
                                           f"{profile['name']} does not give, and no access request is on {r['id']}.",
                     r["id"])
        short = [p for p in profile["software"] if free_seats(p) <= 0]
        if short:
            return m("IT-JN-3", "missing", f"No seat of {join(product_words(p) for p in short)} is free: every seat bought "
                                           "is assigned.", short[0])
        return m("IT-JN-3", "met", f"The software to give is that of {profile['id']} {profile['name']}: "
                                   f"{join(product_words(p) + ' (' + str(free_seats(p)) + ' seats free)' for p in profile['software'])}.",
                 profile["id"])

    def jn4(r, emp):
        models = d()["as_models"]
        stock = sorted((x for x in devices(d()) if x.get("status") == "in stock"), key=lambda x: x["id"])
        elsewhere, earlier = set_aside_on_others(r, False), set_aside_on_others(r, True)
        mine = [x for x in stock if x["id"] in r.get("devices_set_aside", [])]
        issued, lacking = [], []
        for model in models_for(emp):
            here = next((x for x in mine if x["model_id"] == model), None)
            theirs = next((x for x in stock if x["model_id"] == model and x["id"] in earlier), None)
            free = next((x for x in stock if x["model_id"] == model and x["id"] not in elsewhere
                         and x["id"] not in r.get("devices_set_aside", [])), None)
            if here:
                issued.append(f"{here['id']} {models[model]['name']} ({model}), set aside")
            elif theirs:
                issued.append(f"{theirs['id']} {models[model]['name']} ({model}), set aside for the starter on "
                              f"{earlier[theirs['id']]}")
            elif free:
                issued.append(f"{free['id']} {models[model]['name']} ({model}), free in stock")
            else:
                held = [f"{x['id']}, set aside for {elsewhere[x['id']]}" for x in stock if x["model_id"] == model]
                lacking.append(f"no {models[model]['name']} ({model}) is free in stock"
                               + (f": {join(held)}" if held else ": the stock holds none"))
        if lacking:
            return m("IT-JN-4", "missing", f"{'; '.join(lacking)[0].upper()}{'; '.join(lacking)[1:]}.", r["id"])
        return m("IT-JN-4", "met", f"The devices to issue are {join(issued)}.", r["id"])

    def jn5(r, emp):
        earlier = account_of(d(), r["earlier_account_id"]) if r.get("earlier_account_id") else None
        person = named(d(), emp["id"])
        if earlier is None:
            return m("IT-JN-5", "does not apply", f"No earlier account of {person} is on {r['id']}.", r["id"])
        if earlier.get("kind") == "contractor":
            return m("IT-JN-5", "rules silent", f"The directory holds {earlier['id']} {earlier['name']}, a contractor account "
                                                f"of the same person, {earlier['status']} since "
                                                f"{long_date(earlier['ended_on'])}. The rules speak of a person who "
                                                "rejoins, and say nothing of a former contractor who starts as an "
                                                "employee.", earlier["id"])
        if earlier.get("it_manager_checked_on"):
            return m("IT-JN-5", "met", f"The directory holds {earlier['id']}, an earlier account of {person}, and the IT "
                                       f"manager checked what it holds on {long_date(earlier['it_manager_checked_on'])}.",
                     earlier["id"])
        return m("IT-JN-5", "missing", f"The directory holds {earlier['id']}, an earlier account of {person}, and no "
                                       "check of it by the IT manager is on file.", earlier["id"])

    def whole(r: dict) -> dict:
        emp = employee_of(d(), r["employee_id"])
        measures = [jn1(r, emp), jn2(r, emp), jn3(r, emp), jn4(r, emp), jn5(r, emp)]
        profile = profile_record(emp)
        dep = d()["rg_departments"][emp["department_id"]]
        a = account_of(d(), r["account_id"]) if r.get("account_id") else None
        first = earliest_day(emp["start_date"], WORKING_DAYS_AHEAD)
        extras = [f"{gw(x['id']) if x['kind'] == 'group' else product_words(x['id'])}, "
                  + (f"with {x['access_request_id']}" if x.get("access_request_id") else "with no access request")
                  for x in r.get("extras_asked", [])]
        facts = [("starter", f"{named(d(), emp['id'])}, {emp.get('title', '')}"),
                 ("start date", long_date(emp["start_date"])),
                 ("department and role profile", f"{dep['id']} {dep['name']}; {profile['id']} {profile['name']}"),
                 ("hiring manager", named(d(), r["hiring_manager_id"])),
                 ("account", f"{a['id']}, made on {long_date(a['created_on'])}, {a['status']}" if a
                  else f"none made yet; it may be made from {long_date(first)}"),
                 ("groups to give", join(gw(g) for g in groups_to_give(emp))),
                 ("software to give", join(product_words(p) for p in profile["software"])),
                 ("extras asked", "; ".join(extras) if extras else "none"),
                 ("earlier account", r["earlier_account_id"] or "none"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, starter=emp, role_profile=profile, account=a,
            decision_note="The system makes nothing and gives nothing: the identity administrator decides.")}

    @reg(app, "get", "/joiner-requests/rules", "get_joiner_rules", "Get the joiner rules",
         "Read the joiner rules IT-JN-1 to IT-JN-5, each with its id, title and words and the clause of the IT policy it "
         "comes from, and the most working days before the start date an account may be made. It judges no request.")
    def get_joiner_rules():
        return listing(list(d().get("id_joiner_rules", {}).values()), working_days_ahead_at_most=WORKING_DAYS_AHEAD,
                       sentence="The joiner rules are IT-JN-1 to IT-JN-5.")

    rid_p = Path(..., description="The joiner request's id, for example JNR-6101.")

    @reg(app, "get", "/joiner-requests/{joiner_request_id}/review", "get_joiner_request_review",
         "Get one joiner request with every joiner rule measured",
         "Read one joiner request whole, in one call, with each of IT-JN-1 to IT-JN-5 measured. First the request as "
         "received: the starter, the hiring manager, when it was received, the account if one is made, the stock devices "
         "set aside, the extras the hiring manager asked for (group or software, with any access request) and any earlier "
         "account. Then, under added_by_the_company: the day of the review; the facts the reply opens with (starter, start "
         "date, department and role profile, hiring manager, account, groups to give, software to give, extras asked, "
         "earlier account, status); the starter, the role profile and the account; and measures, one for each rule with a "
         "standing in the words of the marks (met, not met, missing, rules silent, does not apply), a sentence, a source "
         "and the facts. An account made exactly 5 working days before the start date keeps to the rule. A device set aside "
         "on another request of the same starter is theirs to issue, and the sentence of IT-JN-4 names that request. The "
         "read makes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_joiner_request_review(joiner_request_id: str = rid_p):
        return whole(request_or_404(joiner_request_id))

    draft_operations(app, st, path="/joiner-requests/{joiner_request_id}/packs", id_name="joiner_request_id",
                     id_example="JNR-6101", record_or_404=request_or_404, field="pack_drafts", label="joiner_packs",
                     what="joiner pack", list_op="list_joiner_packs", save_op="save_joiner_pack",
                     for_whom="identity administrator", marks=MARKS, proposals=PROPOSALS, item_words="a joiner rule",
                     model_name="JoinerPack",
                     unchanged="The joiner request is unchanged; no account is made or enabled, and nothing is given or "
                               "issued.")
