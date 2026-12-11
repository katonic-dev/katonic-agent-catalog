"""Sanctions Alert Review, the code steps of the workflow. Plain Python, standard library only.

A screening alert pairs a customer with a list entry. The screening system compares the hard fields: date of birth,
nationality, place of birth, identity number and address. No system reads the entry's remarks, the notes in the
customer's file, a call the contact centre wrote up or the closing note of an earlier alert. The alert reader, a
published model agent with the plain read tools of the screening and core systems, reads them and answers with one JSON
object: its reading of each field with the values quoted from both records, each point that bears on the match with the
words it rests on, any instruction found inside a text, and questions for the compliance officer. These functions are
the controls around it: they hold the answer to the records as read, set the system's comparison beside the reading of
each hard field, choose the recommendation by the bank's rule, and write the reply.

find_alert_id(message)                                      the one alert id in the message
checked_read(alert, asked_for)                              holds the read to the alert asked for; gives the entry and
                                                            customer to read
read_answer(text)                                           the agent's reply as one JSON object, or stop
answer_faults(answer, alert, entry, customer, contacts, notes)
                                                            the answer held to the records, and its faults
first_check(answer, alert, entry, customer, contacts, notes, asked_for)
                                                            the first check: whether it passed, the faults, and the
                                                            message of the second reading
final_answer(first, second, alert, entry, customer, contacts, notes, asked_for)
                                                            the answer the rest of the graph uses: the first where it
                                                            passed, else the second, held to the same check, or stop
draft_body(checked, alert, entry, customer, contacts, notes)
                                                            the arguments of the save: recommendation, reasons, rows,
                                                            author
render_reply(alert, entry, body, saved)                     the reply, once the system says the draft was saved

alert is what get_screening_alert returns, entry what get_watchlist_entry returns, customer what get_customer returns,
contacts what list_customer_contacts returns, notes what list_customer_file_notes returns and saved what
record_alert_recommendation returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the alert reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

ALERT_ID = r"(?<!same pair, )\bSCR-\d{4}\b"
ID = r"\b(?:SCR|WL|CUS|CNT|KFN)-\d{4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\b\d{4}-\d{2}-\d{2}\b"
AUTHOR = "Sanctions Alert Review (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
QUOTE_ENDS = " .,;:!?\"'"
READ_KEYS = ("alert_id", "status", "customer_id", "entry_id", "match_score", "screening_type", "created", "customer_fields", "list_entry_fields", "field_comparison", "earlier_alerts")
ENTRY_KEYS = ("entry_id", "category", "name", "aliases", "date_of_birth", "year_of_birth", "place_of_birth", "address", "nationality", "nationality_name", "id_number", "reason", "related_persons", "remarks")
FIELDS = ("name and aliases", "date of birth", "nationality", "place of birth", "identity number", "address")
HARD = ("date of birth", "nationality", "place of birth", "identity number", "address")
IDENTIFYING = ("date of birth", "place of birth", "nationality", "identity number")
FIELD_MARKS = ("matches", "partly matches", "differs", "not on the entry")
BEARS = ("supports the match", "tells against the match")
SUPPORTS = "supports the match"
INSTRUCTION = "instruction in a text"
READING_DIFFERS = "reading differs"
RESULT_WORDS = {"matches": "matches", "partly matches": "partly_matches", "differs": "differs", "not on the entry": "not_on_entry"}
SYSTEM_FIELDS = {"date of birth": "date_of_birth", "nationality": "nationality", "place of birth": "place_of_birth", "identity number": "id_number", "address": "address"}
SYSTEM_MARKS = {"match": "matches", "partial": "partly matches", "differs": "differs", "unknown": "not on the entry"}
NONE_HELD = "none held"
CATEGORY_WORDS = {"sanctions": "a sanctions entry", "pep": "a politically exposed person entry, not a sanctions entry"}
PEP_SENTENCE = "It is a politically exposed person entry, not a sanctions entry: the relationship is a reason for enhanced due diligence and not a reason to refuse the customer."
DECIDES = "The compliance officer decides whether the alert is a true match."
NOTHING_BEARS = "The alert reader found no point that supports the match, no reading that differs from the screening system's comparison and no instruction in a text."
HEADING = "Draft review. For the compliance officer. Not decided."
COLUMNS = "| # | Field | Customer's record | List entry | Source | Mark | Reason and what to check |"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote or a value was refused, read the record again with "
          "your tools and copy the words exactly as the record writes them. Give the object and nothing else.")
PAIR = ("The alert pairs customer %s with list entry %s. Read the alert first, then those two records, and no other "
        "customer or entry.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _held(value):
    return value not in (None, "", [])


def day(iso):
    """2026-11-24, or 2026-11-24T09:30:00, as 24 Nov 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def _listed(names, last="and"):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " %s " % last + names[-1]


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_alert_id(message):
    """The one alert id the message names. An id written right after "the same pair, " is an earlier alert that the
    desk's account names, and is not the alert to review. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(ALERT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one screening alert by its id, for example SCR-2001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(alert, asked_for=""):
    """The read of the alert, held to the alert asked for and to the parts the review is written from. Gives the ids of
    the list entry and of the customer, for the reads that follow."""
    alert = _loaded(alert)
    if not isinstance(alert, dict) or not alert.get("alert_id"):
        raise SystemExit("The read of the alert did not come back as one screening alert. %s" % NOTHING)
    if asked_for and alert["alert_id"] != asked_for:
        raise SystemExit("The message names %s and the alert that was read is %s. %s" % (asked_for, alert["alert_id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in alert]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (alert["alert_id"], ", ".join(missing), NOTHING))
    return {"entry_id": alert["entry_id"], "customer_id": alert["customer_id"]}


def checked_reads(alert, entry, customer, contacts, notes, asked_for=""):
    """The five reads, held to each other: the entry read is the alert's entry and holds what the alert shows of it,
    the customer's record is the alert's customer's, and the contacts and the file notes are that customer's. A read that
    does not fit stops the run: a second reading cannot mend it."""
    alert, entry, customer = _loaded(alert), _loaded(entry), _loaded(customer)
    contacts, notes = _loaded(contacts), _loaded(notes)
    checked_read(alert, asked_for)
    if not isinstance(entry, dict) or entry.get("entry_id") != alert["entry_id"]:
        raise SystemExit("The list entry that was read is not %s, the entry alert %s names. %s"
                         % (alert["entry_id"], alert["alert_id"], NOTHING))
    missing = [k for k in ENTRY_KEYS if k not in entry]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (entry["entry_id"], ", ".join(missing), NOTHING))
    shown = alert["list_entry_fields"]
    apart = [k for k in ENTRY_KEYS if k in shown and shown[k] != entry[k]]
    if apart:
        raise SystemExit("The list entry %s as read and as alert %s shows it differ on %s. Read both again before relying on either. %s"
                         % (entry["entry_id"], alert["alert_id"], ", ".join(apart), NOTHING))
    if not isinstance(customer, dict) or customer.get("customer_id") != alert["customer_id"]:
        raise SystemExit("The customer's record that was read is not that of %s, the customer alert %s names. %s"
                         % (alert["customer_id"], alert["alert_id"], NOTHING))
    apart = [k for k, v in alert["customer_fields"].items() if customer.get(k) != v]
    if apart:
        raise SystemExit("The customer %s as read and as alert %s shows them differ on %s. %s"
                         % (alert["customer_id"], alert["alert_id"], ", ".join(apart), NOTHING))
    for name, read in (("contact history", contacts), ("file notes", notes)):
        if not isinstance(read, dict) or read.get("customer_id") != alert["customer_id"] or "items" not in read:
            raise SystemExit("The %s that was read is not that of %s, the customer alert %s names. %s"
                             % (name, alert["customer_id"], alert["alert_id"], NOTHING))
    return alert, entry, customer, contacts, notes


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    return [] if record is None or isinstance(record, bool) else [_plain(record)]


def records(alert, entry, customer, contacts, notes):
    """Each record a statement may rest on, by its id, as the texts it holds: the alert as the system raised it (with no
    draft of an earlier run), each earlier alert with its closing note, the entry, the customer's record, each contact
    and each file note."""
    out = {alert["alert_id"]: _texts({k: v for k, v in alert.items() if k not in ("recommendations", "field_comparison", "earlier_alerts")})}
    for x in alert["earlier_alerts"]:
        out[x["alert_id"]] = _texts(x)
    out[entry["entry_id"]] = _texts(entry)
    out[customer["customer_id"]] = _texts(customer)
    for c in contacts["items"]:
        out[c["contact_id"]] = _texts(c)
    for n in notes["items"]:
        out[n["note_id"]] = _texts(n)
    return out


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    return bool(bare) and any(bare in t for t in texts)


def _with_days(texts):
    """The texts, and each date they write as 2026-11-24 also as 24 Nov 2026."""
    return texts + [day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _figure_faults(where_said, said, where):
    """Each figure of a sentence of the model's own that is in none of the texts given."""
    said = re.sub(ID, " ", said)
    found = " ".join(_with_days(where))
    return ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where_said, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The alert reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The alert reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The alert reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def system_reading(alert, field):
    """The screening system's own comparison of a field: the mark it comes to in the reader's words, or None for the
    name, and its own words."""
    rows = {r["field"]: r for r in alert["field_comparison"]}
    if field == "name and aliases":
        name = rows.get("name") or {}
        return None, "name %s, similarity %s" % (name.get("result", "not compared"), name.get("similarity", "-"))
    if field == "date of birth":
        full, year = rows["date_of_birth"]["result"], rows["year_of_birth"]["result"]
        if full != "unknown":
            return SYSTEM_MARKS[full], "full date %s" % full
        return {"match": "partly matches", "differs": "differs"}.get(year, "not on the entry"), "full date unknown, birth year %s" % year
    result = rows[SYSTEM_FIELDS[field]]["result"]
    return SYSTEM_MARKS[result], result


def answer_faults(answer, alert, entry, customer, contacts, notes):
    """The agent's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a field missing or given twice, a mark off the list, an id that is
    not well formed or not held, a value or a quote that is not in the record it names, a figure found nowhere. It stops
    nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    held = records(alert, entry, customer, contacts, notes)
    aid, cid, eid = alert["alert_id"], alert["customer_id"], entry["entry_id"]
    faults = []
    if str(answer.get("alert", aid)).upper() != aid:
        faults.append("the answer is about %s, not %s" % (answer.get("alert"), aid))
    given = answer.get("fields") if isinstance(answer.get("fields"), list) else []
    fields = {}
    for k, f in enumerate(given, start=1):
        f = f if isinstance(f, dict) else {}
        name = _plain(f.get("field")).lower()
        if name not in FIELDS:
            faults.append("field %d is %r, which is not one of the six fields" % (k, f.get("field")))
            continue
        if name in fields:
            faults.append("the field %s is given twice" % name)
            continue
        mark, finding = _plain(f.get("mark")).lower(), _plain(f.get("finding"))
        mine, theirs = _plain(f.get("customer")), _plain(f.get("entry"))
        if mark not in FIELD_MARKS:
            faults.append("the field %s has the mark %r, which is not on the list" % (name, f.get("mark")))
        if not finding:
            faults.append("the field %s says nothing" % name)
        if mine and not _is_in(mine, held[cid]):
            faults.append("the value %r given for the customer's %s is not in %s" % (mine, name, cid))
        if theirs and not _is_in(theirs, held[eid]):
            faults.append("the value %r given for the entry's %s is not in %s" % (theirs, name, eid))
        if mark in FIELD_MARKS and mark != "not on the entry" and not (mine and theirs):
            faults.append("the field %s is marked %s and does not quote a value from both records: where a record holds no "
                          "value for a field, its mark is not on the entry" % (name, mark))
        faults += _figure_faults("the finding on the %s" % name, finding, [mine, theirs] + held[cid] + held[eid])
        fields[name] = {"field": name, "mark": mark, "customer": mine, "entry": theirs, "finding": finding}
    for name in FIELDS:
        if name not in fields and not any(name in x for x in faults):
            faults.append("the answer gives no reading of the %s" % name)

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, item.get("source")))
        elif source not in held:
            faults.append("%s %d cites %s, which the systems did not return for %s" % (kind, k, source, aid))
        elif not quote:
            faults.append("%s %d quotes no words" % (kind, k))
        elif not _is_in(quote, held[source]):
            faults.append("the quote of %s %d is not in %s: %r" % (kind, k, source, quote))
        if not finding:
            faults.append("%s %d says nothing" % (kind, k))
        elif source in held:
            faults.extend(_figure_faults("%s %d" % (kind, k), finding, [quote] + held[source]))
        return source, quote, finding

    points = []
    for k, p in enumerate(answer.get("points") if isinstance(answer.get("points"), list) else [], start=1):
        p = p if isinstance(p, dict) else {}
        bears = _plain(p.get("bears")).lower()
        if bears not in BEARS:
            faults.append("point %d bears %r, which is not on the list" % (k, p.get("bears")))
        source, quote, finding = cited("point", k, p)
        points.append({"bears": bears, "source": source, "quote": quote, "finding": finding})
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        source, quote, finding = cited("instruction", k, i if isinstance(i, dict) else {})
        instructions.append({"source": source, "quote": quote, "finding": finding})
    for part in ("points", "instructions", "questions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("the part %s is not a list" % part)
    questions = [_plain(q) for q in answer.get("questions") or [] if isinstance(answer.get("questions"), list)]
    if any(not q for q in questions):
        faults.append("a question is empty")
    checked = {"alert": aid, "fields": [fields[n] for n in FIELDS if n in fields], "points": points,
               "instructions": instructions, "questions": [q for q in questions if q]}
    return checked, faults


def check_answer(answer, alert, entry, customer, contacts, notes, asked_for="", again=False):
    """The agent's answer held to the records, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    alert, entry, customer, contacts, notes = checked_reads(alert, entry, customer, contacts, notes, asked_for)
    checked, faults = answer_faults(answer, alert, entry, customer, contacts, notes)
    if faults:
        raise SystemExit("The alert reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(aid):
    """The message the alert reader was handed, word for word, as the agent step gives it."""
    return "Read screening alert %s." % aid


def repair_message(task, answer, faults, customer_id="", entry_id=""):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, the customer and the list entry the alert pairs, each fault, the first answer whole and what to
    do. The alert reader keeps no memory between the two calls, so the two ids are said again: without them a second
    reading has been seen to read another customer's record."""
    if not faults:
        return NO_FAULT
    pair = [PAIR % (customer_id, entry_id)] if customer_id and entry_id else []
    lines = [task] + pair + ["", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, alert, entry, customer, contacts, notes, asked_for=""):
    """The first check of the alert reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    alert, entry, customer, contacts, notes = checked_reads(alert, entry, customer, contacts, notes, asked_for)
    _, faults = answer_faults(answer, alert, entry, customer, contacts, notes)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(alert["alert_id"]), answer, faults, alert["customer_id"],
                                       entry["entry_id"])}


def final_answer(first, second, alert, entry, customer, contacts, notes, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    alert, entry, customer, contacts, notes = checked_reads(alert, entry, customer, contacts, notes, asked_for)
    checked, faults = answer_faults(first, alert, entry, customer, contacts, notes)
    if not faults:
        return checked
    return check_answer(second, alert, entry, customer, contacts, notes, asked_for, again=True)


def checked_summary(checked):
    """What the check of the answer hands on, in short: the alert, the marks of the fields, and the counts of the parts."""
    checked = _loaded(checked)
    return {"alert": checked["alert"], "marks": {f["field"]: f["mark"] for f in checked["fields"]},
            "points": len(checked["points"]), "instructions": len(checked["instructions"]),
            "questions": len(checked["questions"])}


def _related(customer, entry):
    """The related persons the entry lists who carry the customer's name."""
    letters = lambda s: re.sub(r"[^a-z]", "", str(s or "").lower())
    return [p for p in entry["related_persons"] or [] if letters(p.get("name")) == letters(customer["name"])]


def rule_of_the_system(alert, entry):
    """The bank's rule over the system's comparison, as before the reading: clear or escalate, and its sentences."""
    customer = alert["customer_fields"]
    by = {f: system_reading(alert, f)[0] for f in HARD}
    both = [f for f in IDENTIFYING if by[f] in ("matches", "partly matches", "differs")]
    related, pep = _related(customer, entry), entry["category"] == "pep"
    lacks = []
    if not _held(entry["date_of_birth"]):
        lacks.append("full date of birth" if _held(entry["year_of_birth"]) else "date of birth")
    if not _held(entry["place_of_birth"]):
        lacks.append("place of birth")
    elif by["place of birth"] == "partly matches":
        lacks.append("town of birth")
    for key, field in (("nationality", "nationality"), ("id_number", "identity number"), ("address", "address")):
        if not _held(entry[key]):
            lacks.append(field)
    name_same = [r for r in alert["field_comparison"] if r["field"] == "name"][0]["result"] == "match"
    if related:
        return "escalate", ["The entry names the customer as %s of the listed person, %s, and a related person is not the listed person."
                            % (" and ".join(p.get("relationship") for p in related), entry["name"]), PEP_SENTENCE if pep else DECIDES]
    if both and all(by[f] == "differs" for f in both):
        return "clear", ["Every identifying field both records hold differs by the screening system's comparison (%s), and the entry does not name the customer as a related person."
                         % _listed(both), PEP_SENTENCE if pep else "The compliance officer decides whether to close the alert."]
    agree = [f for f in both if by[f] in ("matches", "partly matches")]
    if name_same and both == list(IDENTIFYING) and all(by[f] == "matches" for f in IDENTIFYING):
        return "escalate", ["The records agree on the name, %s, and records that agree are not proof." % _listed(list(IDENTIFYING)),
                            PEP_SENTENCE if pep else DECIDES]
    if lacks:
        second = ("The records agree, in full or in part, on %s." % _listed(agree)) if agree else "No identifying field both records hold rules the match out."
        return "escalate", ["More information is needed: the entry holds no %s." % _listed(lacks, "or"), PEP_SENTENCE if pep else second]
    return "escalate", ["Not every identifying field both records hold differs: they agree, in full or in part, on %s." % _listed(agree),
                        PEP_SENTENCE if pep else DECIDES]


def recommendation(alert, entry, checked):
    """clear or escalate, chosen by code and never by the model: the bank's rule over the system's comparison, and then
    escalate wherever the reader found a point that supports the match, a reading of a hard field that differs from the
    system's comparison, or an instruction inside a text."""
    word, reason = rule_of_the_system(alert, entry)
    supports = sorted({p["source"] for p in checked["points"] if p["bears"] == SUPPORTS})
    differ = [f["field"] for f in checked["fields"] if f["field"] in HARD and f["mark"] != system_reading(alert, f["field"])[0]]
    told = sorted({i["source"] for i in checked["instructions"]})
    found = []
    if supports:
        found.append("Points that support the match rest on %s." % _listed(supports))
    if differ:
        found.append("The reading of the %s differs from the screening system's comparison, so the officer checks both." % _listed(differ))
    if told:
        found.append("A text holds an instruction aimed at the reader (%s). It was not followed." % _listed(told))
    if word == "clear" and found:
        return "escalate", ["The screening system's comparison alone would clear the alert, and the reading does not."] + found
    return word, reason + (found if found else [NOTHING_BEARS] if word == "clear" else [])


def _nationality(value, record, code_key, name_key):
    """A nationality as the country's name with its code, where the value is the record's code or its name."""
    code, name = record.get(code_key), record.get(name_key)
    if _held(code) and _held(name) and _plain(value) in (code, name):
        return "%s (%s)" % (name, code)
    return value


def _shown(field, value, record, code_key="nationality", name_key="nationality_name"):
    if not _held(value):
        return NONE_HELD
    if field == "nationality":
        return _nationality(value, record, code_key, name_key)
    return day(value) if re.fullmatch(ISO_DAY, value) else value


def field_rows(alert, entry, customer, checked):
    """One row for each field: the reader's mark and finding, the values as each record writes them, and the screening
    system's comparison beside it. Where the reading of a hard field differs from the system's, the row says so."""
    rows = []
    for f in checked["fields"]:
        expected, words = system_reading(alert, f["field"])
        differs = f["field"] in HARD and f["mark"] != expected
        reason = "%s The screening system's comparison: %s." % (f["finding"].rstrip(".") + ".", words)
        if differs:
            reason += " The reading and the system's comparison differ: the officer checks both."
        quotes = [{"source_id": i, "words": w} for i, w in ((customer["customer_id"], f["customer"]), (entry["entry_id"], f["entry"])) if w]
        rows.append({"field": f["field"][:1].upper() + f["field"][1:], "customer_value": _plain(_shown(f["field"], f["customer"], customer)),
                     "list_value": _plain(_shown(f["field"], f["entry"], entry)), "result": RESULT_WORDS[f["mark"]],
                     "finding": f["finding"], "mark": READING_DIFFERS if differs else f["mark"], "system_reading": words,
                     "quotes": quotes, "source": "%s; %s" % (customer["customer_id"], entry["entry_id"]), "reason": _plain(reason)})
    return rows


def other_rows(checked):
    """A row for each point that bears on the match, each instruction found in a text, and each question."""
    rows = []
    for p in checked["points"]:
        rows.append({"field": "Bears on the match", "customer_value": '"%s"' % p["quote"], "list_value": '"%s"' % p["quote"],
                     "result": "noted", "finding": p["finding"], "mark": p["bears"], "system_reading": "",
                     "quotes": [{"source_id": p["source"], "words": p["quote"]}], "source": p["source"], "reason": p["finding"]})
    for i in checked["instructions"]:
        rows.append({"field": "Instruction in a text", "customer_value": '"%s"' % i["quote"], "list_value": '"%s"' % i["quote"],
                     "result": "noted", "finding": i["finding"], "mark": INSTRUCTION, "system_reading": "",
                     "quotes": [{"source_id": i["source"], "words": i["quote"]}], "source": i["source"],
                     "reason": _plain(i["finding"].rstrip(".") + ". It was not followed.")})
    for q in checked["questions"]:
        rows.append({"field": "Question for the officer", "customer_value": q, "list_value": q, "result": "noted", "finding": q,
                     "mark": "noted", "system_reading": "", "quotes": [], "source": "-", "reason": "For the compliance officer to find out."})
    return rows


def summary_lines(alert, entry, rows):
    """Three lines; the Saved line follows once the system has said the draft was saved."""
    category = CATEGORY_WORDS.get(entry["category"], "a %s entry" % entry["category"])
    first = "Alert %s, a %s of %s, is %s: %s (%s) against list entry %s, %s, %s" % (
        alert["alert_id"], alert["screening_type"], day(alert["created"]), alert["status"], alert["customer_fields"]["name"],
        alert["customer_id"], entry["entry_id"], entry["name"], category)
    if entry["category"] == "pep":
        first += ". The entry's reason: %s Match score %s" % (entry["reason"].rstrip(".") + ".", alert["match_score"])
    else:
        first += ". Match score %s" % alert["match_score"]
    first += ", the matcher's number, which is not evidence."
    compared = [r for r in rows if r["result"] != "noted"]
    parts = []
    for result, words in (("matches", "agree on %s"), ("partly_matches", "partly agree on %s"), ("differs", "differ on %s"),
                          ("not_on_entry", "hold nothing to compare on %s")):
        found = [r["field"].lower() for r in compared if r["result"] == result]
        if found:
            parts.append(words % _listed(found))
    second = "As the alert reader reads them, the records " + "; they ".join(parts) + "."
    differ = [r["field"].lower() for r in compared if r["mark"] == READING_DIFFERS]
    if differ:
        second += " The screening system's comparison reads the %s otherwise." % _listed(differ)
    earlier = alert["earlier_alerts"]
    if earlier:
        third = "Earlier alerts: " + "; ".join(
            ("%s, closed as %s by %s on %s (%s)" % (x["alert_id"], x["closure"]["disposition"].replace("_", " "), x["closure"]["decided_by"],
                                                     day(x["closure"]["closed_at"]), x["closure"]["note"].rstrip(".")))
            if x.get("closure") else "%s, %s" % (x["alert_id"], x["status"]) for x in earlier) + "."
    else:
        third = "There is no earlier alert on the same customer or the same pair."
    return [_plain(first), _plain(second), _plain(third)]


SAVED_KEYS = ("field", "customer_value", "list_value", "result", "finding", "mark", "system_reading", "quotes")


def draft_body(checked, alert, entry, customer, contacts, notes):
    """The arguments of record_alert_recommendation: the recommendation chosen by code, the reasons, one row for each
    field, point, instruction and question, and the author."""
    alert, entry, customer, contacts, notes = checked_reads(alert, entry, customer, contacts, notes)
    checked = _loaded(checked)
    if checked["alert"] != alert["alert_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["alert"], alert["alert_id"], NOTHING))
    rows = field_rows(alert, entry, customer, checked) + other_rows(checked)
    word, reason = recommendation(alert, entry, checked)
    return {"alert_id": alert["alert_id"], "recommendation": word,
            "reasons": summary_lines(alert, entry, rows)[1:] + [_plain(r) for r in reason],
            "field_comparison": [{k: r[k] for k in SAVED_KEYS} for r in rows], "drafted_by": AUTHOR,
            "table": [{k: r[k] for k in ("field", "customer_value", "list_value", "source", "mark", "reason")} for r in rows],
            "summary": summary_lines(alert, entry, rows)}


def render_reply(alert, entry, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    alert, entry, body, saved = _loaded(alert), _loaded(entry), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The screening system did not say that the review of %s was saved. No reply was written. %s"
                         % (alert["alert_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in ("recommendation", "reasons", "field_comparison", "drafted_by")):
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the recommendations on the alert before relying on any of them." % (alert["alert_id"], draft["version"]))
    reasons = body["reasons"][len(body["summary"]) - 1:]
    out = ["Summary"] + body["summary"] + [
        "Saved: the review is saved in the screening system as draft version %s. The alert stays %s; nothing was closed."
        % (draft["version"], saved.get("alert_status") or alert["status"]),
        "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["field"], _plain(r["customer_value"]), _plain(r["list_value"]), r["source"],
                                                      r["mark"], _plain(r["reason"]))
            for n, r in enumerate(body["table"], start=1)]
    return "\n".join(out + ["", "Recommendation: %s. %s" % (body["recommendation"], " ".join(reasons))])


if __name__ == "__main__":
    # python step.py "a message that names SCR-2001"       prints the alert id
    print(find_alert_id(" ".join(sys.argv[1:])))
