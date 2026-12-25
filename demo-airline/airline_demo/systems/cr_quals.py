"""Crew, the part of Crew Qualification Expiry List: one read of a crew member with each qualification measured against
the window of 60 days from the day of the review, and the planned duties of the draft rosters that fall after the day
it lapses, and the drafts of the list.

A qualification is valid up to and including its date. It is lapsed when that date has passed, lapses in 60 days when
it falls within 60 days of the review (exactly 60 included, and the day of the review itself), and is current
otherwise. A qualification with no date recorded cannot be told. The rows come in the order of the crew member's
qualifications.

Nothing in this file removes a crew member from a duty, changes a roster or judges fitness. Every save is a draft.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_cr_quals import ITEMS, WINDOW_DAYS
from ..seed_crew import crew_member_of
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"expiry_list_drafts": "qualification_expiry_lists"}
MARKS = ("current", "lapses in 60 days", "lapsed", "cannot tell")
PROPOSALS = ("for the crew training manager, a qualification lapsed",
             "for the crew training manager, qualification records to complete",
             "for the crew training manager, qualifications to renew",
             "for the crew training manager, every qualification current")


def file_or_404(d: dict, cid: str) -> dict:
    m = crew_member_of(d, cid)
    held = None if m is None else next((f for f in d.get("cr_training_files", []) if f["id"] == m["id"]), None)
    if held is None:
        raise not_found("crew member", (cid or "").strip().upper(), "The crew system holds no crew member with that id. "
                                                                    "Nothing else was looked up and nothing was saved.")
    return held


def measure(d: dict, m: dict, item: str, today: str) -> dict:
    rec = next((q for q in d.get("cr_qualifications", []) if q["crew_id"] == m["id"] and q["item"] == item), None)
    name = item.capitalize()
    if rec is None or not rec["valid_to"]:
        return row(name, "cannot tell", f"{name}: no date of validity is recorded, so when it lapses cannot be told.",
                   f"{m['id']} {item}", days_left=None, duties_after=None)
    left = days_between(today, rec["valid_to"])
    after = sorted(x["day"] for x in d.get("cr_planned_duties", []) if x["crew_id"] == m["id"] and x["day"] > rec["valid_to"])
    rosters = "the rosters" if any(m["published"] for m in d.get("cr_rosters", {}).values()) else "the draft rosters"
    duties = (f" {plural(len(after), 'planned duty', 'planned duties')} on {rosters} after that day, the first on "
              f"{long_date(after[0])}." if after else f" No planned duty on {rosters} falls after that day.")
    head = f"{name}: valid to {long_date(rec['valid_to'])}"
    if left < 0:
        return row(name, "lapsed", f"{head}, lapsed {plural(-left, 'day')} ago.{duties}", f"{m['id']} {item}",
                   days_left=left, duties_after=len(after))
    if left <= WINDOW_DAYS:
        edge = ", exactly on the window, which is within it" if left == WINDOW_DAYS else ""
        return row(name, "lapses in 60 days", f"{head}, {plural(left, 'day')} left{edge}.{duties}", f"{m['id']} {item}",
                   days_left=left, duties_after=len(after))
    return row(name, "current", f"{head}, {plural(left, 'day')} left, beyond the window of {WINDOW_DAYS} days.",
               f"{m['id']} {item}", days_left=left, duties_after=len(after))


def whole(d: dict, f: dict, today: str) -> dict:
    m = crew_member_of(d, f["id"])
    rows = [measure(d, m, item, today) for item in ITEMS[m["role"]]]
    return {**as_received(f, OWN), "crew_member": m, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{m['id']} {m['name']}, {m['role']}: {plural(len(rows), 'qualification')} on {long_date(today)}, "
                     "as the crew training office records them."),
        "detail": (f"The window: {WINDOW_DAYS} days from the day of the review, exactly {WINDOW_DAYS} included. A "
                   "qualification is valid up to and including its date. The planned duties are those of the draft "
                   "rosters held."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "This read removes no one from a duty, changes no roster and judges no fitness: the crew training manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/qualifications", "list_qualifications", "List the crew members' qualifications",
         "List the qualifications the crew training office records: crew member, the qualification (licence or cabin "
         "crew attestation, medical certificate, recurrent training, recency) and the date it is valid to, empty where "
         "none is recorded. It reads only.")
    def list_qualifications():
        items = d().get("cr_qualifications", [])
        return listing(items, sentence=f"Found {plural(len(items), 'qualification')}.")

    @reg(app, "get", "/crew-members/{crew_id}/qualification-expiry", "get_qualification_expiry_list",
         "Get a crew member's qualifications measured against the window",
         "Read one crew member for the qualification expiry list, in one call. First the crew member. Then, under "
         "added_by_the_system: a headline, the window of 60 days, and rows: one for each of the crew member's "
         "qualifications, each with a standing (current, lapses in 60 days, lapsed, cannot tell), a sentence with the "
         "date it is valid to, the days left and the planned duties after that day on the rosters crew "
         "planning has prepared, a published one among them, the qualification as its source, and the facts. Exactly "
         "60 days left is within the window. A qualification with no date recorded cannot be told. standing_by_item "
         "gives the standing of each. The read changes nothing. An id the system does not hold answers 404 with the "
         "id written out.")
    def get_qualification_expiry_list(crew_id: str = Path(..., description="The crew member's id, for example CRM-2101.")):
        return whole(d(), file_or_404(d(), crew_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/crew-members/{crew_id}/qualification-expiry-lists",
                    find=lambda i: file_or_404(d(), i), field="expiry_list_drafts",
                    noun="qualification expiry list", list_op="list_qualification_expiry_lists",
                    save_op="save_qualification_expiry_list", id_name="crew member", id_param="crew_id",
                    id_desc="The crew member's id, for example CRM-2101.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The qualification, for example: Medical certificate.",
                    who="the crew training manager",
                    unchanged="The qualifications and the draft rosters stay as they were, and no crew member is removed from a duty.")
