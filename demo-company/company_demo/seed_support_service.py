"""Seed of the support system, group 4: the service desk's six later agents, each with records of its own.

- Service Level Breach Review: the end-of-day queues of five days, each holding the tickets QTK-47xx open at the close of
  that day with their team, priority, opening time and first response, and the rules SLB-1 to SLB-6.
- Repeat Contact Analysis: the contact log CLG-48xx of the four months before the company's month, each contact with its
  customer, channel, time, the matter it was about (CMR-48xx) and the reason recorded when the customer came back, and the
  rules RPC-1 to RPC-6.
- Goodwill Credit Check: goodwill credits GWC-48xx, those proposed and waiting and those given before, each with its
  customer, amount, reason, ticket and who proposed it, and the goodwill rules GW-1 to GW-6.
- Vulnerable Customer Flag Review: conversations CNV-49xx with their lines, the vulnerability indicators VI-1 to VI-6 with
  the handling step of each, the flags on file VFL-49xx, and the rules VF-1 to VF-6.
- Macro and Template Audit: template sets TPS-495x, each with its reply templates TPL-49xx, the policy values each
  template quotes and the day it was last reviewed; the current policy values PV-1 to PV-5; and the rules TPA-1 to TPA-6.
- Handover Note Preparation: handovers HND-496x from one adviser to another at a set time, each with the items HNI-49xx
  handed over, their state, the time each is due and the last contact with the customer; and the rules HN-1 to HN-6.

Every date and time is built from the company date with at(today, days_ago, "HH:MM"); nothing here is a fixed date. No
record of this group is a ticket of su_tickets, so no count, load or list of the other parts changes.
"""

from __future__ import annotations

from datetime import date, datetime

from .seed_common import at, d_ago

RULE_TEXT = {
    "SLB-1": "The review reads the open queue the ticketing system recorded at the close of the day named: every ticket "
             "open at that close, with its customer, team, priority, opening time and first response.",
    "SLB-2": "The first response is due by SV-1 at the ticket's priority, from the time the ticket was opened. A first "
             "response recorded at or before the time due is within; one recorded after it is breached; none recorded, with "
             "the time due on a date before the day reviewed, is breached.",
    "SLB-3": "The resolution is due by SV-2 at the ticket's priority, from the time the ticket was opened. A ticket in the "
             "queue is not resolved: its resolution due on a date before the day reviewed is breached.",
    "SLB-4": "A target neither met nor breached whose time due falls on the day reviewed or on the next calendar day is "
             "about to breach. A time due two or more calendar days after the day reviewed is within.",
    "SLB-5": "A ticket with no priority recorded has no target, so its targets cannot be told.",
    "SLB-6": "One row for each ticket of the queue, in the order of the ticket ids. A ticket is marked by the worse of its "
             "two targets: breached, then about to breach, then within.",
}

RULE_TEXT.update({
    "RPC-1": "The analysis reads every contact the service desk logged in the month named (calls, emails, chats and web "
             "forms), once the month has ended.",
    "RPC-2": "A contact is a repeat when the same customer made an earlier contact on the same matter within the 7 calendar "
             "days before it, 7 days included. A contact 8 or more days after the one before on the matter is not a repeat.",
    "RPC-3": "The reason a customer came back is the reason the adviser recorded on the repeat contact. Where none is "
             "recorded, the row says so.",
    "RPC-4": "The repeat rate is the repeat contacts as a share of all the contacts of the month, as a percentage to one "
             "decimal, rounded half up. The target is 10.0% or less: a rate exactly at 10.0% is within it.",
    "RPC-5": "A contact with no matter recorded cannot be matched to another, so it cannot be told whether it is a repeat.",
    "RPC-6": "The rows go in this order: the month's repeat rate; each customer and matter with a repeat, in the order of "
             "its first contact; each contact with no matter.",
})

RULE_TEXT.update({
    "GW-1": "A goodwill credit may be proposed by a customer service adviser up to and including USD 250.00 and by a team "
            "leader up to and including USD 1,000.00. Above USD 1,000.00 only the customer service lead may propose it.",
    "GW-2": "The goodwill credits given to a customer on the day a credit is proposed and in the 365 calendar days "
            "before it, with the credit proposed, come to at most USD 1,500.00. Exactly USD 1,500.00 is within the limit. A "
            "credit given 366 or more days before is not counted.",
    "GW-3": "A goodwill credit is given for one of these reasons: a late delivery, a missed visit, a service failure, "
            "damage in delivery. The rules hold nothing on another reason, so it cannot be told.",
    "GW-4": "The credit names the ticket on which the failure is recorded, and the ticket is held for the same customer. "
            "A credit that names no ticket cannot be told.",
    "GW-5": "The team leader approves a goodwill credit within the limits; the customer service lead decides one over a "
            "limit. Nothing is credited until one of them approves it in the finance system.",
    "GW-6": "The rows go in this order: the proposer's limit, the customer's goodwill in 365 days, the reason, the ticket.",
})

RULE_TEXT.update({
    "VF-1": "A flag is proposed only on what the customer, or a person speaking for the customer, said in the conversation, "
            "and each indicator rests on the line that holds it. An adviser's line is never the ground for a flag.",
    "VF-2": "The indicators are VI-1 to VI-6. Each indicator found brings its handling step into the handling note, word for "
            "word.",
    "VF-3": "An indicator of VI-6, a risk of harm to the customer, is urgent: the customer service lead is told the same day.",
    "VF-4": "Where a flag is already on file for the customer, no second flag is proposed: the indicators found go to the "
            "customer service lead to review against the flag held.",
    "VF-5": "A conversation with a part not recorded cannot be read whole: whether an indicator was said in that part cannot "
            "be told.",
    "VF-6": "The customer service lead decides whether a flag is set. No one else sets one, and the customer is never told "
            "of a flag by this review.",
})

RULE_TEXT.update({
    "TPA-1": "Each policy value a template quotes is checked against the policy value in force on the company date. A "
             "value that is not the one in force is out of date.",
    "TPA-2": "A template is reviewed at least every 180 calendar days. A template last reviewed 180 days or fewer before "
             "the company date is current on review; 181 days or more, its review is due.",
    "TPA-3": "A template that quotes a policy the policy list does not hold, or that has no review recorded, cannot be told.",
    "TPA-4": "A value changed in the policy list after the template was last reviewed is not by itself out of date: only "
             "a quoted value that differs from the one in force is.",
    "TPA-5": "Each template takes the worst of its checks, in this order: cannot tell, out of date, review due, current.",
    "TPA-6": "The service quality lead decides each change to a template. The audit changes no template.",
})

RULE_TEXT.update({
    "HN-1": "The handover lists every item the adviser handing over holds at the handover time, in the order of the time due.",
    "HN-2": "An item resolved before the handover time is done.",
    "HN-3": "An open item due at or before the handover time is overdue; one due after it is open.",
    "HN-4": "An item waiting on the customer is waiting on customer, whatever its time due: the time due starts again when "
            "the customer answers.",
    "HN-5": "An open item with no time due recorded cannot be told.",
    "HN-6": "The adviser taking over works the items in the proposal's order; the team leader decides any change of owner. "
            "The note changes no item.",
})

# day of the queue (days before the company date) -> its tickets:
# (ticket, customer, team, priority, opened (days before, clock), first response (days before, clock) or None)
QUEUES = {
    7: [("QTK-4701", "CUS-601", "Orders and deliveries", "normal", (7, "08:00"), (7, "10:00")),
        ("QTK-4702", "CUS-605", "Accounts and invoices", "low", (8, "14:00"), (7, "09:00")),
        ("QTK-4703", "CUS-611", "Installation and maintenance", "high", (10, "10:00"), (10, "12:30"))],
    6: [("QTK-4711", "CUS-602", "Orders and deliveries", "normal", (8, "15:00"), None),
        ("QTK-4712", "CUS-604", "Installation and maintenance", "urgent", (6, "08:00"), (6, "09:30")),
        ("QTK-4713", "CUS-616", "Returns and refunds", "high", (7, "09:00"), (7, "18:00"))],
    5: [("QTK-4721", "CUS-603", "Returns and refunds", "normal", (16, "09:00"), (16, "15:00")),
        ("QTK-4722", "CUS-617", "Orders and deliveries", "high", (9, "11:00"), (9, "13:00")),
        ("QTK-4723", "CUS-620", "Accounts and invoices", "low", (5, "10:00"), None)],
    4: [("QTK-4731", "CUS-606", "Orders and deliveries", "normal", (5, "16:00"), None),
        ("QTK-4732", "CUS-608", "Installation and maintenance", "normal", (10, "09:00"), (10, "11:00"))],
    3: [("QTK-4741", "CUS-609", "Accounts and invoices", None, (3, "08:30"), None),
        ("QTK-4742", "CUS-615", "Orders and deliveries", "normal", (4, "10:00"), (4, "12:00"))],
}


def queues(today: date) -> dict:
    out = {}
    for back, lines in QUEUES.items():
        day = d_ago(today, back)
        out[day] = {"id": day, "closed_at": at(today, back, "18:00"),
                    "tickets": [{"id": tid, "customer_id": cus, "team": team, "priority": pri,
                                 "opened_at": at(today, *opened), "first_response_at": at(today, *fr) if fr else None,
                                 "state": "open"} for tid, cus, team, pri, opened, fr in lines]}
    return {"su_queue_days": out}


# months before the company's month -> its contacts:
# (contact, customer, channel, day of the month, clock, matter or None, what the matter is about, reason recorded or None)
CONTACTS = {
    4: [("CLG-4801", "CUS-601", "call", 2, "09:00", "CMR-4801", "a short delivery", None),
        ("CLG-4802", "CUS-602", "email", 3, "11:15", "CMR-4802", "a copy invoice", None),
        ("CLG-4803", "CUS-603", "chat", 6, "14:30", "CMR-4803", "a delivery slot", None),
        ("CLG-4804", "CUS-601", "call", 10, "09:30", "CMR-4801", "a short delivery", "no update given"),
        ("CLG-4805", "CUS-605", "web form", 14, "08:45", "CMR-4805", "a returns label", None),
        ("CLG-4806", "CUS-606", "call", 20, "16:00", "CMR-4806", "a maintenance visit date", None),
        ("CLG-4807", "CUS-608", "email", 23, "10:10", "CMR-4807", "a statement", None),
        ("CLG-4808", "CUS-609", "chat", 28, "13:20", "CMR-4808", "a price on a quote", None)],
    3: [("CLG-4811", "CUS-602", "call", 1, "09:00", "CMR-4811", "a delivery address", None),
        ("CLG-4812", "CUS-603", "email", 3, "10:30", "CMR-4812", "a credit note", None),
        ("CLG-4813", "CUS-611", "call", 5, "10:00", "CMR-4813", "a part delivery not completed", None),
        ("CLG-4814", "CUS-605", "chat", 7, "15:45", "CMR-4814", "a warranty registration", None),
        ("CLG-4815", "CUS-606", "web form", 9, "08:30", "CMR-4815", "an installation booking", None),
        ("CLG-4816", "CUS-611", "email", 12, "11:00", "CMR-4813", "a part delivery not completed",
         "a promised call back was not made"),
        ("CLG-4817", "CUS-615", "call", 18, "14:00", "CMR-4817", "a damaged pallet", None),
        ("CLG-4818", "CUS-616", "email", 21, "09:40", "CMR-4818", "an account opening", None),
        ("CLG-4819", "CUS-617", "chat", 25, "12:00", "CMR-4819", "a delivery note", None),
        ("CLG-4820", "CUS-620", "call", 28, "16:30", "CMR-4820", "a returns collection", None)],
    2: [("CLG-4821", "CUS-616", "call", 2, "09:15", "CMR-4821", "a leaking valve after a visit", None),
        ("CLG-4822", "CUS-616", "call", 4, "10:00", "CMR-4821", "a leaking valve after a visit", "no update given"),
        ("CLG-4823", "CUS-601", "email", 7, "11:30", "CMR-4823", "a missing delivery note", None),
        ("CLG-4824", "CUS-616", "chat", 9, "14:45", "CMR-4821", "a leaking valve after a visit", "the fix did not work"),
        ("CLG-4825", "CUS-617", "call", 15, "08:50", "CMR-4825", "a refund not received", None),
        ("CLG-4826", "CUS-617", "email", 16, "13:10", "CMR-4825", "a refund not received", None),
        ("CLG-4827", "CUS-603", "web form", 19, "10:00", "CMR-4827", "a trade account limit", None),
        ("CLG-4828", "CUS-605", "call", 22, "15:20", "CMR-4828", "a collection time", None),
        ("CLG-4829", "CUS-608", "email", 26, "09:05", "CMR-4829", "an invoice query", None),
        ("CLG-4830", "CUS-609", "chat", 27, "12:40", "CMR-4830", "a price list", None)],
    1: [("CLG-4831", "CUS-602", "call", 2, "09:20", "CMR-4831", "a delivery time", None),
        ("CLG-4832", "CUS-604", "email", 6, "10:45", "CMR-4832", "a site survey", None),
        ("CLG-4833", "CUS-606", "chat", 9, "13:00", None, None, None),
        ("CLG-4834", "CUS-611", "call", 13, "11:10", "CMR-4834", "a commissioning certificate", None),
        ("CLG-4835", "CUS-615", "web form", 17, "08:15", "CMR-4835", "a returns label", None),
        ("CLG-4836", "CUS-618", "email", 21, "14:25", "CMR-4836", "a statement", None),
        ("CLG-4837", "CUS-620", "call", 24, "16:40", "CMR-4837", "a delivery slot", None),
        ("CLG-4838", "CUS-601", "chat", 28, "10:30", "CMR-4838", "a price on a quote", None)],
}


def month_back(today: date, back: int) -> tuple[int, int]:
    """The year and month that are back months before the company's month."""
    n = today.year * 12 + today.month - 1 - back
    return n // 12, n % 12 + 1


def contact_log(today: date) -> dict:
    out = {}
    for back, lines in CONTACTS.items():
        y, m = month_back(today, back)
        for cid, cus, channel, day, clock, matter, about, reason in lines:
            hour, minute = clock.split(":")
            out[cid] = {"id": cid, "customer_id": cus, "channel": channel,
                        "at": datetime(y, m, day, int(hour), int(minute)).isoformat(timespec="minutes"),
                        "matter": matter, "matter_about": about, "reason_recorded": reason}
    return {"su_contact_log": out}


GOODWILL_REASONS = ("a late delivery", "a missed visit", "a service failure", "damage in delivery")
# (credit, customer, USD, reason, ticket or None, proposed by, days before the company date, state)
GOODWILL = [
    ("GWC-4841", "CUS-602", 300.00, "a late delivery", "TKT-4116", "EMP-3385", 100, "given"),
    ("GWC-4851", "CUS-602", 150.00, "a late delivery", "TKT-4101", "EMP-3384", 0, "proposed"),
    ("GWC-4852", "CUS-605", 400.00, "a missed visit", "TKT-4103", "EMP-3385", 0, "proposed"),
    ("GWC-4840", "CUS-616", 800.00, "a service failure", "TKT-4104", "EMP-3380", 366, "given"),
    ("GWC-4843", "CUS-616", 900.00, "a service failure", "TKT-4104", "EMP-3380", 201, "given"),
    ("GWC-4844", "CUS-616", 400.00, "damage in delivery", "TKT-4104", "EMP-3384", 41, "given"),
    ("GWC-4853", "CUS-616", 300.00, "a service failure", "TKT-4104", "EMP-3380", 0, "proposed"),
    ("GWC-4845", "CUS-601", 1250.00, "a late delivery", "TKT-4118", "EMP-3380", 30, "given"),
    ("GWC-4854", "CUS-601", 250.00, "a late delivery", "TKT-4118", "EMP-3384", 0, "proposed"),
    ("GWC-4855", "CUS-603", 120.00, "damage in delivery", None, "EMP-3391", 0, "proposed"),
    ("GWC-4856", "CUS-620", 200.00, "the customer's long custom", "TKT-4102", "EMP-3384", 0, "proposed"),
]


def goodwill(today: date) -> dict:
    out = {}
    for gid, cus, usd, reason, ticket_id, by, back, state in GOODWILL:
        out[gid] = {"id": gid, "customer_id": cus, "amount": usd, "currency": "USD", "reason": reason,
                    "ticket_id": ticket_id, "proposed_by": by, "proposed_on": d_ago(today, back), "state": state,
                    "given_on": d_ago(today, back) if state == "given" else None}
    return {"su_goodwill_credits": out}


# The vulnerability indicators: id, name, what it means, the handling step.
INDICATORS = [
    ("VI-1", "bereavement", "the customer says someone close to them has died",
     "Offer to deal with a person the customer names, and do not ask the customer to tell the account of the death again."),
    ("VI-2", "serious illness or disability", "the customer says they, or the person they speak for, have a serious "
     "illness, an injury or a disability that affects how they deal with the company",
     "Offer the channel the customer finds easiest and allow more time on each contact."),
    ("VI-3", "financial hardship", "the customer says they cannot pay, or that money is short because of their own "
     "circumstances", "Refer the account to the accounts team leader for a payment plan, and pause reminder letters while "
     "it is agreed."),
    ("VI-4", "difficulty understanding", "the customer says they do not follow what is being said or written, or asks for "
     "it to be put more simply", "Use plain words, confirm each point in writing and check understanding before the "
     "contact ends."),
    ("VI-5", "a person speaking for the customer", "someone other than the customer's contact speaks for the customer "
     "because the customer cannot", "Record the person's name and the customer's consent before any account detail is "
     "shared with them."),
    ("VI-6", "a risk of harm to the customer", "the customer says something that suggests they may come to harm",
     "Tell the customer service lead the same day."),
]


def conversations(today: date) -> dict:
    a = "adviser"
    convs = [
        ("CNV-4901", "call", "CUS-640", "Esme Varley", 3, "09:10", 250, None, [
            (0, "customer", "Hello, it's Esme Varley at Hartlegate Fabrications. I'm checking when our steel brackets arrive."),
            (12, a, "Thank you. I can see the order; it is booked for delivery on the date on the order."),
            (30, "customer", "Good. Can the driver call the workshop twenty minutes before he arrives?"),
            (41, a, "Yes, I will add that note to the delivery."),
            (55, "customer", "Lovely, that is all I needed. Thank you."),
        ]),
        ("CNV-4902", "call", "CUS-643", "Morag Elwin", 3, "10:15", 400, None, [
            (0, "customer", "It's Morag Elwin from Kestle Valley Farms, about the invoice for the trough valves."),
            (15, a, "Of course. How can I help with it?"),
            (24, "customer", "My husband died in September, and I'm running the farm on my own now."),
            (40, a, "I'm very sorry for your loss."),
            (52, "customer", "Money is very tight until the harvest is paid. I can't pay this invoice this month."),
            (75, a, "Thank you for telling me. I will pass that to our accounts team."),
            (90, "customer", "Thank you. I just need a few more weeks."),
        ]),
        ("CNV-4903", "call", "CUS-620", "Dafydd Pryor", 2, "14:00", 360, None, [
            (0, "third party", "Hello, I'm Carys, Dafydd Pryor's daughter. He's here with me but he asked me to speak for him."),
            (14, a, "Thank you, Carys. What is the call about?"),
            (22, "third party", "The returns collection for the store. He wants it moved to a later date."),
            (40, "customer", "Sorry, I don't follow all these collection numbers. Can you say it more simply?"),
            (55, a, "Of course. We will collect the goods on the new date, in the morning."),
            (70, "customer", "The new date. Good, thank you."),
        ]),
        ("CNV-4904", "chat", "CUS-643", "Morag Elwin", 1, "21:40", 540, None, [
            (0, "customer", "The bank has stopped my overdraft and the payment plan letter came today."),
            (40, a, "Thank you for letting us know. The accounts team will call you about the plan."),
            (95, "customer", "I can't see a way out of this. Some nights I think everyone would be better off without me."),
            (130, a, "Thank you for telling me. I am going to make sure someone speaks to you today."),
        ]),
        ("CNV-4905", "call", "CUS-641", "Gideon Hale", 2, "11:30", 300, None, [
            (0, "customer", "Gideon Hale at Marrowby Heating. Your emails come in such small print."),
            (10, a, "I'm sorry about that. How can I help?"),
            (18, "customer", "My eyesight is going, and I can't read the statements you send any more."),
            (35, a, "I understand. We can send them in large print or call you instead."),
            (50, "customer", "A call would be better, thank you."),
        ]),
        ("CNV-4906", "call", "CUS-642", "Perrin Blythe", 1, "15:05", 420, (90, 120), [
            (0, "customer", "Perrin Blythe at Saltrigg Property. I'm calling about the boiler service at Linden Court."),
            (20, a, "Thank you. Before we go on, the call recording will pause while I take some details."),
            (215, a, "The recording is back on. I have booked the engineer for the first free date."),
            (230, "customer", "Thank you, that date is fine."),
        ]),
    ]
    out = {}
    for cid, channel, cus, contact, back, clock, seconds, gap, lines in convs:
        start = at(today, back, clock)
        out[cid] = {"id": cid, "channel": channel, "customer_id": cus, "contact_name": contact, "started_at": start,
                    "length_seconds": seconds,
                    "recording_gap": {"from_second": gap[0], "seconds": gap[1]} if gap else None,
                    "lines": [{"line": i + 1, "at_second": sec, "speaker": who, "text": text}
                              for i, (sec, who, text) in enumerate(lines)]}
    flags = {"VFL-4905": {"id": "VFL-4905", "customer_id": "CUS-641", "indicators": ["VI-2"], "set_on": d_ago(today, 60),
                          "set_by": "EMP-3043", "note": "Offer the channel the customer finds easiest."}}
    indicators = {i: {"id": i, "name": n, "means": m, "handling_step": h} for i, n, m, h in INDICATORS}
    return {"su_service_conversations": out, "su_vulnerability_flags": flags, "su_vulnerability_indicators": indicators}


# The policy values in force (PV-1 is RF-2's, PV-2 SV-1's, PV-3 GW-1's, PV-5 CM-1's): id, what, value, the day it took effect (days before the company date), the value before.
POLICIES = [
    ("PV-1", "the refund window", "30 days from delivery", 60, "28 days from delivery"),
    ("PV-2", "the first response time for an urgent ticket", "2 hours", 400, None),
    ("PV-3", "an adviser's goodwill limit", "USD 250.00", 400, None),
    ("PV-4", "the returns collection time", "5 working days", 400, None),
    ("PV-5", "the complaint acknowledgement time", "3 calendar days", 20, "3 working days"),
]
# (set, name, [(template, title, [(policy, value quoted)], days since last review or None)])
TEMPLATE_SETS = [
    ("TPS-4951", "Refund replies", [
        ("TPL-4901", "Refund accepted", [("PV-1", "28 days from delivery")], 200),
        ("TPL-4902", "Refund outside the window", [("PV-1", "30 days from delivery")], 20)]),
    ("TPS-4952", "Service level replies", [
        ("TPL-4911", "Urgent ticket received", [("PV-2", "2 hours")], 180),
        ("TPL-4912", "Urgent ticket chased", [("PV-2", "2 hours")], 181)]),
    ("TPS-4953", "Goodwill replies", [
        ("TPL-4921", "Goodwill offered", [("PV-3", "USD 250.00")], 30),
        ("TPL-4922", "Loyalty discount offered", [("PV-9", "10% off the next order")], 30)]),
    ("TPS-4954", "Returns and complaint replies", [
        ("TPL-4931", "Return collection booked", [("PV-4", "5 working days")], 45),
        ("TPL-4932", "Complaint received", [("PV-5", "3 calendar days")], 50)]),
    ("TPS-4955", "Delivery replies", [
        ("TPL-4941", "Delivery booked", [], 90),
        ("TPL-4942", "Delivery missed", [("PV-4", "5 working days")], None)]),
]


def templates(today: date) -> dict:
    policies = {pid: {"id": pid, "what": what, "value": value, "in_force_from": d_ago(today, back), "value_before": before}
                for pid, what, value, back, before in POLICIES}
    sets = {}
    for sid, name, items in TEMPLATE_SETS:
        sets[sid] = {"id": sid, "name": name, "owner": "EMP-3389",
                     "templates": [{"id": tid, "title": title,
                                    "quotes": [{"policy": pid, "value": value} for pid, value in quotes],
                                    "last_reviewed": d_ago(today, back) if back is not None else None}
                                   for tid, title, quotes, back in items]}
    return {"su_policy_values": policies, "su_template_sets": sets}


# (handover, from, to, days before the company date, clock, [(item, subject, customer, state, due (days back, clock) or
# None, last contact (days back, clock) or None)])
HANDOVERS = [
    ("HND-4961", "EMP-3384", "EMP-3385", 5, "17:00", [
        ("HNI-4901", "Delivery date confirmed for ORD-4502", "CUS-602", "resolved", (5, "11:00"), (5, "10:40")),
        ("HNI-4902", "Credit note sent for a damaged bracket", "CUS-620", "resolved", (5, "16:00"), (5, "15:20"))]),
    ("HND-4962", "EMP-3386", "EMP-3387", 4, "17:00", [
        ("HNI-4911", "Engineer visit to be booked", "CUS-616", "open", (4, "17:00"), (4, "09:15")),
        ("HNI-4912", "Boiler part to be ordered", "CUS-642", "open", (4, "17:01"), (4, "12:30")),
        ("HNI-4913", "Visit report to be sent", "CUS-641", "resolved", (4, "12:00"), (4, "11:55"))]),
    ("HND-4963", "EMP-3385", "EMP-3384", 3, "17:30", [
        ("HNI-4921", "Missing pallet traced", "CUS-605", "open", (2, "12:00"), (3, "14:10")),
        ("HNI-4922", "Photos of the damage asked for", "CUS-603", "waiting on customer", (3, "10:00"), (3, "09:00"))]),
    ("HND-4964", "EMP-3391", "EMP-3388", 2, "16:30", [
        ("HNI-4931", "Return collection to be rebooked", "CUS-620", "open", None, (2, "15:45")),
        ("HNI-4932", "Refund to be confirmed", "CUS-601", "open", (1, "12:00"), (2, "11:00"))]),
    ("HND-4965", "EMP-3388", "EMP-3391", 1, "17:00", [
        ("HNI-4941", "Statement copy asked for", "CUS-640", "waiting on customer", (2, "09:00"), (3, "16:00"))]),
]


def handovers(today: date) -> dict:
    out = {}
    for hid, by, to, back, clock, items in HANDOVERS:
        out[hid] = {"id": hid, "from_employee": by, "to_employee": to, "handover_at": at(today, back, clock),
                    "items": [{"id": iid, "subject": subj, "customer_id": cus, "state": state,
                               "due_at": at(today, *due) if due else None,
                               "last_contact_at": at(today, *last) if last else None}
                              for iid, subj, cus, state, due, last in items]}
    return {"su_handovers": out}


def rules() -> dict:
    return {"su_rules": {rid: {"id": rid, "text": text} for rid, text in RULE_TEXT.items()}}


def build_service(today: date) -> dict:
    out = {**queues(today), **contact_log(today), **goodwill(today), **conversations(today), **templates(today), **handovers(today), **rules(), "su_breach_reviews": {}, "su_repeat_analyses": {}}
    return out


def counts(d: dict) -> dict:
    return {"end-of-day queues": len(d.get("su_queue_days", {})), "contacts logged": len(d.get("su_contact_log", {})),
            "goodwill credits": len(d.get("su_goodwill_credits", {})),
            "conversations for a flag review": len(d.get("su_service_conversations", {})),
            "template sets": len(d.get("su_template_sets", {})),
            "handovers": len(d.get("su_handovers", {}))}


EVENTS: dict = {}
