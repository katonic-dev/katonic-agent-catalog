"""Seed of the freight system: shipments with their events and exceptions, the exception rules EX-1 to EX-9, the customer
contracts (Shipment Exception Triage), and, from its parts, the carrier contracts and invoices (seed_freight_invoices), the
proofs of delivery and their disputes (seed_freight_pod) and the driver duty records, logs, documents, inspections and
defects (seed_freight_fleet).

Every time is built from the operator date with at(today, n, "HH:MM"), n days before it (a negative n is ahead). Each event
of a shipment carries its classifier, actual or estimated, and the record that gives it. Nothing here works a figure out:
the system does that when it is read.
"""

from __future__ import annotations

import json
from datetime import date

from .seed_common import NEVER_HELD, at, clock, long_date
from .seed_registry import OWN_FLEET

SERVICE_HOURS = {"express": 24, "standard": 48, "economy": 72}
APPOINTMENTS = "delivery appointments"
CLAIM_THRESHOLD_HOURS = 24
MEDICINES_OFFICE = "the Meridia Medicines Office"

EXCEPTION_RULES = [
    ("EX-1", "Each exception has one kind: late, damaged, held or short, and names the record that evidences it. Late: an actual "
             "event after the promised time. Damaged: a damage report, with or without photos. Held: a hold event. Short: a "
             "count at delivery below the transport document's count; the system gives the difference."),
    ("EX-2", "The promised time is the actual collection time plus the service level's hours (express 24, standard 48, economy "
             "72). Where the customer's contract gives delivery appointments, the appointment on the shipment is the promised "
             "time instead."),
    ("EX-3", "Lateness is worked out from actual events only. A delivered shipment is late by the hours from the promised time "
             "to the actual delivery; a delivery at the promised time or before it is on time. A shipment not delivered is late "
             "when the promised time is before the time the exception was raised, by the hours from the promised time to that "
             "time, marked still open, at least. An estimated time never makes a shipment late and never counts an hour."),
    ("EX-4", "Who holds the shipment is read from the last actual event: customs (a customs hold not lifted), the terminal (a "
             "terminal hold not lifted), the carrier (in transit, or a carrier hold not lifted), the customer (delivered, or a "
             "delivery the customer refused). The rule names these four and no other holder."),
    ("EX-5", "The customer's contract gives the delivery promise and the claim threshold. A delivered shipment late by the "
             "threshold or more meets the claim threshold; one late by less does not."),
    ("EX-6", "A shipment whose dangerous goods entry, or the terminal's declaration for its container, gives a class of the class "
             "table takes a row of its own, with the class, the container and the declaration as held, marked safety point. A "
             "dangerous goods shipment that is damaged or held goes to the operations controller first, whatever else applies."),
    ("EX-7", "The earlier exceptions on the lane (the same origin and destination) are those raised on or after the date 30 days "
             "before this exception's raise date and before it. Three or more are named a repeat on the lane. The count never "
             "changes the route."),
    ("EX-8", "One route, the first of these that applies: a dangerous goods shipment damaged or held, a hold by customs, the "
             "terminal or the carrier not lifted, or a shipment late and still open: for the operations controller. A damage or "
             "a shortage with its evidence, or a delivered shipment that meets the claim threshold: for the claims team. "
             "Otherwise (not late, or late under the threshold, with nothing held): for the customer service team."),
    ("EX-9", "Where two records give different times for the same event (the carrier's event feed and the driver's handheld), "
             "each stands after its record, the system gives the hours and the route by each, and neither is chosen."),
]

# customer, service level, authorised receivers (None: none held), the site in words
CUSTOMER_CONTRACTS = [
    ("PTY-1170", "standard", ["Agnes Holt", "Pim Darrow"], "the customer's warehouse in Furnace Row"),
    ("PTY-1171", "economy", ["Bram Elsey", "Wren Tolley"], "the customer's distribution yard at DEP-59"),
    ("PTY-1172", "standard", ["Cato Brisk", "Della Furze"], "the customer's plant on Marsh Road"),
    ("PTY-1173", "standard", ["Edda Lorne", "Fitz Carrow"], "the customer's warehouse in Kiln Quarter"),
    ("PTY-1174", "standard", ["Ines Varga", "Tobin Hale"], "the customer's store room on Ropewalk Lane"),
    ("PTY-1175", "express", ["Gil Annory", "Hana Pell"], "the customer's warehouse in Northgate"),
    ("PTY-1176", "standard", ["Rhys Talbot", "Mina Corran", "Ezra Pike"], "the customer's yard on Kiln Road"),
    ("PTY-1177", APPOINTMENTS, ["Odile Brann", "Sami Rook"], "the customer's bakery on Mill Street"),
    ("PTY-1178", APPOINTMENTS, ["Jonas Wilde", "Clara Fenn"], "the customer's shop on Tinker Row"),
    ("PTY-1179", "standard", None, "the customer's kitchen on Chapel Walk"),
    ("PTY-1180", "standard", ["Juno Patch", "Kel Amory"], "the customer's warehouse on Dock Street"),
    ("PTY-1181", APPOINTMENTS, ["Lise Morrow", "Abel Quint"], "the customer's showroom in Saltmarsh"),
    ("PTY-1182", "express", ["Nell Brack", "Otto Fern"], "the customer's store on Quill Lane"),
    ("PTY-1183", "standard", ["Pia Sorrel", "Ruben Kay"], "the customer's workshop on Spoke Lane"),
    ("PTY-1184", "economy", ["Sela Marsh", "Theo Brind"], "the customer's warehouse in Kiln Quarter"),
    ("PTY-1185", "standard", ["Una Hollis", "Vik Rowe"], "the customer's store on Harbour Road"),
]

FEED, HANDHELD, HOLD_MSG, GATE = ("the carrier's event feed", "the driver's handheld", "a hold message",
                                  "the terminal's gate transaction record")


def contract_id(party_id: str) -> str:
    return f"CTR-{party_id[4:]}"


def customer_contracts(today: date) -> dict:
    out = {}
    for party, level, receivers, site in CUSTOMER_CONTRACTS:
        out[contract_id(party)] = {
            "id": contract_id(party), "customer_id": party, "service_level": level,
            "service_level_hours": SERVICE_HOURS.get(level), "claim_threshold_hours": CLAIM_THRESHOLD_HOURS,
            "claim_threshold": f"late by {CLAIM_THRESHOLD_HOURS} hours or more",
            "authorised_receivers": receivers,
            "site": {"words": site, "geofence": "a boundary 150 m around the site's goods-in gate"},
            "in_force_from": at(today, 400, "00:00")[:10],
        }
    return out


def ev(today, event, day, hm, place, classifier="actual", record=FEED, **extra) -> dict:
    return {"event": event, "at": at(today, day, hm), "place": place, "classifier": classifier, "record": record, **extra}


def shipment(sid, *, customer, carrier, origin, destination, goods, count, unit, events, lane=None, driver=None,
             vehicle=None, container=None, size=None, appointment=None, dg=None, exception=None, site_times=None,
             tracker=None, proof=None) -> dict:
    return {"id": sid, "customer_id": customer, "carrier_id": carrier, "driver_id": driver, "vehicle_id": vehicle,
            "origin": origin, "destination": destination, "lane": lane or f"{origin} to {destination}",
            "goods": {"description": goods, "count": count, "unit": unit}, "container": container,
            "container_size": size, "delivery_appointment": appointment, "dangerous_goods": dg, "events": events,
            "site_times": site_times, "tracker_geofence": tracker, "proof_of_delivery": proof, "exception": exception}


def exception(today, kind, day, hm, by, evidence: dict, state="open", closed_day=None) -> dict:
    out = {"kind": kind, "raised_at": at(today, day, hm), "raised_by": by, "evidence": evidence, "state": state}
    if state == "closed":
        out["closed_by"] = "the operations controller"
        out["closed_on"] = at(today, closed_day, "16:00")[:10]
    return out


# ------------------------------------------------------------------ Shipment Exception Triage
def triage_shipments(today: date) -> list[dict]:
    t = today
    furnace, kiln = "the customer's warehouse in Furnace Row", "the customer's warehouse in Kiln Quarter"
    northgate, marsh = "the customer's warehouse in Northgate", "the customer's plant on Marsh Road"
    est = at(t, -1, "19:30")
    out = [
        shipment("SHP-7101", customer="PTY-1170", carrier="PTY-1130", origin="QMILV", destination=furnace, goods="homeware",
                 count=18, unit="pallets", events=[
                     ev(t, "collected", 1, "14:00", "Port Ilvane (QMILV)"),
                     ev(t, "arrived at a depot", 0, "02:10", "DEP-58 Saltmarsh Cross-dock"),
                     ev(t, "estimated delivery", -1, "19:30", furnace, classifier="estimated")],
                 exception=exception(t, "late", 0, "08:10", "the carrier", {
                     "record": FEED, "text": f"estimated delivery revised to {long_date(est)} {clock(est)}"})),
        shipment("SHP-7102", customer="PTY-1172", carrier="PTY-1129", origin="QMILV", destination=marsh,
                 goods="industrial descaling acid", count=6, unit="drums", driver="DRV-615", vehicle="VEH-717",
                 container="ILVU 400377 0", size="20 ft", events=[
                     ev(t, "collected", 1, "10:05", "Port Ilvane (QMILV), the terminal's gate out", record=GATE),
                     ev(t, "arrived at a depot", 1, "13:30", "DEP-58 Saltmarsh Cross-dock"),
                     ev(t, "damage report", 0, "05:50", "DEP-58 Saltmarsh Cross-dock", record="the carrier's damage report",
                        text="one drum leaking at the base, residue on the container floor", photos=3),
                     ev(t, "hold placed", 0, "06:00", "DEP-58 Saltmarsh Cross-dock", record=HOLD_MSG, held_by="the carrier",
                        holder="carrier", text="held by the carrier after the damage report")],
                 exception=exception(t, "damaged", 0, "06:15", "the carrier", {
                     "record": "the carrier's damage report",
                     "text": "one drum leaking at the base, residue on the container floor", "photos": 3})),
        shipment("SHP-7103", customer="PTY-1171", carrier="PTY-1131", origin="QMNGZ", destination="DEP-59",
                 goods="garden furniture", count=24, unit="pallets", events=[
                     ev(t, "collected", 5, "09:00", "Northgate Free Zone (QMNGZ)"),
                     ev(t, "delivered", 2, "08:00", "DEP-59 Eastquay Distribution Centre", record=HANDHELD)],
                 proof={"signature_present": True, "printed_name": "Wren Tolley", "photo_present": True,
                        "photo_shows": "the pallets at the dock door", "driver_note": None,
                        "consignee_note": "20 pallets received", "count_at_delivery": 20,
                        "count_at_delivery_by": "the consignee's count on the proof", "driver_count": None,
                        "goods_condition": None, "damage_noted_by_driver": False, "damage_noted_by_consignee": False},
                 exception=exception(t, "short", 2, "08:40", "the customer", {
                     "record": "the proof of delivery", "text": "20 pallets counted at delivery, signed",
                     "count_at_delivery": 20})),
        shipment("SHP-7104", customer="PTY-1173", carrier="PTY-1132", origin="QMILV", destination=kiln, goods="paper",
                 count=40, unit="cartons", events=[
                     ev(t, "collected", 5, "10:00", "Port Ilvane (QMILV)"),
                     ev(t, "delivered", 3, "22:40", kiln, record=FEED),
                     ev(t, "delivered", 2, "11:30", kiln, record=HANDHELD)],
                 exception=exception(t, "late", 2, "14:00", "the customer", {
                     "record": "the delivery events", "text": "the cartons arrived after the promised time"})),
        shipment("SHP-7105", customer="PTY-1175", carrier="PTY-1133", origin="QMRWD", destination=northgate,
                 goods="medicines", count=12, unit="cases", events=[
                     ev(t, "collected", 0, "05:00", "Ropewalk Inland Depot (QMRWD)"),
                     ev(t, "hold placed", 0, "06:00", "the Northgate road check", record=HOLD_MSG, held_by=MEDICINES_OFFICE,
                        holder=None, text=f"held by {MEDICINES_OFFICE} for a document check")],
                 exception=exception(t, "held", 0, "06:20", "the carrier", {
                     "record": HOLD_MSG, "text": f"held by {MEDICINES_OFFICE} for a document check"})),
    ]
    out += earlier_exceptions(t, furnace, northgate)
    return out


def earlier_exceptions(t: date, furnace: str, northgate: str) -> list[dict]:
    """SHP-7111 to SHP-7117: the earlier exceptions on the lanes, each closed."""
    def short(sid, customer, carrier, origin, dest, k, count, counted):
        return shipment(sid, customer=customer, carrier=carrier, origin=origin, destination=dest, goods="garden furniture",
                        count=count, unit="pallets", events=[
                            ev(t, "collected", k + 3, "09:00", origin), ev(t, "delivered", k, "08:00", dest, record=HANDHELD)],
                        proof={"signature_present": True, "printed_name": "Bram Elsey", "photo_present": False,
                               "photo_shows": None, "driver_note": None, "consignee_note": f"{counted} pallets received",
                               "count_at_delivery": counted, "count_at_delivery_by": "the consignee's count on the proof",
                               "driver_count": None, "goods_condition": None, "damage_noted_by_driver": False,
                               "damage_noted_by_consignee": False},
                        exception=exception(t, "short", k, "09:00", "the customer", {
                            "record": "the proof of delivery", "text": f"{counted} pallets counted at delivery",
                            "count_at_delivery": counted}, "closed", k - 2))

    def late(sid, customer, carrier, origin, dest, k, hours_before, goods, count, unit):
        return shipment(sid, customer=customer, carrier=carrier, origin=origin, destination=dest, goods=goods, count=count,
                        unit=unit, events=[ev(t, "collected", k + hours_before // 24, "08:00", origin),
                                           ev(t, "delivered", k, "14:00", dest, record=HANDHELD)],
                        exception=exception(t, "late", k, "15:00", "the customer", {
                            "record": "the delivery events", "text": "delivered after the promised time"}, "closed", k - 2))

    def damaged(sid, customer, carrier, origin, dest, k, goods, count, unit):
        return shipment(sid, customer=customer, carrier=carrier, origin=origin, destination=dest, goods=goods, count=count,
                        unit=unit, events=[ev(t, "collected", k + 1, "09:00", origin),
                                           ev(t, "damage report", k, "10:00", dest, record="the carrier's damage report",
                                              text="outer wrapping torn on one pallet", photos=1),
                                           ev(t, "delivered", k, "11:00", dest, record=HANDHELD)],
                        exception=exception(t, "damaged", k, "10:30", "the carrier", {
                            "record": "the carrier's damage report", "text": "outer wrapping torn on one pallet", "photos": 1},
                            "closed", k - 3))

    def held(sid, customer, carrier, origin, dest, k):
        return shipment(sid, customer=customer, carrier=carrier, origin=origin, destination=dest, goods="medicines", count=8,
                        unit="cases", events=[ev(t, "collected", k, "06:00", origin),
                                              ev(t, "hold placed", k, "07:00", "the Northgate road check", record=HOLD_MSG,
                                                 held_by="customs", holder="customs", text="held by customs for an examination"),
                                              ev(t, "hold lifted", k, "13:00", "the Northgate road check", record=HOLD_MSG,
                                                 held_by="customs", holder="customs", text="released by customs"),
                                              ev(t, "delivered", k, "15:00", dest, record=HANDHELD)],
                        exception=exception(t, "held", k, "07:20", "the carrier", {
                            "record": HOLD_MSG, "text": "held by customs for an examination"}, "closed", k - 1))

    return [
        damaged("SHP-7111", "PTY-1170", "PTY-1130", "QMILV", furnace, 12, "homeware", 16, "pallets"),
        short("SHP-7112", "PTY-1171", "PTY-1131", "QMNGZ", "DEP-59", 9, 22, 21),
        short("SHP-7113", "PTY-1171", "PTY-1131", "QMNGZ", "DEP-59", 17, 18, 17),
        late("SHP-7114", "PTY-1171", "PTY-1131", "QMNGZ", "DEP-59", 25, 72, "garden furniture", 20, "pallets"),
        damaged("SHP-7115", "PTY-1171", "PTY-1131", "QMNGZ", "DEP-59", 33, "garden furniture", 24, "pallets"),
        late("SHP-7116", "PTY-1175", "PTY-1133", "QMRWD", northgate, 6, 24, "medicines", 10, "cases"),
        held("SHP-7117", "PTY-1175", "PTY-1133", "QMRWD", northgate, 20),
    ]


def fleet_shipments(today: date) -> list[dict]:
    """SHP-7141 and SHP-7142, the loads of 30 Nov 2026's plan, not yet collected."""
    t = today
    return [
        shipment("SHP-7141", customer="PTY-1172", carrier=OWN_FLEET, origin="QMILV", destination="DEP-58",
                 goods="solvent cleaner, flammable", count=10, unit="drums", driver="DRV-602", vehicle="VEH-707",
                 dg={"class": "K1", "goods": "solvent cleaner, flammable"},
                 events=[ev(t, "estimated collection", 0, "06:30", "Port Ilvane (QMILV)", classifier="estimated",
                            record="the fleet plan")]),
        shipment("SHP-7142", customer="PTY-1173", carrier=OWN_FLEET, origin="QMILV",
                 destination="the customer's warehouse in Kiln Quarter", goods="office furniture", count=14, unit="pallets",
                 driver="DRV-603", vehicle="VEH-703",
                 events=[ev(t, "estimated collection", 0, "07:30", "Port Ilvane (QMILV)", classifier="estimated",
                            record="the fleet plan")]),
    ]


# ------------------------------------------------------------------ the whole system
def build_freight(today: date) -> dict:
    from . import seed_freight_fleet as fleet
    from . import seed_freight_invoices as invoices
    from . import seed_freight_pod as pod
    from . import seed_freight_counts as stock_counts
    from . import seed_freight_routes as routes
    from . import seed_freight_coldchain as coldchain

    ships = triage_shipments(today) + invoices.invoice_shipments(today) + pod.pod_shipments(today) + fleet_shipments(today)
    data = {
        "fr_shipments": {s["id"]: s for s in sorted(ships, key=lambda s: s["id"])},
        "fr_exception_rules": {rid: {"id": rid, "text": text} for rid, text in EXCEPTION_RULES},
        "fr_customer_contracts": customer_contracts(today),
        **invoices.build_invoices(today),
        **pod.build_pod(today),
        **fleet.build_fleet(today),
        **stock_counts.build_counts(today),
        **routes.build_routes(today),
        **coldchain.build_coldchain(today),
    }
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    return {"shipment exceptions open": sum(1 for s in d.get("fr_shipments", {}).values()
                                            if (s.get("exception") or {}).get("state") == "open"),
            "carrier invoices received": sum(1 for x in d.get("fr_carrier_invoices", {}).values()
                                             if x.get("state") == "received"),
            "delivery disputes open": sum(1 for x in d.get("fr_delivery_disputes", {}).values() if x.get("state") == "open"),
            "driver duty records": len(d.get("fr_duty_records", {}))}


# ------------------------------------------------------------------ arrivals
# customer, carrier, kind, goods, count, unit
EXCEPTION_TEMPLATES = [
    ("PTY-1180", "PTY-1129", "damaged", "boxed toys", 30, "cartons"),
    ("PTY-1181", "PTY-1130", "late", "floor tiles", 12, "pallets"),
    ("PTY-1182", "PTY-1131", "short", "stationery", 40, "cartons"),
    ("PTY-1183", "PTY-1132", "held", "bicycle frames", 20, "cartons"),
]


def shipment_exception(store, n: int):
    t = store.settings.port_today
    ships = store.data.setdefault("fr_shipments", {})
    customer, carrier, kind, goods, count, unit = EXCEPTION_TEMPLATES[n % len(EXCEPTION_TEMPLATES)]
    sid = store.next_free("shipment-exception", 7170, {*ships, *NEVER_HELD}, lambda k: f"SHP-{k}")
    dest = next(c[3] for c in CUSTOMER_CONTRACTS if c[0] == customer)
    events = [ev(t, "collected", 0, "06:30", "Port Ilvane (QMILV)")]
    appointment, proof = None, None
    if kind == "damaged":
        events.append(ev(t, "damage report", 0, "09:00", "DEP-58 Saltmarsh Cross-dock", record="the carrier's damage report",
                         text="two cartons crushed at one corner", photos=2))
        evidence = {"record": "the carrier's damage report", "text": "two cartons crushed at one corner", "photos": 2}
        raised = "09:15"
    elif kind == "late":
        appointment = at(t, 0, "07:00")
        evidence = {"record": "the carrier's event feed", "text": "no delivery at the appointment"}
        raised = "09:00"
    elif kind == "short":
        events.append(ev(t, "delivered", 0, "10:00", dest, record=HANDHELD))
        proof = {"signature_present": True, "printed_name": "Nell Brack", "photo_present": True,
                 "photo_shows": "the cartons on the floor", "driver_note": None,
                 "consignee_note": f"{count - 2} {unit} received", "count_at_delivery": count - 2,
                 "count_at_delivery_by": "the consignee's count on the proof", "driver_count": None, "goods_condition": None,
                 "damage_noted_by_driver": False, "damage_noted_by_consignee": False}
        evidence = {"record": "the proof of delivery", "text": f"{count - 2} {unit} counted at delivery",
                    "count_at_delivery": count - 2}
        raised = "10:30"
    else:
        events.append(ev(t, "hold placed", 0, "08:00", "the terminal gate", record=HOLD_MSG, held_by="the terminal",
                         holder="terminal", text="held by the terminal for a seal check"))
        evidence = {"record": HOLD_MSG, "text": "held by the terminal for a seal check"}
        raised = "08:20"
    ships[sid] = shipment(sid, customer=customer, carrier=carrier, origin="QMILV", destination=dest, goods=goods, count=count,
                          unit=unit, events=events, appointment=appointment, proof=proof,
                          exception=exception(t, kind, 0, raised, "the carrier", evidence))
    return sid, f"A {kind} exception was raised on shipment {sid}. Triage shipment exception on {sid}."


def _arrivals():
    from .seed_freight_coldchain import EVENTS as coldchain
    from .seed_freight_invoices import carrier_invoice
    from .seed_freight_pod import pod_dispute
    return {"shipment-exception": shipment_exception, "pod-dispute": pod_dispute, "carrier-invoice": carrier_invoice,
            **coldchain}


EVENTS: dict = _arrivals()
