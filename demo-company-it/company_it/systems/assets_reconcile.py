"""Assets, the reconcile part: the register rules IT-RG-1 to IT-RG-3 and the reconciliation runs, which set the asset
register beside what the device management service saw. One read measures every device a run found a difference on.
Nothing here adds or changes a record of the register, or asks anyone anything.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import devices
from ..seed_assets_reconcile import DAYS, OTHER
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("no change", "add a record", "confirm the holder", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a device",
             "for the IT asset manager, confirm who holds the devices marked, then correct the register",
             "for the IT asset manager, add the records marked",
             "for the IT asset manager, no change to the register is called for")
DRAFTS = {"reconciliation_drafts": "reconciliation_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def run_or_404(ident: str) -> dict:
        r = d().get("as_reconciliation_runs", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("reconciliation run", ident.strip().upper(),
                            "The assets system holds no reconciliation run with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def on_days(n: int) -> str:
        return f"{n} of the {DAYS} days"

    def row_measure(row: dict, by_serial: dict) -> dict:
        serial = row["serial"]
        signed = sorted(row.get("signed_in") or [], key=lambda s: (-s["days"], s["employee_id"]))
        top = signed[0] if signed else None
        dev = by_serial.get(serial)
        if dev is None:
            if row.get("ownership") == "personal":
                return measure(serial, "no record", "rules silent",
                               f"The service saw {serial}, a {row.get('kind') or 'device'} that "
                               f"{named(d(), row.get('enrolled_by'))} enrolled as a personal device. The rules give a record "
                               "to each company device the service saw and say nothing of a personal device.", serial)
            model = d().get("as_models", {}).get(row.get("model_id"))
            what = (f"a device of the model {model['id']} {model['name']}" if model
                    else "a device of a model the register does not hold")
            used = (f", which {named(d(), top['employee_id'])} signed in to on {on_days(top['days'])}" if top
                    else ", which no one signed in to")
            return measure(serial, "no record", "add a record",
                           f"The service saw {serial}, {what}{used}. The register holds no device with that serial "
                           "number.", serial)
        did, holder = dev["id"], dev.get("assigned_to")
        if not holder:
            title = dev.get("status") or "no holder"
            if top:
                return measure(did, title, "confirm the holder",
                               f"Recorded {title}, and {named(d(), top['employee_id'])} signed in to it on "
                               f"{on_days(top['days'])}. A device in stock is signed in to by no one.", did)
            return measure(did, title, "no change", f"Recorded {title}, and no one signed in to it in the {DAYS} days.", did)
        who = named(d(), holder)
        own = next((s["days"] for s in signed if s["employee_id"] == holder), 0)
        others = [s for s in signed if s["employee_id"] != holder]
        other = others[0] if others else None
        if other and other["days"] >= OTHER:
            days = f"exactly {OTHER} of the {DAYS} days, which counts" if other["days"] == OTHER else on_days(other["days"])
            return measure(did, who, "confirm the holder",
                           f"{named(d(), other['employee_id'])} signed in to it on {days}; its holder, {who}, "
                           f"{'signed in on ' + str(own) if own else 'did not sign in'}.", did)
        if not own:
            tail = (f"; {named(d(), other['employee_id'])} signed in on {other['days']}, fewer than {OTHER}" if other
                    else ", and no one else did")
            return measure(did, who, "confirm the holder",
                           f"Its holder, {who}, did not sign in to it in the {DAYS} days{tail}.", did)
        if other:
            return measure(did, who, "no change",
                           f"{named(d(), other['employee_id'])} signed in to it on {on_days(other['days'])}, fewer than "
                           f"{OTHER}; its holder, {who}, signed in on {own}.", did)
        return measure(did, who, "no change", f"Its holder, {who}, signed in to it on {on_days(own)}.", did)

    def whole(r: dict) -> dict:
        by_serial = {x["serial"]: x for x in devices(d())}
        measures = [row_measure(row, by_serial) for row in r.get("rows_that_differ", [])]
        count = {mark: len([m for m in measures if m["standing"] == mark]) for mark in MARKS}
        department = r.get("department_id")
        name = d().get("rg_departments", {}).get(department, {}).get("name")
        scope = (f"the devices of {department} {name}" if name else f"the devices of {department}") if department \
            else "the devices in stock"
        facts = [("compared", scope), ("devices in the register", str(len(r.get("devices_compared", [])))),
                 ("differences the comparison found", str(len(measures))),
                 ("records to add", str(count["add a record"])), ("holders to confirm", str(count["confirm the holder"])),
                 ("compared on", long_date(r["compared_on"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures, compared=scope,
            decision_note="The system adds and changes no record of the register: the IT asset manager decides.")}

    @reg(app, "get", "/register-reconciliations/rules", "get_reconciliation_rules", "Get the register rules",
         "Read the register rules IT-RG-1 to IT-RG-3, each with its id, title and words and the clause of the IT policy it "
         "comes from, the days a reconciliation compares and the days of another person's sign-ins that call the holder "
         "into question. It judges no device.")
    def get_reconciliation_rules():
        return listing(list(d().get("as_reconciliation_rules", {}).values()), days_compared=DAYS,
                       days_of_another_person=OTHER, sentence="The register rules are IT-RG-1 to IT-RG-3.")

    rid_p = Path(..., description="The reconciliation run's id, for example ARR-8701.")

    @reg(app, "get", "/reconciliation-runs/{reconciliation_run_id}/review", "get_reconciliation_run_review",
         "Get one reconciliation run with every difference it found measured",
         "Read one reconciliation run whole, in one call, with each device it found a difference on measured. First the "
         "run as compared: the department, or none for the stock, the day, the days compared, the ids of the register's "
         "devices it compared and the device management service's row for each device that differs. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (compared, devices in the "
         "register, differences the comparison found, records to add, holders to confirm, compared on, status); and "
         "measures, one for each device that differs in the run's order, with the device's id, or its serial number "
         "where the register holds no record, its holder, a standing in the words of the marks (no change, add a "
         "record, confirm the holder, rules silent), a sentence and a source. Another person's sign-ins on exactly 14 of "
         "the 30 days count; on 13 they do not. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_reconciliation_run_review(reconciliation_run_id: str = rid_p):
        return whole(run_or_404(reconciliation_run_id))

    draft_operations(app, st, path="/reconciliation-runs/{reconciliation_run_id}/lists", id_name="reconciliation_run_id",
                     id_example="ARR-8701", record_or_404=run_or_404, field="reconciliation_drafts",
                     label="reconciliation_lists", what="reconciliation list", list_op="list_reconciliation_lists",
                     save_op="save_reconciliation_list", for_whom="IT asset manager", marks=MARKS, proposals=PROPOSALS,
                     item_words="a device the comparison found a difference on", model_name="ReconciliationList",
                     unchanged="The run, the register and the devices are unchanged; no record is added or changed, "
                               "and no one is asked or told.")
