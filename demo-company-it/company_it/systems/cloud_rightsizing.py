"""Cloud, the rightsizing part: the rightsizing rules IT-RZ-1 to IT-RZ-5, the cloud resources with their size, tags
and use, and the rightsizing scans, the monthly scan of one cloud account. One read measures every resource a scan
found. Nothing here resizes, stops or deletes a resource.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_cloud_rightsizing import HISTORY, HOURS, IDLE, LOW, resource_of, resources
from ..seed_common import days_between, long_date, usd
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("shut down", "resize", "no change", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a resource",
             "for the cloud cost lead, put the resources marked shut down or resize to their owners",
             "for the cloud cost lead, put the resources marked resize to their owners",
             "for the cloud cost lead, no resource is to be resized or shut down")
DRAFTS = {"rightsizing_drafts": "rightsizing_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def scan_or_404(ident: str) -> dict:
        r = d().get("cl_rightsizing_scans", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("rightsizing scan", ident.strip().upper(),
                            "The cloud system holds no rightsizing scan with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def account_words(account_id) -> str:
        account = d().get("cl_accounts", {}).get(account_id)
        return f"{account_id} {account['name']}" if account else str(account_id)

    def size_below(size: str):
        """The size below a size on the price list: the same kind with the most processors that are fewer."""
        prices = d().get("cl_prices", {})
        own = prices.get(size)
        if own is None:
            return None
        kind = size.split("-")[0]
        smaller = [p for s, p in prices.items() if s.split("-")[0] == kind and p["processors"] < own["processors"]]
        return max(smaller, key=lambda p: p["processors"]) if smaller else None

    def month(price_per_hour: float) -> float:
        return round(price_per_hour * HOURS, 2)

    def resource_measure(rid: str) -> dict:
        x = resource_of(d(), rid)
        if x is None:
            return measure(rid, "no record", "rules silent",
                           f"The scan lists {rid}, which the cloud records do not hold. The rules cover the resources on "
                           "record and say nothing of one the records do not hold.", rid)
        title = x["name"]
        what = f"{x['kind'].capitalize()} on {x['size']}"
        ran = days_between(x["started_on"], today())
        if ran < HISTORY:
            return measure(rid, title, "no change",
                           f"{what}, running for {plural(ran, 'day')}, fewer than {HISTORY}: it is not measured (IT-RZ-1).",
                           rid)
        history = (f"running for exactly {HISTORY} days, which is enough to measure it (IT-RZ-1)" if ran == HISTORY
                   else f"running for {ran} days")
        account = d().get("cl_accounts", {}).get(x["cloud_account_id"], {})
        owner_id = x["tags"].get("owner_id")
        if owner_id:
            owner, goes_to = f"The owner is {named(d(), owner_id)}.", owner_id
        else:
            goes_to = account.get("owner_id")
            owner = (f"It carries no owner tag, so it goes to the owner of {account_words(x['cloud_account_id'])}, "
                     f"{named(d(), goes_to)} (IT-RZ-5).")
        price = d().get("cl_prices", {}).get(x["size"], {}).get("price_per_hour")
        processor = x["use"]["highest_processor_percent"]
        memory = x["use"]["highest_memory_percent"]
        if price is None:
            return measure(rid, title, "rules silent",
                           f"{what}, {history}. The price list holds no size {x['size']}. The rules count a saving at the "
                           "price list and say nothing of a size it does not hold.", rid)
        if processor <= IDLE:
            level = (f"exactly {IDLE}%, which counts as idle" if processor == IDLE
                     else f"{processor}%, {IDLE} or lower, so it is idle")
            saving = month(price)
            return measure(rid, title, "shut down",
                           f"{what}, {history}. Its highest processor use in the {HISTORY} days was {level} (IT-RZ-2). "
                           f"Shut down, it saves {usd(saving)} a month (IT-RZ-4). {owner}", rid,
                           saving_a_month=saving, goes_to=goes_to)
        use = (f"Its highest processor use in the {HISTORY} days was {processor}% and its highest memory use "
               f"{memory}%")
        if processor <= LOW and memory <= LOW:
            both = f"both {LOW} or lower" + (f", exactly {LOW} included" if LOW in (processor, memory) else "")
            not_idle = (f" At {processor}% it is not idle: idle is {IDLE} or lower (IT-RZ-2)." if processor == IDLE + 1
                        else "")
            below = size_below(x["size"])
            if below is None:
                return measure(rid, title, "rules silent",
                               f"{what}, {history}. {use}, {both} (IT-RZ-3).{not_idle} The rules propose the size below "
                               f"its own, and the price list holds no size below {x['size']}.", rid)
            saving = month(price - below["price_per_hour"])
            return measure(rid, title, "resize",
                           f"{what}, {history}. {use}, {both} (IT-RZ-3).{not_idle} On {below['size']}, the size below, it "
                           f"saves {usd(saving)} a month (IT-RZ-4). {owner}", rid, saving_a_month=saving,
                           size_below=below["size"], goes_to=goes_to)
        over = "memory" if memory > LOW else "processor"
        return measure(rid, title, "no change",
                       f"{what}, {history}. {use}. Its highest {over} use is more than {LOW}, so it is not larger than its "
                       "use (IT-RZ-3).", rid)

    def whole(r: dict) -> dict:
        measures = [resource_measure(i) for i in r.get("resources_found", [])]
        count = {mark: len([m for m in measures if m["standing"] == mark]) for mark in MARKS}
        saving = round(sum(m["facts"].get("saving_a_month") or 0 for m in measures), 2)
        account = account_words(r["cloud_account_id"])
        facts = [("account", account), ("resources the scan found", str(len(measures))),
                 ("to shut down", str(count["shut down"])), ("to resize", str(count["resize"])),
                 ("no change", str(count["no change"])),
                 ("saving a month", usd(saving) if saving else "none"),
                 ("scanned on", long_date(r["scanned_on"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, account=account, saving_a_month=saving,
            decision_note="The system resizes and shuts down nothing: the owner of each resource decides.")}

    @reg(app, "get", "/rightsizing/rules", "get_rightsizing_rules", "Get the rightsizing rules",
         "Read the rightsizing rules IT-RZ-1 to IT-RZ-5, each with its id, title and words and the clause of the IT policy "
         "it comes from, the days of use a resource is measured over, the highest processor use at which it is idle, the "
         "highest use at which it is larger than its use, and the hours a month is counted as. It judges no resource.")
    def get_rightsizing_rules():
        return listing(list(d().get("cl_rightsizing_rules", {}).values()), history_days=HISTORY, idle_percent=IDLE,
                       low_percent=LOW, hours_a_month=HOURS, sentence="The rightsizing rules are IT-RZ-1 to IT-RZ-5.")

    @reg(app, "get", "/resources", "list_cloud_resources", "List the cloud resources",
         "List the cloud resources on record: id, cloud_account_id, name, kind, size, what it runs, the day it started, "
         "its tags (cost_centre_id, owner_id, environment; a tag it lacks is null) and its use over the 14 days before "
         "the scan (highest processor and memory use in percent). No filter. It reads only.")
    def list_cloud_resources():
        items = resources(d())
        return listing(items, sentence=f"{len(items)} cloud resources are on record.")

    sid_p = Path(..., description="The rightsizing scan's id, for example RSZ-8601.")

    @reg(app, "get", "/rightsizing-scans/{rightsizing_scan_id}/review", "get_rightsizing_scan_review",
         "Get one rightsizing scan with every resource it found measured",
         "Read one rightsizing scan whole, in one call, with each resource it found measured. First the scan as run: the "
         "cloud account, the day of the scan, the days of use it read and the ids of the resources it found. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (account, resources the scan "
         "found, to shut down, to resize, no change, saving a month, scanned on, status); the saving a month in USD; and "
         "measures, one for each resource in the scan's order, with its name, a standing in the words of the marks (shut "
         "down, resize, no change, rules silent), a sentence that gives its size, its use, the rule, the saving and the "
         "owner, and a source. A resource whose highest processor use was exactly 5% is idle; one whose processor and "
         "memory use were both exactly 40% is larger than its use; one that has run for exactly 14 days is measured; one "
         "already on the smallest size is a case the rules hold nothing for. The read changes nothing. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_rightsizing_scan_review(rightsizing_scan_id: str = sid_p):
        return whole(scan_or_404(rightsizing_scan_id))

    draft_operations(app, st, path="/rightsizing-scans/{rightsizing_scan_id}/lists", id_name="rightsizing_scan_id",
                     id_example="RSZ-8601", record_or_404=scan_or_404, field="rightsizing_drafts",
                     label="rightsizing_lists", what="rightsizing list", list_op="list_rightsizing_lists",
                     save_op="save_rightsizing_list", for_whom="cloud cost lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a resource the scan found", model_name="RightsizingList",
                     unchanged="The scan and the resources are unchanged; no resource is resized, stopped or deleted "
                               "and no one is told.")
