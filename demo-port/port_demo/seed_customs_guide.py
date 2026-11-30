"""Seed of the customs system, the customer service guide: forty numbered sections CG-1 to CG-40, each with a title and a
text. The same texts are written as documents in logistics/library/guide by tools/make_guide_documents.py.

CG-6 to CG-9 repeat rules of the terminal and are built from them here, so the two can never drift apart: each ends with the
terminal's rules it repeats, word for word, from seed_terminal_dnd.CHARGE_RULES (CG-6: DD-1, DD-3, DD-4 and DD-5; CG-7:
DD-6; CG-8: DD-2 and DD-7; CG-9: DD-9), and the charges of CG-7 and CG-8 are written from the terminal's tariffs.

Two things are kept on purpose. CG-15 says storage in the free zone is free for the first 10 days after the goods enter bond
and CG-16 charges each pallet position from the day the goods enter bond: neither is corrected. No section gives a charge for
dangerous goods, and none speaks of customers visiting or looking over their goods in the free zone warehouse.
"""

from __future__ import annotations

from datetime import date

from .seed_terminal_dnd import CHARGE_RULES, DEMURRAGE_TARIFF, DETENTION_TARIFF

RULE = dict(CHARGE_RULES)
COPIES = {"CG-6": ["DD-1", "DD-3", "DD-4", "DD-5"], "CG-7": ["DD-6"], "CG-8": ["DD-2", "DD-7"], "CG-9": ["DD-9"]}


def copied(section_id: str) -> str:
    """The terminal's rules a section repeats, word for word."""
    return "The terminal's rules this section repeats, word for word: " + " ".join(
        f"{rid}: {RULE[rid]}" for rid in COPIES[section_id])


def bands_text(bands: list[tuple[int, int]]) -> str:
    parts = []
    for i, (first, price) in enumerate(bands):
        if i + 1 < len(bands):
            parts.append(f"USD {price} a day for days {first} to {bands[i + 1][0] - 1}")
        else:
            parts.append(f"USD {price} a day from day {first}")
    return ", ".join(parts[:-1]) + (", " if len(parts) > 2 else " and ") + parts[-1] if len(parts) > 1 else parts[0]


def sections() -> list[tuple[str, str, str]]:
    dem, det = DEMURRAGE_TARIFF, DETENTION_TARIFF
    return [
        ("CG-1", "About this guide",
         "This guide explains the services of Ilvane Ports and Logistics at the container terminal of Port Ilvane, the Northgate "
         "Free Zone Bonded Warehouse and our freight services. It explains how things work in general. Questions about one "
         "shipment or one charge go to the case team (CG-22)."),
        ("CG-2", "Opening hours",
         "The terminal gate is open from 06:00 to 22:00 every day except the public holidays of Meridia (CG-3), when it is "
         "closed. The customer service office is open from 08:00 to 17:00 on working days. The free zone warehouse receives and "
         "releases goods from 07:00 to 19:00 on working days."),
        ("CG-3", "Public holidays",
         "The public holidays of Meridia are Founding Day (9 Mar), Harbour Day (22 Jun), Lantern Day (12 Oct) and Charter Day "
         "(16 Nov). On these days the terminal gate, the customer service office and the free zone warehouse are closed."),
        ("CG-4", "Delivery appointments",
         "Every truck collecting or delivering a container at the terminal needs an appointment. Book it in the customer portal "
         "at least 24 hours before. Appointments are one-hour slots inside the gate hours (CG-2), the last starting at 21:00. A "
         "truck more than 30 minutes late for its slot books a new one."),
        ("CG-5", "Changing or cancelling a delivery appointment",
         "You can change or cancel an appointment in the customer portal without charge up to 4 hours before the slot starts. A "
         "change or cancellation after that, or a truck that does not arrive, costs USD 25.00 for each appointment."),
        ("CG-6", "Free time for import containers",
         "Your free days for demurrage and for detention are those in your contract with us. Demurrage days are the calendar "
         "days from the day after your container is discharged from the vessel to the day it leaves the terminal gate, both "
         "included; free time starts on the day after discharge, whatever the hour of discharge. A day does not count when the "
         "terminal was closed at any time that day, or when the container was under a customs hold or a terminal hold at any "
         "time that day. A public holiday counts or does not count as your contract says. Every count runs from the actual time "
         "of discharge or gate move, never from an estimated time. " + copied("CG-6")),
        ("CG-7", "Demurrage charges",
         "Demurrage is charged for each day after your free days, by the number of the chargeable day. For a 20 ft container: "
         f"{bands_text(dem['20 ft'])}. For a 40 ft container: {bands_text(dem['40 ft'])}. " + copied("CG-7")),
        ("CG-8", "Detention charges",
         "Detention runs while the container is outside the terminal: the calendar days from the day after it leaves the gate to "
         "the day the empty container is returned, both included. After your detention free days, it is charged for each day: "
         f"for a 20 ft container {bands_text(det['20 ft'])}; for a 40 ft container {bands_text(det['40 ft'])}. " + copied("CG-8")),
        ("CG-9", "Disputing a charge",
         "If you think a demurrage or detention charge is wrong, write to the commercial team through the customer portal with "
         "the invoice number, the container numbers, the charge you think is right and why. We work the days and the charge out "
         "again under CG-6, CG-7 and CG-8, from the terminal's own records of discharge, gate moves, holds and closures. The "
         "commercial manager approves the reply and sends it. The reply gives our figures and the rule behind each difference "
         "from the invoice and from your figure. A waiver, a credit or a new invoice is the commercial manager's decision. We aim "
         "to reply within 10 working days. " + copied("CG-9")),
        ("CG-10", "Paying charges",
         "Our invoices are due within 30 calendar days of the invoice date. Pay by bank transfer to the account printed on the "
         "invoice, quoting the invoice number. A container is released only when its terminal charges are paid (CG-12)."),
        ("CG-11", "Documents needed for import",
         "To import goods through Port Ilvane you need: the commercial invoice; the packing list; the issued transport document "
         "(the bill of lading), since a draft bill is not accepted; and the import declaration filed by your customs broker. To "
         "claim a preference rate of duty you also need a certificate of origin, in date on the day the declaration is made. "
         "Restricted goods also need an import permit from the office the tariff names."),
        ("CG-12", "Getting your cargo released",
         "A container is released for collection when customs release is recorded, the shipping line's delivery order is held "
         "and the terminal's charges are paid. We aim to make a container available within 4 hours of the last of these."),
        ("CG-13", "Dangerous goods bookings",
         "Tell us at booking that a container holds dangerous goods. Send the dangerous goods declaration at least 48 hours "
         "before the vessel's estimated arrival. The declaration gives the class and the packing group, an emergency contact "
         "answered at all hours, and the shipper's signature with the signer's name and the date. The terminal accepts the "
         "classes of its own class table, K1 to K6; for any other class, ask the dangerous goods officer before booking. A "
         "dangerous goods container stands in the yard at the distances the class table sets from other classes."),
        ("CG-14", "Dangerous goods in the free zone", "The free zone warehouse does not store dangerous goods."),
        ("CG-15", "Free zone storage",
         "Goods enter the Northgate Free Zone Bonded Warehouse on an into-bond entry and are stored on pallet positions. Storage "
         "is free for the first 10 days after the goods enter bond. Goods are counted every month."),
        ("CG-16", "Free zone storage charges",
         "Storage in the free zone warehouse is charged at USD 0.60 for each pallet position for each day, from the day the "
         "goods enter bond. Handling into and out of bond is charged at USD 8.00 a pallet."),
        ("CG-17", "Taking goods out of the free zone",
         "Goods leave the free zone in one of two ways. For use in Meridia, an import declaration is filed and the duty and "
         "import tax are paid. For re-export, the goods leave with a proof of export: an issued transport document showing them "
         "shipped on board, or the free zone exit gate record. A loss or damage in the warehouse is recorded, and is taken off "
         "your stock only when the free zone compliance officer approves it."),
        ("CG-18", "Claims for damage",
         "Note any damage on the delivery receipt when the goods are handed over. Send your claim in writing through the "
         "customer portal within 7 calendar days of delivery, with the delivery receipt, photographs of the damage and of the "
         "packaging, and the commercial invoice. We acknowledge a claim within 2 working days and aim to reply within 30 "
         "calendar days. The claims team decides each claim."),
        ("CG-19", "Claims for loss",
         "If goods in our care do not arrive, tell the claims team through the customer portal and send your claim in writing "
         "within 14 calendar days of the day the goods were due, with the commercial invoice and the transport document. The "
         "claims team decides each claim."),
        ("CG-20", "Limits of our liability",
         "What we pay for loss of or damage to goods in our care is limited as our standard trading conditions say. The "
         "conditions are in the customer portal. This guide does not set out the limits."),
        ("CG-21", "Following your shipment",
         "You can follow your shipment's events in the customer portal. Each time is marked estimated, planned or actual; only "
         "an actual time is a time something happened. An estimated time can move."),
        ("CG-22", "Contacting the case team",
         "For a question about one shipment or one charge, contact the case team through the customer portal or the customer "
         "service office (CG-2), with the container number, the bill of lading reference or the invoice number. The case team "
         "aims to reply within 1 working day."),
        ("CG-23", "Reefer containers",
         "Tell us at booking that a container is a reefer and the temperature it must keep. Reefer containers stand on plugs in "
         "the reefer blocks of the yard and are checked by the terminal while they are plugged in."),
        ("CG-24", "Returning empty containers",
         "Return the empty container to the depot named in the shipping line's delivery order. Detention runs until the day the "
         "empty container is returned (CG-8)."),
        ("CG-25", "Verified gross mass and overweight containers",
         "The shipper declares the verified gross mass of each export container before the documents cut-off (CG-28). A "
         "container with no verified gross mass is not loaded. A container heavier than the maximum gross mass on its plate is "
         "not loaded until its weight is brought within it."),
        ("CG-26", "Customs holds and inspections",
         "Customs may hold a container for a documents check or a customs inspection. A container under a customs hold is "
         "not released (CG-12). A customs inspection takes place in the terminal's examination area. A day the container is under a "
         "customs hold does not count towards demurrage (CG-6)."),
        ("CG-27", "Goods the free zone does not store",
         "The free zone warehouse does not store dangerous goods (CG-14), live animals, or goods whose import is banned in "
         "Meridia."),
        ("CG-28", "Export bookings and cut-offs",
         "Book export containers in the customer portal. A full export container reaches the terminal gate, and its documents "
         "with the verified gross mass reach us, at least 24 hours before the vessel's estimated arrival."),
        ("CG-29", "Transhipment",
         "A container that arrives on one vessel and leaves on another stays in the terminal between the two calls. The shipping "
         "line books the transhipment with us."),
        ("CG-30", "Out-of-gauge cargo",
         "Cargo wider, longer or higher than a standard container is out-of-gauge. Tell us at booking, with its measurements and "
         "weight, at least 72 hours before the vessel's estimated arrival, so that the terminal can plan the lift."),
        ("CG-31", "Personal effects",
         "Personal effects shipped by a person moving to Meridia are handled as any import container. Your customs broker files "
         "the import declaration."),
        ("CG-32", "Trade samples",
         "Samples of goods with no commercial value travel as any other import. The import declaration says that they are "
         "samples."),
        ("CG-33", "Customer portal accounts",
         "Open an account in the customer portal with your company's details. Each account has one main user, who adds the other "
         "users. Keep your sign-in details to yourself."),
        ("CG-34", "Your data and our privacy notice",
         "We keep the details you give us to provide our services and to meet the rules that apply to us. Our privacy notice in "
         "the customer portal says what we keep, for how long, and how to ask about it."),
        ("CG-35", "Complaints about our service",
         "If you are not satisfied with our service, write to the customer service office through the customer portal. We "
         "acknowledge a complaint within 2 working days and aim to reply within 15 working days."),
        ("CG-36", "Vessel schedules",
         "The vessel schedules in the customer portal come from the shipping lines. Every arrival and departure time there is "
         "estimated until the vessel arrives or leaves (CG-21)."),
        ("CG-37", "Weather and terminal closures",
         "The terminal may close for high winds or other weather. A closure is shown in the customer portal. An appointment that "
         "falls in a closure is moved without charge. A day the terminal was closed at any time does not count towards "
         "demurrage (CG-6)."),
        ("CG-38", "Security at the gate",
         "Every driver shows a valid driving licence and the appointment reference at the gate. Drivers stay with their truck "
         "inside the terminal, except where terminal staff direct them. Passengers are not allowed into the terminal."),
        ("CG-39", "Seals and seal checks",
         "Every full container carries a seal. The seal number is printed on the packing list and the transport document. The "
         "terminal records the seal number at the gate and at discharge. A broken or missing seal is reported to the shipping "
         "line and to customs."),
        ("CG-40", "Feedback",
         "Tell us how we can do better through the feedback form in the customer portal. Feedback is read by the customer "
         "service team. It is not a complaint (CG-35) or a claim (CG-18, CG-19)."),
    ]


def guide_sections() -> list[tuple[str, str, str]]:
    """The forty sections as (id, title, text), in order."""
    return sections()


def build_guide(today: date) -> dict:
    return {"cu_guide": {sid: {"id": sid, "title": title, "text": text,
                               "repeats_terminal_rules": COPIES.get(sid, [])} for sid, title, text in sections()}}
