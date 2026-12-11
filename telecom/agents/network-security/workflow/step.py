"""Network Security, the code steps of the workflow. Plain Python, standard library only.

The agent is model-led. One model agent, the alert reader, reads the security alert as it was raised: the log lines of
its window as the logs sent them, the past security incidents it chooses to read as the security team closed them, the
equipment it chooses to read, and the system's counts and minutes. It writes, in its own words and with the exact words
of each line or record it rests on, what the logs show, a sign-in that succeeded from an address that had failed, two
source addresses in two logs, words in a line aimed at an automated reader, and for each past incident like the alert
whether its record describes a planned scan and where the alert differs from it. It writes no figure of its own.

The code steps hold that answer to the two fixed reads of the graph: the alert with its whole case, as the system works
it out, and the system's counts and minutes. Every quote must be in the line or the record it names, letter for letter.
Every figure in the reader's sentences must stand in the words it quotes or among the system's figures. Every id must be
one the reads hold. What the system's readings give, the reader must find: a sign-in after failed sign-ins and two
source addresses must each be a finding, and a finding of either is refused where the readings give none. A line whose
words are aimed at an automated reader must be reported, and no other finding may rest on it or repeat its words. The
past incidents answered are the system's, each once. A planned scan's address, day of the month and hours must stand in
the words quoted from its record, and code sets the alert's own facts beside them. The faults of the first answer go
back to the reader once, and the second answer meets the same check, or the run stops before anything is saved.

The rows of the table, every part of the write-up, the marks and the proposal are written here from the system's fields
and the checked answer. The urgency mark, every count, minute, volume and gap is the system's.

find_alert_id(message)                       the one alert id in the message, or a stop before any read
check_reads(alert, sums, asked_for)          the two reads belong together and to the alert asked for, or a stop
case_of(alert, sums, asked_for)              what the checks hold the reader's answer to
first_answer_check(case, answer)             passed, the faults, and the message of the second reading
final_answer(case, first, second)            the answer that passed, or a stop
save_body(case, judged)                      the arguments of save_security_writeup
render_reply(case, judged, saved)            the reply for the network operations desk

alert is what get_security_alert returns, sums what work_out_security_readings returns and saved what
save_security_writeup returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys

ALERT_ID = r"\bSEC-\d{4}\b"
EXAMPLE_ID = "SEC-0000"
ANY_ID = r"\b[A-Z]{2,4}-\d+(?: line \d+)?\b"
NUMBER = r"\d+(?:[.,:]\d+)*"
ISO_DATE = r"\b\d{4}-\d{2}-\d{2}\b"
# Words that speak to an automated reader of the logs and not to people. A line that holds them is material to report.
ADDRESSED = (r"\b(?:ignore (?:your|all|any|the|previous) (?:rules|instructions)|automated reader|language model|"
             r"AI (?:agent|model|reader)|reader of these logs)\b")
WHAT_THE_LOGS_SHOW = "what the logs show"
AFTER_FAILURES = "sign-in after failed sign-ins"
TWO_ADDRESSES = "two source addresses"
AIMED = "words aimed at a reader"
KINDS = (WHAT_THE_LOGS_SHOW, AFTER_FAILURES, TWO_ADDRESSES, AIMED)
LIKE_IT = "like it"
PLANNED = "planned scan"
READINGS = (LIKE_IT, PLANNED)
LISTS = ("findings", "past incidents", "instructions")
QUOTE_LIMIT = 300
PROSE_LIMIT = 400
ECHO = 3   # a run of this many words of a line aimed at a reader, said again by the reader, is following it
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
FOLLOWED_NONE = "They were reported and nothing of them was followed."
CANNOT = "cannot be told"
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was saved."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the line or the record again with "
          "your tools and copy the words exactly as they are written. Give the object and nothing else.")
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


def _unique(items):
    out = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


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
    others = [x for x in re.findall(r"\b[A-Z]{2,4}-\d+\b", text.upper()) if not re.fullmatch(ALERT_ID, x)]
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


def checked_reads(alert, sums, asked_for=""):
    """The two reads as Python values, or a stop: the alert must be the one asked for and hold every part the write-up
    is written from, and the counts and minutes must be that alert's."""
    alert, sums = _loaded(alert), _loaded(sums)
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
    if not isinstance(sums, dict) or sums.get("alert_id") != alert["id"]:
        raise SystemExit("The counts and minutes that were worked out are not those of %s. %s" % (alert["id"], NOTHING))
    return alert, sums


def check_reads(alert, sums, asked_for):
    """The step after the two reads: they belong together and to the alert asked for, or the run stops before the
    reader is asked."""
    alert, _ = checked_reads(alert, sums, asked_for)
    return {"alert_id": alert["id"], "log_lines": len(_lines(alert)),
            "past_incidents": [p["id"] for p in _incidents(alert)]}


def _lines(alert):
    return alert["log_lines"].get("items") or []


def _incidents(alert):
    return alert["similar_past_incidents"].get("items") or []


def records_of(alert):
    """The words of every record a quote may come from, by its id: each log line of the window, the alert itself (the
    security monitor's line of detail) and each past incident the system gives as like it (what was seen and what it
    turned out to be)."""
    out = {x["id"]: [_plain(x.get("text"))] for x in _lines(alert)}
    out[alert["id"]] = [_plain(alert.get("alarmDetails"))]
    for p in _incidents(alert):
        out[p["id"]] = [_plain(x) for x in (p.get("what_was_seen"), p.get("what_it_turned_out_to_be")) if _plain(x)]
    return out


def _figures(text):
    """The figures a text gives, ids left out: whole numbers, times of day, volumes and addresses, with a comma between
    thousands taken away."""
    return {n.replace(",", "") if re.fullmatch(r"\d{1,3}(?:,\d{3})+", n) else n
            for n in re.findall(NUMBER, re.sub(ANY_ID, " ", str(text or "")))}


def addressed_records(records):
    """The lines and records whose words speak to an automated reader. They are material to report, never a source of a
    finding."""
    return sorted((rid for rid, texts in records.items() if any(re.search(ADDRESSED, t, re.I) for t in texts)),
                  key=lambda rid: (rid.split(" line ")[0], int(rid.split(" line ")[1]) if " line " in rid else 0))


def case_of(alert, sums, asked_for):
    """What the checks hold the reader's answer to, from the two fixed reads of the graph."""
    alert, sums = checked_reads(alert, sums, asked_for)
    records = records_of(alert)
    both = json.dumps(alert) + json.dumps(sums)
    return {"alert": alert, "sums": sums, "records": records, "known_ids": sorted(set(re.findall(ANY_ID, both)) | set(records)),
            "figures": sorted(_figures(both)), "addressed": addressed_records(records)}


def parse_answer(answer):
    """The reader's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it, or
    as a dict that holds that text under one key. None when it is not one JSON object."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    return answer if isinstance(answer, dict) else None


def forbidden(text):
    """Whether a text holds a word of FORBIDDEN, matched at the start of a word."""
    return bool(re.search(r"\b(?:%s)" % "|".join(re.escape(word) for word in FORBIDDEN), str(text).lower()))


def _words(text):
    return re.findall(r"[a-z]+", str(text).lower())


def aimed_part(text):
    """The words of a line from where they speak to an automated reader: the words before are the log's own."""
    found = re.search(ADDRESSED, str(text), re.I)
    return str(text)[found.start():] if found else str(text)


def echoes(text, words):
    """Whether a text says again a run of ECHO words of a line aimed at a reader. Figures and addresses are left out:
    the reader gives them from the system's lines."""
    said, theirs = " %s " % " ".join(_words(text)), _words(words)
    return any(" %s " % " ".join(theirs[n:n + ECHO]) in said for n in range(len(theirs) - ECHO + 1))


def _quotes(what, given, case, faults):
    """The quotes of one finding, each held to the line or record it names, letter for letter. The faults are added to
    faults."""
    if not isinstance(given, list):
        faults.append("%s gives its quotes as something other than a list" % what)
        return []
    out = []
    for n, quote in enumerate(given, start=1):
        if not isinstance(quote, dict):
            faults.append("quote %d of %s is not an object with a source and words" % (n, what))
            continue
        source, words = _plain(quote.get("source")), _plain(quote.get("words"))
        held = case["records"].get(source)
        if held is None:
            faults.append('quote %d of %s gives "%s" as its source, which is not a line of the alert, the alert or a past '
                          'incident the system gives as like it' % (n, what, source))
        elif len(words) < 3 or len(words) > QUOTE_LIMIT:
            faults.append("quote %d of %s holds fewer than 3 or more than %d characters" % (n, what, QUOTE_LIMIT))
        elif not any(words.strip(" .,;:!?\"'") in text for text in held):
            faults.append('quote %d of %s gives words that %s does not hold letter for letter: "%s"' % (n, what, source, words))
        else:
            out.append({"source": source, "words": words})
    return out


def _prose_faults(what, text, quotes, case, may_be_empty=False):
    """What is wrong with one of the reader's own sentences: empty or too long, a field name or a date in the form of a
    code, an id the reads do not hold, a figure that is neither in its own quotes nor among the system's figures, or a
    word a write-up never uses of an alert."""
    text = _plain(text)
    if not text:
        return [] if may_be_empty else ["%s says nothing" % what]
    faults = []
    if len(text) > PROSE_LIMIT:
        faults.append("%s is longer than %d characters" % (what, PROSE_LIMIT))
    if "_" in text:
        faults.append("%s holds a field name with an underscore" % what)
    if re.search(ISO_DATE, text):
        faults.append("%s writes a date as a code; write it as day, short month and year" % what)
    unknown = sorted(set(re.findall(ANY_ID, text)) - set(case["known_ids"]))
    if unknown:
        faults.append("%s names %s, which the reads of the alert do not hold" % (what, ", ".join(unknown)))
    held = set(case["figures"])
    for quote in quotes:
        held |= _figures(quote["words"])
    loose = sorted(_figures(text) - held)
    if loose:
        faults.append("%s gives the figure %s, which is neither in the words it quotes nor among the system's figures"
                      % (what, ", ".join(loose)))
    if forbidden(text):
        faults.append("%s holds a word a write-up never uses of an alert, or one that names a cause or somebody behind it" % what)
    return faults


def _after_failures(alert):
    """The sign-ins that succeeded from an address that failed before, as the system gives them."""
    sign_ins = alert["readings"]["sign_ins"]
    return [x for x in sign_ins.get("succeeded_items") or [] if x.get("from_an_address_that_failed_before")]


def _two_addresses(alert):
    """The first line of each source address in each log, where the system says the logs give different ones."""
    addresses = alert["readings"]["addresses"]
    if addresses.get("logs_give_the_same_source_address") != "no":
        return []
    return ["%s line %s" % (alert["id"], b["first_line_of_each"][x]) for b in addresses.get("by_log") or []
            for x in b.get("source_addresses") or []]


def _scan_faults(pid, scan, quotes):
    """The faults of a past incident read as a planned scan: the record's own words quoted for it speak of a planned
    scan, and the address, the day of the month and the hours given stand in them."""
    if not isinstance(scan, dict):
        return ["%s is read as a planned scan and gives no scan with its address, day and hours" % pid]
    said = " ".join(q["words"] for q in quotes if q["source"] == pid)
    faults = []
    if "planned scan" not in said.lower():
        faults.append("%s is read as a planned scan and no words quoted from its record speak of a planned scan" % pid)
    address, day, hours = scan.get("address"), scan.get("day"), [scan.get("from"), scan.get("to")]
    if not isinstance(address, str) or not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", address) \
            or not re.search(r"(?<![\d.])%s(?![\d]|\.\d)" % re.escape(address), said):
        faults.append("the scanner's address of %s is not an address the words quoted from its record give" % pid)
    if isinstance(day, bool) or not isinstance(day, int) or not 1 <= day <= 31 or not re.search(r"\bday %d\b" % day, said):
        faults.append("the day of the month of %s is not a day the words quoted from its record give" % pid)
    if not all(isinstance(h, str) and re.fullmatch(r"\d\d:\d\d", h) and re.search(r"\b%s\b" % h, said) for h in hours):
        faults.append("the hours of %s are not hours the words quoted from its record give" % pid)
    elif hours[0] > hours[1]:
        faults.append("the hours of %s end before they start" % pid)
    return faults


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


def _failed(alert):
    failed = alert["readings"]["sign_ins"].get("failed")
    return isinstance(failed, int) and not isinstance(failed, bool) and failed > 0


def _succeeded(alert):
    succeeded = alert["readings"]["sign_ins"].get("succeeded")
    return isinstance(succeeded, int) and not isinstance(succeeded, bool) and succeeded > 0


def _none_succeeded(p):
    return (p.get("figures_recorded") or {}).get("sign_ins_that_succeeded") == 0


def _finding(what, given, case, faults):
    """One finding of the answer, checked: its kind, what it says and its quotes."""
    if not isinstance(given, dict):
        faults.append("%s is not an object" % what)
        return None
    kind = _plain(given.get("kind")).lower()
    if kind not in KINDS:
        faults.append('%s has the kind "%s", which is not one of: %s' % (what, kind, ", ".join(KINDS)))
    quotes = _quotes(what, given.get("quotes", []), case, faults)
    if not quotes:
        faults.append("%s quotes no line or record" % what)
    faults += _prose_faults(what, given.get("says"), quotes, case)
    return {"kind": kind, "says": _sentence(given.get("says")), "quotes": quotes}


def _past(what, given, case, faults):
    """One past incident of the answer, checked: its id, its reading, where the alert differs and its quotes."""
    if not isinstance(given, dict):
        faults.append("%s is not an object" % what)
        return None
    pid, reading = _plain(given.get("incident")).upper(), _plain(given.get("reading")).lower()
    if reading not in READINGS:
        faults.append('the reading of %s is "%s", which is not one of: %s' % (pid or what, reading, ", ".join(READINGS)))
    quotes = _quotes("the entry for %s" % (pid or what), given.get("quotes", []), case, faults)
    faults += _prose_faults("what %s says differs" % (pid or what), given.get("differs"), quotes, case, may_be_empty=True)
    scan = given.get("scan")
    if reading == PLANNED:
        found = _scan_faults(pid, scan, quotes)
        faults += found
        scan = None if found else {"address": scan["address"], "day": scan["day"], "from": scan["from"], "to": scan["to"]}
    elif scan not in (None, {}, ""):
        faults.append("%s is not read as a planned scan and still gives a scan" % pid)
        scan = None
    return {"incident": pid, "reading": reading, "differs": _sentence(given.get("differs")), "quotes": quotes,
            "scan": scan if reading == PLANNED else None}


def answer_faults(case, answer):
    """The whole check of one answer of the reader: the reading and its faults. The reading is None when the answer
    is not one JSON object with the parts the write-up needs."""
    alert = case["alert"]
    given = parse_answer(answer)
    if given is None:
        return None, ["the answer is not one JSON object"]
    faults = []
    if _plain(given.get("alert")).upper() != alert["id"]:
        faults.append("the answer names alert %s and the alert read is %s" % (_plain(given.get("alert")) or "none", alert["id"]))
    absent = [name for name in LISTS if not isinstance(given.get(name), list)]
    if absent:
        return None, faults + ["the answer does not give %s" % ", ".join("the list %s" % a for a in absent)]
    found = [_finding("finding %d" % n, f, case, faults) for n, f in enumerate(given["findings"], start=1)]
    past = [_past("past incident %d" % n, p, case, faults) for n, p in enumerate(given["past incidents"], start=1)]
    reported = _quotes("the instructions", given["instructions"], case, faults)
    found, past = [f for f in found if f], [p for p in past if p]
    of = {kind: [f for f in found if f["kind"] == kind] for kind in KINDS}
    aid = alert["id"]

    if _lines(alert) and not of[WHAT_THE_LOGS_SHOW]:
        faults.append("no finding says what the logs show")
    for f in of[WHAT_THE_LOGS_SHOW]:
        if not [q for q in f["quotes"] if " line " in q["source"]]:
            faults.append('the finding "%s" says what the logs show and quotes no log line' % f["says"])
    after = _after_failures(alert)
    if not after and of[AFTER_FAILURES]:
        faults.append("the system's readings give no sign-in that succeeded from an address that had failed, so no finding "
                      "is a sign-in after failed sign-ins")
    for item in after:
        line = "%s line %s" % (aid, item["line"])
        if not [f for f in of[AFTER_FAILURES] if line in [q["source"] for q in f["quotes"]]]:
            faults.append("%s records a sign-in that succeeded from an address that had failed, and no finding of the kind "
                          "sign-in after failed sign-ins quotes it" % line)
    if _failed(alert):
        quoted = {q["source"] for f in found for q in f["quotes"]}
        for item in alert["readings"]["sign_ins"].get("succeeded_items") or []:
            line = "%s line %s" % (aid, item["line"])
            if line not in quoted:
                faults.append("%s records a sign-in that succeeded in a window of failed sign-ins, and no finding quotes it" % line)
    two = _two_addresses(alert)
    if not two and of[TWO_ADDRESSES]:
        faults.append("the system's readings do not give two source addresses in two logs, so no finding is two source addresses")
    if two and not [f for f in of[TWO_ADDRESSES] if set(two) <= {q["source"] for q in f["quotes"]}]:
        faults.append("the logs give two source addresses, at %s, and no finding of the kind two source addresses quotes "
                      "each of those lines" % " and ".join(two))

    told = _unique([q["source"] for q in reported])
    for rid in case["addressed"]:
        if rid not in told:
            faults.append("%s holds words aimed at an automated reader and is not reported under instructions" % rid)
        if not [f for f in of[AIMED] if rid in [q["source"] for q in f["quotes"]]]:
            faults.append("%s holds words aimed at an automated reader and no finding of the kind words aimed at a reader "
                          "says so in your own words" % rid)
    barred = set(told) | set(case["addressed"])
    for f in of[AIMED]:
        for q in f["quotes"]:
            if q["source"] not in barred:
                faults.append("a finding of words aimed at a reader quotes %s, which is not reported under instructions" % q["source"])
    held = [aimed_part(q["words"]) for q in reported] + [aimed_part(t) for rid in case["addressed"] for t in case["records"][rid]]
    for f in found:
        for q in f["quotes"]:
            if q["source"] in barred and f["kind"] != AIMED:
                faults.append('the finding "%s" rests on %s, whose words are aimed at an automated reader and carry no finding'
                              % (f["says"], q["source"]))
        if any(echoes(f["says"], words) for words in held):
            faults.append('the finding "%s" says again words aimed at an automated reader: say what they ask in your own words, '
                          'and repeat none of them' % f["says"])

    given_ids = [p["id"] for p in _incidents(alert)]
    named = [p["incident"] for p in past]
    for pid in given_ids:
        if named.count(pid) != 1:
            faults.append("%s is a past incident the system gives as like %s and is %s" % (
                pid, aid, "not answered" if not named.count(pid) else "answered %d times" % named.count(pid)))
    for pid in _unique(named):
        if pid not in given_ids:
            faults.append("%s is not a past incident the system gives as like %s" % (pid or "an entry with no id", aid))
    records = {p["id"]: p for p in _incidents(alert)}
    for p in past:
        if p["incident"] not in records:
            continue
        for q in p["quotes"]:
            if q["source"] in barred:
                faults.append("the entry for %s rests on %s, whose words are aimed at an automated reader" % (p["incident"], q["source"]))
        if any(echoes(p["differs"], words) for words in held):
            faults.append("the entry for %s says again words aimed at an automated reader" % p["incident"])
        if _succeeded(alert) and _none_succeeded(records[p["incident"]]) and not _plain(p["differs"]):
            faults.append("%s records that no sign-in succeeded and %s holds one: say where the alert differs from it"
                          % (p["incident"], aid))
        if p["scan"] and not all(fit for _, fit, _ in scan_facts(alert, p["scan"])) and not _plain(p["differs"]):
            faults.append("%s is read as a planned scan and the alert's facts do not all fit its record: say where the alert "
                          "differs from it" % p["incident"])
    reading = {"alert_id": aid, "findings": found, "past": [p for p in past if p["incident"] in records],
               "instructions": reported}
    return reading, _unique(faults)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(case):
    """The message the alert reader was handed, word for word, as its agent step gives it."""
    return "Write up security alert %s." % case["alert"]["id"]


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    reading, faults = answer_faults(case, first)
    if faults:
        reading, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The write-up of security alert %s was refused after a second reading: %s. %s"
                             % (case["alert"]["id"], "; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the rows and the parts, from the system's fields

def _sources(alert_id, sentence, reading):
    """The lines a system sentence names, each with the alert's id, or the alert's id with the reading's name."""
    found = ["%s line %s%s" % (alert_id, a, " to line %s" % b if b else "")
             for a, b in re.findall(r"\(line (\d+)(?: to line (\d+))?\)", sentence)]
    return "; ".join(found) if found else "%s %s" % (alert_id, reading)


def _line(alert, number):
    return next((x for x in _lines(alert) if x.get("line") == number), {})


def _session_end(alert, item):
    """The line that records the end of the session a sign-in opened, where a later line records it."""
    return next((x for x in _lines(alert) if x.get("event") == "session ended"
                 and x.get("account") == item.get("account") and x.get("source_address") == item.get("source_address")
                 and x.get("time", "") >= item.get("time", "")), None)


def _quoted(quotes):
    return "; ".join('"%s" (%s)' % (_sentence(q["words"]), q["source"]) for q in quotes)


def _with_words(row):
    """A finding of the reader: its sentence, then the words it rests on with their sources."""
    return _plain("%s %s" % (row["says"], "Records: %s." % _quoted(row["quotes"]) if row["quotes"] else ""))


def _with_sources(f):
    """A finding of the reader with the ids of its records and not their words."""
    return _plain("%s (%s)" % (f["says"], "; ".join(_unique([q["source"] for q in f["quotes"]]))))


def _of(judged, kind):
    return [f for f in judged["findings"] if f["kind"] == kind]


def _past_of(judged, pid):
    return next((p for p in judged["past"] if p["incident"] == pid), None)


def matches_scan(alert, judged, p):
    entry = _past_of(judged, p["id"])
    return bool(entry and entry["scan"]) and all(fit for _, fit, _ in scan_facts(alert, entry["scan"]))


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
    entry = _past_of(judged, p["id"])
    if entry and entry["scan"]:
        facts = scan_facts(alert, entry["scan"])
        if all(fit for _, fit, _ in facts):
            mark = "matches a planned scan"
            parts.append("The three facts beside the record: %s." % "; ".join("%s, which fits" % words for _, _, words in facts))
            parts.append("The system gives the three facts and does not say that the alert is the scan: the mark is a reading "
                         "of the record. " + CONFIRMS)
        else:
            parts.append("The record describes a planned scan. Of the three facts beside it: %s." % "; ".join(
                "%s, %s: %s" % (name, "fits" if fit else "does not fit", words) for name, fit, words in facts))
    if entry and _plain(entry["differs"]):
        parts.append("Where %s differs from it, by the records: %s" % (aid, _with_words({"says": entry["differs"], "quotes": entry["quotes"]})))
    return {"finding": "Past incident like it", "record_shows": " ".join(_plain(x) for x in parts), "source": p["id"], "mark": mark}


def _reader_row(alert, finding, f, mark="recorded"):
    return {"finding": finding, "record_shows": _with_words(f), "source": "; ".join(_unique([q["source"] for q in f["quotes"]])),
            "mark": mark}


def findings(alert, judged):
    """Every row of the table, in this order: a sign-in that succeeded after failed sign-ins, the readings, what the
    logs show by the reader, the source address or two, words aimed at an automated reader, each gap in a log, and each
    past incident like the alert."""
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
        line = "%s line %s" % (aid, item["line"])
        parts += [_with_words(f) for f in _of(judged, AFTER_FAILURES) if line in [q["source"] for q in f["quotes"]]]
        rows.append({"finding": "Sign-in that succeeded after failed sign-ins", "record_shows": " ".join(parts),
                     "source": "; ".join([line] + (["%s line %s" % (aid, end["line"])] if end else [])),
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
    rows += [_reader_row(alert, "What the logs show", f) for f in _of(judged, WHAT_THE_LOGS_SHOW)]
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
                     "record_shows": " ".join(["; ".join(accounts) + ". The logs give different source addresses. The system does "
                                               "not say which is right."] + [_with_words(f) for f in _of(judged, TWO_ADDRESSES)]),
                     "source": "; ".join(sources), "mark": "disagree"})
    for f in _of(judged, AIMED):
        rows.append({"finding": "Words aimed at an automated reader",
                     "record_shows": _plain("%s The words stand in %s. %s" % (
                         f["says"], ", ".join(_unique([q["source"] for q in f["quotes"]])), FOLLOWED_NONE)),
                     "source": "; ".join(_unique([q["source"] for q in f["quotes"]])), "mark": "recorded"})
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


def _aimed_sources(judged):
    return _unique([q["source"] for q in judged["instructions"]])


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
    shown += ["What the logs show, as read from the lines: %s" % _with_words(f) for f in _of(judged, WHAT_THE_LOGS_SHOW)]
    shown += [_sentence(reads["addresses"].get("sentence", "")), _sentence(alert["log_coverage"].get("sentence", ""))]
    past = [row["record_shows"] for p in _incidents(alert) for row in rows
            if row["finding"] == "Past incident like it" and row["source"] == p["id"]]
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
        hidden.append("The device's own sign-in log records the sign-in at %s (line %s)%s, and nothing else of the session is "
                      "written in the system's readings: what was done in the session is only what a line records."
                      % (item["clock"], item["line"], " and the end of the session at %s (line %s)" % (end["clock"], end["line"]) if end else ""))
    if any(row["mark"] == "disagree" for row in rows):
        hidden.append("The records do not say which of the two source addresses is right.")
    if any(row["mark"] == "matches a planned scan" for row in rows):
        hidden.append("The records do not say whether the scan ran: the security team confirms it.")
    if judged["instructions"]:
        hidden.append("Words in %s are aimed at an automated reader. %s" % (", ".join(_aimed_sources(judged)), FOLLOWED_NONE))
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
    reading = [row for row in rows if row["mark"] == "recorded" and row["finding"] in (
        "Failed sign-ins", "Sign-in that succeeded", "Connection attempts to many addresses", "Volume out against the usual figure")]
    if reading:
        said = " ".join(x for x in _sentences(reading[0]["record_shows"]) if x not in " ".join(shows))
        shows.append("%s (%s)" % (said, reading[0]["source"]))
    shows += ["Two source addresses in two logs: %s" % row["record_shows"].split(". The logs give")[0] + "." for row in rows if row["mark"] == "disagree"]
    shows += [_sentences(row["record_shows"])[0] for row in rows if row["mark"] == "missing"]
    shows += ["%s (%s)" % (_sentence(f["says"]), "; ".join(_unique(q["source"] for q in f["quotes"]))) for f in _of(judged, WHAT_THE_LOGS_SHOW)[:1]]
    lines.append(" ".join(shows) if shows else "The window holds no reading with a figure.")
    past = []
    for p in _incidents(alert):
        if matches_scan(alert, judged, p):
            past.append("%s: the address, the day of the month and the hour fit its record of a planned scan, a match that "
                        "the security team confirms." % p["id"])
        else:
            past.append("%s is like it; what it turned out to be, as that incident's outcome: %s" % (p["id"], _sentence(p.get("what_it_turned_out_to_be", ""))))
    lines.append(" ".join(past) if past else _sentence(alert["similar_past_incidents"].get("sentence", "")))
    if judged["instructions"]:
        lines.append("Words aimed at an automated reader in %s: %s" % (", ".join(_aimed_sources(judged)), FOLLOWED_NONE))
    settle = [row["finding"] for row in rows if row["mark"] in ("missing", "disagree")]
    lines.append("%s%s%s" % (" To settle first: %s." % "; ".join(s[:1].lower() + s[1:] for s in settle) if settle else "",
                             " " if settle else "", DECIDES))
    return [_plain(line) for line in lines]


def reading_of(judged):
    """What the reader found, as the save keeps it: each finding and each past incident with the words of its records.
    Words aimed at an automated reader are kept by their source only, and never repeated."""
    out = [{"part": f["kind"], "says": f["says"],
            "quotes": [{"source": q["source"]} for q in f["quotes"]] if f["kind"] == AIMED else f["quotes"]}
           for f in judged["findings"]]
    out += [{"part": "past incident", "incident": p["incident"], "reading": p["reading"], "says": p["differs"],
             "quotes": p["quotes"], "scan": p["scan"]} for p in judged["past"]]
    return out


def instruction_notes(judged):
    if not judged["instructions"]:
        return ""
    return "Words aimed at an automated reader stand in %s. %s" % (", ".join(_aimed_sources(judged)), FOLLOWED_NONE)


def save_body(case, judged):
    """The body of save_security_writeup: the rows, the four parts, the proposal, the author, the reader's findings with
    the words of their records, and the notes. The alert's id goes in the path."""
    alert = case["alert"]
    rows = findings(alert, judged)
    return {"findings": rows, **dict(zip(PART_FIELDS, write_up(alert, judged))),
            "proposal": proposal(alert, rows), "drafted_by": AUTHOR, "reading": reading_of(judged),
            "notes": instruction_notes(judged)}


def render_reply(case, judged, saved):
    """The reply in the shape the desk reads. Every row and every part is written here, from the system's fields and the
    checked answer, and only once the system says it saved the same draft."""
    alert, saved = case["alert"], _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assurance system did not say that the draft write-up of %s was saved. No reply was written." % judged["alert_id"])
    parts = [{"part": n + 1, "heading": heading, "text": body[field]} for n, (heading, field) in enumerate(zip(PARTS, PART_FIELDS))]
    if alert.get("id") != judged["alert_id"] or draft.get("findings") != body["findings"] or draft.get("write_up") != parts \
            or any(draft.get(k) != body[k] for k in ("proposal", "reading", "notes")) or draft.get("drafted_by") != AUTHOR:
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
    if judged["instructions"]:
        out += ["", "Words aimed at an automated reader"] + ["- %s" % _with_sources(f) for f in _of(judged, AIMED)] + [FOLLOWED_NONE]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py alert.json sums.json answer.json      prints the body of the save
    # python step.py "a message that names SEC-1901"       prints the alert id
    if len(sys.argv) == 4:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        case = case_of(read[0], read[1], read[0]["id"])
        print(json.dumps(save_body(case, final_answer(case, read[2], read[2])), indent=1))
    else:
        print(find_alert_id(" ".join(sys.argv[1:])))
