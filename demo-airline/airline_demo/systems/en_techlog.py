"""Engineering, the part of Technical Log Completeness Check: one read of a day's technical log entries with each entry
checked for the fields its action needs, and the drafts of the check.

Every entry needs a defect description and a certifying signature. A rectified entry also needs the rectification and,
where a part was replaced, the part number. A deferred entry also needs a deferral reference the engineering system
holds. An entry with every field its action needs is complete; one that lacks any is incomplete, with each field named.
An entry whose action is not stated cannot be told. The rows come in entry order.

Nothing here certifies an entry or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"completeness_drafts": "tech_log_checks"}
MARKS = ("complete", "incomplete", "cannot tell")
PROPOSALS = ("for the technical records supervisor, entries to complete",
             "for the technical records supervisor, entries to review",
             "for the technical records supervisor, every entry complete")
LAST = "last"


def day_or_404(d: dict, today: date, day: str) -> dict:
    asked = (day or "").strip().lower()
    when = (today - timedelta(days=1)).isoformat() if asked == LAST else asked
    held = next((x for x in d.get("en_tech_log_days", []) if x["id"] == when), None)
    if held is None:
        named = long_date(when) if re.fullmatch(r"20\d\d-\d\d-\d\d", when) else when
        raise not_found("day", when, f"The engineering system holds no technical log entries for {named}. Nothing else "
                                     "was looked up and nothing was saved.")
    return held


def measure(d: dict, x: dict) -> dict:
    item = f"{x['id']} {x['aircraft_id']}"
    head = f"{x['aircraft_id']}, chapter {x['chapter']}: {x['defect'] or 'no defect description'}"
    if not x["action"]:
        return row(item, "cannot tell", f"{head} The action taken is not stated, so which fields the entry needs cannot "
                                        "be told.", x["id"], action=None, missing=[])
    missing = []
    if not x["defect"]:
        missing.append("the defect description")
    if x["action"] == "rectified":
        if not x["rectification"]:
            missing.append("the rectification")
        if x["part_replaced"] and not x["part_number"]:
            missing.append("the part number of the part replaced")
        said = f"{head} Rectified: {x['rectification'] or 'no rectification written.'}"
        if x["part_replaced"] and x["part_number"]:
            said += f" Part {x['part_number']} fitted."
    else:
        ref = x["deferral_reference"]
        if not ref:
            missing.append("the deferral reference")
        elif ref not in d.get("en_defects", {}):
            missing.append(f"a deferral reference the system holds ({ref} is not one)")
        said = f"{head} Deferred under {ref or 'no reference'}."
    if not x["certifying_signature"]:
        missing.append("the certifying signature")
    else:
        said += f" Signed {x['certifying_signature']}."
    if missing:
        return row(item, "incomplete", f"{said} Missing: {'; '.join(missing)}.", x["id"], action=x["action"],
                   missing=missing)
    return row(item, "complete", f"{said} Every field the entry needs is written.", x["id"], action=x["action"],
               missing=[])


def whole(d: dict, rec: dict, today: str) -> dict:
    entries = [x for x in d.get("en_tech_log", {}).values() if x["day"] == rec["id"]]
    rows = [measure(d, x) for x in sorted(entries, key=lambda x: x["id"])]
    return {**as_received(rec, OWN), "day": rec["id"], "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": f"Technical log entries of {long_date(rec['id'])}: {plural(len(rows), 'entry', 'entries')}.",
        "detail": ("Every entry needs a defect description and a certifying signature; a rectified entry also needs the "
                   "rectification and, where a part was replaced, its part number; a deferred entry also needs a deferral "
                   "reference the system holds."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system certifies no entry and changes no record: the technical records supervisor decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/tech-log-entries", "list_tech_log_entries", "List the technical log entries",
         "List the technical log entries line maintenance wrote: id, day, aircraft, system chapter, defect, action, "
         "rectification, part replaced and its number, deferral reference and certifying signature, each empty where not "
         "written. It reads only.")
    def list_tech_log_entries():
        items = list(d().get("en_tech_log", {}).values())
        return listing(items, sentence=f"Found {plural(len(items), 'technical log entry', 'technical log entries')}.")

    @reg(app, "get", "/tech-log-days/{day}/completeness-check", "get_tech_log_completeness_check",
         "Get a day's technical log entries checked for the fields each needs",
         "Read one day's technical log entries for the completeness check, in one call. The day is YYYY-MM-DD, or last for "
         "the day before the company date; the read names the day it read. Under added_by_the_system: a headline, what "
         "each kind of entry needs, and rows: one for each entry, in entry order, each with a standing (complete, "
         "incomplete, cannot tell), a sentence with the entry and each field missing, the entry as its source, and the "
         "facts. A deferral reference the system does not hold counts as missing. An entry whose action is not stated "
         "cannot be told. standing_by_item gives the standing of each. The read certifies nothing. A day the system holds "
         "no entries for answers 404 with the day written out.")
    def get_tech_log_completeness_check(day: str = Path(..., description="The day as YYYY-MM-DD, for example 2026-11-28, or last.")):
        return whole(d(), day_or_404(d(), st.settings.airline_today, day), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/tech-log-days/{day}/completeness-checks",
                    find=lambda i: day_or_404(d(), st.settings.airline_today, i),
                    field="completeness_drafts", noun="technical log completeness check",
                    list_op="list_tech_log_completeness_checks", save_op="save_tech_log_completeness_check",
                    id_name="day", id_param="day", id_desc="The day as YYYY-MM-DD, for example 2026-11-28, or last.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The entry, by id and aircraft, for example: TLG-9101 ACF-301.",
                    who="the technical records supervisor",
                    unchanged="The technical log entries stay as they were, and no entry is certified.")
