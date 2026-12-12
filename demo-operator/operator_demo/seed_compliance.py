"""Seed data for the compliance system: the two simulated regulators and their publications, the obligations register,
the returns owed to the Meridia Communications Authority with their formats, and, from the parts in their own files, the
records each return is worked out from, the privacy procedure, the data map, the data subject requests and the staff
policies.

The Meridia Communications Authority (MCA) and the Meridia Data Protection Office (MDPO) are simulated, and so is every
publication of theirs below. Every date is built from the operator date. A figure of the obligations register is the
register's own: OBL-01 gives the times of clauses CC-3 and CC-4 of the complaints code in the care system, and the return
format asks for the same 30 days.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from . import seed_compliance_policies, seed_compliance_privacy, seed_compliance_quarter, seed_compliance_regulatory
from .seed_common import at, d_ago, d_ahead, long_date

READ_AT = "06:00"   # the time of day the system reads the two feeds on the operator date
WINDOW_DAYS = 30    # a list of publications covers the 30 days up to and including the operator date
QOS_DAYS = 60       # OBL-02: the quality of service return is sent within 60 days of the quarter's end
REPORT_HOURS = 24   # OBL-03 and RF-12: a major outage is reported within 24 hours of its start
MAJOR_LINES, MAJOR_MINUTES = 10_000, 60   # RF-11: exactly on either figure meets it

AUTHORITY = "Meridia Communications Authority"
DATA_OFFICE = "Meridia Data Protection Office"


def regulators() -> dict:
    return {
        "MCA": {"id": "MCA", "name": f"{AUTHORITY} (simulated)", "short_name": "the MCA", "feed": "mca",
                "what_it_does": "licenses the operators of Meridia and sets the rules on their service"},
        "MDPO": {"id": "MDPO", "name": f"{DATA_OFFICE} (simulated)", "short_name": "the MDPO", "feed": "mdpo",
                 "what_it_does": "oversees how personal data is handled in Meridia"},
    }


def source_status(today: date) -> dict:
    """How each regulator's feed was read on the operator date. The admin route that makes a feed unreadable changes it."""
    return {rid: {"regulator": rid, "status": "read", "at": at(today, 0, READ_AT)} for rid in ("MCA", "MDPO")}


def obligations() -> dict:
    rows = [
        ("OBL-01", "A complaint is acknowledged within 2 working days and given a final response within 30 days (clauses CC-3 and CC-4 "
                   "of the complaints code).", "MCA-R-2025-03, paragraphs 4 and 5", "MCA", "Head of Customer Care", "the complaints code",
         [{"what": "acknowledgement", "value": 2, "unit": "working days"}, {"what": "final response", "value": 30, "unit": "days"}]),
        ("OBL-02", "A quality of service return is sent for each quarter, within 60 days of the quarter's end.", "MCA-R-2025-06", "MCA",
         "Compliance Officer", "the return procedure", [{"what": "time to send the return", "value": 60, "unit": "days"}]),
        ("OBL-03", "A major outage is reported within 24 hours of its start. Major: 10,000 lines or more out for 60 minutes or more.",
         "MCA-R-2025-06, paragraph 9", "MCA", "Head of Network Operations", "the incident procedure",
         [{"what": "time to report", "value": 24, "unit": "hours"}, {"what": "lines out", "value": 10_000, "unit": "lines"},
          {"what": "time out", "value": 60, "unit": "minutes"}]),
        ("OBL-04", "A number is ported on a date inside the limits of the porting rules.", "MCA-R-2024-11", "MCA", "Head of Orders",
         "the porting rules", []),
        ("OBL-05", "A customer's identity is checked before any change of SIM.", "MCA-R-2026-02", "MCA", "Head of Fraud",
         "the identity procedure", []),
        ("OBL-06", "A personal data breach is reported to the MDPO within 72 hours.", "MDPO-G-2026-04", "MDPO", "Privacy Officer",
         "the breach procedure", [{"what": "time to report", "value": 72, "unit": "hours"}]),
        ("OBL-07", "A person's request to see or erase their data is answered within 30 days.", "MDPO-G-2025-02", "MDPO", "Privacy Officer",
         "the privacy procedure", [{"what": "time to answer", "value": 30, "unit": "days"}]),
        ("OBL-08", "Billing records are kept for 6 years.", "MCA-R-2024-07", "MCA", "Finance Director", "the retention schedule",
         [{"what": "time kept", "value": 6, "unit": "years"}]),
        ("OBL-09", "Calls to the emergency number are carried from every line at no charge, a barred line included.", "MCA-R-2023-01", "MCA",
         "Head of Network Operations", "the barring procedure", []),
        ("OBL-10", "The yearly licence fee is paid by the date in the fee notice.", "the licence", "MCA", "Finance Director",
         "the finance calendar", []),
    ]
    return {oid: {"id": oid, "says": says, "comes_from": source, "regulator": reg, "owner": owner, "met_by": met_by, "figures": figures}
            for oid, says, source, reg, owner, met_by, figures in rows}


def _pub(pid, regulator, reference, kind, published, title, text, key_dates, noted=None, attachments=None) -> dict:
    return {"id": pid, "regulator": regulator, "reference": reference, "kind": kind, "published": published, "title": title,
            "text": text, "key_dates": key_dates, "attachments": attachments or [], "noted_on": noted}


def _noted(day: str, obligations_: list[str]) -> dict:
    return {"date": day, "obligations": obligations_, "by_role": "the compliance officer"}


def publications(today: date) -> dict:
    """Every publication the system holds, newest first. Each date in a text is one of its key_dates, written out."""
    y = today.year
    fee_day, final_day, comments_day, maps_day = d_ahead(today, 64), d_ahead(today, 65), d_ahead(today, 48), d_ahead(today, 124)
    rows = [
        _pub("PUB-5706", "MDPO", f"MDPO-N-{y}-12", "notice", d_ago(today, 2), "Revised times for answering requests",
             "Notice to controllers. The times within which a controller answers a person's request to see or to erase their data "
             "are revised as set out in Annex 2 to this notice. Controllers bring their procedures into line with Annex 2.", []),
        _pub("PUB-5703", "MCA", f"MCA-N-{y}-08", "notice", d_ago(today, 3), "Coverage maps",
             f"Notice to licensed operators. From {long_date(maps_day)} every operator publishes a map of the coverage of its mobile "
             "network and brings it up to date each quarter. The map shows where a mobile service can be used outdoors.",
             [maps_day]),
        _pub("PUB-5701", "MCA", f"MCA-C-{y}-11", "circular", d_ago(today, 4), "Final response time for complaints",
             f"Circular to licensed operators. From {long_date(final_day)} an operator gives its final response to a complaint within "
             "20 days of receiving it, in place of 30 days. The time for acknowledging a complaint does not change. Paragraph 5 of "
             "MCA-R-2025-03 is amended to that effect.", [final_day]),
        _pub("PUB-5702", "MCA", f"MCA-CP-{y}-04", "consultation paper", d_ago(today, 5), "The size of a major outage",
             "Consultation paper. The Authority proposes to lower the size at which an outage is major from 10,000 lines to 5,000 "
             "lines, and asks for comments. No rule changes until the Authority has decided, after the consultation. Comments are "
             f"invited until {long_date(comments_day)}.", [comments_day]),
        _pub("PUB-5704", "MDPO", f"MDPO-G-{y}-09", "guidance", d_ago(today, 11), "What a breach report holds",
             "Guidance to controllers. A report of a personal data breach to the Office holds what happened, when it was found, the "
             "kinds of data and the number of people concerned, what has been done about it, and a contact.", [],
             noted=_noted(d_ago(today, 7), ["OBL-06"])),
        _pub("PUB-5700", "MCA", f"MCA-N-{y}-07", "notice", d_ago(today, 33), "Licence fee notice",
             f"Fee notice to licensed operators. The yearly licence fee of each operator for the coming year is due by "
             f"{long_date(fee_day)}.", [fee_day], noted=_noted(d_ago(today, 28), ["OBL-10"])),
        _pub("PUB-5698", "MCA", f"MCA-C-{y}-08", "circular", d_ago(today, 40), "The quality of service return",
             "Circular to licensed operators. The quality of service return for each quarter is sent within 60 days of the "
             "quarter's end, in the format the Authority publishes.", [], noted=_noted(d_ago(today, 35), ["OBL-02"])),
    ]
    return {p["id"]: p for p in rows}


def formats() -> dict:
    qos = [
        ("RF-1", "The quarter.", "text"),
        ("RF-2", "Faults reported in the quarter: the count.", "figure"),
        ("RF-3", "Faults repaired within 2 working days: the count and the percentage of RF-2.", "figure"),
        ("RF-4", "The average time to repair a fault, in hours.", "figure"),
        ("RF-5", "Complaints received in the quarter: the count.", "figure"),
        ("RF-6", "Complaints given a final response within 30 days: the count and the percentage of RF-5.", "figure"),
        ("RF-7", "Call set-up success: the percentage of call attempts that connected.", "figure"),
        ("RF-8", "Significant service degradation events: the count.", "figure"),
        ("RF-9", "Planned work and planned tests are left out of RF-2 to RF-4.", "rule"),
    ]
    mor = [
        ("RF-11", "A major outage takes 10,000 lines or more out of service for 60 minutes or more. Exactly 10,000 lines and exactly 60 "
                  "minutes meet it.", "rule"),
        ("RF-12", "The report is due within 24 hours of the outage's start.", "rule"),
        ("RF-13", "The start, the end and the duration in minutes.", "figure"),
        ("RF-14", "The lines out at the peak, and the regions.", "figure"),
        ("RF-15", "The cause as the operator has recorded it, or that none is recorded yet.", "text"),
        ("RF-16", "Whether calls to the emergency number were affected.", "text"),
        ("RF-17", "Planned work and planned tests are not reported.", "rule"),
    ]
    return {
        "FMT-QOS": {"id": "FMT-QOS", "title": "The quality of service return", "regulator": "MCA", "rule": "MCA-R-2025-06",
                    "items": [{"id": i, "asks": a, "kind": k} for i, a, k in qos],
                    "sentence": "The format does not say what makes a degradation significant."},
        "FMT-MOR": {"id": "FMT-MOR", "title": "The major outage report", "regulator": "MCA", "rule": "MCA-R-2025-06, paragraph 9",
                    "items": [{"id": i, "asks": a, "kind": k} for i, a, k in mor], "sentence": ""},
    }


def returns(today: date) -> dict:
    first, last = seed_compliance_quarter.quarter_of(today)
    outages = seed_compliance_quarter._outages(today)
    out = {"RET-5501": {"id": "RET-5501", "kind": "quality of service return", "format_id": "FMT-QOS",
                        "title": f"The quality of service return for {seed_compliance_quarter.quarter_label(first)}",
                        "quarter": {"first": first.isoformat(), "last": last.isoformat()},
                        "outage_id": None, "due": (last + timedelta(days=QOS_DAYS)).isoformat(), "obligation": "OBL-02",
                        "status": "not submitted", "drafts": [], "submission": None}}
    for rid, oid in (("RET-5502", "OUT-7701"), ("RET-5503", "OUT-7702"), ("RET-5504", "OUT-7703"), ("RET-5505", "OUT-7704"),
                     ("RET-5506", "OUT-7706"), ("RET-5507", "OUT-7707")):
        start = outages[oid]["start"]
        due = (datetime.fromisoformat(start) + timedelta(hours=REPORT_HOURS)).isoformat(timespec="minutes")
        out[rid] = {"id": rid, "kind": "major outage report", "format_id": "FMT-MOR",
                    "title": f"The report of outage {oid} of {long_date(start)}", "quarter": None, "outage_id": oid, "due": due,
                    "obligation": "OBL-03", "status": "not submitted", "drafts": [], "submission": None}
    return out


def build_compliance(today: date) -> dict:
    return {
        "cp_regulators": regulators(), "cp_source_status": source_status(today), "cp_obligations": obligations(),
        "cp_publications": seed_compliance_regulatory.all_publications(publications(today), today),
        "cp_rules": seed_compliance_regulatory.rules(), "cp_impact_notes": {"notes": []}, "cp_feed_series": {},
        "cp_formats": formats(), "cp_returns": returns(today), "cp_quarter_records": seed_compliance_quarter.build_quarter(today),
        "cp_privacy_procedure": seed_compliance_privacy.procedure(), "cp_data_map": seed_compliance_privacy.data_map(),
        "cp_requests": seed_compliance_privacy.requests(today), "cp_record_index": seed_compliance_privacy.record_index(today),
        "cp_policies": seed_compliance_policies.policies(),
    }


def add_to_other_systems(data: dict, today: date) -> None:
    """What this area adds to a system an earlier group built: the outages and the ticket of the assurance system."""
    seed_compliance_quarter.add_to_assurance(data, today)


def counts(d: dict) -> dict:
    returns_ = d.get("cp_returns", {}).values()
    requests_ = d.get("cp_requests", {}).values()
    return {"returns_not_submitted": sum(1 for r in returns_ if r.get("status") == "not submitted"),
            "data_subject_requests_open": sum(1 for r in requests_ if r.get("status") == "open")}


EVENTS = {"data-subject-request": seed_compliance_privacy.new_request}
