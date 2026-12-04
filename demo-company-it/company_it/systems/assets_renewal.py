"""Assets, the renewal part: the renewal rules IT-RN-1 to IT-RN-5, read for a software product whose yearly term nears
its end. One read measures every rule for one software renewal. Nothing here renews, lowers or cancels a contract,
takes a seat back or writes to a vendor.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import seats, software
from ..seed_assets_renewal import DAYS
from ..seed_common import days_between, long_date, usd
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("in order", "lower the seats", "for the IT finance manager", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover it",
             "for the IT finance manager, approve the higher cost",
             "for the contract owner, renew at the seats proposed",
             "for the contract owner, renew the seats as bought")
DRAFTS = {"renewal_brief_drafts": "renewal_usage_briefs"}
NEAR = 85


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def renewal_or_404(ident: str) -> dict:
        r = d().get("as_renewals", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("software renewal", ident.strip().upper(),
                            "The assets system holds no software renewal with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["as_renewal_rules"][rid]["title"], standing, sentence, source, **facts)

    def idle(seat: dict) -> int:
        """Days since the seat was last used, or since it was assigned when it was never used."""
        return days_between(seat["last_used"] or seat["assigned_on"], today())

    def seat_words(seat: dict) -> str:
        return f"{seat['id']} of {named(d(), seat['employee_id'])}"

    def rn1(r, mine, in_use, unused):
        if not mine:
            return m("IT-RN-1", "lower the seats", "No seat of the product is assigned to a person, so none is in use.",
                     r["product_id"], seats_in_use=0)
        if not unused:
            notes = []
            for s in in_use:
                if s["last_used"] and idle(s) >= NEAR:
                    notes.append(f"{seat_words(s)} was last used {idle(s)} days before the brief, within the {DAYS} days.")
                elif not s["last_used"]:
                    notes.append(f"{seat_words(s)} was assigned {plural(idle(s), 'day')} before the brief and is not yet "
                                 "used, which counts as in use.")
            return m("IT-RN-1", "in order",
                     f"All {len(mine)} seats assigned are in use: each was used in the {DAYS} days before the brief, or "
                     f"assigned in them.{''.join(' ' + n for n in notes)}", r["product_id"], seats_in_use=len(in_use))
        said = []
        for s in unused:
            if not s["last_used"]:
                said.append(f"{seat_words(s)} has not been used since it was assigned {idle(s)} days before the brief.")
            elif idle(s) == DAYS:
                said.append(f"{seat_words(s)} was last used exactly {DAYS} days before the brief, which is not in use.")
            else:
                said.append(f"{seat_words(s)} was last used {idle(s)} days before the brief.")
        return m("IT-RN-1", "lower the seats",
                 f"{len(in_use)} of the {len(mine)} seats assigned are in use, and {len(unused)} "
                 f"{'is' if len(unused) == 1 else 'are'} not. {' '.join(said)}", unused[0]["id"],
                 seats_in_use=len(in_use), seats_not_in_use=[s["id"] for s in unused])

    def rn2(r, product, mine):
        bought, spare = product["seats_bought"], product["seats_bought"] - len(mine)
        if spare < 0:
            return m("IT-RN-2", "rules silent",
                     f"{len(mine)} seats are assigned, {-spare} more than the {bought} bought. The rules say a seat bought "
                     "and assigned to no one is not in use, and say nothing of seats assigned beyond those bought.",
                     product["id"], seats_not_assigned=spare)
        if spare:
            return m("IT-RN-2", "lower the seats",
                     f"{spare} of the {bought} seats bought {'is' if spare == 1 else 'are'} assigned to no one.",
                     product["id"], seats_not_assigned=spare)
        return m("IT-RN-2", "in order", f"Each of the {bought} seats bought is assigned to a person.", product["id"],
                 seats_not_assigned=0)

    def rn3(r, used: int, proposed: int):
        least = r.get("minimum_seats")
        seats_used = f"The {plural(used, 'seat')} in use"
        verb = "is" if used == 1 else "are"
        if not least:
            text = f"The contract sets no minimum, so the {plural(used, 'seat')} in use {verb} proposed."
        elif used > least:
            text = f"{seats_used} {verb} above the contract's minimum of {least}, so {used} are proposed."
        elif used == least:
            text = f"{seats_used} {verb} exactly the contract's minimum, so {least} are proposed."
        else:
            text = f"{seats_used} {verb} below the contract's minimum of {least}, so {least} seats are proposed."
        return m("IT-RN-3", "in order", text, r["id"], seats_proposed=proposed)

    def rn4(r):
        ahead = days_between(today(), r["notice_date"])
        when = long_date(r["notice_date"])
        if ahead > 0:
            return m("IT-RN-4", "in order", f"The vendor's notice date is {when}, {plural(ahead, 'day')} after the brief; "
                                            "the seats can be lowered until then.", r["id"], days_to_the_notice_date=ahead)
        if ahead == 0:
            return m("IT-RN-4", "in order", f"The vendor's notice date is {when}, the day of the brief, which is in time.",
                     r["id"], days_to_the_notice_date=0)
        return m("IT-RN-4", "rules silent",
                 f"The vendor's notice date was {when}, {plural(-ahead, 'day')} before the brief; the seats cannot be "
                 "lowered for the new term. The rules say a renewal is decided before the notice date, and say nothing of "
                 "one briefed after it.", r["id"], days_to_the_notice_date=ahead)

    def rn5(r, product, proposed: int):
        now, new = product["price_per_seat_per_year"], r["new_price_per_seat_per_year"]
        before, after = round(product["seats_bought"] * now, 2), round(proposed * new, 2)
        price = (f"the price of {usd(new)} a seat, unchanged" if new == now
                 else f"the new price of {usd(new)} a seat, against {usd(now)}")
        start = f"At {plural(proposed, 'seat')} and {price}, the new term costs {usd(after)}"
        if after > before:
            return m("IT-RN-5", "for the IT finance manager",
                     f"{start}, against {usd(before)} for the term before: {usd(after - before)} more.", r["id"],
                     cost_of_the_term_before=before, cost_of_the_new_term=after)
        if after == before:
            return m("IT-RN-5", "in order", f"{start}, the same as the term before.", r["id"],
                     cost_of_the_term_before=before, cost_of_the_new_term=after)
        return m("IT-RN-5", "in order", f"{start}, against {usd(before)} for the term before: {usd(before - after)} less.",
                 r["id"], cost_of_the_term_before=before, cost_of_the_new_term=after)

    def whole(r: dict) -> dict:
        product = software(d()).get(r["product_id"])
        if product is None:
            raise not_found("software product", r["product_id"],
                            f"{r['id']} names a product the assets system does not hold. Nothing was saved.")
        mine = sorted((s for s in seats(d()) if s["product_id"] == product["id"]), key=lambda s: s["id"])
        in_use = [s for s in mine if idle(s) < DAYS]
        unused = [s for s in mine if idle(s) >= DAYS]
        proposed = max(len(in_use), r.get("minimum_seats") or 0)
        now, new = product["price_per_seat_per_year"], r["new_price_per_seat_per_year"]
        measures = [rn1(r, mine, in_use, unused), rn2(r, product, mine), rn3(r, len(in_use), proposed), rn4(r),
                    rn5(r, product, proposed)]
        facts = [("product", f"{product['id']} {product['name']}, {product['metric']}"),
                 ("contract owner", named(d(), product["contract_owner_id"])),
                 ("term ends", long_date(r["term_ends"])), ("notice date", long_date(r["notice_date"])),
                 ("seats bought", str(product["seats_bought"])), ("seats assigned", str(len(mine))),
                 ("seats in use", str(len(in_use))),
                 ("contract's minimum", str(r["minimum_seats"]) if r.get("minimum_seats") else "none"),
                 ("seats proposed", str(proposed)),
                 ("price a seat a year", usd(now) + (", unchanged for the new term" if new == now
                                                     else f", {usd(new)} for the new term")),
                 ("cost of the term before", usd(product["seats_bought"] * now)),
                 ("cost of the new term at the seats proposed", usd(proposed * new)), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, product=product, seats_proposed=proposed,
            decision_note="The system renews, lowers and cancels nothing: the contract owner decides.")}

    @reg(app, "get", "/software-renewals/rules", "get_renewal_rules", "Get the renewal rules",
         "Read the renewal rules IT-RN-1 to IT-RN-5, each with its id, title and words and the clause of the IT policy it "
         "comes from, and the days before the brief in which a seat counts as in use. It judges no renewal.")
    def get_renewal_rules():
        return listing(list(d().get("as_renewal_rules", {}).values()), days_in_use=DAYS,
                       sentence="The renewal rules are IT-RN-1 to IT-RN-5.")

    rid_p = Path(..., description="The software renewal's id, for example RNW-8501.")

    @reg(app, "get", "/software-renewals/{renewal_id}/review", "get_renewal_review",
         "Get one software renewal with every renewal rule measured",
         "Read one software renewal whole, in one call, with each of IT-RN-1 to IT-RN-5 measured. First the renewal as "
         "raised: the product, the day the term ends, the vendor's notice date, the vendor's price for the new term and "
         "the contract's minimum of seats. Then, under added_by_the_company: the day of the brief; the facts the reply "
         "opens with (product, contract owner, term ends, notice date, seats bought, seats assigned, seats in use, "
         "contract's minimum, seats proposed, price a seat a year, cost of the term before, cost of the new term at the "
         "seats proposed, status); the product; the seats proposed; and measures, one for each rule with a standing in "
         "the words of the marks (in order, lower the seats, for the IT finance manager, rules silent), a sentence, a "
         "source and the facts. A seat last used exactly 90 days before the brief is not in use; a seat assigned in the "
         "90 days counts as in use; a brief on the notice date is in time. The read renews nothing. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_renewal_review(renewal_id: str = rid_p):
        return whole(renewal_or_404(renewal_id))

    draft_operations(app, st, path="/software-renewals/{renewal_id}/briefs", id_name="renewal_id", id_example="RNW-8501",
                     record_or_404=renewal_or_404, field="renewal_brief_drafts", label="renewal_usage_briefs",
                     what="renewal usage brief", list_op="list_renewal_usage_briefs", save_op="save_renewal_usage_brief",
                     for_whom="contract owner", marks=MARKS, proposals=PROPOSALS, item_words="a renewal rule",
                     model_name="RenewalUsageBrief",
                     unchanged="The renewal, the contract and the seats are unchanged; nothing is renewed, lowered or "
                               "cancelled, no seat is taken back and no vendor is written to.")
