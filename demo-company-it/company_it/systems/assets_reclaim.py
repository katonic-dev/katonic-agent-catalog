"""Assets, the reclamation part: the reclamation rules IT-SR-1 to IT-SR-3 and the reclamation runs, the monthly usage
scans of one software product. One read measures every seat a run found. Nothing here takes a seat back, removes
software or tells anyone.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import seats
from ..seed_assets_reclaim import DAYS
from ..seed_common import days_between, long_date, usd
from ..seed_register import employee_of, named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("take back", "tell the manager first", "keep", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a seat",
             "for the IT asset manager, take back the seats marked take back",
             "for the IT asset manager, tell the line managers first",
             "for the IT asset manager, no seat to take back")
DRAFTS = {"list_drafts": "seat_reclamation_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def run_or_404(ident: str) -> dict:
        r = d().get("as_reclamation_runs", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("reclamation run", ident.strip().upper(),
                            "The assets system holds no reclamation run with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def idle_days(seat: dict) -> int:
        return days_between(seat["last_used"] or seat["assigned_on"], today())

    def seat_measure(seat: dict) -> dict:
        holder = seat["employee_id"]
        days = idle_days(seat)
        if seat["last_used"]:
            used = f"Last used on {long_date(seat['last_used'])}, {plural(days, 'day')} before the review"
        else:
            used = f"Never used since it was assigned on {long_date(seat['assigned_on'])}, {plural(days, 'day')} before the review"

        def m(standing, sentence, source):
            return measure(seat["id"], named(d(), holder), standing, sentence, source, days_without_use=days)

        if days < DAYS:
            return m("keep", f"{used}, under the {DAYS} days.", seat["id"])
        past = (f", exactly the {DAYS} days, which counts as not used for {DAYS} days" if days == DAYS
                else f", past the {DAYS} days")
        manager = (employee_of(d(), holder) or {}).get("manager_id")
        told = seat.get("manager_told_on")
        if not told:
            return m("tell the manager first", f"{used}{past}, and no message to the line manager, {named(d(), manager)}, "
                                               "is on file.", seat["id"])
        answer = seat.get("manager_answer")
        if answer:
            return m("rules silent", f"{used}{past}. The line manager, {named(d(), manager)}, was told on "
                                     f"{long_date(told)} and answered on {long_date(answer['on'])}: \"{answer['words']}\" "
                                     "The rules say the seat is taken back once the line manager has been told, and say "
                                     "nothing of a line manager who asks to keep it.", seat["id"])
        return m("take back", f"{used}{past}. The line manager, {named(d(), manager)}, was told on {long_date(told)}.",
                 seat["id"])

    def whole(r: dict) -> dict:
        product = d()["as_software"][r["product_id"]]
        held = {s["id"]: s for s in seats(d())}
        found = [held[s] for s in r["seats_found"] if s in held]
        measures = [seat_measure(s) for s in found]
        mine = [s for s in seats(d()) if s["product_id"] == product["id"]]
        in_use = [s for s in mine if s["last_used"] and days_between(s["last_used"], today()) < DAYS]
        back = [m for m in measures if m["standing"] == "take back"]
        price = product["price_per_seat_per_year"]
        facts = [("product", f"{product['id']} {product['name']}, {product['metric']}, {usd(price)} a seat a year"),
                 ("seats bought", str(product["seats_bought"])), ("seats assigned", str(len(mine))),
                 (f"seats used in the {DAYS} days before the review", str(len(in_use))),
                 ("scanned on", long_date(r["scanned_on"])), ("seats the scan found", str(len(found))),
                 ("a year's cost of the seats marked take back", usd(price * len(back)) if back else "none"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, product=product,
            cost_of_the_seats_to_take_back=round(price * len(back), 2),
            decision_note="The system takes no seat back and tells no one: the IT asset manager decides.")}

    @reg(app, "get", "/reclamation/rules", "get_reclamation_rules", "Get the reclamation rules",
         "Read the reclamation rules IT-SR-1 to IT-SR-3, each with its id, title and words and the clause of the IT policy "
         "it comes from, the days without use after which a seat is taken back, and what a usage scan lists. It judges no "
         "seat.")
    def get_reclamation_rules():
        return listing(list(d().get("as_reclamation_rules", {}).values()), days_without_use=DAYS,
                       sentence=f"The reclamation rules are IT-SR-1 to IT-SR-3. A seat not used for {DAYS} days is taken "
                                "back once the line manager has been told.")

    rid_p = Path(..., description="The reclamation run's id, for example RCL-8001.")

    @reg(app, "get", "/reclamation-runs/{reclamation_run_id}/review", "get_reclamation_run_review",
         "Get one reclamation run with every seat it found measured",
         "Read one reclamation run whole, in one call, with each seat it found measured against the reclamation rules. "
         "First the run as scanned: the product, the day of the scan, what the scan lists and the seats it found. Then, "
         "under added_by_the_company: the day of the review; the facts the reply opens with (product, seats bought, seats "
         "assigned, seats used in the 90 days before the review, scanned on, seats the scan found, a year's cost of the "
         "seats marked take back, status); the product; and measures, one for each seat in the scan's order, with the "
         "holder, a standing in the words of the marks (take back, tell the manager first, keep, rules silent), a sentence "
         "with the days without use, a source and the facts. A seat last used exactly 90 days before counts as not used "
         "for 90 days. The read takes nothing back. An id the system does not hold answers 404 with the id written out.")
    def get_reclamation_run_review(reclamation_run_id: str = rid_p):
        return whole(run_or_404(reclamation_run_id))

    draft_operations(app, st, path="/reclamation-runs/{reclamation_run_id}/lists", id_name="reclamation_run_id",
                     id_example="RCL-8001", record_or_404=run_or_404, field="list_drafts", label="seat_reclamation_lists",
                     what="seat reclamation list", list_op="list_seat_reclamation_lists",
                     save_op="save_seat_reclamation_list", for_whom="IT asset manager", marks=MARKS, proposals=PROPOSALS,
                     item_words="a seat", model_name="SeatReclamationList",
                     unchanged="The run and the seats are unchanged; no seat is taken back and no one is told.")
