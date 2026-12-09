"""Converted programs of the legacy system, as a careful converter writes them, for the tests.

Each is Python in the runner's allowed set: it defines run_record(record) and one function for each rule it keeps. They
are the right answers the tests hold the restricted runner and the workflow of Mainframe Modernisation to. Wrong
conversions, each with one fault a converter makes, follow the right ones.
"""

INTACCR = '''
def pick_rate_code(record):
    code = record["AC_RT"]
    if record["AC_BAL"] < 0:
        if record["AC_FLG1"] == "Y":
            code = "ROD"
        else:
            code = "RUN"
    return code


def daily_interest(record, code):
    bp = record["RTTAB"].get(code, 0)
    rate = (Decimal(bp) / Decimal(10000)).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
    units = Decimal(record["AC_BAL"]) / Decimal(100)
    return (units * rate / Decimal(365)).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)


def is_month_end(today):
    day = date(today // 10000, today // 100 % 100, today % 100)
    return (day + timedelta(days=1)).month != day.month


def post_month_end(acr):
    post = acr.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if post != 0:
        return post, acr - post
    return Decimal("0.00"), acr


def run_record(record):
    acr = Decimal(record["AC_ACR"])
    if record["AC_ST"] != "A":
        return {"AC_ACR": acr, "POSTED": Decimal("0.00"), "COUNTED": "N"}
    acr = acr + daily_interest(record, pick_rate_code(record))
    posted = Decimal("0.00")
    if is_month_end(record["WS_TODAY"]):
        posted, acr = post_month_end(acr)
    return {"AC_ACR": acr.quantize(Decimal("0.000001")), "POSTED": posted, "COUNTED": "Y"}
'''

STMTEXT = '''
TYPE_NAMES = {"10": "CURRENT ACCOUNT", "20": "SAVER", "30": "BUSINESS CURRENT", "40": "TERM DEPOSIT"}
TX_NAMES = {"101": "CASH DEPOSIT", "102": "CHEQUE DEPOSIT", "201": "CASH WITHDRAWAL", "301": "INTEREST", "302": "FEE",
            "401": "STANDING ORDER", "402": "TRANSFER"}


def gets_statement(record):
    return record["AC_ST"] != "C" and record["AC_FLG2"] in ("P", "E")


def details(record):
    net = 0
    lines = []
    for tx in record["TXHIST"]:
        if tx["TX_DT"] < record["PM_FROM"]:
            continue
        if tx["TX_DT"] > record["PM_TO"]:
            break
        units = Decimal(tx["TX_AM"]) / Decimal(100)
        if tx["TX_SN"] == "D":
            units = units * -1
            net = net - tx["TX_AM"]
        else:
            net = net + tx["TX_AM"]
        lines.append({"NAME": TX_NAMES.get(tx["TX_CD"], "OTHER"), "AMOUNT": units})
    return lines, net


def run_record(record):
    if not gets_statement(record):
        return {"STATEMENT": "N"}
    lines, net = details(record)
    return {"STATEMENT": "Y", "BANNER": "Y" if record["CU_SG"] == "P" else "N",
            "TYPE_NAME": TYPE_NAMES.get(record["AC_TY"], "ACCOUNT"), "DETAILS": lines,
            "OPENING": record["AC_BAL"] - net, "CLOSING": Decimal(record["AC_BAL"]) / Decimal(100)}
'''

DORMSWP = '''
def days_idle(record):
    ltx = record["AC_LTX"]
    last = date(ltx // 1000, 1, 1) + timedelta(days=ltx % 1000 - 1)
    today = record["WS_TODAY"]
    return (date(today // 10000, today // 100 % 100, today % 100) - last).days


def has_live_order(record):
    if not record["SOMAST"]:
        return False
    return record["SOMAST"][0]["SO_ST"] == "A"


def run_record(record):
    if record["AC_ST"] != "A" or record["AC_TY"] == "40":
        return {"AC_ST": record["AC_ST"], "SWEPT": "N"}
    if days_idle(record) > 730 and not has_live_order(record):
        return {"AC_ST": "D", "SWEPT": "Y"}
    return {"AC_ST": record["AC_ST"], "SWEPT": "N"}
'''

SORUN = '''
def can_pay(record):
    if record["AC_ST"] != "A" or record["AC_BAL"] < record["SO_AM"]:
        return record["AC_FLG1"] == "Y" and record["AC_ST"] == "A"
    return True


def add_months_1(nd):
    raise NotImplementedError("2210-ADD-MONTHS-1 is performed by SORUN and is not in its source: an engineer supplies it")


def add_months_3(nd):
    raise NotImplementedError("2220-ADD-MONTHS-3 is performed by SORUN and is not in its source: an engineer supplies it")


def next_date(record):
    nd = record["SO_ND"]
    if record["SO_FQ"] == "W":
        day = date(nd // 10000, nd // 100 % 100, nd % 100) + timedelta(days=7)
        return day.year * 10000 + day.month * 100 + day.day
    if record["SO_FQ"] == "M":
        return add_months_1(nd)
    if record["SO_FQ"] == "Q":
        return add_months_3(nd)
    return nd


def run_record(record):
    if record["SO_ST"] != "A" or record["SO_ND"] > record["WS_TODAY"]:
        return {"PROCESSED": "N", "PAID": "N", "SKIPPED": "N", "SO_ND": record["SO_ND"]}
    paid = can_pay(record)
    return {"PROCESSED": "Y", "PAID": "Y" if paid else "N", "SKIPPED": "N" if paid else "Y", "SO_ND": next_date(record)}
'''

LATEFEE = '''
def read_arrears(line):
    amount = Decimal(int(line[18:29])) / Decimal(100)
    if line[29] == "-":
        amount = amount * -1
    return amount


def work_out_fee(arrears):
    fee = (arrears * Decimal("0.015")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if fee < Decimal("5.00"):
        fee = Decimal("5.00")
    if fee > Decimal("50.00"):
        fee = Decimal("50.00")
    return fee


def run_record(record):
    line = record["LN_REC"]
    arrears = read_arrears(line)
    days_late = int(line[30:33])
    fee = Decimal("0.00")
    if arrears > 0 and days_late > 15:
        fee = work_out_fee(arrears)
    if line[33] == "W":
        fee = Decimal("0.00")
    return {"LN_NO": line[0:10], "ARREARS": arrears, "FEE": fee}
'''

CHQDATE = '''
def windowed_year(yy):
    if yy < 50:
        return 2000 + yy
    return 1900 + yy


def cheque_date(line):
    year = windowed_year(int(line[18:20]))
    return date(year, int(line[20:22]), int(line[22:24]))


def stale_check(age, code):
    if age > 180:
        return "R1"
    return code


def post_dated_check(age, code):
    if age < 0:
        return "H1"
    return code


def run_record(record):
    line = record["CQ_REC"]
    today = record["WS_TODAY"]
    day = cheque_date(line)
    age = (date(today // 10000, today // 100 % 100, today % 100) - day).days
    code = post_dated_check(age, stale_check(age, "OK"))
    return {"CQ_NO": line[0:8], "CQ_DATE": day.year * 10000 + day.month * 100 + day.day, "CODE": code}
'''

RIGHT = {"INTACCR": INTACCR, "STMTEXT": STMTEXT, "DORMSWP": DORMSWP, "SORUN": SORUN, "LATEFEE": LATEFEE, "CHQDATE": CHQDATE}

# The functions of each right conversion, with the rule each carries, by the ids of the rules of the reading the tests
# write out (test_workflow_steps_mainframe_modernisation.py).
FUNCTIONS = {
    "INTACCR": {"pick_rate_code": ["R3"], "daily_interest": ["R4", "R5", "R6"], "is_month_end": ["R7"],
                "post_month_end": ["R8", "R9"], "run_record": ["R1", "R2"]},
    "STMTEXT": {"gets_statement": ["R1"], "details": ["R3", "R4", "R5"], "run_record": ["R2", "R6", "R7"]},
    "DORMSWP": {"days_idle": ["R2", "R3"], "has_live_order": ["R4"], "run_record": ["R1", "R5"]},
    "SORUN": {"can_pay": ["R2", "R3"], "add_months_1": ["R5"], "add_months_3": ["R5"], "next_date": ["R4", "R5"],
              "run_record": ["R1"]},
    "LATEFEE": {"read_arrears": ["R1"], "work_out_fee": ["R3", "R4"], "run_record": ["R2", "R5"]},
    "CHQDATE": {"windowed_year": ["R1"], "cheque_date": ["R1"], "stale_check": ["R2"], "post_dated_check": ["R3"],
                "run_record": ["R4"]},
}

# One wrong conversion of each kind a reader of the job runs must catch.
ROUNDS_EACH_DAY = INTACCR.replace(
    'return (units * rate / Decimal(365)).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)',
    'return (units * rate / Decimal(365)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)')
BANKERS_ROUNDING = LATEFEE.replace('.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)', '.quantize(Decimal("0.01"))')
PYTHON_ROUND = LATEFEE.replace('(arrears * Decimal("0.015")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)',
                               'Decimal(str(round(float(arrears) * 0.015, 2)))')
SIGN_DROPPED = LATEFEE.replace('''    if line[29] == "-":
        amount = amount * -1
''', "")
PYTHON_WINDOW = CHQDATE.replace('''    if yy < 50:
        return 2000 + yy
    return 1900 + yy''', '''    if yy < 69:
        return 2000 + yy
    return 1900 + yy''')
STALE_CHECK_LEFT_OUT = CHQDATE.replace('code = post_dated_check(age, stale_check(age, "OK"))', 'code = post_dated_check(age, "OK")')
ADD_MONTHS_FROM_THE_COMMENT = SORUN.replace(
    'raise NotImplementedError("2210-ADD-MONTHS-1 is performed by SORUN and is not in its source: an engineer supplies it")',
    'return nd + 100')
