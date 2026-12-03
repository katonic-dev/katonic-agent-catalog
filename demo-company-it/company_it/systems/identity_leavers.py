"""Identity, the leaver part: the leaver rules IT-LV-1 to IT-LV-5 and IT's leaver records. One read measures every item
of one leaver: each account, each service account the leaver owns, each device, each seat and the mailbox. Nothing here
disables an account, takes a device or a seat back, or moves a mailbox.
"""

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import devices_of_employee, seats_of_employee
from ..seed_common import add_working_days, long_date, long_time
from ..seed_identity import accounts, accounts_of_employee
from ..seed_identity_leavers import MAILBOX_DAYS, RETURN_WORKING_DAYS
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("done", "to do", "overdue", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover an item",
             "for the identity administrator, act on the overdue items first",
             "for the identity administrator, the items to do by their dates",
             "for the identity administrator, every item done")
DRAFTS = {"checklist_drafts": "leaver_checklists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def record_or_404(ident: str) -> dict:
        r = d().get("id_leaver_records", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("leaver record", ident.strip().upper(),
                            "The identity system holds no leaver record with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def model_name(model_id: str) -> str:
        return d()["as_models"][model_id]["name"]

    def product_name(pid: str) -> str:
        return d()["as_software"][pid]["name"]

    def account_item(a: dict, last: str) -> dict:
        title = a["name"]
        if a["status"] == "disabled":
            when = a.get("disabled_at")
            if not when:
                return measure(a["id"], title, "done", f"{a['id']} is disabled.", a["id"])
            edge = "after" if when[:10] > last else "before"
            who = named(d(), a["disabled_by"]) if a.get("disabled_by") else "The directory"
            return measure(a["id"], title, "done", f"{who} disabled {a['id']} on {long_time(when)}, {edge} the end of "
                                                   "the last working day.", a["id"])
        if today() > last:
            return measure(a["id"], title, "overdue", f"{a['id']} is still enabled, and the last working day, "
                                                      f"{long_date(last)}, has passed.", a["id"])
        on = " That day is the day of the review." if today() == last else ""
        return measure(a["id"], title, "to do", f"{a['id']} is enabled; it is to be disabled by the end of the last "
                                                f"working day, {long_date(last)}.{on}", a["id"])

    def owned_item(a: dict, r: dict) -> dict:
        return measure(a["id"], a["name"], "rules silent",
                       f"{a['id']} {a['name']} is a {a['kind']} account owned by {named(d(), r['employee_id'])}, who leaves "
                       f"on {long_date(r['last_working_day'])}. The rules say a service account has a named owner, and "
                       "say nothing of who owns it once its owner leaves.", a["id"])

    def device_item(dv: dict, last: str) -> dict:
        title = model_name(dv["model_id"])
        due = add_working_days(last, RETURN_WORKING_DAYS)
        if dv.get("status") == "returned":
            to = f" to {named(d(), dv['returned_to'])}" if dv.get("returned_to") else ""
            return measure(dv["id"], title, "done", f"{dv['id']} was returned{to} on {long_time(dv['returned_at'])}.",
                           dv["id"])
        if today() > due:
            return measure(dv["id"], title, "overdue", f"{dv['id']} is not returned, and it was due by {long_date(due)}, "
                                                       f"{RETURN_WORKING_DAYS} working days after the last working day.",
                           dv["id"], due=due)
        exact = (" That is the day of the review, which is still within the "
                 f"{RETURN_WORKING_DAYS} working days." if today() == due else "")
        return measure(dv["id"], title, "to do", f"{dv['id']} is to be returned by {long_date(due)}, "
                                                 f"{RETURN_WORKING_DAYS} working days after the last working day.{exact}",
                       dv["id"], due=due)

    def seat_item(s: dict) -> dict:
        return measure(s["id"], product_name(s["product_id"]), "to do",
                       f"{s['id']} is still assigned; it is to be taken back for others.", s["id"])

    def taken_item(t: dict) -> dict:
        return measure(t["seat_id"], product_name(t["product_id"]), "done",
                       f"{t['seat_id']} was taken back on {long_date(t['on'])}.", t["seat_id"])

    def mailbox_item(r: dict) -> dict:
        last = r["last_working_day"]
        removal = (date.fromisoformat(last) + timedelta(days=MAILBOX_DAYS)).isoformat()
        title = f"of {named(d(), r['employee_id'])}"
        box = r.get("mailbox")
        if box:
            return measure("Mailbox", title, "done", f"The mailbox is kept under the line manager, "
                                                     f"{named(d(), box['kept_under'])}, since {long_time(box['since'])}, "
                                                     f"and is to be removed on {long_date(removal)}, {MAILBOX_DAYS} days "
                                                     "after the last working day.", r["id"], removal=removal)
        manager = named(d(), r["line_manager_id"])
        if today() > last:
            return measure("Mailbox", title, "overdue", f"The mailbox is not yet kept under the line manager, {manager}, "
                                                        f"and the last working day, {long_date(last)}, has passed. It is "
                                                        f"to be removed on {long_date(removal)}, {MAILBOX_DAYS} days after "
                                                        "the last working day.", r["id"], removal=removal)
        return measure("Mailbox", title, "to do", f"The mailbox is to be kept under the line manager, {manager}, from the "
                                                  f"end of the last working day, {long_date(last)}, and removed on "
                                                  f"{long_date(removal)}, {MAILBOX_DAYS} days after it.", r["id"],
                       removal=removal)

    def whole(r: dict) -> dict:
        last = r["last_working_day"]
        mine = accounts_of_employee(d(), r["employee_id"])
        owned = sorted((a for a in accounts(d()) if a.get("owner_id") == r["employee_id"]), key=lambda a: a["id"])
        kit = devices_of_employee(d(), r["employee_id"])
        held = seats_of_employee(d(), r["employee_id"])
        measures = ([account_item(a, last) for a in mine] + [owned_item(a, r) for a in owned]
                    + [device_item(x, last) for x in kit] + [seat_item(s) for s in held]
                    + [taken_item(t) for t in r.get("seats_taken_back", [])] + [mailbox_item(r)])
        facts = [("leaver", named(d(), r["employee_id"])), ("last working day", long_date(last)),
                 ("line manager", named(d(), r["line_manager_id"])),
                 ("notice received", long_time(r["notice_received_at"])),
                 ("accounts", str(len(mine))), ("accounts the leaver owns", str(len(owned))),
                 ("devices", str(len(kit))), ("seats", str(len(held) + len(r.get("seats_taken_back", [])))),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, devices_due_by=add_working_days(last, RETURN_WORKING_DAYS),
            decision_note="The system disables nothing and takes nothing back: the identity administrator decides.")}

    @reg(app, "get", "/leaver-records/rules", "get_leaver_rules", "Get the leaver rules",
         "Read the leaver rules IT-LV-1 to IT-LV-5, each with its id, title and words and the clause of the IT policy it "
         "comes from, the working days within which devices are returned and the days a mailbox is kept. It judges no "
         "leaver.")
    def get_leaver_rules():
        return listing(list(d().get("id_leaver_rules", {}).values()), devices_returned_within_working_days=RETURN_WORKING_DAYS,
                       mailbox_kept_days=MAILBOX_DAYS, sentence="The leaver rules are IT-LV-1 to IT-LV-5.")

    rid_p = Path(..., description="The leaver record's id, for example OFB-6201.")

    @reg(app, "get", "/leaver-records/{leaver_record_id}/review", "get_leaver_record_review",
         "Get one leaver record with every item measured",
         "Read one leaver record whole, in one call, with each item of the leaver measured against the leaver rules. First "
         "the record as received: the leaver, the last working day, when the notice came, the line manager, where the "
         "mailbox is kept and the seats already taken back. Then, under added_by_the_company: the day of the review; the "
         "facts the reply opens with (leaver, last working day, line manager, notice received, accounts, accounts the "
         "leaver owns, devices, seats, status); the day devices are due back; and measures, one for each item in this "
         "order: each account, each account the leaver owns, each device, each seat, the mailbox, each with a standing "
         "in the words of the marks (done, to do, overdue, rules silent), a sentence, a source and the facts. A device due "
         "back on the day of the review is still to do. The read disables nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_leaver_record_review(leaver_record_id: str = rid_p):
        return whole(record_or_404(leaver_record_id))

    draft_operations(app, st, path="/leaver-records/{leaver_record_id}/checklists", id_name="leaver_record_id",
                     id_example="OFB-6201", record_or_404=record_or_404, field="checklist_drafts",
                     label="leaver_checklists", what="leaver checklist", list_op="list_leaver_checklists",
                     save_op="save_leaver_checklist", for_whom="identity administrator", marks=MARKS,
                     proposals=PROPOSALS, item_words="an item of the leaver: an account, a device, a seat or the mailbox",
                     model_name="LeaverChecklist",
                     unchanged="The leaver record, the accounts, the devices and the seats are unchanged; nothing is "
                               "disabled or taken back.")
