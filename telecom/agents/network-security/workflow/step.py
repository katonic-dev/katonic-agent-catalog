"""Network Security, the code steps of the workflow. Plain Python, standard library only.

The operator's assurance system already does nearly all of this job. One read of a security alert gives the alert with
the time written out and the day of the month, the window, the log lines as numbered records, every reading worked
out from them (the sign-ins, the source addresses each log gives, the connection attempts, the volume out against the
usual figure), the coverage of each log with every gap, the equipment with what rests on it, the system's urgency mark
and at most three past security incidents like the alert, each compared with it. Each comes with the system's own
sentence. So code writes every row of the write-up, every part and every line of the summary from those fields, and
no model writes any of it.

What only a reader can give is one thing: whether the record of a past incident describes a planned scan of the
operator's own, and if it does, the scanner's address, the day of the month and the hours the record gives. The record
is free text written by the security team when it closed the incident. The model step answers that, incident by
incident, by choosing one of two readings and quoting the record's own words. Code holds every quote to the record it
is said to come from, checks that the address, the day and the hours stand in the quote, and then sets the three facts
of the alert beside them itself. An answer that fails any check is not used: no past incident is then read as a
planned scan, and the write-up says so in fixed words.

find_alert_id(message)            the one alert id in the message, or a stop before any read
prepare(alert, asked_for)         checks the read and builds the question the model answers
check_answer(alert, answer)       holds the model's answer to what was read; a failed answer falls back to no reading
save_body(alert, judged)          the arguments of save_security_writeup
render_reply(alert, judged, saved)   the reply, in the shape the agent's instructions set

alert is what get_security_alert returns and saved what save_security_writeup returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ALERT_ID = r"\bSEC-\d{4}\b"
EXAMPLE_ID = "SEC-0000"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
SCAN, NO_SCAN = "describes a planned scan", "describes no planned scan"
READINGS = (SCAN, NO_SCAN)
ANSWER_KEYS = ("alert_id", "past_incidents")
ENTRY_KEYS = ("incident_id", "reading", "says", "scanner_address", "day_of_the_month", "hours_from", "hours_to")
SCAN_FIELDS = ("scanner_address", "day_of_the_month", "hours_from", "hours_to")
QUOTE_LIMIT = 300
# Words a write-up never uses of an alert, and words that name a cause or somebody behind it. Each is matched at the
# start of a word, so "attack" also finds "attacker" and "cause" finds "caused" but not "because".
FORBIDDEN = ("attack", "intruder", "intrusion", "breach", "compromise", "taken over", "hacked", "hacker", "malicious",
             "brute force", "brute-force", "cause", "behind it", "responsible", "culprit", "insider", "stolen")
AUTHOR = "Network Security (workflow form)"
HEADING = "Draft security write-up. For the security team. Not issued."
PARTS = ("What the alert is", "What the records show", "Past incidents like it and what each turned out to be",
         "What the records do not show")
PART_FIELDS = ("what_the_alert_is", "what_the_records_show", "past_incidents_like_it", "what_the_records_do_not_show")
SETTLE_ADDRESS = "settle which source address is right first, the logs give %s"
SETTLE_GAP = "settle the gap of %s minutes in %s first, from %s to %s"
READ_SIGN_IN = "read the sign-in that succeeded at %s first, %s line %s"
CONFIRM_SCAN = "confirm that the planned scan on the record of %s ran"
READ_BY_URGENCY = {"high": "read it first, the system marks its urgency high",
                   "medium": "read it after any alert marked high, the system marks its urgency medium",
                   "low": "read it after the alerts marked high or medium, the system marks its urgency low"}
DECIDES = "The security team decides what the alert is and how to respond."
NOT_SAY = "The records do not say what the alert is: the security team decides."
KIND_SAYS = "The kind says what was measured, not what the alert is."
CONFIRMS = "The security team confirms that the scan ran."
NOT_READ = ("Whether the record of a past incident describes a planned scan was not read: the answer of the step that reads "
            "the records was not accepted, so no past incident is marked as matching one. The security team reads the "
            "records of the past incidents.")
CANNOT = "cannot be told"
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was saved."
ACK_WORDS = {"unacknowledged": "not acknowledged", "acknowledged": "acknowledged"}
READ_KEYS = ("id", "kind", "alarmRaisedTime", "perceivedSeverity", "state", "ackState", "alarmedObject", "alarmDetails",
             "added_by_the_operator", "window", "log_lines", "readings", "log_coverage", "resource", "urgency_worked_out",
             "similar_past_incidents")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _sentences(text):
    """A text of the system cut into its sentences. A full stop inside an address does not end a sentence."""
    return [part for part in re.split(r"(?<=\.) (?=[A-Z])", _plain(text)) if part]


def form_words(message):
    """The words of the form's field where the run was started from the form and not from a typed message. The step is
    given the message with the form's field after it. The published form gives its fields as JSON text, such as
    {"alert_id": "SEC-1901"} SEC-1901; the builder's test gives one line a field, such as alert_id: SEC-1901 SEC-1901.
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


def find_alert_id(message):
    """The one security alert the message names by its id. Started from the form, the field must hold that id and
    nothing else. A typed message gives its id and nothing more: no other word of it is acted on. No id, two ids, an id
    of another kind of record, or other words in the field stop the run before any read."""
    words = form_words(message)
    text = " ".join(str(message if words is None else words).split())
    found = []
    for alert_id in re.findall(ALERT_ID, text, re.I):
        if alert_id.upper() not in found and alert_id.upper() != EXAMPLE_ID:
            found.append(alert_id.upper())
    others = [x for x in re.findall(ANY_ID, text.upper()) if not re.fullmatch(ALERT_ID, x)]
    if not found and others:
        raise SystemExit("The message names no security alert: %s is not the id of a security alert, which is written SEC- "
                         "and four digits, for example SEC-1901. %s" % (others[0], NOTHING_READ))
    if len(found) != 1:
        raise SystemExit("The message must name one security alert by its id, for example SEC-1901. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING_READ))
    if words is not None and re.sub(ALERT_ID, "", text, flags=re.I).strip(" .,;:"):
        raise SystemExit("The form's field must hold the id of one security alert and nothing else, for example SEC-1901. "
                         "It holds other words as well, and this workflow takes nothing from them. %s" % NOTHING_READ)
    return found[0]


def checked_read(alert, asked_for=""):
    """The read of the alert as a Python value, or a stop: it must be the alert asked for and hold every part the
    write-up is written from."""
    alert = _loaded(alert)
    if not isinstance(alert, dict) or not alert.get("id"):
        raise SystemExit("The security alert was not read. %s" % NOTHING)
    if asked_for and alert["id"] != asked_for:
        raise SystemExit("The message names %s and the alert that was read is %s. %s" % (asked_for, alert["id"], NOTHING))
    missing = [key for key in READ_KEYS if key not in alert]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the write-up cannot be written from it. %s"
                         % (alert["id"], ", ".join(missing), NOTHING))
    ids = [p.get("id") for p in alert["similar_past_incidents"].get("items") or []]
    if len(ids) != len(set(ids)) or not all(ids):
        raise SystemExit("The past incidents of %s cannot be told apart by their ids. %s" % (alert["id"], NOTHING))
    if (alert["urgency_worked_out"] or {}).get("mark") not in ("high", "medium", "low"):
        raise SystemExit("The read of %s gives no urgency mark of the system. %s" % (alert["id"], NOTHING))
    return alert


def prepare(alert, asked_for=""):
    """Check the read, then build what the model is given: the alert's id and, for each past incident the system gave,
    its id, its date, its kind, what was seen and what it turned out to be. It is given nothing else: no log line, no
    reading, no address of the alert and no figure. Every row is written by code from the system's fields."""
    alert = checked_read(alert, asked_for)
    return {"alert_id": alert["id"], "readings": list(READINGS),
            "past_incidents": [{"incident_id": p["id"], "date": p.get("date_written_out", ""), "kind": p.get("kind", ""),
                                "what_was_seen": p.get("what_was_seen", ""),
                                "what_it_turned_out_to_be": p.get("what_it_turned_out_to_be", "")}
                               for p in alert["similar_past_incidents"].get("items") or []]}


def parse_answer(answer):
    """The model's reply as one JSON object, or None. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "past_incidents" not in answer:
        answer = next((answer[k] for k in ("text", "result", "output", "content", "response")
                       if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("past_incidents"), list):
        return None
    return answer


def _strings(value):
    """Every text inside a value, at any depth."""
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in _strings(k) + _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return [value] if isinstance(value, str) else []


def forbidden(text):
    """Whether a text holds a word of FORBIDDEN, matched at the start of a word."""
    return bool(re.search(r"\b(?:%s)" % "|".join(re.escape(word) for word in FORBIDDEN), str(text).lower()))


def _scan_faults(entry, record):
    """The faults of one entry read as a planned scan: the quote is the record's own words, letter for letter, it speaks
    of a planned scan, and the address, the day of the month and the hours given stand in it."""
    says = _plain(entry.get("says"))
    if len(says) < 3 or len(says) > QUOTE_LIMIT:
        return ["a quote is shorter than 3 or longer than %d characters" % QUOTE_LIMIT]
    if says not in _plain(record):
        return ["a quote is not the record's own words, letter for letter"]
    faults = []
    if "planned" not in says.lower() or "scan" not in says.lower():
        faults.append("a quote read as a planned scan does not speak of a planned scan")
    address, day = entry.get("scanner_address"), entry.get("day_of_the_month")
    if not isinstance(address, str) or not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", address) \
            or not re.search(r"(?<![\d.])%s(?![\d]|\.\d)" % re.escape(address), says):
        faults.append("the scanner's address is not an address the quote gives")
    if isinstance(day, bool) or not isinstance(day, int) or not 1 <= day <= 31 or not re.search(r"\bday %d\b" % day, says):
        faults.append("the day of the month is not a day the quote gives")
    hours = [entry.get("hours_from"), entry.get("hours_to")]
    if not all(isinstance(h, str) and re.fullmatch(r"\d\d:\d\d", h) and re.search(r"\b%s\b" % h, says) for h in hours):
        faults.append("the hours are not hours the quote gives")
    elif hours[0] > hours[1]:
        faults.append("the hours end before they start")
    return faults


def check_answer(alert, answer):
    """Hold the model's answer to what was read. Every past incident the read gave is answered once, with one of the two
    readings; a planned scan is quoted from the incident's own record, letter for letter, with the scanner's address, the
    day of the month and the hours standing in the quote; nothing else is said. Any fault, also a word the write-up
    never uses of an alert anywhere in the answer, sets the whole answer aside: no past incident is then read as a
    planned scan. The faults name no word of the answer."""
    alert = checked_read(alert)
    records = {p["id"]: p.get("what_it_turned_out_to_be", "") for p in alert["similar_past_incidents"].get("items") or []}
    parsed, faults, scans = parse_answer(answer), [], {}
    if parsed is None:
        faults.append("it is not one JSON object with the list past_incidents")
    else:
        if set(parsed) - set(ANSWER_KEYS):
            faults.append("it holds a part the shape of the answer does not have")
        if parsed.get("alert_id") != alert["id"]:
            faults.append("it names another alert than the one read")
        if any(forbidden(text) for text in _strings(parsed)):
            faults.append("it holds a word the write-up never uses of an alert, or one that names a cause or somebody behind it")
        rows = [row for row in parsed["past_incidents"] if isinstance(row, dict)]
        if len(rows) != len(parsed["past_incidents"]):
            faults.append("an entry of past_incidents is not an object")
        given = [row.get("incident_id") for row in rows]
        for pid in records:
            if given.count(pid) != 1:
                faults.append("%s is %s" % (pid, "not answered" if not given.count(pid) else "answered %d times" % given.count(pid)))
        if [x for x in given if x not in records]:
            faults.append("an entry names a past incident the read did not give")
        for row in rows:
            pid = row.get("incident_id")
            if pid not in records:
                continue
            if set(row) - set(ENTRY_KEYS):
                faults.append("the entry for %s holds a part the shape of the answer does not have" % pid)
            if row.get("reading") not in READINGS:
                faults.append("the entry for %s has a reading that is not one of the two" % pid)
            elif row["reading"] == NO_SCAN:
                if _plain(row.get("says")) or any(row.get(k) not in (None, "") for k in SCAN_FIELDS):
                    faults.append("the entry for %s describes no planned scan and still gives words or facts" % pid)
            else:
                found = _scan_faults(row, records[pid])
                faults += ["the entry for %s: %s" % (pid, f) for f in found]
                if not found:
                    scans[pid] = {"says": _plain(row["says"]), "address": row["scanner_address"],
                                  "day": row["day_of_the_month"], "from": row["hours_from"], "to": row["hours_to"]}
    if faults:
        return {"alert_id": alert["id"], "accepted": False, "faults": faults, "scans": {}}
    return {"alert_id": alert["id"], "accepted": True, "faults": [], "scans": scans}


# ---------------------------------------------------------------- the rows, from the system's fields

def _sources(alert_id, sentence, reading):
    """The lines a system sentence names, each with the alert's id, or the alert's id with the reading's name."""
    found = ["%s line %s%s" % (alert_id, a, " to line %s" % b if b else "")
             for a, b in re.findall(r"\(line (\d+)(?: to line (\d+))?\)", sentence)]
    return "; ".join(found) if found else "%s %s" % (alert_id, reading)


def _line(alert, number):
    return next((x for x in alert["log_lines"].get("items") or [] if x.get("line") == number), {})


def _session_end(alert, item):
    """The line that records the end of the session a sign-in opened, where a later line records it."""
    return next((x for x in alert["log_lines"].get("items") or [] if x.get("event") == "session ended"
                 and x.get("account") == item.get("account") and x.get("source_address") == item.get("source_address")
                 and x.get("time", "") >= item.get("time", "")), None)


def _incidents(alert):
    return alert["similar_past_incidents"].get("items") or []


def _none_succeeded(p):
    return (p.get("figures_recorded") or {}).get("sign_ins_that_succeeded") == 0


def _after_failures(alert):
    """The sign-ins that succeeded from an address that failed before, as the system gives them."""
    sign_ins = alert["readings"]["sign_ins"]
    return [x for x in sign_ins.get("succeeded_items") or [] if x.get("from_an_address_that_failed_before")]


def scan_facts(alert, scan):
    """The three facts of the alert set beside a planned scan's record: the address, the day of the month and the hour.
    Each is the system's figure, and code compares them. A time exactly on an edge of the hours is inside."""
    added, aid = alert["added_by_the_operator"], alert["id"]
    sources = list(alert["readings"]["addresses"].get("source_addresses") or [])
    attempts = alert["readings"]["connection_attempts"]
    raised = added.get("raised_clock", "")
    times = ([attempts["from_clock"], attempts["to_clock"]] if attempts.get("from_clock") else []) + [raised]
    ran = ("the connection attempts ran between %s and %s and %s was raised at %s" % (attempts["from_clock"], attempts["to_clock"], aid, raised)
           if attempts.get("from_clock") else "%s was raised at %s" % (aid, raised))
    return [
        ("the address", sources == [scan["address"]],
         "the source address the system gives for %s is %s, and the record gives the scanner at %s"
         % (aid, " and ".join(sources) if sources else "none", scan["address"])),
        ("the day", added.get("raised_on_day_of_the_month") == scan["day"],
         "%s was raised on day %s of the month, and the record says day %s of each month"
         % (aid, added.get("raised_on_day_of_the_month"), scan["day"])),
        ("the hour", all(scan["from"] <= t <= scan["to"] for t in times),
         "%s, and the record's hours are %s to %s" % (ran, scan["from"], scan["to"])),
    ]


def matches_scan(alert, judged, p):
    scan = judged["scans"].get(p["id"])
    return bool(scan) and all(fit for _, fit, _ in scan_facts(alert, scan))


def _incident_row(alert, judged, p):
    aid, compared = alert["id"], p.get("compared_by_the_operator") or {}
    parts = ["%s of %s: %s" % (p["id"], p.get("date_written_out", ""), _sentence(p.get("what_was_seen", ""))),
             "What it turned out to be, as that incident's outcome: %s" % _sentence(p.get("what_it_turned_out_to_be", "")),
             _sentence(compared.get("sentence", ""))]
    if compared.get("same_source_address") == "in one log yes, in another no":
        logs = [b for b in alert["readings"]["addresses"].get("by_log") or [] if b.get("source_addresses")]
        yes = [b for b in logs if p.get("source_address") in b["source_addresses"]]
        no = [b for b in logs if p.get("source_address") not in b["source_addresses"]]
        parts.append("%s fits one of the two accounts only: it fits %s and not %s, and it does not settle which address is right." % (
            p["id"], ", ".join("%s line %s (%s)" % (aid, b["first_line_of_each"][p["source_address"]], b["log"]) for b in yes),
            ", ".join("%s line %s (%s)" % (aid, b["first_line_of_each"][b["source_addresses"][0]], b["log"]) for b in no)))
    mark = "like a past incident"
    scan = judged["scans"].get(p["id"])
    if scan:
        facts = scan_facts(alert, scan)
        if all(fit for _, fit, _ in facts):
            mark = "matches a planned scan"
            parts.append("The three facts beside the record: %s." % "; ".join("%s, which fits" % words for _, _, words in facts))
            parts.append("The system gives the three facts and does not say that the alert is the scan: the mark is a reading "
                         "of the record. " + CONFIRMS)
        else:
            parts.append("The record describes a planned scan. Of the three facts beside it: %s." % "; ".join(
                "%s, %s: %s" % (name, "fits" if fit else "does not fit", words) for name, fit, words in facts))
    elif not judged["accepted"]:
        parts.append("Whether its record describes a planned scan was not read.")
    return {"finding": "Past incident like it", "record_shows": " ".join(_plain(x) for x in parts), "source": p["id"], "mark": mark}


def findings(alert, judged):
    """Every row of the table, in the order of the instructions' steps."""
    alert = _loaded(alert)
    aid, reads = alert["id"], alert["readings"]
    rows = []
    sign_ins, said = reads["sign_ins"], _sentences(reads["sign_ins"].get("sentence", ""))
    for item in _after_failures(alert):
        words = next((s for s in said if s.startswith("A sign-in from %s succeeded at %s" % (item["source_address"], item["clock"]))), "")
        end = _session_end(alert, item)
        parts = [words, "The line names the account %s." % item.get("account")]
        if end:
            parts.append("The session ended at %s (line %s)." % (end["clock"], end["line"]))
        parts += ["%s differs in this from %s, which records that no sign-in succeeded." % (aid, p["id"])
                  for p in _incidents(alert) if _none_succeeded(p)]
        rows.append({"finding": "Sign-in that succeeded after failed sign-ins", "record_shows": " ".join(parts),
                     "source": "; ".join(["%s line %s" % (aid, item["line"])] + (["%s line %s" % (aid, end["line"])] if end else [])),
                     "mark": "worth a look"})
    if isinstance(sign_ins.get("failed"), int) and sign_ins["failed"] > 0:
        rows.append({"finding": "Failed sign-ins", "record_shows": sign_ins["sentence"],
                     "source": _sources(aid, sign_ins["sentence"], "sign-ins"), "mark": "recorded"})
    elif isinstance(sign_ins.get("succeeded"), int) and sign_ins["succeeded"] > 0:
        rows.append({"finding": "Sign-in that succeeded", "record_shows": sign_ins["sentence"],
                     "source": _sources(aid, sign_ins["sentence"], "sign-ins"), "mark": "recorded"})
    attempts, volume = reads["connection_attempts"], reads["volume_out"]
    if isinstance(attempts.get("different_destination_addresses"), int) and attempts["different_destination_addresses"] > 0:
        rows.append({"finding": "Connection attempts to many addresses", "record_shows": attempts["sentence"],
                     "source": _sources(aid, attempts["sentence"], "connection attempts"), "mark": "recorded"})
    if isinstance(volume.get("gigabytes_out"), (int, float)) and not isinstance(volume.get("gigabytes_out"), bool) and volume["gigabytes_out"] > 0:
        rows.append({"finding": "Volume out against the usual figure", "record_shows": volume["sentence"],
                     "source": _sources(aid, volume["sentence"], "volume out"), "mark": "recorded"})
    addresses = reads["addresses"]
    agree = addresses.get("logs_give_the_same_source_address")
    own = " ".join(s for s in _sentences(addresses.get("sentence", "")) if not s.startswith("Destination addresses named"))
    if agree in ("yes", "only one log gives a source address"):
        rows.append({"finding": "Source address", "record_shows": own, "source": _sources(aid, own, "source addresses"), "mark": "recorded"})
    elif agree == "no":
        accounts, sources = [], []
        for b in [b for b in addresses.get("by_log") or [] if b.get("source_addresses")]:
            for address in b["source_addresses"]:
                n = b["first_line_of_each"][address]
                accounts.append("%s line %s, %s, %s, %s" % (aid, n, b["log"], _line(alert, n).get("clock", ""), address))
                sources.append("%s line %s" % (aid, n))
        rows.append({"finding": "Two source addresses in two logs",
                     "record_shows": "; ".join(accounts) + ". The logs give different source addresses. The system does not say which is right.",
                     "source": "; ".join(sources), "mark": "disagree"})
    for item in alert["log_coverage"].get("items") or []:
        for gap in item.get("gaps") or []:
            rows.append({"finding": "Gap in a log",
                         "record_shows": "%s %s" % (_sentence(gap.get("sentence", "")), _sentence(item.get("sentence", ""))),
                         "source": "%s log coverage" % aid, "mark": "missing"})
    rows += [_incident_row(alert, judged, p) for p in _incidents(alert)]
    for row in rows:
        row["record_shows"], row["source"] = _plain(row["record_shows"]), _plain(row["source"])
    return rows


def proposal(alert, rows):
    """The next step for the security team, the first of five that fits, each filled from the system's fields. It names
    a step and how soon to read, and never what the alert is."""
    alert = _loaded(alert)
    if any(row["mark"] == "disagree" for row in rows):
        given = []
        for b in alert["readings"]["addresses"].get("by_log") or []:
            given += [x for x in b.get("source_addresses") or [] if x not in given]
        return SETTLE_ADDRESS % " and ".join(given)
    gaps = [(item, gap) for item in alert["log_coverage"].get("items") or [] for gap in item.get("gaps") or []]
    if any(row["mark"] == "missing" for row in rows) and gaps:
        item, gap = gaps[0]
        return SETTLE_GAP % (gap["minutes"], item["log"], gap["from_clock"], gap["to_clock"])
    after = _after_failures(alert)
    if after:
        return READ_SIGN_IN % (after[0]["clock"], alert["id"], after[0]["line"])
    scans = [row["source"] for row in rows if row["mark"] == "matches a planned scan"]
    if scans:
        return CONFIRM_SCAN % scans[0]
    return READ_BY_URGENCY[alert["urgency_worked_out"]["mark"]]


def urgency_words(alert):
    """The system's urgency mark and its sentence, word for word."""
    urgency = alert["urgency_worked_out"]
    return "Urgency, by the system's rule: %s. %s" % (urgency["mark"], _sentence(urgency.get("sentence", "")))


def _depends(alert):
    resource = alert.get("resource")
    if not resource:
        return "The inventory does not hold %s, so what rests on it cannot be told." % alert["alarmedObject"]["id"]
    return _sentence((resource.get("depends_on_it_worked_out") or {}).get("sentence", ""))


def write_up(alert, judged):
    """The four parts, in order, each written from the system's fields and the checked answer."""
    alert = _loaded(alert)
    aid, added, reads = alert["id"], alert["added_by_the_operator"], alert["readings"]
    rows = findings(alert, judged)
    first = [_sentence(added.get("sentence", "")),
             "It is %s." % ACK_WORDS.get(alert.get("ackState"), _plain(alert.get("ackState"))),
             'The security monitor\'s own line of detail: "%s"' % _plain(alert.get("alarmDetails")),
             _depends(alert), urgency_words(alert), KIND_SAYS]
    shown = [_sentence(alert["window"].get("sentence", ""))]
    shown += [row["record_shows"] for row in rows if row["finding"] in (
        "Failed sign-ins", "Sign-in that succeeded", "Connection attempts to many addresses", "Volume out against the usual figure")]
    for key in ("connection_attempts", "volume_out"):
        if reads[key].get("different_destination_addresses", reads[key].get("gigabytes_out")) in (0, 0.0):
            shown.append(_sentence(reads[key].get("sentence", "")))
    shown += [_sentence(reads["addresses"].get("sentence", "")), _sentence(alert["log_coverage"].get("sentence", ""))]
    past = []
    for p in _incidents(alert):
        past.append(next(row["record_shows"] for row in rows if row["finding"] == "Past incident like it" and row["source"] == p["id"]))
        for item in _after_failures(alert):
            if _none_succeeded(p):
                past.append("Where %s differs from %s: a sign-in succeeded (line %s), and %s records that no sign-in succeeded."
                            % (aid, p["id"], item["line"], p["id"]))
    if not past:
        past = [_sentence(alert["similar_past_incidents"].get("sentence", ""))]
    hidden = []
    for item in alert["log_coverage"].get("items") or []:
        hidden += ["%s What happened in those minutes cannot be told." % _sentence(gap.get("sentence", "")) for gap in item.get("gaps") or []]
    for key in ("sign_ins", "connection_attempts", "volume_out"):
        value = reads[key].get("failed" if key == "sign_ins" else "different_destination_addresses" if key == "connection_attempts" else "gigabytes_out")
        if value == CANNOT:
            hidden.append(_sentence(reads[key].get("sentence", "")))
    for item in reads["sign_ins"].get("succeeded_items") or []:
        end = _session_end(alert, item)
        hidden.append("The device's own sign-in log records the sign-in at %s (line %s)%s, and nothing between: what was done "
                      "in the session cannot be told." % (item["clock"], item["line"], " and the end of the session at %s (line %s)"
                                                         % (end["clock"], end["line"]) if end else ""))
    if any(row["mark"] == "disagree" for row in rows):
        hidden.append("The records do not say which of the two source addresses is right.")
    if any(row["mark"] == "matches a planned scan" for row in rows):
        hidden.append("The records do not say whether the scan ran: the security team confirms it.")
    if not judged["accepted"] and _incidents(alert):
        hidden.append(NOT_READ)
    hidden.append(NOT_SAY)
    return [" ".join(_plain(x) for x in part if _plain(x)) for part in (first, shown, past, hidden)]


def summary_lines(alert, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    alert = _loaded(alert)
    aid, added = alert["id"], alert["added_by_the_operator"]
    rows = findings(alert, judged)
    name = ("%s, %s" % (added["alarmed_object_name"], added["alarmed_object_role"]) if added.get("alarmed_object_name")
            else "which the inventory does not hold")
    lines = ["%s, %s, raised on %s on %s (%s), severity %s. Urgency, by the system's rule: %s." % (
        aid, alert["kind"], added.get("raised_written_out", ""), alert["alarmedObject"]["id"], name, alert["perceivedSeverity"],
        alert["urgency_worked_out"]["mark"])]
    shows = [row["record_shows"].split(" The line names")[0] for row in rows if row["mark"] == "worth a look"]
    reading = [row for row in rows if row["mark"] == "recorded" and row["finding"] != "Source address"]
    if reading:
        said = " ".join(x for x in _sentences(reading[0]["record_shows"]) if x not in " ".join(shows))
        shows.append("%s (%s)" % (said, reading[0]["source"]))
    shows += ["Two source addresses in two logs: %s" % row["record_shows"].split(". The logs give")[0] + "." for row in rows if row["mark"] == "disagree"]
    shows += [_sentences(row["record_shows"])[0] for row in rows if row["mark"] == "missing"]
    lines.append(" ".join(shows) if shows else "The window holds no reading with a figure.")
    past = []
    for p in _incidents(alert):
        if matches_scan(alert, judged, p):
            past.append("%s: the address, the day of the month and the hour fit its record of a planned scan, a match that "
                        "the security team confirms." % p["id"])
        else:
            past.append("%s is like it; what it turned out to be, as that incident's outcome: %s" % (p["id"], _sentence(p.get("what_it_turned_out_to_be", ""))))
    lines.append(" ".join(past) if past else _sentence(alert["similar_past_incidents"].get("sentence", "")))
    settle = [row["finding"] for row in rows if row["mark"] in ("missing", "disagree")]
    lines.append("%s%s%s" % (" To settle first: %s." % "; ".join(s[:1].lower() + s[1:] for s in settle) if settle else "",
                             " " if settle else "", DECIDES)
                 + (" No past incident was read as a planned scan: the answer of the step that reads the records was not accepted."
                    if not judged["accepted"] and _incidents(alert) else ""))
    lines = [_plain(line) for line in lines]
    return lines


def save_body(alert, judged):
    """The arguments of save_security_writeup as one object: the alert's id, which the tool puts in the path, then the
    body's fields at the top level, as the tool imported from the operator's OpenAPI file takes them. The faults of an
    answer that was set aside ride along under not_accepted, which the save is not given."""
    alert = _loaded(alert)
    rows = findings(alert, judged)
    return {"alert_id": alert["id"], "findings": rows, **dict(zip(PART_FIELDS, write_up(alert, judged))),
            "proposal": proposal(alert, rows), "drafted_by": AUTHOR, "not_accepted": list(judged["faults"])}


def render_reply(alert, judged, saved):
    """The reply in the shape the instructions set. Every row and every part is written here, from the system's fields
    and the checked answer, and only once the system says it saved the same draft."""
    alert, saved = _loaded(alert), _loaded(saved)
    body = save_body(alert, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assurance system did not say that the draft write-up of %s was saved. No reply was written." % judged["alert_id"])
    parts = [{"part": n + 1, "heading": heading, "text": body[field]} for n, (heading, field) in enumerate(zip(PARTS, PART_FIELDS))]
    if alert.get("id") != judged["alert_id"] or draft.get("findings") != body["findings"] or draft.get("write_up") != parts \
            or draft.get("proposal") != body["proposal"] or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft of %s, version %s, does not hold the write-up that was checked. No reply was written. "
                         "Read the write-ups saved on the alert before relying on any of them." % (judged["alert_id"], draft["version"]))
    out = ["Summary"] + summary_lines(alert, judged) + [
        "Saved: the draft write-up was saved as version %s." % draft["version"], "", HEADING, "",
        "| # | Finding | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["finding"], r["record_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["findings"], start=1)]
    out += ["", "Write-up"]
    for heading, field in zip(PARTS, PART_FIELDS):
        out += [heading, body[field]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py alert.json answer.json      prints the body of the save
    # python step.py "a message that names SEC-1901"   prints the alert id
    if len(sys.argv) == 3:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
    else:
        print(find_alert_id(" ".join(sys.argv[1:])))
