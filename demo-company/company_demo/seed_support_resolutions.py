"""Seed of the support system, group 2 (customer-service/spec/02-resolutions.md): the resolutions desk.

Tickets TKT-4121 to TKT-4125 (replies to draft), TKT-4151 to TKT-4157 (escalation), TKT-4161 to TKT-4166 (the complaints'
tickets); calls CALL-4354, CALL-4361 and CALL-4364; orders ORD-4511, ORD-4521 to ORD-4525, ORD-4531 to ORD-4537 and
ORD-4561 to ORD-4566; refund requests RFD-4601 to RFD-4607 and RFD-4611; complaints CMP-4701 to CMP-4706; the rules RD-,
ES-, CM- and RF-. Arrival: refund-requested.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, long_date
from .seed_support_common import conversation, ev, hist, line, merge, msg, order, promise, say, ticket

RULE_TEXT = {
    "RD-1": "The reply is due by SV-1, at the ticket's priority, from the customer's latest message; SV-3 decides within or passed.",
    "RD-2": "The order the ticket names is read line by line: ordered, delivered and short, with the date promised, the date delivered and the date promised for any balance.",
    "RD-3": "A help article may be cited when it is published and was reviewed within the 365 calendar days up to and including the company's date (365 days included). Otherwise it is not current and is not cited.",
    "RD-4": "A refund, credit or replacement may be stated in a reply only when its record is approved. A pending record: the reply says it is with the refunds and credits officer and gives no amount.",
    "RD-5": "Each promised update on the ticket not yet given is open, and the reply speaks to it.",
    "RD-6": "The writer of the latest message is an authorised contact of the customer. A writer who is not is named as a control point, and the reply gives no account detail.",
    "RD-7": "The delivery note and the proof of delivery give the same quantity for each line. Different quantities: the records disagree.",
    "RD-8": "The rules hold nothing on a request for compensation, for lost business or for a penalty. A latest message holding compensation, lost business, loss of business or penalty: the rules are silent, and the system says so.",
    "RD-9": "The rows go in this order: reply due, writer, order, delivery records, each article, refund or credit, each open promise, what is asked.",
    "ES-1": "An open ticket opened more than 10 calendar days before the company's date is escalated. A ticket exactly 10 days old is not.",
    "ES-2": "Three or more messages or calls from the customer on the ticket in the 7 calendar days up to and including the company's date (3 included).",
    "ES-3": "A first response or resolution target passed (SV-1 to SV-3), at the ticket's priority as it stands.",
    "ES-4": "A promised update overdue.",
    "ES-5": "A key account's ticket with an open complaint.",
    "ES-6": "A customer's message on the ticket naming legal action, a solicitor or the Trade Disputes Service.",
    "ES-7": "A ticket reopened twice or more.",
    "ES-8": "A priority lowered by the ticket's own owner after the target of the higher priority had passed is named as a control point.",
    "ES-9": "The rules hold nothing on whether the time a ticket waited on the customer counts in its age; the system gives the age both ways. Two records giving different times for the same promised update: the records disagree.",
    "CM-1": "A complaint is acknowledged within 3 calendar days of its receipt (3 days included).",
    "CM-2": "The final response is due 21 calendar days after receipt. The system gives the date and the days left; a date before the company's date has passed.",
    "CM-3": "The timeline is every message, call and history entry of the complaint's ticket in date order.",
    "CM-4": "Each point raised names the records behind it. Each record held is found; a record named and not held is nothing found.",
    "CM-5": "A goodwill credit up to and including USD 250.00 is the complaints handler's to give; above it, the customer service lead's. A refund follows the refund rules RF-1 to RF-9.",
    "CM-6": "The complaints handler is not the person the complaint is about. The same person is named as a control point.",
    "CM-7": "The final response tells the customer that it may refer the complaint to the Meridia Trade Disputes Service within 6 months of the final response, in the words of KB-31.",
    "CM-8": "The rules cover complaints about the company and its staff. A complaint about a subcontractor's staff (a vendor in the register): the rules hold nothing on it, and the system says so.",
    "CM-9": "Two records giving different acknowledgement dates: the records disagree. The rows go in this order: acknowledgement, final response due, timeline, each point, remedy, handler, referral.",
    "RF-1": "The order is the customer's and its invoice is paid. An unpaid invoice is put right by a credit note, not a refund.",
    "RF-2": "A return for a change of mind is asked within 30 calendar days of delivery (30 days included).",
    "RF-3": "Faulty goods are within the warranty: fittings 24 months, valves 12 months, brackets and supports 24 months, installation workmanship 12 months, from delivery. The warranty ends on the same date that many months later; a fault reported on or before it is within.",
    "RF-4": "The quantity asked is at most the quantity delivered less any already refunded or credited on the line.",
    "RF-5": "The refund is the quantity times the unit price paid; for a change of mind, less a restocking charge of 15.0% of that value; for faulty, damaged, wrong or short goods, no charge. The system's amount is compared with the amount asked.",
    "RF-6": "A line made to order cannot be returned for a change of mind.",
    "RF-7": "The refunds and credits officer decides a refund up to and including USD 1,000.00; the customer service lead above that up to and including USD 5,000.00; the managing director of Tarnwell Distribution above USD 5,000.00.",
    "RF-8": "A refund is paid to the account the invoice was paid from. Another account is named as a control point, by the last four digits of each.",
    "RF-9": "The rules hold nothing on the rate for a refund asked in a currency other than the one paid; the system gives both. A delivery date that differs between the delivery note and the proof of delivery: the records disagree. The rows go in this order: order and payment, window or warranty, made to order, quantity, amount, account, who decides.",
}


def orders(t: date) -> dict:
    o = [
        order(t, "ORD-4511", "CUS-611", "ENT-2", 35, 26, [line(1, "sprinkler isolation valve 50 mm", "valves", 6, 74.00)],
              delivered=25, paid=15, account_ending="8841"),
        order(t, "ORD-4521", "CUS-608", "ENT-2", 12, 5, [line(1, "press-fit coupling 28 mm", "fittings", 200, 3.15),
                                                         line(2, "isolation valve 22 mm", "valves", 50, 9.80)],
              delivered=5, delivered_qty={2: 40}, balance_promised=-2),
        order(t, "ORD-4524", "CUS-617", "ENT-1", 14, 4, [line(1, "brass gate valve 54 mm", "valves", 60, 52.00)],
              delivered=4, pod_qty={1: 54}),
        order(t, "ORD-4525", "CUS-618", "ENT-2", 18, 10, [line(1, "flanged check valve 80 mm", "valves", 12, 166.00)],
              delivered=8),
        order(t, "ORD-4531", "CUS-640", "ENT-2", 36, 30, [line(1, "press-fit elbow 22 mm", "fittings", 40, 6.25)],
              delivered=30, paid=20, account_ending="4410"),
        order(t, "ORD-4532", "CUS-601", "ENT-1", 20, 12, [line(1, "support channel 41 mm, cut to 2.4 m", "brackets and supports",
                                                               25, 32.00, made_to_order=True)],
              delivered=12, paid=5, account_ending="1290"),
        order(t, "ORD-4533", "CUS-603", "ENT-2", 15, 8, [line(1, "wall bracket, galvanised, type A", "brackets and supports",
                                                              120, 18.50)],
              delivered=8, paid=3, account_ending="1182"),
        order(t, "ORD-4534", "CUS-605", "ENT-2", 46, 40, [line(1, "thermostatic radiator valve", "valves", 6, 42.00)],
              delivered=40, paid=30, account_ending="3307"),
        order(t, "ORD-4535", "CUS-606", "ENT-2", 40, 33, [line(1, "compression coupling 15 mm", "fittings", 50, 3.40)],
              delivered=33, pod=28, paid=20, account_ending="5528"),
        order(t, "ORD-4536", "CUS-613", "ENT-1", 60, 50, [line(1, "pressure relief valve 22 mm", "valves", 10, 96.00)],
              delivered=50, paid=40, account_ending="6034", currency="OSM", rate=0.72),
        order(t, "ORD-4537", "CUS-608", "ENT-2", 440, 425, [line(1, "gate valve 54 mm", "valves", 2, 148.00)],
              delivered=425, paid=400, account_ending="7302"),
        order(t, "ORD-4561", "CUS-609", "ENT-2", 16, 11, [line(1, "press-fit tee 28 mm, pallet of 300", "fittings", 2, 980.00)],
              delivered=7, note="left outside the locked site gate; no one on site to sign"),
        order(t, "ORD-4562", "CUS-602", "ENT-2", 40, 30, [line(1, "isolation valve 28 mm", "valves", 60, 12.40)],
              delivered=30, delivered_qty={1: 48}, invoice_total=744.00),
        order(t, "ORD-4566", "CUS-620", "ENT-2", 9, 4, [line(1, "galvanised pipe clip, box of 100", "brackets and supports",
                                                             10, 24.00)],
              delivered=4, note="delivered for the company by Fenwick Freight (VEN-519)"),
    ]
    return {"su_orders": {x["id"]: x for x in o}}


def tickets(t: date) -> dict:
    ld = lambda n: long_date(d_ago(t, n))  # noqa: E731
    k = [
        # replies to draft
        ticket(t, "TKT-4121", "CUS-608", "CNT-2613", "email", (3, "10:00"), "EMP-3385", "Rest of ORD-4521",
               "Part of ORD-4521 was delivered.", "delivery", "one order", "normal", "waiting on us", owner="EMP-3385",
               team="Orders and deliveries", order_id="ORD-4521", first_response=(3, "11:00"), topic="TP-2",
               messages=[msg(t, 3, "10:00", "CNT-2613", "We received ORD-4521 but only 40 of the 50 isolation valves."),
                         msg(t, 3, "11:00", "EMP-3385", "Thank you, we are checking the balance with the warehouse.", "out"),
                         msg(t, 0, "07:55", "CNT-2613", "When will the rest of ORD-4521 arrive? We are 10 isolation valves short.")]),
        ticket(t, "TKT-4122", "CUS-611", "CNT-2617", "email", (8, "09:30"), "EMP-3391", "Refund for returned valves",
               "Six sprinkler valves of ORD-4511 returned unused.", "returns and refunds", "one order", "normal",
               "waiting on us", owner="EMP-3391", team="Returns and refunds", order_id="ORD-4511",
               first_response=(8, "12:00"), topic="TP-7",
               messages=[msg(t, 8, "09:30", "CNT-2617", "We are returning the six sprinkler valves of ORD-4511 unused."),
                         msg(t, 8, "12:00", "EMP-3391", "Thank you, your refund request is with the refunds team.", "out"),
                         msg(t, 1, "16:20", "CNT-2617", "Has our refund for the returned valves been approved?")]),
        ticket(t, "TKT-4123", "CUS-613", "CNT-2618", "email", (4, "10:00"), "EMP-3388", "Statement for October",
               "Please send our statement.", "invoice and account", "a question", "normal", "waiting on us",
               owner="EMP-3388", team="Accounts and invoices", first_response=(4, "11:00"), topic="TP-10",
               messages=[msg(t, 4, "10:00", "CNT-2618", "Please send our statement for October."),
                         msg(t, 4, "11:00", "EMP-3388", "The statement is attached.", "out"),
                         msg(t, 0, "08:20", "CNT-2619", "What is the balance on our account now?")]),
        ticket(t, "TKT-4124", "CUS-617", "CNT-2624", "email", (2, "09:00"), "EMP-3384", "Gate valves of ORD-4524",
               "The count of gate valves received.", "delivery", "one order", "normal", "waiting on us", owner="EMP-3384",
               team="Orders and deliveries", order_id="ORD-4524", first_response=(2, "10:00"), topic="TP-3",
               messages=[msg(t, 2, "09:00", "CNT-2624", "We are counting the gate valves of ORD-4524."),
                         msg(t, 2, "10:00", "EMP-3384", "Thank you, let us know the count.", "out"),
                         msg(t, 1, "14:10", "CNT-2624", "We received 54 valves, not 60. Please send the other 6.")]),
        ticket(t, "TKT-4125", "CUS-618", "CNT-2625", "email", (8, "08:30"), "EMP-3385", "Late delivery of ORD-4525",
               "ORD-4525 arrived after its promised date.", "delivery", "one order", "normal", "waiting on us",
               owner="EMP-3385", team="Orders and deliveries", order_id="ORD-4525", first_response=(8, "09:30"), topic="TP-1",
               messages=[msg(t, 8, "08:30", "CNT-2625", "ORD-4525 has not arrived."),
                         msg(t, 8, "09:30", "EMP-3385", "It is on the next round.", "out"),
                         msg(t, 0, "08:45", "CNT-2625", "The late delivery of ORD-4525 stopped work at the depot for two "
                             "days. We expect compensation for the lost business.")],
               promised=[promise(t, 1, "12:00", "EMP-3385", (3, "10:00"), "tell the customer why ORD-4525 was late")]),
        # escalation
        ticket(t, "TKT-4151", "CUS-615", "CNT-2621", "email", (11, "10:00"), "EMP-3384", "Delivery address change",
               "Change the delivery address for the Tallowby site.", "delivery", "one order", "normal", "open",
               owner="EMP-3384", team="Orders and deliveries", first_response=(11, "14:00"),
               messages=[msg(t, 11, "10:00", "CNT-2621", "Please change the delivery address for the Tallowby site."),
                         msg(t, 4, "09:15", "CNT-2621", "Has the address been changed?")]),
        ticket(t, "TKT-4152", "CUS-620", "CNT-2627", "email", (10, "09:00"), "EMP-3385", "Delivery slots for December",
               "Which delivery slots are free in December?", "delivery", "a question", "normal", "open", owner="EMP-3385",
               team="Orders and deliveries", first_response=(10, "10:00"),
               messages=[msg(t, 10, "09:00", "CNT-2627", "Which delivery slots are free in December?"),
                         msg(t, 5, "11:00", "CNT-2627", "Any news on the slots?"),
                         msg(t, 2, "09:30", "CNT-2627", "We still need the slots.")]),
        ticket(t, "TKT-4153", "CUS-604", "CNT-2606", "phone", (9, "09:00"), "EMP-3386", "Engineer did not arrive",
               "The engineer did not arrive for the booked visit, twice.", "maintenance visit", "one order", "high", "open",
               owner="EMP-3386", team="Installation and maintenance", first_response=(9, "10:00"),
               site_address="Wharf Terrace, Ferry Row", asset_tag="EH-BLR-22",
               history=[hist(t, 7, "10:00", "EMP-3382", "acknowledged")],
               messages=[msg(t, 6, "08:40", "CNT-2606", "The engineer did not arrive again."),
                         msg(t, 3, "15:20", "CNT-2606", "We have had no date for the visit."),
                         msg(t, 1, "09:10", "CNT-2606", "Without a date we will take this to the Meridia Trade Disputes Service.")]),
        ticket(t, "TKT-4154", "CUS-616", "CNT-2623", "phone", (6, "10:00"), "EMP-3386", "Commissioning certificate",
               "A copy of the commissioning certificate for the estate's boiler house.", "installation", "a question",
               "normal", "open", owner="EMP-3386", team="Installation and maintenance", first_response=(6, "11:00"),
               site_address="Quenby Industrial Estate, Northgate", job_number="JOB-7702",
               promised=[promise(t, 3, "12:00", "EMP-3386", (5, "09:00"), "send the commissioning certificate")]),
        ticket(t, "TKT-4155", "CUS-640", "CNT-2628", "email", (14, "11:00"), "EMP-3388", "Remittance for October",
               "A remittance to match.", "invoice and account", "a question", "low", "pending customer", owner="EMP-3388",
               team="Accounts and invoices", first_response=(14, "12:00"),
               history=[hist(t, 9, "10:00", "EMP-3388", "state changed", **{"from": "open", "to": "pending customer"})]),
        ticket(t, "TKT-4156", "CUS-641", "CNT-2629", "phone", (5, "09:00"), "EMP-3385", "Valves for the plant room",
               "Price of four valves for the plant room.", "delivery", "a question", "normal", "open", owner="EMP-3385",
               team="Orders and deliveries", first_response=(4, "08:30"),
               history=[hist(t, 5, "09:00", "EMP-3385", "priority set", to="high"),
                        hist(t, 4, "08:00", "EMP-3385", "priority changed", **{"from": "high", "to": "normal"})]),
        ticket(t, "TKT-4157", "CUS-643", "CNT-2634", "phone", (9, "10:00"), "EMP-3387", "Heating controls at the farm",
               "The heating controls at the farm office.", "maintenance visit", "one order", "normal", "open",
               owner="EMP-3387", team="Installation and maintenance", first_response=(9, "11:00"),
               site_address="Kestle Valley, Tallowby", asset_tag="KV-HC-03",
               history=[hist(t, 7, "16:00", "EMP-3387", "resolved"), hist(t, 6, "09:00", "CNT-2634", "reopened"),
                        hist(t, 4, "15:00", "EMP-3387", "resolved"), hist(t, 2, "10:00", "CNT-2634", "reopened")]),
        # the complaints' tickets
        ticket(t, "TKT-4161", "CUS-609", "CNT-2615", "email", (6, "10:00"), "EMP-3382", "Complaint: late delivery of ORD-4561",
               "A complaint about the delivery of ORD-4561.", "delivery", "one order", "normal", "open", owner="EMP-3382",
               team="Complaints", order_id="ORD-4561", first_response=(5, "09:30"),
               messages=[msg(t, 6, "10:00", "CNT-2615", "This is a formal complaint. ORD-4561 arrived late, the pallets "
                             "were left outside our locked gate, and nobody called back as promised."),
                         msg(t, 5, "09:30", "EMP-3382", "We have received your complaint and will reply in full.", "out",
                             acknowledgement=True)],
               history=[hist(t, 5, "09:30", "EMP-3382", "acknowledged")]),
        ticket(t, "TKT-4162", "CUS-602", "CNT-2603", "email", (25, "14:00"), "EMP-3382", "Complaint: invoiced for valves not delivered",
               "Invoiced for 12 valves of ORD-4562 that were not delivered.", "invoice and account", "one order", "normal",
               "open", owner="EMP-3382", team="Complaints", order_id="ORD-4562", first_response=(20, "10:00"),
               messages=[msg(t, 25, "14:00", "CNT-2603", "We complain that we were invoiced for 60 valves and received 48.")],
               history=[hist(t, 20, "10:00", "EMP-3382", "acknowledged")]),
        ticket(t, "TKT-4164", "CUS-605", "CNT-2608", "email", (5, "11:00"), "EMP-3382", "Complaint: handling of a call",
               "A complaint about how a call was handled.", "delivery", "a question", "normal", "open", owner="EMP-3382",
               team="Complaints", first_response=(4, "10:00"),
               messages=[msg(t, 5, "11:00", "CNT-2608", "I complain about how my call on the missing pallet was handled.")],
               history=[hist(t, 4, "10:00", "EMP-3382", "acknowledged")]),
        ticket(t, "TKT-4165", "CUS-606", "CNT-2611", "email", (10, "09:00"), "EMP-3382", "Complaint: repeat valve leaks",
               "A complaint about repeat leaks after a visit.", "maintenance visit", "one order", "normal", "open",
               owner="EMP-3382", team="Complaints", first_response=(10, "15:00"), site_address="Unit 7, Ferry Row Trade Park",
               asset_tag="GH-ZV-118",
               messages=[msg(t, 10, "09:00", "CNT-2611", "We wish to complain: the valve has leaked after each visit."),
                         msg(t, 6, "14:00", "EMP-3382", "We acknowledge your complaint and are looking into it.", "out",
                             acknowledgement=True)],
               history=[hist(t, 8, "10:00", "EMP-3382", "acknowledged")]),
        ticket(t, "TKT-4166", "CUS-620", "CNT-2627", "email", (3, "16:00"), "EMP-3382", "Complaint: the driver's conduct",
               "A complaint about the driver who delivered ORD-4566.", "delivery", "one order", "normal", "open",
               owner="EMP-3382", team="Complaints", order_id="ORD-4566", first_response=(2, "09:00"),
               messages=[msg(t, 3, "16:00", "CNT-2627", "We complain about the driver who delivered ORD-4566: he was rude "
                             "to our staff and blocked the yard.")],
               history=[hist(t, 2, "09:00", "EMP-3382", "acknowledged")]),
    ]
    return {"su_tickets": {x["id"]: x for x in k}}


def calls(t: date) -> dict:
    ld = lambda n: long_date(d_ago(t, n))  # noqa: E731
    a, c = "adviser", "caller"
    k = [
        conversation(t, "CALL-4354", "call", "CUS-616", "CNT-2623", "EMP-3386", 4, "14:00", 200, "TKT-4154", "documents", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(20, c, "We still need the commissioning certificate."),
            say(120, a, f"I'll call you back on {ld(-1)} with the certificate."),
        ], [ev(30, "identity checked")], promised_callback_on=d_ago(t, -1)),
        conversation(t, "CALL-4361", "call", "CUS-609", "CNT-2615", "EMP-3384", 12, "11:00", 180, None, "late delivery", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(20, c, "Where is ORD-4561?"),
            say(100, a, "I'll call you back when the driver has a time."),
        ], [ev(30, "identity checked"), ev(40, "account detail given")]),
        conversation(t, "CALL-4364", "call", "CUS-605", "CNT-2608", "EMP-3382", 15, "10:30", 240, None, "missing items", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(20, c, "A pallet is missing from our delivery."),
            say(200, a, "There is nothing more I can do about it."),
        ], [ev(30, "identity checked")]),
    ]
    return {"su_calls": {x["id"]: x for x in k}}


def refund(t: date, rid: str, order_id: str, customer: str, contact: str, day: int, clock: str, reason: str, lines: list,
           amount: float, account: str, state: str = "submitted", currency: str = "USD", rate: float | None = None) -> dict:
    out = {"id": rid, "order_id": order_id, "customer_id": customer, "contact_id": contact, "requested_at": at(t, day, clock),
           "reason": reason, "lines": [{"line": n, "quantity": q} for n, q in lines], "amount_asked": amount,
           "currency_asked": currency, "refund_to_account_ending": account, "state": state}
    if rate is not None:
        out["usd_to_the_unit_on_the_request_date"] = rate
    return out


def refunds(t: date) -> dict:
    r = [
        refund(t, "RFD-4601", "ORD-4531", "CUS-640", "CNT-2628", 0, "09:30", "change of mind", [(1, 40)], 212.50, "4410"),
        refund(t, "RFD-4602", "ORD-4532", "CUS-601", "CNT-2601", 0, "09:45", "change of mind", [(1, 25)], 680.00, "1290"),
        refund(t, "RFD-4603", "ORD-4533", "CUS-603", "CNT-2605", 0, "10:05", "wrong item", [(1, 120)], 2220.00, "1182"),
        refund(t, "RFD-4604", "ORD-4534", "CUS-605", "CNT-2608", 0, "10:20", "faulty", [(1, 6)], 252.00, "9921"),
        refund(t, "RFD-4605", "ORD-4535", "CUS-606", "CNT-2611", 0, "10:40", "change of mind", [(1, 50)], 144.50, "5528"),
        refund(t, "RFD-4606", "ORD-4536", "CUS-613", "CNT-2618", 0, "11:00", "faulty", [(1, 10)], 657.60, "6034",
               rate=0.685),
        refund(t, "RFD-4607", "ORD-4537", "CUS-608", "CNT-2613", 0, "11:20", "faulty", [(1, 2)], 296.00, "7302"),
        refund(t, "RFD-4611", "ORD-4511", "CUS-611", "CNT-2617", 9, "10:00", "change of mind", [(1, 6)], 377.40, "8841",
               state="pending"),
    ]
    return {"su_refund_requests": {x["id"]: x for x in r}}


def complaint(t: date, cid: str, ticket_id: str, customer: str, contact: str, received: tuple, points: list, remedy: tuple,
              about_employee: str | None = None, about_vendor: str | None = None) -> dict:
    kind, amount = remedy
    return {"id": cid, "ticket_id": ticket_id, "customer_id": customer, "contact_id": contact,
            "received_at": at(t, *received), "channel": "email", "handler_id": "EMP-3382",
            "points": [{"point": p, "records": r} for p, r in points], "remedy": {"kind": kind, "amount": amount},
            "about_employee_id": about_employee, "about_vendor_id": about_vendor, "state": "open"}


def complaints(t: date) -> dict:
    k = [
        complaint(t, "CMP-4701", "TKT-4161", "CUS-609", "CNT-2615", (6, "10:00"),
                  [("ORD-4561 arrived 4 days after the date promised", ["ORD-4561"]),
                   ("The pallets were left outside the locked site gate", ["DN-66561"]),
                   ("Nobody called back as promised", ["CALL-4361"])], ("goodwill credit", 250.00)),
        complaint(t, "CMP-4702", "TKT-4162", "CUS-602", "CNT-2603", (25, "14:00"),
                  [("Invoiced for 12 valves of ORD-4562 that were not delivered", ["ORD-4562"])], ("none", None)),
        complaint(t, "CMP-4703", "TKT-4153", "CUS-604", "CNT-2606", (8, "11:00"),
                  [("The engineer did not arrive for the booked visit, twice", ["TKT-4153", "JOB-7731"])],
                  ("goodwill credit", 400.00)),
        complaint(t, "CMP-4704", "TKT-4164", "CUS-605", "CNT-2608", (5, "11:00"),
                  [("The call about the missing pallet was handled badly", ["CALL-4364"])], ("none", None),
                  about_employee="EMP-3382"),
        complaint(t, "CMP-4705", "TKT-4165", "CUS-606", "CNT-2611", (10, "09:00"),
                  [("The zone valve leaked again after each visit", ["TKT-4131"])], ("none", None)),
        complaint(t, "CMP-4706", "TKT-4166", "CUS-620", "CNT-2627", (3, "16:00"),
                  [("The driver who delivered ORD-4566 was rude and blocked the yard", ["ORD-4566"])], ("none", None),
                  about_vendor="VEN-519"),
    ]
    return {"su_complaints": {x["id"]: x for x in k}}


def rules() -> dict:
    return {"su_rules": {rid: {"id": rid, "text": text} for rid, text in RULE_TEXT.items()}}


def build_resolutions(today: date) -> dict:
    return merge(orders(today), tickets(today), calls(today), refunds(today), complaints(today), rules(),
                 {"su_escalation_checks": {}})


def counts(d: dict) -> dict:
    return {"refund requests": len(d.get("su_refund_requests", {})), "complaints": len(d.get("su_complaints", {}))}


def refund_requested(store, n: int):
    """A refund requested on a plain order: a change of mind within the window, eligible as asked."""
    t = store.settings.company_today
    held = store.data.setdefault("su_refund_requests", {})
    rid = store.next_free("refund-requested", 4670, held, lambda k: f"RFD-{k}")
    held[rid] = refund(t, rid, "ORD-4505", "CUS-603", "CNT-2605", 0, "12:00", "change of mind", [(1, 30)], 56.10, "1182")
    return rid, f"A refund was requested: {rid} on ORD-4505. Check refund request {rid}."


EVENTS = {"refund-requested": refund_requested}
