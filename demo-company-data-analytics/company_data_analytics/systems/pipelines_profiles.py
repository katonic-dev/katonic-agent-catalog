"""Pipelines and data quality, the profiles part: the check rules DT-QR-1 to DT-QR-4, the column profiles and the check
proposal of a profile. One read gives a check proposed for each critical column with the history behind its threshold.
Nothing here switches a check on or changes a monitor.
"""

from datetime import date, timedelta
from decimal import ROUND_CEILING, Decimal

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("proposed", "already checked", "history too short", "unsettled")
PROPOSALS = ("for the data owner, set the threshold of a column whose history is unsettled, and approve or change the "
             "checks proposed",
             "for the data owner, the history is too short for some checks: wait for more history before they are set",
             "for the data owner, approve or change the checks proposed")
DRAFTS = {"proposal_drafts": "check_proposals"}
MIN_DAYS = 14
MIN_QUERIES = 50


def one(value) -> str:
    return f"{Decimal(str(value)).quantize(Decimal('0.1'))}%"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def profile_or_404(ident: str) -> dict:
        p = d().get("pi_profiles", {}).get(ident.strip().upper())
        if p is None:
            raise not_found("column profile", ident.strip().upper(),
                            "The pipelines and data quality system holds no column profile with that id. Nothing else "
                            "was looked up and nothing was saved.")
        return p

    def day_of(p: dict, back: int) -> str:
        made = date.fromisoformat(p["profiled_at"][:10])
        return long_date((made - timedelta(days=back)).isoformat())

    def monitor_of(table_id: str, column: str):
        for m in d().get("pi_monitors", {}).values():
            if m["table_id"] == table_id and m.get("column") == column:
                return m
        return None

    def kind_of(c: dict) -> str:
        if c["key"]:
            return "unique"
        if c["values"] and len(c["values"]) <= 6:
            return "accepted values"
        return "not empty"

    def row(p: dict, c: dict) -> dict:
        days = p["days_of_history"]
        name, kind = c["name"], kind_of(c)
        read = "the table's key" if c["key"] else f"read by {c['queries']} queries over {days} days"
        m = monitor_of(p["table_id"], name)
        if m:
            limit = m["measure"].format(f"{m['limit']:.1f}%" if m["unit"] == "%" else m["limit"])
            return measure(name, kind, "already checked",
                           f"{name}, {read}, is already checked by monitor {m['id']}, {m['limit_kind']} {limit}: no new "
                           "check is proposed (DT-QR-1).", m["id"])
        if days < MIN_DAYS:
            return measure(name, kind, "history too short",
                           f"{name}, {read}, has {days} days of history, fewer than the {MIN_DAYS} a threshold needs: no "
                           "threshold is proposed (DT-QR-4).", p["id"])
        hist = c["empty_history"]
        high = max(hist)
        high_day = day_of(p, days - 1 - hist.index(high))
        if kind == "unique":
            return measure(name, kind, "proposed",
                           f"{name}, the table's key, held no duplicate value on any of {days} days of history: the check "
                           "proposed is that its values are unique (DT-QR-3).", p["id"], check="unique")
        if kind == "accepted values":
            return measure(name, kind, "proposed",
                           f"{name}, {read}, held only the values {join(c['values'])} over {days} days of history: the "
                           "check proposed is that it holds only those values (DT-QR-3).", p["id"],
                           check="accepted values")
        if high > 5:
            return measure(name, kind, "unsettled",
                           f"{name}, {read}, had {one(high)} of its values empty on its highest day, {high_day}, above "
                           "the 5 percent a threshold allows: the history is unsettled and no threshold is proposed "
                           "(DT-QR-4).", p["id"])
        limit = max(Decimal("0.5"), (Decimal(str(high)) * 2).quantize(Decimal("0.1"), rounding=ROUND_CEILING))
        if high == 0:
            seen = f"was never empty over {days} days of history"
            why = "the floor of the rule"
        else:
            seen = f"had at most {one(high)} of its values empty on a day, on {high_day}, over {days} days of history"
            why = ("twice the highest; a highest share of exactly 5 percent is settled" if high == 5 else
                   "twice the highest" if limit > Decimal("0.5") else "the floor of the rule")
        return measure(name, kind, "proposed",
                       f"{name}, {read}, {seen}: the check proposed is at most {one(limit)} empty, {why} (DT-QR-2).",
                       p["id"], check="not empty", limit=float(limit))

    def critical(c: dict) -> bool:
        return c["key"] or c["queries"] >= MIN_QUERIES

    def whole(p: dict) -> dict:
        t = d().get("ca_tables", {}).get(p["table_id"], {})
        cols = [c for c in p["columns"] if critical(c)]
        left = [c["name"] for c in p["columns"] if not critical(c)]
        rows = [row(p, c) for c in cols]
        facts = [("table", table_words(d(), p["table_id"])),
                 ("data owner", named(d(), t.get("owner_id")) if t.get("owner_id") else "none on file"),
                 ("history", f"{p['days_of_history']} days, profiled {long_time(p['profiled_at'])}"),
                 ("critical columns", f"{len(cols)} of {len(p['columns'])}; not critical: {join(left)}")]
        return {**received_only(p, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system switches no check on: the data owner approves.")}

    @reg(app, "get", "/check-proposal/rules", "get_check_proposal_rules", "Get the rules of a check proposal",
         "Read the rules of a data quality check proposal, DT-QR-1 to DT-QR-4, each with its id, title and words: the "
         "critical columns, the not empty limit, unique and accepted values, and the history a threshold needs. It judges "
         "no profile.")
    def get_check_proposal_rules():
        return listing(list(d().get("pi_check_rules", {}).values()),
                       sentence="The rules of a check proposal are DT-QR-1 to DT-QR-4.")

    pid_p = Path(..., description="The column profile's id, for example DTQ-501.")

    @reg(app, "get", "/column-profiles/{column_profile_id}/review", "get_column_profile_review",
         "Get one column profile with its checks proposed",
         "Read one column profile whole, in one call, with a check proposed for each critical column. First the profile "
         "as made: the table, when it was profiled, the days of history and each column with the queries that read it, "
         "whether it is the key, the values it held and its daily history of empty and duplicate values, and under "
         "check_decisions the decision on each check that has one. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (table, data owner, history, "
         "critical columns); and measures, one for each critical column in the profile's order, each with the column's "
         "name as the item, the kind of check as the title (unique, accepted values or not empty), a standing in the "
         "words of the marks (proposed, already checked, history too short, unsettled), a sentence and a source. An empty "
         "share of exactly 5 percent is settled. The read switches nothing on. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_column_profile_review(column_profile_id: str = pid_p):
        return whole(profile_or_404(column_profile_id))

    draft_operations(app, st, path="/column-profiles/{column_profile_id}/check-proposals", id_name="column_profile_id",
                     id_example="DTQ-501", record_or_404=profile_or_404, review_of=whole, field="proposal_drafts",
                     label="check_proposals", what="check proposal", list_op="list_check_proposals",
                     save_op="save_check_proposal", for_whom="data owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="a critical column", model_name="CheckProposal",
                     unchanged="The profile, the table and its monitors are unchanged; no check is switched on.")
