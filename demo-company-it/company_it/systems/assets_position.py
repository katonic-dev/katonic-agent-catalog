"""Assets, the position part: the position rules IT-LP-1 to IT-LP-3 and the licence position runs, the software
inventory of one product. One read measures every install a run found against the product's seats. Nothing here removes
an install, assigns or buys a seat, or tells anyone.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import device_of, seats, software
from ..seed_common import long_date, usd
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("covered", "no seat", "remove", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover an install",
             "for the IT asset manager, remove the installs marked remove",
             "for the IT asset manager, give a seat to each install without one, or remove it",
             "for the IT asset manager, every install is covered")
DRAFTS = {"position_drafts": "licence_positions"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def run_or_404(ident: str) -> dict:
        r = d().get("as_position_runs", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("licence position run", ident.strip().upper(),
                            "The assets system holds no licence position run with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def install_measure(x: dict, product: dict, seat_of: dict, first_of: dict) -> dict:
        iid = x["id"]
        dev = device_of(d(), x["device_id"])
        if dev is None:
            return measure(iid, x["device_id"], "rules silent",
                           f"Installed on {x['device_id']}, which the assets system does not hold. The rules cover "
                           "installs on the company's devices and say nothing of a device the system does not hold.", iid)
        holder = dev.get("assigned_to")
        if not holder:
            return measure(iid, f"{dev['id']}, {dev.get('status') or 'no holder'}", "remove",
                           f"Installed on {dev['id']}, which is {dev.get('status') or 'held by no one'} and has no holder. "
                           "An install on a device in stock is removed.", iid)
        who = named(d(), holder)
        title = f"{dev['id']}, {who}"
        seat = seat_of.get(holder)
        if seat and first_of[holder] != iid:
            return measure(iid, title, "covered",
                           f"Installed on {dev['id']}, a second device of {who}, who holds {seat['id']}. The seat covers "
                           "every device its holder holds.", seat["id"])
        if seat:
            return measure(iid, title, "covered", f"Installed on {dev['id']} of {who}, who holds {seat['id']}.", seat["id"])
        none = f"Installed on {dev['id']} of {who}, who holds no seat of {product['id']} {product['name']}."
        if x.get("edition") == "viewer":
            return measure(iid, title, "rules silent",
                           f"{none} It is the viewer edition, which needs no seat by the vendor's terms. The rules count "
                           "each install of a product and say nothing of a viewer edition.", iid)
        return measure(iid, title, "no seat", none, iid)

    def whole(r: dict) -> dict:
        product = software(d()).get(r["product_id"])
        if product is None:
            raise not_found("software product", r["product_id"],
                            f"{r['id']} names a product the assets system does not hold. Nothing was saved.")
        held = d().get("as_installs_position", {})
        found = [held[i] for i in r["installs_found"] if i in held]
        mine = [s for s in seats(d()) if s["product_id"] == product["id"]]
        seat_of = {s["employee_id"]: s for s in sorted(mine, key=lambda s: s["id"], reverse=True)}
        first_of: dict = {}
        for x in found:
            holder = (device_of(d(), x["device_id"]) or {}).get("assigned_to")
            if holder:
                first_of.setdefault(holder, x["id"])
        measures = [install_measure(x, product, seat_of, first_of) for x in found]
        count = {mark: len([m for m in measures if m["standing"] == mark]) for mark in MARKS}
        price = product["price_per_seat_per_year"]
        free = max(product["seats_bought"] - len(mine), 0)
        short = max(count["no seat"] - free, 0)
        facts = [("product", f"{product['id']} {product['name']}, {product['metric']}, {usd(price)} a seat a year"),
                 ("seats bought", str(product["seats_bought"])), ("seats assigned", str(len(mine))),
                 ("seats free", str(free)), ("installs the scan found", str(len(found))),
                 ("installs covered", str(count["covered"])), ("installs without a seat", str(count["no seat"])),
                 ("seats short", str(short)),
                 ("a year's cost of the seats short", usd(price * short) if short else "none"),
                 ("scanned on", long_date(r["scanned_on"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures, product=product, seats_free=free,
            seats_short=short, cost_of_the_seats_short=round(price * short, 2),
            decision_note="The system removes no install and assigns or buys no seat: the IT asset manager decides.")}

    @reg(app, "get", "/licence-positions/rules", "get_position_rules", "Get the licence position rules",
         "Read the position rules IT-LP-1 to IT-LP-3, each with its id, title and words and the clause of the IT policy it "
         "comes from, and what a software inventory lists. It judges no install.")
    def get_position_rules():
        return listing(list(d().get("as_position_rules", {}).values()),
                       sentence="The position rules are IT-LP-1 to IT-LP-3. An install is covered by a seat of the "
                                "device's holder.")

    rid_p = Path(..., description="The licence position run's id, for example LPR-8601.")

    @reg(app, "get", "/licence-position-runs/{position_run_id}/review", "get_position_run_review",
         "Get one licence position run with every install it found measured",
         "Read one licence position run whole, in one call, with each install it found measured against the product's "
         "seats. First the run as scanned: the product, the day of the scan, what the scan lists and the installs it "
         "found. Then, under added_by_the_company: the day of the review; the facts the reply opens with (product, seats "
         "bought, seats assigned, seats free, installs the scan found, installs covered, installs without a seat, seats "
         "short, a year's cost of the seats short, scanned on, status); the product; and measures, one for each install "
         "in the scan's order, with its device and holder, a standing in the words of the marks (covered, no seat, "
         "remove, rules silent), a sentence, a source and the facts. A seat covers its holder's installs on every device "
         "the holder holds; an install on a device in stock is to remove. The read removes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_position_run_review(position_run_id: str = rid_p):
        return whole(run_or_404(position_run_id))

    draft_operations(app, st, path="/licence-position-runs/{position_run_id}/positions", id_name="position_run_id",
                     id_example="LPR-8601", record_or_404=run_or_404, field="position_drafts", label="licence_positions",
                     what="licence position", list_op="list_licence_positions", save_op="save_licence_position",
                     for_whom="IT asset manager", marks=MARKS, proposals=PROPOSALS,
                     item_words="an install the scan found", model_name="LicencePosition",
                     unchanged="The run, the installs and the seats are unchanged; no install is removed, no seat is "
                               "assigned or bought, and no one is told.")
