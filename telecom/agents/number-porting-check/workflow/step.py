"""Number Porting Check, the code steps of the workflow. Plain Python, standard library only.

The operator's orders system already does most of this job. One read of the porting request gives the request as it
was received, the losing operator's record beside it, and what the system worked out: its comparison of the name, the
reference number and each number, which numbers of a range are on the losing account, the days since the
authorisation and since the last port, the earliest and the latest port date the rules allow and where the date asked
for falls, the account with its notes, and the open orders that name the number. A second read gives the eight rules
in order. So code writes every row of the check from those fields, and no model writes any of it.

What only a reader can give is three things. Whether the words of the authorisation say it is by the account holder.
Where the system gives the name or the reference number as different, whether a note on the account bears on that
very value. And whether the request's free text or a note speaks of a matter that bears on the port and that no rule
speaks of. The model step answers all three by choosing from closed lists and quoting the text. Code holds every
answer to the question it was asked and every quote to the record.

find_request_id(message)                    the one porting request id in the message
prepare(request, rules, asked_for)          checks the reads and builds the question the model answers
check_answer(request, rules, answer)        holds the model's answer to what was read, or stops
save_body(request, rules, judged)           the body of save_porting_check
render_reply(request, rules, judged, saved) the reply, in the shape the agent's instructions set

request is what get_porting_request returns, rules what get_porting_rules returns and saved what save_porting_check
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, datetime

REQUEST_ID = r"\bPRT-\d{4}\b"
RULE_IDS = ("PR-1", "PR-2", "PR-3", "PR-4", "PR-5", "PR-6", "PR-7", "PR-8")
COMPARED = {"PR-1": "name", "PR-2": "reference number"}
BY_HOLDER, NOT_BY_HOLDER = "says it is by the account holder", "does not say it is by the account holder"
AUTHORISATION_MARKS = (BY_HOLDER, NOT_BY_HOLDER)
BEARS, DOES_NOT_BEAR = "bears on it", "does not bear on it"
NOTE_MARKS = (BEARS, DOES_NOT_BEAR)
OPEN_MARKS = ("not met", "missing", "different, with a note", "rules silent")
QUOTE_LIMIT = 300
AUTHOR = "Number Porting Check (workflow form)"
NOTHING = "Nothing was checked or saved."
DECIDE_SILENT = "decide what holds for %s of %s, the porting rules do not say"
SETTLE_NUMBERS = "settle %s before %s is decided, %s not on the losing operator's record"
DECIDE_NOTE = "decide whether the note on %s settles the %s of %s, the request and the losing operator's record give %s"
SETTLE_ONE_RULE = "settle %s before %s is decided, it is marked %s"
SETTLE_RULES = "settle %s before %s is decided, each is marked not met or missing"
DECIDE_ON = "decide on %s, every rule is met or does not apply, and the dates the rules allow are %s"
TWO_OF = {"name": "two names", "reference number": "two reference numbers"}
NOTE_SENTENCE = "The system gives the two as different and does not read the note."
SILENT_SENTENCE = "The porting rules do not say what holds in this case."
RANGE_SENTENCE = "The porting desk decides whether the rest may go."
DESK_SENTENCE = "The porting desk approves or rejects every port. This check approves nothing, rejects nothing and moves no date."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
STATUS_WORDS = {"open": "waiting for the porting desk to decide",
                "approved": "already approved by the porting desk, and this check changes nothing about it",
                "rejected": "already rejected by the porting desk, and this check changes nothing about it"}
READ_KEYS = ("id", "status", "received", "losing_operator", "customer_id", "account_id", "request", "losing_operator_record",
             "added_by_the_operator")
ADDED_KEYS = ("received_written_out", "comparison", "range", "days_since_authorisation", "days_since_last_port", "dates_allowed",
              "account", "customer", "orders_that_name_the_number", "orders_sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" or text[-2:] in ('."', '!"', '?"') else text + "."


def _lower_start(text):
    """A sentence that follows a colon: its first letter in lower case, unless the first word is an id."""
    return text[:1].lower() + text[1:] if text[1:2].islower() else text


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def when(iso):
    """2026-11-26T11:20 as 26 Nov 2026 at 11:20, and a date alone as 26 Nov 2026."""
    if not iso:
        return ""
    if "T" in str(iso):
        moment = datetime.fromisoformat(str(iso)[:16])
        return "%d %s %d at %s" % (moment.day, MONTHS[moment.month - 1], moment.year, moment.strftime("%H:%M"))
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_request_id(message):
    """The one porting request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one porting request by its id, for example PRT-4501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _rules_list(rules):
    rules = _loaded(rules)
    return rules.get("items") if isinstance(rules, dict) else rules


def checked_reads(request, rules, asked_for=""):
    """The two reads as Python values, or a stop: the request must be the one asked for and hold every part the check
    is written from, and the rules must be the eight rules the code knows how to write, each given once."""
    request, items = _loaded(request), _rules_list(rules)
    if not isinstance(request, dict) or not request.get("id"):
        raise SystemExit("The porting request was not read. %s" % NOTHING)
    if asked_for and request["id"] != asked_for:
        raise SystemExit("The message names %s and the porting request that was read is %s. %s" % (asked_for, request["id"], NOTHING))
    missing = [key for key in READ_KEYS if key not in request]
    missing += [key for key in ADDED_KEYS if key not in (request.get("added_by_the_operator") or {})]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the check cannot be written from it. %s"
                         % (request["id"], ", ".join(missing), NOTHING))
    if not isinstance(items, list) or not items or not all(isinstance(r, dict) and r.get("id") for r in items):
        raise SystemExit("The porting rules were not read. %s" % NOTHING)
    ids = [r["id"] for r in items]
    if len(ids) != len(set(ids)):
        raise SystemExit("The porting rules give a rule more than once. %s" % NOTHING)
    unknown = [x for x in ids if x not in RULE_IDS]
    left_out = [x for x in RULE_IDS if x not in ids]
    if unknown or left_out:
        raise SystemExit("The porting rules read are not the eight rules the code writes a row for: %s. %s" % (
            "; ".join(x for x in ("it has no way to write %s" % ", ".join(unknown) if unknown else "",
                                  "they do not give %s" % ", ".join(left_out) if left_out else "") if x), NOTHING))
    fields = [c.get("field") for c in request["added_by_the_operator"]["comparison"]]
    if fields.count("name") != 1 or fields.count("reference number") != 1 or "number" not in fields:
        raise SystemExit("The read of %s does not give the system's comparison of the name, the reference number and each "
                         "number. %s" % (request["id"], NOTHING))
    return request, items


def _added(request):
    return request["added_by_the_operator"]


def _compared(request, field):
    return next(c for c in _added(request)["comparison"] if c.get("field") == field)


def _notes(request):
    """The notes on the account, each with an id code gives it: the account's id, the word note and its place."""
    account = _added(request).get("account") or {}
    return [{"note_id": "%s note %d" % (request["account_id"], n), "date": when(note.get("date")), "author_role": _plain(note.get("author_role")),
             "text": _plain(note.get("text"))} for n, note in enumerate(account.get("notes") or [], start=1)]


def _differences(request):
    """The name and the reference number, where the system gives them as different."""
    out = []
    for rule_id, field in COMPARED.items():
        c = _compared(request, field)
        if c.get("result") == "different":
            out.append({"field": field, "rule": rule_id, "on_the_request": c.get("on_the_request"),
                        "on_the_losing_operator_record": c.get("on_the_losing_operator_record")})
    return out


def _texts(request):
    """Every text of the request and the account that a person wrote: the request's free text and each note."""
    free = _plain(request["request"].get("free_text"))
    texts = [{"text_id": "%s free text" % request["id"], "text": free}] if free else []
    return texts + [{"text_id": n["note_id"], "date": n["date"], "author_role": n["author_role"], "text": n["text"]} for n in _notes(request)]


def _authorisation_to_read(request):
    auth = request["request"].get("authorisation") or {}
    return {"text": _plain(auth.get("as_written"))} if auth.get("on_the_request") else None


def prepare(request, rules, asked_for=""):
    """Check the reads, then build what the model is given: the authorisation's words where the request carries one,
    the values the system gives as different, the request's free text and the notes on the account, and the titles of
    the rules. Nothing else: every row is written by code from the system's fields."""
    request, items = checked_reads(request, rules, asked_for)
    return {"porting_request_id": request["id"],
            "rules": [{"id": r["id"], "title": _plain(r.get("title"))} for r in items],
            "authorisation": _authorisation_to_read(request),
            "differences": _differences(request),
            "texts": _texts(request)}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "notes" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("notes"), list) or not isinstance(answer.get("matters"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the lists notes and matters. %s" % NOTHING)
    return answer


def _quote_fault(says, text):
    if len(says) < 3 or len(says) > QUOTE_LIMIT:
        return "fewer than 3 or more than %d characters" % QUOTE_LIMIT
    if says not in text:
        return "words that the text does not hold word for word"
    return ""


def _check_authorisation(asked, given, faults):
    if asked is None:
        if given not in (None, {}, ""):
            faults.append("it judges an authorisation that the request does not carry")
        return None
    if not isinstance(given, dict):
        faults.append("it gives no judgement of the authorisation")
        return None
    mark, says = given.get("mark"), _plain(given.get("says"))
    if mark not in AUTHORISATION_MARKS:
        faults.append('the authorisation has the mark "%s", which is not one of: %s' % (mark, ", ".join(AUTHORISATION_MARKS)))
    elif mark == NOT_BY_HOLDER:
        if not says:
            return {"mark": mark, "says": ""}
        faults.append("the authorisation is said not to be by the account holder and the answer still quotes words")
    elif _quote_fault(says, asked["text"]):
        faults.append("the authorisation quotes %s" % _quote_fault(says, asked["text"]))
    elif "account holder" not in says.lower():
        faults.append("the words quoted for the authorisation do not name the account holder")
    else:
        return {"mark": mark, "says": says}
    return None


def _value_words(*values):
    return {w.lower() for v in values for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9-]*", str(v or "")) if len(w) >= 3}


def check_answer(request, rules, answer):
    """Hold the model's answer to what was read: the authorisation is judged where the request carries one and only
    then, every pair of a note and a value that differs is judged once, every mark is one of its list, and every quote
    is in the text it is said to come from, letter for letter. Any fault stops."""
    request, items = checked_reads(request, rules)
    answer = parse_answer(answer)
    question = prepare(request, items)
    faults = []
    if answer.get("porting_request_id") != request["id"]:
        faults.append("it names porting request %s and the request read is %s" % (answer.get("porting_request_id"), request["id"]))
    authorisation = _check_authorisation(question["authorisation"], answer.get("authorisation"), faults)

    notes = {n["note_id"]: n for n in _notes(request)}
    differences = {d["field"]: d for d in question["differences"]}
    asked = [(note_id, field) for note_id in notes for field in differences]
    rows = [row for row in answer["notes"] if isinstance(row, dict)]
    if len(rows) != len(answer["notes"]):
        faults.append("an entry of notes is not an object")
    given = [(row.get("note_id"), row.get("field")) for row in rows]
    for key in asked:
        if given.count(key) != 1:
            faults.append("%s on the %s is %s" % (key[0], key[1], "missing" if not given.count(key) else "given %d times" % given.count(key)))
    for key in sorted({(str(a), str(b)) for a, b in given if (a, b) not in asked}):
        faults.append("%s on the %s is not a pair the question asked about" % key)
    bearing = []
    for row in rows:
        key, mark, says = (row.get("note_id"), row.get("field")), row.get("mark"), _plain(row.get("says"))
        if key not in asked:
            continue
        if mark not in NOTE_MARKS:
            faults.append('%s on the %s has the mark "%s", which is not one of: %s' % (key[0], key[1], mark, ", ".join(NOTE_MARKS)))
        elif mark == DOES_NOT_BEAR:
            if says:
                faults.append("%s is said not to bear on the %s and the answer still quotes words" % key)
        elif _quote_fault(says, notes[key[0]]["text"]):
            faults.append("%s on the %s quotes %s" % (key[0], key[1], _quote_fault(says, notes[key[0]]["text"])))
        elif not _value_words(says) & _value_words(differences[key[1]]["on_the_request"], differences[key[1]]["on_the_losing_operator_record"]):
            faults.append("the words quoted from %s name neither value of the %s" % key)
        else:
            bearing.append({**notes[key[0]], "field": key[1], "says": says})

    texts = {t["text_id"]: t for t in question["texts"]}
    matters = []
    for row in answer["matters"]:
        if not isinstance(row, dict):
            faults.append("an entry of matters is not an object")
            continue
        text_id, rule_id, says = row.get("text_id"), row.get("rule"), _plain(row.get("says"))
        if text_id not in texts:
            faults.append("a matter is said to come from %s, which is not a text of the question" % text_id)
        elif rule_id not in RULE_IDS:
            faults.append("a matter is set beside %s, which is not one of the porting rules" % rule_id)
        elif _quote_fault(says, texts[text_id]["text"]):
            faults.append("the matter from %s quotes %s" % (text_id, _quote_fault(says, texts[text_id]["text"])))
        else:
            matters.append({"text_id": text_id, "rule": rule_id, "says": says})
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    order = list(notes)
    bearing.sort(key=lambda b: (order.index(b["note_id"]), b["field"]))
    return {"porting_request_id": request["id"], "authorisation": authorisation, "bearing": bearing, "matters": matters}


# ---------------------------------------------------------------- the rows, from the system's fields

def _source(*ids):
    seen = []
    for x in ids:
        if x and x not in seen:
            seen.append(x)
    return "; ".join(seen) or "-"


def _row(rule, what, source, mark):
    what = _plain(what)
    what = what[:-1] if re.search(r'[.!?]"\.$', what) else what   # a quote that ends a cell keeps its own full stop only
    return {"rule": rule["id"], "title": _plain(rule.get("title")), "what": what, "source": _plain(source), "mark": mark}


def _quoted(text):
    """Words of a record between quotation marks, as the record holds them, and a full stop after them where they end without one."""
    text = _plain(text)
    return '"%s"' % text + ("" if text[-1:] in ".!?" else ".")


def _note_words(note):
    return "Note on %s of %s by the %s: %s" % (note["note_id"].rsplit(" note ", 1)[0], note["date"], note["author_role"], _quoted(note["text"]))


def _compared_row(request, rule, judged):
    field = COMPARED[rule["id"]]
    c = _compared(request, field)
    sentence = _sentence(c.get("sentence"))
    base = _source(request["id"], request["losing_operator"])
    if c.get("result") == "same":
        return _row(rule, sentence, base, "met")
    if c.get("result") == "different":
        notes = [b for b in judged["bearing"] if b["field"] == field]
        if notes:
            return _row(rule, " ".join([sentence] + [_note_words(n) for n in notes] + [NOTE_SENTENCE]),
                        _source(request["id"], request["losing_operator"], request["account_id"]), "different, with a note")
        return _row(rule, sentence, base, "not met")
    registration = request["losing_operator_record"].get("registration")
    if field == "name" and c.get("missing_on") == "the losing operator's record" and registration not in (None, "registered"):
        return _row(rule, "%s %s" % (sentence, SILENT_SENTENCE), base, "rules silent")
    return _row(rule, sentence, base, "missing")


def _number_row(request, rule):
    numbers = [c for c in _added(request)["comparison"] if c.get("field") == "number"]
    span = _added(request)["range"]
    base = _source(request["id"], request["losing_operator"])
    if not span.get("is_a_range"):
        c = numbers[0]
        if c.get("result") != "same":
            return _row(rule, _sentence(c.get("sentence")), base, "missing")
        return _row(rule, _sentence(c.get("sentence")), base, "met" if c.get("status_on_the_losing_operator_record") == "active" else "not met")
    held = [c for c in numbers if c.get("result") == "same"]
    other = [c for c in held if c.get("status_on_the_losing_operator_record") != "active"]
    if not held:
        return _row(rule, "No number of the range is on the losing operator's record; that is the matter of PR-8.", base, "missing")
    parts = ["%s %s of the range %s on the losing operator's record" % (
        span.get("on_the_losing_account"), "number" if span.get("on_the_losing_account") == 1 else "numbers",
        "is" if span.get("on_the_losing_account") == 1 else "are")]
    parts[0] += ", each with the status active" if not other else ""
    parts += ["%s has the status %s" % (c["on_the_request"], c.get("status_on_the_losing_operator_record")) for c in other]
    absent = list(span.get("not_on_the_losing_account") or [])
    if absent:
        parts.append("%s %s not on the losing operator's record, which is the matter of PR-8" % (_listed(absent), "is" if len(absent) == 1 else "are"))
    return _row(rule, "; ".join(parts) + ".", base, "not met" if other else "met")


def _authorisation_row(request, rule, judged):
    auth = request["request"].get("authorisation") or {}
    days = _added(request)["days_since_authorisation"]
    words = "Authorisation, as the request gives it: %s" % _quoted(auth.get("as_written"))
    sentence = _sentence(days.get("sentence"))
    if not auth.get("on_the_request"):
        free = _plain(request["request"].get("free_text"))
        parts = [words, sentence] + (["Free text of the request: %s" % _quoted(free)] if free else [])
        return _row(rule, " ".join(parts + ["An authorisation by the account holder is what is not there."]), request["id"], "missing")
    if judged["authorisation"]["mark"] == NOT_BY_HOLDER:
        return _row(rule, "%s The words do not say it is by the account holder, and an authorisation by the account holder is what is not "
                          "there. %s" % (words, sentence), request["id"], "missing")
    mark = {True: "met", False: "not met"}.get(days.get("meets_the_limit"), "missing")
    return _row(rule, "%s %s" % (words, sentence), request["id"], mark)


def _last_port_row(request, rule):
    p = _added(request)["days_since_last_port"]
    return _row(rule, _sentence(p.get("sentence")), _source(request["id"], request["losing_operator"]), "met" if p.get("meets_the_limit") else "not met")


def _date_row(request, rule):
    dates = _added(request)["dates_allowed"]
    against = "too early" if rule["id"] == "PR-6" else "too late"
    return _row(rule, _sentence(dates.get("sentence")), request["id"], "not met" if dates.get("falls") == against else "met")


def _range_row(request, rule):
    span = _added(request)["range"]
    base = _source(request["id"], request["losing_operator"])
    if not span.get("is_a_range"):
        return _row(rule, _sentence(span.get("sentence")), base, "does not apply")
    if span.get("not_on_the_losing_account"):
        return _row(rule, "%s %s" % (_sentence(span.get("sentence")), RANGE_SENTENCE), base, "not met")
    return _row(rule, _sentence(span.get("sentence")), base, "met")


def check_rows(request, rules, judged):
    """One row for every rule the rules list holds, in its order, each once. A matter that the model found and that no
    rule speaks of marks the row of the rule it was set beside rules silent, with the words it was found in."""
    request, items = checked_reads(request, rules)
    rows = []
    for rule in items:
        if rule["id"] in COMPARED:
            rows.append(_compared_row(request, rule, judged))
        elif rule["id"] == "PR-3":
            rows.append(_number_row(request, rule))
        elif rule["id"] == "PR-4":
            rows.append(_authorisation_row(request, rule, judged))
        elif rule["id"] == "PR-5":
            rows.append(_last_port_row(request, rule))
        elif rule["id"] in ("PR-6", "PR-7"):
            rows.append(_date_row(request, rule))
        else:
            rows.append(_range_row(request, rule))
    for matter in judged["matters"]:
        row = next(r for r in rows if r["rule"] == matter["rule"])
        found_in = matter["text_id"].rsplit(" note ", 1)[0] if " note " in matter["text_id"] else request["id"]
        what = row["what"] if row["what"].endswith((".", '"')) else row["what"] + "."
        what = what.replace(" " + SILENT_SENTENCE, "")
        row.update(what=_plain("%s %s reads %s No porting rule speaks of it. %s" % (what, _text_name(matter["text_id"]), _quoted(matter["says"]),
                                                                                   SILENT_SENTENCE)),
                   source=_source(*(row["source"].split("; ") + [found_in])), mark="rules silent")
    return rows


def _text_name(text_id):
    """ACC-1174 note 1 as Note 1 on ACC-1174, and PRT-4501 free text as The free text of PRT-4501."""
    if " note " in text_id:
        account, n = text_id.rsplit(" note ", 1)
        return "Note %s on %s" % (n, account)
    return "The free text of %s" % text_id.rsplit(" free text", 1)[0]


def proposal(request, rows):
    """The next step of the porting desk, the first of five that fits, from the rows and the read alone. None approves or
    rejects the port, moves a date, tells the customer or writes to another operator. Every id, number and date is the
    read's."""
    marks = dict((row["rule"], row["mark"]) for row in rows)
    rules = [row["rule"] for row in rows]
    silent = [x for x in rules if marks[x] == "rules silent"]
    if silent:
        return DECIDE_SILENT % (_listed(silent), request["id"])
    absent = list(_added(request)["range"].get("not_on_the_losing_account") or [])
    if marks.get("PR-8") == "not met" and absent:
        return SETTLE_NUMBERS % (_listed(absent), request["id"], "it is" if len(absent) == 1 else "they are")
    noted = [COMPARED[x] for x in rules if x in COMPARED and marks[x] == "different, with a note"]
    if noted:
        return DECIDE_NOTE % (request["account_id"], _listed(noted), request["id"], _listed([TWO_OF[f] for f in noted]))
    open_rules = [x for x in rules if marks[x] in ("not met", "missing")]
    if len(open_rules) == 1:
        return SETTLE_ONE_RULE % (open_rules[0], request["id"], marks[open_rules[0]])
    if open_rules:
        return SETTLE_RULES % (_listed(open_rules), request["id"])
    return DECIDE_ON % (request["id"], dates_allowed(request))


def dates_allowed(request):
    dates = _added(request)["dates_allowed"]
    return "%s to %s" % (when(dates.get("earliest")), when(dates.get("latest")))


def _numbers(request):
    span = request["request"].get("range")
    if span:
        return "the range %s to %s" % (span.get("first"), span.get("last"))
    return "the number %s" % request["request"]["numbers"][0]


def _to_settle(request, row, judged):
    """What the porting desk must have or decide for one row that is not met or does not apply."""
    rule_id, mark = row["rule"], row["mark"]
    if mark == "rules silent":
        return "what holds where the porting rules are silent (%s)" % rule_id
    if rule_id in COMPARED:
        field = COMPARED[rule_id]
        c = _compared(request, field)
        if mark == "different, with a note":
            return "whether the note on %s settles the %s" % (request["account_id"], field)
        if mark == "not met":
            return "which %s holds, %s on the request or %s on the losing operator's record" % (
                field, c.get("on_the_request"), c.get("on_the_losing_operator_record"))
        return "the %s, which is missing on %s" % (field, c.get("missing_on"))
    if rule_id == "PR-3":
        return "the status of each number of the request on the losing operator's record" if mark == "not met" else \
            "the number of the request on the losing operator's record"
    if rule_id == "PR-4":
        limit = _added(request)["days_since_authorisation"].get("limit_days")
        return ("an authorisation by the account holder dated not more than %s days before the request" % limit if mark == "not met"
                else "an authorisation by the account holder")
    if rule_id == "PR-5":
        return "whether the port may go for a number ported in the days of PR-5"
    if rule_id in ("PR-6", "PR-7"):
        return "the port date, which is outside the dates the rules allow"
    return "whether the rest may go"


def summary_lines(request, rules, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    request, items = checked_reads(request, rules)
    rows = check_rows(request, items, judged)
    added = _added(request)
    customer = added.get("customer") or {}
    dates = added["dates_allowed"]
    lines = ["Porting request %s for %s from %s: %s (%s, %s), received %s; %s." % (
        request["id"], _numbers(request), request["losing_operator"], customer.get("name") or request["request"].get("name"),
        request["customer_id"], request["account_id"], added["received_written_out"],
        STATUS_WORDS.get(request["status"], "its status is %s" % request["status"])),
        "Dates the rules allow: %s. Date asked for: %s, %s." % (dates_allowed(request), when(dates.get("asked_for")), dates.get("falls"))]
    open_rows = [row for row in rows if row["mark"] in OPEN_MARKS]
    if not open_rows:
        lines.append("The request and the records show what every rule asks for.")
    else:
        start = "The porting rules do not cover the request. " if any(r["mark"] == "rules silent" for r in open_rows) else ""
        lines.append(start + " ".join("%s is marked %s: %s" % (row["rule"], row["mark"], _sentence(_lower_start(row["what"])))
                                      for row in open_rows))
    settle = [_to_settle(request, row, judged) for row in open_rows]
    line = ("The porting desk must have or decide: %s." % "; ".join(settle) if settle
            else "Nothing is left to settle; the porting desk decides on the port.")
    if added.get("orders_that_name_the_number"):
        line += " " + _sentence(added.get("orders_sentence"))
    lines += [line, DESK_SENTENCE]
    return lines


def save_body(request, rules, judged):
    """The body of save_porting_check: the eight rows, the dates the rules allow, the proposal, the summary and the author."""
    rows = check_rows(request, rules, judged)
    body = {"rows": [{"rule": r["rule"], "what_the_request_and_the_records_show": r["what"] or "-", "source": r["source"] or "-",
                      "mark": r["mark"]} for r in rows],
            "dates_allowed": dates_allowed(_loaded(request)), "proposal": proposal(_loaded(request), rows),
            "summary": "\n".join(summary_lines(request, rules, judged)), "drafted_by": AUTHOR}
    if any("_" in str(value) for row in body["rows"] for value in row.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the check never shows. %s"
                         % (judged["porting_request_id"], NOTHING))
    return body


def render_reply(request, rules, judged, saved):
    """The reply in the shape the instructions set. Every row is written here, from the system's fields and the checked answer."""
    request, items = checked_reads(request, rules)
    saved = _loaded(saved)
    body = save_body(request, items, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The orders system did not say that the check of %s was saved. No reply was written." % judged["porting_request_id"])
    if (request.get("id") != judged["porting_request_id"] or draft.get("porting_request_id") != request["id"] or draft.get("rows") != body["rows"]
            or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was written. No reply was written. "
                         "Read the checks saved on the request before relying on any of them." % (judged["porting_request_id"], draft["version"]))
    rows = check_rows(request, items, judged)
    out = ["Summary"] + summary_lines(request, items, judged) + [
        "Saved: the draft check was saved as version %s." % draft["version"],
        "", "Draft porting check. For the porting desk. Not issued.", "",
        "| # | Rule | What the request and the records show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s %s | %s | %s | %s |" % (n, r["rule"], r["title"], r["what"] or "-", r["source"] or "-", r["mark"])
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py request.json rules.json answer.json      prints the body of the save
    # python step.py "a message that names PRT-4501"           prints the porting request id
    if len(sys.argv) == 4:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        print(json.dumps(save_body(read[0], read[1], check_answer(*read)), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
