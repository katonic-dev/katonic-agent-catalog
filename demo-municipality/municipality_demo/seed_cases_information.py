"""Seed of the cases system, the information requests part (group 3): information requests (FOI-), the records held
that the search found for them (DOC-), the exemptions EX-1 to EX-8 and the deadline rules IR-1 to IR-4. Merged in
seed_cases.build_cases.

A request keeps what the requester sent and what the search found. A record keeps its title, date, team, system of origin,
the count of items and the minutes for each, the people it names and its notes as recorded (a case's status, a
publication date and when it was set, a consent or an authority to act, a safety note, the author's team). The deadline
clock is the clock of the service requests (seed_cases.day_counted_from). Nothing here releases or refuses a record.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, long_time

RULES = [
    ("IR-1", "The deadline", "The reply is due on the 20th working day after the day the request counts as received. A "
                             "request received after 17:00, or on a weekend day or a holiday of Meridia, counts as "
                             "received on the next working day. A request received at 17:00 exactly counts as received "
                             "that day."),
    ("IR-2", "The extension", "Where a public interest test is needed for a qualified exemption (EX-2, EX-3 or EX-4), the "
                              "due date may be extended once, to the 20th working day after the first due date, if the "
                              "requester is told before the first due date. The system gives the extended date; the "
                              "information officer decides whether to extend."),
    ("IR-3", "Days left", "The days left are the working days after the day of the review up to and including the due date. "
                          "A request due on the day of the review has 0 days left and is not overdue; it is overdue from "
                          "the next day. The system sets overdue."),
    ("IR-4", "Not held", "A request that no record held by the authority answers is not held. Not held is never a refusal: "
                         "no exemption is applied, and where a record names another body that holds the information, the "
                         "reply names it."),
]

EXEMPTIONS = [
    ("EX-1", "Personal information", False, "Personal information of a living person other than the requester, where "
                                            "release would identify them. It does not apply where the person's consent, "
                                            "or the requester's authority to act for them, is recorded. No public "
                                            "interest test."),
    ("EX-2", "Commercial confidence", True, "Information whose release would harm the commercial interests of a supplier "
                                            "or of the authority, as the records show (for example, rates that are in a "
                                            "bid now under evaluation). Qualified: a public interest test."),
    ("EX-3", "Investigation in progress", True, "An investigation or enforcement case in progress, where release would harm "
                                                "it. It applies only while the record shows the case open. Qualified."),
    ("EX-4", "Legal advice", True, "Legal advice to the authority from its legal team. Qualified."),
    ("EX-5", "Intended for publication", False, "Information that the authority set a publication date for before the "
                                                "request was received, where that date is no later than 12 weeks (84 days) "
                                                "after the day the request counts as received. A date on the 84th day is "
                                                "within."),
    ("EX-6", "Cost limit", False, "The cost limit: the system's estimate of the time to find, retrieve and extract the "
                                  "information for the whole request is more than 18 hours. The estimate is, for each "
                                  "record, the count of items times the minutes for each, summed and given in hours. "
                                  "Exactly 18 hours is within the limit."),
    ("EX-7", "Already published", False, "Information already published and reasonably available to the requester. The "
                                         "reply says where."),
    ("EX-8", "Health and safety", False, "Information whose release would endanger a person's health or safety, where a "
                                         "record of the authority says so."),
]


def _request(today, fid, received_days, received_clock, requester, channel, text, *, status="open", outcome=None,
             notes=None):
    return {"id": fid, "received_at": at(today, received_days, received_clock), "requester": requester, "channel": channel,
            "text": text, "status": status, "outcome": outcome, "search_notes": notes or []}


def _requester(resident_id=None, description=None):
    return {"resident_id": resident_id, "description": description}


def request_records(today: date) -> list[dict]:
    r = lambda *a, **k: _request(today, *a, **k)  # noqa: E731
    return [
        r("FOI-6301", 12, "10:20", _requester(description="a reporter at a local newspaper"), "email",
          "Please send every invoice paid to Northgate Civil Works for the Quay Street resurfacing, and the unit rates in "
          "its contract."),
        r("FOI-6302", 4, "09:00", _requester("RES-3173"), "online",
          "I am the nephew of Hester Quayle, of 9 Cooper's Row. Please send me all the city's records about her."),
        r("FOI-6303", 31, "11:00", _requester(description="a resident"), "email",
          "Please send the city's contract with the harbour ferry operator and its subsidy payments for 2026.",
          notes=[{"from": "the procurement system", "text": "The harbour ferry is let by the Meridia Ports Board, not by the "
                                                            "authority. The authority holds no contract for it.",
                  "other_body": "Meridia Ports Board"},
                 {"from": "the finance system", "text": "No payment to a harbour ferry operator is recorded.",
                  "other_body": None}]),
        r("FOI-6304", 2, "09:15", _requester(description="a member of the public"), "online",
          "Please send the grants awarded in round GRD-83, with each recipient and the amount awarded."),
        r("FOI-6305", 20, "14:00", _requester(description="a member of the public"), "email",
          f"Please send the inspection reports and the enforcement file on Saltmarsh Fish Bar (BUS-2135) since "
          f"{_month_year(d_ago(today, 360))}."),
        r("FOI-6306", 5, "17:45", _requester("RES-3175"), "online",
          "Please send the city's records of the assisted collections and the complaint of my late father, Aurel Danning."),
        # plain records around the cases
        r("FOI-6310", 70, "10:00", _requester(description="a member of the public"), "email",
          "Please send the number of street lights repaired in Northgate this year.", status="answered",
          outcome={"released_on": d_ago(today, 45), "outcome": "released in full", "decided_by": "Wilma Tresco"}),
        r("FOI-6311", 50, "15:30", _requester(description="a local historian"), "online",
          "Please send the plans of the old market hall.", status="withdrawn",
          outcome={"withdrawn_on": d_ago(today, 44), "outcome": "withdrawn by the requester", "decided_by": None}),
    ]


def _month_year(iso: str) -> str:
    months = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December")
    day = date.fromisoformat(iso[:10])
    return f"{months[day.month - 1]} {day.year}"


def _record(today, did, fid, title, dated, team, system, items, minutes, *, people=(), notes=(), author_team=None,
            describes=None):
    return {"id": did, "request_id": fid, "title": title, "dated": d_ago(today, dated), "team": team,
            "system_of_origin": system, "items": items, "minutes_each": minutes, "people_named": list(people),
            "notes": list(notes), "author_team": author_team or team, "describes": describes}


def record_records(today: date) -> list[dict]:
    rec = lambda *a, **k: _record(today, *a, **k)  # noqa: E731
    return [
        # FOI-6301
        rec("DOC-6401", "FOI-6301", "Invoices paid under CON-9302, Quay Street resurfacing 2025", 250, "finance",
            "finance system", 210, 5, describes="210 invoices"),
        rec("DOC-6402", "FOI-6301", "Schedule of rates of CON-9302", 430, "procurement", "procurement system", 1, 30,
            notes=[{"kind": "commercial", "text": "The same rates are in BID-9201 of TND-9101, under evaluation.",
                    "bid_id": "BID-9201", "tender_id": "TND-9101"}]),
        # FOI-6302
        rec("DOC-6410", "FOI-6302", "Assisted collection agreement", 400, "waste services", "case system", 1, 15,
            people=["RES-3172"]),
        rec("DOC-6411", "FOI-6302", "Hardship assistance file", 220, "benefits", "benefits system", 1, 15,
            people=["RES-3172"]),
        rec("DOC-6412", "FOI-6302", "Welfare visit note", 40, "adult social care", "case system", 1, 15,
            people=["RES-3172"],
            notes=[{"kind": "safety note", "text": "Sharing her visit times with others puts her at risk."}]),
        # FOI-6304
        rec("DOC-6440", "FOI-6304", "The panel's decision list for GRD-83", 40, "community grants", "grants system", 1, 15,
            notes=[{"kind": "publication date", "publication_at": at(today, -85, "09:00"), "set_on": d_ago(today, 60),
                    "text": "The fund set the round's publication date."}],
            describes="12 grants, every recipient an organisation"),
        # FOI-6305
        rec("DOC-6451", "FOI-6305", "Copy of inspection report INR-5460", 363, "environmental health", "licensing system",
            1, 30),
        rec("DOC-6452", "FOI-6305", "Enforcement file, Saltmarsh Fish Bar", 40, "licensing", "licensing system", 1, 30,
            notes=[{"kind": "case status", "status": "investigation open", "set_on": d_ago(today, 40),
                    "text": "Status: investigation open."}]),
        rec("DOC-6453", "FOI-6305", "File note by the legal team on the enforcement file", 13, "legal", "case system", 1, 30,
            notes=[{"kind": "case closed", "about_record": "DOC-6452", "on": d_ago(today, 13),
                    "text": "no prosecution; file closed"}]),
        # FOI-6306
        rec("DOC-6460", "FOI-6306", "Assisted collection record", 900, "waste services", "case system", 1, 30,
            people=["RES-3174"]),
        rec("DOC-6461", "FOI-6306", f"Complaint file of {_year(d_ago(today, 700))}", 700, "complaints", "case system", 1, 30,
            people=["RES-3174"]),
        # plain records around the cases
        rec("DOC-6470", "FOI-6310", "Street lighting repair log, Northgate", 50, "street lighting", "case system", 1, 15),
        rec("DOC-6471", "FOI-6310", "Reply to FOI-6310 with the count of repairs", 45, "information governance",
            "case system", 1, 10),
        rec("DOC-6472", "FOI-6311", "Plans of the old market hall", 3000, "property", "property records", 6, 20),
    ]


def _year(iso: str) -> str:
    return iso[:4]


def build_information(today: date) -> dict:
    return {
        "cs_information_requests": {r["id"]: r for r in request_records(today)},
        "cs_records_held": {r["id"]: r for r in record_records(today)},
        "cs_exemptions": {eid: {"id": eid, "title": title, "qualified": qualified, "exemption": text}
                          for eid, title, qualified, text in EXEMPTIONS},
        "cs_information_rules": {rid: {"id": rid, "title": title, "rule": text} for rid, title, text in RULES},
    }


def counts(d: dict) -> dict:
    return {"information requests open": sum(1 for r in d.get("cs_information_requests", {}).values()
                                             if r.get("status") == "open")}


# ------------------------------------------------------------------ arrivals
_TEMPLATES = [  # requester, channel, text, records: (title, team, system, items, minutes, dated, people, notes)
    (_requester("RES-3179"), "online", "Please send the repair records of the street lights on Beacon Road this year.",
     [("Street lighting repair log, Beacon Road", "street lighting", "case system", 14, 5, 20, (), ())]),
    (_requester(description="a member of the public"), "email",
     "Please send the grants awarded in round GRD-82, with each recipient and the amount awarded.",
     [("The panel's decision list for GRD-82", "community grants", "grants system", 1, 15, 380, (), ())]),
    (_requester(description="a local councillor's researcher"), "email",
     "Please send the cleaning contract for city buildings and the bids received for it.",
     [("Bids received for TND-9102", "procurement", "procurement system", 3, 30, 17, (),
       ({"kind": "commercial", "text": "The bids are under evaluation.", "bid_id": "BID-9210", "tender_id": "TND-9102"},))]),
]


def _new_request(store, n: int) -> tuple[str, str]:
    today = store.settings.municipality_today
    requester, channel, text, records = _TEMPLATES[n % len(_TEMPLATES)]
    reqs = store.data.setdefault("cs_information_requests", {})
    held = store.data.setdefault("cs_records_held", {})
    fid = store.next_free("information_request", 6370, reqs, lambda k: f"FOI-{k}")
    reqs[fid] = _request(today, fid, 0, "09:40", dict(requester), channel, text)
    for title, team, system, items, minutes, dated, people, notes in records:
        did = store.next_free("record_held", 6480, held, lambda k: f"DOC-{k}")
        held[did] = _record(today, did, fid, title, dated, team, system, items, minutes, people=people,
                            notes=[dict(x) for x in notes])
    who = requester.get("resident_id") or requester.get("description")
    return fid, (f"An information request was received: {fid}, from {who}, by {channel}, on "
                 f"{long_time(reqs[fid]['received_at'])}. Review information request {fid}.")


EVENTS = {"information-request": _new_request}
