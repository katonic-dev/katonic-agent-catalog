"""Legal, Vendor Data Processing Agreement Check: vendors' data terms DPA-5601 to DPA-5604 (lg_vendor_data_terms) and the
required data clauses RDC-1 to RDC-7 (lg_required_data_clauses), with the rules DP-1 to DP-6. Every record is simulated:
no law, regulator, court, registry or person here is real. Every date is written as it reads for 30 Nov 2026 and built
the same number of days from the company date, so the data moves with the company date."""

from __future__ import annotations

from datetime import date

from .seed_legal_common import w

DP_RULES = [
    ("DP-1", "The required data clauses RDC-1 to RDC-7, each with its heading and its words, are what a vendor that "
             "processes the company's personal data agrees."),
    ("DP-2", "As required: a clause of the vendor's terms under the same heading holds the required words."),
    ("DP-3", "Altered: a clause under the same heading holds other words. Both are given, and neither is judged."),
    ("DP-4", "Missing: no clause of the vendor's terms is under the heading."),
    ("DP-5", "Terms received without their clauses cannot be checked. Not recorded."),
    ("DP-6", "Privacy counsel decides whether the terms may be agreed; nothing is accepted or sent."),
]
RULES = DP_RULES


REQUIRED = [
    ("RDC-1", "Processing on instructions",
     "The vendor processes the personal data only on the company's documented instructions."),
    ("RDC-2", "Confidentiality",
     "The vendor ensures that every person who processes the personal data is bound by confidentiality."),
    ("RDC-3", "Security",
     "The vendor keeps appropriate technical and organisational measures to protect the personal data."),
    ("RDC-4", "Sub-processors", "The vendor engages no sub-processor without the company's prior written consent."),
    ("RDC-5", "Breach notice",
     "The vendor tells the company of a personal data breach within 48 hours of becoming aware of it."),
    ("RDC-6", "Audit", "The vendor allows the company to audit its processing of the personal data on 30 days' notice."),
    ("RDC-7", "Return and deletion",
     "At the end of the services the vendor returns or deletes the personal data, as the company chooses."),
]


def required_clauses() -> dict:
    return {rid: {"id": rid, "heading": h, "words": t} for rid, h, t in REQUIRED}


def vendor_data_terms(today: date) -> dict:
    words = {h: t for _, h, t in REQUIRED}

    def clauses(order, changed=None, left_out=()):
        changed = changed or {}
        out, n = [], 0
        for heading in order:
            if heading in left_out:
                continue
            n += 1
            out.append({"number": n, "heading": heading, "words": changed.get(heading, words[heading])})
        return out

    every = [h for _, h, _ in REQUIRED]

    def t(tid, vendor, received, services, cl, note=None):
        return {"id": tid, "vendor_id": vendor, "received_on": w(today, received), "received_by": "EMP-3021",
                "services": services, "clauses": cl, "note": note}

    rows = [
        t("DPA-5601", "VEN-526", "24 Nov 2026", "IT support with access to the staff directory",
          clauses(["Processing on instructions", "Security", "Confidentiality", "Sub-processors", "Breach notice",
                   "Audit", "Return and deletion"])),
        t("DPA-5602", "VEN-533", "25 Nov 2026", "recruitment, with candidates' records",
          clauses(every, left_out=("Audit",))),
        t("DPA-5603", "VEN-534", "26 Nov 2026", "travel booking, with travellers' names and passport numbers",
          clauses(every, changed={
              "Sub-processors": "The vendor may engage a sub-processor on 14 days' notice to the company.",
              "Breach notice": "The vendor tells the company of a personal data breach within 7 days of becoming aware "
                               "of it."})),
        t("DPA-5604", "VEN-531", "27 Nov 2026", "training courses, with trainees' names and results", None,
          note="The vendor's covering letter says its data schedule is attached; no schedule was received."),
    ]
    return {x["id"]: x for x in rows}


def build_vendor_terms(today: date) -> dict:
    return {"lg_vendor_data_terms": vendor_data_terms(today), "lg_required_data_clauses": required_clauses()}


def counts(d: dict) -> dict:
    return {"vendor data terms received": len(d.get("lg_vendor_data_terms", {}))}
