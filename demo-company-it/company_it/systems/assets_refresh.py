"""Assets, the refresh part: the refresh rules IT-RF-1 to IT-RF-4 and the refresh runs, the quarterly scan of the
devices of one department or of the stock. One read measures every device a run found. Nothing here orders a
replacement, retires a device or tells anyone.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import device_of
from ..seed_assets_refresh import ORDER, WINDOW
from ..seed_common import days_between, long_date, usd
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("replace", "retire", "not yet due", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a device",
             "for the IT asset manager, order the replacements for the devices marked replace",
             "for the IT asset manager, retire the devices marked retire",
             "for the IT asset manager, no device is due")
DRAFTS = {"refresh_drafts": "refresh_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def run_or_404(ident: str) -> dict:
        r = d().get("as_refresh_runs", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("refresh run", ident.strip().upper(),
                            "The assets system holds no refresh run with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def model_words(model_id) -> str:
        model = d().get("as_models", {}).get(model_id)
        return f"{model_id} {model['name']}" if model else str(model_id)

    def from_the_run(day: str) -> str:
        """'61 days before the run', 'the day of the run' or '13 days after the run'."""
        n = days_between(today(), day)
        if n == 0:
            return "the day of the run"
        return f"{plural(abs(n), 'day')} {'after' if n > 0 else 'before'} the run"

    def device_measure(did: str) -> dict:
        x = device_of(d(), did)
        if x is None:
            return measure(did, "no record", "rules silent",
                           f"The scan lists {did}, which the register does not hold. The rules cover the register's "
                           "devices and say nothing of a device it does not hold.", did)
        holder = x.get("assigned_to")
        title = named(d(), holder) if holder else (x.get("status") or "no holder")
        model = d().get("as_models", {}).get(x["model_id"], {})
        new = next((r for r in d().get("as_refresh_models", {}).values() if r["model_id"] == x["model_id"]), None)
        by = f" The approved replacement is {model_words(new['replaced_by'])} at {usd(new['price'])}." if new else ""
        left = days_between(today(), x["warranty_until"])
        warranty = (f"Its warranty {'ended' if left < 0 else 'ends'} on {long_date(x['warranty_until'])}, "
                    f"{from_the_run(x['warranty_until'])}")
        support = days_between(today(), model["end_of_support"]) if model.get("end_of_support") else None
        if support is not None and support <= WINDOW:
            ends = (f"The support of its model, {model_words(x['model_id'])}, {'ended' if support < 0 else 'ends'} on "
                    f"{long_date(model['end_of_support'])}, {from_the_run(model['end_of_support'])}")
            if not holder:
                return measure(did, title, "retire",
                               f"In stock. {ends}. A device in stock whose model's support ends within {WINDOW} days is not "
                               "issued again and is retired.", did)
            if not new:
                return measure(did, title, "rules silent",
                               f"{ends}. The rules replace a device by the approved replacement of its model, and name none "
                               f"for {model_words(x['model_id'])}.", did)
            return measure(did, title, "replace", f"{ends}; a device is replaced before its model's support ends.{by}",
                           did, replacement_price=new["price"])
        if left > ORDER:
            return measure(did, title, "not yet due", f"{warranty}, more than {ORDER}.", did)
        extended = next((w for w in d().get("as_extended_warranties", {}).values()
                         if w["device_id"] == did and w["covers_until"] >= today()), None)
        if extended:
            return measure(did, title, "rules silent",
                           f"{warranty}, and the extended warranty {extended['id']} covers it until "
                           f"{long_date(extended['covers_until'])}. The rules count from the warranty a device was bought "
                           "with and say nothing of an extended warranty.", extended["id"])
        if not holder:
            return measure(did, title, "rules silent",
                           f"In stock. {warranty}. The rules replace a device a person holds and say nothing of a device in "
                           "stock whose warranty has ended or is ending.", did)
        if not new:
            return measure(did, title, "rules silent",
                           f"{warranty}. The rules replace a device by the approved replacement of its model, and name none "
                           f"for {model_words(x['model_id'])}.", did)
        if left < 0:
            return measure(did, title, "replace", f"{warranty}.{by}", did, replacement_price=new["price"])
        within = (f"exactly {ORDER} days, which counts" if left == ORDER
                  else f"within the {ORDER} days in which a replacement is ordered")
        return measure(did, title, "replace", f"{warranty}, {within}.{by}", did, replacement_price=new["price"])

    def whole(r: dict) -> dict:
        measures = [device_measure(i) for i in r.get("devices_found", [])]
        count = {mark: len([m for m in measures if m["standing"] == mark]) for mark in MARKS}
        cost = round(sum(m["facts"].get("replacement_price") or 0 for m in measures if m["standing"] == "replace"), 2)
        department = r.get("department_id")
        name = d().get("rg_departments", {}).get(department, {}).get("name")
        scope = (f"the devices of {department} {name}" if name else f"the devices of {department}") if department \
            else "the devices in stock"
        facts = [("scanned", scope), ("devices the scan found", str(len(measures))),
                 ("to replace", str(count["replace"])), ("to retire", str(count["retire"])),
                 ("not yet due", str(count["not yet due"])),
                 ("cost of the replacements", usd(cost) if count["replace"] else "none"),
                 ("scanned on", long_date(r["scanned_on"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, scanned=scope, cost_of_the_replacements=cost,
            decision_note="The system orders no replacement and retires no device: the IT asset manager decides.")}

    @reg(app, "get", "/device-refresh/rules", "get_refresh_rules", "Get the refresh rules",
         "Read the refresh rules IT-RF-1 to IT-RF-4, each with its id, title and words and the clause of the IT policy it "
         "comes from, the scan's window in days, the days of warranty left at which a replacement is ordered, and the "
         "approved replacement of each device model with its price. It judges no device.")
    def get_refresh_rules():
        return listing(list(d().get("as_refresh_rules", {}).values()), window_days=WINDOW, order_days=ORDER,
                       approved_replacements=list(d().get("as_refresh_models", {}).values()),
                       sentence="The refresh rules are IT-RF-1 to IT-RF-4.")

    rid_p = Path(..., description="The refresh run's id, for example RFS-8801.")

    @reg(app, "get", "/refresh-runs/{refresh_run_id}/review", "get_refresh_run_review",
         "Get one refresh run with every device it found measured",
         "Read one refresh run whole, in one call, with each device it found measured. First the run as scanned: the "
         "department, or none for the stock, the day of the scan, the scan's window and the ids of the devices it found. "
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (scanned, devices the "
         "scan found, to replace, to retire, not yet due, cost of the replacements, scanned on, status); the cost of the "
         "replacements; and measures, one for each device in the scan's order, with its holder, a standing in the words "
         "of the marks (replace, retire, not yet due, rules silent), a sentence and a source. A device whose warranty has "
         "ended, or has 90 days or fewer left, is to replace; a device in stock whose model's support ends within 180 days "
         "is to retire; a device under an extended warranty is a case the rules hold nothing for. The read orders "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_refresh_run_review(refresh_run_id: str = rid_p):
        return whole(run_or_404(refresh_run_id))

    draft_operations(app, st, path="/refresh-runs/{refresh_run_id}/lists", id_name="refresh_run_id",
                     id_example="RFS-8801", record_or_404=run_or_404, field="refresh_drafts", label="refresh_lists",
                     what="refresh list", list_op="list_refresh_lists", save_op="save_refresh_list",
                     for_whom="IT asset manager", marks=MARKS, proposals=PROPOSALS, item_words="a device the scan found",
                     model_name="RefreshList",
                     unchanged="The run, the register and the devices are unchanged; no replacement is ordered, no "
                               "device is retired and no one is told.")
