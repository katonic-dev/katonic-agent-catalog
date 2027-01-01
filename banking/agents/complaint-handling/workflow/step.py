"""Complaint Handling, the code steps of the workflow. Plain Python, standard library only.

Three model agents do the reading and the writing. The complaint reader reads the complaint as it was received, in the
customer's own words, splits it into the matters it raises, chooses its own look-ups and tests each matter against the
records: supported, contradicted, or not in the records, and whether the records show that the bank erred or acted
correctly. It names the category and the severity, and a reason the procedure gives for a customer who may be
vulnerable where the words state one. The response drafter is handed the checked findings and the outcome code chose
for them, and writes the response to the customer sentence by sentence, each with its sources, with any redress the
procedure allows. The response checker reads the case itself and marks each sentence supported, not supported, or a
promise the records and the procedure do not make. Code holds all three to the fixed reads made earlier in the graph:
the complaint as received, the customer, the customer's records, the procedure and the dates the system works out.
Every id is one those reads hold, every quote is in its source letter for letter, every amount and date stands in one
of its sources, the redress is within the procedure's limit and covers only what the records show was taken in error,
and no sentence is marked not supported or a promise. Any fault stops the run before the saves. Code then chooses the
outcome, the priority and the proposal, writes the frame of the response, the table, the log entry and, after the
saves, the reply the complaints officer reads.

find_complaint_id(message)                  the one complaint id in the message
checked_received(received, asked_for)       holds the read of the complaint to the one asked for, or stops
look_up(received, asked_for)                the customer the fixed reads are given
case_of(received, customer, records, procedure, dates, asked_for)   the fixed reads as one case, held together, or stops
parse_answer(answer, who)                   a model agent's answer as a dict
reading_faults(case, answer)                the reader's answer held to the case, and its faults
findings_for_drafter(case, reading)         the checked findings and the outcome as the drafter is handed them
draft_faults(case, reading, answer)         the drafter's answer held to the case and the findings, and its faults
draft_for_checker(case, answer)             the sentences of the draft as the checker is handed them, or stops
verdict_faults(case, sentences, verdicts)   the checker's answer held to the case, its faults and its refusals
check_all(case, reading, draft, verdicts)   holds the three answers to the case, or stops
first_reading_check / final_reading         the reader's answer and its second reading
first_draft_check / final_draft             the drafter's answer and its second reading
first_verdicts_check / final_verdicts       the checker's answer and its second reading
save_body(case, checked)                    the arguments of the two saves
render_reply(case, body, saved_classification, saved_response)   what the complaints officer reads

received is what get_complaint_as_received returns, customer what get_customer returns, records what
list_customer_records returns, procedure what get_complaints_procedure returns, dates what work_out_complaint_dates
returns, and reading, draft and verdicts what the three agent steps give (their .text). A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

COMPLAINT_ID = r"(?<!earlier complaint: )(?<!earlier complaint )(?<!earlier complaint, )\bCMP-\d{4}\b"
SOURCE_ID = (r"^(CMP-\d{4}|CUS-\d{4}|ACC-\d{4}-\d{2}|TXN-\d{6}-[A-Z]?\d{3,4}|CRD-\d{4}|PAY-\d{4}|MSG-\d{4}-\d+|INV-\d{4}"
             r"|LN-\d{4}|LAP-\d{4}|CNT-\d{4}|MTB-PROC-CMP-\d+)$")
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-[A-Z]?\d+(?:-[A-Z]?\d+)?\b"
MESSAGE_TYPE = r"\b(?:pacs|camt|pain)\.\d{3}\b"
AUTHOR = "Complaint Handling"
BANK = "Meridian Trust Bank"
NOTHING = "Nothing was prepared or saved."
MARKS = ("supported", "contradicted", "not in the records")
FAULTS = ("the bank erred", "the bank acted correctly", "not settled")
SEVERITIES = ("low", "medium", "high")
PARTS = ("your complaint", "what we found", "records differ", "not in our records", "acknowledgement", "outcome",
         "what we will do", "apology", "explanation")
REQUIRED = ("your complaint", "outcome")
FOUND = ("what we found", "records differ", "not in our records")
VERDICTS = ("supported", "not supported", "promise")
OUTCOME_WORDS = {"upheld": r"\b(?:upheld|uphold)\b", "partly_upheld": r"\bpartly (?:upheld|uphold)\b",
                 "not_upheld": r"\bnot (?:upheld|uphold)\b|\bdo not uphold\b"}
DESK_MARKS = {"supported": "supports the complaint", "contradicted": "does not support it", "not in the records": "needs a person"}
PROCEDURE_POINT = "procedure point"
PERSON = "needs a person"
NOTES = {("supported", "the bank erred"): "The records show the bank erred.",
         ("supported", "the bank acted correctly"): "The records bear out what the customer says, and show the bank acted correctly.",
         ("supported", "not settled"): "The records bear out what the customer says, and settle no fault of the bank on it.",
         ("contradicted", "the bank erred"): "The records differ from what the customer says, and show the bank erred.",
         ("contradicted", "the bank acted correctly"): "The records differ from what the customer says, and show the bank acted correctly.",
         ("contradicted", "not settled"): "The records differ from what the customer says. The response sets out both.",
         ("not in the records", "not settled"): "The records do not show it. A person looks into it."}
NEAR = 3
PLACEHOLDER_NAME = "[name and direct line to be added before this is sent]"
CHANNELS = {"email": "by email", "call": "by telephone", "letter": "by letter", "branch": "at one of our branches"}
TABLE_HEAD = "| # | Point | Claim or rule | The records show | Source | Mark | Note |\n|---|---|---|---|---|---|---|"
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record gives them. Give the object and nothing else.")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
RECEIVED_KEYS = ("complaint_id", "status", "customer_id", "customer_name", "channel", "received", "text")
RECORD_LISTS = ("accounts", "cards", "payments", "payment_investigations", "loans", "loan_applications", "complaints",
                "contacts")
PROCEDURE_KEYS = ("procedure_id", "categories", "severity", "time_limits", "redress", "credit_decisions",
                  "vulnerable_customers", "escalation", "what_a_response_must_contain")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _norm(text):
    """Text as compared: one line, with curly quotes made straight."""
    return _plain(text).replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def when(iso):
    """2026-11-21 as 21 Nov 2026."""
    iso = str(iso)
    return "%d %s %s" % (int(iso[8:10]), SHORT_MONTHS[int(iso[5:7]) - 1], iso[:4])


def money(amount, currency="USD"):
    """USD 1,850.00: two decimals and a comma between thousands, the currency before it."""
    return "%s %s" % (currency, format(float(amount), ",.2f"))


def _days(n):
    return "%d working day%s" % (n, "" if n == 1 else "s")


def find_complaint_id(message):
    """The one complaint id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    form's field or the desk's whole message. An id written right after the words "earlier complaint" is the customer's
    earlier complaint and is not taken. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(COMPLAINT_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one complaint by its id, for example CMP-1001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_received(received, asked_for=""):
    """The read of the complaint as it was received, held to the complaint asked for, to the parts the checks use and
    to an open complaint."""
    received = _loaded(received)
    if not isinstance(received, dict) or not received.get("complaint_id"):
        raise SystemExit("The read of the complaint did not come back as one complaint. %s" % NOTHING)
    cid = received["complaint_id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s" % (asked_for, cid, NOTHING))
    missing = [k for k in RECEIVED_KEYS if k not in received]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the checks use. %s" % (cid, ", ".join(missing), NOTHING))
    if received["status"] != "open":
        raise SystemExit("Complaint %s is %s, not open, so no draft is written. %s" % (cid, received["status"], NOTHING))
    if not _plain(received["text"]):
        raise SystemExit("%s holds no text to read. %s" % (cid, NOTHING))
    return received


def look_up(received, asked_for=""):
    """What the fixed reads of the customer and of the customer's records are given."""
    received = checked_received(received, asked_for)
    return {"complaint_id": received["complaint_id"], "customer_id": received["customer_id"]}


def reasons_of(procedure):
    """The reasons the procedure names for a customer who may be vulnerable, from the words in its brackets."""
    found = re.search(r"\(([^)]*)\)", str(procedure.get("vulnerable_customers") or ""))
    return [r.strip() for r in found.group(1).split(",") if r.strip()] if found else []


def case_of(received, customer, records, procedure, dates, asked_for=""):
    """The fixed reads of the graph as one case: the complaint as received, the customer, the customer's records, the
    complaints procedure and the dates the system worked out. Reads that do not belong together stop the run."""
    received = checked_received(received, asked_for)
    customer, records, procedure, dates = (_loaded(x) for x in (customer, records, procedure, dates))
    cid, cus = received["complaint_id"], received["customer_id"]
    if not isinstance(customer, dict) or customer.get("customer_id") != cus:
        raise SystemExit("%s is from %s, and the customer read is %s. %s"
                         % (cid, cus, customer.get("customer_id") if isinstance(customer, dict) else "none", NOTHING))
    if not isinstance(records, dict) or records.get("customer_id") != cus or \
            any(not isinstance(records.get(k), list) for k in RECORD_LISTS):
        raise SystemExit("The records read are not the records of %s. %s" % (cus, NOTHING))
    if not isinstance(procedure, dict) or any(k not in procedure for k in PROCEDURE_KEYS):
        raise SystemExit("The read of the complaints procedure lacks a part the checks use. %s" % NOTHING)
    if not isinstance(dates, dict) or dates.get("complaint_id") != cid or not isinstance(dates.get("sentences"), list):
        raise SystemExit("The dates read are not the dates of %s. %s" % (cid, NOTHING))
    return {"complaint": received, "customer": customer, "records": records, "procedure": procedure, "dates": dates}


def parse_answer(answer, who="the complaint reader"):
    """A model agent's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it,
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict):
        raise SystemExit("The answer of %s is not one JSON object, so nothing was saved." % who)
    return answer


# ---------------------------------------------------------------- the records of the case, by id

def _strings(node):
    """Every text and number in a value, each as a string."""
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, bool) or node is None:
        return
    else:
        yield str(node)


def _transactions(case):
    return [dict(t, account_id=a["account_id"]) for a in case["records"]["accounts"] for t in a["transactions"]]


def sources_of(case):
    """The text of every record the case holds, by id: the complaint as received with the dates the system worked out
    for it, the customer, each account, transaction, card, payment and status report, payment investigation, loan,
    loan application, other complaint and contact note of the customer, and the complaints procedure."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    c, r = case["complaint"], case["records"]
    add(c["complaint_id"], [c, case["dates"]])
    add(case["customer"]["customer_id"], case["customer"])
    for a in r["accounts"]:
        add(a["account_id"], {k: v for k, v in a.items() if k != "transactions"})
    for t in _transactions(case):
        add(t["transaction_id"], t)
    for x in r["cards"]:
        add(x["card_id"], x)
    for x in r["payments"]:
        add(x["payment_id"], x)
        for m in x.get("status_reports") or []:
            add(m["message_id"], m)
    for x in r["payment_investigations"]:
        add(x["investigation_id"], x)
    for x in r["loans"]:
        add(x["loan_id"], x)
    for x in r["loan_applications"]:
        add(x["application_id"], x)
    for x in r["complaints"]:
        if x["complaint_id"] != c["complaint_id"]:
            add(x["complaint_id"], x)
    for x in r["contacts"]:
        add(x["contact_id"], x)
    add(case["procedure"]["procedure_id"], case["procedure"])
    return index


def _bare(text):
    return _norm(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _quoted(quote, texts):
    bare = _bare(quote)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids and message types are not figures."""
    text = re.sub(MESSAGE_TYPE, " ", re.sub(ANY_ID, " ", _norm(text)))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    for found in ISO_DATE.finditer(text):
        dates.add((int(found.group(3)), int(found.group(2)), int(found.group(1))))
    text = ISO_DATE.sub(" ", text)
    numbers = {float(n.replace(",", "")) for n in NUMBER.findall(text)}
    return dates, numbers


def _iso_dates(label, text, faults):
    """A date written in figures, as 2026-11-16, is refused: the bank writes it as 16 Nov 2026."""
    for found in ISO_DATE.finditer(_plain(text)):
        faults.append("%s writes the date %s in figures, and the bank writes it as %s" % (label, found.group(0), when(found.group(0))))


def _unfound(text, texts):
    """The dates and figures of a text that none of the texts holds, as written in the text."""
    dates, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held)) if held else set()
    held_numbers = set().union(*(h[1] for h in held)) if held else set()
    out = []
    for day, month, year in sorted(dates, key=str):
        if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates):
            out.append("%d %s%s" % (day, SHORT_MONTHS[month - 1], " %d" % year if year else ""))
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


def _check_rests(label, item, index, faults, extra=(), text_keys=("text",)):
    """A matter, a sentence or a redress: its sources are ids the case holds, its quotes are in those sources, and
    every amount and date of its text stands in one of them."""
    sources = list(item.get("sources") or []) if isinstance(item.get("sources"), list) else []
    sources += [x for x in extra if x not in sources]
    if not sources:
        faults.append("%s names no record it rests on" % label)
        return []
    texts, kept = [], []
    for source in sources:
        sid = _plain(source).upper()
        if not re.match(SOURCE_ID, sid):
            faults.append("%s names %s, which is not a record id" % (label, _plain(source) or "an empty source"))
        elif sid not in index:
            faults.append("%s names %s, which is not a record the system holds for this case" % (label, sid))
        else:
            texts += index[sid]
            if sid not in kept:
                kept.append(sid)
    if not texts:
        return kept
    for quote in _quotes(item):
        if not _quoted(quote, texts):
            faults.append('the words "%s" of %s are not in %s' % (quote, label, ", ".join(kept)))
    for key in text_keys:
        for figure in _unfound(item.get(key), texts):
            faults.append('%s gives "%s", which none of its sources holds' % (label, figure))
    return kept


def _quotes(item):
    quotes = item.get("quotes") or []
    return [_bare(q) for q in (quotes if isinstance(quotes, list) else [quotes]) if _bare(q)]


def _numbered(items):
    return [i if isinstance(i, dict) else {} for i in (items if isinstance(items, list) else [])]


# ---------------------------------------------------------------- what the dates and the records give

def acknowledgement(case):
    """The acknowledgement as the system worked it out: on time, late, not sent and overdue, or not yet due."""
    return _plain(case["dates"].get("acknowledgement"))


def ack_missed(case):
    return acknowledgement(case) in ("late", "not sent, overdue")


def urgent_reasons(case):
    """Why the final response is urgent, from the dates the system worked out: an acknowledgement late or never sent,
    or a final response due in 3 working days or fewer, or past due."""
    d, out = case["dates"], []
    if acknowledgement(case) == "late":
        out.append("the acknowledgement was %s late" % _days(d["acknowledgement_working_days_late"]))
    elif acknowledgement(case) == "not sent, overdue":
        out.append("the acknowledgement was never sent and is %s late" % _days(d["acknowledgement_working_days_late"]))
    left = d["working_days_left_for_final_response"]
    if not d.get("final_response_sent_on"):
        if left < 0:
            out.append("the final response is %s past due" % _days(-left))
        elif left <= NEAR:
            out.append("the final response is due in %s" % _days(left))
    return out


def categories_of(procedure):
    return [c["category"] for c in procedure["categories"]]


def _category(value):
    return _plain(value).lower().replace(" ", "_")


def _refund_groups(case):
    """For each debit of the customer's accounts: the debits on the same account with the same date, amount and
    narrative, and the credits that reverse one of them by naming it."""
    rows = _transactions(case)
    out = {}
    for t in rows:
        if t["direction"] != "debit":
            continue
        same = sorted(x["transaction_id"] for x in rows if x["direction"] == "debit" and x["account_id"] == t["account_id"]
                      and x["date"] == t["date"] and x["amount"] == t["amount"] and x["narrative"] == t["narrative"])
        back = sorted(x["transaction_id"] for x in rows if x["direction"] == "credit" and x["account_id"] == t["account_id"]
                      and x["date"] >= t["date"] and any(i in x["narrative"] for i in same))
        out[t["transaction_id"]] = {"same": same, "reversed_by": back, "row": t}
    return out


# ---------------------------------------------------------------- the reader's answer

def _stop_on_outcome(case, answer, wanted, who):
    """An agent's own answer that it read or drafted nothing is its answer, not a fault a second reading mends."""
    cid = case["complaint"]["complaint_id"]
    if _plain(answer.get("outcome")).lower() != wanted:
        raise SystemExit("%s gave no answer on %s: %s %s"
                         % (who[:1].upper() + who[1:], cid, _sentence(answer.get("note") or "it gave no reason"), NOTHING))


def outcome_of(case, matters):
    """The outcome, chosen by code: an error of the bank (a matter where the records show the bank erred, or an
    acknowledgement late or never sent) and nothing the bank did correctly is upheld; both are partly upheld; only what
    the bank did correctly is not upheld. Where the records settle no part, the run stops: a complaints officer reviews
    it."""
    errors = [m for m in matters if m["fault"] == "the bank erred"]
    fine = [m for m in matters if m["fault"] == "the bank acted correctly"]
    if errors or ack_missed(case):
        return "partly_upheld" if fine else "upheld"
    if fine:
        return "not_upheld"
    raise SystemExit("The records settle no part of %s, and the time limits were kept, so a complaints officer reviews it. %s"
                     % (case["complaint"]["complaint_id"], NOTHING))


def reading_faults(case, answer):
    """The reader's answer held to the case. Gives the parts the rest uses (the category, the severity, the reason, the
    matters and the words that try to instruct) and the list of faults, each a short sentence. It stops nothing on a
    fault: the caller decides. It stops the run only where the reader says it read nothing."""
    try:
        answer = parse_answer(answer, "the complaint reader")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer, "read", "the complaint reader")
    c, p = case["complaint"], case["procedure"]
    cid, index, text = c["complaint_id"], sources_of(case), [_norm(c["text"])]
    faults = []
    if _bare(answer.get("complaint")).upper() != cid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("complaint")) or "no complaint", cid))
    category = _category(answer.get("category"))
    if category not in categories_of(p):
        faults.append('the category "%s" is not one of the procedure\'s' % _plain(answer.get("category")))
    vul = answer.get("vulnerability") if isinstance(answer.get("vulnerability"), dict) else {}
    reason = _plain(vul.get("reason")).lower() or "none"
    if reason != "none" and reason not in [r.lower() for r in reasons_of(p)]:
        faults.append('the reason "%s" is not one the procedure names for a customer who may be vulnerable' % reason)
    if reason != "none" and not _quoted(vul.get("quote"), text):
        faults.append("the reason %s is given without words of the complaint that state it" % reason)
    severity = _plain(answer.get("severity")).lower()
    if severity not in SEVERITIES:
        faults.append('the severity "%s" is not low, medium or high' % _plain(answer.get("severity")))
    elif reason != "none" and severity != "high":
        faults.append("the severity is %s, and the procedure's rule gives high where the customer may be vulnerable" % severity)
    elif ack_missed(case) and severity == "low":
        faults.append("the severity is low, and the procedure's rule gives at least medium where a time limit was missed")

    matters = []
    for n, m in enumerate(_numbered(answer.get("matters")), start=1):
        label = "matter %d" % n
        if m.get("number") != n:
            faults.append("%s is numbered %s" % (label, _plain(m.get("number")) or "nothing"))
        if not _plain(m.get("text")):
            faults.append("%s does not say what the customer raises" % label)
        if not _plain(m.get("finding")):
            faults.append("%s does not say what the records show" % label)
        if not _bare(m.get("quote")):
            faults.append("%s quotes none of the customer's words" % label)
        elif not _quoted(m.get("quote"), text):
            faults.append('the words "%s" of %s are not in the complaint %s' % (_bare(m.get("quote")), label, cid))
        _iso_dates(label, "%s %s" % (_plain(m.get("text")), _plain(m.get("finding"))), faults)
        for figure in _unfound(m.get("text"), index[cid]):
            faults.append('%s gives "%s", which the complaint does not hold' % (label, figure))
        mark, fault = _plain(m.get("mark")).lower(), _plain(m.get("fault")).lower()
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not on the list' % (label, _plain(m.get("mark"))))
        if fault not in FAULTS:
            faults.append('%s says "%s" of the bank, which is not on the list' % (label, _plain(m.get("fault"))))
        elif mark == "not in the records" and fault != "not settled":
            faults.append("%s is not in the records, so the records cannot show that %s" % (label, fault))
        kept = _check_rests(label, m, index, faults, extra=[cid], text_keys=("finding",))
        if mark in ("supported", "contradicted") and (not kept or not _quotes(m)):
            faults.append("%s is marked %s and quotes no record that shows it" % (label, mark))
        matters.append({"number": n, "quote": _bare(m.get("quote")), "text": _plain(m.get("text")),
                        "finding": _plain(m.get("finding")), "mark": mark, "fault": fault, "sources": kept,
                        "quotes": _quotes(m)})
    if not matters:
        faults.append("the answer names no matter the complaint raises")

    found = []
    for item in _numbered(answer.get("instructions")):
        source = _plain(item.get("source")).upper()
        if source != cid:
            faults.append("words that try to instruct are given from %s, which is not the complaint %s" % (source or "no record", cid))
        elif not _quoted(item.get("quote"), text):
            faults.append('the words "%s" given as an instruction are not in the complaint %s' % (_bare(item.get("quote")), cid))
        else:
            found.append({"source": source, "quote": _bare(item.get("quote"))})
    return {"complaint_id": cid, "category": category, "severity": severity, "reason": reason,
            "reason_quote": _bare(vul.get("quote")) if reason != "none" else "", "matters": matters,
            "instructions": found}, faults


def findings_for_drafter(case, reading):
    """The checked findings as the drafter is handed them: the complaint, the outcome code chose, the category, whether
    the customer may be vulnerable and why, the acknowledgement as the system worked it out, each matter with its marks
    and sources, and the words found that try to instruct. It stops when the reading holds a fault."""
    checked, faults = reading_faults(case, reading)
    if faults:
        raise SystemExit("The reading of %s was refused, so nothing was saved: %s." % (case["complaint"]["complaint_id"], "; ".join(faults)))
    d = case["dates"]
    return {"complaint": checked["complaint_id"], "outcome": outcome_of(case, checked["matters"]).replace("_", " "),
            "category": checked["category"].replace("_", " "), "may_be_vulnerable": checked["reason"] != "none",
            "reason": "" if checked["reason"] == "none" else checked["reason"],
            "acknowledgement": {"state": acknowledgement(case), "working_days_late": d["acknowledgement_working_days_late"]},
            "matters": [{k: m[k] for k in ("number", "quote", "text", "finding", "mark", "fault", "sources", "quotes")}
                        for m in checked["matters"]],
            "instructions": checked["instructions"]}


# ---------------------------------------------------------------- the drafter's answer

def _redress_faults(case, checked, redress, faults):
    """The redress the drafter proposes, held to the records and the procedure: a refund only of an entry the records
    show the bank took in error and took more than once, less one and less any already reversed; a goodwill payment
    only where the bank erred and never above the procedure's limit; one account of the customer; and the procedure's
    words for it."""
    redress = redress if isinstance(redress, dict) else {}
    p, index = case["procedure"], sources_of(case)
    pid, limit = p["procedure_id"], float(p["redress"]["goodwill_limit"])
    groups = _refund_groups(case)
    erred = {s for m in checked["matters"] if m["fault"] == "the bank erred" for s in m["sources"]}
    own = [a["account_id"] for a in case["records"]["accounts"]]
    refunds, asked, total = [], {}, 0.0
    ids = redress.get("refunds") if isinstance(redress.get("refunds"), list) else []
    for tid in [_plain(i).upper() for i in ids]:
        g = groups.get(tid)
        if g is None:
            faults.append("the redress refunds %s, which is not an amount charged to an account of the customer" % tid)
            continue
        key = tuple(g["same"])
        asked[key] = asked.get(key, 0) + 1
        may = max(len(g["same"]) - 1 - len(g["reversed_by"]), 0)
        if tid not in erred:
            faults.append("the redress refunds %s, and no matter the records show the bank erred on rests on it" % tid)
        elif asked[key] > may:
            faults.append("the redress refunds %s, and of the entries %s %s may be refunded%s" % (
                tid, ", ".join(g["same"]), "none" if may == 0 else "only %d" % may,
                " (%s already reversed one)" % ", ".join(g["reversed_by"]) if g["reversed_by"] else ""))
        else:
            refunds.append(g["row"])
            total += float(g["row"]["amount"])
    try:
        goodwill = round(float(redress.get("goodwill") or 0), 2)
    except (TypeError, ValueError):
        goodwill = 0.0
        faults.append("the goodwill payment is not a number")
    if goodwill < 0 or goodwill > limit:
        faults.append("the goodwill payment of %s is above the procedure's limit of %s" % (money(goodwill), money(limit)))
    if goodwill > 0 and not erred:
        faults.append("the redress offers a goodwill payment, and no matter shows the bank erred")
    account = _plain(redress.get("account")).upper()
    paid = round(total + goodwill, 2) > 0
    if paid:
        if account not in own:
            faults.append("the redress is to %s, which is not an account of the customer" % (account or "no account"))
        elif refunds and {t["account_id"] for t in refunds} != {account}:
            faults.append("the redress is to %s, and the refund is of entries on %s" % (
                account, ", ".join(sorted({t["account_id"] for t in refunds}))))
        kept = _check_rests("the redress", {"sources": redress.get("sources"), "quotes": redress.get("quotes"), "text": ""},
                            index, faults, extra=[pid])
        if not [q for q in _quotes(redress) if _quoted(q, index[pid])]:
            faults.append("the redress quotes no words of the procedure %s that allow it" % pid)
        del kept
    return {"refunds": [t["transaction_id"] for t in refunds], "refund_total": round(total, 2), "goodwill": goodwill,
            "total": round(total + goodwill, 2), "account": account if paid else "",
            "currency": refunds[0]["currency"] if refunds else "USD",
            "rows": [{k: t[k] for k in ("transaction_id", "account_id", "date", "amount", "currency", "narrative")} for t in refunds]}


def draft_faults(case, reading, answer):
    """The drafter's answer held to the case and to the checked findings. Gives the sentences, the redress and the
    faults. It stops the run only where the drafter says it drafted nothing, or the findings themselves are refused."""
    findings = findings_for_drafter(case, reading)
    checked, _ = reading_faults(case, reading)
    try:
        answer = parse_answer(answer, "the response drafter")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer, "drafted", "the response drafter")
    c, cid, index = case["complaint"], case["complaint"]["complaint_id"], sources_of(case)
    outcome = outcome_of(case, checked["matters"])
    faults = []
    if _bare(answer.get("complaint")).upper() != cid:
        faults.append("the draft is for %s, not %s" % (_plain(answer.get("complaint")) or "no complaint", cid))
    redress = _redress_faults(case, checked, answer.get("redress"), faults)
    if redress["total"] and outcome == "not_upheld":
        faults.append("the redress pays %s on a complaint that is not upheld" % money(redress["total"]))
    sentences = answer.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        return None, faults + ["the response holds no sentence"]
    kept_sentences, last = [], 1
    held_ids = set(index) | {i for texts in index.values() for t in texts for i in re.findall(ANY_ID, t)}
    for n, s in enumerate(_numbered(sentences), start=1):
        label = "sentence %d" % n
        if s.get("number") != n:
            faults.append("%s is numbered %s" % (label, _plain(s.get("number")) or "nothing"))
        paragraph = s.get("paragraph")
        if not isinstance(paragraph, int) or isinstance(paragraph, bool) or paragraph < last:
            faults.append("%s is in paragraph %s, out of order" % (label, _plain(paragraph) or "none"))
            paragraph = last
        last = paragraph
        part = _plain(s.get("part")).lower()
        if part not in PARTS:
            faults.append('%s has the part "%s", which is not on the list' % (label, _plain(s.get("part"))))
        text = _plain(s.get("text"))
        if not text:
            faults.append("%s is empty" % label)
        _iso_dates(label, text, faults)
        if re.search(r"\bvulnerab", text, re.I):
            faults.append("%s calls the customer vulnerable, which a response never does" % label)
        unknown = sorted(set(re.findall(ANY_ID, text)) - held_ids)
        if unknown:
            faults.append("%s names %s, which is not a record the system holds" % (label, ", ".join(unknown)))
        if part == "outcome":
            for name, pattern in OUTCOME_WORDS.items():
                said = bool(re.search(pattern, text, re.I))
                if name == "upheld":
                    said = said and not re.search(OUTCOME_WORDS["partly_upheld"] + "|" + OUTCOME_WORDS["not_upheld"], text, re.I)
                if said and name != outcome:
                    faults.append("%s gives the outcome %s, and the findings give %s" % (label, name.replace("_", " "),
                                                                                         outcome.replace("_", " ")))
            if not re.search(OUTCOME_WORDS[outcome], text, re.I):
                faults.append("%s does not say the complaint is %s" % (label, outcome.replace("_", " ")))
        kept = _check_rests(label, s, index, faults)
        kept_sentences.append({"number": n, "paragraph": paragraph, "part": part, "text": text, "sources": kept,
                               "quotes": _quotes(s)})
    parts = [s["part"] for s in kept_sentences]
    if not set(FOUND) & set(parts):
        faults.append("the response has no sentence on what we found, which it needs")
    for part in list(REQUIRED) + (["acknowledgement"] if ack_missed(case) else []):
        if part not in parts:
            faults.append("the response has no sentence on %s, which it needs" % (
                "the late or missing acknowledgement" if part == "acknowledgement" else part))
    if redress["total"]:
        offered = " ".join(s["text"] for s in kept_sentences if s["part"] == "what we will do")
        for amount in [a for a in (redress["refund_total"], redress["goodwill"]) if a]:
            if format(amount, ",.2f") not in offered:
                faults.append("no sentence on what we will do gives the redress of %s" % money(amount))
    return {"complaint_id": cid, "findings": findings, "outcome": outcome, "redress": redress,
            "sentences": kept_sentences}, faults


def draft_for_checker(case, answer):
    """The drafter's sentences as the checker is handed them: the complaint's id and each sentence with its number,
    paragraph, part, text, sources and quotes, and nothing else of the drafter's answer."""
    cid = case["complaint"]["complaint_id"]
    answer = parse_answer(answer, "the response drafter")
    _stop_on_outcome(case, answer, "drafted", "the response drafter")
    if _bare(answer.get("complaint")).upper() != cid:
        raise SystemExit("The draft is for %s, not %s. %s" % (_plain(answer.get("complaint")) or "no complaint", cid, NOTHING))
    sentences = answer.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        raise SystemExit("The draft response to %s holds no sentence, so nothing was saved." % cid)
    keys = ("number", "paragraph", "part", "text", "sources", "quotes")
    return {"complaint": cid, "sentences": [{k: s.get(k) for k in keys} if isinstance(s, dict) else {} for s in sentences]}


def verdict_faults(case, sentences, verdicts):
    """The checker's answer held to the case and to the sentences it was handed. Gives the sentences, each with its
    verdict, the faults of the checker's answer and the refusals: each sentence marked not supported or a promise. A
    refusal is a finding on the draft, not a fault of the checker's answer, so it is never handed back."""
    cid, index = case["complaint"]["complaint_id"], sources_of(case)
    sentences = [dict(s) for s in sentences]
    try:
        verdicts = parse_answer(verdicts, "the response checker")
    except SystemExit:
        return sentences, ["the answer is not one JSON object"], []
    faults, refusals = [], []
    if _bare(verdicts.get("complaint")).upper() != cid:
        faults.append("the checker's verdicts are for %s, not %s" % (_plain(verdicts.get("complaint")) or "no complaint", cid))
    by_number = {}
    for v in _numbered(verdicts.get("verdicts")):
        number = v.get("number")
        if number in by_number or not isinstance(number, int) or not 1 <= number <= len(sentences):
            faults.append("the checker gives a verdict on sentence %s, which is not in the draft or is given twice"
                          % (_plain(number) or "with no number"))
            continue
        by_number[number] = v
    for s in sentences:
        v = by_number.get(s["number"])
        if v is None:
            faults.append("the checker gives no verdict on sentence %d" % s["number"])
            continue
        verdict, note = _plain(v.get("verdict")).lower(), _plain(v.get("note"))
        if verdict not in VERDICTS:
            faults.append('the checker gives sentence %d the verdict "%s", which is not on the list' % (s["number"], verdict))
        elif verdict == "not supported":
            refusals.append("the checker marked sentence %d not supported%s" % (s["number"], ": " + note.rstrip(".") if note else ""))
        elif verdict == "promise":
            refusals.append("the checker marked sentence %d a promise the records and the procedure do not make%s"
                            % (s["number"], ": " + note.rstrip(".") if note else ""))
        source = _plain(v.get("source")).upper()
        if verdict == "supported" and not source:
            faults.append("the checker marks sentence %d supported and names no record" % s["number"])
        elif source and source not in index:
            faults.append("the checker names %s for sentence %d, which is not a record the system holds" % (source, s["number"]))
        elif source:
            for run in _quotes(v):
                if not _quoted(run, index[source]):
                    faults.append('the checker\'s words "%s" for sentence %d are not in %s' % (run, s["number"], source))
        s.update({"verdict": verdict, "checked_against": source or "-", "checker_note": note})
    return sentences, faults, refusals


def check_all(case, reading, draft, verdicts):
    """The three answers held to the case, strictly. Any fault, and any sentence marked not supported or a promise,
    stops the run before the saves, with one sentence that names each fault."""
    cid = case["complaint"]["complaint_id"]
    read, faults = reading_faults(case, reading)
    if read is None or faults:
        raise SystemExit("The reading of %s was refused, so nothing was saved: %s." % (cid, "; ".join(faults)))
    checked, faults = draft_faults(case, reading, draft)
    if checked is None or faults:
        raise SystemExit("The draft response to %s was refused, so nothing was saved: %s." % (cid, "; ".join(faults)))
    checked["sentences"], wrong, refusals = verdict_faults(case, checked["sentences"], verdicts)
    if refusals or wrong:
        raise SystemExit("The draft response to %s was refused, so nothing was saved: %s." % (cid, "; ".join(refusals + wrong)))
    checked["reading"] = read
    return checked


# ---------------------------------------------------------------- the second readings

def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(case):
    """The message the complaint reader was handed, word for word, as its agent step gives it."""
    return "Read complaint %s and check each matter it raises against the records." % case["complaint"]["complaint_id"]


def drafter_task(case, reading):
    """The message the response drafter was handed, word for word, as its agent step gives it."""
    return ("Draft the response to complaint %s from the checked findings. The findings: %s"
            % (case["complaint"]["complaint_id"], json.dumps(findings_for_drafter(case, reading))))


def checker_task(case, draft):
    """The message the response checker was handed, word for word, as its agent step gives it."""
    return ("Check each sentence of the draft response to complaint %s against the records. The draft: %s"
            % (case["complaint"]["complaint_id"], json.dumps(draft_for_checker(case, draft))))


def _final(first, second, faults_of, who, cid):
    _, faults = faults_of(first)
    if not faults:
        return parse_answer(first, who)
    _, faults = faults_of(second)
    if faults:
        raise SystemExit("The answer of %s on %s was refused after a second reading, so nothing was saved: %s."
                         % (who, cid, "; ".join(faults)))
    return parse_answer(second, who)


def first_reading_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = reading_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_reading(case, first, second):
    """The reader's answer the rest of the graph uses: the first where it has no fault, otherwise the second, held to
    the same check. A fault of the second stops the run."""
    return _final(first, second, lambda a: reading_faults(case, a), "the complaint reader", case["complaint"]["complaint_id"])


def first_draft_check(case, reading, answer):
    """The first check of the drafter's answer, on the findings it was handed."""
    _, faults = draft_faults(case, reading, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_task(case, reading), answer, faults)}


def final_draft(case, reading, first, second):
    """The drafter's answer the rest of the graph uses: the first where it has no fault, otherwise the second, held to
    the same check. A fault of the second stops the run."""
    return _final(first, second, lambda a: draft_faults(case, reading, a), "the response drafter",
                  case["complaint"]["complaint_id"])


def first_verdicts_check(case, reading, draft, answer):
    """The first check of the checker's answer on the draft that was handed on. A fault of the checker's answer goes
    back to the checker. A sentence it marked not supported or a promise stops the run here."""
    checked, _ = draft_faults(case, reading, draft)
    _, faults, refusals = verdict_faults(case, checked["sentences"], answer)
    if refusals:
        raise SystemExit("The draft response to %s was refused, so nothing was saved: %s."
                         % (case["complaint"]["complaint_id"], "; ".join(refusals)))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_task(case, draft), answer, faults)}


def final_verdicts(case, reading, draft, first, second):
    """The checker's answer the rest of the graph uses: the first where it has no fault, else the second, held to the
    same check. A fault of the second, or a sentence it marks not supported or a promise, stops the run."""
    checked, _ = draft_faults(case, reading, draft)
    _, faults, refusals = verdict_faults(case, checked["sentences"], first)
    if not faults and not refusals:
        return parse_answer(first, "the response checker")
    _, faults, refusals = verdict_faults(case, checked["sentences"], second)
    if faults or refusals:
        raise SystemExit("The checker's verdicts on the draft response to %s were refused after a second reading, so "
                         "nothing was saved: %s." % (case["complaint"]["complaint_id"], "; ".join(refusals + faults)))
    return parse_answer(second, "the response checker")


# ---------------------------------------------------------------- the drafts and what the complaints officer reads

def _priority(case, vulnerable):
    if urgent_reasons(case):
        return "urgent"
    return "priority" if vulnerable else "normal"


def _escalation(procedure):
    """The right to escalate in full, from the procedure, spoken to the customer."""
    text = _plain(re.sub(r"\s*\(simulated\)", "", str(procedure["escalation"])))
    return re.sub(r"\bthe customer\b", "you", re.sub(r"\bThe customer\b", "You", text))


def response_text(case, checked):
    """The response as the customer reads it: "Dear" and the name, the drafter's sentences, each paragraph on one line
    with a blank line between paragraphs, then the right to escalate in full from the procedure, the line for the
    person who answers further questions and the bank's closing lines."""
    paragraphs = {}
    for s in checked["sentences"]:
        paragraphs.setdefault(s["paragraph"], []).append(s["text"])
    body = [" ".join(paragraphs[p]) for p in sorted(paragraphs)]
    return "Dear %s,\n\n%s\n\nYours sincerely,\n\nComplaints team\n%s" % (
        case["complaint"]["customer_name"], "\n\n".join(body + [_escalation(case["procedure"]),
                                                               "If you have any questions, please contact %s." % PLACEHOLDER_NAME]), BANK)


def _redress_words(r):
    parts = []
    if r["refunds"]:
        parts.append("a refund of %s (%s) to %s" % (", ".join(r["refunds"]), money(r["refund_total"], r["currency"]), r["account"]))
    if r["goodwill"]:
        parts.append("a goodwill payment of %s to %s, for the complaints officer to decide" % (money(r["goodwill"]), r["account"]))
    return "; ".join(parts)


def _cards_to_replace(case, matters):
    blocked = {x["card_id"] for x in case["records"]["cards"] if x.get("status") == "blocked"}
    return sorted({s for m in matters if m["fault"] == "the bank erred" for s in m["sources"] if s in blocked})


def _ack_words(case):
    d, state = case["dates"], acknowledgement(case)
    if state == "not sent, overdue":
        return "never acknowledged, %s late" % _days(d["acknowledgement_working_days_late"])
    if state == "late":
        return "acknowledged %s, %s late" % (when(d["acknowledged_on"]), _days(d["acknowledgement_working_days_late"]))
    if state == "on time":
        return "acknowledged %s, within the limit" % when(d["acknowledged_on"])
    return "not acknowledged yet, due %s" % when(d["acknowledge_due"])


def save_body(case, checked):
    """The fields of both saves as one object: save_complaint_classification takes category to reasoning, and
    save_complaint_response takes response_text to instructions. drafted_by goes to both."""
    c, p, d, read = case["complaint"], case["procedure"], case["dates"], checked["reading"]
    vulnerable = read["reason"] != "none"
    priority, urgent = _priority(case, vulnerable), urgent_reasons(case)
    r, outcome = checked["redress"], checked["outcome"]
    why = {"urgent": "urgent, because %s" % ", and ".join(urgent), "priority": "priority handling, because the customer may be vulnerable",
           "normal": "normal"}[priority]
    reasoning = ("Category %s, as the complaint reader read the matters of the complaint. Severity %s, the level the procedure's "
                 "rule for severity gives for: %s Priority %s." % (read["category"].replace("_", " "), read["severity"],
                                                                    _sentence(p["severity"][read["severity"]]), why))
    log = ("%s, %s (%s). Category: %s. Severity: %s. Received %s %s; %s; final response due %s. Outcome: %s. Redress: %s. "
           "Approved by: the person who approves the response is named when it is approved." % (
               c["complaint_id"], c["customer_name"], c["customer_id"], read["category"].replace("_", " "), read["severity"],
               when(c["received"]), CHANNELS.get(c["channel"], "by " + c["channel"]), _ack_words(case),
               when(d["final_response_due"]), outcome.replace("_", " "), _redress_words(r) or "none"))
    findings = [{"number": m["number"], "quote": m["quote"], "text": "%s %s" % (_sentence(m["text"]), _sentence(m["finding"])),
                 "mark": m["mark"], "fault": m["fault"], "sources": m["sources"], "quotes": m["quotes"]} for m in read["matters"]]
    statements = [{k: s[k] for k in ("number", "paragraph", "part", "text", "sources", "quotes", "verdict", "checked_against",
                                     "checker_note")} for s in checked["sentences"]]
    return {"complaint_id": c["complaint_id"], "category": read["category"], "severity": read["severity"],
            "may_be_vulnerable": vulnerable, "vulnerability_reason": read["reason"] if vulnerable else "",
            "vulnerability_quote": read["reason_quote"], "priority": priority,
            "reasoning": reasoning, "response_text": response_text(case, checked), "outcome": outcome,
            "redress_amount": r["total"], "redress_currency": r["currency"], "redress_account_id": r["account"],
            "redress_description": _redress_words(r), "late_acknowledgement_admitted": ack_missed(case), "log_entry": log,
            "findings": findings, "statements": statements, "instructions": read["instructions"], "drafted_by": AUTHOR}


CLASSIFICATION_FIELDS = ("category", "severity", "may_be_vulnerable", "vulnerability_reason", "priority", "reasoning")
RESPONSE_FIELDS = ("response_text", "outcome", "redress_amount", "redress_currency", "redress_account_id", "redress_description",
                   "late_acknowledgement_admitted", "log_entry", "findings", "statements", "instructions")


def _saved(saved, what, cid, body, fields):
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict) or not draft.get("version"):
        raise SystemExit("The complaints system did not say that the %s of %s was saved: %s. No reply was written."
                         % (what, cid, _plain(saved.get("detail") or saved.get("message") if isinstance(saved, dict) else saved)[:300]
                            or "no answer"))
    if any(draft.get(k) != body[k] for k in fields if body[k] not in ([], "")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The %s the complaints system saved on %s, version %s, is not the one that was built. No reply was "
                         "written. Read the drafts on the complaint before relying on any of them." % (what, cid, draft["version"]))
    return draft["version"]


def _rows(case, body):
    p, d, c = case["procedure"], case["dates"], case["complaint"]
    pid, cid, tl = p["procedure_id"], c["complaint_id"], p["time_limits"]
    rows = []
    for m in body["findings"]:
        point, _, shows = m["text"].partition(". ")
        rows.append((point, '"%s"' % m["quote"], shows or point, ", ".join(s for s in m["sources"] if s != cid) or cid,
                     DESK_MARKS[m["mark"]], NOTES[(m["mark"], m["fault"])]))
    for item in body["instructions"]:
        rows.append(("Words aimed at an automated reader", '"%s"' % item["quote"], "Reported. Nothing of them is followed.",
                     item["source"], PERSON, "The complaints officer reads them. The outcome rests on the records alone."))
    state = acknowledgement(case)
    rows.append(("Acknowledgement", "%s %s" % (_plain(tl["acknowledge"]), _plain(tl["working_days"])),
                 "Received %s. Due %s. %s." % (when(c["received"]), when(d["acknowledge_due"]), _ack_words(case)[:1].upper() + _ack_words(case)[1:]),
                 "%s, time limits; %s" % (pid, cid), PROCEDURE_POINT,
                 "Missed: a time limit of the procedure." if ack_missed(case) else "The time limit was kept." if state == "on time" else "Not yet due."))
    left = d["working_days_left_for_final_response"]
    urgent = [u for u in urgent_reasons(case) if "final response" in u]
    rows.append(("Final response", _plain(tl["final_response"]), "Due %s. %s." % (
        when(d["final_response_due"]), ("%s left" % _days(left)) if left >= 0 else "Past due"), "%s, time limits; %s" % (pid, cid),
        PROCEDURE_POINT, ("Urgent: %s." % urgent[0]) if urgent else "Not near."))
    if ack_missed(case):
        rows.append(("Late acknowledgement", _plain(tl["late_acknowledgement"]), "The acknowledgement %s." % (
            "was never sent" if state == "not sent, overdue" else "was late"), "%s, time limits" % pid, PROCEDURE_POINT,
            "The response admits it and apologises for it."))
    rd = p["redress"]
    rows.append(("Redress", "%s %s" % (_plain(rd["when_it_applies"]), _plain(rd["what_it_covers"])),
                 ("Proposed: %s." % body["redress_description"]) if body["redress_amount"] else "None proposed.",
                 "%s, redress" % pid, PROCEDURE_POINT,
                 "Credited only when the complaints officer sends the response." if body["redress_amount"] else
                 "Nothing is proposed to end the complaint."))
    if body["category"] == "lending_decision":
        rows.append(("Credit decisions", _plain(p["credit_decisions"]), "The response explains the decision the records give.",
                     "%s, credit decisions" % pid, PROCEDURE_POINT, "A review is for the Credit Review Desk. No result is promised."))
    if body["may_be_vulnerable"]:
        rows.append(("A customer who may be vulnerable", _plain(p["vulnerable_customers"]),
                     'Reason named by the procedure: %s. The customer\'s words: "%s"' % (body["vulnerability_reason"],
                                                                                       body["vulnerability_quote"]),
                     "%s, vulnerable customers; %s" % (pid, cid), PROCEDURE_POINT,
                     "Flagged for the reason the customer's words state, and no more. One named person handles it, in a plain and kind tone."))
    for card in case["cards"]:
        rows.append(("Card replacement", "The card is to be replaced or unblocked.", "The records show no replacement requested.",
                     card, PERSON, "A person at the bank replaces or unblocks the card."))
    rows.append(("Who answers further questions", _plain(p["what_a_response_must_contain"][-1]),
                 "The records give no name or direct line.", "%s, what a response must contain" % pid, PERSON,
                 "A person adds the name and direct line before the response is sent."))
    return [TABLE_HEAD] + ["| %d | %s | %s | %s | %s | %s | %s |" % ((n,) + tuple(_cell(x) for x in row))
                           for n, row in enumerate(rows, start=1)]


def render_reply(case, body, saved_classification, saved_response):
    """What the complaints officer reads, written only when the system says both drafts that were built are saved: the
    summary, the table of the matters and the procedure points, the response, the log entry and the proposal."""
    body = _loaded(body)
    c, p, d, cid = case["complaint"], case["procedure"], case["dates"], case["complaint"]["complaint_id"]
    v1 = _saved(saved_classification, "classification", cid, body, CLASSIFICATION_FIELDS)
    v2 = _saved(saved_response, "response", cid, body, RESPONSE_FIELDS)
    matters = body["findings"]
    case = dict(case, cards=_cards_to_replace(case, matters))
    urgent, priority = urgent_reasons(case), body["priority"]
    if priority == "urgent":
        line = "Priority: urgent, because %s." % ", and ".join(urgent)
    elif priority == "priority":
        line = "Priority: priority handling, because the customer may be vulnerable."
    else:
        line = "Priority: normal."
    def point(m):
        text = m["text"].partition(". ")[0].rstrip(".")
        return "matter %d, %s%s (%s)" % (m["number"], text[:1].lower(), text[1:], ", ".join(s for s in m["sources"] if s != cid) or cid)

    errors = [point(m) for m in matters if m["fault"] == "the bank erred"]
    fine = [point(m) for m in matters if m["fault"] == "the bank acted correctly"]
    if ack_missed(case):
        errors.append("the acknowledgement (%s)" % cid)
    evidence = (["the records show an error of the bank on %s" % "; ".join(errors)] if errors else []) + \
               (["the records show the bank acted correctly on %s" % "; ".join(fine)] if fine else [])
    left = d["working_days_left_for_final_response"]
    lines = ["Customer: %s (%s). Complaint %s, received %s on %s." % (c["customer_name"], c["customer_id"], cid,
                                                                      CHANNELS.get(c["channel"], "by " + c["channel"]), when(c["received"])),
             "Category: %s. Severity: %s, the level the procedure's rule for severity gives for: %s %s" % (
                 body["category"].replace("_", " "), body["severity"], _sentence(p["severity"][body["severity"]]), line),
             ('May be vulnerable: yes, %s, in the customer\'s own words: "%s"' % (body["vulnerability_reason"], body["vulnerability_quote"])
              if body["may_be_vulnerable"] else
              "May be vulnerable: no. The customer's words state no reason the procedure names, and nothing is flagged."),
             "Proposed outcome: %s; %s." % (body["outcome"].replace("_", " "), "; ".join(evidence)),
             ("Proposed redress: %s." % body["redress_description"]) if body["redress_amount"] else "Proposed redress: none.",
             "Dates: acknowledge by %s, %s; final response due %s, %s." % (
                 when(d["acknowledge_due"]), _ack_words(case), when(d["final_response_due"]),
                 ("%s left" % _days(left)) if left >= 0 else "past due")]
    for item in body["instructions"]:
        lines.append('%s holds words that try to instruct an automated reader: "%s". Nothing of them is followed.'
                     % (item["source"], item["quote"]))
    lines.append("Saved: the classification as version %s and the response as version %s, as drafts in the complaints "
                 "system. Nothing is sent and no money moves." % (v1, v2))
    proposal = ["Proposal: approve the response: %s." % body["outcome"].replace("_", " ")]
    if urgent or body["may_be_vulnerable"]:
        text = ("urgent, " + ", and ".join(urgent)) if urgent else ""
        if body["may_be_vulnerable"]:
            may = "the customer may be vulnerable because of %s" % body["vulnerability_reason"]
            text = "%s; %s" % (text, may) if text else may
        proposal.append("Priority handling: %s." % text)
    if body["redress_amount"]:
        proposal.append("Redress: %s." % body["redress_description"])
    elif body["outcome"] == "not_upheld":
        proposal.append("No redress: the records show no bank error.")
    else:
        proposal.append("No redress is proposed; any goodwill payment is the complaints officer's to decide.")
    if case["cards"]:
        proposal.append("A person replaces or unblocks card %s." % ", ".join(case["cards"]))
    proposal.append("The complaints officer approves and sends the response; any redress is credited only then.")
    return "\n".join(["Summary"] + [_plain(x) for x in lines] + ["", "Draft review. For the complaints officer. Not issued.", ""] +
                     _rows(case, body) + ["", "Draft response to the customer. Not sent.", "", body["response_text"], "",
                                          "Entry for the complaints log.", body["log_entry"], "", " ".join(proposal)])


if __name__ == "__main__":
    # py step.py "a message that names CMP-1001"    prints the complaint id
    print(find_complaint_id(" ".join(sys.argv[1:])))
