"""Waiting List Validation, the code steps of the two workflows. Plain Python, standard library only.

The organisation's access system already does the whole of this job but the writing. One read of a service's waiting
list gives every open entry with the patient, the referral and its received date, the clock start, each pause, each
appointment and the patient's flag, and what the system worked out: the days counted, the weeks waited, the weeks to
breach, the breach date with its sentence, the figures by each record where the entry and the referral differ, the
figures with and without a pause the patient did not ask for, the figures a restart would give, the last activity, the
action the rules give and the register's sentence for a flag. The read of one entry gives the same row. So code writes
every row of the validation and every line of its Summary from those fields and sentences, and neither workflow has a
model step.

find_service(message)           the service the message names, in words, for the run of a service's list
find_entry(message)             the one waiting list entry id the message names, for the run of one entry
checked_read(read, asked)       holds the read to the service or the entry asked for and to the parts the validation is
                                written from, or stops
validation_rows(read)           the rows of the table: one for each entry, and one of its own for each flagged patient
save_body(read)                 the body of save_waiting_list_validation: the service, the entry, rows, proposal,
                                summary, author
render_reply(read, saved)       the reply, in the shape the agent's instructions set

read is what list_waiting_list_validation or get_waiting_list_entry returns and saved what save_waiting_list_validation
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ENTRY = r"(?i)\bWLE-\d+\b"
ASKED = r"(?i)^\s*(?:please\s+)?validate\s+(?:the\s+)?waiting\s+list(?:\s+for)?\b"
FIELD = r"(?i)^service\b\s*:?\s*"
SERVICE_WORDS = r"[a-z][a-z ,'&]*"
AUTHOR = "Waiting List Validation (workflow form)"
NOTHING = "Nothing was saved."
ACTIONS = ("records disagree", "rules silent", "for the clinician to decide on a restart", "breached, for the service manager",
           "paused, no breach while paused", "send a validation letter", "book before the breach date", "no action")
FLAG = "flag on record"
SETTLE = "for the waiting list coordinator, a record to settle first"
EVERY = "for the waiting list coordinator, every entry has an action"
LIST_KEYS = ("items", "service", "day_of_the_read", "proposal_the_rules_give", "sentence")
ENTRY_KEYS = ("id", "patient_id", "patient_name", "referral_id", "service", "pauses", "appointments", "added_by_the_organisation")
WORKED_KEYS = ("day_of_the_read", "figures", "clock_start_sentence", "last_activity_sentence", "action_the_rules_give", "flag")
FIGURE_KEYS = ("clock_start_written_out", "calendar_days", "days_paused", "days_counted", "weeks_waited", "weeks_to_breach",
               "paused_now", "breached", "breach_sentence")
NEEDS = {"records disagree": "figures_by_record", "rules silent": "pause_sentence",
         "for the clinician to decide on a restart": "restart_sentence"}
THE_PATIENT = "the patient"
DECIDES = "The waiting list coordinator decides each action and the clinician decides on any restart."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def form_words(message):
    """The words of the form's field where the run was started from the form and not from a typed message. The step is
    given the message with the form's field after it. The published form gives its fields as JSON text, such as
    {"service": "orthopaedics"} orthopaedics; the builder's test gives one line a field, such as service: orthopaedics
    orthopaedics. Words given twice count once. None for a typed message."""
    text = " ".join(str(message or "").split())
    values = None
    if text.startswith("{"):
        try:
            form, end = json.JSONDecoder().raw_decode(text)
        except ValueError:
            form = None
        if isinstance(form, dict):
            values = list(form.values()) + [text[end:]]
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


def _service_of(text):
    """The service in one piece of a message: the words after "Validate the waiting list for", after the field's id,
    or alone, without "the" before them and "service" after them, in lower case."""
    rest = re.sub(ASKED, "", " ".join(str(text or "").split())).strip(" .?!")
    rest = re.sub(r"(?i)^the\s+", "", rest)
    rest = re.sub(FIELD, "", rest).strip(" .?!")
    rest = re.sub(r"(?i)^the\s+", "", rest)
    rest = re.sub(r"(?i)\s+service$", "", rest)
    return " ".join(rest.lower().replace("-", " ").replace("_", " ").split())


def find_service(message):
    """The service the message names, in words, as the access system reads it: in a sentence ("Validate the waiting list
    for the orthopaedics service."), alone, after the form's field id (service: orthopaedics or service orthopaedics), in
    the form as JSON ({"service": "orthopaedics"}), or with the field again after it, on its own line. A message that names
    a waiting list entry, names no service, names two, or gives words the system cannot read as a service stops the run
    before any read."""
    raw = str(message or "")
    entries = sorted(set(e.upper() for e in re.findall(ENTRY, raw)))
    if entries:
        raise SystemExit("This run validates a service's waiting list, and the message names the waiting list entry %s. "
                         "Start the run for one entry with it. %s" % (_and(entries), NOTHING))
    words = form_words(raw)
    pieces = [words] if words is not None else [line for line in raw.splitlines() if line.strip()] or [""]
    found = []
    for piece in pieces:
        if words is None and len(pieces) > 1 and form_words(piece) is not None:
            piece = form_words(piece)
        service = _service_of(piece)
        if service and service not in found:
            found.append(service)
    if not found:
        raise SystemExit("The message names no service. Give the service in words, for example orthopaedics. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one service, and it names %s. %s" % (_and(found), NOTHING))
    if not re.fullmatch(SERVICE_WORDS, found[0]) or len(found[0]) > 60:
        raise SystemExit("The access system reads a service in words, for example orthopaedics, and the message gives %s. %s"
                         % (_plain(found[0]), NOTHING))
    return found[0]


def find_entry(message):
    """The one waiting list entry id the message names, wherever it stands: alone, in a sentence, after the form's field
    id (entry_id: WLE-6305 or entry_id WLE-6305), in the form as JSON ({"entry_id": "WLE-6305"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for entry in re.findall(ENTRY, str(message or "")):
        entry = entry.upper()
        if entry not in found:
            found.append(entry)
    if not found:
        raise SystemExit("The message names no waiting list entry. Give the entry's id, for example WLE-6305. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one waiting list entry, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _entries(read):
    """The entries of a read: the items of a service's list, or the one entry read alone."""
    return read["items"] if "items" in read else [read]


def _proposal(read):
    """Step 8 of the instructions: a record to settle first where any entry is records disagree or rules silent."""
    actions = [e["added_by_the_organisation"]["action_the_rules_give"] for e in _entries(read)]
    return SETTLE if "records disagree" in actions or "rules silent" in actions else EVERY


def _entry_faults(entry, service):
    """What is wrong with one entry of the read, for the stop sentence: a part the row is written from that is missing,
    an action that is not one of the eight, or an action without the record the rules name for it."""
    name = entry.get("id", "an entry") if isinstance(entry, dict) else "an entry"
    lacks = [k for k in ENTRY_KEYS if k not in entry] if isinstance(entry, dict) else list(ENTRY_KEYS)
    worked = (entry.get("added_by_the_organisation") or {}) if isinstance(entry, dict) else {}
    lacks += [k for k in WORKED_KEYS if k not in worked]
    lacks += ["figures " + k for k in FIGURE_KEYS if k not in (worked.get("figures") or {})]
    if lacks:
        return ["%s lacks %s" % (name, ", ".join(lacks))]
    faults = []
    if entry["service"] != service:
        faults.append("%s is on the %s list, not the %s list" % (name, entry["service"], service))
    action = worked["action_the_rules_give"]
    if action not in ACTIONS:
        faults.append('%s has the action "%s", which is not one of: %s' % (name, action, "; ".join(ACTIONS)))
    elif action in NEEDS and not worked.get(NEEDS[action]):
        faults.append("%s has the action %s and no %s" % (name, action, NEEDS[action].replace("_", " ")))
    if action == "breached, for the service manager" and worked["figures"]["breached"] is not True:
        faults.append("%s has the action %s and the figures say it has not breached" % (name, action))
    if action == "paused, no breach while paused" and worked["figures"]["paused_now"] is not True:
        faults.append("%s has the action %s and the figures hold no open pause" % (name, action))
    records = [r.get("record") for r in worked.get("figures_by_record") or []]
    if records and records != [entry["id"], entry["referral_id"]]:
        faults.append("%s gives figures by %s, not by the entry and its referral" % (name, _and(records) if records else "no record"))
    flag = worked["flag"]
    if flag and (flag.get("patient_id") != entry["patient_id"] or not flag.get("sentence") or not flag.get("name")):
        faults.append("the flag on %s is not of its patient, or lacks its name or sentence" % name)
    return faults


def checked_read(read, asked=""):
    """The read of a service's list or of one entry, held to what was asked for and to the parts the validation is
    written from. A service with no open entry stops here with the system's sentence."""
    read = _loaded(read)
    if not isinstance(read, dict) or not (isinstance(read.get("items"), list) or read.get("id")):
        raise SystemExit("The read of the waiting list did not come back as a list or as one entry. %s" % NOTHING)
    if "items" in read:
        missing = [k for k in LIST_KEYS if k not in read]
        if missing:
            raise SystemExit("The read of the %s waiting list lacks %s, which the validation is written from. %s"
                             % (read.get("service", "service's"), ", ".join(missing), NOTHING))
        if asked and read["service"] != asked:
            raise SystemExit("The message names the %s service and the list that was read is the %s list. %s"
                             % (asked, read["service"], NOTHING))
        if not read["items"]:
            raise SystemExit("%s %s" % (_plain(read["sentence"]), NOTHING))
        service, what = read["service"], "the %s waiting list" % read["service"]
    else:
        if asked and read["id"] != asked:
            raise SystemExit("The message names %s and the entry that was read is %s. %s" % (asked, read["id"], NOTHING))
        if "proposal_the_rules_give" not in read:
            raise SystemExit("The read of %s lacks proposal_the_rules_give, which the validation is written from. %s"
                             % (read["id"], NOTHING))
        service, what = read.get("service"), read["id"]
    faults, seen = [], []
    for entry in _entries(read):
        faults += _entry_faults(entry, service)
        if isinstance(entry, dict):
            if entry.get("id") in seen:
                faults.append("%s is given twice" % entry.get("id"))
            seen.append(entry.get("id"))
    if not faults and _proposal(read) != read["proposal_the_rules_give"]:
        faults.append("the actions of the entries give the proposal %s and the read gives %s"
                      % (_proposal(read), read["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (what, "; ".join(faults), NOTHING))
    return read


def _days(figures):
    """The days counted as the system gives them, with the calendar days and the days paused where any day is paused."""
    if figures["days_paused"]:
        return "%s calendar days, %s paused, %s counted" % (figures["calendar_days"], figures["days_paused"], figures["days_counted"])
    return "%s days counted" % figures["days_counted"]


def _to_breach(figures):
    """The weeks to breach as the system gives them; below zero the figure follows the word breached."""
    weeks = figures["weeks_to_breach"]
    return "breached, %s" % weeks if weeks < 0 else str(weeks)


def _one(figures):
    """One set of figures and its breach sentence, whole: the days, the weeks waited, the weeks to breach."""
    return "%s, %s weeks waited, %s weeks to breach. %s" % (_days(figures), figures["weeks_waited"], _to_breach(figures),
                                                         figures["breach_sentence"])


def _cells(entry):
    """The Clock start, Weeks waited, Weeks to breach and What the records show cells of an entry's row, set out as steps
    1 to 6 of the instructions say, from the system's figures and sentences."""
    worked = entry["added_by_the_organisation"]
    main = worked["figures"]
    by_record = worked.get("figures_by_record") or []
    counts, if_not = worked.get("figures_if_the_pause_counts"), worked.get("figures_if_the_pause_does_not_count")
    if by_record:
        clock = "; ".join("%s by %s" % (f["clock_start_written_out"], f["record"]) for f in by_record)
        waited = "; ".join("%s by %s" % (f["weeks_waited"], f["record"]) for f in by_record)
        breach = "; ".join("%s by %s" % (_to_breach(f), f["record"]) for f in by_record)
        shown = ["By %s: %s" % (f["record"], _one(f)) for f in by_record]
    elif counts and if_not:
        clock = main["clock_start_written_out"]
        waited = "%s if the pause counts; %s if not" % (counts["weeks_waited"], if_not["weeks_waited"])
        breach = "%s if the pause counts; %s if not" % (_to_breach(counts), _to_breach(if_not))
        shown = ["If the pause counts: %s" % _one(counts), "If not: %s" % _one(if_not)]
    else:
        clock, waited, breach = main["clock_start_written_out"], str(main["weeks_waited"]), _to_breach(main)
        shown = ["%s. %s" % (_days(main), main["breach_sentence"])]
    shown.append(worked["clock_start_sentence"])
    for key in ("hospital_cancellation_sentence", "restart_sentence", "pause_sentence"):
        if worked.get(key):
            shown.append(worked[key])
    shown.append(worked["last_activity_sentence"])
    return clock, waited, breach, " ".join(_plain(s) for s in shown)


def _row(who, clock, waited, breach, shown, mark):
    return {"entry_and_patient": _plain(who), "clock_start": _plain(clock) or "-", "weeks_waited": _plain(waited) or "-",
            "weeks_to_breach": _plain(breach) or "-", "what_the_records_show": _plain(shown) or "-", "mark": mark}


def validation_rows(read):
    """One row for each entry in the system's order, and right after an entry whose patient the register flags, a row
    of its own for that patient, from the system's fields and sentences."""
    rows = []
    for entry in _entries(read):
        worked = entry["added_by_the_organisation"]
        rows.append(_row("%s %s %s" % (entry["id"], entry["patient_id"], entry["patient_name"]), *_cells(entry),
                         worked["action_the_rules_give"]))
        flag = worked["flag"]
        if flag:
            rows.append(_row("%s %s (%s)" % (flag["patient_id"], flag["name"], entry["id"]), "-", "-", "-", flag["sentence"], FLAG))
    return rows


def summary_lines(read):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    entries = _entries(read)
    if "items" in read:
        lines = ["The %s waiting list, read on %s." % (read["service"], read["day_of_the_read"]), read["sentence"]]
    else:
        lines = ["%s, %s %s, %s, %s, read on %s." % (read["id"], read["patient_id"], read["patient_name"], read["referral_id"],
                                                 read["service"], read["added_by_the_organisation"]["day_of_the_read"])]
    settle, breached = [], []
    for e in entries:
        worked = e["added_by_the_organisation"]
        action = worked["action_the_rules_give"]
        if action == "records disagree":
            settle.append("%s, its clock start against the received date of %s" % (e["id"], e["referral_id"]))
        elif action == "rules silent":
            askers = [p.get("asked_by") for p in e["pauses"] if p.get("asked_by") != THE_PATIENT]
            settle.append("%s, a pause recorded by %s, which the rules do not cover" % (e["id"], askers[0] if askers else "the hospital"))
        elif action == "breached, for the service manager":
            breached.append("%s breached on %s" % (e["id"], worked["figures"]["breach_date_written_out"]))
    said = []
    if settle:
        said.append("To settle first: %s." % "; ".join(settle))
    if breached:
        said.append("%s." % _and(breached))
    if not said and "items" in read:
        said.append("Every entry has an action.")
    elif not said:
        said.append("%s: %s." % (read["id"], read["added_by_the_organisation"]["action_the_rules_give"]))
    lines.append(" ".join(said))
    flags = [e["added_by_the_organisation"]["flag"] for e in entries if e["added_by_the_organisation"]["flag"]]
    if flags:
        lines.append("Flagged patient%s: %s." % ("" if len(flags) == 1 else "s", "; ".join(
            "%s %s, %s: %s" % (f["patient_id"], f["name"], f.get("kind") or "flag", _plain(f.get("reason"))) for f in flags)))
    first = [e["id"] for e in entries if e["added_by_the_organisation"]["action_the_rules_give"] in ("records disagree", "rules silent")]
    lines.append(DECIDES + (" The record%s to settle first: %s." % ("" if len(first) == 1 else "s", _and(first)) if first else ""))
    return [_plain(line) for line in lines]


def save_body(read):
    """The fields of save_waiting_list_validation, each given to the Tool step as its own argument. The service goes in
    the path; for one entry its id goes in entry_id, and for a whole list entry_id is empty."""
    read = _loaded(read)
    return {"service": _entries(read)[0]["service"], "entry_id": "" if "items" in read else read["id"],
            "rows": validation_rows(read), "proposal": _proposal(read), "summary": "\n".join(summary_lines(read)),
            "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    what = "the %s waiting list" % body["service"] if not body["entry_id"] else body["entry_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The access system did not say that the validation of %s was saved. No reply was written. %s"
                         % (what, (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k in ("rows", "proposal", "summary", "service")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or (draft.get("entry_id") or "") != body["entry_id"]:
        raise SystemExit("The saved validation of %s, version %s, does not hold the validation that was built. No reply was "
                         "written. Read the validations saved for the %s waiting list before relying on any of them."
                         % (what, draft["version"], body["service"]))
    out = ["Summary"] + summary_lines(read) + [
        "Saved: version %s of the validation is saved as a draft. No entry was changed." % draft["version"],
        "", "Draft waiting list validation. For the waiting list coordinator. Not issued.", "",
        "| # | Entry and patient | Clock start | Weeks waited | Weeks to breach | What the records show | Mark |",
        "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["entry_and_patient"], r["clock_start"], r["weeks_waited"],
                                                     r["weeks_to_breach"], r["what_the_records_show"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py read.json                                                  prints the body of the save
    # python step.py "Validate the waiting list for the orthopaedics service."  prints the service
    # python step.py "Validate waiting list entry WLE-6305."                    prints the entry
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        said = " ".join(sys.argv[1:])
        print(find_entry(said) if re.search(ENTRY, said) else find_service(said))
