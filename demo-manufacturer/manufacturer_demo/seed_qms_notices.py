"""Seed of the QMS for Supplier Non-Conformance Notice Draft: for the non-conformance reports caused by supplier material,
NCR-7821 to NCR-7824, the supplier lot and goods receipt each came in on, and the costs recorded against them. A report
with no supplier recorded is not one of these (NCR-8101 answers 404 here), and NCR-7899 is not held. The arrival
supplier-non-conformance-raised adds a report caused by supplier material from NCR-7870.

The notice rules SN-1 to SN-5 are kept here as text; the QMS works them out in systems/qms_notices.py. Every date is built
from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free, long_date
from .seed_qms_ncr import _ncr

SN_RULES = [
    ("SN-1", "The supplier",
     "The notice goes to the supplier the report records as the source of the material. Where that supplier is not held, "
     "the notice cannot be addressed."),
    ("SN-2", "The evidence",
     "The notice lists the supplier lot and the goods receipt the material came in on, the quantity affected of the lot, "
     "and each measurement outside its specification. A supplier lot or goods receipt not recorded is missing; a report "
     "with no measurement outside its specification has no evidence to send; a specification not held cannot be told."),
    ("SN-3", "The cost",
     "Each cost recorded against the report is listed with its total. A report with no cost recorded is missing its cost."),
    ("SN-4", "The request",
     "The notice asks the supplier to contain its stock within 2 working days and to answer with a corrective action "
     "within 10 working days of the company date."),
    ("SN-5", "The proposal",
     "Anything missing: evidence missing before the notice. Otherwise anything that cannot be told: records missing. "
     "Otherwise notice ready to send. The supplier quality engineer sends the notice and decides any charge; the draft "
     "sends nothing and charges no one."),
]

# report, supplier lot, goods receipt, days ago received
DETAILS = [
    ("NCR-7821", "QI-24-1187", "GRN-6411", 7),
    ("NCR-7822", "QI-24-1123", "GRN-6402", 20),
    ("NCR-7823", None, "GRN-6377", 47),
    ("NCR-7824", "PB-6206-0931", "GRN-6395", 26),
]

# id, report, kind, words, amount
COSTS = [
    ("NCC-7901", "NCR-7821", "sorting", "3.5 hours sorting the impellers in stock", "147.00"),
    ("NCC-7902", "NCR-7821", "scrap", "one impeller scrapped", "212.00"),
    ("NCC-7903", "NCR-7823", "sorting", "2 hours sorting the impellers in stock", "84.00"),
    ("NCC-7904", "NCR-7824", "sorting", "2 hours sorting the bearings in stock", "84.00"),
    ("NCC-7905", "NCR-7824", "freight", "return freight of the rejected bearings", "65.00"),
]


def build_notices(today: date) -> dict:
    return {
        "qms_sn_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in SN_RULES},
        "qms_supplier_receipts": {grn: {"id": grn, "ncr_id": n, "supplier_lot": lot, "receipt_id": grn,
                                      "received_on": d_ago(today, ago)} for n, lot, grn, ago in DETAILS},
        "qms_nc_costs": {i: {"id": i, "ncr_id": n, "kind": k, "words": w, "amount": a, "currency": "GBP"}
                         for i, n, k, w, a in COSTS},
    }


NOTICE_TEMPLATES = [
    ("ITM-2212", "SPC-8222", "SUP-3105", "3.87", "GAU-306", "Impeller vanes thin on receipt at the assembly bench."),
    ("ITM-2205", "SPC-8225", "SUP-3102", "30.003", "GAU-302", "Bearing bore oversize found at the assembly bench."),
    # the gauge was due for calibration nine days before the company date, so the sender writes why the evidence stands
    ("ITM-2202", "SPC-8223", "SUP-3105", "3.37", "GAU-305", "Impeller vane thin on one impeller at the assembly bench."),
]


def supplier_non_conformance_raised(store, n: int):
    """A report caused by supplier material is raised: NCR-7870 onward, from the three templates in turn, with its
    supplier lot, goods receipt and one sorting cost, ready for a notice. The third, such as NCR-7872, was measured with a
    gauge out of calibration."""
    today = store.settings.plant_today
    item, spec, sup, value, gauge, words = NOTICE_TEMPLATES[n % len(NOTICE_TEMPLATES)]
    number = first_free(store.data["qms_ncrs"], "NCR-", 7870, passed_over=(7899,))
    nid = f"NCR-{number}"
    r = _ncr(nid, item, spec, f"LOT-{number}0", 1, 20, 0, "EMP-406", "WC-121", "open",
             [("sample 1", value, gauge, 0, "EMP-406")], {"action": "lot held in the quarantine cage", "by": "EMP-406"},
             words, today)
    r["supplier_id"] = sup
    d = store.data
    d["qms_ncrs"][nid] = r
    grn = f"GRN-{6470 + n}"
    d["qms_supplier_receipts"][grn] = {"id": grn, "ncr_id": nid, "supplier_lot": f"SL-{number}", "receipt_id": grn,
                                       "received_on": d_ago(today, 0)}
    cid = f"NCC-{7970 + n}"
    d["qms_nc_costs"][cid] = {"id": cid, "ncr_id": nid, "kind": "sorting", "words": "1 hour sorting the stock",
                              "amount": "42.00", "currency": "GBP"}
    return nid, f"Non-conformance report {nid} on {item} from {sup} is raised on {long_date(d_ago(today, 0))}."
