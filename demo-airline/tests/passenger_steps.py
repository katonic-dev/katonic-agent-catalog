"""The steps the tests of the passenger system's changes share: a draft saved on a record, and each change's address and
body with its usual values. A test gives only what it is about."""
from datetime import date

from conftest import H

# A month end, the first of January, weekend days, a leap day and the first days of April among them.
DAYS = [date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1), date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 1),
        date(2027, 4, 3), date(2027, 6, 27), date(2027, 10, 31), date(2028, 1, 1), date(2028, 2, 29), date(2028, 3, 1),
        date(2028, 4, 2), date(2028, 12, 31)]
DRAFTS = {
    "CMC": ("/passenger/compensation-claims/{}/assessments", "met", "for the claims officer, eligible as assessed"),
    "BGC": ("/passenger/baggage-claims/{}/assessments", "met", "for the baggage claims officer, supported as claimed"),
    "LEG": ("/passenger/flights/{}/rebooking-options-drafts", "seat found",
            "for the rebooking supervisor, a seat for every booking to confirm"),
    "STN": ("/passenger/stations/{}/bag-follow-up-lists", "in tracing", "for the baggage services manager, bags in tracing"),
}
OFFICER, MANAGER = "claims officer", "claims manager"


def save(client, rid: str) -> int:
    """Save a draft on a record and give its version."""
    path, mark, proposal = DRAFTS[rid[:3]]
    body = {"rows": [{"item": "x", "what_the_records_show": "x", "mark": mark}], "proposal": proposal}
    r = client.post(path.format(rid), json=body, headers=H)
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def decision(cid: str, what: str = "accepted", role: str = OFFICER, by: str = "Hester Amblecote", version: int = 1) -> tuple:
    """The address and the body of a decision on a compensation or a baggage claim."""
    baggage = cid.startswith("BGC")
    return (f"/passenger/{'baggage' if baggage else 'compensation'}-claims/{cid}/decision",
            {"draft_version": version, "decision": what, "reason": "As the records show.", "decided_by": by,
             "role": f"baggage {role}" if baggage else role})


def pay(cid: str, by: str = "Rufus Tanqueray") -> tuple:
    return "/passenger/payments", {"claim_id": cid, "paid_by": by}


def void(pid: str, role: str = MANAGER, by: str = "Isolde Farrant") -> tuple:
    return f"/passenger/payments/{pid}/void", {"reason": "Sent to the wrong account.", "voided_by": by, "role": role}


def rebook(bid: str, start: str, onto: str, version: int = 1) -> tuple:
    return (f"/passenger/bookings/{bid}/rebooking",
            {"from_flight": start, "onto_flight": onto, "draft_version": version, "confirmed_by": "Cosmo Leyland"})


def declare(fid: str, version: int = 1) -> tuple:
    return f"/passenger/bag-files/{fid}/declaration", {"draft_version": version, "declared_by": "Beatrix Holloway"}


def read(client, path: str) -> dict:
    r = client.get(f"/passenger{path}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def status(client, step: tuple) -> int:
    """The status a step answers with."""
    return client.post(step[0], json=step[1], headers=H).status_code


def arrive(client, kind: str) -> str:
    return client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"]
