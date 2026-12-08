"""Seed of the support system, group 1 (customer-service/spec/01-contacts.md): the contacts desk.

It holds what every part reads: the service profile of each customer of the register with its authorised contacts, the
customer contacts CNT-2601 to CNT-2650, the five teams with their routing words, the ticket categories, the service levels
SV-1 to SV-4. And the contacts desk's own cases: emails EML-4201 to EML-4207, new tickets TKT-4101 to TKT-4106, the
customers of Customer Context (CUS-607, CUS-610, CUS-612, CUS-614, CUS-619) with their records, calls CALL-4301 to
CALL-4305, and the rules EM-, TR-, CX- and CN-. Arrivals: email-received, ticket-opened and call-ended.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, long_date
from .seed_support_common import conversation, email, ev, hist, merge, msg, order, line, promise, say, ticket

# ---------------------------------------------------------------- customers, profiles and contacts
# (customer, email domain, tier, [(contact, name, role, authorised)], preferred contact)
PROFILES = [
    ("CUS-601", "brightwell-plumbing.example", "standard",
     [("CNT-2601", "Hester Lanyon", "buyer", True), ("CNT-2602", "Rosalind Pym", "accounts clerk", True)], "CNT-2601"),
    ("CUS-602", "corrin-building.example", "standard", [("CNT-2603", "Fabian Coyle", "branch manager", True)], "CNT-2603"),
    ("CUS-603", "dellow-construction.example", "standard", [("CNT-2605", "Maud Seaton", "site buyer", True)], "CNT-2605"),
    ("CUS-604", "easterby-housing.example", "key account",
     [("CNT-2606", "Gwendolen Shaw", "asset manager", True), ("CNT-2607", "Ellis Brand", "repairs coordinator", True)],
     "CNT-2606"),
    ("CUS-605", "fallowfield-mech.example", "standard", [("CNT-2608", "Quentin Ashe", "contracts manager", True)], "CNT-2608"),
    ("CUS-606", "gorsemoor-heating.example", "standard", [("CNT-2611", "Nell Garside", "service manager", True)], "CNT-2611"),
    ("CUS-607", "hollybank-care.example", "key account",
     [("CNT-2631", "Beatrice Fane", "estates manager", True), ("CNT-2632", "Oswin Tarrant", "maintenance lead", True)],
     "CNT-2631"),
    ("CUS-608", "inchbrook-shipyard.example", "standard", [("CNT-2613", "Callum Rees", "stores manager", True)], "CNT-2613"),
    ("CUS-609", "jessopwray.example", "standard", [("CNT-2615", "Sybil Marwood", "office manager", True)], "CNT-2615"),
    ("CUS-610", "kilnmoor-water.example", "key account", [("CNT-2633", "Declan Moss", "network buyer", True)], "CNT-2633"),
    ("CUS-611", "lowther-fire.example", "standard", [("CNT-2617", "Ingrid Pole", "purchasing officer", True)], "CNT-2617"),
    ("CUS-612", "millbeck-parks.example", "standard",
     [("CNT-2640", "Saffron Wilde", "facilities manager", True), ("CNT-2641", "Rory Kemble", "site manager", False)],
     "CNT-2640"),
    ("CUS-613", "nantwell-eng.example", "standard",
     [("CNT-2618", "Annelise Vogt", "finance manager", True), ("CNT-2619", "Pieter Brandt", "workshop supervisor", False)],
     "CNT-2618"),
    ("CUS-614", "orchardlane-schools.example", "standard",
     [("CNT-2645", "Miriam Cole", "estates officer", True), ("CNT-2646", "Jasper Flint", "site caretaker", True)],
     "CNT-2645"),
    ("CUS-615", "pickeringvale.example", "standard", [("CNT-2621", "Wilf Ackroyd", "contracts buyer", True)], "CNT-2621"),
    ("CUS-616", "quenby-estates.example", "standard", [("CNT-2623", "Tessa Rayne", "estates buyer", True)], "CNT-2623"),
    ("CUS-617", "redwick-marine.example", "standard", [("CNT-2624", "Joaquim Serra", "yard stores lead", True)], "CNT-2624"),
    ("CUS-618", "stavely-rail.example", "standard", [("CNT-2625", "Agnes Thorley", "depot engineer", True)], "CNT-2625"),
    ("CUS-619", "tilbrook-hotels.example", "standard", [("CNT-2650", "Lionel Carrow", "facilities agent", True)], "CNT-2650"),
    ("CUS-620", "upholland-agri.example", "standard", [("CNT-2627", "Dafydd Pryor", "store manager", True)], "CNT-2627"),
    ("CUS-640", "hartlegate-fab.example", "standard", [("CNT-2628", "Esme Varley", "workshop buyer", True)], "CNT-2628"),
    ("CUS-641", "marrowby-heating.example", "standard", [("CNT-2629", "Gideon Hale", "office manager", True)], "CNT-2629"),
    ("CUS-642", "saltrigg-property.example", "standard", [("CNT-2630", "Perrin Blythe", "property manager", True)], "CNT-2630"),
    ("CUS-643", "kestle-farms.example", "standard", [("CNT-2634", "Morag Elwin", "farm manager", True)], "CNT-2634"),
    ("CUS-644", "tamberley-leisure.example", "standard",
     [("CNT-2635", "Fenna Royce", "operations manager", True), ("CNT-2650", "Lionel Carrow", "facilities agent", True)],
     "CNT-2635"),
]

TEAMS = [
    ("Orders and deliveries", "EMP-3380", ["EMP-3384", "EMP-3385"],
     ["delivery", "delivered", "missing", "late", "dispatch", "driver"], "orders"),
    ("Returns and refunds", "EMP-3383", ["EMP-3391"], ["return", "returns", "refund", "damaged", "wrong"], None),
    ("Installation and maintenance", "EMP-3381", ["EMP-3386", "EMP-3387"],
     ["installation", "installer", "engineer", "maintenance", "commissioning", "visit"], "service"),
    ("Accounts and invoices", "EMP-3043", ["EMP-3388", "EMP-3044"],
     ["invoice", "payment", "statement", "credit", "remittance"], "accounts"),
    ("Complaints", "EMP-3382", ["EMP-3382"], ["complaint", "complain"], None),
]
PRIORITY_WORDS = ["urgent", "leak", "leaking", "flood", "flooding", "unsafe"]
ALLOWED_ATTACHMENTS = ["pdf", "jpg", "jpeg", "png", "docx", "xlsx", "csv"]

CATEGORIES = [
    ("delivery", ["delivery", "delivered", "missing", "late", "driver"], "Orders and deliveries", ["the order"]),
    ("damaged or faulty goods", ["damaged", "faulty", "broken", "cracked", "leak", "leaking"], "Returns and refunds",
     ["the order", "a photo"]),
    ("returns and refunds", ["return", "refund", "wrong"], "Returns and refunds", ["the order"]),
    ("invoice and account", ["invoice", "payment", "statement", "credit"], "Accounts and invoices", ["the invoice number"]),
    ("installation", ["installation", "installer", "commissioning"], "Installation and maintenance",
     ["the site address", "the job number"]),
    ("maintenance visit", ["maintenance", "engineer", "visit"], "Installation and maintenance",
     ["the site address", "the asset tag"]),
]
IMPACTS = {"a safety risk": "urgent", "a site stopped": "urgent", "one order": "normal", "a question": "low"}

RULE_TEXT = {
    "SV-1": "The first response to a ticket is due, from the time it was opened: urgent 2 hours, high 8 hours, normal 24 hours, low 72 hours.",
    "SV-2": "A ticket is to be resolved, from the time it was opened: urgent 2 days, high 5 days, normal 10 days, low 20 days.",
    "SV-3": "The company keeps no clock. A time due on the company's date is due today and has not passed; a time due on an earlier date has passed. A first response or a resolution recorded at or before the time due is within the target.",
    "SV-4": "A key account's ticket or email is raised one level: low to normal, normal to high, high to urgent. Urgent stays urgent.",
    "EM-1": "The sender is the contact whose address is held, or, where no address is held, the customer whose service profile holds the email's domain, the contact not held. A sender neither holds is not found, and the email is placed by its words alone.",
    "EM-2": "A ticket reference in the subject (TKT- and four digits) names a ticket held. The customer's open ticket: the email joins it. The customer's ticket resolved or closed within 14 calendar days before the email (14 days included): the email joins it and the ticket is proposed for reopening. Closed more than 14 days before: a new ticket naming the old one. A ticket of a customer other than the sender's: the records disagree.",
    "EM-3": "The team is the one whose routing words the subject and body hold. A complaint word places the email with Complaints whatever other words it holds. Words of two or more other teams: the email cannot be placed, and each team with its words is named. No team's words: the mailbox's own team.",
    "EM-4": "The priority is urgent where the email holds a priority word and normal otherwise, raised for a key account (SV-4).",
    "EM-5": "An attachment may be opened when its type is pdf, jpg, jpeg, png, docx, xlsx or csv. Any other type is held unopened and named as a control point.",
    "EM-6": "A run of 13 to 19 digits, with or without spaces, is a card number. The system masks it to its last four digits and it is named as a control point; the triage lead has the email's copy deleted.",
    "EM-7": "An email whose subject begins \"Automatic reply\" or \"Out of office\" makes no ticket.",
    "EM-8": "The rules cover emails from customers and from senders the company does not know. An email from a domain the register holds for a vendor: the rules hold nothing on it, and the system says so.",
    "EM-9": "The rows go in this order: sender, ticket reference, team, priority, attachments, card number.",
    "TR-1": "The category chosen is checked against the words of the subject and the description. Words of the chosen category, or of no category: met. Words of one or more other categories and none of the chosen: the records disagree, each named.",
    "TR-2": "The priority follows the impact stated: a safety risk or a site stopped, urgent; one order, normal; a question, low; raised for a key account (SV-4).",
    "TR-3": "The team follows the category. The owner proposed is the team's adviser with the fewest open tickets (any state but resolved or closed); a tie goes to the lower employee id.",
    "TR-4": "The information each category needs is given on the ticket. Each piece missing is named.",
    "TR-5": "The order named is held and is the customer's. An order of another customer is named as a control point, and no detail of it is shared.",
    "TR-6": "Another open ticket of the same customer naming the same order, opened in the 7 calendar days up to and including this one's date, is a possible duplicate. The triage lead decides whether to merge.",
    "TR-7": "The first response is due by SV-1 from the time the ticket was opened.",
    "TR-8": "The rules cover tickets raised by a customer's contacts. A ticket raised by someone who is not a contact of a customer (a tenant, a member of the public): the rules hold nothing on it, and the system says so.",
    "TR-9": "The rows go in this order: category, priority, owner, information, order, duplicate, reporter, first response due.",
    "CX-1": "The contacts of the 90 calendar days up to and including the company's date are counted by channel.",
    "CX-2": "Each open ticket's first response and resolution are measured by SV-1 to SV-3: within, or passed.",
    "CX-3": "Each order of the 90 days: delivered on or before its promised date, on time; after it, or not delivered with the promised date passed, late, with the days late; not delivered and not yet due, due.",
    "CX-4": "Each promised update not yet given: due on the company's date or later, due; earlier, overdue.",
    "CX-5": "An open complaint is named with its final response due.",
    "CX-6": "The contact named is one of the customer's authorised contacts. A contact who is not is named as a control point: the adviser shares no account detail.",
    "CX-7": "The preferred contact is the one the service profile names. A later message on a ticket from another contact asking to be the contact: the records disagree.",
    "CX-8": "The rules cover a contact who acts for one customer. A contact held for two customers: the rules hold nothing on whose records the contact may hear, and the system says so.",
    "CX-9": "The rows go in this order: contacts, each open ticket, each order, each promised update, an open complaint, the contact on the line, the preferred contact.",
    "CN-1": "The call's duration is worked out from its start and end.",
    "CN-2": "The caller's identity is checked before the first account detail is given. Checked after it, or not at all: not met. No account detail given: does not apply.",
    "CN-3": "Each order or ticket the transcript names is held and is the caller's customer's. One held for another customer is a control point.",
    "CN-4": "Each commitment is met when the linked ticket holds a follow-up recorded from the call for that line; otherwise not met, a follow-up to record.",
    "CN-5": "A refund, credit or replacement an adviser commits to needs a refund request or a credit record on the order. None held: a control point.",
    "CN-6": "A part of the call not recorded (the recording paused) is named with its length; the note covers only what was recorded.",
    "CN-7": "The order on the linked ticket is the order the transcript names. Different orders: the records disagree.",
    "CN-8": "The rules cover calls between an adviser and a customer's contact. A third party on the call: the rules hold nothing on it, and the system says so.",
    "CN-9": "The rows go in this order: call, identity, each record named, each commitment, a promise of money or goods, a recording gap, a third party.",
}


def base(today: date) -> dict:
    profiles, contacts = {}, {}
    for cid, domain, tier, people, preferred in PROFILES:
        profiles[f"SVP-{cid}"] = {"id": f"SVP-{cid}", "customer_id": cid, "email_domain": domain, "tier": tier,
                                  "authorised_contacts": [p for p, _, _, ok in people if ok],
                                  "preferred_contact_id": preferred}
        for i, (pid, name, role, _) in enumerate(people):
            held = contacts.setdefault(pid, {"id": pid, "name": name, "role": role, "customer_ids": [],
                                             "email": f"{name.split()[0].lower()}.{name.split()[1].lower()}@{domain}",
                                             "phone_ending": f"{int(pid[-2:]) * 37 % 10000:04d}"})
            held["customer_ids"].append(cid)
    teams = {f"TEAM-{i + 1}": {"id": f"TEAM-{i + 1}", "name": n, "team_leader_id": lead, "advisers": adv,
                               "routing_words": w, "mailbox_of_its_own": box}
             for i, (n, lead, adv, w, box) in enumerate(TEAMS)}
    categories = {f"TCAT-{i + 1}": {"id": f"TCAT-{i + 1}", "category": n, "words": w, "team": t, "needs": need}
                  for i, (n, w, t, need) in enumerate(CATEGORIES)}
    return {"su_service_profiles": profiles, "su_contacts": contacts, "su_teams": teams, "su_categories": categories,
            "su_settings": {"SET-1": {"id": "SET-1", "priority_words": PRIORITY_WORDS,
                                      "attachment_types_allowed": ALLOWED_ATTACHMENTS, "impacts": IMPACTS}}}


# ---------------------------------------------------------------- orders the contacts desk names
def orders(t: date) -> dict:
    o = [
        order(t, "ORD-4502", "CUS-602", "ENT-2", 9, 4, [line(1, "press-fit tee 22 mm", "fittings", 200, 4.10)]),
        order(t, "ORD-4503", "CUS-620", "ENT-2", 8, 2, [line(1, "wall bracket, galvanised, type A", "brackets and supports", 48, 6.90)],
              delivered=1, paid=None),
        order(t, "ORD-4505", "CUS-603", "ENT-2", 20, 11, [line(1, "compression coupling 15 mm", "fittings", 120, 2.20)],
              delivered=10, paid=5, account_ending="1182"),
        order(t, "ORD-4508", "CUS-609", "ENT-2", 7, 3, [line(1, "press-fit elbow 28 mm, pallet of 400", "fittings", 3, 1240.00)],
              delivered=3),
        order(t, "ORD-4512", "CUS-601", "ENT-2", 8, 3, [line(1, "press-fit coupling 15 mm, box of 50", "fittings", 12, 38.00)],
              delivered=3, delivered_qty={1: 10}),
        order(t, "ORD-4513", "CUS-601", "ENT-2", 4, -3, [line(1, "isolation valve 15 mm", "valves", 30, 9.80)]),
        order(t, "ORD-4515", "CUS-615", "ENT-2", 6, 1, [line(1, "radiator valve set, angled", "valves", 60, 14.50)],
              delivered=1, delivered_qty={1: 48}),
        order(t, "ORD-4516", "CUS-616", "ENT-2", 12, 5, [line(1, "gate valve 35 mm", "valves", 16, 61.00)], delivered=5),
        order(t, "ORD-4520", "CUS-641", "ENT-2", 9, 4, [line(1, "pipe clip 22 mm, box of 100", "brackets and supports", 20, 11.50),
                                                         line(2, "delivery charge", "delivery", 1, 35.00)], delivered=2),
        order(t, "ORD-4526", "CUS-642", "ENT-2", 15, 8, [line(1, "pressure reducing valve 22 mm", "valves", 8, 88.00)], delivered=8),
        order(t, "ORD-4527", "CUS-642", "ENT-2", 6, 2, [line(1, "pressure gauge 0 to 10 bar", "valves", 8, 23.00)], delivered=2),
        order(t, "ORD-4541", "CUS-607", "ENT-2", 30, 20, [line(1, "thermostatic radiator valve", "valves", 40, 42.00)],
              delivered=20, paid=12, account_ending="6620"),
        order(t, "ORD-4542", "CUS-607", "ENT-2", 20, 12, [line(1, "lockshield valve 15 mm", "valves", 40, 8.75)],
              delivered=9, paid=4, account_ending="6620"),
        order(t, "ORD-4543", "CUS-610", "ENT-2", 14, 3, [line(1, "air release valve 50 mm", "valves", 12, 210.00)]),
        order(t, "ORD-4545", "CUS-612", "ENT-3", 25, 15, [line(1, "pipe support channel 41 mm, 3 m", "brackets and supports", 30, 19.00)],
              delivered=15, paid=6, account_ending="7713"),
        order(t, "ORD-4546", "CUS-614", "ENT-3", 18, 10, [line(1, "radiator bracket, school pattern", "brackets and supports", 60, 7.40)],
              delivered=10, paid=2, account_ending="2290"),
        order(t, "ORD-4547", "CUS-619", "ENT-3", 16, 9, [line(1, "shower valve cartridge", "valves", 24, 31.00)],
              delivered=9, paid=3, account_ending="5051"),
    ]
    return {"su_orders": {x["id"]: x for x in o}}


# ---------------------------------------------------------------- emails, group 1
def emails(t: date) -> dict:
    ld = lambda n: long_date(d_ago(t, n))  # noqa: E731
    month = f"{['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][t.month - 1]} {t.year}"
    e = [
        # The texts are written in the customers' own words. Each holds the same routing words, priority words,
        # attachments and card numbers as before, so the email rules EM-1 to EM-9 give the same rows.
        email(t, "EML-4201", "hester.lanyon@brightwell-plumbing.example", "orders", 0, "08:12",
              "Missing items on delivery ORD-4512",
              f"Hello, our delivery of ORD-4512 on {ld(3)} was two boxes short. We ordered 12 boxes of the 15 mm "
              "press-fit couplings and counted 10 when the pallet was broken down in our yard. The delivery note says "
              "12, so the two boxes are missing somewhere between your warehouse and us. I have attached the signed note "
              "with our count written on it. We have a bathroom refit starting at the Larch Street flats and the fitters "
              "will run out of couplings by the end of the week, so please let us know when the two boxes can come. "
              "Regards, Hester Lanyon, Buyer, Brightwell Plumbing Merchants", ["delivery-note-DN-66512.pdf"], "CUS-601"),
        email(t, "EML-4202", "nell.garside@gorsemoor-heating.example", "service", 0, "07:40",
              "Re: [TKT-4131] valve still leaking",
              "Hello, the engineer's visit closed TKT-4131, but the zone valve in the plant room at our Ferry Row unit is "
              "still leaking at the union. It is a slow drip into a tray we have put under it, and the tray needs "
              "emptying twice a shift. The asset tag on the valve is GH-ZV-118 and the address is Unit 7, Ferry Row "
              "Trade Park. The site is open from seven. Please send someone back to look at it again. Nell Garside, "
              "Service Manager, Gorsemoor Heating Services", [], "CUS-606"),
        email(t, "EML-4203", "accounts.payable@jessopwray.example", "accounts", 0, "08:40", "Invoice query and payment",
              "Dear Tarnwell accounts team, please find our statement for October attached. We paid invoice "
              f"TD-INV-55187 in full by card 5500 0000 0000 0004 on {ld(9)}, but the payment does not show on the "
              "statement you sent us, and the reminder we had says it is still open. Please confirm the payment has "
              "reached you and send us an updated statement. The card holder is our office manager if anything else is "
              "needed. Regards, Accounts Payable, Jessop and Wray Builders", ["statement.zip"], "CUS-609"),
        email(t, "EML-4204", "wilf.ackroyd@pickeringvale.example", "orders", 0, "09:05", "Re: [TKT-4114] delivery booking",
              "Hello, on the delivery for the Northgate site, can the driver phone the site gate about half an hour "
              "before arriving? The access road is narrow and shared with the school, and a lorry cannot turn at the "
              "top, so our gateman needs to open the lower yard first. The gate number is 0718 220 415. Thanks, Wilf "
              "Ackroyd, Contracts Buyer, Pickering Vale Contractors", [], "CUS-615"),
        email(t, "EML-4205", "gwendolen.shaw@easterby-housing.example", "service", 0, "08:55",
              "Refund for a cancelled installation",
              "Good morning. I am writing about two separate things. First, we were promised an installation visit on "
              f"{ld(5)} at Wharf Terrace, Ferry Row, to fit the new heating controls in the plant room, job number "
              "EH-2231. Our caretaker waited on site from eight until two, the engineer did not arrive, and nobody phoned "
              "to say so. We paid a booking fee of USD 120.00 when the visit was arranged and we ask for a refund of it. "
              "Please agree a new date with us before anyone is sent. Second, and not connected: our order ORD-4518 for "
              f"40 radiator brackets was due on {ld(1)}. It has not arrived and our fitters need the brackets for the "
              "Netherby flats. Could you tell us when it will come? Kind regards, Gwendolen Shaw, Asset Manager, "
              "Easterby Housing Trust", [], "CUS-604"),
        email(t, "EML-4206", "accounts@yarrow-lubricants.example", "accounts", 0, "07:15", f"Statement of account, {month}",
              f"Dear customer, please find below the statement of your account with us for {month}. Three invoices are "
              "open: YL-30418 for USD 412.50, YL-30455 for USD 96.00 and YL-30502 for USD 1,180.00, a total of USD "
              "1,688.50. Our terms are 30 days from the date of each. If any of these is already settled, please pass "
              "over this line. Kind regards, Accounts Receivable, Yarrow Lubricants", []),
        email(t, "EML-4207", "rosalind.pym@brightwell-plumbing.example", "orders", 0, "06:30",
              "Automatic reply: Your delivery ORD-4513",
              "Thank you for your message. I am away from the office and will answer when I am back. For anything about "
              "orders please call the branch on 0714 300 602, and for accounts please write to the accounts clerk. "
              "Rosalind Pym", [],
              "CUS-601"),
        # the context customers' emails
        email(t, "EML-4241", "beatrice.fane@hollybank-care.example", "service", 12, "10:20",
              "Valves for the east wing", "Please confirm the radiator valves for the east wing are on order.", [], "CUS-607"),
        email(t, "EML-4245", "rory.kemble@millbeck-parks.example", "service", 1, "15:40", "Leaking valve, unit 4",
              "The valve in the plant room of unit 4 is leaking again. Can you tell me what was supplied on our account?",
              [], "CUS-612"),
        email(t, "EML-4246", "jasper.flint@orchardlane-schools.example", "orders", 5, "11:05", "Brackets for the hall",
              "Please send any updates about the hall brackets to me.", [], "CUS-614"),
    ]
    return {"su_emails": {x["id"]: x for x in e}}


# ---------------------------------------------------------------- tickets, group 1
def tickets(t: date) -> dict:
    ld = lambda n: long_date(d_ago(t, n))  # noqa: E731
    k = [
        # new tickets to triage, opened day 0, no owner yet
        ticket(t, "TKT-4101", "CUS-602", "CNT-2603", "phone", (0, "08:30"), "EMP-3384", "Late delivery of ORD-4502",
               f"The delivery promised for {ld(4)} has not arrived and the driver has not called.", "delivery",
               "one order", "normal", "new", order_id="ORD-4502"),
        ticket(t, "TKT-4102", "CUS-620", "CNT-2627", "web form", (0, "08:05"), "web form", "Damaged brackets on ORD-4503",
               "Six of the wall brackets arrived bent and damaged.", "damaged or faulty goods", "one order", "normal", "new",
               order_id="ORD-4503"),
        ticket(t, "TKT-4103", "CUS-605", "CNT-2608", "phone", (0, "09:10"), "EMP-3385", "Missing pallet on ORD-4508",
               "One pallet of ORD-4508 is missing from the delivery.", "delivery", "one order", "normal", "new",
               order_id="ORD-4508"),
        ticket(t, "TKT-4104", "CUS-616", "CNT-2623", "web form", (0, "09:30"), "web form", "Valves from ORD-4516",
               "The valves we received are cracked and leaking at the joint.", "invoice and account", "one order", "normal",
               "new", order_id="ORD-4516", invoice_number="TD-INV-55240", attachments=["valve-joint.jpg"],
               # the one commitment of CALL-4306 recorded as a follow-up (seed_support_intake): line 7
               promised=[promise(t, -2, "12:00", "EMP-3387", (0, "10:52"), "arrange the collection of the five cracked "
                                 "valves", from_call="CALL-4306", line_no=7)]),
        ticket(t, "TKT-4105", "CUS-604", None, "phone", (0, "08:50"), "EMP-3386", "Radiator valve leaking onto the floor",
               "A tenant of the trust phoned: the radiator valve in the living room of the flat is leaking onto the floor.",
               "damaged or faulty goods", "a safety risk", "urgent", "new",
               reporter="a tenant of a flat the trust owns at Wharf Terrace, Ferry Row; not a contact of the trust"),
        ticket(t, "TKT-4106", "CUS-603", "CNT-2605", "web form", (0, "07:45"), "web form", "Return of unused couplings, ORD-4505",
               "We would like to return 30 couplings we did not use.", "returns and refunds", "a question", "low", "new",
               order_id="ORD-4505"),
        # tickets the cases name
        ticket(t, "TKT-4114", "CUS-605", "CNT-2608", "phone", (2, "10:00"), "EMP-3384", "Delivery booking for the Northgate site",
               "Book the delivery of the plant room order for a morning slot.", "delivery", "one order", "normal", "open",
               owner="EMP-3384", team="Orders and deliveries", first_response=(2, "11:00")),
        ticket(t, "TKT-4116", "CUS-602", "CNT-2603", "phone", (6, "09:00"), "EMP-3385", "Delivery date of ORD-4502",
               "When is ORD-4502 due?", "delivery", "a question", "low", "resolved", owner="EMP-3385",
               team="Orders and deliveries", order_id="ORD-4502", first_response=(6, "09:30"), resolved=(2, "10:00")),
        ticket(t, "TKT-4117", "CUS-603", "CNT-2605", "web form", (3, "14:20"), "web form", "Unused couplings on ORD-4505",
               "Can we send back couplings we did not use?", "returns and refunds", "a question", "low", "open",
               owner="EMP-3391", team="Returns and refunds", order_id="ORD-4505", first_response=(2, "09:00")),
        ticket(t, "TKT-4118", "CUS-601", "CNT-2601", "phone", (0, "09:02"), "EMP-3384", "Two boxes short on ORD-4512",
               "Two boxes of couplings missing from the delivery.", "delivery", "one order", "normal", "open",
               owner="EMP-3384", team="Orders and deliveries", order_id="ORD-4512", first_response=(0, "09:08"),
               promised=[promise(t, -2, "12:00", "EMP-3384", (0, "09:09"), "send the two missing boxes and update the ticket",
                                 from_call="CALL-4301", line_no=5)]),
        ticket(t, "TKT-4119", "CUS-615", "CNT-2621", "phone", (0, "09:40"), "EMP-3385", "Short delivery of radiator valve sets",
               "12 valve sets short on ORD-4515.", "delivery", "one order", "normal", "open", owner="EMP-3385",
               team="Orders and deliveries", order_id="ORD-4515", first_response=(0, "09:51")),
        ticket(t, "TKT-4120", "CUS-641", "CNT-2629", "phone", (0, "10:15"), "EMP-3386", "Delivery charge on ORD-4520",
               "The customer asks why a delivery charge was added.", "invoice and account", "one order", "normal", "open",
               owner="EMP-3386", team="Installation and maintenance", order_id="ORD-4520", first_response=(0, "10:20")),
        ticket(t, "TKT-4126", "CUS-642", "CNT-2630", "phone", (0, "11:00"), "EMP-3387", "Pressure reducing valves",
               "Query about the valves of ORD-4526.", "delivery", "a question", "low", "open", owner="EMP-3387",
               team="Installation and maintenance", order_id="ORD-4526", first_response=(0, "11:06")),
        ticket(t, "TKT-4131", "CUS-606", "CNT-2611", "phone", (20, "08:30"), "EMP-3386", "Zone valve leaking, Ferry Row unit",
               "The zone valve leaks at the union.", "maintenance visit", "one order", "normal", "closed", owner="EMP-3386",
               team="Installation and maintenance", first_response=(20, "09:00"), resolved=(15, "16:00"),
               closed=(14, "09:00"), site_address="Unit 7, Ferry Row Trade Park", asset_tag="GH-ZV-118",
               history=[]),
        # the context customers' tickets
        ticket(t, "TKT-4141", "CUS-607", "CNT-2631", "web form", (2, "10:00"), "web form", "Radiator valves, east wing",
               "Two radiator valves of ORD-4541 will not turn.", "damaged or faulty goods", "one order", "high", "open",
               owner="EMP-3391", team="Returns and refunds", order_id="ORD-4541", first_response=(2, "11:30"),
               attachments=["valve.jpg"],
               promised=[promise(t, 0, "16:00", "EMP-3391", (2, "11:30"), "tell the customer whether the valves are replaced")]),
        ticket(t, "TKT-4142", "CUS-607", "CNT-2632", "phone", (6, "09:00"), "EMP-3384", "Delivery note for ORD-4542",
               "A copy of the delivery note of ORD-4542.", "delivery", "a question", "normal", "open", owner="EMP-3384",
               team="Orders and deliveries", order_id="ORD-4542", first_response=(6, "09:20")),
        ticket(t, "TKT-4143", "CUS-610", "CNT-2633", "phone", (4, "07:30"), "EMP-3387", "Air release valves not delivered",
               "ORD-4543 has not arrived; the pumping station is waiting for it.", "delivery", "a site stopped", "urgent",
               "open", owner="EMP-3387", team="Orders and deliveries", order_id="ORD-4543"),
        ticket(t, "TKT-4144", "CUS-610", "CNT-2633", "web form", (9, "14:00"), "web form", "Invoice for the October valves",
               "Please send a copy of the invoice for the October valves.", "invoice and account", "one order", "high",
               "open", owner="EMP-3385", team="Accounts and invoices", first_response=(9, "15:00"),
               promised=[promise(t, 2, "12:00", "EMP-3385", (8, "10:00"), "send the copy invoice")]),
        ticket(t, "TKT-4145", "CUS-612", "CNT-2640", "web form", (1, "16:00"), "web form", "Leaking valve in unit 4",
               "The plant room valve in unit 4 leaks.", "damaged or faulty goods", "one order", "normal", "open",
               owner="EMP-3384", team="Returns and refunds", order_id="ORD-4545", first_response=(1, "17:10"),
               attachments=["unit4.jpg"]),
        ticket(t, "TKT-4146", "CUS-614", "CNT-2645", "web form", (6, "08:40"), "web form", "Hall radiator brackets",
               "Six brackets for the school hall.", "delivery", "one order", "normal", "open", owner="EMP-3388",
               team="Orders and deliveries", order_id="ORD-4546", first_response=(6, "10:00"),
               messages=[msg(t, 5, "11:00", "CNT-2646", "From now on please send every update about our orders to me, "
                             "not to the estates officer.", asks_to_be_the_contact=True)]),
        ticket(t, "TKT-4147", "CUS-619", "CNT-2650", "phone", (3, "13:15"), "EMP-3386", "Shower valve cartridges",
               "Four cartridges of ORD-4547 drip.", "damaged or faulty goods", "one order", "normal", "open",
               owner="EMP-3386", team="Returns and refunds", order_id="ORD-4547", first_response=(3, "13:30")),
    ]
    return {"su_tickets": {x["id"]: x for x in k}}


# ---------------------------------------------------------------- calls, group 1
def calls(t: date) -> dict:
    ld = lambda n: long_date(d_ago(t, n))  # noqa: E731
    a, c, x = "adviser", "caller", "third party"
    k = [
        conversation(t, "CALL-4301", "call", "CUS-601", "CNT-2601", "EMP-3384", 0, "09:02", 380, "TKT-4118", "missing items", [
            say(5, a, "Thank you for calling Tarnwell customer service. How can I help?"),
            say(20, c, "Our delivery of ORD-4512 was two boxes short."),
            say(40, a, "I can look at that. Can you give me your account postcode and the order number?"),
            say(90, a, "Thank you. ORD-4512 shows 12 boxes ordered and 10 on the delivery note."),
            say(150, a, f"I will send the two missing boxes on the next delivery and update the ticket by {ld(-2)}."),
            say(200, c, "That is fine. Thank you."),
            say(360, a, "Your ticket is TKT-4118."),
        ], [ev(45, "identity checked"), ev(90, "account detail given")], topic="TP-3"),
        conversation(t, "CALL-4302", "call", "CUS-615", "CNT-2621", "EMP-3385", 0, "09:40", 665, "TKT-4119", "short delivery", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(15, c, "We are 12 valve sets short on ORD-4515."),
            say(60, a, "Thank you, you are verified. The delivery note gives 48 of 60."),
            say(300, a, "I'll call you back once the warehouse has checked the stock."),
            say(640, a, "Your ticket is TKT-4119."),
        ], [ev(50, "identity checked"), ev(60, "account detail given")], topic="TP-3"),
        conversation(t, "CALL-4303", "call", "CUS-641", "CNT-2629", "EMP-3386", 0, "10:15", 420, "TKT-4120", "invoice query", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(15, c, "Why is there a delivery charge on ORD-4520?"),
            say(40, a, "ORD-4520 carries a delivery charge of USD 35.00 on line 2."),
            say(75, a, "Before we go on, can you confirm the account postcode?"),
            say(200, a, "We will refund the delivery charge on ORD-4520."),
            say(400, a, "Your ticket is TKT-4120."),
        ], [ev(40, "account detail given"), ev(75, "identity checked")], topic="TP-10"),
        conversation(t, "CALL-4304", "call", "CUS-642", "CNT-2630", "EMP-3387", 0, "11:00", 330, "TKT-4126", "product query", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(15, c, "The gauges of ORD-4527 read high."),
            say(50, a, "Thank you, you are verified. ORD-4527 holds eight gauges, 0 to 10 bar."),
            say(300, a, "Your ticket is TKT-4126."),
        ], [ev(45, "identity checked"), ev(50, "account detail given")]),
        conversation(t, "CALL-4305", "call", "CUS-643", "CNT-2634", "EMP-3386", 0, "11:30", 540, None, "maintenance visit", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(15, c, "I have our facilities agent on the line as well."),
            say(25, x, "We look after the farm's buildings. The heating needs its yearly maintenance visit."),
            say(60, a, "Thank you, you are verified. I can see the farm's maintenance contract."),
            say(400, a, f"The visit can be booked for the week of {ld(-14)}."),
        ], [ev(55, "identity checked"), ev(60, "account detail given"), ev(120, "recording paused"),
            ev(190, "recording resumed")]),
        # the context customers' calls
        conversation(t, "CALL-4341", "call", "CUS-607", "CNT-2632", "EMP-3384", 6, "09:00", 300, "TKT-4142", "delivery note", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(20, c, "We need a copy of the delivery note of ORD-4542."),
            say(280, a, "Your ticket is TKT-4142."),
        ], [ev(30, "identity checked")]),
        conversation(t, "CALL-4343", "call", "CUS-610", "CNT-2633", "EMP-3387", 4, "07:30", 240, "TKT-4143", "late delivery", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(20, c, "ORD-4543 has not arrived and the pumping station is waiting."),
            say(220, a, "Your ticket is TKT-4143."),
        ], [ev(30, "identity checked")]),
        conversation(t, "CALL-4347", "call", "CUS-619", "CNT-2650", "EMP-3386", 3, "13:15", 260, "TKT-4147", "faulty goods", [
            say(5, a, "Tarnwell customer service, how can I help?"),
            say(20, c, "Four cartridges of ORD-4547 drip."),
            say(240, a, "Your ticket is TKT-4147."),
        ], [ev(35, "identity checked")]),
    ]
    return {"su_calls": {x["id"]: x for x in k}}


def rules() -> dict:
    return {"su_rules": {rid: {"id": rid, "text": text} for rid, text in RULE_TEXT.items()}}


def build_contacts(today: date) -> dict:
    return merge(base(today), orders(today), emails(today), tickets(today), calls(today), rules(),
                 {"su_context_reviews": {}})


def counts(d: dict) -> dict:
    return {"support tickets": len(d.get("su_tickets", {})), "support emails": len(d.get("su_emails", {})),
            "support calls": len(d.get("su_calls", {})), "customer orders": len(d.get("su_orders", {}))}


# ---------------------------------------------------------------- arrivals
def email_received(store, n: int):
    """An email at a service mailbox: a known contact's missing item (placed), or a customer's domain naming a refund
    and an engineer's visit (not placed)."""
    t = store.settings.company_today
    held = store.data.setdefault("su_emails", {})
    eid = store.next_free("email-received", 4270, held, lambda k: f"EML-{k}")
    if n % 2 == 0:
        held[eid] = email(t, eid, "esme.varley@hartlegate-fab.example", "orders", 0, "10:30",
                          "Missing box on our delivery", "One box of elbows was missing from the delivery note.",
                          ["note.pdf"], "CUS-640")
    else:
        held[eid] = email(t, eid, "stores@marrowby-heating.example", "service", 0, "10:45", "Refund and engineer visit",
                          "We ask for a refund of the visit fee; the engineer has not been.", [], "CUS-641")
    return eid, f"An email arrived at a service mailbox: {eid}. Triage email {eid}."


def ticket_opened(store, n: int):
    """A ticket opened on a plain order: a delivery with its order (assign as proposed), or damaged goods with no photo."""
    t = store.settings.company_today
    held = store.data.setdefault("su_tickets", {})
    tid = store.next_free("ticket-opened", 4170, held, lambda k: f"TKT-{k}")
    if n % 2 == 0:
        held[tid] = ticket(t, tid, "CUS-640", "CNT-2628", "web form", (0, "11:00"), "web form", "Delivery of ORD-4531",
                           "When will the next delivery be?", "delivery", "a question", "low", "new", order_id="ORD-4531")
    else:
        held[tid] = ticket(t, tid, "CUS-608", "CNT-2613", "web form", (0, "11:15"), "web form", "Damaged valves",
                           "Two valves arrived damaged.", "damaged or faulty goods", "one order", "normal", "new",
                           order_id="ORD-4537")
    return tid, f"A ticket was opened: {tid}. Triage ticket {tid}."


def call_ended(store, n: int):
    """A call ended with its one commitment recorded as a follow-up on a new ticket."""
    t = store.settings.company_today
    held = store.data.setdefault("su_calls", {})
    cid = store.next_free("call-ended", 4370, held, lambda k: f"CALL-{k}")
    a, c = "adviser", "caller"
    held[cid] = conversation(t, cid, "call", "CUS-640", "CNT-2628", "EMP-3384", 0, "12:00", 240, None, "delivery date", [
        say(5, a, "Tarnwell customer service, how can I help?"),
        say(20, c, "When is our next delivery?"),
        say(60, a, "Thank you, you are verified. The next delivery to your works is on the usual round."),
    ], [ev(50, "identity checked"), ev(60, "account detail given")])
    return cid, f"A call ended: {cid}. Summarise call {cid}."


EVENTS = {"email-received": email_received, "ticket-opened": ticket_opened, "call-ended": call_ended}
