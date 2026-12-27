"""Passenger, the part of Delayed Bag Follow-Up List: one read of a station's open delayed bag files, each with its age,
its last scan and the next step the tracing procedure names, and the drafts of the follow-up list.

A file's age is the days from the day it was reported to the day of the review. A bag a station holds by its last scan
is found and is forwarded. A bag not found is traced by its tag up to day 4 and searched for by its contents from day 5;
on day 21, and after, it is due to be declared lost. A file with no day of report recorded cannot be told. The rows come
oldest first; a file that cannot be told comes last. A file that is closed, or whose bag is declared lost, is not listed.

Nothing in this module closes a file, declares a bag lost or arranges a delivery: every save is a draft, and
ps_bag_declare.py declares a bag lost in the name of a member of staff.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_operations import name_of
from ..seed_ps_bags import CONTENTS_FROM, DECLARE_AFTER
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"follow_up_drafts": "bag_follow_up_lists"}
MARKS = ("to forward", "in tracing", "due to declare lost", "cannot tell")
PROPOSALS = ("for the baggage services manager, bags to declare lost",
             "for the baggage services manager, bag files to complete",
             "for the baggage services manager, found bags to forward",
             "for the baggage services manager, bags in tracing")


def office_or_404(d: dict, sid: str) -> dict:
    asked = (sid or "").strip().upper()
    held = next((o for o in d.get("ps_bag_offices", []) if o["id"] == asked), None)
    if held is None:
        raise not_found("station", asked, "The passenger system holds no bag service office at a station with that id. "
                                          "Nothing else was looked up and nothing was saved.")
    return held


def measure(d: dict, x: dict, today: str) -> dict:
    item = f"{x['id']} tag {x['tag']}"
    head = f"Tag {x['tag']}, {x['passenger']}, {x['flight_number']}"
    last = x["scans"][-1] if x["scans"] else None
    if not x["reported_on"]:
        return row(item, "cannot tell", f"{head}; the day the bag was reported is not recorded, so its age and the next "
                                        "step cannot be told.", x["id"], age_days=None, held_at=None, next_step=None)
    age = days_between(x["reported_on"], today)
    head += f"; reported on {long_date(x['reported_on'])}, {plural(age, 'day')} ago"
    if last:
        where = name_of(d, last["station_id"])
        return row(item, "to forward", f"{head}. Last scan on {long_date(last['on'])} at {where}: {last['text']} "
                                              f"Next step (TR-3): forward the bag from {where} to the passenger's address.",
                   x["id"], age_days=age, held_at=last["station_id"], next_step="TR-3")
    if age >= DECLARE_AFTER:
        edge = ", which is the day to declare it" if age == DECLARE_AFTER else ""
        return row(item, "due to declare lost", f"{head}. No scan recorded since the report. Day {age}{edge}. Next step "
                                                "(TR-4): declare the bag lost and pass the file to the baggage claims desk.",
                   x["id"], age_days=age, held_at=None, next_step="TR-4")
    step, words = (("TR-1", "trace the tag at every station on the route") if age < CONTENTS_FROM else
                   ("TR-2", "search by the contents the passenger described, across the network"))
    return row(item, "in tracing", f"{head}. No scan recorded since the report. Next step ({step}): {words}.", x["id"],
               age_days=age, held_at=None, next_step=step)


def whole(d: dict, office: dict, today: str) -> dict:
    sid = office["id"]
    files = [x for x in d.get("ps_bag_files", {}).values() if x["reported_at"] == sid and x["status"] == "open"]
    rows = [measure(d, x, today) for x in files]
    rows.sort(key=lambda r: (r["facts"]["age_days"] is None, -(r["facts"]["age_days"] or 0), r["source"]))
    steps = "; ".join(f"{p['id']} {p['title'].lower()}: {p['text']}" for p in d.get("ps_tracing_procedure", []))
    return {**as_received(office, OWN), "station": {"id": sid, "name": name_of(d, sid)}, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Open delayed bag files reported at {name_of(d, sid)} on {long_date(today)}: "
                     f"{plural(len(rows), 'file')}, oldest first."),
        "detail": f"The tracing procedure: {steps}",
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows) if rows else "No delayed bag file is open.",
        "note": "This read closes no file, declares no bag lost and arranges no delivery: the baggage services manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/bag-files", "list_bag_files", "List the delayed bag files",
         "List the delayed bag files the bag service offices opened: id, tag, passenger, flight, the station where the "
         "bag was reported, the day it was reported, whether the file is open, closed or declared lost, and the scans "
         "recorded since. A file declared lost through this service also has declaration (who declared the bag lost, on "
         "which day and on which version of the saved follow-up list). A filter by station is optional. It reads only.")
    def list_bag_files(station_id: str | None = Query(None, description="Only the files reported at this station, for example STN-11.")):
        items = [x for x in d().get("ps_bag_files", {}).values()
                 if not station_id or x["reported_at"] == station_id.strip().upper()]
        return listing(items, sentence=f"Found {plural(len(items), 'bag file')}.")

    @reg(app, "get", "/stations/{station_id}/bag-follow-up", "get_bag_follow_up_list",
         "Get a station's open delayed bag files with the next step for each",
         "Read the open delayed bag files reported at one station for the follow-up list, in one call. Under "
         "added_by_the_system: a headline, the tracing procedure TR-1 to TR-4, and rows: one for each open file, oldest "
         "first, each with a standing (to forward, in tracing, due to declare lost, cannot tell), a sentence with "
         "the bag, its age, its last scan and the station holding it, and the next step the procedure names, the file as "
         "its source, and the facts. A bag not found is due to be declared lost on day 21 from its report, and after. A "
         "file with no day of report recorded cannot be told and comes last. standing_by_item gives the standing of each. "
         "The read closes nothing. A station with no bag service office answers 404 with the id written out.")
    def get_bag_follow_up_list(station_id: str = Path(..., description="The station's id, for example STN-11.")):
        return whole(d(), office_or_404(d(), station_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/stations/{station_id}/bag-follow-up-lists", find=lambda i: office_or_404(d(), i),
                    field="follow_up_drafts", noun="bag follow-up list", list_op="list_bag_follow_up_lists",
                    save_op="save_bag_follow_up_list", id_name="station", id_param="station_id",
                    id_desc="The station's id, for example STN-11.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The bag file, by id and tag, for example: DBF-8101 tag 400201.",
                    who="the baggage services manager",
                    unchanged="The bag files and their scans stay as they were: no file is closed and no bag is declared lost.")
