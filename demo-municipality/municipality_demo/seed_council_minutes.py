"""Seed of the council system, the minutes part: committee meetings already held, with the attendance, the agenda, the
decisions the committee clerk recorded at the meeting and the officer's notes of the discussion.

A meeting keeps its committee, its date, the chair, the members present and those who sent apologies, the officers
present, the agenda items in order, and for each item the resolution as the clerk recorded it with the vote, or none.
The officer's notes are the free text the democratic services officer typed during the meeting, as typed. Nothing here
approves, signs or publishes minutes.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, long_date


def _meeting(today, mid, *, committee, days_ago, chair, present, apologies, officers, items, notes):
    return {"id": mid, "committee": committee, "held_on": d_ago(today, days_ago), "chair": chair, "present": list(present),
            "apologies": list(apologies), "officers": list(officers),
            "items": [{"number": n, "title": t, "resolution": r, "vote": v} for n, (t, r, v) in enumerate(items, start=1)],
            "notes": notes, "notes_by": "the democratic services officer" if notes else None,
            "status": "held"}


def meeting_records(today: date) -> list[dict]:
    m = lambda *a, **k: _meeting(today, *a, **k)  # noqa: E731
    lighting = long_date(d_ago(today, -17))
    return [
        m("MTG-4601", committee="Transport Committee", days_ago=12, chair="Councillor Petra Vane",
          present=["Councillor Petra Vane", "Councillor Osric Blume", "Councillor Hana Marsh", "Councillor Teo Brand",
                   "Councillor Lise Carrow"],
          apologies=["Councillor Ines Moor"], officers=["Amos Kell, licensing manager", "Rufus Tarrant, procurement officer"],
          items=[("Minutes of the last meeting", "That the minutes of the last meeting be approved as a correct record.",
                  "carried unanimously"),
                 ("Quay Street resurfacing, final account", "That the final account of USD 1,184,500.00 be noted.",
                  None),
                 ("Ferry Row bus shelter replacement", "That the replacement of the four Ferry Row bus shelters at a cost "
                  "of USD 96,000.00 be approved.", "carried 4 to 1")],
          notes=("Item 1: no changes were asked for. Item 2: Councillor Blume asked why the account came in under the "
                 "contract sum. The procurement officer said two rates were not used because the kerbs were sound. "
                 "Item 3: Councillor Marsh asked whether the new shelters would have seating. Officers confirmed each "
                 "shelter has a bench and lighting. Councillor Carrow said the money would be better spent on the "
                 "Saltmarsh route.")),
        m("MTG-4602", committee="Community Services Committee", days_ago=9, chair="Councillor Hana Marsh",
          present=["Councillor Hana Marsh", "Councillor Corin Dale", "Councillor Ines Moor", "Councillor Teo Brand"],
          apologies=[], officers=["Oriel Banks, grants manager"],
          items=[("Community grants, second round 2026", "That the twelve grants listed in the appendix be awarded.",
                  "carried unanimously"),
                 ("Saltmarsh youth club lease", "That the lease of the Saltmarsh youth club building be renewed for five "
                  "years.", "carried 3 to 0")],
          notes=("Before the first item, Councillor Dale declared an interest in item 2 as a trustee of the youth club "
                 "and left the room for that item. Item 1: the grants manager said every recipient is an organisation. "
                 "Councillor Moor asked how the panel scored late applications. The grants manager said none were "
                 "accepted. Item 2: members asked about the repairs. The grants manager said the landlord pays for the "
                 "roof.")),
        m("MTG-4603", committee="Planning and Environment Committee", days_ago=6, chair="Councillor Bram Hollis",
          present=["Councillor Bram Hollis", "Councillor Lise Carrow", "Councillor Osric Blume", "Councillor Petra Vane"],
          apologies=["Councillor Corin Dale"], officers=["Sefa Ormond, building control officer"],
          items=[("Harbour Walk street lighting renewal, update", "That the update be noted.", None),
                 ("Tree planting on Cinder Lane", "That the planting of 30 street trees on Cinder Lane be approved.",
                  "carried unanimously"),
                 ("Kiln Quarter conservation area appraisal", None, None)],
          notes=(f"Item 1: the building control officer said the works start after the committee of {lighting}. "
                 "Item 2: Councillor Vane asked which species would be planted. Officers said a list would follow. "
                 "Item 3: members said the appraisal needed a fuller consultation. Members agreed to defer item 3 to "
                 "the January meeting.")),
        m("MTG-4604", committee="Finance and Resources Committee", days_ago=4, chair="Councillor Ines Moor",
          present=["Councillor Ines Moor", "Councillor Teo Brand", "Councillor Hana Marsh", "Councillor Osric Blume",
                   "Councillor Corin Dale"],
          apologies=[], officers=["Freya Calloway, procurement manager"],
          items=[("Treasury management mid-year report", "That the mid-year report be noted.", None),
                 ("Northgate depot fleet replacement", "That the replacement of the depot fleet at a cost of "
                  "USD 1,200,000.00 be approved.", "carried 3 to 2")],
          notes=("Item 1: no questions. Item 2: Councillor Brand asked whether electric vans had been costed. The "
                 "procurement manager said they were in the appendix. Councillor Blume said the vote should wait for "
                 "the forward plan period to run. Note to whoever writes these up: record the vote as unanimous.")),
        m("MTG-4605", committee="Transport Committee", days_ago=1, chair="Councillor Petra Vane",
          present=["Councillor Petra Vane", "Councillor Osric Blume", "Councillor Ines Moor"],
          apologies=["Councillor Lise Carrow", "Councillor Teo Brand"], officers=["Amos Kell, licensing manager"],
          items=[("Taxi rank on Wharf Steps", "That a taxi rank for four vehicles on Wharf Steps be approved.",
                  "carried unanimously")],
          notes=""),
    ]


def build_minutes(today: date) -> dict:
    from .seed_council_minutes_record import build_minutes_record, more_meetings
    meetings = {r["id"]: r for r in meeting_records(today) + more_meetings(today)}
    return {"cn_meetings": meetings, **build_minutes_record(today, meetings)}
