"""Ledger, part 2: the five bank accounts with their statements and statement lines BSL-, the ledger items on each bank
account (cheques, payment files, direct debits, receipts, transfers), the matches the system or a person made, and the bank
rules BR-1 to BR-9.

Cases (finance/spec/02-close-and-controls.md, agent 2): 1010 on the days 3 and 31 before the company date, 1030 on the
days 4 and 3, 1015 and 1040 on the day 3. Plain records: a statement of each account for every working day from the day 28
to the day 3 and for the day 31, every line matched except those the cases name; the lines of the intercompany settlements
BSL-8261 to BSL-8264. No statement is held for a day that is not a working day, and none for the company date.

A statement's lines are the lines named here; the other lines the bank sent and the system matched are summed in
other_lines_matched (their count and their net amount), so each statement's closing balance follows from its opening
balance. The ledger's balance at the end of each day is worked out once, when the data is built, from the closing balance,
the lines not matched, the ledger items still open and the matches a person made between amounts that differ.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import add_working_days, at, d_ago, is_working_day
from .seed_ledger_journals import MONTHS

BR_RULES = [
    ("BR-1", "A reconciliation covers one bank account and one statement date. It states the bank's balance at the start of "
             "the day, before the day's lines, and at the end of the day. The system also works out the opening balance "
             "plus the lines; where that differs from the printed closing balance, both stand."),
    ("BR-2", "Match first, create second. A bank line is matched automatically only to a ledger item with an identical "
             "reference and the identical amount, dated within 5 working days of the line. A ledger item with an identical "
             "reference and another amount, or a date further apart, is the line's candidate, with the differences, for the "
             "treasury accountant. No item is offered on amount, date or party alone."),
    ("BR-3", "A bank fee or interest line that no ledger entry holds by its reference is an entry needed. The system checks "
             "that none exists first."),
    ("BR-4", "A receipt that no ledger item holds by its reference is an unknown receipt. Whose it is, is the treasury "
             "accountant's to find."),
    ("BR-5", "A ledger item not yet on the statement is a timing difference while it is within its days: a cheque, 5 working "
             "days after the issue date; a payment file, a direct debit, a receipt or a transfer, 1 working day after its "
             "date. The last day counts. It is within days when its last day is after the statement date, or when a "
             "statement up to its last day shows it clearing (the clearing line is named). It is overdue when the statement "
             "of its last day is held and shows no line for it; the system gives the working days past."),
    ("BR-6", "A transfer between two of the company's own accounts is reconciled on both sides. A transfer whose other side "
             "shows no bank line by the end of its last day is one side only, named as a control point."),
    ("BR-7", "One bank line may be matched to several ledger items only when their amounts add up to its whole amount."),
    ("BR-8", "The unexplained difference is the bank's closing balance, less the ledger's balance at the end of the day, "
             "less the unmatched bank lines, plus the unmatched ledger items (each with its sign, money out below zero). The "
             "system works it out and gives its size and its side. The account is reconciled only when it is exactly USD "
             "0.00. A difference is explained by items, never forced: a match a person made between amounts that differ is "
             "named with both amounts."),
    ("BR-9", "These rules cover payments, receipts, fees, interest and transfers between own accounts. A line the bank marks "
             "as a returned payment, or a line of any other kind: the rules hold nothing."),
]
BANK_ACCOUNTS = ("1010", "1015", "1030", "1035", "1040")
CLEAR_DAYS = {"cheque": 5, "payment file": 1, "direct debit": 1, "receipt": 1, "transfer": 1}

# The opening balances the cases fix: account -> {days ago: opening}. Any other first statement opens at the base.
ANCHORS = {"1010": {31: 529929.55, 3: 401711.15}, "1030": {4: 289968.40, 3: 241380.90}, "1015": {3: 609337.30},
           "1040": {3: 158226.40}, "1035": {}}
BASE = {"1010": 529929.55, "1015": 588420.10, "1030": 301245.70, "1035": 96410.20, "1040": 149870.35}
# The statements whose lines are exactly those named: the cases. Their other_lines_matched is nothing.
CASE_STATEMENTS = {("1010", 31), ("1010", 3), ("1030", 4), ("1030", 3), ("1015", 3), ("1040", 3)}
# 1040 on the day 3: the bank printed a closing balance USD 440.00 above its opening plus its lines.
PRINTED_CLOSING = {("1040", 3): 168358.80}
# Statements held outside the run of November statements, for the intercompany settlements of August.
SINGLE_STATEMENTS = {("1030", 89): 318640.25, ("1015", 88): 571204.80}


def _lines(today: date) -> list[tuple]:
    """line id, account, days ago, in or out, amount, reference, text, kind."""
    pr = f"PR-{d_ago(today, 4)}"
    fee_month = MONTHS[int(d_ago(today, 3)[5:7]) - 1].upper()
    return [
        ("BSL-8201", "1010", 3, "out", 1180.00, f"{pr}/VEN-525", "payment run, Harrowgate Office Supplies", "payment"),
        ("BSL-8202", "1010", 3, "out", 2316.40, "DD NETHERBY 1126", "direct debit, Netherby Security", "payment"),
        ("BSL-8203", "1010", 3, "out", 38.50, f"ACCOUNT FEE {fee_month}", "account fee", "fee"),
        ("BSL-8204", "1010", 3, "in", 2340.00, "REF 7733 STAINTON", "credit transfer", "receipt"),
        ("BSL-8205", "1010", 3, "out", 6720.00, f"{pr}/VEN-513", "payment run, Yarrow Lubricants", "payment"),
        ("BSL-8211", "1010", 31, "out", 8406.75, "TM-BATCH-1030", "payment batch", "payment"),
        ("BSL-8212", "1010", 31, "out", 4000.00, "TM-PAY-103002", "payment", "payment"),
        ("BSL-8213", "1010", 28, "out", 2955.30, "TM-PAY-110201", "payment", "payment"),
        ("BSL-8214", "1010", 27, "out", 4618.20, "CHQ-004371", "cheque paid", "payment"),
        ("BSL-8221", "1030", 4, "out", 85000.00, "JE-8121", "transfer to own account ending 7720", "transfer"),
        ("BSL-8222", "1030", 4, "in", 36412.50, "CBS-RA-2211", "credit transfer, Corrin Building Supplies", "receipt"),
        ("BSL-8231", "1015", 5, "in", 4350.00, "LFS-0412", "credit transfer, Lowther Fire Systems", "receipt"),
        ("BSL-8232", "1015", 3, "in", 18960.00, "ISS-7781", "credit transfer, Inchbrook Shipyard Services", "receipt"),
        ("BSL-8233", "1015", 3, "in", 6215.00, "WIRE 88120 NANTWELL", "incoming wire", "receipt"),
        ("BSL-8241", "1040", 3, "in", 12880.00, "DCX-5521", "credit transfer, Dellow Construction", "receipt"),
        ("BSL-8242", "1040", 3, "out", 3145.60, "TS-PAY-112702", "payment", "payment"),
        ("BSL-8243", "1040", 3, "out", 42.00, "CARD TERMINAL FEE", "card terminal fee", "fee"),
        ("BSL-8251", "1030", 3, "in", 2870.00, "RTN TD-PAY-112403 BENEFICIARY ACCOUNT CLOSED",
         "returned payment: beneficiary account closed", "returned payment"),
        ("BSL-8252", "1030", 3, "out", 11240.00, "TD-PAY-112701", "payment", "payment"),
        ("BSL-8253", "1030", 6, "out", 2870.00, "TD-PAY-112403", "payment, Axholme Lifting Gear", "payment"),
        ("BSL-8261", "1030", 89, "out", 60000.00, "JE-8141", "settlement to Tarnwell Manufacturing", "transfer"),
        ("BSL-8262", "1015", 88, "in", 60000.00, "JE-8141", "settlement from Tarnwell Distribution", "transfer"),
        ("BSL-8263", "1030", 31, "out", 45000.00, "JE-8131", "settlement to Tarnwell Manufacturing", "transfer"),
        ("BSL-8264", "1015", 28, "in", 45000.00, "JE-8131", "settlement from Tarnwell Distribution", "transfer"),
    ]


def _items(today: date) -> list[tuple]:
    """item id, account, days ago, kind, reference, amount (money out below zero), party, journal."""
    pr = f"PR-{d_ago(today, 4)}"
    return [
        ("LI-0001", "1010", 4, "payment file", f"{pr}/VEN-525", -1180.00, "VEN-525", None),
        ("LI-0002", "1010", 4, "payment file", f"{pr}/VEN-513", -6720.00, "VEN-513", None),
        ("LI-0003", "1010", 3, "direct debit", "DD NETHERBY 1126", -2361.40, "VEN-530", None),
        ("LI-0004", "1010", 17, "cheque", "CHQ-004402", -1960.00, "VEN-535", None),
        ("LI-0005", "1010", 5, "cheque", "CHQ-004418", -3275.00, "VEN-533", None),
        ("LI-0006", "1010", 31, "payment file", "TM-BATCH-1030", -5206.75, "VEN-509", None),
        ("LI-0007", "1010", 31, "payment file", "TM-BATCH-1030", -3200.00, "VEN-513", None),
        ("LI-0008", "1010", 31, "payment file", "TM-PAY-103002", -4000.00, "VEN-501", None),
        ("LI-0009", "1010", 31, "cheque", "CHQ-004371", -4618.20, "VEN-531", None),
        ("LI-0010", "1010", 28, "payment file", "TM-PAY-110201", -2955.30, "VEN-505", None),
        ("LI-0011", "1030", 4, "transfer", "JE-8121", -85000.00, None, "JE-8121"),
        ("LI-0012", "1035", 4, "transfer", "JE-8121", 85000.00, None, "JE-8121"),
        ("LI-0013", "1030", 4, "receipt", "CBS-RA-2211", 36412.50, "CUS-602", None),
        ("LI-0014", "1030", 3, "payment file", "TD-PAY-112701", -11240.00, "VEN-519", None),
        ("LI-0015", "1030", 6, "payment file", "TD-PAY-112403", -2870.00, "VEN-538", None),
        ("LI-0016", "1015", 3, "receipt", "ISS-7781", 18960.00, "CUS-608", None),
        ("LI-0017", "1015", 5, "receipt", "LFS-0412", 4500.00, "CUS-611", None),
        ("LI-0018", "1040", 3, "receipt", "DCX-5521", 12880.00, "CUS-603", None),
        ("LI-0019", "1040", 3, "payment file", "TS-PAY-112702", -3145.60, "VEN-537", None),
        ("LI-0020", "1030", 31, "transfer", "JE-8131", -45000.00, None, "JE-8131"),
        ("LI-0021", "1015", 28, "transfer", "JE-8131", 45000.00, None, "JE-8132"),
        ("LI-0022", "1030", 91, "transfer", "JE-8141", -60000.00, None, "JE-8141"),
        ("LI-0023", "1015", 88, "transfer", "JE-8141", 60000.00, None, "JE-8142"),
    ]


# match id, bank lines, ledger items, by (system or an employee), days ago, time
MATCHES = [
    ("MT-0001", ["BSL-8201"], ["LI-0001"], "system", 3, "06:10"),
    ("MT-0002", ["BSL-8205"], ["LI-0002"], "system", 3, "06:10"),
    ("MT-0003", ["BSL-8211"], ["LI-0006", "LI-0007"], "system", 31, "06:10"),
    ("MT-0004", ["BSL-8212"], ["LI-0008"], "system", 31, "06:10"),
    ("MT-0005", ["BSL-8213"], ["LI-0010"], "system", 28, "06:10"),
    ("MT-0006", ["BSL-8214"], ["LI-0009"], "system", 27, "06:10"),
    ("MT-0007", ["BSL-8221"], ["LI-0011"], "system", 4, "06:10"),
    ("MT-0008", ["BSL-8222"], ["LI-0013"], "system", 4, "06:10"),
    ("MT-0009", ["BSL-8231"], ["LI-0017"], "EMP-3010", 5, "15:20"),
    ("MT-0010", ["BSL-8232"], ["LI-0016"], "system", 3, "06:10"),
    ("MT-0011", ["BSL-8241"], ["LI-0018"], "system", 3, "06:10"),
    ("MT-0012", ["BSL-8242"], ["LI-0019"], "system", 3, "06:10"),
    ("MT-0013", ["BSL-8252"], ["LI-0014"], "system", 3, "06:10"),
    ("MT-0014", ["BSL-8253"], ["LI-0015"], "system", 6, "06:10"),
    ("MT-0015", ["BSL-8263"], ["LI-0020"], "system", 31, "06:10"),
    ("MT-0016", ["BSL-8264"], ["LI-0021"], "system", 28, "06:10"),
    ("MT-0017", ["BSL-8261"], ["LI-0022"], "system", 89, "06:10"),
    ("MT-0018", ["BSL-8262"], ["LI-0023"], "system", 88, "06:10"),
]


def c(x) -> int:
    return int(round(float(x) * 100))


def signed(line: dict) -> float:
    return line["amount"] if line["direction"] == "in" else -line["amount"]


def statement_id(account: str, day_iso: str) -> str:
    return f"ST-{account}-{day_iso}"


# ------------------------------------------------------------------ helpers the system reads with
def matches_of_line(d: dict, line_id: str) -> list[dict]:
    return [m for m in d.get("gl_matches", {}).values() if line_id in m.get("line_ids", [])]


def matches_of_item(d: dict, item_id: str) -> list[dict]:
    return [m for m in d.get("gl_matches", {}).values() if item_id in m.get("item_ids", [])]


def line_matched(d: dict, line_id: str) -> bool:
    return bool(matches_of_line(d, line_id))


def clearing_line(d: dict, item_id: str) -> dict | None:
    """The bank line an item is matched to, or None."""
    lines = d.get("gl_statement_lines", {})
    for m in matches_of_item(d, item_id):
        for lid in m.get("line_ids", []):
            if lid in lines:
                return lines[lid]
    return None


def open_items_at(d: dict, account: str, day: str) -> list[dict]:
    """Ledger items on the account dated on or before the day and not matched to a bank line dated on or before it."""
    out = []
    for item in d.get("gl_ledger_items", {}).values():
        if item["account"] != account or item["date"] > day:
            continue
        cl = clearing_line(d, item["id"])
        if cl is None or cl["date"] > day:
            out.append(item)
    return sorted(out, key=lambda x: (x["date"], x["id"]))


def unmatched_lines_on(d: dict, account: str, day: str) -> list[dict]:
    st = d.get("gl_statements", {}).get(statement_id(account, day)) or {}
    lines = d.get("gl_statement_lines", {})
    return [lines[lid] for lid in st.get("line_ids", []) if lid in lines and not line_matched(d, lid)]


def person_matches_up_to(d: dict, account: str, day: str) -> list[dict]:
    """Matches a person made on the account, on lines dated on or before the day, between amounts that differ."""
    out = []
    lines = d.get("gl_statement_lines", {})
    for m in d.get("gl_matches", {}).values():
        if m.get("by") == "system" or not m.get("line_ids"):
            continue
        first = lines.get(m["line_ids"][0])
        if first and first["account"] == account and first["date"] <= day and c(m.get("difference", 0)) != 0:
            out.append(m)
    return out


def worked_out_closing(d: dict, st: dict) -> float:
    lines = d.get("gl_statement_lines", {})
    total = c(st["opening_balance"]) + sum(c(signed(lines[lid])) for lid in st.get("line_ids", []) if lid in lines)
    total += c(st.get("other_lines_matched", {}).get("net_amount", 0.0))
    return total / 100


def last_day_to_clear(item: dict) -> str:
    return add_working_days(item["date"], CLEAR_DAYS.get(item["kind"], 1))


# ------------------------------------------------------------------ the builder
def build_bank(today: date) -> dict:
    lines = {}
    for lid, acct, day, direction, amount, ref, text, kind in _lines(today):
        lines[lid] = {"id": lid, "account": acct, "date": d_ago(today, day), "direction": direction, "amount": amount,
                      "reference": ref, "text": text, "kind": kind}
    items = {}
    for iid, acct, day, kind, ref, amount, party, jid in _items(today):
        items[iid] = {"id": iid, "account": acct, "date": d_ago(today, day), "kind": kind, "reference": ref,
                      "amount": amount, "party_id": party, "journal_id": jid}
    matches = {}
    for mid, lids, iids, by, day, clock in MATCHES:
        bank = sum(c(signed(lines[x])) for x in lids) / 100
        ledger = sum(c(items[x]["amount"]) for x in iids) / 100
        matches[mid] = {"id": mid, "line_ids": lids, "item_ids": iids, "by": by, "at": at(today, day, clock),
                        "bank_amount": bank, "ledger_amount": ledger, "difference": (c(ledger) - c(bank)) / 100}
    # the statement days: every working day from the day 28 to the day 3, and the day 31
    days = [31] + [n for n in range(28, 2, -1) if is_working_day(today - timedelta(days=n))]
    statements = {}
    for acct in BANK_ACCOUNTS:
        anchors = ANCHORS[acct]
        opening = anchors.get(days[0], BASE[acct])
        for i, n in enumerate(days):
            iso = d_ago(today, n)
            if n in anchors:
                opening = anchors[n]
            mine = sorted((x for x in lines.values() if x["account"] == acct and x["date"] == iso), key=lambda x: x["id"])
            case_sum = sum(c(signed(x)) for x in mine)
            later_anchor = next(((k, anchors[k]) for k in days[i + 1:] if k in anchors), None)
            if (acct, n) in CASE_STATEMENTS:
                other, count = 0, 0
            elif later_anchor is not None:
                plain_between = [k for k in days[i:days.index(later_anchor[0])] if (acct, k) not in CASE_STATEMENTS]
                case_between = sum(c(signed(x)) for k in days[i:days.index(later_anchor[0])]
                                   for x in lines.values() if x["account"] == acct and x["date"] == d_ago(today, k))
                gap = c(later_anchor[1]) - c(opening) - case_between
                share = int(gap / len(plain_between))
                other = gap - share * (len(plain_between) - 1) if len(plain_between) == 1 else share
                count = 2 + (n % 4)
            else:
                other = ((n * 7919) % 900000) - 450000  # cents
                count = 2 + (n % 4)
            closing = (c(opening) + case_sum + other) / 100
            sid = statement_id(acct, iso)
            statements[sid] = {"id": sid, "account": acct, "date": iso, "opening_balance": round(opening, 2),
                               "line_ids": [x["id"] for x in mine],
                               "other_lines_matched": {"count": count, "net_amount": other / 100},
                               "closing_balance_printed": PRINTED_CLOSING.get((acct, n), closing),
                               "received_at": add_working_days(iso, 1) + "T06:00"}
            opening = closing
    # the bridging day before an anchor took the rest of the gap: put it right where the share was rounded
    for acct in BANK_ACCOUNTS:
        for n, want in ANCHORS[acct].items():
            if n not in days:
                continue
            idx = days.index(n)
            if idx == 0:
                continue
            prev = statements[statement_id(acct, d_ago(today, days[idx - 1]))]
            if (acct, days[idx - 1]) in CASE_STATEMENTS:
                continue
            got = (c(prev["opening_balance"]) + sum(c(signed(lines[x])) for x in prev["line_ids"])
                   + c(prev["other_lines_matched"]["net_amount"]))
            fix = c(want) - got
            if fix:
                prev["other_lines_matched"]["net_amount"] = (c(prev["other_lines_matched"]["net_amount"]) + fix) / 100
                prev["closing_balance_printed"] = want
    for (acct, n), opening in SINGLE_STATEMENTS.items():
        iso = d_ago(today, n)
        mine = [x for x in lines.values() if x["account"] == acct and x["date"] == iso]
        closing = (c(opening) + sum(c(signed(x)) for x in mine)) / 100
        sid = statement_id(acct, iso)
        statements[sid] = {"id": sid, "account": acct, "date": iso, "opening_balance": opening,
                           "line_ids": [x["id"] for x in mine], "other_lines_matched": {"count": 0, "net_amount": 0.0},
                           "closing_balance_printed": closing, "received_at": add_working_days(iso, 1) + "T06:00"}
    data = {"gl_statement_lines": lines, "gl_ledger_items": items, "gl_matches": matches, "gl_statements": statements}
    # the ledger's balance at the end of each day
    for st in statements.values():
        base = c(worked_out_closing(data, st))
        unmatched = sum(c(signed(x)) for x in unmatched_lines_on(data, st["account"], st["date"]))
        open_items = sum(c(x["amount"]) for x in open_items_at(data, st["account"], st["date"]))
        person = sum(c(m["difference"]) for m in person_matches_up_to(data, st["account"], st["date"]))
        st["ledger_balance_end_of_day"] = (base - unmatched + open_items + person) / 100
    return {**data, "gl_bank_rules": {rid: {"id": rid, "text": text} for rid, text in BR_RULES}}
