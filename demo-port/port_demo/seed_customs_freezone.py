"""Seed of the customs system, the free zone: the stock lines L01 to L06 of the Northgate Free Zone Bonded Warehouse (WHS-41),
the count calendar with each month's count, the balances on the day the stock records start, the stock movements FZM- and
the stock rules FZ-1 to FZ-9.

The count calendar holds four calendar months in a row, each with its count date: day 66, day 31, day 3 and day -24 (a day
ahead, so that month's count is not taken), counted back from the stock day. The stock day is the operator date, or the
nearest day before it from which the four counts fall in four months in a row (stock_day); the counts, the movements, their
declarations and their proof of export are all counted back from it. The stock records start on the first day of the month of
the first count date. A month runs from the day after the count before it to its own count date.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import MONTHS, NEVER_HELD, at

WAREHOUSE = "WHS-41"
COMPLIANCE_OFFICER = "Rhea Tamsel"
FZ7_TOLERANCE = "0.5"  # per cent of the expected closing balance
LISTED_KINDS = ["into-bond", "ex-bond to home use", "re-export", "recorded loss"]
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
               "December")

STOCK_RULES = [
    ("FZ-1", "A stock month runs from the day after the previous month's count date to its own count date, both from the count "
             "calendar. A month is reconciled only once its count is taken. A movement after the count date belongs to the next "
             "month."),
    ("FZ-2", "The opening balance of a line is its counted balance of the month before."),
    ("FZ-3", "The expected closing balance is the opening balance, plus into-bond, less ex-bond to home use, less re-export, less "
             "approved recorded losses. The system works it out."),
    ("FZ-4", "An ex-bond to home use names an import declaration held in the system. Where none is held, the exit is not "
             "supported; the quantity is still taken out as recorded."),
    ("FZ-5", "A re-export holds a proof of export: an issued transport document showing the goods shipped on board, or the free "
             "zone exit gate record. Where neither is held, the re-export is not proved; the quantity is still taken out as "
             "recorded."),
    ("FZ-6", "A recorded loss is taken out only when the free zone compliance officer has approved it, with the approver's name "
             "and the date. An unapproved loss is not taken out and is named on its line."),
    ("FZ-7", "The difference is the counted balance less the expected closing balance. A difference whose size is at most 0.5 per "
             "cent of the expected closing balance is within the tolerance; exactly 0.5 per cent is within it. A larger "
             "difference is a difference to explain, a shortage when below zero, a surplus when above."),
    ("FZ-8", "The rules list four kinds of movement: into-bond, ex-bond to home use, re-export, recorded loss. A movement of any "
             "other kind (a repack, a transfer to another bonded warehouse, a sample taken): the rules are silent, and the line's "
             "expected closing balance cannot be told."),
    ("FZ-9", "Every stock line of WHS-41 takes one row, including a line with no movement in the month."),
]

STOCK_LINES = [
    ("L01", "PTY-1159", "frozen fish fillets", "cartons"),
    ("L02", "PTY-1160", "knitted cotton shirts", "cartons"),
    ("L03", "PTY-1161", "laptop computers", "units"),
    ("L04", "PTY-1153", "ceramic floor tiles", "cartons"),
    ("L05", "PTY-1162", "olive oil in bottles", "cartons"),
    ("L06", "PTY-1159", "machine spare parts", "cases"),
]

COUNT_DAYS = [66, 31, 3, -24]  # September, October, November and December of 2026, as days before the stock day
# the counted balance of each line at each count; None: the count is not taken
COUNTED = [
    {"L01": 1250, "L02": 1000, "L03": 2000, "L04": 1360, "L05": 690, "L06": 75},
    {"L01": 1000, "L02": 800, "L03": 2000, "L04": 1200, "L05": 600, "L06": 75},
    {"L01": 1100, "L02": 488, "L03": 1400, "L04": 995, "L05": 822, "L06": 75},
    None,
]
START_BALANCES = {"L01": 1250, "L02": 1020, "L03": 2000, "L04": 1360, "L05": 690, "L06": 75}

# id, line, kind, quantity, day, and what the kind needs
MOVEMENTS = [
    # November
    ("FZM-6301", "L01", "into-bond", 400, 25, {}),
    ("FZM-6302", "L01", "ex-bond to home use", 300, 12, {"declaration_id": "DEC-6111"}),
    ("FZM-6303", "L02", "ex-bond to home use", 200, 20, {"declaration_id": "DEC-6112"}),
    ("FZM-6304", "L02", "re-export", 100, 17, {"proof_of_export": {"kind": "issued transport document",
                                                                 "document_set_id": "DOC-6216",
                                                                 "transport_document": "TCL-B-71688"}}),
    ("FZM-6305", "L02", "recorded loss", 12, 11, {"loss": {"reason": "water damage from a roof leak",
                                                           "approval": {"approver": COMPLIANCE_OFFICER, "day": 10}}}),
    ("FZM-6306", "L03", "re-export", 600, 7, {"proof_of_export": None}),
    ("FZM-6307", "L04", "ex-bond to home use", 200, 18, {"declaration_id": "DEC-6113"}),
    ("FZM-6308", "L05", "into-bond", 240, 24, {}),
    ("FZM-6309", "L05", "recorded loss", 18, 6, {"loss": {"reason": "cartons crushed in racking", "approval": None}}),
    # October
    ("FZM-6311", "L01", "ex-bond to home use", 150, 60, {"declaration_id": "DEC-6114"}),
    ("FZM-6312", "L01", "ex-bond to home use", 100, 45, {"declaration_id": "DEC-6115"}),
    ("FZM-6313", "L02", "ex-bond to home use", 120, 55, {"declaration_id": "DEC-6116"}),
    ("FZM-6314", "L02", "ex-bond to home use", 80, 40, {"declaration_id": "DEC-6117"}),
    ("FZM-6315", "L04", "ex-bond to home use", 160, 50, {"declaration_id": "DEC-6118"}),
    ("FZM-6316", "L05", "ex-bond to home use", 90, 35, {"declaration_id": "DEC-6119"}),
    # September
    ("FZM-6321", "L02", "repack", 40, 75, {"description": "40 cartons repacked into 20 cartons"}),
]


def day(today: date, n: int) -> str:
    return at(today, n, "00:00")[:10]


def stock_day(today: date) -> date:
    """The day the free zone's days are counted back from: the operator date, or the nearest day before it from which the four
    counts fall in four calendar months in a row and the first movement, the repack, is on or after the first of its month."""
    first_moved = max(row[4] for row in MOVEMENTS)
    while True:
        counts = [date.fromisoformat(day(today, n)) for n in COUNT_DAYS]
        months = [x.year * 12 + x.month for x in counts]
        if months == list(range(months[0], months[0] + len(counts))) and counts[0].day > first_moved - COUNT_DAYS[0]:
            return today
        today -= timedelta(days=1)


def month_key(iso: str) -> str:
    return iso[:7]


def month_name(key: str) -> str:
    y, m = key.split("-")
    return f"{MONTH_NAMES[int(m) - 1]} {y}"


def short_month(key: str) -> str:
    y, m = key.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def movement(today: date, row) -> dict:
    mid, line, kind, qty, n, extra = row
    out = {"id": mid, "warehouse_id": WAREHOUSE, "line": line, "kind": kind, "quantity": qty, "date": day(today, n),
           "declaration_id": None, "proof_of_export": None, "loss": None, "description": ""}
    for key, value in extra.items():
        if key == "loss":
            approval = value["approval"]
            out["loss"] = {"reason": value["reason"],
                           "approval": ({"approver": approval["approver"], "role": "free zone compliance officer",
                                         "approved_on": day(today, approval["day"])} if approval else None)}
        else:
            out[key] = value
    return out


def build_freezone(today: date) -> dict:
    today = stock_day(today)
    counts = [day(today, n) for n in COUNT_DAYS]
    start = counts[0][:8] + "01"
    calendar = {}
    for i, count_date in enumerate(counts):
        key = month_key(count_date)
        calendar[key] = {"month": key, "month_name": month_name(key), "warehouse_id": WAREHOUSE,
                         "starts_on": start if i == 0 else (date.fromisoformat(counts[i - 1]) + timedelta(days=1)).isoformat(),
                         "count_date": count_date,
                         "counted_balances": dict(COUNTED[i]) if COUNTED[i] is not None else None,
                         "counted_by": "the warehouse count team" if COUNTED[i] is not None else None}
    return {
        "cu_stock_lines": {x[0]: {"line": x[0], "warehouse_id": WAREHOUSE, "depositor_id": x[1], "goods": x[2], "unit": x[3]}
                           for x in STOCK_LINES},
        "cu_count_calendar": calendar,
        "cu_stock_start": {"opening": {"warehouse_id": WAREHOUSE, "records_start_on": start, "balances": dict(START_BALANCES)}},
        "cu_stock_movements": {row[0]: movement(today, row) for row in MOVEMENTS},
        "cu_stock_rules": {rid: {"id": rid, "text": text} for rid, text in STOCK_RULES},
    }


# ------------------------------------------------------------------ arrivals
LOSS_TEMPLATES = [  # line, quantity, the reason the loss record gives
    ("L04", 8, "cartons cracked in handling"),
    ("L01", 6, "cartons thawed after a power cut"),
    ("L05", 3, "cartons stained by leaking bottles"),
]


def stock_loss(store, n: int):
    """A loss recorded on the operator date, which lies in the month whose count is not taken."""
    moves = store.data.setdefault("cu_stock_movements", {})
    line, qty, reason = LOSS_TEMPLATES[n % len(LOSS_TEMPLATES)]
    goods, unit = next((x[2], x[3]) for x in STOCK_LINES if x[0] == line)
    mid = store.next_free("stock-loss", 6370, {*moves, *NEVER_HELD}, lambda k: f"FZM-{k}")
    moves[mid] = movement(store.settings.port_today, (mid, line, "recorded loss", qty, 0,
                                                      {"loss": {"reason": reason, "approval": None}}))
    return mid, (f"A loss of {qty} {unit} is recorded on stock line {line}, {goods}, of the free zone: \"{reason}\". It waits for "
                 f"the free zone compliance officer. Read free zone stock movement {mid}.")


EVENTS = {"stock-loss": stock_loss}  # the arrivals of this part: kind -> maker; seed_customs adds them to the system's
