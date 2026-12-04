"""Identity, the mover part: the mover rules IT-MV-1 to IT-MV-4 and IT's mover records. One read measures every group a
move changes: each group of the old role profile and department to remove, each group of the new ones to give, and any
other group the mover holds. Nothing here adds or removes a group.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import add_working_days, long_date, long_time
from ..seed_identity import accounts_of_employee, profile_of
from ..seed_identity_movers import REMOVE_WORKING_DAYS
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("done", "to do", "overdue", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a group",
             "for the identity administrator, remove the overdue groups first",
             "for the identity administrator, the changes to make by their dates",
             "for the identity administrator, every change made")
DRAFTS = {"pack_drafts": "mover_packs"}
BIRTHRIGHT = {"GRP-1", "GRP-2", "GRP-3", "GRP-4"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def record_or_404(ident: str) -> dict:
        r = d().get("id_mover_records", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("mover record", ident.strip().upper(),
                            "The identity system holds no mover record with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def sets(prefix: str) -> list[dict]:
        return [x for k, v in sorted(d().items()) if (k == prefix or k.startswith(prefix + "_")) and isinstance(v, dict)
                for x in v.values()]

    def group_name(gid: str) -> str:
        return d()["id_groups"][gid]["name"]

    def dept_group(dep: str) -> str:
        return f"GRP-{int(dep.split('-')[1])}"

    def groups_of(dep: str) -> list[str]:
        profile = profile_of(dep)
        return [dept_group(dep)] + list(profile[3] if profile else [])

    def by_number(gids) -> list[str]:
        return sorted(gids, key=lambda g: int(g.split("-")[1]))

    def request_of(rid) -> dict | None:
        return next((q for q in sets("id_access_requests") if q["id"] == rid), None)

    def whole(r: dict) -> dict:
        move, new_manager = r["move_date"], r["new_line_manager_id"]
        due = add_working_days(move, REMOVE_WORKING_DAYS)
        old, new = groups_of(r["from_department_id"]), groups_of(r["to_department_id"])
        account = next((a for a in accounts_of_employee(d(), r["employee_id"]) if a["kind"] == "employee"), None)
        held = {m["group_id"]: m for m in sets("id_memberships") if account and m["account_id"] == account["id"]}
        measures = []
        for gid in by_number(set(old) - set(new)):
            title = f"{group_name(gid)}, to remove"
            m = held.get(gid)
            if m is None:
                measures.append(measure(gid, title, "done", f"{gid} is not held.", r["id"]))
                continue
            q = request_of(m.get("access_request_id"))
            if q and any(a["as"] == "line manager" and a["by"] == new_manager for a in q["approvals"]):
                measures.append(measure(gid, title, "done", f"{gid} is kept through the approved access request {q['id']} "
                                                            f"of the new line manager, {named(d(), new_manager)}.", q["id"]))
                continue
            if today() > due:
                measures.append(measure(gid, title, "overdue", f"{gid} is still held, and it was to be removed by "
                                                               f"{long_date(due)}, {REMOVE_WORKING_DAYS} working days after "
                                                               f"the move date, {long_date(move)}.", m["id"], due=due))
            elif today() >= move:
                last = " That is the day of the review." if today() == due else ""
                measures.append(measure(gid, title, "to do", f"{gid} is still held; it is to be removed by "
                                                             f"{long_date(due)}, {REMOVE_WORKING_DAYS} working days after "
                                                             f"the move date, {long_date(move)}.{last}", m["id"], due=due))
            else:
                measures.append(measure(gid, title, "to do", f"{gid} is to be removed by {long_date(due)}, "
                                                             f"{REMOVE_WORKING_DAYS} working days after the move date, "
                                                             f"{long_date(move)}, unless the new line manager approves "
                                                             "keeping it through an access request.", m["id"], due=due))
        for gid in by_number(set(new) - set(old)):
            title = f"{group_name(gid)}, to give"
            if gid in held:
                measures.append(measure(gid, title, "done", f"{gid} is held.", held[gid]["id"]))
            elif today() <= move:
                measures.append(measure(gid, title, "to do", f"{gid} is to be given from the move date, "
                                                             f"{long_date(move)}.", r["id"]))
            else:
                measures.append(measure(gid, title, "overdue", f"{gid} is not held, and the move date, {long_date(move)}, "
                                                               "has passed.", r["id"]))
        for gid in by_number(g for g in held if g not in old and g not in new and g not in BIRTHRIGHT):
            m = held[gid]
            q = request_of(m.get("access_request_id"))
            how = (f"through the approved access request {q['id']}, approved by "
                   + " and ".join(named(d(), a["by"]) for a in q["approvals"]) if q else "with no access request on file")
            measures.append(measure(gid, f"{group_name(gid)}, held", "rules silent",
                                    f"{gid} is held {how}. The rules say what happens to the groups of the old role "
                                    "profile and department, and nothing of a group given by an earlier access request.",
                                    q["id"] if q else m["id"]))
        deps = d()["rg_departments"]

        def where(dep: str) -> str:
            profile = profile_of(dep)
            return f"{dep} {deps[dep]['name']}" + (f", role profile {profile[0]} {profile[1]}" if profile else "")

        facts = [("mover", named(d(), r["employee_id"])), ("from", where(r["from_department_id"])),
                 ("to", where(r["to_department_id"])), ("move date", long_date(move)),
                 ("old line manager", named(d(), r["old_line_manager_id"])),
                 ("new line manager", named(d(), new_manager)), ("notice received", long_time(r["notice_received_at"])),
                 ("old groups removed by", long_date(due)), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, remove_by=due,
            decision_note="The system adds and removes nothing: the identity administrator decides.")}

    @reg(app, "get", "/mover-records/rules", "get_mover_rules", "Get the mover rules",
         "Read the mover rules IT-MV-1 to IT-MV-4, each with its id, title and words and the clause of the IT policy it comes "
         "from, and the working days within which the old groups are removed. It judges no mover.")
    def get_mover_rules():
        return listing(list(d().get("id_mover_rules", {}).values()), remove_within_working_days=REMOVE_WORKING_DAYS,
                       sentence="The mover rules are IT-MV-1 to IT-MV-4.")

    rid_p = Path(..., description="The mover record's id, for example MOV-6601.")

    @reg(app, "get", "/mover-records/{mover_record_id}/review", "get_mover_record_review",
         "Get one mover record with every group the move changes measured",
         "Read one mover record whole, in one call, with each group the move changes measured against the mover rules. "
         "First the record as received: the mover, the departments moved from and to, the move date, the old and the new "
         "line manager and when the notice came. Then, under added_by_the_company: the day of the review; the facts the "
         "reply opens with (mover, from, to, move date, old line manager, new line manager, notice received, old groups "
         "removed by, status); the day the old groups are to be removed by; and measures, one for each group in this "
         "order: the groups to remove, the groups to give, then any other group the mover holds, each with a standing in "
         "the words of the marks (done, to do, overdue, rules silent), a sentence, a source and the facts. A group still "
         "held on the fifth working day after the move date is still to do. The read changes nothing. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_mover_record_review(mover_record_id: str = rid_p):
        return whole(record_or_404(mover_record_id))

    draft_operations(app, st, path="/mover-records/{mover_record_id}/packs", id_name="mover_record_id",
                     id_example="MOV-6601", record_or_404=record_or_404, field="pack_drafts", label="mover_packs",
                     what="mover pack", list_op="list_mover_packs", save_op="save_mover_pack",
                     for_whom="identity administrator", marks=MARKS, proposals=PROPOSALS,
                     item_words="a group the move changes", model_name="MoverPack",
                     unchanged="The mover record and the groups are unchanged; nothing is added or removed.")
