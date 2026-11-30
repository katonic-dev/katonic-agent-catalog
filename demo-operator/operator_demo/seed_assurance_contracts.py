"""Seed data for the part of the assurance system the business customers area reads: the tickets and outages of the five
contract services SVC-3550 to SVC-3554, in the last whole month before the operator date.

The service level cases of the business system read these records and nothing else of assurance. Tickets are TT-6801 to
TT-6808, outages OUT-7801 to OUT-7807. Every time is a day of the month before the operator date's month and a time of
day, so that with the operator date 2026-11-28 they fall in October 2026. Only these records carry two fields the older
ones do not: a ticket the customer raised carries first_response (when the customer was first answered, by whom and how),
and a planned outage carries notice_to_the_customer (the day the notice of the planned work was sent, and how).

Nothing here says whether an outage counts under a service level. A note says what the person who wrote it found.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import long_date, minutes_between

SERVICE_DESK = "service desk agent"
FIELD = "field technician"
NOC = "network operations centre operator"


def month_before(today: date) -> date:
    """The first day of the last whole month before the operator date's month."""
    return (today.replace(day=1) - timedelta(days=1)).replace(day=1)


def _on(today: date, day: int, hhmm: str) -> str:
    first = month_before(today)
    hour, minute = hhmm.split(":")
    return datetime(first.year, first.month, day, int(hour), int(minute)).isoformat(timespec="minutes")


def _tickets(today: date) -> dict:
    from .seed_assurance import _customer, _ticket   # the same record shape as every ticket of the system
    t = lambda day, hhmm: _on(today, day, hhmm)
    rows = []

    def add(ticket_id, name, description, created, service, customer, notes, history, first_response, resolved, severity="Major"):
        row = _ticket(ticket_id, name, description, "closed", severity, "High", created, [service], [_customer(*customer)],
                      notes, history, resolved=resolved)
        row["first_response"] = {"time": first_response[0], "by": first_response[1], "how": first_response[2]}
        rows.append(row)

    cold_chain, timber, grain, logistics, dairies = (("CUS-1076", "Marlow Reach Cold Chain"), ("CUS-1077", "Wexcombe Timber"),
                                                      ("CUS-1078", "Tallowby Grain Exchange"), ("CUS-1079", "Ilvane Port Logistics"),
                                                      ("CUS-1069", "Pellmoor Dairies"))
    # ---------------------------------------------------------------- CTR-4801, SVC-3550
    add("TT-6801", "Marlow Reach Cold Chain: internet access down", "The customer reports that the internet access of its cold "
        "store is down. The service is SVC-3550.", t(7, "09:12"), "SVC-3550", cold_chain,
        [(SERVICE_DESK, t(7, "09:12"), "The customer called at 09:11. The internet access of the cold store is down. The customer says "
          "the site has had power throughout and its own equipment is running."),
         (SERVICE_DESK, t(7, "09:26"), "Called the customer back. An engineer is working on the fault."),
         ("access engineer", t(7, "09:40"), "A line card of RES-2561, Larkstone's access switch at the Mill Race cabinet, had failed. "
          "The service was moved to the spare card. The cause was the failed line card of Larkstone's switch. Service back at 09:40.")],
        [("acknowledged", t(7, "09:12"), "Ticket created from a customer's call."), ("inProgress", t(7, "09:26"), "Taken by the access engineer."),
         ("resolved", t(7, "09:40"), "Service back."), ("closed", t(8, "10:00"), "Closed by the service desk.")],
        (t(7, "09:26"), SERVICE_DESK, "a call back to the customer"), t(7, "09:40"))
    add("TT-6802", "Marlow Reach Cold Chain: internet access down again", "The customer reports that the internet access of its "
        "cold store is down. The service is SVC-3550.", t(21, "10:07"), "SVC-3550", cold_chain,
        [(SERVICE_DESK, t(21, "10:07"), "The customer called at 10:06. The internet access of the cold store is down."),
         (NOC, t(21, "10:09"), "RES-2561 reports the customer's port down since 10:05. A field technician is sent."),
         (FIELD, t(21, "10:40"), "On site. The customer's own power supply to the rack that holds Larkstone's equipment was switched "
          "off. The customer's facilities contact, Imogen Treadwell, confirmed on site that the customer's electrician had switched "
          "it off during work on the building. Larkstone's equipment is sound."),
         (SERVICE_DESK, t(21, "10:48"), "Called the customer back and told them what the field technician found."),
         (FIELD, t(21, "11:40"), "The customer switched its supply back on at 11:38. Service back at 11:40.")],
        [("acknowledged", t(21, "10:07"), "Ticket created from a customer's call."), ("inProgress", t(21, "10:09"), "Field technician sent."),
         ("resolved", t(21, "11:40"), "Service back."), ("closed", t(22, "09:30"), "Closed by the service desk.")],
        (t(21, "10:48"), SERVICE_DESK, "a call back to the customer"), t(21, "11:40"))
    # ---------------------------------------------------------------- CTR-4802, SVC-3551
    add("TT-6803", "Wexcombe Timber: sawmill cannot reach the sales office", "The customer reports that the connection between "
        "the sawmill and the sales office is down. The service is SVC-3551.", t(14, "01:20"), "SVC-3551", timber,
        [(SERVICE_DESK, t(14, "01:20"), "The customer's night manager called at 01:19. The sawmill cannot reach the sales office."),
         (SERVICE_DESK, t(14, "01:29"), "Called the customer back. Planned work on RES-2562 runs from 01:00 to 03:00. The notice of "
          "the work was sent to the customer on " + long_date(t(6, "00:00")) + ".")],
        [("acknowledged", t(14, "01:20"), "Ticket created from a customer's call."), ("resolved", t(14, "03:00"), "The planned work ended."),
         ("closed", t(14, "09:00"), "Closed by the service desk.")],
        (t(14, "01:29"), SERVICE_DESK, "a call back to the customer"), t(14, "03:00"), severity="Minor")
    # ---------------------------------------------------------------- CTR-4803, SVC-3552
    add("TT-6804", "Tallowby Grain Exchange: internet access down", "The customer reports that its internet access is down. The "
        "service is SVC-3552.", t(12, "14:05"), "SVC-3552", grain,
        [(SERVICE_DESK, t(12, "14:05"), "The customer called at 14:04. The internet access of the trading floor is down."),
         (SERVICE_DESK, t(12, "14:17"), "Called the customer back. An engineer is working on the fault."),
         ("access engineer", t(12, "14:24"), "Port 5 of RES-2562, Larkstone's access switch at the Granary Road cabinet, had failed. "
          "The service was moved to port 6. Service back at 14:24.")],
        [("acknowledged", t(12, "14:05"), "Ticket created from a customer's call."), ("resolved", t(12, "14:24"), "Service back."),
         ("closed", t(13, "09:00"), "Closed by the service desk.")],
        (t(12, "14:17"), SERVICE_DESK, "a call back to the customer"), t(12, "14:24"))
    add("TT-6805", "Tallowby Grain Exchange: slow internet access in the morning", "The customer asks why its internet access was "
        "slow in the morning. The service is SVC-3552.", t(19, "09:00"), "SVC-3552", grain,
        [(SERVICE_DESK, t(19, "09:00"), "The customer emailed at 08:58. The internet access was slow between 07:30 and 08:15."),
         (SERVICE_DESK, t(19, "09:30"), "Called the customer back. The readings of SVC-3552 show no fault in the morning. The customer "
          "found a backup running on its own network at that time.")],
        [("acknowledged", t(19, "09:00"), "Ticket created from a customer's email."), ("resolved", t(19, "09:30"), "Answered."),
         ("closed", t(19, "12:00"), "Closed by the service desk.")],
        (t(19, "09:30"), SERVICE_DESK, "a call back to the customer"), t(19, "09:30"), severity="Minor")
    add("TT-6806", "Tallowby Grain Exchange: a question on the service report", "The customer asks for the figures of the last "
        "service report to be sent again. The service is SVC-3552.", t(26, "16:10"), "SVC-3552", grain,
        [(SERVICE_DESK, t(26, "16:10"), "The customer emailed at 16:09 and asks for the figures of the last service report again."),
         (SERVICE_DESK, t(26, "16:28"), "Replied to the customer by email and sent the figures again.")],
        [("acknowledged", t(26, "16:10"), "Ticket created from a customer's email."), ("resolved", t(26, "16:28"), "Answered."),
         ("closed", t(27, "09:00"), "Closed by the service desk.")],
        (t(26, "16:28"), SERVICE_DESK, "an email to the customer"), t(26, "16:28"), severity="Minor")
    # ---------------------------------------------------------------- CTR-4804, SVC-3553
    add("TT-6807", "Ilvane Port Logistics: depot cannot reach head office", "The customer reports that the connection between its "
        "depot and its head office is down. The service is SVC-3553.", t(19, "08:20"), "SVC-3553", logistics,
        [(SERVICE_DESK, t(19, "08:20"), "The customer called at 08:19. The depot cannot reach head office."),
         (SERVICE_DESK, t(19, "08:36"), "Called the customer back. A field technician is on the way."),
         (FIELD, t(19, "08:58"), "Road works on Dock Road cut the cable between the depot and the Creamery Lane cabinet. The road works "
          "are a contractor's, working for the town. The cable is spliced. Service back at 09:05.")],
        [("acknowledged", t(19, "08:20"), "Ticket created from a customer's call."), ("inProgress", t(19, "08:36"), "Field technician sent."),
         ("resolved", t(19, "09:05"), "Service back."), ("closed", t(20, "09:00"), "Closed by the service desk.")],
        (t(19, "08:36"), SERVICE_DESK, "a call back to the customer"), t(19, "09:05"))
    # ---------------------------------------------------------------- CTR-4805, SVC-3554
    add("TT-6808", "Pellmoor Dairies: internet access down", "The customer reports that the internet access of the dairy is down. "
        "The service is SVC-3554.", t(23, "15:05"), "SVC-3554", dairies,
        [(SERVICE_DESK, t(23, "15:05"), "The customer called at 15:04. The internet access of the dairy is down."),
         (SERVICE_DESK, t(23, "15:16"), "Called the customer back. A field technician is on the way."),
         (SERVICE_DESK, t(23, "15:20"), "The customer called again: the dairy's own power failed and the dairy is running on its "
          "generator. The cause is the customer's own power."),
         (FIELD, t(23, "16:05"), "On site. The power unit that failed was Larkstone's own, in Larkstone's network termination unit at "
          "the dairy. The dairy's supply to the unit was on. Replaced the power unit. Service back at 16:10.")],
        [("acknowledged", t(23, "15:05"), "Ticket created from a customer's call."), ("inProgress", t(23, "15:16"), "Field technician sent."),
         ("resolved", t(23, "16:10"), "Service back."), ("closed", t(24, "09:00"), "Closed by the service desk.")],
        (t(23, "15:16"), SERVICE_DESK, "a call back to the customer"), t(23, "16:10"))
    return {row["id"]: row for row in rows}


def _outages(today: date) -> dict:
    t = lambda day, hhmm: _on(today, day, hhmm)
    notice = lambda day: {"sent_on": t(day, "00:00")[:10], "means": "by email to the service contact named in the contract",
                          "sentence": f"The notice of the planned work was sent to the customer on {long_date(t(day, '00:00'))}."}
    # id, what, start, end, equipment, service, planned, the notice to the customer
    rows = [
        ("OUT-7801", "The internet access of Marlow Reach Cold Chain was down.", t(7, "09:10"), t(7, "09:40"), "RES-2561", "SVC-3550", False, None),
        ("OUT-7802", "The internet access of Marlow Reach Cold Chain was down.", t(21, "10:05"), t(21, "11:40"), "RES-2561", "SVC-3550", False, None),
        ("OUT-7803", "Planned work on RES-2562 interrupted the connection of Wexcombe Timber.", t(14, "01:00"), t(14, "03:00"),
         "RES-2562", "SVC-3551", True, notice(6)),
        ("OUT-7804", "Planned work on RES-2562 interrupted the connection of Wexcombe Timber.", t(27, "02:00"), t(27, "03:00"),
         "RES-2562", "SVC-3551", True, notice(15)),
        ("OUT-7805", "The internet access of Tallowby Grain Exchange was down.", t(12, "14:02"), t(12, "14:24"), "RES-2562", "SVC-3552", False, None),
        ("OUT-7806", "The connection of Ilvane Port Logistics was down.", t(19, "08:15"), t(19, "09:05"), "RES-2560", "SVC-3553", False, None),
        ("OUT-7807", "The internet access of Pellmoor Dairies was down.", t(23, "15:00"), t(23, "16:10"), "RES-2560", "SVC-3554", False, None),
    ]
    out = {}
    for oid, what, start, end, resource, service, planned, told in rows:
        out[oid] = {"id": oid, "description": what, "start": start, "end": end, "resources": [resource],
                    "services_affected": [service], "services_on_a_second_path": [], "planned": planned, "change_id": None,
                    "minutes": minutes_between(start, end), "incident_id": None, "notice_to_the_customer": told}
    return out


def tickets(today: date) -> dict:
    return _tickets(today)


def outages(today: date) -> dict:
    return _outages(today)
