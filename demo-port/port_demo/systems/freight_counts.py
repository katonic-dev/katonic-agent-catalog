"""Freight, the cycle counts of the distribution centre and the count rules WC-1 to WC-6 (Warehouse Cycle Count Review),
registered on the freight app by freight.build.

For each line of a count the system takes the recount where there is one, works out the variance (counted minus book, both
ways), its value at the unit value, and the tolerance (the higher of 1 unit and 2% of the book quantity, a variance exactly on
it within), and marks the line within tolerance, short or surplus over tolerance, not on the book (no book quantity) or
cannot tell (no quantity counted). The review is saved as a draft. Nothing here adjusts the book stock or writes off a line.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import long_date, usd
from ..seed_freight_counts import TOLERANCE_PER_CENT, TOLERANCE_UNITS, WAREHOUSE_MANAGER
from ..seed_registry import named
from .checks_shared import CheckSpec, register_check
from .customs_shared import cents, dec
from .terminal_shared import measure, n_text

INVESTIGATE = "for the warehouse manager, variances to investigate"
COMPLETE = "for the warehouse manager, a count to complete first"
WITHIN = "for the warehouse manager, every line within tolerance"


def signed(n) -> str:
    return "0" if n == 0 else f"{n:+g}"


def worked(d: dict, c: dict) -> dict:
    rows, book_value, counted_value, compared = [], dec(0), dec(0), 0
    for ln in c.get("lines", []):
        item = f"{ln['sku']} {ln['description']} (bin {ln['bin']})"
        unit = ln["unit"]
        counted = ln["recount_quantity"] if ln.get("recount_quantity") is not None else ln.get("counted_quantity")
        how = (f"first count {ln['counted_quantity']}, recounted {ln['recount_quantity']} (the recount stands)"
               if ln.get("recount_quantity") is not None else f"counted {counted}")
        if counted is None:
            rows.append(measure("WC-6", "cannot tell", f"Book {ln['book_quantity']} {unit}; no quantity is counted, so the line "
                                "cannot be compared.", "the count", item=item))
            continue
        if ln.get("book_quantity") is None:
            rows.append(measure("WC-5", "not on the book", f"Counted {counted} {unit} at USD {ln['unit_value']:,.2f} each; the "
                                "book stock holds no quantity for the item.", "the count and the book stock", item=item))
            continue
        book = ln["book_quantity"]
        variance = counted - book
        tolerance = max(TOLERANCE_UNITS, book * TOLERANCE_PER_CENT / 100)
        value = cents(dec(variance) * dec(ln["unit_value"]))
        compared += 1
        book_value += dec(book) * dec(ln["unit_value"])
        counted_value += dec(counted) * dec(ln["unit_value"])
        base = (f"Book {book} {unit}, {how}: variance {signed(variance)}, value {usd(value)}, tolerance {n_text(tolerance)} "
                f"(the higher of {TOLERANCE_UNITS} and {TOLERANCE_PER_CENT}% of {book})")
        rules = "WC-1; WC-2" + ("; WC-3" if ln.get("recount_quantity") is not None else "")
        if abs(variance) <= tolerance:
            on = ": exactly at the tolerance, within." if variance != 0 and abs(variance) == tolerance else "."
            rows.append(measure(rules, "within tolerance", base + on, "the count and the book stock", item=item))
        else:
            mark = "short over tolerance" if variance < 0 else "surplus over tolerance"
            rows.append(measure("WC-4", mark, base + ": outside the tolerance.", "the count and the book stock", item=item))
    net = cents(counted_value - book_value)
    totals = (f"Over the lines compared: book value {usd(cents(book_value))}, counted value {usd(cents(counted_value))}, net "
              f"variance {usd(net)}.")
    headline = (f"{c['id']}: cycle count of {c['area']} at {named(d, c['site_id'])}, counted {long_date(c['counted_on'])} by "
                f"{c['counted_by']}; {len(c.get('lines', []))} lines.")
    return {"headline": headline, "site": named(d, c["site_id"]), "counted_on_written_out": long_date(c["counted_on"]),
            "totals_sentence": totals, "rule_measures": rows}


SPEC = CheckSpec(
    model="CycleCountReview", system_words="freight system", table="fr_cycle_counts", rules_table="fr_count_rules",
    kind="cycle count", kinds="cycle counts", example="CYC-7601", base="/cycle-counts", rules_path="/cycle-count-rules",
    param="count_id", check_path="review", saves_path="count-reviews",
    ops={"rules": "get_cycle_count_rules", "list": "list_cycle_counts", "get": "get_cycle_count",
         "check": "get_cycle_count_review", "drafts": "list_cycle_count_reviews", "save": "save_cycle_count_review"},
    rule_ids="WC-1 to WC-6", draft_words="cycle count review",
    marks=("within tolerance", "short over tolerance", "surplus over tolerance", "not on the book", "cannot tell"),
    order=((INVESTIGATE, ("short over tolerance", "surplus over tolerance", "not on the book")), (COMPLETE, ("cannot tell",))),
    default=WITHIN,
    decides=f"{WAREHOUSE_MANAGER[0].upper()}{WAREHOUSE_MANAGER[1:]} decides what is investigated and whether the book stock is adjusted.",
    nothing_done="No book stock was adjusted and nothing was written off.",
    worked=worked,
    held_words=("the site, the area counted, the day counted, who counted, and each line with its item, bin, unit, book "
                "quantity, quantity counted, any recount and unit value"),
    worked_words=("a headline sentence naming the count, the area, the site, the day and who counted; the site by name; "
                  "totals_sentence, the book value, the counted value and the net variance over the lines compared"),
)


def register(app, ctx: Ctx) -> None:
    register_check(app, ctx, SPEC)
