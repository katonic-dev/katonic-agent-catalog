"""Seed of the medical devices, part of the quality system: the recall rules MD-1 to MD-4, the device register (each
device with its maker, model, serial number where one is recorded, and where it is: a ward, or on loan outside the
hospital) and four recall notices received from makers between 20 Nov and 30 Nov 2026.

A recall notice names a maker, a model and a range of serial numbers, both ends included. A serial number is a model's
letters and a number: two serial numbers of one model compare by their number. The makers and models are simulated.

A date is counted from the organisation date (30 Nov 2026). The arrival recall-notice adds one notice from RCL-7770 upward.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, long_date

RECALL_RULES = [
    ("MD-1", "An affected device", "A device is affected when its maker and model are the notice's and its serial number "
     "falls within the notice's range, both ends included. A device of that model whose serial number is outside the range "
     "is not affected."),
    ("MD-2", "Where it is", "Each affected device is listed with where the register places it: on a ward, or on loan outside "
     "the hospital with the place and the day it went."),
    ("MD-3", "No serial number", "A device whose serial number is not recorded cannot be checked against a range, and is "
     "listed as cannot tell until its serial number is found."),
    ("MD-4", "Who decides", "The medical devices officer decides what is done with each affected device and tells the ward. "
     "This check takes no device out of use and tells no one."),
]


def _dev(did, maker, model, serial, ward=None, loan=None) -> dict:
    return {"id": did, "maker": maker, "model": model, "serial_number": serial, "ward_id": ward, "on_loan": loan}


def device_records(today: date) -> list[dict]:
    pump, monitor, suction, mattress = (("Corvane Medical", "Infusa 300 infusion pump"),
                                        ("Tessaline", "Vigil M5 patient monitor"),
                                        ("Brenmoor", "Airlo 2 portable suction unit"),
                                        ("Corvane Medical", "Glidebed 7 mattress pump"))
    return [
        _dev("DEV-6101", *pump, "IP3-2101", ward="WRD-31"),
        _dev("DEV-6102", *pump, "IP3-2140", ward="WRD-34"),
        _dev("DEV-6201", *monitor, "VM5-04100", ward="WRD-31"),
        _dev("DEV-6202", *monitor, "VM5-04187", ward="WRD-33"),
        _dev("DEV-6203", *monitor, "VM5-04250", ward="WRD-35"),
        _dev("DEV-6204", *monitor, "VM5-04251", ward="WRD-32"),
        _dev("DEV-6301", *suction, "AS2-0544", loan={"to": "Port Ilvane Hospice", "since": d_ago(today, 28)}),
        _dev("DEV-6302", *suction, "AS2-0612", ward="WRD-35"),
        _dev("DEV-6401", *mattress, "GB7-4120", ward="WRD-36"),
        _dev("DEV-6402", *mattress, None, ward="WRD-32"),
    ]


def _notice(nid, maker, model, first, last, issued, received, action) -> dict:
    return {"id": nid, "maker": maker, "model": model, "serial_from": first, "serial_to": last, "issued_on": issued,
            "received_on": received, "action_asked": action}


def recall_notice_records(today: date) -> list[dict]:
    return [
        # the model is held, and no device of it is in the range
        _notice("RCL-7701", "Corvane Medical", "Infusa 300 infusion pump", "IP3-1000", "IP3-1499", d_ago(today, 12),
                d_ago(today, 10), "Check the occlusion alarm of each pump in the range before its next use."),
        # three monitors in the range, two of them at its ends, and one just outside it
        _notice("RCL-7702", "Tessaline", "Vigil M5 patient monitor", "VM5-04100", "VM5-04250", d_ago(today, 5),
                d_ago(today, 4), "Stop using each monitor in the range and return it to the maker for a new battery."),
        # one unit in the range, on loan outside the hospital
        _notice("RCL-7703", "Brenmoor", "Airlo 2 portable suction unit", "AS2-0500", "AS2-0599", d_ago(today, 2),
                d_ago(today, 1), "Replace the collection jar seal of each unit in the range with the seal sent by the maker."),
        # one pump outside the range, and one with no serial number recorded
        _notice("RCL-7704", "Corvane Medical", "Glidebed 7 mattress pump", "GB7-3000", "GB7-3999", d_ago(today, 1),
                d_ago(today, 0), "Stop using each pump in the range and ask the maker for a replacement."),
    ]


# ------------------------------------------------------------------ the arrival
NOTICE_TEMPLATES = [
    # maker, model, first and last serial number, action asked
    ("Corvane Medical", "Infusa 300 infusion pump", "IP3-2140", "IP3-2199",
     "Check the door latch of each pump in the range before its next use."),
    ("Brenmoor", "Airlo 2 portable suction unit", "AS2-0545", "AS2-0611",
     "Replace the power lead of each unit in the range with the lead sent by the maker."),
    ("Corvane Medical", "Glidebed 7 mattress pump", "GB7-4100", "GB7-4199",
     "Stop using each pump in the range and return it to the maker for a new hose."),
]


def _recall_notice(store, n: int):
    today = store.settings.health_today
    notices = store.data.setdefault("ql_recall_notices", {})
    maker, model, first, last, action = NOTICE_TEMPLATES[n % len(NOTICE_TEMPLATES)]
    nid = store.next_free("recall-notice", 7770, notices, lambda k: f"RCL-{k}")
    notices[nid] = _notice(nid, maker, model, first, last, d_ago(today, 1), d_ago(today, 0), action)
    return nid, (f"A recall notice arrived: {nid}, from {maker}, for the {model}, serial numbers {first} to {last}, received on "
                 f"{long_date(d_ago(today, 0))}. Check recall notice {nid}.")


EVENTS = {"recall-notice": _recall_notice}


def build_devices(today: date) -> dict:
    return {
        "ql_recall_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in RECALL_RULES},
        "ql_devices": {r["id"]: r for r in device_records(today)},
        "ql_recall_notices": {r["id"]: r for r in recall_notice_records(today)},
    }
