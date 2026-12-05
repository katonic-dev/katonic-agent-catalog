"""Seed of the licensing system, part 9: premises licences for the sale of alcohol and late music (PLN-), each with its
numbered conditions and the residents' complaints about the premises (LPC-). Merged in seed_licensing.build_licensing.

A condition keeps its words as the licence holds them and the words the licensing team files a complaint under it by. A
complaint keeps the day it was received and the text the resident sent, or none where it was taken by phone and no text
is held. A complaint here names no resident. Nothing here finds a breach, starts a review or changes a licence.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

KIND = "premises licence for the sale of alcohol and recorded music"

MUSIC = ("Recorded music is played inside only, with the doors and windows closed after 21:00.",
         ["music", "noise", "loud", "bass", "doors", "windows"])
CLOSING = ("Customers leave by 23:30 and the premises closes at that time.",
           ["closing", "closes", "still open", "midnight", "23:30", "leave"])
OUTSIDE = ("No drinks are taken outside the premises after 21:00.",
           ["outside", "pavement", "drinking", "glasses", "drinks"])
BOTTLES = ("Bins and empty bottles are moved only between 08:00 and 20:00.",
           ["bottles", "bins", "glass"])


def _licence(today, lid, name, premises, hours, conditions, complaints):
    return {"id": lid, "premises_name": name, "premises_id": premises, "kind": KIND, "hours": hours,
            "conditions": [{"number": n, "text": text, "words": list(words)}
                           for n, (text, words) in enumerate(conditions, start=1)],
            "complaints": [{"id": cid, "received_on": d_ago(today, days), "text": text} for cid, days, text in complaints]}


def premises_licence_records(today: date) -> list[dict]:
    p = lambda *a: _licence(today, *a)  # noqa: E731
    return [
        # Every complaint bears on one condition.
        p("PLN-5901", "The Tannery Tap", "PRM-1123", "11:00 to 23:30 every day", [MUSIC, CLOSING, OUTSIDE, BOTTLES], [
            ("LPC-5911", 12, "Music from the bar was so loud one night that the windows of my flat shook. I would like "
                             "someone to look into it."),
            ("LPC-5912", 9, "People were still standing with their drinks on the pavement at 23:00. Two glasses were "
                            "left on my garden wall."),
            ("LPC-5913", 5, "Staff tip the empty bottles into the bins at 06:30 every morning. It wakes the whole "
                            "street.")]),
        # No complaint bears on a condition.
        p("PLN-5902", "Gatehouse Social Club", "PRM-1147", "12:00 to 23:00 every day", [MUSIC, CLOSING], [
            ("LPC-5921", 15, "Delivery vans park across my drive early in the morning. I cannot get my car out."),
            ("LPC-5922", 8, "The prices went up again this month. A pint now costs more than in the city centre."),
            ("LPC-5923", 3, "A member of staff was rude to my neighbour at the door. Nobody apologised.")]),
        # A complaint taken by phone with no text held.
        p("PLN-5903", "Heron Close Wine Bar", "PRM-1149", "17:00 to 23:30, four evenings a week", [MUSIC, CLOSING], [
            ("LPC-5931", 11, "The bar was still open at half past midnight one night. Customers were singing in the "
                             "close until one."),
            ("LPC-5932", 6, None)]),
        # A complaint that bears on two conditions.
        p("PLN-5904", "Cooper's Row Music Bar", "PRM-1160", "18:00 to 23:30 every day", [MUSIC, CLOSING, OUTSIDE], [
            ("LPC-5941", 7, "After midnight the bar was still open and the bass came through my bedroom wall. "
                            "I had work the next day."),
            ("LPC-5942", 4, "Groups were drinking outside on the pavement at 22:30 with their glasses.")]),
    ]


def build_premises(today: date) -> dict:
    return {"lc_premises_licences": {r["id"]: r for r in premises_licence_records(today)}}
