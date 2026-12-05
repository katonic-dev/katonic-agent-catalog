"""Fraud Detection, the code steps of the workflow. Plain Python, standard library only.

The operator's fraud system does every measure of this job. One read of the night's list gives each account the screening
put up, already measured: the seven patterns in order, each with the measured value, the threshold, the standing and the
system's sentence, and the records behind a pattern that is met; the outgoing calls of each line by day; and the service
address the account holds set beside the one the line-opening records give, with whether the two are the same. A second
read gives the written patterns, with each one's title and the text of its test. What the system does not do is read the
notes on an account. That is the one judgement of this job, and the model step gives it, only for the accounts that hold
a note. Code writes every row, every mark, every proposed step, the summary, the body of the save and the reply.

The customer's marker, which says whether the customer record says the customer is recorded as vulnerable, comes with each
account in the same read. It is the operator's own record and carries no reason. Code places it: a row of its own, the
reason a pattern that is met leads to needs a person and not to refer, and the summary. It is never sent to the model, so
no answer of the model can add it or take it away.

find_account(message)                                   the one account the message names, or none, and the night, or none
checked_read(listing, patterns, asked)                  the two reads, or a stop
prepare(listing, patterns, asked)                       the question for the model: the notes to read, with what was measured
check_answer(listing, patterns, answer, asked)          the model's answer held to what was read, or a stop
save_body(listing, patterns, judged, asked)             the body of save_fraud_referral
render_reply(listing, patterns, judged, saved, asked)   the reply, in the shape the agent's instructions set

listing is what list_flagged_accounts returns, called with the arguments find_account gives; asked is what find_account
gives, as JSON text or as a dict; patterns is what get_fraud_patterns returns, answer the model's JSON and saved what
save_fraud_referral returns. With an account's id the read holds that one account as the list gives it, and every function
below writes its entry by the same rules as for the whole list. A function that cannot go on stops with plain sentences
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ACCOUNT_ID = r"\bACC-\d+\b"
ASKS_FOR = r"\bfraud\s+referrals?\b"
DATE = r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}\b"
NIGHT_ASKED = r"\bnight\s+of\b(.*)$"
WHOLE = "the whole night's list"
PATTERN_IDS = ("FP-1", "FP-2", "FP-3", "FP-4", "FP-5", "FP-6", "FP-7")
MET, NOT_MET, UNTOLD = "met", "not met", "cannot be told"
STANDINGS = (MET, NOT_MET, UNTOLD)
EXPLAINED, SILENT, DISAGREE, WORTH = "explained on the record", "patterns silent", "disagree", "worth a look"
VULNERABLE = "recorded as vulnerable"
VULNERABLE_POINT = "Customer record: recorded as vulnerable"
VULNERABLE_SENTENCE = ("A referral can end in a bar on a customer who may be the victim, so the account is not proposed for "
                       "referral by the patterns alone. A person on the fraud desk looks first, with the operator's procedure for "
                       "vulnerable customers.")
MARKER_KEYS = ("recorded_as_vulnerable", "sentence")
REFER, NO_REFERRAL, PERSON = "refer", "no referral", "needs a person"
EXPLAINS, POINT, NOTHING_BORNE = "explains a pattern that is met", "raises a point no pattern covers", "bears on nothing"
JUDGED_MARKS = (EXPLAINS, POINT, NOTHING_BORNE)
NOT_BEHIND = ("lines_outside_the_period", "line_opening_records_that_give_none", "registrations_in_the_period")
AUTHOR = "Fraud Detection (workflow form)"
HEADING = "Draft fraud referrals. For the fraud desk. Not issued."
LOOK_FIRST = "look first at the accounts marked needs a person"
DECIDE_REFERRALS = "decide on the accounts proposed for referral"
NOTHING_TO_REFER = "nothing to refer: no pattern is met on the accounts listed"
DECIDES = ("The fraud desk decides on every account. A pattern that is met is a reason for the fraud desk to look, not a "
           "finding about any person. No line is suspended and no customer is contacted.")
NOT_READ = "The system gives the pattern as met and does not read the note."
NO_PATTERN = "None of the written patterns covers this."
NEITHER = "Neither is chosen."
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was saved."
NO_LIST = "No referral was written and nothing was saved."
NOT_HELD = "The fraud system holds no account with the id %s. Nothing else was read and nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READ_KEYS = ("list_id", "screened_on", "day", "list_held_for_the_day", "count", "items", "sentence", "accounts_with_a_pattern_met")
ITEM_KEYS = ("account_id", "account", "customer", "lines", "notes_on_the_account", "measurement_worked_out", "also_worked_out",
             "decision_of_the_fraud_desk")
PATTERN_KEYS = ("pattern_id", "measured", "threshold", "standing", "sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _quoted(text):
    """The words of a record between quotation marks, as the record holds them."""
    return '"%s"' % _plain(text)


def when(iso):
    """2026-09-14 as 14 Sep 2026."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def _iso(text):
    """A day written as 2026-11-28 or as 28 Nov 2026, as 2026-11-28. Anything else as it is."""
    text = _plain(text).replace(",", "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    parts = text.rstrip(".").split()
    if len(parts) == 3 and parts[0].isdigit() and parts[2].isdigit():
        month = [i + 1 for i, m in enumerate(MONTHS) if parts[1].lower().startswith(m.lower())]
        if month:
            return "%s-%02d-%02d" % (parts[2], month[0], int(parts[0]))
    return text


def _day_of(words):
    """14 Sep 2026 as 2026-09-14, to compare two days."""
    day, month, year = words.split()
    return "%s-%02d-%02d" % (year, MONTHS.index(month) + 1, int(day))


def form_words(message):
    """The words of the form's field where the run was started from the form and not from a typed message. The step is
    given the message with the form's field after it. The published form gives its fields as JSON text, such as
    {"region": "Tallowby"} Tallowby; the builder's test gives one line a field, such as region: Tallowby Tallowby.
    Words given twice count once. None for a typed message."""
    text = " ".join(str(message or "").split())
    values = None
    if text.startswith("{"):
        try:
            form, end = json.JSONDecoder().raw_decode(text)
        except ValueError:
            form = None
        if isinstance(form, dict):
            # The Work Room's form adds fields of its own beside the form's (a preset, a list of sources):
            # only a field that holds text or a number is a word of the form.
            values = [v for v in form.values() if isinstance(v, (str, int, float)) and not isinstance(v, bool)] + [text[end:]]
    else:
        line = re.fullmatch(r"[a-z][a-z0-9_]*:(.*)", text)
        if line:
            said = line.group(1).split()
            half = len(said) // 2
            values = [" ".join(said[:half] if half and said[:half] == said[half:] else said)]
    if values is None:
        return None
    words = []
    for value in values:
        value = " ".join(str("" if value is None else value).split())
        if value and value not in words:
            words.append(value)
    return " ".join(words)


def find_account(message):
    """What the run asks for: the one account the message names by its id, or none for the whole night's list, and the
    night of the screening, or none for the operator's own date. A message that asks for something other than the fraud
    referrals, names two accounts or gives a night that cannot be read stops the run before any read. The answer is the
    arguments of the read: {"account_id": ..., "day": ...}."""
    words = form_words(message)
    text = words if words is not None else " ".join(str(message or "").split())
    day = re.search(DATE, text)
    given = re.search(NIGHT_ASKED, text, re.I)
    rest = text.replace(day.group(0), " ") if day else text
    if words is not None and re.search(r"\b(whole|all|every|list)\b", rest, re.I) and not re.search(ACCOUNT_ID, rest, re.I):
        # The form's field holds words that ask for the whole night's list.
        rest = ""
    found = []
    for account in re.findall(ACCOUNT_ID, rest, re.I):
        if account.upper() not in found:
            found.append(account.upper())
    left = re.sub(NIGHT_ASKED, " ", re.sub(ACCOUNT_ID, " ", rest, flags=re.I), flags=re.I)
    if re.sub(r"[\W_]+", "", left) and not re.search(ASKS_FOR, left, re.I):
        raise SystemExit("The message does not ask for the fraud referrals. This workflow prepares the draft fraud referrals for "
                         "the fraud desk and nothing else: it suspends no line, blocks no number, contacts no customer and "
                         "records no decision. %s" % NOTHING_READ)
    if len(found) > 1:
        raise SystemExit("The message must name one account, or none for the whole night's list, and it names %s. %s"
                         % (", ".join(found), NOTHING_READ))
    if not day and given and given.group(1).strip(" .?!"):
        raise SystemExit("The night the message gives, %s, could not be read as a date. %s" % (given.group(1).strip(" .?!"), NOTHING_READ))
    return {"account_id": found[0] if found else "", "day": _iso(day.group(0)) if day else ""}


def _asked(asked):
    """What find_account gave, as a dict: {"account_id": ..., "day": ...}. Nothing given, or the words of the whole list, is
    the whole night's list of the operator's own date."""
    if isinstance(asked, dict):
        value = asked
    else:
        text = _plain(asked)
        value = json.loads(text) if text.startswith("{") else {"account_id": "" if text in ("", WHOLE) else text, "day": ""}
    return {"account_id": _plain(value.get("account_id")).upper(), "day": _plain(value.get("day"))}


def _one(asked):
    """The one account asked for, or WHOLE for the whole night's list."""
    return _asked(asked)["account_id"] or WHOLE


def _behind(pattern):
    """The ids of the records behind a value that is met, as the system gives them: never a line outside the period."""
    out = []

    def walk(node, key=""):
        if key in NOT_BEHIND:
            return
        if isinstance(node, dict):
            if isinstance(node.get("id"), str) and node["id"] not in out:
                out.append(node["id"])
            for k, v in node.items():
                walk(v, k)
        elif isinstance(node, list):
            for v in node:
                walk(v, key)

    walk(pattern.get("records_behind") or {})
    return out


def _titles(patterns):
    return {p["id"]: _plain(p["title"]) for p in patterns["items"]}


def checked_read(listing, patterns, asked=None):
    """The two reads as Python values, or a stop. An account the operator does not hold, a night the system holds no list
    for, and an account that is not on the night's list each stop with the two sentences the instructions set. Otherwise
    the list must be what was asked for, hold every part the referrals are written from and agree with itself, and the
    written patterns must be FP-1 to FP-7."""
    listing, patterns, want = _loaded(listing), _loaded(patterns), _asked(asked)
    if isinstance(listing, dict) and "items" not in listing and want["account_id"] and "holds no account" in _plain(listing.get("detail")):
        raise SystemExit(NOT_HELD % want["account_id"])
    if not isinstance(listing, dict) or not isinstance(listing.get("items"), list):
        raise SystemExit("The night's list was not read. %s" % NOTHING)
    if not isinstance(patterns, dict) or not isinstance(patterns.get("items"), list):
        raise SystemExit("The written fraud patterns were not read. %s" % NOTHING)
    given = [p.get("id") for p in patterns["items"] if isinstance(p, dict) and _plain(p.get("title")) and _plain(p.get("test"))]
    if tuple(given) != PATTERN_IDS:
        raise SystemExit("The written fraud patterns read are %s, each with a title and a test, and not FP-1 to FP-7 in order. %s"
                         % (", ".join(str(g) for g in given) or "none", NOTHING))
    missing = [key for key in READ_KEYS if key not in listing]
    if missing:
        raise SystemExit("The read of the night's list does not hold %s, so the referrals cannot be written from it. %s"
                         % (", ".join(missing), NOTHING))
    items = listing["items"]
    if want["day"] and _iso(want["day"]) != listing["day"]:
        raise SystemExit("The message asks for the list of the night of %s and the list read is of %s. %s"
                         % (_plain(want["day"]), _plain(listing.get("day_written_out")) or listing["day"], NOTHING))
    if _plain(listing.get("asked_for")).upper() != want["account_id"]:
        raise SystemExit("The message asks for %s and the list read is for %s. %s"
                         % (want["account_id"] or WHOLE, _plain(listing.get("asked_for")) or WHOLE, NOTHING))
    if listing["list_held_for_the_day"] is not True or (not items and listing["count"] == 0):
        raise SystemExit("%s %s" % (_sentence(listing["sentence"]), NO_LIST))
    if listing["count"] != len(items):
        raise SystemExit("The read of the night's list gives %s accounts and lists %d. %s" % (listing["count"], len(items), NOTHING))
    faults, ids = [], []
    for n, item in enumerate(items, start=1):
        lacks = [key for key in ITEM_KEYS if key not in item] if isinstance(item, dict) else list(ITEM_KEYS)
        if lacks:
            faults.append("account %d of the list does not hold %s" % (n, ", ".join(lacks)))
            continue
        aid, m = item["account_id"], item["measurement_worked_out"] or {}
        ids.append(aid)
        if not re.fullmatch(r"ACC-\d+", str(aid)) or (item["account"] or {}).get("id") != aid:
            faults.append("%s is not the id of the account it is given with" % aid)
            continue
        if not _plain((item["customer"] or {}).get("name")) or not item["lines"]:
            faults.append("%s has no customer or no line" % aid)
        marker = (item["customer"] or {}).get("vulnerable")
        if not isinstance(marker, dict) or any(k not in marker for k in MARKER_KEYS) \
                or marker["recorded_as_vulnerable"] not in (True, False) or not _plain(marker["sentence"]):
            faults.append("the customer record of %s does not say whether the customer is recorded as vulnerable" % aid)
        measured = m.get("patterns") or []
        if [p.get("pattern_id") for p in measured] != list(PATTERN_IDS) or any(k not in p for p in measured for k in PATTERN_KEYS):
            faults.append("the measurement of %s is not FP-1 to FP-7 in order, each with its value, threshold, standing and sentence" % aid)
            continue
        for p in measured:
            if p["standing"] not in STANDINGS:
                faults.append('%s of %s has the standing "%s", which is not one of: %s' % (p["pattern_id"], aid, p["standing"], ", ".join(STANDINGS)))
            elif not _plain(p["sentence"]):
                faults.append("%s of %s has no sentence" % (p["pattern_id"], aid))
            elif p["standing"] == MET and not _behind(p):
                faults.append("%s of %s is met and the read names no record behind it" % (p["pattern_id"], aid))
            elif p["standing"] == UNTOLD and not _plain(p["measured"]).startswith(UNTOLD):
                faults.append("%s of %s cannot be told and is given a value" % (p["pattern_id"], aid))
        if m.get("patterns_met") != [p["pattern_id"] for p in measured if p["standing"] == MET] or not _plain(m.get("sentence")):
            faults.append("the patterns met on %s are not the patterns whose standing is met, or the account has no sentence" % aid)
        calls = (item["also_worked_out"] or {}).get("outgoing_calls_by_day")
        if not isinstance(calls, list) or sorted(c.get("line_id") for c in calls) != sorted(ln.get("id") for ln in item["lines"]):
            faults.append("the calls by day of %s are not one for each of its lines" % aid)
        compared = (item["also_worked_out"] or {}).get("addresses_compared") or {}
        if compared.get("same") not in (True, False, None) or not _plain(compared.get("sentence")):
            faults.append("the addresses of %s are not compared with a sentence" % aid)
        for note in item["notes_on_the_account"] or []:
            if not (isinstance(note, dict) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(note.get("date"))[:10])
                    and _plain(note.get("author_role")) and _plain(note.get("text"))):
                faults.append("a note on %s has no date, no author's role or no text" % aid)
    if len(ids) != len(set(ids)):
        faults.append("an account is listed twice")
    met = [i["account_id"] for i in items if isinstance(i, dict) and (i.get("measurement_worked_out") or {}).get("patterns_met")]
    if not faults and listing["accounts_with_a_pattern_met"] != met:
        faults.append("the accounts with a pattern met, %s, are not the accounts whose measurement has one" % (", ".join(listing["accounts_with_a_pattern_met"]) or "none"))
    if not _plain(listing["sentence"]):
        faults.append("the read has no sentence on the list")
    if faults:
        raise SystemExit("The read of the night's list was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    if want["account_id"] and ids != [want["account_id"]]:
        raise SystemExit("The message asks for %s and the list read holds %s. %s" % (want["account_id"], ", ".join(ids), NOTHING))
    return listing, patterns


def in_scope(listing, asked=None):
    """The accounts this run writes up: the whole list, in its order, or the one account asked for."""
    one = _one(asked)
    return [item for item in listing["items"] if one == WHOLE or item["account_id"] == one]


def _notes(item):
    """The notes on an account, each with an id of the account and its place: ACC-0000 note 1."""
    return [dict(note, note_id="%s note %d" % (item["account_id"], n)) for n, note in enumerate(item["notes_on_the_account"] or [], start=1)]


def prepare(listing, patterns, asked=None):
    """The question for the model: each account of the run that holds a note, with its lines, what the system measured,
    the calls by day and its notes; and the written patterns with the text of each test. An account with no note is not
    asked about: it has nothing to read."""
    listing, patterns = checked_read(listing, patterns, asked)
    out = []
    for item in in_scope(listing, asked):
        if not item["notes_on_the_account"]:
            continue
        out.append({"account": item["account_id"],
                    "lines": [{"line": ln["id"], "status": ln["status"]} for ln in item["lines"]],
                    "measured": [{"pattern": p["pattern_id"], "standing": p["standing"], "sentence": _plain(p["sentence"])}
                                 for p in item["measurement_worked_out"]["patterns"]],
                    "calls_by_day": [_plain(c["sentence"]) for c in item["also_worked_out"]["outgoing_calls_by_day"]],
                    "notes": [{"note_id": n["note_id"], "date": when(n["date"]), "written_by": _plain(n["author_role"]),
                               "text": n["text"]} for n in _notes(item)]})
    return {"accounts": out, "written_patterns": [{"pattern": p["id"], "title": _plain(p["title"]), "test": _plain(p["test"])}
                                                  for p in patterns["items"]]}


def _used_on_or_after(item, line, iso):
    """True when the system's calls by day give the line one call or more on the note's day or after it."""
    sentence = next((c["sentence"] for c in item["also_worked_out"]["outgoing_calls_by_day"] if c["line_id"] == line), "")
    days = re.findall(r"\b(\d+) on (\d{1,2} (?:%s) \d{4})\b" % "|".join(MONTHS), sentence or "")
    return any(int(count) > 0 and _day_of(day) >= str(iso)[:10] for count, day in days)


def check_answer(listing, patterns, answer, asked=None):
    """The model's answer held to what was read. Every note it was given is judged once, with one of the three marks.
    "explains a pattern that is met" names a pattern the system gives as met on that account and quotes the note letter
    for letter. "raises a point no pattern covers" names a line of the account that the system's calls by day show in use
    on the note's day or after it, and quotes the note letter for letter. "bears on nothing" quotes nothing. Any fault
    stops the run before the save."""
    listing, patterns = checked_read(listing, patterns, asked)
    answer = _loaded(answer)
    asked_notes = {n["note_id"]: (item, n) for item in in_scope(listing, asked) for n in _notes(item)}
    if not isinstance(answer, dict) or not isinstance(answer.get("notes"), list):
        raise SystemExit("The model's answer holds no list of notes. %s" % NOTHING)
    judged, faults = {}, []
    for entry in answer["notes"]:
        entry = entry if isinstance(entry, dict) else {}
        nid = _plain(entry.get("note_id"))
        mark = _plain(entry.get("mark")).lower()
        quote = str(entry.get("quote") or "").strip()
        pattern = _plain(entry.get("pattern_id")).upper()
        line = _plain(entry.get("line_id")).upper()
        if nid not in asked_notes:
            faults.append("the answer judges %s, which is not a note it was given" % (nid or "an entry with no note id"))
            continue
        if nid in judged:
            faults.append("the answer judges %s twice" % nid)
            continue
        item, note = asked_notes[nid]
        if mark not in JUDGED_MARKS:
            faults.append('the mark of %s, "%s", is not one of: %s' % (nid, mark, "; ".join(JUDGED_MARKS)))
        elif mark == NOTHING_BORNE and (quote or pattern or line):
            faults.append("%s is marked %s and still quotes the note or names a pattern or a line" % (nid, mark))
        elif mark != NOTHING_BORNE and (not quote or len(quote) > 300 or quote not in note["text"]):
            faults.append("the words given for %s are not in the note letter for letter" % nid)
        elif mark == EXPLAINS and pattern not in item["measurement_worked_out"]["patterns_met"]:
            faults.append("%s is said to explain %s, which the system does not give as met on %s" % (nid, pattern or "no pattern", item["account_id"]))
        elif mark == EXPLAINS and line:
            faults.append("%s is said to explain a pattern and also names a line" % nid)
        elif mark == POINT and line not in [ln["id"] for ln in item["lines"]]:
            faults.append("%s is said to raise a point on %s, which is not a line of %s" % (nid, line or "no line", item["account_id"]))
        elif mark == POINT and pattern:
            faults.append("%s is said to raise a point no pattern covers and also names %s" % (nid, pattern))
        elif mark == POINT and not _used_on_or_after(item, line, note["date"]):
            faults.append("%s is said to raise a point on %s, and the system's calls by day show no call of %s on %s or after"
                          % (nid, line, line, when(note["date"])))
        else:
            judged[nid] = {"mark": mark, "pattern_id": pattern if mark == EXPLAINS else "", "line_id": line if mark == POINT else "",
                           "quote": quote}
    left = [nid for nid in asked_notes if nid not in judged]
    if left and not faults:
        faults.append("the answer leaves out %s" % ", ".join(left))
    if faults:
        raise SystemExit("The model's answer was not used: %s. %s" % ("; ".join(faults), NOTHING))
    return judged


def _vulnerable(item):
    """True when the system's marker says the customer of the account is recorded as vulnerable."""
    return item["customer"]["vulnerable"]["recorded_as_vulnerable"] is True


def _note_words(note):
    return "Note of %s by the %s: %s" % (when(note["date"]), _plain(note["author_role"]), _quoted(note["text"]))


def _row(point, pattern_id, measured, record, mark):
    return {"pattern_or_point": _plain(point), "pattern_id": pattern_id, "measured_against_the_threshold": _plain(measured) or "-",
            "what_the_record_shows": _plain(record), "mark": mark}


def account_rows(item, titles, judged):
    """The rows of one account, in the order the instructions set: each pattern that is met; the account as a whole when
    nothing is met; each point a note raises; two records that disagree; each pattern that cannot be told. A note that
    bears on nothing, and a decision of the fraud desk already recorded, end the record cell of the first row. For a
    customer the record says is recorded as vulnerable, the row of the marker comes after the patterns met, before any
    point a note raises."""
    measured = item["measurement_worked_out"]["patterns"]
    notes = _notes(item)
    marks = {n["note_id"]: judged.get(n["note_id"], {"mark": NOTHING_BORNE}) for n in notes}
    rows = []
    for p in measured:
        if p["standing"] != MET:
            continue
        beside = [n for n in notes if marks[n["note_id"]]["mark"] == EXPLAINS and marks[n["note_id"]]["pattern_id"] == p["pattern_id"]]
        record = [_sentence(p["sentence"]), "Records: %s." % ", ".join(_behind(p))]
        record += [_note_words(n) for n in beside] + ([NOT_READ] if beside else [])
        rows.append(_row("%s %s" % (p["pattern_id"], titles[p["pattern_id"]]), p["pattern_id"],
                         "%s against %s" % (p["measured"], p["threshold"]), " ".join(record), EXPLAINED if beside else MET))
    if not rows:
        told = [p for p in measured if p["standing"] == NOT_MET and p["measured"] != "no pair" and not re.match(r"0 ", p["measured"])]
        rows.append(_row("no pattern met", "", "; ".join("%s %s against %s" % (p["pattern_id"], p["measured"], p["threshold"]) for p in measured),
                         " ".join([_sentence(item["measurement_worked_out"]["sentence"])] + [_sentence(p["sentence"]) for p in told]), NOT_MET))
    if _vulnerable(item):
        rows.append(_row(VULNERABLE_POINT, "", "-", " ".join([_sentence(item["customer"]["vulnerable"]["sentence"])]
                                                             + ([VULNERABLE_SENTENCE] if rows[0]["mark"] != NOT_MET else [])), VULNERABLE))
    lines = {ln["id"]: ln for ln in item["lines"]}
    calls = {c["line_id"]: c["sentence"] for c in item["also_worked_out"]["outgoing_calls_by_day"]}
    for n in notes:
        if marks[n["note_id"]]["mark"] == POINT:
            line = marks[n["note_id"]]["line_id"]
            rows.append(_row("Note of %s set beside the calls of %s" % (when(n["date"]), line), "", "-",
                             " ".join([_note_words(n), _sentence(calls[line]), "%s: %s." % (line, _plain(lines[line]["status"])), NO_PATTERN]),
                             SILENT))
    compared = item["also_worked_out"]["addresses_compared"]
    if compared["same"] is False:
        rows.append(_row("Service address: the account and the line-opening records", "", "-",
                         "%s %s" % (_sentence(compared["sentence"]), NEITHER), DISAGREE))
    for p in measured:
        if p["standing"] == UNTOLD:
            rows.append(_row("%s %s" % (p["pattern_id"], titles[p["pattern_id"]]), p["pattern_id"],
                             "%s against %s" % (p["measured"], p["threshold"]), _sentence(p["sentence"]), WORTH))
    tail = [_note_words(n) for n in notes if marks[n["note_id"]]["mark"] == NOTHING_BORNE]
    decision = item["decision_of_the_fraud_desk"]
    if decision:
        tail.append("Decision of the fraud desk already recorded: %s, by %s (%s)."
                    % (_plain(decision.get("decision")), _plain(decision.get("decided_by")), _plain(decision.get("id"))))
    if tail:
        rows[0]["what_the_record_shows"] = _plain(" ".join([rows[0]["what_the_record_shows"]] + tail))
    return rows


def proposed(rows):
    """One proposed step for the whole account, from the marks of its rows. A pattern met on an account whose customer is
    recorded as vulnerable is not a referral by the row alone: a person looks first."""
    marks = {r["mark"] for r in rows}
    if marks & {EXPLAINED, SILENT, DISAGREE} or (VULNERABLE in marks and MET in marks):
        return PERSON
    return REFER if MET in marks else NO_REFERRAL


def entries(listing, patterns, judged, asked=None):
    """One entry for each account of the run, in the order of the list."""
    titles = _titles(patterns)
    out = []
    for item in in_scope(listing, asked):
        rows = account_rows(item, titles, judged)
        out.append({"account_id": item["account_id"], "proposed": proposed(rows), "rows": rows})
    return out


def _why(entry):
    """The reason for a proposed step, in a few words."""
    rows = entry["rows"]
    if entry["proposed"] == PERSON:
        why = ["customer recorded as vulnerable" for r in rows if r["mark"] == VULNERABLE]
        why += ["a note beside %s" % r["pattern_id"] for r in rows if r["mark"] == EXPLAINED]
        why += ["a note the patterns are silent on" for r in rows if r["mark"] == SILENT]
        why += ["two records disagree" for r in rows if r["mark"] == DISAGREE]
        return ", ".join(why)
    if entry["proposed"] == REFER:
        return "%s met" % " and ".join(r["pattern_id"] for r in rows if r["mark"] == MET)
    return "no pattern met"


def summary_lines(listing, patterns, judged, asked=None):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    made = entries(listing, patterns, judged, asked)
    if _one(asked) == WHOLE:
        def named(step):
            return [e for e in made if e["proposed"] == step]
        return [_sentence(listing["sentence"]),
                "Proposed refer: %s" % (", ".join(e["account_id"] for e in named(REFER)) or "none"),
                "Proposed needs a person: %s" % ("; ".join("%s (%s)" % (e["account_id"], _why(e)) for e in named(PERSON)) or "none"),
                "Proposed no referral: %s" % (", ".join(e["account_id"] for e in named(NO_REFERRAL)) or "none"),
                DECIDES]
    item, entry = in_scope(listing, asked)[0], made[0]
    marker = [_sentence(item["customer"]["vulnerable"]["sentence"])] if _vulnerable(item) else []
    return ["Account %s, %s (%s). %s The account is on the night's list."
            % (item["account_id"], _plain(item["customer"]["name"]), item["customer"]["id"], _sentence(item["measurement_worked_out"]["sentence"]))] \
        + marker + ["Proposed: %s (%s)." % (entry["proposed"], _why(entry)), DECIDES]


def proposal(made):
    """The proposal, from the proposed steps of the entries: the first of the three that holds."""
    steps = {e["proposed"] for e in made}
    return LOOK_FIRST if PERSON in steps else DECIDE_REFERRALS if REFER in steps else NOTHING_TO_REFER


def save_body(listing, patterns, judged, asked=None):
    """The body of save_fraud_referral: one entry for each account of the run, the summary and the author. For one account
    asked for alone the body names it, and the system keeps the entry apart from the night's referral list."""
    listing, patterns = checked_read(listing, patterns, asked)
    return {"entries": entries(listing, patterns, judged, asked), "summary": "\n".join(summary_lines(listing, patterns, judged, asked)),
            "drafted_by": AUTHOR, "account_id": _asked(asked)["account_id"]}


def render_reply(listing, patterns, judged, saved, asked=None):
    """The reply in the shape the instructions set. Written only when the system says the draft was applied, the draft it
    holds is the body that was checked, and the system's own measurement at the time of the save gives as met exactly the
    patterns the draft marks met or explained on the record."""
    listing, patterns = checked_read(listing, patterns, asked)
    saved = _loaded(saved)
    body = save_body(listing, patterns, judged, asked)
    draft = (saved or {}).get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version") or not _plain(saved.get("message")):
        raise SystemExit("The fraud system did not say that the draft referral list was saved: %s %s"
                         % (_plain((saved or {}).get("detail") if isinstance(saved, dict) else "") or "no answer.", NOTHING))
    held = [(e.get("account_id"), e.get("proposed"), e.get("rows")) for e in draft.get("entries") or []]
    if held != [(e["account_id"], e["proposed"], e["rows"]) for e in body["entries"]] or draft.get("summary") != body["summary"] \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft, version %s, is not the referral list that was checked. No reply was written. Read the saved "
                         "fraud referral lists before relying on it." % draft["version"])
    alone = _asked(asked)["account_id"]
    differ = [e["account_id"] for e in draft["entries"] if sorted((e.get("measurement_worked_out_by_the_system") or {}).get("patterns_met") or [])
              != sorted(r["pattern_id"] for r in e["rows"] if r["mark"] in (MET, EXPLAINED))]
    kept = (saved.get("account_id") == alone and draft.get("account_id") == alone and "accounts_on_the_list_with_no_entry" not in draft
            if alone else not draft.get("account_id") and draft.get("accounts_on_the_list_with_no_entry") == [])
    if differ or not kept:
        raise SystemExit("The fraud system's own record of the saved draft, version %s, does not agree with it%s. No reply was written. "
                         "Read the saved fraud referral lists before relying on it."
                         % (draft["version"], ": the patterns met on %s differ" % ", ".join(differ) if differ else ""))
    out = ["Summary"] + summary_lines(listing, patterns, judged, asked) + ["Saved: %s" % _plain(saved["message"]),
                                                                          "", HEADING, "",
                                                                          "| # | Account | Pattern or point | Measured against the threshold | What the record shows | Proposed | Mark |",
                                                                          "|---|---|---|---|---|---|---|"]
    names = {i["account_id"]: "%s %s" % (i["account_id"], _plain(i["customer"]["name"])) for i in listing["items"]}
    n = 0
    for entry in body["entries"]:
        for r in entry["rows"]:
            n += 1
            out.append("| %d | %s | %s | %s | %s | %s | %s |" % (n, names[entry["account_id"]], r["pattern_or_point"],
                                                               r["measured_against_the_threshold"], r["what_the_record_shows"],
                                                               entry["proposed"], r["mark"]))
    return "\n".join(out + ["", "Proposal: " + proposal(body["entries"])])


if __name__ == "__main__":
    # python step.py list.json patterns.json [ACC-0000]   prints the question for the model
    # python step.py "a message that names one account"   prints the arguments of the read
    if len(sys.argv) >= 3 and sys.argv[1].endswith(".json"):
        reads = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        print(json.dumps(prepare(reads[0], reads[1], {"account_id": sys.argv[3] if len(sys.argv) > 3 else "", "day": ""}), indent=1))
    else:
        print(json.dumps(find_account(" ".join(sys.argv[1:]))))
