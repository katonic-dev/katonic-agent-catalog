"""Seed of the support system, group 3 (customer-service/spec/03-quality-and-knowledge.md): the quality and knowledge desk.

The help centre articles KB-1 to KB-40 (KB-38 a draft not published; KB-36, KB-37, KB-39 and KB-40 held by their title
only), the contact topics TP-1 to TP-20, the chats CHT-4401 to CHT-4405 and the calls CALL-4311 and CALL-4312 with their
tickets TKT-4191 to TKT-4196, the weekly review samples, the plain contacts coded to topics in August, September and
October (EML-4211 upward, CHT-4411 upward), the survey comments FBK-4801 upward with the themes FT-1 to FT-6, and the rules
QR-, KG- and FB-. The articles that restate a rule copy it word for word, as the system serves it.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at, d_ago
from .seed_support_common import conversation, email, ev, merge, promise, say, ticket
from .seed_support_contacts import PROFILES
from .seed_support_contacts import RULE_TEXT as RULES_1
from .seed_support_resolutions import RULE_TEXT as RULES_2

RULE_TEXT = {
    "QR-1": "The customer's identity is checked before the first account detail is given. No account detail given: does not apply.",
    "QR-2": "The reason for the contact is recorded as a wrap-up code.",
    "QR-3": "Each help article sent is current (published and reviewed within the 365 calendar days up to and including the company's date). None sent: does not apply.",
    "QR-4": "Each commitment the adviser makes (a line holding \"I will\", \"I'll\", \"we will\" or \"we'll\") has a follow-up recorded on the ticket from the conversation.",
    "QR-5": "A refund, credit or replacement promised has its record on the order. None held: a control point.",
    "QR-6": "Each hold on a call is at most 180 seconds (180 included). A chat has no hold: does not apply.",
    "QR-7": "The adviser gives the customer the ticket's id before the conversation ends.",
    "QR-8": "A wrap-up code of resolved while the linked ticket is still open: the records disagree.",
    "QR-9": "The rules hold nothing on reviewing a conversation the customer asked not to be kept; the system says so. The week's sample counts the gaps by step (QR-1 to QR-7) and by topic, and names no adviser.",
    "KG-1": "A topic asked in the month that no published article covers is a gap when asked 3 or more times in the month (3 included); fewer is below the threshold, named and not a gap.",
    "KG-2": "Each gap names up to three example contacts, earliest first.",
    "KG-3": "A topic whose covering article was last reviewed more than 365 calendar days before the company's date: review due.",
    "KG-4": "A topic covered only by a draft not yet published: draft held.",
    "KG-5": "Two published articles covering a topic that state different figures for the same thing: the records disagree, each figure after its article.",
    "KG-6": "The rules hold nothing on contacts coded \"Other\" (TP-20); the system counts them and says so.",
    "KG-7": "The topics covered by a current article are counted in one row.",
    "KG-8": "A month that has not ended: the set reply, and nothing is saved.",
    "KG-9": "The rows go in this order: the topics answered, then each topic by its number.",
    "FB-1": "A comment counts in every theme whose words it holds; a comment holding none has no theme.",
    "FB-2": "A theme with 5 or more comments in the month is reported (5 included); fewer is below the threshold.",
    "FB-3": "Each theme gives its count, its share of the month's comments in English, its average score and the month before's count and average. An average that moved by 1.00 point or more either way (1.00 included) is named as moved.",
    "FB-4": "Every name of a contact or an employee the company holds is replaced with \"[name removed]\", and every email address or phone number with \"[removed]\". No comment is quoted with a name.",
    "FB-5": "A comment holding complaint, complain or complaining is named for the complaints handler, and still counts in its themes.",
    "FB-6": "The rules hold nothing on a comment not in English (the survey records its language); it is counted apart, in no theme, and the system says so.",
    "FB-7": "A month that has not ended: the set reply, and nothing is saved.",
    "FB-8": "The themes: FT-1 delivery timing (late, delay, delayed, waiting), FT-2 delivery handling (driver, gate, unloaded, pallet), FT-3 product quality (leak, leaking, cracked, faulty, broken), FT-4 adviser help (helpful, friendly, rude, polite), FT-5 getting through (hold, queue, callback, phone), FT-6 invoices (invoice, billing, credit).",
    "FB-9": "The rows go in this order: each theme by its number, no theme, names removed, for the complaints handler, not in English.",
}

THEMES = [("FT-1", "delivery timing", ["late", "delay", "delayed", "waiting"]),
          ("FT-2", "delivery handling", ["driver", "gate", "unloaded", "pallet"]),
          ("FT-3", "product quality", ["leak", "leaking", "cracked", "faulty", "broken"]),
          ("FT-4", "adviser help", ["helpful", "friendly", "rude", "polite"]),
          ("FT-5", "getting through", ["hold", "queue", "callback", "phone"]),
          ("FT-6", "invoices", ["invoice", "billing", "credit"])]

TOPICS = [("TP-1", "Delivery days"), ("TP-2", "Part deliveries"), ("TP-3", "Missing or short items"),
          ("TP-4", "Tracking a delivery"), ("TP-5", "Damaged in delivery"), ("TP-6", "Wrong items delivered"),
          ("TP-7", "Returns for a change of mind"), ("TP-8", "Warranty"), ("TP-9", "Registering a valve warranty"),
          ("TP-10", "Invoices and statements"), ("TP-11", "Paying an invoice"), ("TP-12", "Pressure testing press-fit joints"),
          ("TP-13", "Using fittings with plastic pipe"), ("TP-14", "Delivery to a locked site out of hours"),
          ("TP-15", "Booking a maintenance visit online"), ("TP-16", "Booking an installation"),
          ("TP-17", "Maintenance visits"), ("TP-18", "Making a complaint"), ("TP-19", "Account contacts"), ("TP-20", "Other")]

TITLE_ONLY = "This article is held by its title only. It gives no rule and answers no question."
ALL_RULES = {**RULES_1, **RULES_2, **RULE_TEXT}


def restating(lead: str, ids: list[str]) -> str:
    return lead + " In the words of the service rules: " + " ".join(f"{rid}: {ALL_RULES[rid]}" for rid in ids)


# (id, title, topics, days since reviewed, published, text, restates, figures)
def articles_table() -> list[tuple]:
    return [
        ("KB-1", "About our help centre", [], 40, True, "These articles answer general questions about ordering, delivery, returns, warranty, invoices, installation, maintenance and complaints. A question about your own account, order or ticket is answered by an adviser.", [], []),
        ("KB-2", "Who to contact and when", [], 40, True, "Write to orders@tarnwell-group.example about an order or a delivery, to service@tarnwell-group.example about installation and maintenance, and to accounts@tarnwell-group.example about invoices and payments. The service desk answers by phone and chat on working days from 08:00 to 18:00.", [], []),
        ("KB-3", "Opening a ticket", [], 90, True, "Use the web form, email or phone. Give your account name, the order number where there is one, and a photo where goods are damaged or faulty. Each ticket has its own number beginning TKT; keep it for every contact about the same matter.", [], []),
        ("KB-4", "Placing an order", [], 120, True, "Trade customers order through their account manager, by email to the orders mailbox or on the trade website. An order is confirmed with its promised delivery date.", [], []),
        ("KB-5", "Delivery days by area", ["TP-1"], 45, True, "Tarnwell Distribution delivers from Ferry Row. Ferry Row and Port Ilvane are served every working day; Northgate and Marlow Reach on two set days a week; Tallowby and the farms around it once a week. The promised date is on your order confirmation.", [], [{"what": "deliveries to Ferry Row and Port Ilvane", "figure": "every working day"}]),
        ("KB-6", "Part deliveries", ["TP-2"], 365, True, "Where part of an order is not in stock, the rest is delivered and the balance follows. The order confirmation is updated with the date promised for the balance, and the delivery note shows what was delivered.", [], []),
        ("KB-7", "Missing or short items on a delivery", ["TP-3"], 100, True, "Check the delivery against the delivery note and tell us within 2 working days of delivery about anything missing or short. Give the order number and the delivery note number.", [], [{"what": "telling us of a short delivery", "figure": "2 working days"}]),
        ("KB-8", "How quickly we reply", [], 80, True, restating("We aim to answer every ticket within these times, counted from the time the ticket is opened.", ["SV-1", "SV-2"]), ["SV-1", "SV-2"], []),
        ("KB-9", "Tracking a delivery", ["TP-4"], 150, True, "On the day of delivery the driver's round is shown on the trade website from 07:00. A delivery that has not arrived by 17:00 can be asked about by phone.", [], []),
        ("KB-10", "Delivery to site: access and unloading", [], 200, True, "Our drivers unload at ground level where a vehicle can reach. Tell us of a gate code, a narrow road or a time limit when you order. Goods left at your request are left at your risk.", [], []),
        ("KB-11", "Damaged in delivery", ["TP-5"], 130, True, "Note any damage on the delivery note before you sign, take a photo, and tell us within 2 working days. We replace goods damaged in delivery.", [], []),
        ("KB-12", "Returning goods you no longer need", ["TP-7"], 60, True, restating("You may return goods you no longer need, unused and in their packing.", ["RF-2", "RF-5", "RF-6"]), ["RF-2", "RF-5", "RF-6"], [{"what": "return window for a change of mind", "figure": "30 calendar days"}]),
        ("KB-13", "Wrong items delivered", ["TP-6"], 110, True, "If we delivered an item other than the one you ordered, tell us within 2 working days. We collect it and deliver the right item, with no charge.", [], []),
        ("KB-14", "Refunds: how and when they are paid", [], 70, True, restating("A refund is paid once it is approved, to the account your payment came from.", ["RF-1", "RF-8"]), ["RF-1", "RF-8"], []),
        ("KB-15", "Warranty on fittings, valves and brackets", ["TP-8"], 50, True, restating("Our goods carry a warranty against faults from the date of delivery.", ["RF-3"]), ["RF-3"], [{"what": "warranty on valves", "figure": "12 months"}]),
        ("KB-16", "Registering a valve warranty", ["TP-9"], 400, True, "Register a valve's warranty on the trade website with the valve's batch number and the order number.", [], []),
        ("KB-17", "Faulty goods: what to send us", [], 140, True, "Send a photo of the fault, the batch number printed on the item, the order number and where the item was fitted.", [], []),
        ("KB-18", "Invoices and statements", ["TP-10"], 90, True, "An invoice is sent by email when goods are delivered. A statement of the account is sent on the first working day of each month.", [], []),
        ("KB-19", "Paying an invoice", ["TP-11"], 90, True, "Pay by bank transfer quoting the invoice number. Never send a card number by email: card payments are taken by phone by the accounts team.", [], []),
        ("KB-20", "Credit notes", [], 160, True, "A credit note puts right an invoice that charged too much. It is set against your next payment or refunded on request.", [], []),
        ("KB-21", "Booking an installation", ["TP-16"], 75, True, "Tarnwell Services books an installation once the site is ready. A job number is given at booking; quote it in every contact.", [], []),
        ("KB-22", "Installation: site readiness checklist", [], 210, True, "Before the installers arrive: clear access, water and power on site, and the plant room cleared.", [], []),
        ("KB-23", "Commissioning certificates", [], 180, True, "A commissioning certificate is issued when an installation is tested and handed over. A copy can be asked for with the job number.", [], []),
        ("KB-24", "Maintenance visits", ["TP-17"], 95, True, "Maintenance visits are booked by the service planners. Give the site address and the asset tag of each item to be seen.", [], []),
        ("KB-25", "Maintenance contracts", [], 230, True, "A maintenance contract sets the visits a year and the response to a breakdown. The contract states its own terms.", [], []),
        ("KB-26", "Emergency callouts", [], 85, True, "For a leak that cannot be isolated, or a safety risk, phone the service desk and say it is urgent.", [], []),
        ("KB-27", "Returns at the trade counter", ["TP-7"], 400, True, "You may return goods bought at the trade counter to the counter within 28 days, with the receipt.", [], [{"what": "return window for a change of mind", "figure": "28 days"}]),
        ("KB-28", "Press-fit fittings: choosing a size", [], 260, True, "Choose the fitting by the outside diameter of the pipe. Sizes run from 15 mm to 54 mm.", [], []),
        ("KB-29", "Valves: choosing a type", [], 260, True, "Isolation valves shut off a section; check valves stop water flowing back; pressure reducing valves hold a set pressure.", [], []),
        ("KB-30", "Making a complaint", ["TP-18"], 55, True, restating("Tell us by email, phone or the web form that you wish to complain, and what put it right would look like.", ["CM-1", "CM-2"]), ["CM-1", "CM-2"], [{"what": "acknowledging a complaint", "figure": "3 calendar days"}]),
        ("KB-31", "If you are not happy with our final response", [], 55, True, "If you are not satisfied with our final response, you may refer your complaint to the Meridia Trade Disputes Service within 6 months of the date of our final response. The service is independent of Tarnwell Group and free to customers.", [], [{"what": "referral to the Meridia Trade Disputes Service", "figure": "6 months"}]),
        ("KB-32", "Your account contacts", ["TP-19"], 65, True, "Only the contacts your company has authorised can be told about your account, orders and invoices. To add or remove a contact, write from an authorised contact's address.", [], []),
        ("KB-33", "Your data and how we use it", [], 190, True, "We keep the details of your contacts, orders and tickets to serve your account, and remove names from the feedback we share inside the company.", [], []),
        ("KB-34", "Card payments and card details", [], 100, True, "Never write a card number in an email or a web form. If one reaches us, we delete our copy.", [], []),
        ("KB-35", "Support needs", [], 170, True, "Tell us if you need us to contact you in a particular way, and we will record it on your account.", [], []),
        ("KB-36", "Product recalls", [], 300, True, TITLE_ONLY, [], []),
        ("KB-37", "Price changes", [], 300, True, TITLE_ONLY, [], []),
        ("KB-38", "Booking a maintenance visit online", ["TP-15"], 20, False, "A draft: booking a maintenance visit on the trade website, with the site address and the asset tags.", [], []),
        ("KB-39", "Trade accounts", [], 300, True, TITLE_ONLY, [], []),
        ("KB-40", "Changes to these articles", [], 300, True, TITLE_ONLY, [], []),
    ]


def articles(t: date) -> dict:
    out = {}
    for aid, title, topics, days, published, text, restates, figures in articles_table():
        out[aid] = {"id": aid, "title": title, "text": text, "topics": topics, "reviewed_on": d_ago(t, days),
                    "published": published, "written_in_full": text != TITLE_ONLY, "restates": restates,
                    "figures": figures, "owner_id": "EMP-3389"}
    return {"su_articles": out, "su_topics": {tid: {"id": tid, "title": title} for tid, title in TOPICS},
            "su_feedback_themes": {fid: {"id": fid, "name": n, "words": w} for fid, n, w in THEMES}}


# ---------------------------------------------------------------- the chats and calls of the review sample
def reviewed(t: date) -> dict:
    a, c = "adviser", "caller"
    chats = [
        conversation(t, "CHT-4401", "chat", "CUS-620", "CNT-2627", "EMP-3384", 6, "10:00", 600, "TKT-4191", "resolved", [
            say(5, a, "Hello, this is Tarnwell customer service. How can I help?"),
            say(20, c, "When can you deliver to Upholland next?"),
            say(45, a, "Thank you, you are verified. Your next delivery slot is on the Tallowby round."),
            say(90, a, "KB-5 gives the delivery days by area."),
            say(150, a, "I will email you the delivery slot."),
            say(500, a, "Your ticket is TKT-4191."),
        ], [ev(30, "identity checked"), ev(45, "account detail given")], topic="TP-1", articles=["KB-5"]),
        conversation(t, "CHT-4402", "chat", "CUS-615", "CNT-2621", "EMP-3385", 5, "11:00", 720, "TKT-4192", "missing items", [
            say(5, a, "Hello, this is Tarnwell customer service. How can I help?"),
            say(15, c, "Our delivery was short."),
            say(20, a, "Your last delivery note shows 48 of 60 valve sets."),
            say(50, a, "Can you confirm the account postcode?"),
            say(300, a, "I'll ask the warehouse and come back to you."),
        ], [ev(20, "account detail given"), ev(50, "identity checked")], topic="TP-3"),
        conversation(t, "CHT-4403", "chat", "CUS-616", "CNT-2623", "EMP-3391", 4, "14:00", 540, "TKT-4193", "returns", [
            say(5, a, "Hello, this is Tarnwell customer service. How can I help?"),
            say(20, c, "We paid more for the gate valves than the price we were quoted."),
            say(40, a, "Thank you, you are verified. I can see ORD-4516."),
            say(120, a, "KB-27 covers returns."),
            say(200, a, "We'll refund the difference on ORD-4516."),
            say(500, a, "Your ticket is TKT-4193."),
        ], [ev(30, "identity checked"), ev(40, "account detail given")], topic="TP-7", articles=["KB-27"]),
        conversation(t, "CHT-4404", "chat", "CUS-617", "CNT-2624", "EMP-3388", 3, "09:30", 480, "TKT-4194", "resolved", [
            say(5, a, "Hello, this is Tarnwell customer service. How can I help?"),
            say(20, c, "We need a copy of the October statement."),
            say(40, a, "Thank you, you are verified. The statement is on its way by email."),
            say(400, a, "Your ticket is TKT-4194."),
        ], [ev(30, "identity checked"), ev(40, "account detail given")], topic="TP-10"),
        conversation(t, "CHT-4405", "chat", "CUS-640", "CNT-2628", "EMP-3384", 2, "15:00", 300, None, "general question", [
            say(5, a, "Hello, this is Tarnwell customer service. How can I help?"),
            say(20, c, "Before we start, please do not keep this chat."),
            say(60, a, "I have noted that. What is your question?"),
        ], [], asked_not_to_keep=True),
    ]
    calls = [
        conversation(t, "CALL-4311", "call", "CUS-641", "CNT-2629", "EMP-3386", 4, "10:00", 600, "TKT-4195", "resolved", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(20, c, "Is the pipe clip order ready?"),
            say(60, a, "Thank you, you are verified. Let me check with the warehouse."),
            say(300, a, "It is ready for the next round."),
            say(560, a, "Your ticket is TKT-4195."),
        ], [ev(50, "identity checked"), ev(60, "account detail given"), ev(100, "hold started"), ev(280, "hold ended")],
            topic="TP-1"),
        conversation(t, "CALL-4312", "call", "CUS-642", "CNT-2630", "EMP-3387", 3, "11:00", 720, "TKT-4196", "resolved", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(20, c, "Which pressure reducing valve suits a school?"),
            say(60, a, "Thank you, you are verified. Let me ask the technical team."),
            say(400, a, "The 22 mm valve on your last order suits it."),
            say(700, a, "Your ticket is TKT-4196."),
        ], [ev(50, "identity checked"), ev(60, "account detail given"), ev(120, "hold started"), ev(380, "hold ended")]),
    ]
    tks = [
        ticket(t, "TKT-4191", "CUS-620", "CNT-2627", "chat", (6, "10:00"), "EMP-3384", "Next delivery slot",
               "The next delivery slot to Upholland.", "delivery", "a question", "low", "resolved", owner="EMP-3384",
               team="Orders and deliveries", first_response=(6, "10:01"), resolved=(5, "09:00"), topic="TP-1",
               promised=[promise(t, 5, "12:00", "EMP-3384", (6, "10:03"), "email the delivery slot", from_call="CHT-4401",
                                 line_no=5, given=(5, "09:00"))]),
        ticket(t, "TKT-4192", "CUS-615", "CNT-2621", "chat", (5, "11:00"), "EMP-3385", "Short delivery",
               "Valve sets short on the last delivery.", "delivery", "one order", "normal", "open", owner="EMP-3044",
               team="Orders and deliveries", order_id="ORD-4515", first_response=(5, "11:01"), topic="TP-3"),
        ticket(t, "TKT-4193", "CUS-616", "CNT-2623", "chat", (4, "14:00"), "EMP-3391", "Price paid for gate valves",
               "The price paid against the price quoted.", "invoice and account", "one order", "normal", "open",
               owner="EMP-3391", team="Returns and refunds", first_response=(4, "14:01"), topic="TP-7"),
        ticket(t, "TKT-4194", "CUS-617", "CNT-2624", "chat", (3, "09:30"), "EMP-3388", "October statement",
               "A copy of the October statement.", "invoice and account", "a question", "low", "open", owner="EMP-3388",
               team="Accounts and invoices", first_response=(3, "09:31"), topic="TP-10"),
        ticket(t, "TKT-4195", "CUS-641", "CNT-2629", "phone", (4, "10:00"), "EMP-3386", "Pipe clip order ready",
               "Is the pipe clip order ready?", "delivery", "a question", "low", "resolved", owner="EMP-3386",
               team="Installation and maintenance", first_response=(4, "10:01"), resolved=(4, "10:10"), topic="TP-1"),
        ticket(t, "TKT-4196", "CUS-642", "CNT-2630", "phone", (3, "11:00"), "EMP-3387", "Valve for a school",
               "Which pressure reducing valve suits a school?", "delivery", "a question", "low", "resolved",
               owner="EMP-3387", team="Installation and maintenance", first_response=(3, "11:01"), resolved=(3, "11:12"),
               topic="TP-1"),
    ]
    week = d_ago(t, 7 + (t - date(2026, 11, 23)).days % 7)
    prev = (date.fromisoformat(week) - timedelta(days=7)).isoformat()
    samples = {f"SMP-{week}": {"id": f"SMP-{week}", "week_start": week, "drawn_by": "EMP-3390",
                                "conversations": ["CHT-4401", "CHT-4402", "CHT-4403", "CHT-4404", "CHT-4405", "CALL-4311",
                                                  "CALL-4312"]},
               f"SMP-{prev}": {"id": f"SMP-{prev}", "week_start": prev, "drawn_by": "EMP-3390",
                               "conversations": ["CALL-4361"]}}
    return {"su_chats": {x["id"]: x for x in chats}, "su_calls": {x["id"]: x for x in calls},
            "su_tickets": {x["id"]: x for x in tks}, "su_review_samples": samples}


# ---------------------------------------------------------------- contacts coded to topics, August to October
CODED_CUSTOMERS = [("CUS-601", "CNT-2601"), ("CUS-603", "CNT-2605"), ("CUS-605", "CNT-2608"), ("CUS-608", "CNT-2613"),
                   ("CUS-611", "CNT-2617"), ("CUS-615", "CNT-2621"), ("CUS-616", "CNT-2623"), ("CUS-617", "CNT-2624"),
                   ("CUS-618", "CNT-2625"), ("CUS-620", "CNT-2627"), ("CUS-640", "CNT-2628"), ("CUS-641", "CNT-2629")]
DOMAINS = {cid: domain for cid, domain, _, _, _ in PROFILES}
QUESTIONS = {"TP-1": "Which days do you deliver to our area?", "TP-7": "Can we return fittings we did not use?",
             "TP-9": "How do we register the warranty of a valve?", "TP-12": "How should we pressure test press-fit joints?",
             "TP-13": "Can your fittings be used with plastic pipe?",
             "TP-14": "Can you deliver to our site when it is locked out of hours?",
             "TP-15": "Can we book a maintenance visit online?", "TP-20": "Do you sponsor the local football club?"}


def month_days(t: date, months_back: int) -> list[int]:
    """The days (counted back from the company date) of the month that many months before the company's month."""
    y, m = t.year, t.month - months_back
    while m < 1:
        y, m = y - 1, m + 12
    first = date(y, m, 1)
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return [(t - first).days - k for k in range((nxt - first).days)]


def coded(t: date) -> dict:
    plan = {1: [("TP-1", 6), ("TP-12", 4), ("TP-13", 3), ("TP-14", 2), ("TP-9", 3), ("TP-15", 3)],
            2: [("TP-1", 3), ("TP-7", 5)], 3: [("TP-1", 2), ("TP-20", 3)]}
    emails, chats = {}, {}
    n = 0
    for back, topics in plan.items():
        days = month_days(t, back)
        k = 0
        for topic, count in topics:
            for _ in range(count):
                day = days[2 + (k * 3) % (len(days) - 4)]
                cus, cnt = CODED_CUSTOMERS[n % len(CODED_CUSTOMERS)]
                if n % 2 == 0:
                    eid = f"EML-{4211 + n // 2}"
                    emails[eid] = email(t, eid, f"enquiries@{DOMAINS[cus]}", "orders", day, "10:00", "A question",
                                        QUESTIONS[topic], [], cus, topic)
                else:
                    cid = f"CHT-{4411 + n // 2}"
                    chats[cid] = conversation(t, cid, "chat", cus, cnt, "EMP-3385", day, "14:00", 240, None, "general question",
                                              [say(5, "adviser", "Hello, this is Tarnwell customer service."),
                                               say(20, "caller", QUESTIONS[topic])], [], topic=topic)
                n += 1
                k += 1
    return {"su_emails": emails, "su_chats": chats}


# ---------------------------------------------------------------- survey comments
OCTOBER = [
    (2, "The delivery was late again and we were left waiting on site."),
    (2, "Delivery delayed by two days; Hester Lanyon had to chase it."),
    (3, "Late delivery, but the driver was polite and unloaded quickly."),
    (2, "Waiting for the balance of our order."),
    (1, "The order arrived late and the pallet was damaged."),
    (2, "Another delay this month. Ring me on 0700 555 0142 about it."),
    (1, "Delivery was late."),
    (2, "The driver left the goods at the gate without asking."),
    (5, "The driver unloaded every pallet with care; very helpful."),
    (3, "The driver could not find the gate code."),
    (5, "Agathe was helpful and friendly on the phone."),
    (5, "The adviser was polite and sorted the invoice quickly."),
    (5, "Very helpful team, thank you."),
    (5, "Friendly service as always."),
    (1, "One adviser was rude to our buyer."),
    (2, "Two valves were cracked out of the box."),
    (4, "A faulty gauge, replaced quickly."),
    (1, "Fittings leaking at the joint after a week."),
    (2, "Long hold times on the phone line."),
    (1, "Still waiting for a callback, write to me at tessa.rayne@quenby-estates.example."),
    (2, "The queue to get through was too long."),
    (2, "Our invoice had the wrong credit applied."),
    (4, "Good prices and good stock."),
    (5, "Easy ordering online."),
]
SEPTEMBER = [
    (4, "Delivery was a day late but we were told in advance."),
    (3, "A short delay, nothing serious."),
    (3, "Waiting time for the delivery was fine."),
    (4, "The driver was helpful."),
    (5, "Helpful adviser."),
    (1, "I want to make a formal complaint about the invoice errors."),
    (1, "Rude driver at the gate."),
    (5, "Good service."),
    (4, "Phone queue was short."),
]
AUGUST = [
    (2, "Delivery was late.", "English"),
    (3, "El pedido llegó tarde y el conductor fue amable.", "other"),
    (5, "Helpful team.", "English"),
]


def feedback(t: date) -> dict:
    out = {}
    n = 4801
    for back, rows in ((1, OCTOBER), (2, SEPTEMBER), (3, [(s, x) for s, x, _ in AUGUST])):
        days = month_days(t, back)
        langs = [lang for _, _, lang in AUGUST] if back == 3 else ["English"] * len(rows)
        for i, (score, text) in enumerate(rows):
            cus, cnt = CODED_CUSTOMERS[(n + i) % len(CODED_CUSTOMERS)]
            out[f"FBK-{n}"] = {"id": f"FBK-{n}", "received_on": d_ago(t, days[1 + (i * 2) % (len(days) - 2)]),
                               "customer_id": cus, "contact_id": cnt, "channel": "survey after a ticket", "score": score,
                               "language": langs[i], "text": text}
            n += 1
    return {"su_feedback": out}


def rules() -> dict:
    return {"su_rules": {rid: {"id": rid, "text": text} for rid, text in RULE_TEXT.items()}}


def build_quality(today: date) -> dict:
    return merge(articles(today), reviewed(today), coded(today), feedback(today), rules(),
                 {"su_review_reviews": {}, "su_knowledge_gap_lists": {}, "su_feedback_theme_lists": {}})


def counts(d: dict) -> dict:
    return {"help articles": len(d.get("su_articles", {})), "chats": len(d.get("su_chats", {})),
            "survey comments": len(d.get("su_feedback", {}))}


def article_sections() -> list[tuple[str, str, str]]:
    """The published articles as (id, title, text), for the documents in customer-service/library/help-centre."""
    return [(aid, title, text) for aid, title, _, _, published, text, _, _ in articles_table() if published]
