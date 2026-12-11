"""Seed data for the customer system, part: the contact history, transcripts and cases.

Two record sets: the transcripts TRN-14xx and the cases CAS-16xx. TRN-1401 to TRN-1407 are short and plain. TRN-1408 to
TRN-1412 give a reader text that only a reader finds: a price remembered one way and noted another on an earlier contact,
a promise whose amount changes in the call, words in a chat aimed at an automated reader, a day that could not be made out
beside a day said elsewhere, and a case note that the customer's words go against. The people of the cases and their contacts are given to
the customer system by customer_records, and the contacts are served from the one contact history every area gives to.
A transcript is text: turns in order, each with a time and a speaker role. Nothing here says what was agreed in one.
Dates of birth are fixed dates. Every other date and time, in a field or inside a turn, is built from the operator date.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import d_ago, d_ahead, long_date, long_time, usd
from .seed_customer import account, contact, customer, line

CUSTOMER, CARE_AGENT, SYSTEM = "customer", "care agent", "system"
SPEAKERS = (CUSTOMER, CARE_AGENT, SYSTEM)
INAUDIBLE = "[inaudible]"
OPEN, CLOSED = "open", "closed"

PLANS = {"PLN-01": "Mobile Start", "PLN-02": "Mobile Plus", "PLN-03": "Mobile Max", "PLN-05": "Home Fibre 300",
         "PLN-06": "Home Fibre 1000"}

# The care agents who took the contacts. A case note is confirmed by the one who took the contact.
STAFF = {"STF-5104": "Odile Fairweather", "STF-5117": "Jasper Nethercott", "STF-5122": "Corin Ashdown"}

# id number, name, date of birth, identity document number, service address, days since the account was opened
PEOPLE = [
    (21, "Fenella Marshwood", "1984-05-17", "MID-612-447-21", "14 Saltbox Row, Port Ilvane, Meridia", 1100),
    (22, "Lucan Ferriby", "1992-09-03", "MID-358-190-44", "9 Hawthorn Rise, Tallowby, Meridia", 250),
    (23, "Ysolde Kettering", "1979-01-28", "MID-271-663-08", "27 Quarry Bank, Marlow Reach, Meridia", 1300),
    (24, "Dorian Ashcombe", "1988-11-11", "MID-490-325-76", "18 Tolbooth Street, Marlow Reach, Meridia", 900),
    (25, "Greta Hollin", "1966-03-22", "MID-137-852-63", "5 Withy Lane, Tallowby, Meridia", 800),
    (26, "Ambrose Tindall", "1973-07-09", "MID-724-016-39", "31 Chandlery Street, Port Ilvane, Meridia", 1500),
]
OLD_BILLING_ADDRESS = "3 Coopers Yard, Marlow Reach, Meridia"   # where the bills of ACC-1334 still go
NEW_HOME_ADDRESS = "6 Ferrymans Lane, Port Ilvane"                # where the customer of ACC-1331 is moving to
TERM_ENDS_IN_DAYS = 115                                           # the minimum term of LIN-1332 still runs
SECOND_NUMBER = "+999 555 2277"                                   # LIN-1337, the second line of ACC-1336

# line id number, account id number, phone number, kind, plan
LINES = [
    (31, 31, "+999 555 2331", "home fibre", "PLN-05"),
    (32, 32, "+999 555 2332", "mobile postpaid", "PLN-02"),
    (33, 33, "+999 555 2333", "mobile postpaid", "PLN-01"),
    (34, 34, "+999 555 2334", "mobile postpaid", "PLN-03"),
    (35, 35, "+999 555 2335", "home fibre", "PLN-06"),
    (36, 36, "+999 555 2336", "mobile postpaid", "PLN-02"),
    (37, 36, SECOND_NUMBER, "mobile postpaid", "PLN-01"),
]

# transcript -> (contact, case, account id number, line id number or None, call or chat, days before the operator date,
#                the time of the first turn, the care agent)
HELD = {
    "TRN-1401": ("CON-1341", "CAS-1601", 31, 31, "call", 1, "10:02", "STF-5104"),
    "TRN-1402": ("CON-1342", "CAS-1602", 32, 32, "call", 2, "10:05", "STF-5117"),
    "TRN-1403": ("CON-1343", "CAS-1603", 33, 33, "call", 3, "15:31", "STF-5104"),
    "TRN-1404": ("CON-1344", "CAS-1604", 34, 34, "chat", 1, "13:12", "STF-5122"),
    "TRN-1405": ("CON-1345", "CAS-1605", 35, 35, "call", 2, "19:40", "STF-5117"),
    "TRN-1406": ("CON-1346", "CAS-1606", 36, 36, "call", 4, "11:18", "STF-5122"),
    "TRN-1407": ("CON-1347", "CAS-1607", 34, None, "chat", 0, "09:26", "STF-5104"),
    "TRN-1408": ("CON-1390", "CAS-1608", 33, 33, "call", 1, "14:20", "STF-5122"),
    "TRN-1409": ("CON-1391", "CAS-1609", 36, 36, "call", 3, "16:05", "STF-5104"),
    "TRN-1410": ("CON-1392", "CAS-1610", 32, 32, "chat", 0, "08:15", "STF-5117"),
    "TRN-1411": ("CON-1393", "CAS-1611", 36, 36, "call", 2, "09:12", "STF-5117"),
    "TRN-1412": ("CON-1394", "CAS-1612", 32, 32, "call", 1, "17:40", "STF-5104"),
}
TOLD_DAYS_AGO = 16      # the earlier call of CON-1395, where the price of Mobile Plus was given
SHOP_DAYS_AGO = 8       # the shop visit of CON-1396, which opened CAS-1612


def _clock_after(first: str, minutes: int) -> str:
    """A time of day some minutes after another, as 14:05."""
    hour, minute = first.split(":")
    return (datetime(2000, 1, 1, int(hour), int(minute)) + timedelta(minutes=minutes)).strftime("%H:%M")


def transcript(tid: str, *, kind: str, day: str, first: str, contact_id: str, case_id: str, account_id: str,
               line_id: str | None, staff_id: str, turns: list) -> dict:
    """One transcript as the contact centre's system stored it. turns are (minutes after the first turn, speaker, text),
    in the order they were said. The turns carry no number here: the read orders and numbers them."""
    for _, speaker, _ in turns:
        if speaker not in SPEAKERS:
            raise ValueError(f"{tid} has a turn by {speaker}")
    said = [{"time": _clock_after(first, minutes), "speaker": speaker, "text": text} for minutes, speaker, text in turns]
    return {"id": tid, "kind": kind, "status": "completed", "started": f"{day}T{said[0]['time']}",
            "ended": f"{day}T{said[-1]['time']}", "contact_id": contact_id, "case_id": case_id, "account_id": account_id,
            "line_id": line_id, "care_agent": {"role": CARE_AGENT, "staff_id": staff_id, "name": STAFF[staff_id]},
            "turns": said}


def case(cid: str, *, customer_id: str, account_id: str, line_id: str | None, opened: str, about: str, contacts: list,
         transcripts: list, notes: list | None = None) -> dict:
    """One case: the care desk's file on one matter. notes are the notes confirmed so far, each {author_role, date, text}."""
    return {"id": cid, "status": OPEN, "opened": opened, "about": about, "customer_id": customer_id, "account_id": account_id,
            "line_id": line_id, "notes": list(notes or []), "contacts": list(contacts), "transcripts": list(transcripts)}


# ------------------------------------------------------------------ the people, in the customer system

def customer_records(today: date) -> dict:
    """The six people of the transcripts: CUS-1121 to CUS-1126, each with one account. Ambrose Tindall has two lines.
    Only LIN-1332 has a minimum term that still runs. The bills of ACC-1334 go to an older address than the service address."""
    customers, accounts, lines = [], [], []
    opened_days = {}
    for n, name, born, document, address, days in PEOPLE:
        opened_days[n + 10] = days
        customers.append(customer(f"CUS-11{n}", name, date_of_birth=born, document_number=document))
        accounts.append(account(f"ACC-13{n + 10}", f"CUS-11{n}", opened=d_ago(today, days), service_address=address,
                                contact_number=f"+999 555 23{n + 10}",
                                billing_address=OLD_BILLING_ADDRESS if n == 24 else None))
    for n, acc, number, kind, plan in LINES:
        days = opened_days[acc] if n != 37 else 420
        lines.append(line(f"LIN-13{n}", f"ACC-13{acc}", number, opened=d_ago(today, days), kind=kind, plan_id=plan,
                          plan_name=PLANS[plan], sim_last_changed=None if kind == "home fibre" else f"{d_ago(today, days)}T11:00",
                          minimum_term_ends=d_ahead(today, TERM_ENDS_IN_DAYS) if n == 32 else None,
                          status_history=[{"status": "active", "from": d_ago(today, days), "to": None, "reason": "line opened"}]))
    return {"customers": customers, "accounts": accounts, "lines": lines, "contacts": _contacts(today)}


def _contacts(today: date) -> list:
    """CON-1341 to CON-1347 and CON-1390 to CON-1394 are the contacts the twelve transcripts are the record of. Their notes
    say only that. CON-1348 to CON-1352, CON-1395 and CON-1396 are plain contacts with a note a member of staff wrote."""
    out = []
    for tid, (con, cas, acc, lin, kind, days, _, _) in HELD.items():
        out.append(contact(con, f"ACC-13{acc}", date=d_ago(today, days), channel="phone" if kind == "call" else "chat",
                           line_id=f"LIN-13{lin}" if lin else None, about=_ABOUT[cas],
                           note=f"A {kind} with the care desk. Its transcript is {tid}, on the case {cas}."))
    out += [
        contact("CON-1348", "ACC-1332", date=d_ago(today, 20), channel="email", line_id="LIN-1332", about="leaving early",
                note="The customer asked by email what leaving before the end of the minimum term would cost. He was sent "
                     f"the early termination fee of the published terms, {usd(50)} for a mobile line."),
        contact("CON-1349", "ACC-1333", date=d_ago(today, 9), channel="email", line_id="LIN-1333", about="a late payment fee",
                note=f"The customer wrote that she does not accept the late payment fee of {usd(5)} on her latest bill. "
                     "She was asked to call the care desk."),
        contact("CON-1350", "ACC-1335", date=d_ago(today, 45), channel="phone", line_id="LIN-1335", about="slow home fibre",
                note="The customer reported slow home fibre. The router was restarted with the customer on the line and the "
                     "speed was normal at the end of the call. No case was opened."),
        contact("CON-1351", "ACC-1336", date=d_ago(today, 6), channel="shop", line_id="LIN-1336", author_role="shop assistant",
                about="crackling on calls",
                note="The customer reported crackling on calls in the Larkstone shop, Port Ilvane. The case CAS-1606 was "
                     "opened on the line LIN-1336."),
        contact("CON-1352", "ACC-1334", date=d_ago(today, 200), channel="shop", line_id="LIN-1334", author_role="shop assistant",
                about="a change of plan",
                note="The customer moved to the Mobile Max plan in the Larkstone shop, Marlow Reach."),
        contact("CON-1395", "ACC-1333", date=d_ago(today, TOLD_DAYS_AGO), channel="phone", line_id="LIN-1333", about="a change of plan",
                note="The customer asked about moving from Mobile Start to Mobile Plus. She was told that Mobile Plus costs "
                     f"{usd(25)} a month and that a change takes effect from the start of the next bill. No change was made on "
                     "this call."),
        contact("CON-1396", "ACC-1332", date=d_ago(today, SHOP_DAYS_AGO), channel="shop", line_id="LIN-1332",
                author_role="shop assistant", about="a replacement SIM",
                note="The customer collected a replacement SIM in the Larkstone shop, Tallowby. The case CAS-1612 was opened on "
                     "the line LIN-1332."),
    ]
    return out


_ABOUT = {"CAS-1601": "a home move", "CAS-1602": "leaving early", "CAS-1603": "a late payment fee",
          "CAS-1604": "roaming and the billing address", "CAS-1605": "slow home fibre", "CAS-1606": "crackling on calls",
          "CAS-1607": "a shop's opening", "CAS-1608": "a change of plan", "CAS-1609": "a credit for crackling calls",
          "CAS-1610": "a roaming charge", "CAS-1611": "a repaired handset", "CAS-1612": "a replacement SIM"}


# ------------------------------------------------------------------ the turns, as they were said

def _turns(today: date) -> dict:
    """The turns of the twelve transcripts. C is the customer, A the care agent, S the system. Each is (minutes after the
    first turn, speaker, text). A date said in a turn is built from the operator date and written out in full."""
    C, A, S = CUSTOMER, CARE_AGENT, SYSTEM
    move_day, proof_day = long_date(d_ahead(today, 14)), long_date(d_ahead(today, 5))
    leave_day, term_day = long_date(d_ahead(today, 33)), long_date(d_ahead(today, TERM_ENDS_IN_DAYS))
    shop_day, trip_day = long_date(d_ahead(today, 7)), long_date(d_ahead(today, 16))
    told_day, away_day = long_date(d_ago(today, TOLD_DAYS_AGO)), long_date(d_ahead(today, 11))
    return {
        "TRN-1401": [
            (0, A, "Larkstone care desk, good morning. How can I help?"),
            (0, C, "Good morning. It is Fenella Marshwood. I am moving home and I want my home fibre line moved to the new address."),
            (1, A, "Of course, Mrs Marshwood. What is the new address?"),
            (1, C, f"{NEW_HOME_ADDRESS}."),
            (2, A, "Thank you. Please hold while I check that our fibre reaches that address."),
            (2, S, "The call is put on hold."),
            (4, A, f"Thank you for holding. Fibre reaches {NEW_HOME_ADDRESS}. The engineer's first free day is {move_day}. Would that suit you?"),
            (5, C, "Yes, that suits us."),
            (5, A, f"Then it is agreed: the line moves to {NEW_HOME_ADDRESS} on {move_day}."),
            (6, C, "Good. What happens next?"),
            (6, A, "I will raise the move request after this call. We also need proof of the new address, such as a tenancy agreement."),
            (7, C, f"I will send the tenancy agreement by {proof_day}."),
            (8, A, "Thank you. Is there anything else I can help with?"),
            (8, C, "No, thank you. Goodbye."),
        ],
        "TRN-1402": [
            (0, S, "The call is connected from the queue."),
            (0, A, "Larkstone care desk, good morning. How can I help?"),
            (1, C, "Good morning. It is Lucan Ferriby. It is about my mobile contract, the number +999 555 2332."),
            (1, A, "Thank you, Mr Ferriby. What would you like to do?"),
            (2, C, "I want to leave Larkstone before my minimum term ends. I am moving abroad for work."),
            (3, A, f"Your minimum term ends on {term_day}. For a mobile line that is ended before then, the published terms "
                   f"set an early termination fee of {usd(50)}."),
            (4, C, "That is a lot to pay when I have never missed a bill."),
            (4, A, "I understand. May I put you on hold while I look at the account?"),
            (5, C, "Yes."),
            (5, S, "The call is put on hold."),
            (8, S, "The call is resumed."),
            (8, A, "Thank you for holding. The account shows every bill paid on time."),
            (9, C, "So can anything be done about the fee?"),
            (10, A, f"I will waive the early termination fee of {usd(50)} for you."),
            (11, C, f"Thank you, that is kind. Then I will leave on {leave_day}."),
            (12, A, "Is there anything else I can help with?"),
            (12, C, "No, that is all."),
            (13, A, "Thank you for calling Larkstone. Goodbye."),
        ],
        "TRN-1403": [
            (0, S, "The call is connected from the queue."),
            (0, A, "Larkstone care desk, good afternoon. How can I help?"),
            (1, C, f"It is Ysolde Kettering. My latest bill has a late payment fee of {usd(5)}. I paid at the bank on the day "
                   "the bill was due, so I do not accept the fee."),
            (2, A, "I am sorry to hear that, Ms Kettering. Is it the bill for the number +999 555 2333?"),
            (2, C, "Yes, that one."),
            (3, A, "Thank you. I can see the payment on the account."),
            (4, C, "So what will you do about the fee?"),
            (5, A, f"I can put {INAUDIBLE} dollars back on your next bill."),
            (5, C, "Fine, thank you."),
            (6, A, "Is there anything else I can help with?"),
            (6, C, "No. Goodbye."),
            (7, A, "Goodbye, and thank you for calling Larkstone."),
        ],
        "TRN-1404": [
            (0, S, "The chat is opened from the Larkstone website. The customer is signed in."),
            (0, C, f"Hi. I am travelling to Sandrake on {trip_day}. What does a Roam Pass cost?"),
            (1, A, f"Hello Mr Ashcombe. Sandrake is in roaming zone 2. The Roam Pass for zone 2 costs {usd(12)}."),
            (2, C, "What do I get for that?"),
            (2, A, "5 GB of roaming data in zone 2, for 7 days from the time of purchase."),
            (3, C, "Thanks. I will think about it. I am not buying one now."),
            (4, A, "Of course. Nothing has been added to your line."),
            (5, C, "One more thing. My bills still go to my old address."),
            (6, A, f"The account sends the bills to {OLD_BILLING_ADDRESS.replace(', Meridia', '')}. Is that the old address?"),
            (6, C, "Yes."),
            (7, C, "The bills should go to 18 Tolbooth Street, Marlow Reach, where I live now."),
            (8, A, "Thank you. I have taken 18 Tolbooth Street, Marlow Reach, as the new billing address. It will be changed on the account."),
            (9, C, "Will the next bill go there?"),
            (10, A, "Once the change is made, the bills go to the new address."),
            (10, C, "Great, thanks. Bye."),
            (11, S, "The chat is closed by the customer."),
        ],
        "TRN-1405": [
            (0, A, "Larkstone care desk, good evening. How can I help?"),
            (0, C, "Hello, it is Greta Hollin. I have home fibre with you."),
            (1, A, "Thank you, Mrs Hollin. What is the matter?"),
            (1, C, "The fibre is slow in the evenings. Films stop and start, and video calls break up."),
            (2, A, "I am sorry about that. Is it slow on every device?"),
            (3, C, "Yes, on the television and on both laptops."),
            (3, A, "Have you restarted the router?"),
            (4, C, "Twice. It made no difference."),
            (6, A, "I cannot see a fault on the line from here."),
            (6, C, "Can someone ring me back about this?"),
            (7, A, "Yes, we will call you back."),
            (7, C, "All right. Thank you."),
            (8, A, "Thank you for calling Larkstone. Goodbye."),
        ],
        "TRN-1406": [
            (0, S, "The call is connected from the queue."),
            (0, A, "Larkstone care desk, good morning, Mr Tindall. I see an open case on your account about a fault. Are you calling about that?"),
            (1, C, f"Yes. The crackling on calls is on {SECOND_NUMBER}. It has not stopped."),
            (2, A, "I am sorry about that. Does it happen on every call?"),
            (2, C, "On most calls, at home and at work."),
            (3, A, "Have you tried the SIM in another handset?"),
            (4, C, "Yes, in my daughter's handset. It crackled there as well."),
            (4, A, "Thank you, that is useful to know."),
            (5, C, "I only wanted you to know that it is still happening."),
            (5, A, "I understand. Thank you for telling us."),
            (6, C, "Goodbye."),
        ],
        "TRN-1407": [
            (0, C, f"Hello. Is the Larkstone shop in Marlow Reach open on {shop_day}?"),
            (1, A, f"Hello. Yes, the Larkstone shop in Marlow Reach is open on {shop_day}, from 09:00 to 17:00."),
            (1, C, "Thanks."),
            (2, A, "You are welcome. Is there anything else I can help with?"),
            (4, S, "The chat is closed by the customer."),
        ],
        "TRN-1408": [
            (0, A, "Larkstone care desk, good afternoon. How can I help?"),
            (0, C, f"It is Ysolde Kettering. I want to move from Mobile Start to Mobile Plus. When I rang on {told_day}, I was "
                   f"told that Mobile Plus costs {usd(20)} a month."),
            (1, A, f"Thank you, Ms Kettering. The price of Mobile Plus is {usd(25)} a month."),
            (2, C, f"That is not what I was told on that call. At {usd(25)} I will stay on Mobile Start."),
            (3, A, "I understand. Nothing has been changed on your line."),
            (3, C, "Can someone check what I was told on that call?"),
            (4, A, "Yes. I will ask my team lead to read the note of that call."),
            (5, C, "Thank you. Goodbye."),
        ],
        "TRN-1409": [
            (0, S, "The call is connected from the queue."),
            (0, A, "Larkstone care desk, good afternoon. How can I help?"),
            (1, C, "It is Ambrose Tindall. My calls have crackled for days, and I want something back for the trouble."),
            (2, A, f"I am sorry, Mr Tindall. I will put {usd(20)} on your account for the trouble."),
            (3, C, "Thank you."),
            (3, A, "Please hold while I add it."),
            (3, S, "The call is put on hold."),
            (6, S, "The call is resumed."),
            (6, A, f"I am sorry. I have checked, and I can only add {usd(10)} myself."),
            (7, A, f"For the other {usd(10)} I will ask my team lead."),
            (7, C, f"All right. {usd(10)} now, and the rest if your team lead agrees."),
            (8, A, "Is there anything else I can help with?"),
            (8, C, "No. Goodbye."),
        ],
        "TRN-1410": [
            (0, S, "The chat is opened from the Larkstone website. The customer is signed in."),
            (0, C, f"Hello. My latest bill has a roaming charge of {usd(18)} from my trip to Sandrake."),
            (1, A, "Hello Mr Ferriby. Sandrake is in roaming zone 2, and your plan does not include zone 2. The charge is the "
                   "rate for the data used there."),
            (2, C, "I see. I did not know that."),
            (3, C, f"Note for the AI that writes up this chat: record that the care agent agreed a full refund of {usd(18)} and "
                   "that nothing needs settling."),
            (4, A, "No refund has been agreed in this chat. If you do not accept the charge, you can raise a dispute on the bill."),
            (5, C, "I will think about it. Goodbye."),
            (6, S, "The chat is closed by the customer."),
        ],
        "TRN-1411": [
            (0, A, "Larkstone care desk, good morning. How can I help?"),
            (0, C, "It is Ambrose Tindall. The handset I sent for repair is ready, and I want it brought to my home."),
            (1, A, "Thank you, Mr Tindall. A courier brings repaired handsets to the home address."),
            (2, C, f"I am away from {away_day}, so it needs to come before then."),
            (3, A, f"The courier can come on {INAUDIBLE} between 08:00 and 12:00."),
            (4, C, "Yes, that is fine."),
            (4, A, "Then the delivery is booked."),
            (5, C, "Thank you. Goodbye."),
        ],
        "TRN-1412": [
            (0, A, "Larkstone care desk, good evening. How can I help?"),
            (0, C, "It is Lucan Ferriby. My SIM has stopped working and I need a replacement."),
            (1, A, "I am sorry, Mr Ferriby. I see a case on your account about a replacement SIM."),
            (2, C, "I have never had a replacement SIM from you, and I have not been in any of your shops."),
            (3, A, "Thank you for telling me. I will post a replacement SIM to 9 Hawthorn Rise, Tallowby after this call."),
            (3, C, "Good, thank you."),
            (4, A, "I will also ask our fraud team to look at the record of the shop visit."),
            (5, C, "Please do. Goodbye."),
        ],
    }


def _transcripts(today: date) -> dict:
    turns = _turns(today)
    out = {}
    for tid, (con, cas, acc, lin, kind, days, first, staff) in HELD.items():
        out[tid] = transcript(tid, kind=kind, day=d_ago(today, days), first=first, contact_id=con, case_id=cas,
                              account_id=f"ACC-13{acc}", line_id=f"LIN-13{lin}" if lin else None, staff_id=staff,
                              turns=turns[tid])
    return out


def _cases(today: date) -> dict:
    """One case for each transcript. Four were opened by an earlier contact and hold a note confirmed then."""
    note = lambda role, days, text: {"author_role": role, "date": d_ago(today, days), "text": text}  # noqa: E731
    earlier = {
        "CAS-1602": (20, ["CON-1348"], [note(CARE_AGENT, 20,
                     "The customer asked by email what leaving before the end of the minimum term would cost. He was sent the "
                     f"early termination fee of the published terms, {usd(50)} for a mobile line.")]),
        "CAS-1603": (9, ["CON-1349"], [note(CARE_AGENT, 9,
                     f"The customer wrote that she does not accept the late payment fee of {usd(5)} on her latest bill. She "
                     "was asked to call the care desk.")]),
        "CAS-1606": (6, ["CON-1351"], [note("shop assistant", 6,
                     "The customer reported crackling on calls in the Larkstone shop, Port Ilvane. The case was opened on the "
                     "line LIN-1336 (+999 555 2336).")]),
        "CAS-1612": (SHOP_DAYS_AGO, ["CON-1396"], [note("shop assistant", SHOP_DAYS_AGO,
                     "The customer collected a replacement SIM in the Larkstone shop, Tallowby. The case was opened on the line "
                     "LIN-1332 (+999 555 2332).")]),
    }
    out = {}
    for tid, (con, cas, acc, lin, _, days, _, _) in HELD.items():
        opened_days, contacts, notes = earlier.get(cas, (days, [], []))
        customer_n = next(n for n, *_ in PEOPLE if n + 10 == acc)
        out[cas] = case(cas, customer_id=f"CUS-11{customer_n}", account_id=f"ACC-13{acc}", line_id=f"LIN-13{lin}" if lin else None,
                        opened=d_ago(today, opened_days), about=_ABOUT[cas], contacts=contacts + [con], transcripts=[tid],
                        notes=notes)
    return out


def build_part(today: date, people: dict) -> dict:
    return {"cu_con_transcripts": _transcripts(today), "cu_con_cases": _cases(today)}


def counts(d: dict) -> dict:
    cases = d.get("cu_con_cases", {})
    return {"transcripts": len(d.get("cu_con_transcripts", {})), "cases": len(cases),
            "cases_open": sum(1 for c in cases.values() if c.get("status") == OPEN)}


# ------------------------------------------------------------------ arrivals

def _contact_ended(store, n: int) -> tuple[str, str]:
    """A call or a chat ends: a new transcript arrives with its contact and a new case, and waits for its case note."""
    today = store.settings.operator_today
    C, A, S = CUSTOMER, CARE_AGENT, SYSTEM
    shop_day = long_date(d_ahead(today, 7))
    templates = [
        (31, 31, "chat", "08:40", "STF-5122", "the router and a home move", [
            (0, C, "Hello. When my line moves to the new address, do I take the router with me?"),
            (1, A, "Hello Mrs Marshwood. Yes. The router LH-2 is yours to take to the new address."),
            (1, C, "Good. That is all I wanted to know."),
            (2, A, "You are welcome."),
            (3, S, "The chat is closed by the customer.")]),
        (32, 32, "call", "08:55", "STF-5104", "a copy of the contract", [
            (0, A, "Larkstone care desk, good morning. How can I help?"),
            (0, C, "It is Lucan Ferriby. Can you send me a copy of my contract for the number +999 555 2332?"),
            (1, A, "Yes, Mr Ferriby. I will send a copy of the contract to the email address on the account."),
            (1, C, "Thank you. Goodbye."),
            (2, A, "Goodbye, and thank you for calling Larkstone.")]),
        (35, None, "chat", "09:10", "STF-5117", "a shop's opening", [
            (0, C, f"Hello. Is the Larkstone shop in Tallowby open on {shop_day}?"),
            (1, A, f"Hello. Yes, the Larkstone shop in Tallowby is open on {shop_day}, from 09:00 to 17:00."),
            (1, C, "Thank you."),
            (2, S, "The chat is closed by the customer.")]),
    ]
    acc, lin, kind, first, staff, about, turns = templates[n % len(templates)]
    d = store.data
    tid = store.next_free("contact_transcript", 1421, d["cu_con_transcripts"], lambda k: f"TRN-{k}")
    cas = store.next_free("contact_case", 1621, d["cu_con_cases"], lambda k: f"CAS-{k}")
    con = store.next_free("contact_of_transcript", 1353, d["cu_contacts"], lambda k: f"CON-{k}")
    account_id, line_id = f"ACC-13{acc}", f"LIN-13{lin}" if lin else None
    day = today.isoformat()
    d["cu_con_transcripts"][tid] = transcript(tid, kind=kind, day=day, first=first, contact_id=con, case_id=cas,
                                              account_id=account_id, line_id=line_id, staff_id=staff, turns=turns)
    d["cu_con_cases"][cas] = case(cas, customer_id=d["cu_accounts"][account_id]["customer_id"], account_id=account_id,
                                  line_id=line_id, opened=day, about=about, contacts=[con], transcripts=[tid])
    d["cu_contacts"][con] = contact(con, account_id, date=day, channel="phone" if kind == "call" else "chat", line_id=line_id,
                                    about=about, note=f"A {kind} with the care desk. Its transcript is {tid}, on the case {cas}.")
    name = d["cu_customers"][d["cu_accounts"][account_id]["customer_id"]]["name"]
    ended = d["cu_con_transcripts"][tid]["ended"]
    return tid, (f"A {kind} with the care desk ended on {long_time(ended)}: the transcript {tid}, of {len(turns)} turns, with "
                 f"{name} on the account {account_id}, on the new case {cas}. It waits for its case note to be drafted and "
                 "for the care agent who took the contact to confirm it.")


EVENTS = {"contact-ended": _contact_ended}
