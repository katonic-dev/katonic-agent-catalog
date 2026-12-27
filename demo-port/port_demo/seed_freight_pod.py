"""Seed of the freight system, part 3: proofs of delivery and their disputes POD- with the delivery rules PD-1 to PD-8 (Proof
of Delivery Dispute Review), with the shipments disputed.

A shipment's proof of delivery is held as received: whether a signature and a photo are present, the printed name, the
driver's note and the consignee's note in their words, the count at delivery and what the consignee wrote of the goods'
condition. The vehicle tracker's times inside the customer's geofence sit on the shipment. The system answers each disputed
fact when the dispute is read.
"""

from __future__ import annotations

from datetime import date

from .seed_common import NEVER_HELD, at
from .seed_freight import CUSTOMER_CONTRACTS, HANDHELD, ev, shipment
from .seed_registry import OWN_FLEET

FACTS = ["delivered", "on time", "complete", "undamaged", "signed by an authorised person"]
TEAM_LEADER = "the customer service team leader"

DELIVERY_RULES = [
    ("PD-1", "Delivered: yes when an actual delivery event is held and a signature or a photo is present; no when an actual "
             "failed delivery event is held and no delivery event; unknown otherwise."),
    ("PD-2", "On time: yes when the actual delivery time is at or before the promised time; no when after; unknown when no "
             "actual delivery time is held. The delivery time is the delivery event's; the system checks it against the "
             "tracker's geofence times (PD-6)."),
    ("PD-3", "Complete: yes when the count at delivery on the proof (the consignee's count or note) equals the transport "
             "document's count; no when it is lower, with the system's difference; unknown when no count at delivery is "
             "recorded."),
    ("PD-4", "Undamaged: yes when the proof records the goods received in good order and neither the driver's note nor the "
             "consignee's note records damage; no when either note records damage at delivery; unknown when neither says "
             "anything of the goods' condition, or the consignee signed them as unchecked. A photo alone answers nothing on "
             "damage."),
    ("PD-5", "Signed by an authorised person: yes when a signature is present and the printed name is on the customer's list of "
             "authorised receivers; no when a signature is present and the printed name is not on the list; unknown when no "
             "signature or no printed name is held. The rule turns on the list."),
    ("PD-6", "The tracker gives the times the vehicle was inside the customer's geofence. Where the delivery event's time falls "
             "outside those times, both stand."),
    ("PD-7", "The review checks that a signature, a photo, a time and a place are present. It never says a signature is or is "
             "not genuine; a customer's statement that a signature is not genuine is recorded as the customer's account."),
    ("PD-8", "Where two records give different answers to the same fact (the delivery event and the tracker; the driver's note "
             "and the consignee's note), each stands after its record and the fact is disagree."),
]


def proof(name, photo, *, driver_note=None, consignee_note=None, count=None, driver_count=None, condition=None,
          driver_damage=False, consignee_damage=False, signature=True) -> dict:
    return {"signature_present": signature, "printed_name": name, "photo_present": bool(photo), "photo_shows": photo or None,
            "driver_note": driver_note, "consignee_note": consignee_note, "count_at_delivery": count,
            "count_at_delivery_by": "the consignee's note" if count is not None else None, "driver_count": driver_count,
            "goods_condition": condition, "damage_noted_by_driver": driver_damage, "damage_noted_by_consignee": consignee_damage}


def site(party: str) -> str:
    return next(c[3] for c in CUSTOMER_CONTRACTS if c[0] == party)


def delivered(today, sid, customer, carrier, driver, vehicle, goods, count, unit, collected, at_day, at_hm, tracker,
              the_proof, appointment=None, origin="QMILV"):
    dest = site(customer)
    return shipment(sid, customer=customer, carrier=carrier, origin=origin, destination=dest, goods=goods, count=count,
                    unit=unit, driver=driver, vehicle=vehicle,
                    appointment=at(today, *appointment) if appointment else None,
                    events=[ev(today, "collected", collected[0], collected[1], "Port Ilvane (QMILV)", record=HANDHELD),
                            ev(today, "delivered", at_day, at_hm, dest, record=HANDHELD)],
                    tracker={"entered": at(today, tracker[0], tracker[1]), "left": at(today, tracker[0], tracker[2]),
                             "record": "the vehicle tracker"},
                    proof=the_proof)


def pod_shipments(today: date) -> list[dict]:
    t = today
    return [
        delivered(t, "SHP-7131", "PTY-1176", OWN_FLEET, "DRV-605", "VEH-709", "timber", 12, "pallets", (3, "07:30"), 3,
                  "11:20", (3, "11:05", "11:48"),
                  proof("Rhys Talbot", "the pallets at the goods-in door", driver_note="12 pallets to goods-in", driver_count=12)),
        delivered(t, "SHP-7132", "PTY-1174", "PTY-1131", "DRV-618", "VEH-719", "electronics", 20, "cartons", (5, "14:00"), 4,
                  "14:10", (4, "13:55", "14:30"),
                  proof("Ines Varga", "the cartons on a pallet in the store room",
                        driver_note="18 cartons delivered; 2 not loaded at the cross-dock",
                        consignee_note="18 cartons received in good order, 2 short", count=18, driver_count=18,
                        condition="received in good order")),
        delivered(t, "SHP-7133", "PTY-1177", OWN_FLEET, "DRV-608", "VEH-710", "flour, on 2 pallets", 30, "sacks", (4, "08:00"),
                  4, "12:00", (4, "11:44", "12:31"),
                  proof("Sami Rook", "the pallets wrapped", consignee_note="received unchecked", condition="received unchecked"),
                  appointment=(4, "12:00")),
        delivered(t, "SHP-7134", "PTY-1178", "PTY-1129", "DRV-616", "VEH-717", "hand tools", 15, "cartons", (2, "08:00"), 2,
                  "16:10", (2, "18:25", "18:50"), proof("Clara Fenn", "the cartons at the shop door"),
                  appointment=(2, "17:00")),
        delivered(t, "SHP-7135", "PTY-1179", "PTY-1130", "DRV-617", "VEH-718", "catering supplies", 25, "cartons", (7, "09:00"),
                  6, "10:30", (6, "10:20", "10:45"), proof("K. Mendes", "the cartons inside the kitchen door")),
        # the shipments of the disputes already settled
        delivered(t, "SHP-7165", "PTY-1170", "PTY-1130", "DRV-617", "VEH-718", "homeware", 10, "pallets", (44, "08:00"), 43,
                  "10:00", (43, "09:50", "10:20"), proof("Agnes Holt", "the pallets at the dock", count=10,
                                                         condition="received in good order")),
        delivered(t, "SHP-7166", "PTY-1173", "PTY-1132", "DRV-619", "VEH-720", "paper", 30, "cartons", (38, "09:00"), 37,
                  "11:00", (37, "10:45", "11:15"), proof("Edda Lorne", "the cartons on the bay", count=30,
                                                         condition="received in good order")),
        delivered(t, "SHP-7167", "PTY-1176", OWN_FLEET, "DRV-610", "VEH-711", "timber", 8, "pallets", (31, "07:00"), 30,
                  "13:00", (30, "12:40", "13:20"), proof("Mina Corran", "the pallets in the yard", count=8,
                                                         condition="received in good order")),
    ]


def dispute(today, pid, customer, sid, day, hm, account, disputed, statement=None, state="open", settled_day=None) -> dict:
    out = {"id": pid, "customer_id": customer, "shipment_id": sid, "raised_at": at(today, day, hm), "account": account,
           "disputed_facts": disputed, "statement_on_the_signature": statement, "state": state}
    if state == "settled":
        out["settled_by"] = TEAM_LEADER
        out["settled_on"] = at(today, settled_day, "00:00")[:10]
    return out


def disputes(today: date) -> dict:
    t = today
    rows = [
        dispute(t, "POD-7301", "PTY-1176", "SHP-7131", 1, "10:00", "the delivery never reached us; nobody of ours signed for it",
                ["delivered", "signed by an authorised person"], statement="nobody of ours signed for it"),
        dispute(t, "POD-7302", "PTY-1174", "SHP-7132", 3, "09:30", "2 cartons missing and the boxes were crushed",
                ["complete", "undamaged"]),
        dispute(t, "POD-7303", "PTY-1177", "SHP-7133", 2, "11:00", "the delivery was late and two sacks were split",
                ["on time", "undamaged"]),
        dispute(t, "POD-7304", "PTY-1178", "SHP-7134", 1, "08:20", "your driver came after we closed at 17:00", ["on time"]),
        dispute(t, "POD-7305", "PTY-1179", "SHP-7135", 5, "15:00",
                "the person who signed is not one of our staff and the signature is not genuine",
                ["signed by an authorised person"],
                statement="the person who signed is not one of our staff and the signature is not genuine"),
        dispute(t, "POD-7310", "PTY-1170", "SHP-7165", 42, "09:00", "one pallet was missing", ["complete"], state="settled",
                settled_day=40),
        dispute(t, "POD-7311", "PTY-1173", "SHP-7166", 36, "10:00", "the cartons came late", ["on time"], state="settled",
                settled_day=32),
        dispute(t, "POD-7312", "PTY-1176", "SHP-7167", 29, "15:00", "we never had the timber", ["delivered"], state="settled",
                settled_day=25),
    ]
    return {x["id"]: x for x in rows}


def build_pod(today: date) -> dict:
    return {"fr_delivery_disputes": disputes(today),
            "fr_delivery_rules": {rid: {"id": rid, "text": text} for rid, text in DELIVERY_RULES}}


# ------------------------------------------------------------------ the arrival: a customer disputes a delivery
# customer, carrier, goods, count, unit, disputed, account, the proof's count, consignee's note, condition, damage noted
POD_TEMPLATES = [
    ("PTY-1180", "PTY-1129", "boxed toys", 40, "cartons", ["complete"], "3 cartons never arrived", 37,
     "37 cartons received", None, False),
    ("PTY-1182", "PTY-1131", "stationery", 25, "cartons", ["on time", "signed by an authorised person"],
     "the delivery was late and we do not know who signed", 25, "25 cartons received in good order", "received in good order",
     False),
    ("PTY-1184", "PTY-1133", "kitchenware", 18, "cartons", ["undamaged"], "the plates were broken", 18,
     "18 cartons received, 2 crushed at delivery", None, True),
]


def pod_dispute(store, n: int):
    t = store.settings.port_today
    ships = store.data.setdefault("fr_shipments", {})
    disp = store.data.setdefault("fr_delivery_disputes", {})
    customer, carrier, goods, count, unit, facts, account, counted, note, condition, damage = \
        POD_TEMPLATES[n % len(POD_TEMPLATES)]
    sid = store.next_free("pod-shipment", 7180, {*ships, *NEVER_HELD}, lambda k: f"SHP-{k}")
    pid = store.next_free("pod-dispute", 7370, {*disp, *NEVER_HELD}, lambda k: f"POD-{k}")
    receivers = next(c[2] for c in CUSTOMER_CONTRACTS if c[0] == customer) or ["nobody"]
    ships[sid] = delivered(t, sid, customer, carrier, None, None, goods, count, unit, (0, "06:10"), 0, "09:30",
                           (0, "09:20", "09:50"),
                           proof(receivers[0], "the cartons at the door", consignee_note=note, count=counted,
                                 condition=condition, consignee_damage=damage))
    disp[pid] = dispute(t, pid, customer, sid, 0, "11:00", account, facts)
    return pid, f"A customer disputes the delivery of {sid}: dispute {pid}. Review proof of delivery dispute {pid}."
