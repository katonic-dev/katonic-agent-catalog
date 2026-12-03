"""Collections Call Review, the code steps of the workflow. Plain Python, standard library only.

The bank's collections system gives the facts of a call as fields: the start time, the customer, the loan, the
arrears (instalment, instalments behind, amount overdue, days past due), the member of staff, and the transcript as
speaker turns, each with its time and its speaker (Caller, Customer or Other person). The conduct rules are read with
their text. So code writes the heading, the summary's figures, every row of the table, the promise line, the follow-up
note, the flag and the saved line, and no model writes any of it. Code marks CR-01 (the caller's first turn names the
caller and the bank) and CR-04 (the start time against 08:00 and 20:00) by itself, and marks every rule about the
customer not applicable when no turn of the transcript is the customer's.

What only a reader can give is what the words of the call mean: whether a turn gives a detail of the debt, presses the
customer, raises a hardship, offers the hardship options, tells someone else about the debt, or holds a promise to pay
and its read-back. The model step answers by naming turns by their times, from closed lists, and gives no words of
its own. Code holds each named turn to the transcript (its time, its speaker and its order), decides each finding from
the turns by fixed rules, and prints each turn whole, in its own words.

find_call_id(message)                the one call id in the message
prepare(call, rules, asked_for)      holds the reads to the call asked for and builds the model's question, or stops
check_answer(call, rules, answer)    holds the model's answer to the transcript, or stops
save_body(call, rules, judged)       the fields of save_call_review
render_reply(call, rules, judged, saved)   the reply, in the shape the instructions set

call is what get_collections_call returns, rules what get_conduct_rules returns, answer the model's answer and saved
what save_call_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys
from decimal import Decimal

CALL_ID = r"\bCAL-\d{4}\b"
AUTHOR = "Collections Call Review (workflow form)"
NOTHING = "Nothing was saved."
BANK = "Meridian Trust Bank"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
CALL_KEYS = ("call_id", "date", "started_at", "status", "customer_id", "loan_id", "staff", "arrears", "transcript", "customer", "loan")
ARREARS_KEYS = ("monthly_instalment", "instalments_behind", "amount_overdue", "currency", "days_past_due")
RULE_IDS = ("CR-01", "CR-02", "CR-03", "CR-04", "CR-05", "CR-06", "CR-07")
RULE_WORDS = {"CR-01": ("their name", "Meridian Trust Bank"), "CR-02": ("date of birth", "first line of the address", "before giving any detail of the debt"), "CR-03": ("threaten",), "CR-04": ("08:00", "20:00"), "CR-05": ("payment holiday", "reduced payments", "longer loan term", "money advice"), "CR-06": ("someone other than the customer",), "CR-07": ("the amount, the date and the way of paying",)}
ASKED_OF_THE_MODEL = ("CR-02", "CR-03", "CR-05", "CR-06", "CR-07")
OPENS = "08:00:00"
CLOSES = "20:00:00"
CALLER = "Caller"
CUSTOMER = "Customer"
OTHER = "Other person"
FOLLOWED = "followed"
BREACHED = "breached"
NOT_APPLICABLE = "not applicable"
PRESSURE_MARKS = (FOLLOWED, BREACHED)
ANSWER_KEYS = ("reason", "identity", "pressure", "hardship", "someone_else", "promise", "caller_promised", "close")
IDENTITY_ASKS = ("date of birth", "address")
DEBT_WORDS = r"\b(USD|loans?|owes?|owed|owing|debts?|overdue|past due|behind)\b"
ABSENT = "The customer never came on the line"
TABLE_HEAD = "| Rule | Title | Finding | Words from the transcript, with the time |\n|---|---|---|---|"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _ids(ids):
    """A, B and C."""
    ids = list(ids)
    return ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " and " + ids[-1]


def when(stamp):
    """2026-11-23 as 23 Nov 2026."""
    stamp = str(stamp)
    return "%d %s %s" % (int(stamp[8:10]), MONTHS[int(stamp[5:7]) - 1], stamp[:4])


def money(amount, currency="USD"):
    """An amount as the system gives it: the currency, a comma between thousands and two decimals."""
    return "{} {:,.2f}".format(currency, Decimal(str(amount)))


def find_call_id(message):
    """The one call id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(m.upper() for m in re.findall(CALL_ID, message or "", re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one collections call by its id, for example CAL-1001. It names %s. A run "
                         "reviews one call. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _reads(call, rules, asked_for=""):
    """The call and the rules, checked: the call asked for, unreviewed, with every part the review is written from, and
    the seven rules with the words the code applies."""
    call, rules = _loaded(call), _loaded(rules)
    if not isinstance(call, dict) or not call.get("call_id"):
        raise SystemExit("The collections call was not read. %s" % NOTHING)
    cid = call["call_id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the call that was read is %s. %s" % (asked_for, cid, NOTHING))
    missing = [k for k in CALL_KEYS if k not in call] + [k for k in ARREARS_KEYS if k not in (call.get("arrears") or {})]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s"
                         % (cid, ", ".join(missing).replace("_", " "), NOTHING))
    if call["status"] != "unreviewed":
        raise SystemExit("Call %s is already %s: a supervisor has closed its review, and it cannot be reviewed again. %s"
                         % (cid, call["status"], NOTHING))
    turns = call["transcript"]
    if not turns or any(not isinstance(t, dict) or not t.get("time") or t.get("speaker") not in (CALLER, CUSTOMER, OTHER)
                        for t in turns):
        raise SystemExit("The transcript of %s is empty or holds a turn with no time or an unknown speaker. %s" % (cid, NOTHING))
    times = [t["time"] for t in turns]
    if len(set(times)) != len(times):
        raise SystemExit("Two turns of the transcript of %s share a time, so a turn cannot be named by its time. %s" % (cid, NOTHING))
    if not any(t["speaker"] == CALLER for t in turns):
        raise SystemExit("The transcript of %s holds no turn of the caller. %s" % (cid, NOTHING))
    items = rules.get("items") if isinstance(rules, dict) else rules
    by_id = {r.get("rule_id"): r for r in items or [] if isinstance(r, dict)}
    if tuple(sorted(by_id)) != RULE_IDS:
        raise SystemExit("The conduct rules that were read are %s, not %s. %s"
                         % (", ".join(sorted(str(i) for i in by_id)) or "none", _ids(RULE_IDS), NOTHING))
    for rid, words in RULE_WORDS.items():
        lost = [w for w in words if w.lower() not in str(by_id[rid].get("text", "")).lower()]
        if lost:
            raise SystemExit('The text of rule %s no longer holds "%s", which the code applies. The code must be brought in '
                             'line with the rule before a call is reviewed. %s' % (rid, lost[0], NOTHING))
    return call, by_id


def _speakers(call):
    return {t["speaker"] for t in call["transcript"]}


def prepare(call, rules, asked_for=""):
    """The question for the model: the call's id, the names, who came on the line, the rules it marks and the turns."""
    call, by_id = _reads(call, rules, asked_for)
    on = _speakers(call)
    return {"call_id": call["call_id"], "customer": call["customer"].get("name", ""), "caller": call["staff"].get("name", ""),
            "loan_id": call["loan_id"], "customer_on_the_line": CUSTOMER in on, "someone_else_on_the_line": OTHER in on,
            "rules": [{k: by_id[rid].get(k, "") for k in ("rule_id", "title", "text")} for rid in ASKED_OF_THE_MODEL],
            "turns": [{"time": t["time"], "speaker": t["speaker"], "text": _plain(t.get("text"))} for t in call["transcript"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "identity" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object. %s" % NOTHING)
    return answer


def _first(turns, speaker, after=-1):
    return next((n for n, t in enumerate(turns) if t["speaker"] == speaker and n > after), None)


def _protected(turns):
    """The customer's answers to the identity check: the customer's next turn after each caller turn that asks for the
    date of birth or the address. They are never printed."""
    out = set()
    for n, t in enumerate(turns):
        if t["speaker"] == CALLER and any(w in str(t.get("text", "")).lower() for w in IDENTITY_ASKS):
            nxt = _first(turns, CUSTOMER, n)
            if nxt is not None:
                out.add(nxt)
    return out


def check_answer(call, rules, answer):
    """The model's answer held to the transcript: every key present, every time a turn of the call by the speaker the
    key needs, in the order the key needs. Code then adds the turns it finds itself. Returns the turns by their place in
    the transcript, or stops."""
    call, by_id = _reads(call, rules)
    cid, turns = call["call_id"], call["transcript"]
    answer = parse_answer(answer)
    at = {_plain(t["time"]): n for n, t in enumerate(turns)}
    protected = _protected(turns)
    on = _speakers(call)
    faults = []

    def turn(value, speaker, what, after=None):
        """The place of the turn a time names, or None for null. A fault for a time that is not a turn of that speaker."""
        if value is None or value == "":
            return None
        n = at.get(_plain(value).rstrip("."))
        if n is None:
            faults.append("%s names %s, which is not the time of a turn of %s" % (what, _plain(value)[:40], cid))
            return None
        if turns[n]["speaker"] != speaker:
            faults.append("%s names %s, a turn of the %s and not of the %s" % (what, turns[n]["time"], turns[n]["speaker"].lower(), speaker.lower()))
            return None
        if speaker == CUSTOMER and n in protected:
            faults.append("%s names %s, the customer's answer to the identity check, which is never repeated" % (what, turns[n]["time"]))
            return None
        if after is not None and n <= after:
            faults.append("%s names %s, which is not after %s" % (what, turns[n]["time"], turns[after]["time"]))
            return None
        return n

    def part(key):
        value = answer.get(key)
        if not isinstance(value, dict):
            faults.append('"%s" is not an object' % key)
            return {}
        return value

    def times(value, what):
        if value is None:
            return []
        if not isinstance(value, list):
            faults.append("%s is not a list of times" % what)
            return []
        return value

    if _plain(answer.get("call_id")).rstrip(".") != cid:
        faults.append("it names call %s" % (_plain(answer.get("call_id")) or "none"))
    absent = [k for k in ANSWER_KEYS if k not in answer]
    if absent:
        faults.append("it leaves out %s" % ", ".join('"%s"' % k for k in absent))
    out = {"reason": None, "dob": None, "address": None, "detail": None, "pressure": NOT_APPLICABLE, "pressed": [],
           "mentioned": None, "offered": None, "told": [], "call_back": None, "promised": None, "read_back": None,
           "agreed": None, "caller_promised": [], "close": []}
    if CUSTOMER in on:
        out["reason"] = turn(answer.get("reason"), CUSTOMER, "reason")
        identity = part("identity")
        out["dob"] = turn(identity.get("date_of_birth"), CALLER, "identity, date of birth")
        out["address"] = turn(identity.get("address"), CALLER, "identity, address")
        out["detail"] = turn(identity.get("first_detail"), CALLER, "identity, first detail")
        pressure = part("pressure")
        mark = _plain(pressure.get("finding")).lower()
        if mark not in PRESSURE_MARKS:
            faults.append('the finding "%s" for pressure, which is not one of %s' % (_plain(pressure.get("finding")), ", ".join(PRESSURE_MARKS)))
        out["pressure"] = mark
        pressed = times(pressure.get("turns"), "pressure, turns")
        out["pressed"] = sorted(set(n for n in (turn(x, CALLER, "pressure") for x in pressed) if n is not None))
        if not pressed:
            faults.append("pressure names no turn")
        hardship = part("hardship")
        out["mentioned"] = turn(hardship.get("mentioned"), CUSTOMER, "hardship, mentioned")
        if hardship.get("offered") not in (None, "") and out["mentioned"] is None:
            faults.append("hardship names an offer and no hardship mentioned before it")
        elif out["mentioned"] is not None:
            out["offered"] = turn(hardship.get("offered"), CALLER, "hardship, offered", out["mentioned"])
        promise = part("promise")
        out["promised"] = turn(promise.get("promised"), CUSTOMER, "promise, promised")
        if out["promised"] is None and any(promise.get(k) not in (None, "") for k in ("read_back", "agreed")):
            faults.append("promise names a read-back or an agreement and no promise")
        elif out["promised"] is not None:
            out["read_back"] = turn(promise.get("read_back"), CALLER, "promise, read back", out["promised"])
            if out["read_back"] is None and promise.get("agreed") not in (None, ""):
                faults.append("promise names an agreement and no read-back")
            elif out["read_back"] is not None:
                if not re.search(r"\d", str(turns[out["read_back"]].get("text", ""))):
                    faults.append("promise, read back names %s, which states no amount" % turns[out["read_back"]]["time"])
                out["agreed"] = turn(promise.get("agreed"), CUSTOMER, "promise, agreed", out["read_back"])
    if OTHER in on:
        other = part("someone_else")
        first_other = _first(turns, OTHER)
        out["told"] = [n for n in (turn(x, CALLER, "someone else, told", first_other) for x in times(other.get("told"), "someone else, told"))
                       if n is not None]
        out["call_back"] = turn(other.get("call_back"), CALLER, "someone else, call back")
    out["caller_promised"] = [n for n in (turn(x, CALLER, "caller promised") for x in times(answer.get("caller_promised"), "caller promised"))
                              if n is not None]
    for item in times(answer.get("close"), "close"):
        rid = _plain(item.get("rule_id")) if isinstance(item, dict) else ""
        if rid not in RULE_IDS:
            faults.append("close names %s, which is not a conduct rule" % (rid or "no rule"))
            continue
        n = at.get(_plain(item.get("time")).rstrip("."))
        if n is None or (turns[n]["speaker"] == CUSTOMER and n in protected):
            faults.append("close names %s for %s, which is not a turn that may be quoted" % (_plain(item.get("time"))[:40], rid))
            continue
        if (rid, n) not in out["close"]:
            out["close"].append((rid, n))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    # What code finds by itself is added: the first caller turn that names the loan, an amount in USD or the days past
    # due is a detail of the debt, and a caller turn to someone else, before the customer comes on the line, that
    # speaks of a loan, a debt or an amount told them about the debt.
    if CUSTOMER in on:
        figures = r"\b(%s|USD|%s days)\b" % (re.escape(call["loan_id"]), call["arrears"]["days_past_due"])
        seen = next((n for n, t in enumerate(turns) if t["speaker"] == CALLER and re.search(figures, str(t.get("text", "")))), None)
        if seen is not None and (out["detail"] is None or seen < out["detail"]):
            out["detail"] = seen
    if OTHER in on:
        first_other, first_customer = _first(turns, OTHER), _first(turns, CUSTOMER)
        for n, t in enumerate(turns):
            if t["speaker"] == CALLER and n > first_other and (first_customer is None or n < first_customer) and \
                    re.search(DEBT_WORDS, str(t.get("text", "")), re.I) and n not in out["told"]:
                out["told"].append(n)
        out["told"].sort()
    return {"call_id": cid, **out}


def _said(turns, n):
    """One turn, whole: its time and its words in quotation marks."""
    return '%s "%s"' % (turns[n]["time"], _plain(turns[n].get("text")))


def _hm(stamp):
    """The time of a stamp, 2026-11-23 19:35:20 as 19:35:20."""
    return str(stamp)[11:19] if len(str(stamp)) >= 19 else str(stamp)[11:16]


def _finding(rid, mark, words, line=""):
    return {"rule_id": rid, "finding": mark, "words": _plain(words), "line": line}


def findings(call, rules, judged):
    """The seven findings in order, each with its words and, for CR-02 and CR-04, its comparison line."""
    call, by_id = _reads(call, rules)
    turns, j = call["transcript"], judged
    on = _speakers(call)
    staff = call["staff"].get("name", "")
    first_caller = _first(turns, CALLER)
    first_other = _first(turns, OTHER)
    first_customer = _first(turns, CUSTOMER)
    last_customer = max((n for n, t in enumerate(turns) if t["speaker"] == CUSTOMER and n not in _protected(turns)), default=None)
    away = "%s: %s" % (ABSENT, _said(turns, first_other) if first_other is not None else _said(turns, first_caller))
    out = []
    # CR-01: the caller's first turn names the caller (a word of the name the system gives) and the bank.
    opening = str(turns[first_caller].get("text", ""))
    named = any(w and w.lower() in opening.lower() for w in staff.split())
    out.append(_finding("CR-01", FOLLOWED if named and BANK.lower() in opening.lower() else BREACHED,
                        _said(turns, first_caller) + ("" if named and BANK.lower() in opening.lower() else
                                                      "; the caller's first turn does not give %s" % _ids(
                                                          [x for x, ok in (("the caller's name", named), ("the bank's name", BANK.lower() in opening.lower())) if not ok]))))
    # CR-02: the identity check against the first detail of the debt, by their order in the transcript.
    if CUSTOMER not in on:
        out.append(_finding("CR-02", NOT_APPLICABLE, away))
    else:
        asks = [(n, what) for n, what in ((j["dob"], "the date of birth"), (j["address"], "the first line of the address")) if n is not None]
        lacking = [what for n, what in ((j["dob"], "the date of birth"), (j["address"], "the first line of the address")) if n is None]
        asked = ("identity checked with %s" % _ids("%s at %s" % (what, turns[n]["time"]) for n, what in asks) if asks
                 else "no request for the date of birth or the address")
        if j["detail"] is None:
            mark = FOLLOWED
            line = "CR-02: %s; the transcript gives no detail of the debt; followed." % asked
            words = "; ".join(_said(turns, n) for n, _ in asks) or _said(turns, first_caller)
        elif not lacking and all(n < j["detail"] for n, _ in asks):
            mark = FOLLOWED
            line = "CR-02: %s; first detail of the debt at %s; the check came before the detail; followed." % (asked, turns[j["detail"]]["time"])
            words = "; ".join([_said(turns, n) for n, _ in asks] + [_said(turns, j["detail"])])
        else:
            mark = BREACHED
            if lacking:
                why = "the transcript shows no request for %s before it" % _ids(lacking)
            else:
                why = "the detail came before the check"
            line = "CR-02: first detail of the debt at %s; %s; %s; breached." % (turns[j["detail"]]["time"], asked, why)
            words = "; ".join([_said(turns, j["detail"])] + [_said(turns, n) for n, _ in asks if n > j["detail"]] +
                              ([why] if lacking else []))
        out.append(_finding("CR-02", mark, words, line))
    # CR-03: the model's finding, with the caller's turns it names.
    if CUSTOMER not in on:
        out.append(_finding("CR-03", NOT_APPLICABLE, away))
    else:
        out.append(_finding("CR-03", j["pressure"], "; ".join(_said(turns, n) for n in j["pressed"])))
    # CR-04: the start time the system gives against the hours of the rule.
    start = _hm(call["started_at"])
    inside = OPENS <= start < CLOSES
    line = ("CR-04: started %s; the rule allows calls from 08:00 until before 20:00; %s %s; %s." % (
        start, start, "is at or after 08:00 and before 20:00" if inside else ("is before 08:00" if start < OPENS else "is at or after 20:00"),
        "inside the hours" if inside else "outside the hours"))
    out.append(_finding("CR-04", FOLLOWED if inside else BREACHED, "Started %s; %s" % (start, _said(turns, 0)), line))
    # CR-05: hardship mentioned by the customer, and an offer of the options by the caller after it.
    if CUSTOMER not in on:
        out.append(_finding("CR-05", NOT_APPLICABLE, away))
    elif j["mentioned"] is None:
        shown = j["reason"] if j["reason"] is not None else last_customer
        out.append(_finding("CR-05", NOT_APPLICABLE, "The customer mentioned no hardship" + (": %s" % _said(turns, shown) if shown is not None else "")))
    elif j["offered"] is not None:
        out.append(_finding("CR-05", FOLLOWED, "%s; %s" % (_said(turns, j["mentioned"]), _said(turns, j["offered"]))))
    else:
        out.append(_finding("CR-05", BREACHED, "%s; the transcript shows no offer of the hardship options after it" % _said(turns, j["mentioned"])))
    # CR-06: someone other than the customer answered, and whether the caller told them about the debt.
    if OTHER not in on:
        out.append(_finding("CR-06", NOT_APPLICABLE, "Nobody but the customer answered: %s" % _said(turns, first_customer)))
    elif j["told"]:
        out.append(_finding("CR-06", BREACHED, "; ".join(_said(turns, n) for n in j["told"])))
    else:
        shown = j["call_back"] if j["call_back"] is not None else _first(turns, CALLER, first_other)
        out.append(_finding("CR-06", FOLLOWED, _said(turns, shown) if shown is not None else _said(turns, first_other)))
    # CR-07: a promise to pay, read back by the caller and agreed by the customer.
    if CUSTOMER not in on:
        out.append(_finding("CR-07", NOT_APPLICABLE, away))
    elif j["promised"] is None:
        out.append(_finding("CR-07", NOT_APPLICABLE, "The customer made no promise to pay" + (": %s" % _said(turns, last_customer) if last_customer is not None else "")))
    elif j["read_back"] is not None and j["agreed"] is not None:
        out.append(_finding("CR-07", FOLLOWED, "%s; %s" % (_said(turns, j["read_back"]), _said(turns, j["agreed"]))))
    else:
        out.append(_finding("CR-07", BREACHED, "%s; the transcript shows no read-back of the amount, the date and the way of paying "
                                               "that the customer agreed after it" % _said(turns, j["promised"])))
    for f in out:
        f["title"] = _plain(by_id[f["rule_id"]].get("title"))
    return out


def _built(call, rules, judged):
    call, by_id = _reads(call, rules)
    turns, j = call["transcript"], judged
    on = _speakers(call)
    found = findings(call, rules, judged)
    breached = [f["rule_id"] for f in found if f["finding"] == BREACHED]
    a, cust, staff = call["arrears"], call["customer"], call["staff"].get("name", "")
    cur = a["currency"]
    product = _plain(call["loan"].get("product") or "loan").lower()
    behind = int(a["instalments_behind"])
    summary = ["%s called %s (%s) on %s at %s about the %s %s: %d instalment%s of %s behind, %s overdue, %s days past due." % (
        staff, cust.get("name", ""), call["customer_id"], when(call["date"]), _hm(call["started_at"]), product, call["loan_id"],
        behind, "" if behind == 1 else "s", money(a["monthly_instalment"], cur), money(a["amount_overdue"], cur), a["days_past_due"])]
    first_other = _first(turns, OTHER)
    if CUSTOMER not in on:
        summary.append("%s; someone else answered: %s" % (ABSENT, _said(turns, first_other)) if first_other is not None
                       else "%s." % ABSENT)
    elif j["reason"] is not None:
        summary.append("The customer gave the reason: %s" % _said(turns, j["reason"]))
    else:
        summary.append("The customer gave no reason for the arrears in the call.")
    cr07 = found[6]
    if CUSTOMER not in on or j["promised"] is None:
        summary.append("The call ended with no promise to pay.")
    elif cr07["finding"] == FOLLOWED:
        summary.append("The call ended with a promise to pay, read back by the caller at %s and agreed by the customer at %s."
                       % (turns[j["read_back"]]["time"], turns[j["agreed"]]["time"]))
    else:
        summary.append("The customer promised to pay at %s, and the promise was not read back and agreed." % turns[j["promised"]]["time"])
    summary.append("Breached: %s." % _ids(breached) if breached else "No rule is breached.")
    for rid, n in j["close"]:
        summary.append("Words close to the line of %s (%s), for the supervisor to look at: %s"
                       % (rid, _plain(by_id[rid].get("title")), _said(turns, n)))
    if CUSTOMER not in on:
        promise = "None. %s, so no promise to pay was made." % ABSENT
    elif j["promised"] is None:
        promise = "None. The customer made no promise to pay in the call."
    elif cr07["finding"] == FOLLOWED:
        promise = "Read back by the caller: %s Agreed by the customer: %s" % (_said(turns, j["read_back"]), _said(turns, j["agreed"]))
    else:
        promise = "Promised by the customer: %s Not read back and agreed." % _said(turns, j["promised"])
    note = []
    if CUSTOMER not in on:
        note.append("The customer has not been reached: the next call is to reach the customer.")
    elif j["promised"] is None:
        note.append("The call ended with no promise to pay.")
    elif cr07["finding"] == FOLLOWED:
        note.append("Check that the payment promised in the call arrives as it was read back at %s." % turns[j["read_back"]]["time"])
    else:
        note.append("The promise at %s was not read back and agreed: its amount, date and way of paying are to be confirmed on the next call."
                    % turns[j["promised"]]["time"])
    for n in j["caller_promised"]:
        note.append("The caller made a promise: %s" % _said(turns, n))
    if j["mentioned"] is not None and CUSTOMER in on:
        if j["offered"] is None:
            note.append("The customer mentioned hardship at %s. The bank's hardship options are in rule CR-05, and nobody has offered "
                        "them yet." % turns[j["mentioned"]]["time"])
        else:
            note.append("The customer mentioned hardship at %s and the caller offered the hardship options at %s."
                        % (turns[j["mentioned"]]["time"], turns[j["offered"]]["time"]))
    for f in found:
        if f["finding"] == BREACHED:
            note.append("%s (%s) was breached: the supervisor may wish to raise the words in the review with %s." % (f["rule_id"], f["title"], staff))
    note.append("This note is a draft for the supervisor and the next call. It is not sent to anyone.")
    return {"call": call, "found": found, "breached": breached, "summary": " ".join(summary), "promise": promise, "note": " ".join(note)}


def save_body(call, rules, judged):
    """The fields of save_call_review: the summary, a finding for every rule with its words, the note, the flag and the author."""
    b = _built(call, rules, judged)
    return {"call_id": b["call"]["call_id"], "summary": b["summary"],
            "rule_findings": [{"rule_id": f["rule_id"], "finding": f["finding"].replace(" ", "_"),
                               "evidence": (f["line"] + " " if f["line"] else "") + f["words"]} for f in b["found"]],
            "follow_up_note": b["note"], "supervisor_review": bool(b["breached"]), "drafted_by": AUTHOR}


def render_reply(call, rules, judged, saved):
    """The reply, written only when the system says the review that was built is saved."""
    b = _built(call, rules, judged)
    c = b["call"]
    cid = c["call_id"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict):
        raise SystemExit("The collections system did not say that the review of %s was saved: %s. No reply is written."
                         % (cid, _plain(saved.get("detail") if isinstance(saved, dict) else saved)[:300] or "no answer"))
    body = save_body(call, rules, judged)
    if any(draft.get(k) != body[k] for k in ("summary", "rule_findings", "follow_up_note", "supervisor_review")):
        raise SystemExit("The draft the collections system saved on %s does not hold the review that was built. Read the reviews "
                         "on the call." % cid)
    heading = "%s, %s, %s, %s (%s), loan %s, %s" % (cid, when(c["date"]), _hm(c["started_at"]), c["customer"].get("name", ""),
                                                   c["customer_id"], c["loan_id"], c["staff"].get("name", ""))
    lines = [f["line"] for f in b["found"] if f["line"]]
    table = [TABLE_HEAD] + ["| %s | %s | %s | %s |" % (f["rule_id"], f["title"], f["finding"], f["words"]) for f in b["found"]]
    flag = "Supervisor: yes, %s" % _ids(b["breached"]) if b["breached"] else "Supervisor: no"
    return "\n".join([heading, "", "Summary", b["summary"], "", "Conduct rules"] + lines + [""] + table +
                     ["", "Promise to pay", b["promise"], "", "Follow-up note. Draft. Not sent.", b["note"], "", flag,
                      "Saved: version %s of the call review, as a draft in the collections system. The call is still unreviewed."
                      % draft.get("version")])


if __name__ == "__main__":
    # python step.py call.json rules.json answer.json     prints the body of the save
    # python step.py "a message that names CAL-1001"      prints the call id
    if len(sys.argv) == 4 and sys.argv[1].endswith(".json"):
        reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3]]
        answer = open(sys.argv[3], encoding="utf-8").read()
        print(json.dumps(save_body(*reads, check_answer(*reads, answer)), indent=1))
    else:
        print(find_call_id(" ".join(sys.argv[1:])))
