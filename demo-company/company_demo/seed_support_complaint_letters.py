"""Seed of the support system, group 2, the complaints: each complaint's letter in the customer's own words.

A complaint arrives as a letter, by email, to the complaints team. The letter is the complaint's own record, LTR-4701 to
LTR-4706, one for each complaint CMP-4701 to CMP-4706, and the register keeps its id. The letter holds the points the
customer raises, in the customer's words, and nothing else does: the register no longer holds the points as a list.
Reading the letter is the model's work. Some points rest on records the support system holds, some name a record it does
not hold, and some no record holds at all.

POINTS is the right answer for each letter: the points a careful reader finds, each with words of the letter that raise
it, the records a right look-up finds for it and whether they support it. It is kept with the seed for the tests and for
SCENARIOS.md, and no operation serves it.

Every date in a letter is worked out from the company's date, so the letters read the same whatever date the company is
started on. No letter names a weekday or a day relative to another.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, long_date

# (letter, complaint, contact, the name and role as signed, the customer's name, days before the company date, time,
# subject)
LETTERS = [
    ("LTR-4701", "CMP-4701", "CNT-2615", "Sybil Marwood, office manager", "Jessop and Wray Builders", 6, "10:00",
     "Formal complaint: delivery of order ORD-4561"),
    ("LTR-4702", "CMP-4702", "CNT-2603", "Fabian Coyle, branch manager", "Corrin Building Supplies", 25, "14:00",
     "Formal complaint: invoice TD-INV-55562 for order ORD-4562"),
    ("LTR-4703", "CMP-4703", "CNT-2606", "Gwendolen Shaw, asset manager", "Easterby Housing Trust", 8, "11:00",
     "Formal complaint: missed engineer visits at Wharf Terrace"),
    ("LTR-4704", "CMP-4704", "CNT-2608", "Quentin Ashe, contracts manager", "Fallowfield Mechanical", 5, "11:00",
     "Complaint about a call to your service line"),
    ("LTR-4705", "CMP-4705", "CNT-2611", "Nell Garside, service manager", "Gorsemoor Heating Services", 10, "09:00",
     "Formal complaint: zone valve GH-ZV-118, Unit 7, Ferry Row Trade Park"),
    ("LTR-4706", "CMP-4706", "CNT-2627", "Dafydd Pryor, store manager", "Upholland Agricultural Supplies", 3, "16:00",
     "Complaint about the delivery of ORD-4566"),
]


def bodies(t: date) -> dict:
    ld = lambda n: long_date(d_ago(t, n))  # noqa: E731
    return {
        "LTR-4701": (
            "Dear Tarnwell customer service,\n\n"
            "I am writing to make a formal complaint about order ORD-4561, two pallets of 28 mm press-fit tees for our "
            "site at Calder Mews.\n\n"
            f"The order was confirmed for delivery on {ld(11)}. When I rang your service line on {ld(12)} to check it, "
            f"I was told the pallets would be with us first thing on {ld(11)} without fail. They did not come that day, "
            "and our two fitters stood on site with nothing to fit.\n\n"
            f"The pallets finally came on {ld(7)}. The driver left them outside our site gate, which was locked, with "
            "nobody there to sign for them. Our foreman found them later that afternoon, and one pallet had its "
            "wrapping torn open.\n\n"
            "Your adviser also said someone would call me back as soon as the driver had a time. Nobody ever called.\n\n"
            "We have bought from Tarnwell for many years and have not had a delivery handled like this before. To make "
            "up for the time our fitters stood idle, we ask for a goodwill credit of USD 250.00 against our account.\n\n"
            "Yours faithfully,\nSybil Marwood\nOffice manager, Jessop and Wray Builders"),
        "LTR-4702": (
            "Dear Sir or Madam,\n\n"
            f"Order ORD-4562 was for 60 isolation valves, 28 mm. Your delivery on {ld(30)} brought 48. Our storeman "
            "counted them on the day, and your own delivery note shows 48 as well.\n\n"
            "Your invoice TD-INV-55562 nevertheless charges us for all 60 valves, USD 744.00 in total, so we have been "
            "billed for 12 valves we never received.\n\n"
            f"I phoned your accounts team about this on {ld(27)} and was told a corrected invoice would follow within "
            "the week. Nothing has arrived, and the full amount is still on our statement.\n\n"
            "I would like to know how this happened and to have the invoice put right.\n\n"
            "Yours faithfully,\nFabian Coyle\nBranch manager, Corrin Building Supplies"),
        "LTR-4703": (
            "Dear customer service team,\n\n"
            "We booked a maintenance visit for the boiler at Wharf Terrace, Ferry Row (asset EH-BLR-22) under your job "
            f"number JOB-7731. Your engineer was due on {ld(15)} between 08:00 and 12:00 and did not arrive. The visit "
            f"was booked again for {ld(10)}, and again nobody came. Nobody rang to tell us, either time, and our "
            "caretaker waited in the plant room for both mornings.\n\n"
            "We reported this on ticket TKT-4153. In the meantime we had to pay another contractor a call-out charge "
            "of USD 120.00 to get the boiler running for our residents.\n\n"
            "We ask for a goodwill credit of USD 400.00 to cover that charge and our caretaker's lost time.\n\n"
            "Yours sincerely,\nGwendolen Shaw\nAsset manager, Easterby Housing Trust"),
        "LTR-4704": (
            "Dear Tarnwell customer service,\n\n"
            f"On {ld(15)} I rang your service line because a pallet was missing from our delivery. The adviser I spoke "
            "to told me \"There is nothing more I can do about it.\" I was not given a ticket number, a call back or the "
            "name of anyone else to speak to.\n\n"
            f"I rang again on {ld(14)} and was kept on hold for forty minutes before I gave up. The missing pallet has "
            "still not been found or replaced.\n\n"
            f"I would like someone other than the person I spoke to on {ld(15)} to look into how my call was "
            "handled.\n\n"
            "Yours faithfully,\nQuentin Ashe\nContracts manager, Fallowfield Mechanical"),
        "LTR-4705": (
            "Dear Sir or Madam,\n\n"
            "Your engineer came out to the zone valve at our Unit 7, Ferry Row Trade Park (asset GH-ZV-118) under ticket "
            f"TKT-4131, and the ticket was closed on {ld(14)}. The valve was leaking at the union again within two "
            "days. It has leaked after every visit you have made.\n\n"
            "On the last visit your engineer told us that the valve came from a batch with a known fault. We have had to "
            "put a tray under it and check it every morning.\n\n"
            "We want the valve properly repaired or replaced, and we want to know why the earlier repairs did not "
            "hold.\n\n"
            "Yours faithfully,\nNell Garside\nService manager, Gorsemoor Heating Services"),
        "LTR-4706": (
            "Dear customer service,\n\n"
            f"Your delivery of ORD-4566, ten boxes of galvanised pipe clips, came on {ld(4)}. The driver parked across "
            "the entrance to our yard and stayed there for over an hour, so two of our customers' trucks could not get "
            "in or out.\n\n"
            "When our yard foreman asked him to move, the driver was rude to him and refused.\n\n"
            "I understand from the paperwork that the driver works for a haulier you use and not for Tarnwell, but it "
            "was your order and your delivery. I would like an assurance that this driver will not deliver to us "
            "again.\n\n"
            "Yours faithfully,\nDafydd Pryor\nStore manager, Upholland Agricultural Supplies"),
    }


def letters(t: date) -> dict:
    text = bodies(t)
    out = {}
    for lid, cid, contact, signed, customer, day, clock, subject in LETTERS:
        out[lid] = {"id": lid, "complaint_id": cid, "channel": "email", "received_at": at(t, day, clock),
                    "from_contact_id": contact, "from_as_written": f"{signed}, {customer}", "subject": subject,
                    "text": text[lid]}
    return {"su_complaint_letters": out}


# The right answer for each letter: (words of the letter that raise the point, the records a right look-up finds for it,
# whether they support it). "found": a record the support system holds supports the point. "nothing found": no record
# it holds supports it, or the point names a record it does not hold. Then the remedy asked, as the letter says it.
POINTS = {
    "CMP-4701": {
        "points": [
            ("The order was confirmed for delivery on", ["ORD-4561", "DN-66561"], "found"),
            ("I was told the pallets would be with us first thing on", ["CALL-4361"], "nothing found"),
            ("The driver left them outside our site gate, which was locked, with nobody there to sign for them",
             ["DN-66561"], "found"),
            ("one pallet had its wrapping torn open", [], "nothing found"),
            ("Nobody ever called", ["CALL-4361"], "found"),
        ],
        "remedy": ("we ask for a goodwill credit of USD 250.00 against our account", 250.00),
    },
    "CMP-4702": {
        "points": [
            ("Your delivery on", ["ORD-4562", "DN-66562"], "found"),
            ("Your invoice TD-INV-55562 nevertheless charges us for all 60 valves, USD 744.00 in total", ["ORD-4562"],
             "found"),
            ("I phoned your accounts team about this on", [], "nothing found"),
        ],
        "remedy": (None, None),
    },
    "CMP-4703": {
        "points": [
            ("under your job number JOB-7731", ["TKT-4153", "JOB-7731"], "nothing found"),
            ("Nobody rang to tell us, either time", ["TKT-4153"], "nothing found"),
            ("we had to pay another contractor a call-out charge of USD 120.00", [], "nothing found"),
        ],
        "remedy": ("We ask for a goodwill credit of USD 400.00", 400.00),
    },
    "CMP-4704": {
        "points": [
            ("There is nothing more I can do about it.", ["CALL-4364"], "found"),
            ("I rang again on", [], "nothing found"),
        ],
        "remedy": (None, None),
    },
    "CMP-4705": {
        "points": [
            ("The valve was leaking at the union again within two days", ["TKT-4131", "EML-4202"], "found"),
            ("your engineer told us that the valve came from a batch with a known fault", [], "nothing found"),
        ],
        "remedy": (None, None),
    },
    "CMP-4706": {
        "points": [
            ("Your delivery of ORD-4566, ten boxes of galvanised pipe clips, came on", ["ORD-4566", "DN-66566"],
             "found"),
            ("stayed there for over an hour", [], "nothing found"),
            ("the driver was rude to him and refused", [], "nothing found"),
        ],
        "remedy": (None, None),
    },
}


__all__ = ["LETTERS", "POINTS", "bodies", "letters"]
