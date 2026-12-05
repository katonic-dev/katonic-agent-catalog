"""Seed of the cases system, the ombudsman's enquiries: each enquiry the ombudsman has sent about a complaint that has been
through both stages, with what it asks for, and the complaint's file as the authority holds it. Merged in
seed_cases.build_cases.

A complaint file keeps its dated events (the complaint received, the acknowledgement, the stage 1 reply, the escalation to
stage 2, the stage 2 reply and the work the service recorded) and its documents, numbered D1, D2 and on within the file.
An officer is named by role only and the resident not at all. Nothing here answers the ombudsman, sends a pack or offers
a remedy.
"""

from __future__ import annotations

from datetime import date

from .seed_common import add_working_days, d_ago

RESPOND_WORKING_DAYS = 20


def _doc(n, title, dated) -> dict:
    return {"id": f"D{n}", "title": title, "dated": dated}


def _ev(on, kind, what, doc=None) -> dict:
    return {"on": on, "kind": kind, "what": what, "document": doc}


def _file(cid, service, about, s1_in, s1_days, s2_in_after, s2_days, *, work=(), s2_reply_on=None):
    """A complaint file: stage 1 received on s1_in and answered s1_days working days later; escalated s2_in_after
    working days after the stage 1 reply and answered s2_days working days after that (or on s2_reply_on)."""
    ack = add_working_days(s1_in, 1)
    s1_out = add_working_days(s1_in, s1_days)
    s2_in = add_working_days(s1_out, s2_in_after)
    s2_out = s2_reply_on or add_working_days(s2_in, s2_days)
    docs = [_doc(1, "the complaint as received at stage 1", s1_in), _doc(2, "the acknowledgement", ack),
            _doc(3, "the stage 1 reply", s1_out), _doc(4, "the request to take the complaint to stage 2", s2_in),
            _doc(5, "the stage 2 reply", s2_out)]
    events = [_ev(s1_in, "complaint received", f"The complaint was received at stage 1: {about}", "D1"),
              _ev(ack, "acknowledged", "The complaint was acknowledged at stage 1.", "D2"),
              _ev(s1_out, "stage 1 reply", f"The {service} team leader sent the stage 1 reply.", "D3"),
              _ev(s2_in, "escalated", "The resident asked for the complaint to go to stage 2.", "D4"),
              _ev(s2_out, "stage 2 reply", "The complaints manager sent the stage 2 reply.", "D5")]
    for on, what, held in work:
        if held:
            docs.append(_doc(len(docs) + 1, held, on))
        events.append(_ev(on, "work", what, docs[-1]["id"] if held else None))
    events.sort(key=lambda e: e["on"])
    return {"id": cid, "service_group": service, "about": about, "events": events, "documents": docs}


def enquiry_records(today: date) -> list[dict]:
    received = d_ago(today, 6)
    due = add_working_days(received, RESPOND_WORKING_DAYS)
    ask = lambda item, doc: {"item": item, "document": doc}  # noqa: E731
    base = [ask("a chronology of the complaint", "chronology"), ask("the complaint as received at stage 1", "D1"),
            ask("the stage 1 reply", "D3"), ask("the stage 2 reply", "D5")]

    # A whole file, both stages answered in time, every document held.
    f1 = _file("CFL-7601", "Waste", "the assisted collection at the home was missed four times in six weeks.",
               d_ago(today, 90), 8, 3, 15,
               work=[(add_working_days(d_ago(today, 90), 2),
                      "Waste Services added the home to the assisted collection round sheet.",
                      "the round sheet with the home added")])
    # The inspector's notes of the site visit are asked for and are not held.
    f2 = _file("CFL-7602", "Streets", "a pothole on the road outside the home was reported twice and not repaired.",
               d_ago(today, 75), 9, 2, 18,
               work=[(add_working_days(d_ago(today, 75), 3),
                      "A highways inspector visited the site. No notes of the visit are held.", None),
                     (add_working_days(d_ago(today, 75), 12), "The road repair crew repaired the pothole.",
                      "the repair record")])
    # The stage 2 reply is dated before the request to take the complaint to stage 2.
    s1_in3 = d_ago(today, 70)
    f3 = _file("CFL-7603", "Environment", "the noise team did not call back about a noise complaint.",
               s1_in3, 7, 5, 0, s2_reply_on=add_working_days(add_working_days(s1_in3, 7), 2))
    # The stage 1 reply took 14 working days.
    f4 = _file("CFL-7604", "Waste", "a garden waste bin was not delivered after it was paid for.",
               d_ago(today, 60), 14, 2, 12,
               work=[(add_working_days(d_ago(today, 60), 13), "Waste Services delivered the garden waste bin.",
                      "the delivery record")])
    return [
        {"id": "OEQ-8101", "received_on": received, "respond_by": due, "complaint": f1,
         "asks_for": [*base, ask("the records of the collection rounds", "D6")]},
        {"id": "OEQ-8102", "received_on": received, "respond_by": due, "complaint": f2,
         "asks_for": [*base, ask("the inspector's notes of the site visit", None), ask("the repair record", "D6")]},
        {"id": "OEQ-8103", "received_on": received, "respond_by": due, "complaint": f3,
         "asks_for": [*base, ask("the request to take the complaint to stage 2", "D4")]},
        {"id": "OEQ-8104", "received_on": received, "respond_by": due, "complaint": f4,
         "asks_for": [*base, ask("the delivery record", "D6")]},
    ]


def build_ombudsman(today: date) -> dict:
    return {"cs_ombudsman_enquiries": {r["id"]: r for r in enquiry_records(today)}}
