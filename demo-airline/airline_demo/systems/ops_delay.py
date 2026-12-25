"""Operations, the part of Flight Delay Code Review: one read of a week's late departures with the delay codes operations
control recorded, each measured against the departure's delay and the causes its events show, and the drafts of the
review.

A departure 5 minutes or more after its scheduled time is a delay to be coded; exactly 5 minutes is a delay, and under 5
is not counted. A delay is coded when its codes are recorded, none is miscellaneous (DC-99), every code's cause is one
the events show and the coded minutes add up to the delay. It has no code when none is recorded, a miscellaneous code
when DC-99 is among its codes, and disagrees when a code's cause is not one the events show or the coded minutes do not
add up to the delay. The read also gives the week's delay minutes by cause and by station.

Nothing here recodes a delay or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import clock, long_date, minutes_between
from ..seed_operations import name_of
from ..seed_ops_delay import THRESHOLD, week_of
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"code_review_drafts": "delay_code_reviews"}
MARKS = ("coded", "no code", "miscellaneous code", "disagrees")
PROPOSALS = ("for the operations control manager, delays to code",
             "for the operations control manager, delay codes to review",
             "for the operations control manager, every delay coded")
LAST = "last"


def _days(week: str) -> tuple[str, str]:
    y, w = int(week[:4]), int(week[6:])
    first = date.fromisocalendar(y, w, 1)
    return first.isoformat(), (first + timedelta(days=6)).isoformat()


def week_or_404(d: dict, today: date, week: str) -> dict:
    asked = (week or "").strip().upper()
    period = week_of(today - timedelta(days=7)) if asked == LAST.upper() else asked
    rec = d.get("op_delay_weeks", {}).get(period)
    if rec is None:
        named = period
        if re.fullmatch(r"20\d\d-W(0[1-9]|[1-4]\d|5[0-3])", period):
            try:
                first, last = _days(period)
                named = f"the week of {long_date(first)} to {long_date(last)}"
            except ValueError:  # the year has no week 53
                pass
        raise not_found("week", period, f"The operations system holds no delay records for {named}. Nothing else was "
                                        "looked up and nothing was saved.")
    return rec


def delay_of(x: dict) -> int:
    return minutes_between(x["scheduled_departure"], x["actual_departure"])


def measure(d: dict, x: dict) -> dict:
    codes = d.get("op_delay_codes", {})
    late = delay_of(x)
    item = f"{x['id']} {x['flight_number']}"
    head = (f"{x['flight_number']} from {name_of(d, x['station_id'])} on {long_date(x['day'])}, scheduled at "
            f"{clock(x['scheduled_departure'])}, off at {clock(x['actual_departure'])}: {plural(late, 'minute')} late. "
            f"The events: {x['events_note']}")
    shows = ", ".join(x["event_causes"]) or "no cause"
    facts = dict(delay_minutes=late, coded_minutes=sum(c["minutes"] for c in x["codes"]),
                 codes=[c["code"] for c in x["codes"]], event_causes=list(x["event_causes"]))
    if not x["codes"]:
        return row(item, "no code", f"{head} No delay code is recorded; the events show {shows}.", x["id"], **facts)
    written = "; ".join(f"{c['code']} {codes[c['code']]['title'].lower()}, {plural(c['minutes'], 'minute')}"
                        for c in x["codes"])
    said = f"{head} Recorded: {written}."
    if any(c["code"] == "DC-99" for c in x["codes"]):
        return row(item, "miscellaneous code", f"{said} DC-99 is miscellaneous and names no cause; the events show "
                                               f"{shows}.", x["id"], **facts)
    wrong = [c["code"] for c in x["codes"] if codes[c["code"]]["cause"] not in x["event_causes"]]
    if wrong:
        return row(item, "disagrees", f"{said} {wrong[0]} stands for {codes[wrong[0]]['cause']}, which the events do not "
                                      f"show; they show {shows}.", x["id"], **facts)
    if facts["coded_minutes"] != late:
        return row(item, "disagrees", f"{said} The coded minutes add up to {facts['coded_minutes']}, against a delay of "
                                      f"{late}.", x["id"], **facts)
    return row(item, "coded", f"{said} The codes agree with the events and add up to the delay.", x["id"], **facts)


def whole(d: dict, rec: dict, today: str) -> dict:
    week = rec["id"]
    deps = sorted((x for x in d.get("op_delayed_departures", {}).values() if x["week"] == week),
                  key=lambda x: x["scheduled_departure"])
    counted = [x for x in deps if delay_of(x) >= THRESHOLD]
    rows = [measure(d, x) for x in counted]
    codes = d.get("op_delay_codes", {})
    by_cause: dict = {}
    for x in counted:
        if not x["codes"]:
            by_cause["not coded"] = by_cause.get("not coded", 0) + delay_of(x)
        for c in x["codes"]:
            cause = codes[c["code"]]["cause"] or "miscellaneous"
            by_cause[cause] = by_cause.get(cause, 0) + c["minutes"]
    by_station: dict = {}
    for x in counted:
        by_station[x["station_id"]] = by_station.get(x["station_id"], 0) + delay_of(x)
    first, last = _days(week)
    under = len(deps) - len(counted)
    return {**as_received(rec, OWN), "week": week, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Delay codes for the week {week}, {long_date(first)} to {long_date(last)}, as operations control "
                     f"recorded them: {plural(len(rows), 'delay')} of {THRESHOLD} minutes or more, "
                     f"{plural(sum(delay_of(x) for x in counted), 'minute')} in all"
                     + (f"; {plural(under, 'departure')} under {THRESHOLD} minutes late not counted." if under else ".")),
        "detail": "No delay to count by cause or by station." if not rows else (
            "Minutes by cause: " + "; ".join(f"{k} {v}" for k, v in sorted(by_cause.items(), key=lambda kv: -kv[1]))
            + ". Minutes by station: " + "; ".join(f"{name_of(d, k)} {v}" for k, v in
                                                   sorted(by_station.items(), key=lambda kv: -kv[1])) + "."),
        "minutes_by_cause": by_cause,
        "minutes_by_station": by_station,
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows) if rows else "No delay to code.",
        "note": "The system recodes no delay and changes no record: the operations control manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/delay-codes", "list_delay_codes", "List the airline's delay codes",
         "List the airline's own delay codes, DC-11 to DC-99: id, title and the cause each stands for. DC-99 is "
         "miscellaneous and stands for no cause. It reads only.")
    def list_delay_codes():
        return listing(list(d().get("op_delay_codes", {}).values()), sentence="The delay codes DC-11 to DC-99.")

    @reg(app, "get", "/delay-weeks/{week}/code-review", "get_delay_code_review",
         "Get a week's late departures with their delay codes measured",
         "Read one week's late departures for the delay code review, in one call. The week is YYYY-Www (an ISO week), "
         "or last for the week before the company's week; the read names the week it read. Under added_by_the_system: "
         "a headline, the delay minutes by cause and by station, and rows: one for each departure 5 minutes or more "
         "late, in order of its scheduled time, each with a standing (coded, no code, miscellaneous code, disagrees), a "
         "sentence with the delay, the events and the codes recorded, the departure as its source, and the facts. "
         "Exactly 5 minutes is a delay; under 5 is not counted. standing_by_item gives the standing of each. The read "
         "recodes nothing. A week the system holds no records for answers 404 with the week written out.")
    def get_delay_code_review(week: str = Path(..., description="The ISO week as YYYY-Www, for example 2026-W47, or last.")):
        return whole(d(), week_or_404(d(), st.settings.airline_today, week), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/delay-weeks/{week}/code-reviews",
                    find=lambda i: week_or_404(d(), st.settings.airline_today, i),
                    field="code_review_drafts", noun="delay code review", list_op="list_delay_code_reviews",
                    save_op="save_delay_code_review", id_name="week", id_param="week",
                    id_desc="The ISO week as YYYY-Www, for example 2026-W47, or last.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The departure, by its delay record id and flight number, for example: DLY-7101 Wrenmoor 101.",
                    who="the operations control manager",
                    unchanged="The delay records and their codes stay as they were, and no delay is recoded.")
