"""Seed of the council system, the interests part: the register of members' interests (MIR-), and the agendas of meetings
to come (AGD-) with each item's businesses, premises and districts. Merged in seed_council.build_council.

A register entry keeps the member, the kind of interest, what it is in (a business or a premises of the registry by its
id, or a district for a member's home, which the register keeps without the address) and the day it was registered. An
agenda keeps the committee, the meeting date, the members who sit on it and its items. Nothing here makes a finding about
a member.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead

C = "Councillor "


def _interest(today, iid, member, kind, registered, *, business=None, premises=None, district=None):
    return {"id": iid, "member": C + member, "kind": kind, "business_id": business, "premises_id": premises,
            "district": district, "registered_on": d_ago(today, registered)}


def interest_records(today: date) -> list[dict]:
    i = lambda *a, **k: _interest(today, *a, **k)  # noqa: E731
    return [
        i("MIR-4801", "Petra Vane", "employment", 400, business="BUS-2108"),
        i("MIR-4802", "Petra Vane", "home", 400, district="Old Harbour"),
        i("MIR-4803", "Osric Blume", "a trustee", 380, business="BUS-2168"),
        i("MIR-4804", "Osric Blume", "home", 380, district="Ferry Row"),
        i("MIR-4805", "Hana Marsh", "home", 420, district="Kiln Quarter"),
        i("MIR-4806", "Teo Brand", "a member", 350, business="BUS-2150"),
        i("MIR-4807", "Teo Brand", "home", 350, district="Saltmarsh"),
        i("MIR-4808", "Lise Carrow", "home", 300, district="Northgate"),
        i("MIR-4809", "Ines Moor", "home", 310, district="Old Harbour"),
        i("MIR-4810", "Bram Hollis", "land owned", 390, premises="PRM-1104"),
        i("MIR-4811", "Bram Hollis", "home", 390, district="Saltmarsh"),
        i("MIR-4812", "Ada Merrow", "home", 360, district="Northgate"),
        i("MIR-4813", "Pia Strand", "home", 330, district="Ferry Row"),
        i("MIR-4814", "Oren Vass", "home", 370, district="Old Harbour"),
    ]


def _agenda(today, aid, committee, meeting_in, members, items):
    return {"id": aid, "committee": committee, "meeting_date": d_ahead(today, meeting_in),
            "members": [C + m for m in members],
            "items": [{"number": n, "title": title, "businesses": list(b), "premises": list(p), "districts": list(dist)}
                      for n, (title, b, p, dist) in enumerate(items, start=1)]}


def agenda_records(today: date) -> list[dict]:
    a = lambda *x: _agenda(today, *x)  # noqa: E731
    return [
        # No registered interest touches an item.
        a("AGD-4701", "Transport Committee", 18,
          ["Petra Vane", "Osric Blume", "Hana Marsh", "Teo Brand", "Lise Carrow", "Ines Moor"],
          [("Cleaning of the bus shelters", ["BUS-2161"], [], []),
           ("Taxi licence fees for the coming year", [], [], [])]),
        # A trustee of the youth club a grant is for, and land the item concerns.
        a("AGD-4702", "Community Services Committee", 22,
          ["Osric Blume", "Pia Strand", "Ada Merrow", "Oren Vass", "Bram Hollis"],
          [("Grant to the Ferry Row youth club", ["BUS-2168"], [], []),
           ("Lease of 14 Quay Street as a youth drop-in", [], ["PRM-1104"], []),
           ("Library opening hours", [], [], [])]),
        # A member's home in the district an item covers.
        a("AGD-4703", "Planning and Environment Committee", 26,
          ["Hana Marsh", "Lise Carrow", "Ines Moor", "Petra Vane"],
          [("Kiln Quarter conservation area appraisal", [], [], ["Kiln Quarter"]),
           ("Tree preservation order review", [], [], [])]),
        # A member who sits on the committee with no register entry.
        a("AGD-4704", "Finance and Resources Committee", 10,
          ["Oren Vass", "Ada Merrow", "Wren Tallis", "Pia Strand"],
          [("Northgate depot fleet replacement", [], [], []),
           ("Treasury management mid-year report", [], [], [])]),
    ]


def build_interests(today: date) -> dict:
    from .seed_council_interest_papers import build_interest_papers, new_agenda_records, new_interest_records
    return {"cn_member_interests": {r["id"]: r for r in interest_records(today) + new_interest_records(today)},
            "cn_agendas": {r["id"]: r for r in agenda_records(today) + new_agenda_records(today)},
            **build_interest_papers(today)}
