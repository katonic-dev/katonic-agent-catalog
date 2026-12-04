"""Engineering, the part of Repetitive Defect Report: one read of an aircraft's defects of the last 60 days grouped by
system chapter, each chapter measured against the repeat rule, and the drafts of the report.

A chapter is repetitive when three or more defects were recorded on it within 15 days, first to last; exactly 15 days is
within. Any other chapter is not repetitive. Defects with no chapter recorded cannot be grouped and are one row marked
cannot tell. The rows come repetitive first, then cannot tell, then not repetitive, each in chapter order.

Nothing here decides an engineering action or changes a record. Every save is a draft.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, reg
from ..seed_common import days_between, long_date
from ..seed_eng_repeats import LOOK_BACK_DAYS, REPEAT_COUNT, REPEAT_DAYS
from ..seed_operations import aircraft_of
from .en_due import file_or_404
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"repeat_report_drafts": "repetitive_defect_reports"}
MARKS = ("repetitive", "not repetitive", "cannot tell")
PROPOSALS = ("for the reliability engineer, repetitive defects to review",
             "for the reliability engineer, defect records to complete",
             "for the reliability engineer, no repetitive defect")
ORDER = {"repetitive": 0, "cannot tell": 1, "not repetitive": 2}


def _entries(xs: list[dict]) -> str:
    return "; ".join(f"{x['id']} on {long_date(x['day'])}: {x['defect']} {x['rectification'].rstrip('.')}" for x in xs)


def tightest(days: list[str]) -> int | None:
    """The fewest days, first to last, over which REPEAT_COUNT of the days fall, or None with fewer of them."""
    if len(days) < REPEAT_COUNT:
        return None
    return min(days_between(days[i], days[i + REPEAT_COUNT - 1]) for i in range(len(days) - REPEAT_COUNT + 1))


def whole(d: dict, rec: dict, today: str) -> dict:
    a = aircraft_of(d, rec["id"])
    since = (date.fromisoformat(today) - timedelta(days=LOOK_BACK_DAYS)).isoformat()
    mine = sorted((x for x in d.get("en_defect_history", []) if x["aircraft_id"] == a["id"] and x["day"] >= since),
                  key=lambda x: (x["day"], x["id"]))
    rows = []
    for chapter in sorted({x["chapter"] for x in mine if x["chapter"]}, key=lambda c: int(c.split()[0])):
        xs = [x for x in mine if x["chapter"] == chapter]
        span = tightest([x["day"] for x in xs])
        head = f"Chapter {chapter}: {plural(len(xs), 'defect')} in the last {LOOK_BACK_DAYS} days. {_entries(xs)}."
        if span is not None and span <= REPEAT_DAYS:
            edge = ", exactly the limit, which is within it" if span == REPEAT_DAYS else ""
            rows.append(row(f"Chapter {chapter}", "repetitive", f"{head} {REPEAT_COUNT} of them within {span} days, first "
                                                                f"to last{edge}: repetitive.", f"{a['id']} chapter {chapter}",
                            defects=len(xs), tightest_days=span))
        else:
            why = (f"the tightest {REPEAT_COUNT} fall over {span} days, beyond {REPEAT_DAYS}" if span is not None
                   else f"fewer than {REPEAT_COUNT}")
            rows.append(row(f"Chapter {chapter}", "not repetitive", f"{head} Not repetitive: {why}.",
                            f"{a['id']} chapter {chapter}", defects=len(xs), tightest_days=span))
    loose = [x for x in mine if not x["chapter"]]
    if loose:
        rows.append(row("No chapter recorded", "cannot tell", f"{plural(len(loose), 'defect')} with no chapter recorded, "
                                                              f"so the repeat rule cannot be applied. {_entries(loose)}.",
                        f"{a['id']} no chapter", defects=len(loose), tightest_days=None))
    rows.sort(key=lambda r: ORDER[r["standing"]])
    return {**as_received(rec, OWN), "aircraft": a, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{a['id']} {a['name']}, {a['kind']}: {plural(len(mine), 'defect')} recorded from {long_date(since)} "
                     f"to {long_date(today)}, over {plural(len(rows), 'row')}."),
        "detail": (f"The repeat rule: {REPEAT_COUNT} or more defects on one chapter within {REPEAT_DAYS} days, first to "
                   f"last; exactly {REPEAT_DAYS} days is within."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system decides no engineering action and changes no record: the reliability engineer decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/defect-history", "list_defect_history", "List the defects recorded on the aircraft",
         "List the defects the reliability office keeps for the last 60 days: id, aircraft, day, system chapter (empty "
         "where not recorded), the defect and its rectification. It reads only.")
    def list_defect_history():
        items = d().get("en_defect_history", [])
        return listing(items, sentence=f"Found {plural(len(items), 'defect')}.")

    @reg(app, "get", "/aircraft/{aircraft_id}/repetitive-defects", "get_repetitive_defect_report",
         "Get an aircraft's defects by system chapter measured against the repeat rule",
         "Read one aircraft for its repetitive defect report, in one call. First the aircraft. Then, under "
         "added_by_the_system: a headline, the repeat rule (3 or more defects on one chapter within 15 days, first to "
         "last), and rows: one for each chapter with defects in the last 60 days and one for the defects with no chapter, "
         "repetitive first, each with a standing (repetitive, not repetitive, cannot tell), a sentence with each defect "
         "and its rectification and the tightest span, the chapter as its source, and the facts. Exactly 15 days is "
         "within. standing_by_item gives the standing of each. The read decides nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_repetitive_defect_report(aircraft_id: str = Path(..., description="The aircraft's id, for example ACF-301.")):
        return whole(d(), file_or_404(d(), aircraft_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/aircraft/{aircraft_id}/repetitive-defect-reports", find=lambda i: file_or_404(d(), i),
                    field="repeat_report_drafts", noun="repetitive defect report",
                    list_op="list_repetitive_defect_reports", save_op="save_repetitive_defect_report",
                    id_name="aircraft", id_param="aircraft_id", id_desc="The aircraft's id, for example ACF-301.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The chapter, for example: Chapter 21 air conditioning.",
                    who="the reliability engineer",
                    unchanged="The defect records stay as they were, and no engineering action is decided.")
