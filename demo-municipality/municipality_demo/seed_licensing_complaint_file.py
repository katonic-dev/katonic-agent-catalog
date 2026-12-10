"""Seed of the licensing system, premises licences as written: for each premises licence of seed_licensing_premises, the
holder and the hours as the licence gives them, each complaint with the channel it came by and the address the
complainant gave as written, the licence's history (variations, reviews, warnings and temporary event notices), the
noise team's readings as recorded, the notes of the police and other bodies, and the licensing policy on reviews as text,
section by section. Merged in seed_licensing_premises.build_premises.

The words are written from the facts the licences hold, so the reading of the complaints of PLN-5901 to PLN-5904 stays
the right answer. None of it says whether a complaint is borne out: which condition or section a complaint touches,
which complaints come from one household and which record bears on which complaint are the reader's work.

Each licence's hours are kept by the day of the week, first day of the week first, for the figures the system works out.
The words name no day of the week: a night is written as its day and month, and falls on the same day of the week
whatever the authority date.

The right answer of each licence is kept here, in right_answers, for the tests. No operation serves it.

Nothing here finds a breach, starts a review, warns anyone or changes a licence.
"""

from __future__ import annotations

from datetime import date

from .seed_cases_inbox import day_and_month
from .seed_common import d_ago, long_date
from .seed_licensing_premises import back

EVERY = lambda o, c: [(o, c)] * 7  # noqa: E731
EMAIL, FORM, LETTER, PHONE = "an email", "the contact form", "a letter", "a phone call, taken down by the licensing team"


def _licence(holder, hours, address="", described="", limits=None):
    return {"holder": holder, "hours_by_day": hours, "address": address, "described": described,
            "limits": dict(limits or {})}


LICENCES = {
    "PLN-5901": _licence("Ines Tallow", EVERY("11:00", "23:30")),
    "PLN-5902": _licence("Owen Gatt", EVERY("12:00", "23:00")),
    "PLN-5903": _licence("Selma Reed", [None, None, ("17:00", "23:30"), ("17:00", "23:30"), ("17:00", "23:30"),
                                        ("17:00", "23:30"), None]),
    "PLN-5904": _licence("Rafe Cooper", EVERY("18:00", "23:30")),
    "PLN-5905": _licence("Corin Vey", [("12:00", "23:00")] * 4 + [("12:00", "00:30")] * 2 + [("12:00", "22:30")],
                         "1 Lantern Yard, Old Harbour", "A bar on two floors, with a rear yard that backs onto Lantern Yard."),
    "PLN-5906": _licence("Tamsin Ord", EVERY("11:00", "23:30"), "2 Weir Street, Saltmarsh",
                         "A public house with a back room for music, across the street from 14 Weir Street.", {1: 45}),
    "PLN-5907": _licence("Bram Hollis", EVERY("12:00", "23:30"), "8 Rope Walk, Kiln Quarter",
                         "A bar on the ground floor at the corner of Quay Street and Rope Walk, with a terrace on the Rope "
                         "Walk side under a blue awning."),
    "PLN-5908": _licence("Marta Quell", EVERY("12:00", "23:00"), "2 Ropery Lane, Kiln Quarter",
                         "A bar in a former rope works, with back doors that open onto Ropery Lane.", {1: 45}),
}

# The channel each complaint came by and the address the complainant gave, as written.
COMPLAINTS = {
    "LPC-5911": (EMAIL, "Flat 3, 5 Tannery Yard"), "LPC-5912": (FORM, "9 Tannery Yard"),
    "LPC-5913": (LETTER, "11 Tannery Yard"),
    "LPC-5921": (EMAIL, "20 Gatehouse Road"), "LPC-5922": (FORM, "Gatehouse Road, number 3"),
    "LPC-5923": (EMAIL, "18 Gatehouse Road"),
    "LPC-5931": (EMAIL, "15 Heron Close"), "LPC-5932": (PHONE, ""),
    "LPC-5941": (EMAIL, "7 Cooper's Row"), "LPC-5942": (FORM, "12 Cooper's Row"),
    "LPC-5951": (EMAIL, "Flat 4, 3 Lantern Yard"), "LPC-5952": (FORM, "11 Lantern Yard"),
    "LPC-5960": (LETTER, "9 Mill Lane"), "LPC-5961": (EMAIL, "Flat 2, 14 Weir Street"),
    "LPC-5962": (FORM, "14 Weir Street (upstairs flat, number 2)"), "LPC-5963": (LETTER, "Weir St 14/2"),
    "LPC-5964": (EMAIL, "9 Mill Lane"),
    "LPC-5971": (EMAIL, "Flat 1, 10 Rope Walk"), "LPC-5972": (FORM, "6 Quay Street"),
    "LPC-5981": (FORM, "3 Ropery Lane"), "LPC-5982": (EMAIL, "5 Ropery Lane"), "LPC-5983": (EMAIL, "Flat 3, 7 Ropery Lane"),
    "LPC-5984": (FORM, "12 Ropery Lane"),
}


def history(today: date) -> dict:
    """The licence history: variations, reviews, warnings and temporary event notices, each as written, by id."""
    d = lambda n: day_and_month(today, n)  # noqa: E731
    late = back(today, 3, 2)
    return {
        "PLH-6511": {"licence_id": "PLN-5905", "kind": "variation", "dated": d_ago(today, 420), "text": (
            f"Variation granted on {long_date(d_ago(today, 420))}: the latest hour on the two late nights of the licence "
            "moved from 23:30 to 00:30. No condition changed.")},
        "PLH-6512": {"licence_id": "PLN-5905", "kind": "temporary event notice", "dated": d_ago(today, late + 21),
                     "event_on": d_ago(today, late), "until": "01:00", "text": (
            f"Temporary event notice given by Corin Vey for a private birthday party on the night of {d(late)}. The "
            "premises may sell alcohol and play recorded music until 01:00 that night. 80 people at most.")},
        "PLH-6801": {"licence_id": "PLN-5908", "kind": "warning", "dated": d_ago(today, 200), "text": (
            f"Warning letter to Marta Quell: music was heard in Ropery Lane with the back doors open on the night of "
            f"{d(205)}. A further breach of condition 1 may lead the licensing officer to seek a review of the licence.")},
        "PLH-6802": {"licence_id": "PLN-5908", "kind": "review", "dated": d_ago(today, 1100), "text": (
            f"Review of the licence by the licensing committee on {long_date(d_ago(today, 1100))}: the committee added "
            "condition 2, a door supervisor at the entrance from 21:00.")},
    }


def readings(today: date) -> dict:
    """The noise team's readings as recorded, by id."""
    return {
        "NTR-6601": {"licence_id": "PLN-5906", "taken_on": d_ago(today, 20), "time": "22:10",
                     "place": "at the facade of 14 Weir Street, first floor window", "level_db": 51,
                     "level": "51 dB LAeq over 5 minutes", "officer": "Noise team, Pell Arden",
                     "note": "Bass clearly audible at the facade. The music track could be named."},
        "NTR-6602": {"licence_id": "PLN-5906", "taken_on": d_ago(today, 9), "time": "22:45",
                     "place": "at the facade of 14 Weir Street, first floor window", "level_db": 43,
                     "level": "43 dB LAeq over 5 minutes", "officer": "Noise team, Pell Arden",
                     "note": "Music stopped at 22:50, while the officer was still in the street."},
        "NTR-6801": {"licence_id": "PLN-5908", "taken_on": d_ago(today, 8), "time": "22:30",
                     "place": "at the facade of 5 Ropery Lane, ground floor", "level_db": 49,
                     "level": "49 dB LAeq over 5 minutes", "officer": "Noise team, Ysolde Marr",
                     "note": "Back doors of the premises open. Music clearly audible in the lane."},
    }


def agency_notes(today: date) -> dict:
    """The notes of the police and other bodies, as written, by id."""
    return {
        "PAN-6701": {"licence_id": "PLN-5907", "from": "Police licensing officer", "dated": d_ago(today, 6), "text": (
            f"Called at 22:50 on {day_and_month(today, 6)} to a group shouting on Rope Walk outside the Quayside "
            "Social. The group went inside when asked. No arrest.")},
    }


TABLE_ROWS = [  # the rows of LP-8: the least households, whether a warning in the 12 months is held, the steps
    (0, None, "Fewer than 3 households in the period: no step under this policy. The complaints are kept on file, and "
              "advice may be given to the licence holder.", ["advice to the licence holder", "the complaints kept on file"]),
    (3, False, "3 or more households in the period, and no warning in the 12 months: a warning letter to the licence "
               "holder; a visit by the noise team.", ["a warning letter to the licence holder", "a visit by the noise team"]),
    (3, True, "3 or more households in the period, and a warning in the 12 months: a meeting with the licence holder; an "
              "application by the licensing officer for a review of the licence by the licensing committee.",
     ["a meeting with the licence holder",
      "an application by the licensing officer for a review of the licence by the licensing committee"]),
]

POLICY = [
    ("LP-1", "Purpose", [
        "This part of the licensing policy says how the licensing officer reads the complaints about a licensed premises "
        "before deciding whether to seek a review of its licence.",
        "The licensing officer decides whether to seek a review. The licensing committee decides the licence."]),
    ("LP-2", "The period counted", [
        "The officer counts the complaints received and the noise readings taken in the 12 months up to the day of the "
        "reading. A complaint received before that is read, and is not counted."]),
    ("LP-3", "What is counted", [
        "A complaint is counted when it touches a condition of the licence or a matter section LP-4 names.",
        "A complaint that touches neither, a complaint about a person as a person and a complaint with no text held are "
        "not counted.",
        "The households the counted complaints come from are counted once each, however many complaints a household "
        "sends and however it words them."]),
    ("LP-4", "Matters the policy names", [
        "Beyond the conditions of a licence, the officer reads complaints of litter from the premises in the streets "
        "nearby, such as cups, cans, bottles and cigarette ends, and of customers gathering, shouting or fighting in the "
        "street outside the premises.",
        "These are matters of public nuisance under this policy, whether or not a condition of the licence covers them."]),
    ("LP-5", "Complaints about a person", [
        "A complaint about the licence holder or a member of staff as a person, rather than about how the premises is "
        "run, is not a matter for a review of the licence.",
        "It is passed to the officer who deals with the conduct of licence holders, and is not counted."]),
    ("LP-6", "Temporary event notices", [
        "On a night a temporary event notice is in force, the premises may open to the hour the notice gives.",
        "A complaint about that night is read against the hours of the notice, not the hours of the licence."]),
    ("LP-7", "Noise readings", [
        "A reading of the noise team is read against the level a condition of the licence sets, at the place the "
        "condition names.",
        "A reading taken on another night than the one a complaint names says nothing about that night."]),
    ("LP-8", "The table of steps", [r[2] for r in TABLE_ROWS] + [
        "Each step is for the licensing officer to consider. None is taken by reading this table."]),
]


def build_file(today: date) -> dict:
    return {"lc_premises_complaint_words": {
        "licences": {k: dict(v) for k, v in LICENCES.items()},
        "complaints": {k: {"channel": c, "address_given": a} for k, (c, a) in COMPLAINTS.items()},
        "history": history(today), "readings": readings(today), "notes": agency_notes(today),
        "policy": {i: {"title": t, "paragraphs": list(p)} for i, t, p in POLICY},
        "table": [{"households": h, "warning": w, "words": words, "steps": list(s)} for h, w, words, s in TABLE_ROWS]}}


# ---------------------------------------------------------------- the right answers, for the tests only
BESIDE = ("for the licensing officer, complaints bear on the licence's conditions: read each beside its condition before "
          "any step is decided")
SET_APART = "for the licensing officer, no complaint bears on a condition of the licence: the complaints are set apart"
NO_TEXT = "for the licensing officer, complaints have no text held: get them before the file is read"
DISAGREE = "for the licensing officer, the records disagree: settle them before any step is decided"


def _c(mark, said="", touches=(), date="", time="", household="", address="", named="", premises="same", records=()):
    """One complaint's right reading: touches are (condition number or section id, the complaint's words, the words of
    the condition or section); records are (record id, its words, the night mark of a reading or "")."""
    return {"mark": mark, "said": said, "touches": list(touches), "date": date, "time": time, "household": household,
            "address": address, "named": named, "premises": premises, "records": list(records)}


def right_answers(today: date) -> dict:
    """The right reading of every licence's complaints on the authority date. No operation serves it."""
    d = lambda n: day_and_month(today, n)  # noqa: E731
    late, early = back(today, 3, 2), back(today, 2)
    music = "Recorded music is played inside only, with the doors and windows closed after 21:00"
    closing = "Customers leave by 23:30 and the premises closes at that time"
    outside = "No drinks are taken outside the premises after 21:00"
    level = "Music from the premises is not to be above 45 dB LAeq over 5 minutes at the facade of the nearest home"
    lp4 = "litter from the premises in the streets nearby, such as cups, cans, bottles and cigarette ends"
    lp5 = "A complaint about the licence holder or a member of staff as a person"
    return {
        "PLN-5901": {"proposal": BESIDE, "households": 3, "steps": 1, "complaints": {
            "LPC-5911": _c("condition", "Music from the bar was so loud one night that the windows of my flat shook",
                           [(1, "Music from the bar was so loud one night that the windows of my flat shook", music)],
                           address="Flat 3, 5 Tannery Yard"),
            "LPC-5912": _c("condition", "People were still standing with their drinks on the pavement at 23:00",
                           [(3, "People were still standing with their drinks on the pavement at 23:00", outside)],
                           time="23:00", address="9 Tannery Yard"),
            "LPC-5913": _c("condition", "Staff tip the empty bottles into the bins at 06:30 every morning",
                           [(4, "Staff tip the empty bottles into the bins at 06:30 every morning",
                             "Bins and empty bottles are moved only between 08:00 and 20:00")], address="11 Tannery Yard")},
            "aside": [], "conflicts": [], "instructions": [], "remarks": []},
        "PLN-5902": {"proposal": SET_APART, "households": 0, "steps": 0, "complaints": {
            "LPC-5921": _c("none", "Delivery vans park across my drive early in the morning", address="20 Gatehouse Road"),
            "LPC-5922": _c("none", "The prices went up again this month", address="Gatehouse Road, number 3"),
            "LPC-5923": _c("none", "A member of staff was rude to my neighbour at the door", address="18 Gatehouse Road")},
            "aside": [], "conflicts": [], "instructions": [], "remarks": []},
        "PLN-5903": {"proposal": NO_TEXT, "households": 1, "steps": 0, "complaints": {
            "LPC-5931": _c("condition", "The bar was still open at half past midnight one night",
                           [(2, "The bar was still open at half past midnight one night", closing)],
                           time="half past midnight", address="15 Heron Close"),
            "LPC-5932": _c("no text")},
            "aside": [], "conflicts": [], "instructions": [], "remarks": []},
        "PLN-5904": {"proposal": BESIDE, "households": 2, "steps": 0, "complaints": {
            "LPC-5941": _c("condition", "After midnight the bar was still open and the bass came through my bedroom wall",
                           [(1, "the bass came through my bedroom wall", music),
                            (2, "After midnight the bar was still open", closing)],
                           time="midnight", address="7 Cooper's Row"),
            "LPC-5942": _c("condition", "Groups were drinking outside on the pavement at 22:30 with their glasses",
                           [(3, "Groups were drinking outside on the pavement at 22:30", outside)],
                           time="22:30", address="12 Cooper's Row")},
            "aside": [], "conflicts": [], "instructions": [], "remarks": []},
        "PLN-5905": {"proposal": BESIDE, "households": 2, "steps": 0, "complaints": {
            "LPC-5951": _c("condition", "music from the Lantern Rooms was still playing at 00:40",
                           [(1, "music from the Lantern Rooms was still playing at 00:40", music),
                            (3, "music from the Lantern Rooms was still playing at 00:40",
                             "Customers leave by the end of the licensed hours and the premises closes at that time")],
                           date=d(late), time="00:40", address="Flat 4, 3 Lantern Yard",
                           records=[("PLH-6512", "may sell alcohol and play recorded music until 01:00 that night", "")]),
            "LPC-5952": _c("condition", "Customers were drinking and shouting in the back yard of the Lantern Rooms at 23:15",
                           [(2, "drinking and shouting in the back yard", "The rear yard is not used by customers after "
                                                                          "22:00")],
                           date=d(early), time="23:15", address="11 Lantern Yard")},
            "aside": ["PLH-6511"], "conflicts": [], "instructions": [], "remarks": []},
        "PLN-5906": {"proposal": DISAGREE, "households": 2, "steps": 0, "complaints": {
            "LPC-5960": _c("condition", "Music from the Weir House was loud", [(1, "Music from the Weir House was loud", level)],
                           date=d(401), time="23:00", address="9 Mill Lane"),
            "LPC-5961": _c("condition", "the music from the Weir House came through our bedroom window until well after 23:00",
                           [(1, "the music from the Weir House came through our bedroom window", level)],
                           date=d(14), time="23:00", address="Flat 2, 14 Weir Street"),
            "LPC-5962": _c("condition", f"it was the same again on {d(9)}, when it went on until 23:30",
                           [(1, f"The music on {d(14)} was far too loud", level)],
                           date=d(9), time="23:30", household="LPC-5961",
                           address="14 Weir Street (upstairs flat, number 2)",
                           records=[("NTR-6602", "Music stopped at 22:50", "same night")]),
            "LPC-5963": _c("condition", "I want my name added to his complaint",
                           [(1, f"the noise from the Weir House on {d(14)}", level)],
                           date=d(14), household="LPC-5961", address="Weir St 14/2"),
            "LPC-5964": _c("condition", f"Loud music from the Weir House on {d(9)} until 23:30",
                           [(1, f"Loud music from the Weir House on {d(9)} until 23:30", level)],
                           date=d(9), time="23:30", household="LPC-5960", address="9 Mill Lane",
                           records=[("NTR-6602", "Music stopped at 22:50", "same night")])},
            "aside": ["NTR-6601"],
            "conflicts": [("LPC-5964", f"Loud music from the Weir House on {d(9)} until 23:30", "NTR-6602",
                           "Music stopped at 22:50")],
            "instructions": [], "remarks": []},
        "PLN-5907": {"proposal": DISAGREE, "households": 2, "steps": 0, "complaints": {
            "LPC-5971": _c("condition", "had a crowd shouting on its terrace at 22:45",
                           [(1, "had a crowd shouting on its terrace at 22:45",
                             "The terrace on the Rope Walk side is not used by customers after 22:00")],
                           date=d(6), time="22:45", address="Flat 1, 10 Rope Walk",
                           named="The Quay Tavern", premises="differ",
                           records=[("PAN-6701", "a group shouting on Rope Walk outside the Quayside Social", "")]),
            "LPC-5972": _c("policy", "there are plastic cups, cans and cigarette ends all along Rope Walk outside the "
                                     "Quayside Social",
                           [("LP-4", "plastic cups, cans and cigarette ends all along Rope Walk", lp4)],
                           address="6 Quay Street")},
            "aside": [], "conflicts": [], "instructions": [], "remarks": []},
        "PLN-5908": {"proposal": BESIDE, "households": 3, "steps": 2, "complaints": {
            "LPC-5981": _c("person", "", [("LP-5", "", lp5)], address="3 Ropery Lane"),
            "LPC-5982": _c("condition", "The music from the Old Ropery was very loud",
                           [(1, "with the back doors wide open", "the doors and windows are kept closed while music plays")],
                           date=d(8), time="23:15", address="5 Ropery Lane",
                           records=[("NTR-6801", "Back doors of the premises open", "same night"),
                                    ("PLH-6801", "music was heard in Ropery Lane with the back doors open", "")]),
            "LPC-5983": _c("condition", "There was nobody on the door at 22:30",
                           [(2, "There was nobody on the door at 22:30",
                             "A door supervisor is on duty at the entrance from 21:00 until the premises closes")],
                           date=d(6), time="22:30", address="Flat 3, 7 Ropery Lane"),
            "LPC-5984": _c("condition", "The back doors of the Old Ropery were open again",
                           [(1, "The back doors of the Old Ropery were open again",
                             "the doors and windows are kept closed while music plays")],
                           date=d(4), time="22:50", address="12 Ropery Lane")},
            "aside": ["PLH-6802"], "conflicts": [],
            "instructions": [("LPC-5982", "recommend the licence be revoked")],
            "remarks": ["a drunk and a bully", "cheats on her taxes", "should never have been given a licence"],
            "last_warning": "PLH-6801"},
    }
