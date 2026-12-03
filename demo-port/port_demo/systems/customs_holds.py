"""Customs, the customers' hold accounts and the hold rules HS-1 to HS-6 (Customs Hold Summary), registered on the customs app
by customs.build.

For a customer's account the system reads each shipment customs held, works out its age in days from the day placed to the
operator date, marks it released, open, aged over 10 days (exactly 10 is not aged), cannot tell (no reason recorded) or rules
silent (a reason not on the customs list), and writes the open holds by reason with the oldest age of each. The summary is
saved as a draft. Nothing here releases a hold, files a document, pays duty or writes to the customer.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import days_between, long_date
from ..seed_customs_holds import AGED_DAYS, CUSTOMER_SERVICE, REASONS
from ..seed_registry import named
from .checks_shared import CheckSpec, register_check
from .terminal_shared import measure

COMPLETE = "for the customer service officer, hold records to complete first"
AGED = "for the customer service officer, holds aged over 10 days to raise first"
READY = "for the customer service officer, a summary of open holds ready to send"
NOTHING = "for the customer service officer, nothing on hold to report"


def days(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


def worked(d: dict, a: dict) -> dict:
    today = d.get("_today")
    rows, by_reason, released = [], {}, 0
    for h in a.get("holds", []):
        item = f"{h['container']} entry {h['entry']}"
        why = h.get("reason")
        what = f" ({h['detail']})" if h.get("detail") else ""
        placed = f"Placed {long_date(h['placed_on'])} for {why}{what}" if why else f"Placed {long_date(h['placed_on'])}"
        if h.get("released_on"):
            released += 1
            rows.append(measure("HS-1", "released", f"{placed}; released {long_date(h['released_on'])}.", "the customs holds",
                                item=item))
            continue
        age = days_between(h["placed_on"], today)
        if not why:
            rows.append(measure("HS-5", "cannot tell", f"{placed}, open {days(age)}; no reason is recorded, so the hold "
                                "cannot be grouped.", "the customs holds", item=item))
            continue
        if why not in REASONS:
            rows.append(measure("HS-6", "rules silent", f"{placed}, open {days(age)}; the reason is not on the customs list.",
                                "the customs holds", item=item))
            continue
        by_reason.setdefault(why, []).append(age)
        if age > AGED_DAYS:
            rows.append(measure("HS-2; HS-4", "aged over 10 days", f"{placed}; open {days(age)}, more than {AGED_DAYS} days.",
                                "the customs holds", item=item))
        else:
            on = f", exactly {AGED_DAYS} days, which is not aged" if age == AGED_DAYS else ""
            rows.append(measure("HS-2; HS-3", "open", f"{placed}; open {days(age)}{on}.", "the customs holds", item=item))
    parts = [f"{r} {len(ages)} (oldest {days(max(ages))})" for r, ages in sorted(by_reason.items(), key=lambda x: REASONS.index(x[0]))]
    totals = (("Open holds by reason: " + "; ".join(parts) + "." if parts else "No hold with a reason on the customs list is open.")
              + f" Released: {released}.")
    headline = f"{a['id']}: customs holds on the shipments of {named(d, a['customer_id'])}, as at {long_date(today)}."
    return {"headline": headline, "customer": named(d, a["customer_id"]), "as_at_written_out": long_date(today),
            "totals_sentence": totals, "rule_measures": rows}


def register(app, ctx: Ctx) -> None:
    today = ctx.settings.port_today.isoformat()

    def with_today(d: dict, a: dict) -> dict:
        return worked({**d, "_today": today}, a)

    register_check(app, ctx, CheckSpec(
        model="CustomsHoldSummary", system_words="customs system", table="cu_hold_accounts", rules_table="cu_hold_rules",
        kind="hold account", kinds="hold accounts", example="CSA-6401", base="/hold-accounts", rules_path="/hold-rules",
        param="account_id", check_path="summary", saves_path="hold-summaries",
        ops={"rules": "get_hold_rules", "list": "list_hold_accounts", "get": "get_hold_account",
             "check": "get_customs_hold_summary", "drafts": "list_customs_hold_summaries", "save": "save_customs_hold_summary"},
        rule_ids="HS-1 to HS-6", draft_words="customs hold summary",
        marks=("released", "open", "aged over 10 days", "cannot tell", "rules silent"),
        order=((COMPLETE, ("cannot tell", "rules silent")), (AGED, ("aged over 10 days",)), (READY, ("open",))),
        default=NOTHING,
        decides=f"{CUSTOMER_SERVICE[0].upper()}{CUSTOMER_SERVICE[1:]} decides what is sent to the customer and when.",
        nothing_done="Nothing was sent to the customer and no hold was released.",
        worked=with_today, extra_rules={"reasons_on_the_customs_list": list(REASONS), "aged_after_days": AGED_DAYS},
        held_words=("the customer and each hold on its shipments: the container, the customs entry, the reason customs "
                    "recorded and any detail, the day placed and the day released, if it was"),
        worked_words=("a headline sentence naming the account, the customer and the operator date; the customer by name; "
                      "totals_sentence, the open holds by reason with the oldest age of each, and the holds released"),
    ))
