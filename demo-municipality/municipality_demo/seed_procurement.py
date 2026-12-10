"""Seed of the procurement system: tenders (TND-) with their lots and published award criteria, bids (BID-) with the
evaluators' marks, and the evaluation rules TE-1 to TE-8. The suppliers' part (debarment list, compliance documents,
contracts and the due diligence rules SD-1 to SD-7) is in seed_procurement_suppliers and merged here.

The words are those of the Open Contracting Data Standard: ocid, tender, tenderPeriod, lot, relatedLots, bid, tenderer,
award criteria, party, supplier, buyer. The authority claims no conformance. A bid keeps what the tenderer sent; its status
stays pending until the evaluation committee decides. Nothing here awards a contract or excludes a bid.
"""

from __future__ import annotations

from datetime import date, timedelta

from . import seed_procurement_bids, seed_procurement_notices, seed_procurement_suppliers
from .seed_common import at, d_ago, long_date

BUYER = "Port Ilvane Municipality"
DOCS_REQUIRED = ["form of tender", "pricing schedule", "method statement", "public liability insurance certificate",
                 "tax clearance certificate"]

EVALUATION_RULES = [
    ("TE-1", "Documents", "Each bid holds every document the tender requires: a signed form of tender, the pricing "
                          "schedule, a method statement, a public liability insurance certificate and a tax clearance "
                          "certificate. The system lists any missing."),
    ("TE-2", "Bid validity", "Each bid is valid for at least 90 days after the end of the tender period. A valid-until date "
                             "on the 90th day meets it."),
    ("TE-3", "Late bids", "A bid received after the end of the tender period (date and time) is late and is not scored. A "
                          "bid received at the closing time exactly is on time."),
    ("TE-4", "Weighted score", "The weighted score of a bid on a lot is the sum over the lot's criteria of: for a quality "
                               "criterion, the weight times the mean of the evaluators' marks divided by 10; for price, the "
                               "weight times the lowest on-time price on the lot divided by the bid's price. The system "
                               "gives the total to two decimals, rounded half up from the exact figures, and ranks the "
                               "lot's on-time bids highest first; equal totals share a rank. A bid with a mark missing has "
                               "no score, and the lot's ranking cannot be told until every mark is in."),
    ("TE-5", "Spread of marks", "On any quality criterion, a spread (the highest evaluator's mark minus the lowest) of more "
                                "than 3 points is flagged for moderation. A spread of exactly 3 is not flagged."),
    ("TE-6", "Abnormally low price", "A price is flagged as abnormally low when it is more than 20% below the mean of the "
                                     "lot's on-time prices, or when it is the lowest price and more than 15% below the "
                                     "second lowest. A price exactly 20% below the mean, or exactly 15% below the second "
                                     "lowest, is not flagged."),
    ("TE-7", "Identical prices", "Two or more on-time bids from different tenderers with the same price on the same lot "
                                 "are flagged as identical prices."),
    ("TE-8", "Fixed price", "TE-6 and TE-7 do not apply on a lot whose price the buyer fixed."),
]


def _lot(lid, title, criteria, evaluators, fixed_price=None):
    rated = fixed_price is None
    return {"id": lid, "title": title, "evaluators": list(evaluators),
            "award_criteria": {"kind": "ratedCriteria" if rated else "qualityOnly",
                               "criteria": [{"name": n, "weight": w, "type": "price" if n == "price" else "quality"}
                                            for n, w in criteria],
                               "fixed_price_usd": fixed_price,
                               "fixed_price_basis": "a year" if fixed_price else None}}


def _tender(today, tid, title, ended, lots, chair, *, variants=False, cover=5000000.0, status="evaluation",
            started=None, contract=None):
    end = at(today, ended, "12:00")
    return {"id": tid, "ocid": f"ocds-pim-{tid}", "buyer": BUYER, "title": title, "procurementMethod": "open",
            "procurementMethodDetails": "open procedure", "status": status,
            "tenderPeriod": {"startDate": at(today, started or ended + 35, "09:00"), "endDate": end},
            "documents_required": list(DOCS_REQUIRED), "minimum_bid_validity_days": 90,
            "variant_bids_allowed": variants, "minimum_insurance_cover_usd": cover,
            "evaluation_committee": {"chair": chair, "members": sorted({e for lot in lots for e in lot["evaluators"]})},
            "lots": lots, "contract_id": contract}


def tender_records(today: date) -> list[dict]:
    t = lambda *a, **k: _tender(today, *a, **k)  # noqa: E731
    return [
        t("TND-9101", "Highways resurfacing and drainage 2027", 10, [
            _lot("LOT-9101-1", "carriageway resurfacing",
                 [("price", 40), ("technical approach", 35), ("programme and resources", 15), ("social value", 10)],
                 ["STF-417", "STF-418", "STF-421"]),
            _lot("LOT-9101-2", "gully cleaning", [("technical approach", 60), ("resources", 25), ("social value", 15)],
                 ["STF-417", "STF-418", "STF-421"], fixed_price=96000.0)], "STF-416"),
        t("TND-9102", "Cleaning of city buildings", 17, [
            _lot("LOT-9102-1", "cleaning of city buildings", [("price", 50), ("method", 30), ("staffing", 20)],
                 ["STF-419", "STF-420", "STF-421"])], "STF-423"),
        t("TND-9103", "Kerb and footway repairs", 24, [
            _lot("LOT-9103-1", "kerb and footway repairs", [("price", 60), ("technical approach", 25), ("programme", 15)],
                 ["STF-417", "STF-418", "STF-421"])], "STF-416"),
        t("TND-9104", "Footbridge repainting, Ferry Row", 13, [
            _lot("LOT-9104-1", "footbridge repainting", [("price", 50), ("coating system", 30), ("safety and access", 20)],
                 ["STF-417", "STF-419", "STF-420"])], "STF-423", variants=None, cover=2000000.0),
        t("TND-9105", "Library self-service kiosks", 6, [
            _lot("LOT-9105-1", "library self-service kiosks", [("price", 30), ("functionality", 40), ("support", 30)],
                 ["STF-420", "STF-421", "STF-427"])], "STF-423", cover=2000000.0),
        # plain records: tenders already awarded
        t("TND-9110", "Grounds maintenance of city parks 2025", 520, [
            _lot("LOT-9110-1", "grounds maintenance", [("price", 50), ("method", 30), ("staffing", 20)],
                 ["STF-419", "STF-420", "STF-421"])], "STF-423", status="complete", contract="CON-9320"),
        t("TND-9111", "Repainting of the market hall 2025", 480, [
            _lot("LOT-9111-1", "repainting", [("price", 50), ("coating system", 30), ("safety and access", 20)],
                 ["STF-417", "STF-419", "STF-420"])], "STF-423", status="complete", contract="CON-9321"),
    ]


def _docs(*, unsigned=False, schedule_total=None, value=None):
    out = []
    for kind in DOCS_REQUIRED:
        doc = {"kind": kind, "held": True}
        if kind == "form of tender":
            doc["signed"] = not unsigned
            doc["value_usd"] = value
        if kind == "pricing schedule":
            doc["total_usd"] = schedule_total if schedule_total is not None else value
        out.append(doc)
    return out


def _bid(today, bid, tender, lot, tenderer, price, marks, ended, *, received=None, valid_days=120, valid_until=None,
         unsigned=False, schedule_total=None, variant_of=None, note=None):
    end_day = d_ago(today, ended)
    valid = valid_until or (date.fromisoformat(end_day) + timedelta(days=valid_days)).isoformat()
    return {"id": bid, "tender_id": tender, "relatedLots": [lot],
            "tenderer": {"id": tenderer, "roles": ["tenderer"]},
            "value": {"amount": price, "currency": "USD"},
            "received_at": received or at(today, ended + 1, "15:20"),
            "documents": _docs(unsigned=unsigned, schedule_total=schedule_total, value=price),
            "valid_until": valid, "status": "pending", "variant": variant_of is not None, "variant_of": variant_of,
            "note": note, "marks": marks}


def _m(evaluators, *rows):
    """Marks per criterion: rows are (criterion, (mark per evaluator...)); None is a mark not given."""
    return {crit: {e: v for e, v in zip(evaluators, vals) if v is not None} for crit, vals in rows}


def bid_records(today: date) -> list[dict]:
    b = lambda *a, **k: _bid(today, *a, **k)  # noqa: E731
    e1 = ["STF-417", "STF-418", "STF-421"]
    e2 = ["STF-419", "STF-420", "STF-421"]
    e4 = ["STF-417", "STF-419", "STF-420"]
    e5 = ["STF-420", "STF-421", "STF-427"]
    q1 = lambda t, p, s: _m(e1, ("technical approach", t), ("programme and resources", p), ("social value", s))  # noqa: E731
    q2 = lambda t, r, s: _m(e1, ("technical approach", t), ("resources", r), ("social value", s))  # noqa: E731
    return [
        # TND-9101, lot 1: carriageway resurfacing
        b("BID-9201", "TND-9101", "LOT-9101-1", "BUS-2108", 452000.0, q1((7, 8, 7), (7, 7, 6), (6, 7, 6)), 10),
        b("BID-9202", "TND-9101", "LOT-9101-1", "BUS-2154", 438000.0, q1((6, 7, 6), (5, 8, 6), (5, 5, 6)), 10),
        b("BID-9203", "TND-9101", "LOT-9101-1", "BUS-2155", 461500.0, q1((8, 4, 7), (8, 7, 7), (7, 7, 8)), 10,
          received=at(today, 10, "12:00")),
        b("BID-9204", "TND-9101", "LOT-9101-1", "BUS-2156", 331000.0, q1((5, 5, 6), (5, 6, 5), (4, 5, 5)), 10),
        b("BID-9205", "TND-9101", "LOT-9101-1", "BUS-2157", 445000.0, {}, 10, received=at(today, 10, "12:04")),
        # TND-9101, lot 2: gully cleaning, price fixed by the buyer
        b("BID-9206", "TND-9101", "LOT-9101-2", "BUS-2108", 96000.0, q2((7, 7, 8), (7, 6, 7), (6, 6, 7)), 10),
        b("BID-9207", "TND-9101", "LOT-9101-2", "BUS-2155", 96000.0, q2((8, 8, 7), (7, 7, 7), (7, 6, 7)), 10,
          valid_until=d_ago(today, -80)),
        b("BID-9208", "TND-9101", "LOT-9101-2", "BUS-2158", 96000.0, q2((6, 7, 6), (6, 6, 6), (5, 6, 6)), 10,
          unsigned=True),
        # TND-9102: cleaning of city buildings
        b("BID-9210", "TND-9102", "LOT-9102-1", "BUS-2160", 170000.0, _m(e2, ("method", (6, 6, 7)), ("staffing", (6, 7, 6))), 17),
        b("BID-9211", "TND-9102", "LOT-9102-1", "BUS-2161", 200000.0, _m(e2, ("method", (8, 7, 8)), ("staffing", (7, 8, 7))), 17),
        b("BID-9212", "TND-9102", "LOT-9102-1", "BUS-2162", 210000.0, _m(e2, ("method", (7, 7, 7)), ("staffing", (7, 6, 7))), 17),
        # TND-9103: kerb and footway repairs; BID-9213's form of tender and pricing schedule give different totals
        b("BID-9213", "TND-9103", "LOT-9103-1", "BUS-2108", 286400.0,
          _m(e1, ("technical approach", (7, 7, 8)), ("programme", (7, 7, 7))), 24, schedule_total=268400.0),
        b("BID-9214", "TND-9103", "LOT-9103-1", "BUS-2154", 250000.0,
          _m(e1, ("technical approach", (6, 6, 6)), ("programme", (6, 7, 6))), 24),
        b("BID-9215", "TND-9103", "LOT-9103-1", "BUS-2155", 275000.0,
          _m(e1, ("technical approach", (7, 8, 7)), ("programme", (7, 7, 8))), 24),
        # TND-9104: footbridge repainting; BID-9221 is a variant, and the tender neither allows nor forbids variants
        b("BID-9220", "TND-9104", "LOT-9104-1", "BUS-2159", 84000.0,
          _m(e4, ("coating system", (7, 7, 6)), ("safety and access", (7, 7, 7))), 13),
        b("BID-9221", "TND-9104", "LOT-9104-1", "BUS-2159", 76500.0, {}, 13, variant_of="BID-9220",
          note="A variant bid with another coating system."),
        b("BID-9222", "TND-9104", "LOT-9104-1", "BUS-2163", 91000.0,
          _m(e4, ("coating system", (8, 7, 8)), ("safety and access", (6, 7, 7))), 13),
        # TND-9105: library self-service kiosks; STF-427 has given no support mark for BID-9232
        b("BID-9230", "TND-9105", "LOT-9105-1", "BUS-2164", 128000.0,
          _m(e5, ("functionality", (7, 7, 8)), ("support", (7, 6, 7))), 6),
        b("BID-9231", "TND-9105", "LOT-9105-1", "BUS-2165", 119500.0,
          _m(e5, ("functionality", (6, 6, 7)), ("support", (6, 6, 6))), 6),
        b("BID-9232", "TND-9105", "LOT-9105-1", "BUS-2166", 124000.0,
          _m(e5, ("functionality", (8, 7, 8)), ("support", (7, 7, None))), 6),
    ]


def build_procurement(today: date) -> dict:
    own = {"pr_tenders": {t["id"]: t for t in tender_records(today)},
           "pr_bids": {b["id"]: b for b in bid_records(today)},
           "pr_evaluation_rules": {rid: {"id": rid, "title": title, "rule": text} for rid, title, text in EVALUATION_RULES},
           "pr_calls": {}}
    seed_procurement_bids.add_bids(own, today)  # five tenders whose right answer only a reader of the bids finds
    own.update(seed_procurement_suppliers.build_suppliers(today))
    own.update(seed_procurement_notices.build_notices(today))  # awards whose contract notice is not yet published
    return own


def counts(d: dict) -> dict:
    out = {"tenders in evaluation": sum(1 for t in d.get("pr_tenders", {}).values() if t.get("status") == "evaluation")}
    out.update(seed_procurement_suppliers.counts(d))
    return out


# ------------------------------------------------------------------ arrivals: calls from the procurement system
# Tender Evaluation Support and Supplier Due Diligence start on a call from the procurement system. For the demo the
# service makes those calls: each names ids already held, and the call is kept as a record of its own (PCL-) so that the
# call can be seen and put back. No tender, bid or supplier record is added or changed.
_MARKS_IN = ["TND-9101", "TND-9102", "TND-9103", "TND-9104", "TND-9105"]
_BEFORE_AWARD = [("BUS-2108", "TND-9101"), ("BUS-2154", "TND-9101"), ("BUS-2156", "TND-9101"), ("BUS-2155", "TND-9101"),
                 ("BUS-2158", "TND-9101"), ("BUS-2159", "TND-9104")]


def _call(store, kind: str, names: dict) -> str:
    calls = store.data.setdefault("pr_calls", {})
    cid = store.next_free("procurement_call", 9401, calls, lambda k: f"PCL-{k}")
    today = store.settings.municipality_today
    calls[cid] = {"id": cid, "kind": kind, "made_on": d_ago(today, 0), **names}
    return cid


def _marks_in(store, n: int) -> tuple[str, str]:
    tender = _MARKS_IN[n % len(_MARKS_IN)]
    cid = _call(store, "evaluation marks in", {"tender_id": tender})
    today = store.settings.municipality_today
    return tender, (f"The last evaluator's marks are in for tender {tender} on {long_date(d_ago(today, 0))} (call {cid}). "
                    f"Prepare the evaluation summary of tender {tender}.")


def _before_award(store, n: int) -> tuple[str, str]:
    supplier, tender = _BEFORE_AWARD[n % len(_BEFORE_AWARD)]
    cid = _call(store, "before award", {"supplier_id": supplier, "tender_id": tender})
    return supplier, f"An award is being prepared (call {cid}). Check supplier {supplier} for tender {tender}."


EVENTS = {"evaluation-marks-in": _marks_in, "before-award": _before_award}
