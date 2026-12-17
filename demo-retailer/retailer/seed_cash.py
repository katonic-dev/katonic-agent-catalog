"""Cash office, version 1.5: yesterday's till sessions of six sites, every transaction rung up on them, the cash
movements, the safe log and the rules a session is reconciled against.

The six sites are the six whose shift log the stores system holds, and the cash differences here are the ones those
logs record. Every transaction is made by a fixed formula, so the same retailer date gives the same data. Planted,
and written out below: a cash drop keyed for less than the safe counted, a sale keyed as cash that the card terminal
took, a float that differs from what the last close left, a difference above tolerance that nothing explains and
nobody reported, a card payment taken twice, a paid-out above its limit and a missing transaction number. What a
careful reader should conclude is kept in its own record set (co_answers) and no operation serves it.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_base import VAT_RATE, money
from .seed_people import colleague_id
from .seed_range import PRODUCTS, SKUS
from .seed_stores import build_sites

NOTICE = "Rowanmere Group is simulated, and so are these rules. They are not the rules of any real retailer."
RESTAURANT_FLOAT, STORE_FLOAT = 100.00, 150.00
TOLERANCE, PAID_OUT_LIMIT, MATCH_MINUTES = 5.00, 20.00, 5

RULES = [
    {"rule_id": "CO-1", "title": "The float",
     "text": "A till opens with the float the last close left in the drawer. The standard float is USD 100.00 in a "
             "restaurant and USD 150.00 in a store. The float keyed at opening and the float left at the last close "
             "must be the same amount."},
    {"rule_id": "CO-2", "title": "Expected cash",
     "text": "Expected cash at close is the opening float, plus cash sales, minus cash refunds, plus cash paid in, "
             "minus cash paid out, minus cash drops. The difference is the cash counted minus the expected cash. A "
             "positive difference is over and a negative one is short."},
    {"rule_id": "CO-3", "title": "Tolerance and reporting",
     "text": "A difference of up to USD 5.00 either way is within tolerance: it is recorded and nothing more is done. "
             "Exactly 5.00 is within tolerance. A difference above that is reported to the site's manager on the same "
             "day, whatever is found later to explain it."},
    {"rule_id": "CO-4", "title": "Cash drops",
     "text": "Cash is dropped from a till to the safe on a numbered slip. Two colleagues count it into the safe and "
             "both ids are recorded with the amount they counted. The amount keyed on the till and the amount counted "
             "into the safe must be the same. Where they differ, the safe count stands: two people counted it."},
    {"rule_id": "CO-5", "title": "Card tenders and the terminal",
     "text": "Every card tender on a till carries the authorisation code of one payment on that till's card terminal, "
             "for the same amount. A terminal payment with no card tender is one of three things. With a cash sale of "
             "the same amount on the same till within 5 minutes, the tender was keyed wrongly: the sale was paid by "
             "card and the drawer is short by that amount on paper only. With a card sale of the same amount on the "
             "same till within 5 minutes, the card was charged twice for one sale. With neither, it is a payment with "
             "no sale. Exactly 5 minutes is within 5 minutes."},
    {"rule_id": "CO-6", "title": "Cash paid out",
     "text": "Cash is paid out of a till only for a small purchase for the site, up to USD 20.00, with the receipt "
             "reference and the id of the manager who approved. A paid-out of exactly 20.00 is inside the rule."},
    {"rule_id": "CO-7", "title": "Transaction numbers",
     "text": "A till numbers its transactions in sequence, one after the other, voids included. A number missing from "
             "the sequence is reported."},
    {"rule_id": "CO-8", "title": "Corrections",
     "text": "A record is corrected only by a named person, and only when another record supports the new figure: the "
             "safe log for a drop, the card terminal for a tender, the last close for a float. The first figure is "
             "kept beside the corrected one. Cash that no record explains is never corrected away."},
]
RULES_DOCUMENT = {
    "document": "Cash Office Rules", "version": "2.0", "owner": "Head of Finance Operations", "notice": NOTICE,
    "standard_float": {"restaurant": RESTAURANT_FLOAT, "store": STORE_FLOAT}, "tolerance": TOLERANCE,
    "paid_out_limit": PAID_OUT_LIMIT, "tender_match_minutes": MATCH_MINUTES, "currency": "USD", "rules": RULES,
    "what_the_rules_do_not_decide": "The rules say what the records show and what is done next. They do not say why "
                                    "cash is over or short, and they do not say that any colleague did anything wrong. "
                                    "A card payment taken twice is returned in the payments system, by a named person.",
}

# The dishes of Rowanmere Kitchen, with the prices the tills charge. Tax is included.
MENU = [
    ("MN-01", "Margherita pizza", 11.90), ("MN-02", "Beef pepperoni pizza", 13.50), ("MN-03", "Chicken tikka pizza", 13.90),
    ("MN-04", "Veggie supreme pizza", 12.90), ("MN-05", "Smoky barbecue chicken pizza", 14.20),
    ("MN-06", "Four cheese pizza", 12.60), ("MN-11", "Garlic bread", 4.50), ("MN-12", "Cheesy bread", 5.20),
    ("MN-13", "Baked chicken wings", 6.90), ("MN-14", "Potato wedges", 3.90), ("MN-15", "Grilled chicken wrap", 7.60),
    ("MN-16", "Falafel wrap", 7.40), ("MN-21", "Chocolate lava cake", 4.90), ("MN-22", "Glazed ring doughnut", 2.40),
    ("MN-23", "Hazelnut cream doughnut", 2.80), ("MN-24", "Date and cardamom muffin", 3.10),
]
_DISH = {m[0]: m for m in MENU}
_LINES = [(sku, PRODUCTS[sku]["name"], PRODUCTS[sku]["price"]) for sku in SKUS]

# site, till, opens, closes, transactions made by the formula
TILLS = [
    ("R-014", "T1", "10:50", "22:15", 24), ("R-014", "T2", "10:50", "22:10", 24),
    ("R-031", "T1", "10:50", "22:10", 24), ("R-031", "T2", "10:50", "19:30", 20),
    ("R-058", "T1", "10:50", "22:00", 24), ("R-058", "T2", "10:50", "22:05", 24),
    ("R-104", "T1", "10:50", "22:10", 24), ("R-104", "T2", "10:50", "21:20", 22),
    ("S-101", "T1", "06:50", "22:00", 36), ("S-101", "KIOSK", "07:00", "19:10", 30),
    ("S-104", "T4", "06:50", "22:00", 36), ("S-104", "T5", "06:50", "20:00", 44),
]
CASH_SITES = sorted({t[0] for t in TILLS})

# ---------------------------------------------------------------- what is planted, by (site, till)

# the difference each till recorded at its close: the figure the site's shift log gives. A till not here balanced.
RECORDED = {("R-014", "T1"): 4.50, ("R-031", "T2"): -35.00, ("R-058", "T1"): -2.00, ("R-104", "T2"): 22.00,
            ("S-101", "KIOSK"): -1.20, ("S-104", "T5"): -48.00}
# who was told of a difference above tolerance, and when: the shift log says so. R-104 told nobody.
REPORTED = {("R-031", "T2"): ("restaurant manager", "19:55"), ("S-104", "T5"): ("store manager", "20:25")}
# the float the last close left, where it is not the standard float
LAST_CLOSE = {("R-014", "T1"): 104.50}
# cash drops: time, the amount keyed on the till, the amount two people counted into the safe
DROPS = {
    ("R-014", "T1"): [("17:05", 60.00, 60.00)], ("R-014", "T2"): [("17:10", 40.00, 40.00)],
    ("R-031", "T1"): [("17:00", 60.00, 60.00)], ("R-058", "T1"): [("17:15", 40.00, 40.00)],
    ("R-104", "T1"): [("17:05", 60.00, 60.00)], ("R-104", "T2"): [("17:20", 40.00, 40.00)],
    ("S-101", "T1"): [("13:30", 100.00, 100.00), ("18:30", 60.00, 60.00)],
    ("S-101", "KIOSK"): [("14:00", 80.00, 80.00)],
    ("S-104", "T4"): [("13:40", 140.00, 140.00), ("18:40", 140.00, 140.00)],
    ("S-104", "T5"): [("16:40", 202.00, 250.00)],
}
DROP_KEYED_WRONGLY = ("S-104", "T5")
# cash paid out: time, amount, what for, receipt reference
PAID_OUT = {
    ("R-014", "T2"): [("15:40", 20.00, "Milk for the crew room", "RCPT-7731")],
    ("S-101", "T1"): [("11:20", 25.00, "Window cleaner", "RCPT-2208")],
    ("R-031", "T1"): [("12:10", 6.40, "Blue roll from the shop next door", "RCPT-9154")],
}
PAID_OUT_ABOVE_LIMIT = ("S-101", "T1")
# sales that are written out, not made by the formula: time, lines (id, quantity), tender
SALES = {
    ("R-031", "T2"): [("18:12", [("MN-03", 1), ("MN-02", 1), ("MN-15", 1)], "cash")],   # 35.00, paid by card in truth
    ("R-058", "T2"): [("13:41", [("MN-01", 2)], "card")],                               # 23.80, charged twice
    ("S-104", "T4"): [("14:05", [("HH-6102", 1), ("HH-6103", 1), ("FP-5804", 2)], "cash")],
}
TENDER_KEYED_WRONGLY, CHARGED_TWICE = ("R-031", "T2"), ("R-058", "T2")
# card payments the terminal holds that no card tender carries: time, amount
TERMINAL_EXTRAS = {("R-031", "T2"): [("18:13", 35.00)], ("R-058", "T2"): [("13:43", 23.80)]}
# refunds: time, the number of the formula's sale that is refunded (its first line, one unit), reason
REFUNDS = {
    ("R-058", "T1"): [("14:25", 3, "wrong item made")],
    ("R-104", "T1"): [("13:35", 5, "wrong item made")],
    ("S-101", "T1"): [("12:15", 3, "item faulty")],
    ("S-101", "KIOSK"): [("10:40", 2, "customer changed their mind")],
}
PRICE_REFUND = ("S-104", "T4", "14:18", 0.50, "Price difference on Laundry liquid, 1.5 litre: the shelf label said 8.49 "
                                               "and the till took 8.99")
# voids before payment: time, the number of the formula's sale whose basket was rung up and voided, reason
VOIDS = {("R-014", "T1"): [("12:42", 6, "customer changed their mind")], ("S-101", "KIOSK"): [("09:05", 1, "wrong item rung up")],
         ("S-104", "T5"): [("15:22", 9, "duplicate scan")]}
MISSING_NUMBER = ("S-104", "T4")   # one transaction number is skipped on this till
MISSING_AFTER = 20                 # after this many transactions


def minutes(hhmm: str) -> int:
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def hhmm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def short(site_id: str) -> str:
    return site_id.replace("-", "")


def session_id_of(site_id: str, till: str, on: date) -> str:
    return f"TS-{short(site_id)}-{on.strftime('%m%d')}-{till}"


def terminal_id_of(site_id: str, till: str) -> str:
    return f"{site_id}-{till}"


def authorisation_code(site_id: str, till: str, n: int) -> str:
    """The code of the n-th card payment of the day on one terminal. No two terminals share a code."""
    digit = "9" if till == "KIOSK" else till[1:]
    return f"{'7' if site_id.startswith('S-') else '3'}{int(site_id[2:]):03d}{digit}{n:02d}"


def _basket(restaurant: bool, k: int, i: int) -> list[tuple]:
    """The lines of the i-th sale on till k: (id, name, price, quantity). A line picked twice is one line."""
    out: dict = {}
    if restaurant:
        for j in range(1 + (i * 7 + k) % 3):
            item = MENU[(i * 5 + j * 3 + k * 2) % len(MENU)]
            out[item[0]] = (item, out.get(item[0], (item, 0))[1] + (2 if (i + j + k) % 5 == 0 else 1))
    else:
        for j in range(2 + (i * 3 + k) % 4):
            item = _LINES[(i * 11 + j * 7 + k * 13) % len(_LINES)]
            out[item[0]] = (item, out.get(item[0], (item, 0))[1] + (2 if (i + j) % 3 == 0 else 1))
    return [(item[0], item[1], item[2], qty) for item, qty in out.values()]


def _rows(lines: list[tuple]) -> list[dict]:
    return [{"line_no": n, "item_id": ident, "item": name, "quantity": qty, "unit_price": price, "amount": money(qty * price)}
            for n, (ident, name, price, qty) in enumerate(lines, start=1)]


def _cash_given(amount: float) -> float:
    """The notes a customer hands over: the next 5.00 at or above the amount."""
    fives = int(-(-round(amount * 100) // 500))
    return money(fives * 5)


def tender_totals(transactions: list[dict]) -> dict:
    """Cash and card taken and given back on a list of transactions."""
    out = {"cash_sales": 0.0, "cash_refunds": 0.0, "card_sales": 0.0, "card_refunds": 0.0}
    for t in transactions:
        if t["kind"] not in ("sale", "refund"):
            continue
        for x in t["tenders"]:
            key = f"{x['tender']}_{'sales' if t['kind'] == 'sale' else 'refunds'}"
            out[key] = money(out[key] + x["amount"])
    return out


def cash_position(session: dict, transactions: list[dict]) -> dict:
    """Where one till's cash stands by its own records, under rule CO-2. The seed and the system both use it."""
    tenders = tender_totals(transactions)
    moved = {kind: money(sum(m["amount"] for m in session["cash_movements"] if m["kind"] == kind))
             for kind in ("paid_in", "paid_out", "cash_drop")}
    expected = money(session["opening_float"] + tenders["cash_sales"] - tenders["cash_refunds"] + moved["paid_in"]
                     - moved["paid_out"] - moved["cash_drop"])
    return {"opening_float": session["opening_float"], **tenders, "paid_in": moved["paid_in"], "paid_out": moved["paid_out"],
            "cash_drops": moved["cash_drop"], "expected_cash": expected, "counted_cash": session["counted_cash"],
            "difference": money(session["counted_cash"] - expected)}


def build_cash(today: date) -> dict:
    day = today - timedelta(days=1)
    on, mmdd = day.isoformat(), day.strftime("%m%d")
    sites = build_sites()
    sessions, transactions, safe, answers = {}, {}, {}, {}
    slips: dict = {}
    for k, (site_id, till, opens, closes, count) in enumerate(TILLS):
        key = (site_id, till)
        restaurant = site_id.startswith("R-")
        sid = session_id_of(site_id, till, day)
        first = (11 * 60 if restaurant else 7 * 60) + 5
        last = minutes(closes) - 12
        step = (last - first) // count
        change_over = 16 * 60 if restaurant else 14 * 60 + 30
        manager = lambda m: colleague_id(site_id, 1 if m < change_over else 2)
        cashier = lambda m: colleague_id(site_id, (5 if m < change_over else 9) + k % 2)

        # --- the sales the formula makes, then the ones written out
        made = []
        for i in range(count):
            at = first + i * step + (i * 7 + k * 3) % 5
            lines = _basket(restaurant, k, i)
            total = money(sum(qty * price for _, _, price, qty in lines))
            if i % 17 == 9 and total > 25:
                tender = "split"
            else:
                tender = "cash" if (i * 3 + k) % 5 in (0, 3) else "card"
            made.append({"at": at, "kind": "sale", "lines": lines, "tender": tender, "n": i})
        formula_sales = list(made)
        for time, picks, tender in SALES.get(key, []):
            lines = [((_DISH[i][0], _DISH[i][1], _DISH[i][2], q) if i in _DISH else (i, PRODUCTS[i]["name"], PRODUCTS[i]["price"], q))
                     for i, q in picks]
            made.append({"at": minutes(time), "kind": "sale", "lines": lines, "tender": tender, "n": None})
        for time, n, reason in REFUNDS.get(key, []):
            sale = formula_sales[n]
            ident, name, price, _ = sale["lines"][0]
            made.append({"at": minutes(time), "kind": "refund", "lines": [(ident, name, price, 1)], "reason": reason,
                         "tender": "cash" if sale["tender"] in ("cash", "split") else "card", "refunds": sale, "n": None})
        if PRICE_REFUND[:2] == key:
            _, _, time, amount, reason = PRICE_REFUND
            sale = next(m for m in made if m["n"] is None and m["kind"] == "sale" and any(x[0] == "HH-6102" for x in m["lines"]))
            made.append({"at": minutes(time), "kind": "refund", "lines": [("HH-6102", "Price difference, Laundry liquid, 1.5 litre", amount, 1)],
                         "reason": reason, "tender": "cash", "refunds": sale, "n": None})
        for time, n, reason in VOIDS.get(key, []):
            made.append({"at": minutes(time), "kind": "void", "lines": formula_sales[n]["lines"], "reason": reason,
                         "tender": "", "n": None})
        made.sort(key=lambda m: (m["at"], m["kind"]))

        # --- numbers, tenders and the card terminal's codes
        number = 401 + k * 137
        cards = 0
        mine = []
        for position, m in enumerate(made):
            if key == MISSING_NUMBER and position == MISSING_AFTER:
                number += 1                                    # the number that is missing from the sequence
            total = money(sum(qty * price for _, _, price, qty in m["lines"]))
            tenders = []
            if m["kind"] == "void":
                pass
            elif m["tender"] == "cash":
                given = _cash_given(total) if m["kind"] == "sale" else total
                tenders = [{"tender": "cash", "amount": total, "cash_given": given, "change_given": money(given - total),
                            "authorisation_code": ""}]
            else:
                cash_part = 10.00 if m["tender"] == "split" else 0.0
                if cash_part:
                    tenders.append({"tender": "cash", "amount": cash_part, "cash_given": cash_part, "change_given": 0.0,
                                    "authorisation_code": ""})
                cards += 1
                tenders.append({"tender": "card", "amount": money(total - cash_part), "cash_given": None, "change_given": None,
                                "authorisation_code": authorisation_code(site_id, till, cards)})
            tid = f"TX-{short(site_id)}-{till}-{number:04d}"
            m["id"] = tid
            row = {"transaction_id": tid, "session_id": sid, "site_id": site_id, "till": till, "sequence_number": number,
                   "business_date": on, "time": hhmm(m["at"]), "rung_up_at": f"{on}T{hhmm(m['at'])}:00",
                   "cashier_id": cashier(m["at"]), "kind": m["kind"], "lines": _rows(m["lines"]), "total": total,
                   "tax_included": money(total * VAT_RATE / (1 + VAT_RATE)), "currency": "USD", "tenders": tenders,
                   "original_transaction_id": m["refunds"]["id"] if m["kind"] == "refund" else "",
                   "reason": m.get("reason", ""), "approver_id": "",
                   "after_payment": False if m["kind"] == "void" else None, "tender_corrections": []}
            transactions[tid] = row
            mine.append(row)
            number += 1

        # --- cash moved in and out of the drawer, and the safe log
        moves = []
        for time, keyed, counted in DROPS.get(key, []):
            n = slips[site_id] = slips.get(site_id, 0) + 1
            slip = f"DS-{short(site_id)}-{mmdd}-{n:02d}"
            at = minutes(time)
            moves.append({"movement_id": "", "kind": "cash_drop", "time": time, "amount": keyed, "slip_ref": slip,
                          "receipt_ref": "", "what_for": "", "keyed_by": cashier(at), "approved_by": manager(at),
                          "amount_first_keyed": None})
            entry = f"SF-{short(site_id)}-{mmdd}-{n:02d}"
            safe[entry] = {"entry_id": entry, "site_id": site_id, "business_date": on, "time": hhmm(at + 6),
                           "kind": "drop_received", "session_id": sid, "till": till, "slip_ref": slip,
                           "counted_amount": counted, "counted_by": [manager(at), colleague_id(site_id, 6 if at < change_over else 10)],
                           "currency": "USD"}
        for time, amount, what_for, receipt in PAID_OUT.get(key, []):
            at = minutes(time)
            moves.append({"movement_id": "", "kind": "paid_out", "time": time, "amount": amount, "slip_ref": "",
                          "receipt_ref": receipt, "what_for": what_for, "keyed_by": cashier(at), "approved_by": manager(at),
                          "amount_first_keyed": None})
        moves.sort(key=lambda x: x["time"])
        for n, move in enumerate(moves, start=1):
            move["movement_id"] = f"CM-{short(site_id)}-{till}-{n:02d}"

        standard = RESTAURANT_FLOAT if restaurant else STORE_FLOAT
        told = REPORTED.get(key)
        session = {
            "session_id": sid, "site_id": site_id, "site_name": sites[site_id]["name"], "till": till,
            "terminal_id": terminal_id_of(site_id, till), "business_date": on, "opened_at": opens, "closed_at": closes,
            "opened_by": colleague_id(site_id, 1), "closed_by": manager(minutes(closes)), "status": "closed",
            "standard_float": standard, "opening_float": standard, "opening_float_first_keyed": None,
            "last_close": {"business_date": (day - timedelta(days=1)).isoformat(), "float_left": LAST_CLOSE.get(key, standard)},
            "cash_movements": moves, "counted_cash": 0.0, "difference_recorded_at_close": 0.0,
            "difference_reported": {"to": told[0], "at": told[1]} if told else None,
            "transaction_count": len(mine), "first_sequence_number": mine[0]["sequence_number"],
            "last_sequence_number": mine[-1]["sequence_number"], "currency": "USD", "corrections": [], "notes": [],
        }
        # a drop leaves at least the float in the drawer, by the amount the safe counted, and a paid-out leaves cash too
        counted_of = {e["slip_ref"]: e["counted_amount"] for e in safe.values() if e["session_id"] == sid}
        true_moves = [{**x, "amount": counted_of.get(x["slip_ref"], x["amount"])} for x in moves]
        for n, move in enumerate(true_moves):
            before = [t for t in mine if t["time"] <= move["time"]]
            left = cash_position({**session, "cash_movements": true_moves[:n + 1]}, before)["expected_cash"]
            assert left >= (standard if move["kind"] == "cash_drop" else 20), (key, move["movement_id"], left)
        recorded = RECORDED.get(key, 0.0)
        session["counted_cash"] = money(cash_position(session, mine)["expected_cash"] + recorded)
        session["difference_recorded_at_close"] = recorded
        sessions[sid] = session

    def sid(key):
        return session_id_of(key[0], key[1], day)

    # --- what a careful reader should conclude, never served
    explained = {sid(DROP_KEYED_WRONGLY): ("drop_differs_from_the_safe_count", -48.00, "correct_the_drop"),
                 sid(TENDER_KEYED_WRONGLY): ("cash_sale_the_terminal_took_by_card", -35.00, "correct_the_tender"),
                 sid(("R-014", "T1")): ("float_differs_from_the_last_close", 4.50, "correct_the_float")}
    for key, recorded in RECORDED.items():
        s = sid(key)
        if s in explained:
            kind, amount, step = explained[s]
            answers[s] = {"outcome": "explained", "findings": [kind], "unexplained_amount": 0.0, "next_step": step}
        elif abs(recorded) <= TOLERANCE:
            answers[s] = {"outcome": "within_tolerance", "findings": [], "unexplained_amount": recorded, "next_step": "none"}
        else:
            answers[s] = {"outcome": "above_tolerance", "findings": ["difference_above_tolerance_not_reported"],
                          "unexplained_amount": recorded, "next_step": "report_to_the_manager"}
    answers[sid(CHARGED_TWICE)] = {"outcome": "balanced", "findings": ["card_payment_taken_twice"], "unexplained_amount": 0.0,
                                   "next_step": "return_the_card_payment"}
    answers[sid(PAID_OUT_ABOVE_LIMIT)] = {"outcome": "balanced", "findings": ["paid_out_above_the_limit"],
                                          "unexplained_amount": 0.0, "next_step": "report_to_the_manager"}
    answers[sid(MISSING_NUMBER)] = {"outcome": "balanced", "findings": ["transaction_number_missing"],
                                    "unexplained_amount": 0.0, "next_step": "report_to_the_manager"}
    for s in sessions:
        answers.setdefault(s, {"outcome": "balanced", "findings": [], "unexplained_amount": 0.0, "next_step": "none"})
    return {"co_sessions": sessions, "co_transactions": transactions, "co_safe_entries": safe, "co_answers": answers}
