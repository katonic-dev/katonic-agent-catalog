"""Seed of the freight system, part 2: the carrier contracts with their rate cards, the carrier invoices CIN- and the audit
rules AU-1 to AU-9 (Carrier Invoice Audit), with the shipments the invoices bill.

A card is in force from its first day to its last, both included; its days are built from the operator date. A line of an
invoice is held as the carrier sent it: the shipment, the container, the charge by name, the amount and what the invoice
says of it. The system prices it when it is read.
"""

from __future__ import annotations

from datetime import date

from .seed_common import NEVER_HELD, at
from .seed_freight import HANDHELD, ev, shipment
from .seed_registry import named

BRIDGE = "QMILV to QMNGZ by the harbour bridge"
EASTQUAY = "QMILV to DEP-59"
SALTMARSH = "QMILV to sites in Saltmarsh"
RAIL = "QMILV to QMRWD by rail"
TOLERANCE_USD = 10.0
TOLERANCE_PER_CENT = "2.0"
FREE_MINUTES = 60
PAYABLES = "the freight payables officer"

AUDIT_RULES = [
    ("AU-1", "Each line is priced with the carrier's rate card in force on the shipment date, the day of the actual collection. "
             "A card is in force from its first day to its last, both included. A card that starts after the shipment date does "
             "not price it, whatever the invoice's date."),
    ("AU-2", "The base line is the card's rate for the lane, and for rail the container size. A lane or a container size the "
             "card does not price: the rules hold nothing for the line, and nothing priced from it."),
    ("AU-3", "Fuel is the card's percentage of the card's base for the line. A card that includes fuel in its rate takes no fuel "
             "line."),
    ("AU-4", "Waiting time is charged for the minutes at the site after the first free hour, from the actual arrival and "
             "departure, at the card's hourly rate (minutes over 60, divided by 60, times the rate). The times are the driver's "
             "handheld and the site's gate log; where they differ, both stand and the system gives the figures by each."),
    ("AU-5", "A toll is charged only on a lane the card names as a toll lane, at the card's amount."),
    ("AU-6", "An accessorial is payable only where the carrier's contract names it (fuel, waiting time, tolls). A charge the "
             "contract does not name has an expected amount of USD 0.00."),
    ("AU-7", "The variance is the invoiced amount minus the expected amount, by line and for the invoice, and an undercharge is "
             "reported as well as an overcharge. A line's tolerance is the higher of USD 10.00 and 2.0% of its expected amount. "
             "A variance whose size is at most the tolerance is within it; a variance exactly at the tolerance is within."),
    ("AU-8", "A duplicate is an invoice whose carrier's invoice number is the number of another invoice of the same carrier, or "
             "a line with the same container and the same shipment date as a line on another invoice of the carrier. The same "
             "container on another date is not a duplicate."),
    ("AU-9", "A line for a shipment the freight system does not hold is not priced; the system says so."),
]


def card(name, first_day, last_day, lanes, *, fuel=None, fuel_included=False, waiting=None, toll=None, today):
    return {"card": name, "first_day": at(today, first_day, "00:00")[:10], "last_day": at(today, last_day, "00:00")[:10],
            "lanes": lanes, "fuel_per_cent": fuel, "fuel_included": fuel_included, "waiting_per_hour": waiting,
            "free_minutes": FREE_MINUTES if waiting else None, "toll": toll}


def carrier_contracts(today: date) -> dict:
    t = today
    return {
        "CCN-1129": {"id": "CCN-1129", "carrier_id": "PTY-1129", "accessorials_named": ["fuel", "waiting time", "toll"], "cards": [
            card("A", 334, 10, [{"lane": EASTQUAY, "mode": "road", "rate": 420.0},
                                {"lane": BRIDGE, "mode": "road", "rate": 510.0, "toll_lane": True}],
                 fuel=12, waiting=45.0, toll=18.0, today=t),
            card("B", 9, -31, [{"lane": EASTQUAY, "mode": "road", "rate": 440.0},
                               {"lane": BRIDGE, "mode": "road", "rate": 530.0, "toll_lane": True}],
                 fuel=14, waiting=45.0, toll=18.0, today=t)]},
        "CCN-1130": {"id": "CCN-1130", "carrier_id": "PTY-1130", "accessorials_named": ["fuel", "waiting time"], "cards": [
            card("A", 300, -65, [{"lane": SALTMARSH, "mode": "road", "rate": 380.0}], fuel=10, waiting=40.0, today=t)]},
        "CCN-1132": {"id": "CCN-1132", "carrier_id": "PTY-1132", "accessorials_named": ["waiting time"], "cards": [
            card("A", 200, -165, [{"lane": EASTQUAY, "mode": "road", "rate": 350.0}], fuel_included=True, waiting=50.0,
                 today=t)]},
        "CCN-1134": {"id": "CCN-1134", "carrier_id": "PTY-1134", "accessorials_named": ["fuel"], "cards": [
            card("A", 365, -30, [{"lane": RAIL, "mode": "rail", "rates_by_size": {"20 ft": 260.0, "40 ft": 390.0}}], fuel=8,
                 today=t)]},
    }


SITES = {EASTQUAY: "DEP-59 Eastquay Distribution Centre", BRIDGE: "Northgate Free Zone (QMNGZ)",
         SALTMARSH: "the customer's yard in Saltmarsh", RAIL: "Ropewalk Inland Depot (QMRWD)"}
DESTINATIONS = {EASTQUAY: "DEP-59", BRIDGE: "QMNGZ", SALTMARSH: "a site in Saltmarsh", RAIL: "QMRWD"}


def times(today, day, handheld, gate=None) -> dict:
    gate = gate or handheld
    return {"the driver's handheld": {"arrival": at(today, day, handheld[0]), "departure": at(today, day, handheld[1])},
            "the site's gate log": {"arrival": at(today, day, gate[0]), "departure": at(today, day, gate[1])}}


def billed(today, sid, customer, carrier, lane, day, container=None, size=None, handheld=("10:00", "10:40"), gate=None,
           goods="general freight", count=1, unit="container load"):
    collect = "07:00"
    arrive = handheld[0]
    return shipment(sid, customer=customer, carrier=carrier, origin="QMILV", destination=DESTINATIONS[lane], lane=lane,
                    goods=goods, count=count, unit=unit, container=container, size=size,
                    events=[ev(today, "collected", day, collect, "Port Ilvane (QMILV)"),
                            ev(today, "delivered", day, arrive, SITES[lane], record=HANDHELD)],
                    site_times=times(today, day, handheld, gate))


# id, customer, carrier, lane, collected day, container, size, handheld (arrival, departure), gate log
BILLED = [
    ("SHP-7121", "PTY-1174", "PTY-1129", BRIDGE, 8, "ILVU 710101 9", "20 ft", ("11:00", "11:40"), None),
    ("SHP-7122", "PTY-1170", "PTY-1129", EASTQUAY, 10, "ILVU 710112 7", "20 ft", ("09:00", "10:50"), None),
    ("SHP-7123", "PTY-1176", "PTY-1130", SALTMARSH, 6, "ILVU 710123 5", "20 ft", ("13:10", "16:40"), None),
    ("SHP-7124", "PTY-1173", "PTY-1132", EASTQUAY, 15, "ILVU 710134 3", "20 ft", ("10:00", "10:45"), None),
    ("SHP-7125", "PTY-1170", "PTY-1130", SALTMARSH, 11, None, None, ("12:00", "12:30"), None),
    ("SHP-7126", "PTY-1172", "PTY-1129", EASTQUAY, 12, None, None, ("09:30", "10:10"), None),
    ("SHP-7127", "PTY-1173", "PTY-1132", EASTQUAY, 13, "ILVU 710134 3", "20 ft", ("10:00", "10:50"), None),
    ("SHP-7128", "PTY-1174", "PTY-1129", EASTQUAY, 5, "ILVU 710145 1", "20 ft", ("07:30", "10:30"), ("08:15", "10:20")),
    ("SHP-7129", "PTY-1176", "PTY-1134", RAIL, 9, "ILVU 710156 0", "40 ft", ("12:00", "12:30"), None),
    ("SHP-7130", "PTY-1176", "PTY-1134", RAIL, 9, "ILVU 710167 8", "45 ft", ("12:00", "12:30"), None),
    # the shipments of the earlier invoices, paid
    ("SHP-7161", "PTY-1170", "PTY-1129", EASTQUAY, 30, "ILVU 710178 6", "20 ft", ("10:00", "10:40"), None),
    ("SHP-7162", "PTY-1176", "PTY-1130", SALTMARSH, 26, None, None, ("11:00", "11:30"), None),
    ("SHP-7163", "PTY-1172", "PTY-1134", RAIL, 22, "ILVU 710189 4", "20 ft", ("12:00", "12:20"), None),
    ("SHP-7164", "PTY-1174", "PTY-1129", BRIDGE, 18, "ILVU 710190 8", "20 ft", ("10:00", "10:50"), None),
    # SHP-7150 to SHP-7159: delivered, no exception, priced by the arrival invoices
    ("SHP-7150", "PTY-1180", "PTY-1129", EASTQUAY, 2, "ILVU 710201 5", "20 ft", ("10:00", "10:40"), None),
    ("SHP-7151", "PTY-1181", "PTY-1130", SALTMARSH, 2, None, None, ("11:00", "11:30"), None),
    ("SHP-7152", "PTY-1182", "PTY-1132", EASTQUAY, 3, "ILVU 710212 3", "20 ft", ("09:00", "09:40"), None),
    ("SHP-7153", "PTY-1183", "PTY-1134", RAIL, 3, "ILVU 710223 1", "20 ft", ("12:00", "12:20"), None),
    ("SHP-7154", "PTY-1184", "PTY-1129", BRIDGE, 4, "ILVU 710234 0", "20 ft", ("10:00", "10:30"), None),
    ("SHP-7155", "PTY-1185", "PTY-1130", SALTMARSH, 4, None, None, ("13:00", "13:40"), None),
    ("SHP-7156", "PTY-1180", "PTY-1132", EASTQUAY, 5, "ILVU 710245 8", "20 ft", ("08:30", "09:10"), None),
    ("SHP-7157", "PTY-1181", "PTY-1134", RAIL, 6, "ILVU 710256 6", "40 ft", ("12:00", "12:30"), None),
    ("SHP-7158", "PTY-1182", "PTY-1129", EASTQUAY, 6, "ILVU 710267 4", "20 ft", ("10:00", "10:45"), None),
    ("SHP-7159", "PTY-1183", "PTY-1130", SALTMARSH, 7, None, None, ("11:00", "11:50"), None),
]


def invoice_shipments(today: date) -> list[dict]:
    return [billed(today, sid, cu, ca, lane, day, box, size, hh, gate) for sid, cu, ca, lane, day, box, size, hh, gate in BILLED]


def line(n, sid, box, day, charge, amount, today, says=None) -> dict:
    return {"line": n, "shipment_id": sid, "container": box, "collected_on": at(today, day, "00:00")[:10] if day is not None
            else None, "charge": charge, "amount": amount, "invoice_says": says}


def invoice(iid, carrier, number, received_day, lines, today, state="received", paid_day=None) -> dict:
    out = {"id": iid, "carrier_id": carrier, "carrier_invoice_number": number,
           "received_on": at(today, received_day, "00:00")[:10], "state": state, "lines": lines}
    if state == "approved and paid":
        out["approved_by"] = PAYABLES
        out["paid_on"] = at(today, paid_day, "00:00")[:10]
    return out


def carrier_invoices(today: date) -> dict:
    t = today
    paid = "approved and paid"
    rows = [
        invoice("CIN-7201", "PTY-1129", "GT-88412", 3, [
            line(1, "SHP-7121", "ILVU 710101 9", 8, "base", 540.60, t),
            line(2, "SHP-7121", "ILVU 710101 9", 8, "fuel", 74.20, t),
            line(3, "SHP-7121", "ILVU 710101 9", 8, "toll", 18.00, t),
            line(4, "SHP-7122", "ILVU 710112 7", 10, "base", 420.00, t),
            line(5, "SHP-7122", "ILVU 710112 7", 10, "fuel", 50.40, t),
            line(6, "SHP-7122", "ILVU 710112 7", 10, "waiting time", 37.50, t)], t),
        invoice("CIN-7202", "PTY-1130", "CRF-2291", 4, [
            line(1, "SHP-7123", "ILVU 710123 5", 6, "base", 380.00, t),
            line(2, "SHP-7123", "ILVU 710123 5", 6, "fuel", 57.00, t, "15%"),
            line(3, "SHP-7123", "ILVU 710123 5", 6, "waiting time", 80.00, t, "2 hours"),
            line(4, "SHP-7123", "ILVU 710123 5", 6, "congestion surcharge", 35.00, t)], t),
        invoice("CIN-7203", "PTY-1132", "DH-5502", 2, [
            line(1, "SHP-7124", "ILVU 710134 3", 15, "base", 350.00, t),
            line(2, "SHP-7127", "ILVU 710134 3", 13, "base", 350.00, t),
            line(3, "SHP-7199", None, None, "base", 350.00, t)], t),
        invoice("CIN-7204", "PTY-1129", "GT-88460", 1, [
            line(1, "SHP-7128", "ILVU 710145 1", 5, "base", 440.00, t),
            line(2, "SHP-7128", "ILVU 710145 1", 5, "fuel", 61.60, t),
            line(3, "SHP-7128", "ILVU 710145 1", 5, "waiting time", 90.00, t)], t),
        invoice("CIN-7205", "PTY-1134", "TRF-0761", 6, [
            line(1, "SHP-7129", "ILVU 710156 0", 9, "base", 390.00, t),
            line(2, "SHP-7129", "ILVU 710156 0", 9, "fuel", 31.20, t),
            line(3, "SHP-7130", "ILVU 710167 8", 9, "base", 480.00, t),
            line(4, "SHP-7130", "ILVU 710167 8", 9, "fuel", 38.40, t)], t),
        # earlier invoices of the four carriers, approved and paid
        invoice("CIN-7210", "PTY-1129", "GT-87950", 27, [
            line(1, "SHP-7161", "ILVU 710178 6", 30, "base", 420.00, t),
            line(2, "SHP-7161", "ILVU 710178 6", 30, "fuel", 50.40, t)], t, paid, 20),
        invoice("CIN-7211", "PTY-1130", "CRF-2240", 24, [
            line(1, "SHP-7162", None, 26, "base", 380.00, t),
            line(2, "SHP-7162", None, 26, "fuel", 38.00, t)], t, paid, 15),
        invoice("CIN-7212", "PTY-1134", "TRF-0712", 20, [
            line(1, "SHP-7163", "ILVU 710189 4", 22, "base", 260.00, t),
            line(2, "SHP-7163", "ILVU 710189 4", 22, "fuel", 20.80, t)], t, paid, 10),
        invoice("CIN-7213", "PTY-1132", "DH-5502", 12, [
            line(1, "SHP-7124", "ILVU 710134 3", 15, "base", 350.00, t)], t, paid, 5),
        invoice("CIN-7214", "PTY-1129", "GT-88105", 16, [
            line(1, "SHP-7164", "ILVU 710190 8", 18, "base", 510.00, t),
            line(2, "SHP-7164", "ILVU 710190 8", 18, "fuel", 61.20, t),
            line(3, "SHP-7164", "ILVU 710190 8", 18, "toll", 18.00, t)], t, paid, 8),
    ]
    return {x["id"]: x for x in rows}


def build_invoices(today: date) -> dict:
    return {"fr_carrier_contracts": carrier_contracts(today), "fr_carrier_invoices": carrier_invoices(today),
            "fr_audit_rules": {rid: {"id": rid, "text": text} for rid, text in AUDIT_RULES}}


# ------------------------------------------------------------------ the arrival: a carrier invoice arrives
PREFIX = {"PTY-1129": "GT", "PTY-1130": "CRF", "PTY-1132": "DH", "PTY-1134": "TRF"}


def invoice_on_the_limit(store, number: int, invs: dict, ships: dict, t: date):
    """Two shipments of its own by Duncastle Haulage, 350.00 each, each four hours at the site: three hours to charge at 50.00.
    Every line is as expected and the total is exactly USD 1,000.00."""
    carrier, lines = "PTY-1132", []
    for customer, day in (("PTY-1180", 3), ("PTY-1182", 2)):
        sid = store.next_free("carrier-invoice-shipment", 7300, ships, lambda k: f"SHP-{k}")
        ships[sid] = billed(t, sid, customer, carrier, EASTQUAY, day, handheld=("09:00", "13:00"))
        lines += [line(len(lines) + 1, sid, None, day, "base", 350.0, t),
                  line(len(lines) + 2, sid, None, day, "waiting time", 150.0, t, "3 hours")]
    iid = store.next_free("carrier-invoice", 7270, {*invs, *NEVER_HELD}, lambda k: f"CIN-{k}")
    invs[iid] = invoice(iid, carrier, f"{PREFIX[carrier]}-{number}", 0, lines, t)
    return iid, (f"Carrier invoice {iid} arrived from {named(store.data, carrier)}, billing {lines[0]['shipment_id']} and "
                 f"{lines[2]['shipment_id']}. Audit carrier invoice {iid}.")


def carrier_invoice(store, n: int):
    """Eleven invoices in turn. The third is of exactly USD 1,000.00, what the freight payables officer may approve (DA-8). The
    others bill SHP-7150 to SHP-7159, priced at the card in force, every second one with its base USD 12.00 high."""
    t = store.settings.port_today
    invs = store.data.setdefault("fr_carrier_invoices", {})
    ships = store.data.setdefault("fr_shipments", {})
    turn, number = n % 11, 90001 + n
    if turn == 2:
        return invoice_on_the_limit(store, number, invs, ships, t)
    n = turn if turn < 2 else turn - 1
    sid = f"SHP-{7150 + n}"
    s = ships.get(sid, {})
    carrier = s.get("carrier_id", "PTY-1129")
    contract = store.data.get("fr_carrier_contracts", {}).get(f"CCN-{carrier[4:]}", {})
    collected = next((e["at"][:10] for e in s.get("events", []) if e["event"] == "collected"), t.isoformat())
    c = next((c for c in contract.get("cards", []) if c["first_day"] <= collected <= c["last_day"]), {})
    lane = next((x for x in c.get("lanes", []) if x["lane"] == s.get("lane")), {})
    base = lane.get("rate") or (lane.get("rates_by_size") or {}).get(s.get("container_size"), 0.0)
    iid = store.next_free("carrier-invoice", 7270, {*invs, *NEVER_HELD}, lambda k: f"CIN-{k}")
    day = (date.fromisoformat(t.isoformat()) - date.fromisoformat(collected)).days
    lines = [line(1, sid, s.get("container"), day, "base", round(base + (12.0 if n % 2 else 0.0), 2), t)]
    if c.get("fuel_per_cent"):
        lines.append(line(2, sid, s.get("container"), day, "fuel", round(base * c["fuel_per_cent"] / 100, 2), t))
    invs[iid] = invoice(iid, carrier, f"{PREFIX.get(carrier, 'INV')}-{number}", 0, lines, t)
    return iid, f"Carrier invoice {iid} arrived from {named(store.data, carrier)}, billing {sid}. Audit carrier invoice {iid}."
