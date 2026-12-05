"""Licensing, part 8: the food inspections due in a month, added to the licensing app.

For one month of the inspection plan (the authority's month and the three after it) the system gives, in one read, the
food premises whose next inspection falls due in that month, each with its risk category, the intervention frequency
(IF-1 to IF-5), the last food inspection and the due date worked out. A due date on the first or the last day of the month
is in the month. The authority's month also carries every inspection already overdue at the authority's date, and every
premises with a food inspection but no risk category, so that each is listed once. Where the business a risk category
names is not the one the registry holds at the premises, the records disagree. Nothing here sets a category, books a
visit or records an inspection.
"""

from __future__ import annotations

from datetime import date

from ..common import Ctx
from ..seed_common import long_date
from ..seed_licensing_inspections import reports_at
from ..seed_registry import business_of, business_of_premises, premises_of
from .case_files import case_file_operations, draft_body, drafts_left_out, part
from .licensing_shared import join, same_date_months_before
from .review_shared import plural

FIELD = "due_list_drafts"
STANDINGS = ("on file", "due this month", "overdue", "records disagree", "no category")
PROPOSALS = ("for the environmental health manager, the records disagree: settle them before the visits are booked",
             "for the environmental health manager, inspections are overdue: book them first",
             "for the environmental health manager, premises have no risk category: set one before a visit is due",
             "for the environmental health manager, the inspections due in the month are listed: book them",
             "for the environmental health manager, no inspection falls due in the month")

DueListDraft = draft_body(
    "InspectionDueListDraft",
    part_words="the month, then each premises listed, as PRM- id, address, BUS- id and name.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: the records disagree (any part is records disagree); inspections are overdue "
                   "(any part is overdue); premises have no risk category (any part is no category); the inspections due "
                   "are listed (any part is due this month); otherwise no inspection falls due."))


def months_after(iso: str, months: int) -> str:
    """The same date the given number of months after (a day the month lacks falls back to its last day)."""
    return same_date_months_before(iso, -months)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def lookup(ident: str):
        return d().get("lc_due_months", {}).get(ident.strip())

    def whole(m: dict) -> dict:
        data = d()
        today = st.settings.municipality_today.isoformat()
        freq = {x["category"]: x for x in data.get("lc_intervention_frequencies", {}).values()}
        first, last = m["first_day"], m["last_day"]
        name = date.fromisoformat(first).strftime("%B %Y")
        listed, food_premises = [], set()

        for r in sorted(data.get("lc_food_ratings", {}).values(), key=lambda x: x["id"]):
            pid = r["premises_id"]
            food_premises.add(pid)
            f = freq[r["category"]]
            reports = reports_at(data, pid, "food")
            if reports:
                last_on, last_from = reports[0]["inspected_on"], f"food inspection {reports[0]['id']} on"
                sources = [r["id"], reports[0]["id"]]
            else:
                last_on = r["last_inspected_on"]
                last_from = "no food inspection report is held; the category records the last food inspection on"
                sources = [r["id"]]
            due = months_after(last_on, f["months"])
            overdue = due < today
            if overdue and not m["authority_month"]:
                continue
            if not overdue and not first <= due <= last:
                continue
            prem = premises_of(data, pid) or {}
            named = business_of(data, r["business_id"]) or {}
            held = business_of_premises(data, pid)
            head = (f"Category {r['category']}, every {f['months']} months ({f['id']}), set on {long_date(r['set_on'])}: "
                    f"{last_from} {long_date(last_on)}, next due on {long_date(due)}")
            if r["business_id"] not in [x["id"] for x in held]:
                there = join([f"{x['id']} {x['trading_name']}" for x in held]) if held else "no business"
                text = (f"The risk category {r['id']} names {r['business_id']} {named.get('trading_name')}, "
                        f"{named.get('status')}, at {pid}; the registry holds {there} there. The two records disagree; "
                        f"neither is chosen. By the category: {head[0].lower() + head[1:]}")
                standing = "records disagree"
                label = f"{pid} {prem.get('address')}, {r['business_id']} {named.get('trading_name')}"
            elif overdue:
                late = (date.fromisoformat(today) - date.fromisoformat(due)).days
                text = f"{head}: overdue by {plural(late, 'day')} at {long_date(today)}"
                standing = "overdue"
                label = f"{pid} {prem.get('address')}, {named.get('id')} {named.get('trading_name')}"
            else:
                where = (", the first day of the month" if due == first else ", the last day of the month" if due == last
                         else "")
                text = f"{head}{where}, in the month"
                standing = "due this month"
                label = f"{pid} {prem.get('address')}, {named.get('id')} {named.get('trading_name')}"
            listed.append((0 if overdue else 1, due, part(label, text, ", ".join(sources), standing)))

        unrated = []
        for rep in sorted(data.get("lc_inspection_reports", {}).values(), key=lambda x: x["id"]):
            pid = rep.get("premises_id")
            if rep.get("kind") != "food" or pid in food_premises or pid in [u[0] for u in unrated]:
                continue
            food_premises.add(pid)
            latest = reports_at(data, pid, "food")[0]
            unrated.append((pid, latest))
        if m["authority_month"]:
            for pid, latest in unrated:
                prem = premises_of(data, pid) or {}
                biz = business_of(data, latest.get("business_id")) or {}
                listed.append((2, "", part(
                    f"{pid} {prem.get('address')}, {biz.get('id')} {biz.get('trading_name')}",
                    (f"Food inspection {latest['id']} on {long_date(latest['inspected_on'])}; no risk category is set, so "
                     "no due date can be worked out. The environmental health manager sets the category."),
                    latest["id"], "no category")))

        listed.sort(key=lambda x: (x[0], x[1]))
        rows = [x[2] for x in listed]
        due_n = sum(1 for p in rows if p["standing"] == "due this month")
        counts_text = (f"{len(food_premises)} food premises held, {len(data.get('lc_food_ratings', {}))} with a "
                       "risk category")
        month_text = (f"{name}, {long_date(first)} to {long_date(last)}: {counts_text}; "
                      + (f"{plural(due_n, 'inspection')} {'falls' if due_n == 1 else 'fall'} due in the month" if due_n else "no inspection falls due in "
                         "the month"))
        if m["authority_month"]:
            month_text += (f". This is the authority's month, so it also lists every inspection overdue at "
                           f"{long_date(today)} and every food premises with no risk category")
        parts = [part("The month", month_text, "IF-1 to IF-5", "on file")] + rows
        settle = [p for p in rows if p["standing"] in ("records disagree", "overdue", "no category")]
        return {**drafts_left_out(m, FIELD, "due lists"), "added_by_the_authority": {
            "case_line": f"The food inspections due in {name}, {m['id']}.",
            "for_whom": "the environmental health manager",
            "parts": parts,
            "sentence": (f"{len(rows)} premises listed: {due_n} due in the month, {len(settle)} to settle first."
                         if rows else "No premises listed."),
        }}

    case_file_operations(
        app, st, base="/inspection-due", param="month", example="2026-12", noun="month of the inspection plan",
        system="licensing system", lookup=lookup, whole=whole, field=FIELD, body=DueListDraft,
        read_op="get_inspection_due_list", read_summary="Get the food inspections due in one month of the inspection plan",
        read_description=(
            "Read one month of the food inspection plan whole, in one call, as a year and month (YYYY-MM): the authority's "
            "month or one of the three after it. First the month as held: its first and last day and whether it is the "
            "authority's month. Then, under added_by_the_authority: case_line; for_whom; parts, each with part, sentence, "
            "source and standing (on file, due this month, overdue, records disagree, no category): the month with its "
            "counts, then each food premises listed, by its due date. Each gives the risk category and its intervention "
            "frequency (IF-1 to IF-5), the last food inspection (the latest food inspection report held, or the date the "
            "category records where none is held) and the next due date worked out; a due date on the first or last day "
            "of the month is in the month. The authority's month also lists every inspection overdue at the authority's "
            "date and every food premises with an inspection but no risk category. Records disagree where the business a "
            "category names is not the one the registry holds at the premises. Then a sentence. The read sets no category "
            "and books no visit. Saved due lists are not part of this read: drafts_on_file only counts them. A month the "
            "system does not plan answers 404 with the month written out."),
        list_op="list_inspection_due_lists", list_summary="List the due lists saved on a month of the inspection plan",
        save_op="save_inspection_due_list",
        save_summary="Save the food inspection due list of a month for the environmental health manager (draft)",
        save_description=(
            "Save the due list of one month: one row for each part, each with what the records show, the source and the "
            "standing (on file, due this month, overdue, records disagree, no category), then the proposal (for the "
            "environmental health manager: the records disagree, settle them before the visits are booked; inspections "
            "are overdue, book them first; premises have no risk category, set one before a visit is due; the inspections "
            "due in the month are listed, book them; or no inspection falls due in the month) and an optional summary. "
            "This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It "
            "changes nothing else: no category is set and no visit is booked. Refused with 422, and nothing saved, when a "
            "standing or the proposal is not one of the words above or no row is sent. A month the system does not plan "
            "answers 404 and nothing is saved."),
        draft_noun="due list", unchanged="No category is set and no visit is booked.")
