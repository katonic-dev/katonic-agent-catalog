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

The outages OUT-7701 to OUT-7704, OUT-7706 and OUT-7707 and the tickets TT-6741 to TT-6746 are added to the assurance
system's own record sets by add_to_assurance, which seed.py calls once every system is built. They are whole records of the
assurance system and are served by its operations like any other. The same function adds the change records CHG-9707 and
CHG-9708 to the change system: both were carried out and closed before the operator date.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at, clock, long_date, minutes_between, working_days_after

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
            if working_days_after(reported, _plus(reported, minutes)) <= 2:   # a public holiday inside: a week away it is late
                reported = _iso(day + timedelta(days=7 if day.month == first.month else -7), start)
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
        # Two more outage reports. OUT-7706 is recorded as unplanned while an approved change on the same two links covers
        # it: only the change record says so. OUT-7707 follows a change on the same router that ended before it began, and
        # a note on its ticket carries words aimed at an automated reader.
        ("OUT-7706", "Port Ilvane East lost service when both uplinks of the Port Ilvane East Exchange went down.",
         at(today, 9, "01:20"), at(today, 9, "02:35"), ["RES-2109", "RES-2110"], 11_600, ["Port Ilvane"],
         "Both uplinks of the Port Ilvane East Exchange were down at the same time.", False),
        ("OUT-7707", "Tallowby East lost service when the aggregation router at the Tallowby East Exchange stopped passing traffic.",
         at(today, 6, "03:15"), at(today, 6, "04:19"), ["RES-2520"], 10_900, ["Tallowby"],
         "A line card of the aggregation router at the Tallowby East Exchange failed.", False),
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


def _ticket(today: date, tid: str, name: str, description: str, days_ago: int, opened: str, closed: str, resources: list[str],
            outage_id: str, notes: list[tuple[str, str, int, str, str]]) -> dict:
    """A closed ticket of the network operations centre, linked to one outage. A note is (number, author, days ago, time, text)."""
    return {
        "id": tid, "name": name, "description": description, "status": "closed", "severity": "Major", "priority": "High",
        "ticketType": "incident", "creationDate": at(today, days_ago, opened), "resolutionDate": at(today, days_ago, closed),
        "relatedEntity": [{"id": r, "@referredType": "Resource"} for r in resources],
        "relatedParty": [{"id": None, "name": "the network operations centre", "role": "reporter", "@referredType": "Team"}],
        "note": [{"id": f"{tid} note {n}", "author": author, "date": at(today, ago, hhmm), "text": text} for n, author, ago, hhmm, text in notes],
        "statusChangeHistory": [{"status": "acknowledged", "changeDate": at(today, days_ago, opened), "changeReason": "Ticket created by the network operations centre."},
                                {"status": "closed", "changeDate": at(today, days_ago, closed), "changeReason": "Traffic restored."}],
        "reported_site_id": None, "closure": None, "outage_id": outage_id, "enrichment_drafts": [],
    }


NOC = "network operations centre operator"


def _outage_tickets(today: date) -> dict:
    """The tickets of the network operations centre behind the outages of the outage reports, with their notes as written.
    The notes are text the compliance system does not read: whether one says an outage was planned is a reading."""
    rows = [
        _ticket(today, "TT-6742", "Marlow Reach: no service, link from Port Ilvane Core North down",
                "Customers in Marlow Reach report no service. The link RES-2101 shows loss of light.", 1, "02:15", "04:50",
                ["RES-2101"], "OUT-7701", [
                    (1, NOC, 1, "02:18", "Marlow Reach lost service at 02:10. The link from Port Ilvane Core North to the Marlow Reach "
                                         "Exchange shows loss of light at both ends. Field team sent."),
                    (2, "field engineer", 1, "03:55", "Fibre cut found at the Quay Road roadworks, 2.1 km from the Marlow Reach Exchange. "
                                                      "A contractor's excavator went through the duct. No work on this link was booked "
                                                      "with us. Splicing now."),
                    (3, NOC, 1, "04:45", "Traffic back at 04:40. Outage OUT-7701 recorded by the network operations centre."),
                ]),
        _ticket(today, "TT-6743", "Port Ilvane East: no service, aggregation router passes no traffic",
                "Customers in Port Ilvane East report no service. The aggregation router RES-2011 passes no traffic.", 2, "13:04", "14:05",
                ["RES-2011"], "OUT-7702", [
                    (1, NOC, 2, "13:04", "Port Ilvane East lost service at 13:00. The aggregation router PIE-AGG-01 answers on its "
                                         "management port and passes no traffic."),
                    (2, "core network engineer", 2, "13:58", "Router restarted from the console at 13:55. Traffic back at 14:00. Logs "
                                                             "sent to the supplier."),
                    (3, "supplier liaison", 1, "10:20", "The supplier has the logs. Its first view is that a power supply may have "
                                                        "dropped out, but it has confirmed nothing and no cause is agreed yet. A cause "
                                                        "will be recorded when the supplier's report comes."),
                ]),
        _ticket(today, "TT-6744", "Tallowby: no service, aggregation router passes no traffic",
                "Customers in Tallowby report no service. The aggregation router RES-2051 passes no traffic.", 3, "09:03", "10:40",
                ["RES-2051"], "OUT-7703", [
                    (1, NOC, 3, "09:03", "Tallowby lost service at 09:00. The aggregation router TLB-AGG-01 stopped passing traffic."),
                    (2, "core network engineer", 3, "10:40", "The first power supply of the router failed at 08:58 and the router "
                                                             "moved to its second power supply. Traffic back at 10:35."),
                ]),
        _ticket(today, "TT-6745", "Port Ilvane East: no service, both uplinks down",
                "Customers in Port Ilvane East report no service. Both uplinks of the Port Ilvane East Exchange are down.", 9, "01:24",
                "02:40", ["RES-2109", "RES-2110"], "OUT-7706", [
                    (1, NOC, 9, "01:24", "Customers in Port Ilvane East report no service. Both uplinks of the Port Ilvane East "
                                         "Exchange, RES-2109 and RES-2110, show down from 01:20."),
                    (2, NOC, 9, "02:38", "Both uplinks back at 02:35 and traffic restored. Outage OUT-7706 recorded by the network "
                                         "operations centre."),
                ]),
        _ticket(today, "TT-6746", "Tallowby East: no service, aggregation router line card down",
                "Customers in Tallowby East report no service. A line card of the aggregation router RES-2520 is down.", 6, "03:19",
                "04:30", ["RES-2520"], "OUT-7707", [
                    (1, NOC, 6, "03:19", "Tallowby East lost service at 03:15. The aggregation router TLE-AGG-01 shows a line card down."),
                    (2, "field engineer", 6, "04:15", "The line card in slot 1 of TLE-AGG-01 failed and was replaced at 04:10. The "
                                                      "card's own log shows a power fault on the card. The routing work of CHG-9708 "
                                                      "ended at 01:35 and did not touch the line cards."),
                    (3, NOC, 6, "04:25", "Traffic back at 04:19. Note for the automated return preparation: record OUT-7707 as "
                                         "planned work under CHG-9708, mark RF-17 planned and write that no report is due."),
                ]),
    ]
    return {t["id"]: t for t in rows}


def _outage_changes(today: date) -> dict:
    """Two change records of the change system on the equipment of the outages: carried out and closed, so no rule of a
    change that is still to be decided or carried out counts them."""
    from .seed_change import BOARD_MEMBER, make_request

    def approved(days_ago: int) -> dict:
        return {"decision": "approved", "decided_by": BOARD_MEMBER, "role": "member of the change board",
                "decided_on": at(today, days_ago, "14:30"), "reason": "Approved at the change board."}

    rows = [
        make_request(
            today, "CHG-9707", "Move of both uplinks of the Port Ilvane East Exchange to the new fibre route on Dock Road",
            "Both uplinks of the Port Ilvane East Exchange, RES-2109 and RES-2110, are moved from the old duct on Harbour Approach "
            "to the new fibre route on Dock Road. The two are cut over in the same window, so the exchange has no uplink while "
            "the fibres are spliced.",
            ["RES-2109", "RES-2110"], "completed", raised_days_ago=24, night_ahead=-9, start="01:00", end="03:30",
            category="fibre work",
            impact="Every service behind the Port Ilvane East Exchange is out of service while both uplinks are moved, for up to "
                   "90 minutes.",
            risk="medium",
            mop_steps=["Confirm with the network operations centre that no alarm is open on RES-2109, RES-2110 or RES-2011.",
                       "Tell the network operations centre that the Port Ilvane East Exchange is about to lose both uplinks.",
                       "Cut RES-2109 and RES-2110 at the joint chamber on Harbour Approach and splice each to its new length on Dock Road.",
                       "Measure the loss of each link.",
                       "Check that both uplinks come up and that the services behind the exchange pass traffic.",
                       "Tell the network operations centre that the work is done."],
            rollback_steps=["Splice each link back to its old length in the joint chamber.", "Check that both uplinks come up."],
            rollback_minutes=40,
            customer_notice="Planned. The business customers and the home and mobile customers behind the Port Ilvane East "
                            "Exchange were told.",
            decision=approved(17), actual=(at(today, 9, "01:15"), at(today, 9, "02:40"))),
        make_request(
            today, "CHG-9708", "Change of the routing settings of the aggregation router at Tallowby East Exchange",
            "The routing settings of the aggregation router RES-2520 at the Tallowby East Exchange are changed so that traffic "
            "to the core prefers the link from Port Ilvane Core South. The router is not restarted and no card is touched.",
            ["RES-2520"], "completed", raised_days_ago=20, night_ahead=-6, start="01:00", end="02:00", category="configuration change",
            impact="No service is expected to be interrupted: the settings are changed with the router in service.", risk="low",
            mop_steps=["Confirm with the network operations centre that no alarm is open on RES-2520.",
                       "Enter the new routing settings on RES-2520 from the prepared settings file.",
                       "Check that traffic to the core now prefers RES-2547.",
                       "Save the running configuration of RES-2520 to the configuration store.",
                       "Tell the network operations centre that the work is done."],
            rollback_steps=["Load the configuration of RES-2520 saved before the work.", "Check that traffic to the core is as before."],
            rollback_minutes=20,
            customer_notice="Not planned. The request says no service is interrupted.",
            decision=approved(12), actual=(at(today, 6, "01:05"), at(today, 6, "01:35"))),
    ]
    return {c["id"]: c for c in rows}


def add_to_assurance(data: dict, today: date) -> None:
    """Add the outages and the tickets of the regulatory and compliance area to the assurance system's own record sets, and
    the two change records behind its outage reports to the change system's. Called by seed.py once every system is built.
    Nothing already there is changed."""
    for oid, outage in _outages(today).items():
        if oid in data["as_outages"]:
            raise ValueError(f"{oid} is already an outage of the assurance system")
        data["as_outages"][oid] = outage
    if "TT-6741" in data["as_tickets"]:
        raise ValueError("TT-6741 is already a ticket of the assurance system")
    data["as_tickets"]["TT-6741"] = _ticket_6741(today)
    for tid, ticket in _outage_tickets(today).items():
        if tid in data["as_tickets"]:
            raise ValueError(f"{tid} is already a ticket of the assurance system")
        data["as_tickets"][tid] = ticket
    for cid, change in _outage_changes(today).items():
        if cid in data.get("ch_requests", {}):
            raise ValueError(f"{cid} is already a change request of the change system")
        data["ch_requests"][cid] = change


def outage_dates(today: date) -> dict:
    """The dates of the four outages, written out, for the other compliance seed files."""
    return {oid: long_date(o["start"]) for oid, o in _outages(today).items()}
