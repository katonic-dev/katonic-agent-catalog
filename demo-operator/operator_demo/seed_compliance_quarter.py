"""Seed data for the compliance system: the records the quarter's return is worked out from, and the outages and the
ticket that the regulatory and compliance area adds to the assurance system.

A quarter holds thousands of closed tickets, hundreds of complaints and a reading for every day of every region. They are
too many to serve as whole records through the systems they come from, whose lists the earlier groups fix. So at the end
of each quarter the compliance system takes an extract from each of them, row for row, and works every figure of the
return out from those rows:

- from assurance, one row for each fault ticket of the quarter: when it was reported, when it was repaired, the outage it
  is linked to, and the ticket's id where the assurance system still serves the ticket whole;
- from care, one row for each complaint received in the quarter, with the day its final response was given;
- from the customer system, the date of each contact in the contact history marked as a complaint;
- from performance, the call attempts and the calls connected of each region for each day, or nothing where the day's
  reading is absent.

The quarter is the last whole quarter before the operator date. Every date is built from it, so the data moves with the
operator date. The rows are made by a fixed rule, so the same operator date always gives the same rows.

The outages OUT-7701 to OUT-7704 and the ticket TT-6741 are added to the assurance system's own record sets by
add_to_assurance, which seed.py calls once every system is built. They are whole records of the assurance system and are
served by its operations like any other.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at, clock, long_date, minutes_between

# The figures the rows are made to give, for the quarter's return (RET-5501). The system works them out again from the rows.
FAULTS = 4180            # RF-2
LINKED = 36              # tickets linked to OUT-7704, TT-6741 among them
REPAIRED_IN_TIME = 3887  # RF-3: repaired within 2 working days (all 36 linked tickets among them)
COMPLAINTS = 612         # RF-5 from care
ANSWERED_IN_TIME = 571   # RF-6: final response within 30 days
COMPLAINT_CONTACTS = 598  # RF-5 from the customer system's contact history
GAP_FIRST, GAP_DAYS = 41, 9   # the Tallowby readings are absent from the 42nd day of the quarter, for 9 days
TEST_DAY = 44            # OUT-7704 is on the 45th day of the quarter


def quarter_of(today: date) -> tuple[date, date]:
    """The first and the last day of the last whole quarter before the operator date."""
    first_this = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1)
    last = first_this - timedelta(days=1)
    first = date(last.year, 3 * ((last.month - 1) // 3) + 1, 1)
    return first, last


def quarter_label(first: date) -> str:
    return f"the {('first', 'second', 'third', 'fourth')[(first.month - 1) // 3]} quarter of {first.year}"


def _iso(day: date, minute_of_day: int) -> str:
    return datetime(day.year, day.month, day.day, minute_of_day // 60, minute_of_day % 60).isoformat(timespec="minutes")


def _plus(iso: str, minutes: int) -> str:
    return (datetime.fromisoformat(iso) + timedelta(minutes=minutes)).isoformat(timespec="minutes")


def test_day(today: date) -> date:
    return quarter_of(today)[0] + timedelta(days=TEST_DAY)


def _tickets(first: date, last: date) -> list[list]:
    """One row for each fault ticket of the quarter: [reported, repaired, outage id or None, ticket id or None]."""
    days = (last - first).days + 1
    rows = []
    # The 36 tickets of OUT-7704: reported while the ring was down, repaired when it came back. TT-6741 is the first.
    day = first + timedelta(days=TEST_DAY)
    for n in range(LINKED):
        reported = _iso(day, 9 * 60 + 30) if n == 0 else _iso(day, 10 * 60 + 2 + n // 3)
        repaired = _iso(day, 11 * 60 + 25) if n == 0 else _iso(day, 11 * 60 + 10 + n % 5)
        rows.append([reported, repaired, "OUT-7704", "TT-6741" if n == 0 else None])
    # The other tickets: most repaired within two working days, the rest after five days or more.
    late = FAULTS - REPAIRED_IN_TIME
    others = FAULTS - LINKED
    for n in range(others):
        day = first + timedelta(days=(n * 7) % days)
        start = 7 * 60 + (n * 53) % (14 * 60)
        reported = _iso(day, start)
        if n % 14 == 3 and late > 0:      # spread the late repairs over the quarter
            minutes = 5 * 24 * 60 + 120 + (n * 31) % 1500
            late -= 1
        else:
            minutes = 75 + (n * 37) % 1155
        rows.append([reported, _plus(reported, minutes), None, None])
    if late:
        raise ValueError("the rule for the late repairs did not place them all")
    return sorted(rows, key=lambda r: (r[0], r[3] or "", r[1]))


def _complaints(first: date, last: date) -> list[list]:
    """One row for each complaint received in the quarter: [received, final response given] (a date, or None)."""
    days = (last - first).days + 1
    rows = []
    for n in range(COMPLAINTS):
        received = first + timedelta(days=(n * 5) % days)
        if n < ANSWERED_IN_TIME:
            answered = received + timedelta(days=4 + (n * 11) % 27)        # 4 to 30 days: in time, day 30 included
        elif n < COMPLAINTS - 6:
            answered = received + timedelta(days=31 + (n * 3) % 20)       # 31 days or more: late
        else:
            answered = None                                                # no final response yet
        rows.append([received.isoformat(), answered.isoformat() if answered else None])
    return sorted(rows, key=lambda r: (r[0], r[1] or ""))


def _complaint_contacts(first: date, last: date) -> list[str]:
    days = (last - first).days + 1
    return sorted((first + timedelta(days=(n * 3) % days)).isoformat() for n in range(COMPLAINT_CONTACTS))


def _readings(first: date, last: date) -> dict:
    """Call attempts and calls connected for each region and day. None where the day's reading is absent."""
    days = (last - first).days + 1
    out = {}
    for k, region in enumerate(("Port Ilvane", "Marlow Reach", "Tallowby")):
        rows = []
        for n in range(days):
            day = first + timedelta(days=n)
            if region == "Tallowby" and GAP_FIRST <= n < GAP_FIRST + GAP_DAYS:
                rows.append([day.isoformat(), None, None])
                continue
            attempts = 180_000 + 40_000 * (2 - k) + (n * 1_733) % 9_000
            failed = 1_100 + (n * 97 + k * 211) % 900
            rows.append([day.isoformat(), attempts, attempts - failed])
        out[region] = rows
    return out


def build_quarter(today: date) -> dict:
    first, last = quarter_of(today)
    return {
        "first": first.isoformat(), "last": last.isoformat(), "label": quarter_label(first),
        "taken_on": (last + timedelta(days=1)).isoformat(),
        "sources": {
            "tickets": "the assurance system: every fault ticket reported in the quarter, with when it was repaired and the outage it is linked to",
            "complaints": "the care system: every complaint received in the quarter, with the day its final response was given",
            "complaint_contacts": "the customer system: every contact in the contact history marked as a complaint",
            "readings": "the performance system: call attempts and calls connected, for each region and each day",
        },
        "tickets": _tickets(first, last), "complaints": _complaints(first, last),
        "complaint_contacts": _complaint_contacts(first, last), "readings": _readings(first, last),
    }


# ------------------------------------------------------------------ added to the assurance system

def _outages(today: date) -> dict:
    test = test_day(today)
    ring = test.isoformat()
    rows = [
        ("OUT-7701", "Marlow Reach lost service when the fibre between Port Ilvane Core North and the Marlow Reach Exchange was cut.",
         at(today, 1, "02:10"), at(today, 1, "04:40"), ["RES-2101"], 14_200, ["Marlow Reach"],
         "A cut fibre, confirmed by the field team.", False),
        ("OUT-7702", "Port Ilvane East lost service when the aggregation router stopped passing traffic.",
         at(today, 2, "13:00"), at(today, 2, "14:00"), ["RES-2011"], 10_000, ["Port Ilvane"], None, False),
        ("OUT-7703", "Tallowby lost service when the aggregation router at the Tallowby Exchange stopped passing traffic.",
         at(today, 3, "09:00"), at(today, 3, "10:35"), ["RES-2051"], 9_400, ["Tallowby"],
         "The aggregation router stopped passing traffic after a power supply fault, and recovered on its second power supply.", False),
        ("OUT-7704", "Tallowby lost service on the transmission ring between the Tallowby Exchange and Tallowby Down.",
         f"{ring}T10:00", f"{ring}T11:10", ["RES-2105"], 12_500, ["Tallowby"],
         "Traffic was lost while the transmission ring moved to its second path.", False),
    ]
    out = {}
    for oid, what, start, end, resources, lines, regions, cause, planned in rows:
        out[oid] = {"id": oid, "description": what, "start": start, "end": end, "resources": resources,
                    "services_affected": [], "services_on_a_second_path": [], "planned": planned, "change_id": None,
                    "minutes": minutes_between(start, end), "incident_id": None,
                    "lines_out_at_peak": lines, "regions": regions, "cause_recorded": cause,
                    "emergency_calls_affected": False,
                    "recorded_by": "the network operations centre"}
    return out


def _ticket_6741(today: date) -> dict:
    day = test_day(today).isoformat()
    t = lambda hhmm: f"{day}T{hhmm}"
    return {
        "id": "TT-6741", "name": "Tallowby transmission ring: traffic lost on RES-2105",
        "description": "Traffic on the transmission ring between the Tallowby Exchange and Tallowby Down is lost. Customers in Tallowby report no service.",
        "status": "closed", "severity": "Major", "priority": "High", "ticketType": "incident",
        "creationDate": t("09:30"), "resolutionDate": t("11:25"),
        "relatedEntity": [{"id": "RES-2105", "@referredType": "Resource"}],
        "relatedParty": [{"id": None, "name": "the network operations centre", "role": "reporter", "@referredType": "Team"}],
        "note": [
            {"id": "TT-6741 note 1", "author": "transmission engineer", "date": t("09:40"),
             "text": "Failover test of the Tallowby ring as agreed with the change board. Traffic moves to the second path at "
                     "10:00 and back when the test is done. Customer tickets raised during the test are linked to this ticket."},
            {"id": "TT-6741 note 2", "author": "network operations centre operator", "date": t("11:12"),
             "text": f"Traffic back on the first path at {clock(t('11:10'))}. Outage OUT-7704 recorded by the network operations centre."},
            {"id": "TT-6741 note 3", "author": "network operations centre operator", "date": t("11:25"),
             "text": "Closed. 35 customer tickets of the same hour are linked to OUT-7704 and closed with it."},
        ],
        "statusChangeHistory": [{"status": "acknowledged", "changeDate": t("09:30"), "changeReason": "Ticket created by the network operations centre."},
                                {"status": "closed", "changeDate": t("11:25"), "changeReason": "Traffic restored."}],
        "reported_site_id": None, "closure": None, "outage_id": "OUT-7704", "enrichment_drafts": [],
    }


def add_to_assurance(data: dict, today: date) -> None:
    """Add the outages and the ticket of the regulatory and compliance area to the assurance system's own record sets.
    Called by seed.py once every system is built. Nothing already there is changed."""
    for oid, outage in _outages(today).items():
        if oid in data["as_outages"]:
            raise ValueError(f"{oid} is already an outage of the assurance system")
        data["as_outages"][oid] = outage
    if "TT-6741" in data["as_tickets"]:
        raise ValueError("TT-6741 is already a ticket of the assurance system")
    data["as_tickets"]["TT-6741"] = _ticket_6741(today)


def outage_dates(today: date) -> dict:
    """The dates of the four outages, written out, for the other compliance seed files."""
    return {oid: long_date(o["start"]) for oid, o in _outages(today).items()}
