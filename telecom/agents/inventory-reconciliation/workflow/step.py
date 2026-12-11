"""Inventory Reconciliation, the code steps of the workflow. Plain Python, standard library only.

The agent is model-led. The operator's inventory system matches and counts: one read of a region's reconciliation gives
the report taken from the network and whether it is complete, the count of each kind of row, every row with what the
inventory holds and what the network reports, and behind each row the orders that touched the record, the changes
carried out on the equipment and the orders still open, each with the system's own sentence. Code groups the rows,
writes every cell and chooses the proposal from those fields and from what the completed orders asked, never a model.

What the system cannot read is text: what a completed order asked of the record, in its own words, and the notes that
field technicians and engineers wrote on the equipment. One model agent, the inventory reader, reads them and chooses
what else to read: the reconciliation, the notes, the ports of a piece of equipment. It marks what each completed order
asked, and for each note says whether it gives a likely cause for a row whose records show none, bears out the likely
cause the records show, is told against by what the system reports, or bears on nothing, with the exact words it rests
on. It reports words aimed at an automated reader. It decides nothing.

The code steps hold that answer to the fixed reads of the graph: every order marked once, every note read once, every
quote in its order or note letter for letter, every row one of the read and on the note's equipment and port, every
figure and id among those the reads hold. The faults of the first answer go back to the reader once, and the second
answer meets the same check, or the run stops before anything is saved. The readings of the notes stand beside the
groups and change no row, no group, no mark and no proposal.

find_region(message)                          the region, one row or none, and the day, as the arguments of the read
check_reads(listing, notes, asked)            the two reads belong together, or a stop; and the reader's task
case_of(listing, notes, asked)                what the checks hold the reader's answer to
first_answer_check(case, answer)              passed, the faults, and the message of the second reading
final_answer(case, first, second)             the answer that passed, or a stop
save_body(case, judged)                       the body of save_reconciliation_findings
render_reply(case, judged, saved)             the reply for the inventory team

listing is what get_inventory_reconciliation returns, called with the arguments find_region gives; notes is what
get_reconciliation_notes returns for the same region and row; asked is what find_region gives, as JSON text or as a
dict; saved is what save_reconciliation_findings returns. A function that cannot go on stops with plain sentences
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REGION_NAMED = r"\bfor\s+the\s+([A-Za-z][A-Za-z' -]{0,58}?)\s+region\b"
REGION_ALONE = r"[A-Za-z][A-Za-z' -]{0,58}"
ALL_REGIONS = ("all regions", "all", "every region", "any")
ROW_ID = r"\bREC-\d+\b"
DATE = r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}\b"
DAY_ASKED = r"\breport\s+of\b([^,.]*)"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
NUMBER = r"\d+(?:[.,:]\d+)*"
ISO_DATE = r"\b\d{4}-\d{2}-\d{2}\b"
ADDRESSED = r"\b(?:automated|language model|AI|chatbot)\b"   # words that speak to a machine reader, not to people
ECHO = 4   # a run of this many words of a text aimed at a reader, said again by the reader, is following it
NOT_ON_NETWORK = "in the inventory, not on the network"
NOT_IN_INVENTORY = "on the network, not in the inventory"
FIELD_DIFFERS = "both, with a field that differs"
KINDS = (NOT_ON_NETWORK, NOT_IN_INVENTORY, FIELD_DIFFERS)
CEASE, MOVE, CHANGE, OTHER = ("asks to cease the service", "asks to move the service to another port",
                              "asks to change the plan or the speed", "asks for something else")
ORDER_MARKS = (CEASE, MOVE, CHANGE, OTHER)
GIVES, BEARS_OUT, AGAINST, NOTHING_ON = ("gives a likely cause", "bears out the likely cause", "the records tell against it",
                                         "bears on nothing")
READINGS = (GIVES, BEARS_OUT, AGAINST, NOTHING_ON)
QUOTE_LIMIT = 300
PROSE_LIMIT = 500
END_MARKS = " .,;:!?\"'"
# Words the reader's own sentences never hold: a cause found, a person blamed, or a step of the inventory team.
BARRED = ("unauthorised", "without paying", "theft", "stolen", "misuse", "mistake", "error", "slip", "is the cause",
          "cause was found", "cause is found", "proves", "confirmed", "should be corrected", "must be corrected",
          "release the port", "set the port to free")
CANCELLED_CAUSE = "An order cancelled after provisioning: the service is still on the network"
CHANGED_CAUSE = "A change carried out and the inventory not updated"
CEASED_CAUSE = "A service ceased and the port not released in the inventory"
NO_CAUSE = "The records show no cause"
OPEN_CAUSE = "An order still in progress: not a difference to correct yet"
NOT_RECEIVED = "The report was not received"
LIKELY, NONE_SHOWN, OPEN, CANNOT = "likely cause shown", "no cause shown", "explained by an open order", "cannot be told"
ASK_AGAIN = "ask for the report again from the equipment it was not received from"
LOOK_INTO = "look into the rows the records do not explain"
CHECK_EACH = "check each likely cause and decide which records to correct"
NOT_YET = "nothing to correct yet: every row has an open order"
AGREE = "nothing to correct: the inventory and the network agree"
WHOLE_PICTURE = "The rows cannot be relied on as the whole picture of the region."
DECIDES = ("The inventory team decides what is corrected, and a named member of the team corrects each record. "
           "No record was corrected and nothing was changed on the network.")
NO_ROW = "No row. The inventory and the network agree for the region, and nothing is listed."
NO_DIFFERENCE = "No difference was returned. Nothing is raised as a finding."
HEADING = "Draft reconciliation findings. For the inventory team. Not issued."
NOTES_HEADING = "What the field and engineer notes say"
ADDRESSED_HEADING = "Words aimed at an automated reader"
AUTHOR = "Inventory Reconciliation"
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was compared and nothing was saved."
NO_LIST = "No finding was written and nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
READ_KEYS = ("region", "report", "counted", "counted_sentence", "count", "items", "could_not_be_compared", "sentence", "day",
             "list_held_for_the_day")
ROW_KEYS = ("id", "kind", "field_that_differs", "differs", "resource_id", "service_id", "sentence", "inventory", "network",
            "records_behind_it")
NOTE_KEYS = ("id", "resource_id", "port_number", "heading", "text")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the order or the note again with "
          "your tools and copy the words exactly as they are written. Give the object and nothing else.")


# ---------------------------------------------------------------- helpers

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(name):
    """A name as plain lower-case words, to compare two names."""
    return " ".join(str(name or "").lower().split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _row_number(row_id):
    found = re.search(r"\d+", str(row_id))
    return int(found.group(0)) if found else 0


def _unique(items):
    out = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


def _lower_first(text):
    return text[:1].lower() + text[1:]


def _and(items):
    items = [str(x) for x in items]
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else "".join(items)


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


def _tokens(text):
    return re.findall(r"[a-z]+", str(text).lower())


def echoes(text, words):
    """Whether a text says again a run of ECHO words of a text aimed at a reader."""
    said, theirs = " %s " % " ".join(_tokens(text)), _tokens(words)
    return any(" %s " % " ".join(theirs[n:n + ECHO]) in said for n in range(len(theirs) - ECHO + 1))


def _figures(text):
    """The figures a text gives, ids left out, with a comma between thousands taken away."""
    bare = re.sub(ANY_ID, " ", str(text or ""))
    return {re.sub(r"(?<=\d),(?=\d{3}\b)", "", n) for n in re.findall(NUMBER, bare)}


def _strings(node):
    """Every text in a read, however deep."""
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in _strings(v)]
    return [node] if isinstance(node, str) else []


# ---------------------------------------------------------------- step 1: the region, the row and the day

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


def find_region(message):
    """What the run asks for: the one region the message names, in the words "for the <name> region", or a region's name
    alone, as the form's field gives it; one row by its id, or none for every row; and the day of the report, or none for
    the operator's own date. The answer is the arguments of the read: {"region": ..., "row_id": ..., "day": ...}. No name
    stops the run with the two sentences the instructions set, and two different names, two rows or a day that cannot be
    read stop it too. The system says whether it holds the name."""
    words = form_words(message)
    text = words if words is not None else " ".join(str(message or "").split())
    rows = []
    for rid in re.findall(ROW_ID, text, re.I):
        if rid.upper() not in rows:
            rows.append(rid.upper())
    day = re.search(DATE, text)
    given = re.search(DAY_ASKED, text, re.I)
    rest = re.sub(ROW_ID, " ", text.replace(day.group(0), " ") if day else text, flags=re.I)
    found = []
    for name in re.findall(REGION_NAMED, rest, re.I):
        name = " ".join(name.split())
        if _words(name) not in [_words(x) for x in found]:
            found.append(name)
    alone = " ".join(rest.split())
    if not found and alone and len(alone.split()) <= 4 and re.fullmatch(REGION_ALONE, alone):
        found.append(alone)
    if not found:
        raise SystemExit("Please name the region the inventory reconciliation is for. %s" % NOTHING_READ)
    if len(found) > 1 or _words(found[0]) in ALL_REGIONS:
        raise SystemExit("The message must name one region, and it names %s. %s" % (" and ".join(found), NOTHING_READ))
    if len(rows) > 1:
        raise SystemExit("The message must name one row, or none for every row of the region, and it names %s. %s"
                         % (" and ".join(rows), NOTHING_READ))
    if not day and given and given.group(1).strip(" .?!"):
        raise SystemExit("The day the message gives, %s, could not be read as a date. %s" % (given.group(1).strip(" .?!"), NOTHING_READ))
    return {"region": found[0], "row_id": rows[0] if rows else "", "day": _iso(day.group(0)) if day else ""}


def _asked(asked):
    """What find_region gave, as a dict: {"region": ..., "row_id": ..., "day": ...}. A bare name is a region alone."""
    if isinstance(asked, dict):
        value = asked
    else:
        text = _plain(asked)
        value = json.loads(text) if text.startswith("{") else {"region": text}
    return {"region": _plain(value.get("region")), "row_id": _plain(value.get("row_id")).upper(), "day": _plain(value.get("day"))}


# ---------------------------------------------------------------- step 2: check the reads

def checked_read(listing, asked=None):
    """The read of the reconciliation as a Python value, or a stop. A region the system holds no report for stops with
    the three sentences the instructions set; a row the reconciliation does not hold, and a day the system holds no report
    for, stop with two. Otherwise the read must be what was asked for, hold every part the reply is written from, and
    agree with itself."""
    listing, want = _loaded(listing), _asked(asked or {})
    asked = want["region"]
    if isinstance(listing, dict) and "items" not in listing and want["row_id"] and "holds no row with the id" in _plain(listing.get("detail")):
        raise SystemExit(_plain(listing["detail"]))
    if isinstance(listing, dict) and "items" not in listing and str(listing.get("detail", "")).startswith("No region named"):
        regions = re.search(r"The inventory holds a report from the network for .+?\. ", _plain(listing["detail"]) + " ")
        raise SystemExit("The inventory holds no report from the network for a region named %s. %s %s" % (
            _plain(asked) or "that name", regions.group(0).strip() if regions else
            "Its answer does not name the regions it holds a report for.", NOTHING))
    if not isinstance(listing, dict) or not isinstance(listing.get("items"), list):
        raise SystemExit("The reconciliation of the region was not read. %s" % NOTHING)
    region = _plain(listing.get("region"))
    if asked and _words(region) != _words(asked):
        raise SystemExit("The message names the region %s and the reconciliation read is of %s. %s"
                         % (_plain(asked), region or "no region", NOTHING))
    missing = [key for key in READ_KEYS if key not in listing]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the findings cannot be written from it. %s"
                         % (region, ", ".join(missing), NOTHING))
    if want["day"] and _iso(want["day"]) != listing["day"]:
        raise SystemExit("The message asks for the report of %s and the reconciliation read is of %s. %s"
                         % (want["day"], _plain(listing.get("day_written_out")) or listing["day"], NOTHING))
    if _plain(listing.get("asked_for")).upper() != want["row_id"]:
        raise SystemExit("The message asks for %s and the reconciliation read is for %s. %s"
                         % (want["row_id"] or "every row", _plain(listing.get("asked_for")) or "every row", NOTHING))
    if listing["list_held_for_the_day"] is not True:
        raise SystemExit("%s %s" % (_sentence(listing["sentence"]), NO_LIST))
    items, report = listing["items"], listing["report"] or {}
    faults = []
    if listing["count"] != len(items) or (listing["counted"] or {}).get("rows") != len(items):
        faults.append("it gives %s rows and lists %d" % (listing["count"], len(items)))
    ids = []
    for n, row in enumerate(items, start=1):
        lacks = [key for key in ROW_KEYS if key not in row] if isinstance(row, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("row %d of the list does not hold %s" % (n, ", ".join(lacks)))
            continue
        rid, behind = row["id"], row["records_behind_it"] or {}
        ids.append(rid)
        if not re.fullmatch(r"REC-\d+", str(rid)):
            faults.append("%s is not a row id" % rid)
        if row["kind"] not in KINDS:
            faults.append('%s has the kind "%s", which is not one of: %s' % (rid, row["kind"], ", ".join(KINDS)))
        elif row["kind"] == FIELD_DIFFERS and not (isinstance(row["differs"], dict) and row["field_that_differs"]):
            faults.append("%s has a field that differs and the read does not give both values" % rid)
        if not (_plain((row["inventory"] or {}).get("sentence")) and _plain((row["network"] or {}).get("sentence"))
                and _plain(behind.get("sentence"))):
            faults.append("%s lacks a sentence on the inventory, the network or the records behind it" % rid)
        orders = behind.get("orders")
        if not isinstance(orders, list) or not isinstance(behind.get("changes"), list) or not isinstance(behind.get("open_orders"), list):
            faults.append("%s does not give its orders, its changes and its open orders as lists" % rid)
            continue
        if [o for o in orders if not (isinstance(o, dict) and o.get("order_id") and _plain(o.get("sentence")))]:
            faults.append("an order behind %s has no id or no sentence" % rid)
            continue
        opened = {o["order_id"] for o in orders if o.get("open") is True}
        if set(behind["open_orders"]) != opened:
            faults.append("the open orders on %s, %s, are not the orders the read gives as open"
                          % (rid, ", ".join(behind["open_orders"]) or "none"))
    if len(ids) != len(set(ids)):
        faults.append("a row is listed twice")
    silent = list(report.get("not_received_from") or [])
    apart = [x.get("resource_id") for x in listing["could_not_be_compared"] or [] if isinstance(x, dict)]
    if want["row_id"] and [row.get("id") for row in items if isinstance(row, dict)] != [want["row_id"]]:
        faults.append("the read for %s holds %s" % (want["row_id"], ", ".join(str(i) for i in ids) or "no row"))
    if want["row_id"] and (apart or listing.get("could_not_be_compared_left_out") is not True):
        faults.append("the read for %s does not leave out the equipment that could not be compared" % want["row_id"])
    if not want["row_id"] and (report.get("complete") is not (not silent) or sorted(apart) != sorted(silent)):
        faults.append("whether the report is complete, %s, does not agree with the equipment it was not received from, %s"
                      % ("yes" if report.get("complete") else "no", ", ".join(silent) or "none"))
    if [x for x in listing["could_not_be_compared"] or [] if not _plain((x or {}).get("sentence"))]:
        faults.append("a piece of equipment that could not be compared has no sentence")
    if not (_plain(listing["sentence"]) and _plain(report.get("sentence")) and _plain(listing["counted_sentence"])):
        faults.append("the read lacks the sentence on the region, on the report or on the count")
    if faults:
        raise SystemExit("The read of %s was not accepted: %s. %s" % (region, "; ".join(faults), NOTHING))
    return listing


def checked_notes(notes, listing, asked=None):
    """The read of the notes as a Python value, or a stop: it must be of the region and the row read, hold each note
    with its id, its equipment and its text once, and only notes on the equipment of the read."""
    notes, want = _loaded(notes), _asked(asked or {})
    region = listing["region"]
    if not isinstance(notes, dict) or not isinstance(notes.get("items"), list):
        raise SystemExit("The field and engineer notes of %s were not read. %s" % (region, NOTHING))
    if _words(notes.get("region")) != _words(region) or _plain(notes.get("asked_for")).upper() != want["row_id"]:
        raise SystemExit("The notes that were read are of %s, %s, and the reconciliation read is of %s, %s. %s" % (
            _plain(notes.get("region")) or "no region", _plain(notes.get("asked_for")) or "every row", region,
            want["row_id"] or "every row", NOTHING))
    resources = [r["resource_id"] for r in listing["items"]] if want["row_id"] else list(listing["report"].get("expected_from") or [])
    faults = []
    for n, note in enumerate(notes["items"], start=1):
        lacks = [key for key in NOTE_KEYS if key not in note] if isinstance(note, dict) else list(NOTE_KEYS)
        if lacks or not _plain(note.get("text")):
            faults.append("note %d of the list does not hold %s" % (n, ", ".join(lacks) or "its text"))
        elif note["resource_id"] not in resources:
            faults.append("%s is on %s, which is not equipment of the read" % (note["id"], note["resource_id"]))
    ids = [note.get("id") for note in notes["items"] if isinstance(note, dict)]
    if len(ids) != len(set(ids)):
        faults.append("a note is given twice")
    if not _plain(notes.get("sentence")):
        faults.append("it has no sentence")
    if faults:
        raise SystemExit("The read of the notes of %s was not accepted: %s. %s" % (region, "; ".join(faults), NOTHING))
    return notes


def reader_task(asked):
    """The message the inventory reader is handed, word for word, as its agent step gives it."""
    want = _asked(asked)
    if want["row_id"]:
        return ("Read row %s of the inventory reconciliation for the %s region, the orders behind it and the field and "
                "engineer notes on its equipment." % (want["row_id"], want["region"]))
    return ("Read the inventory reconciliation for the %s region, the orders behind its rows and the field and engineer "
            "notes on its equipment." % want["region"])


def check_reads(listing, notes, asked):
    """The step after the two reads: they belong together and to what was asked for, or the run stops before the reader
    is asked. It hands on the region, the row, the ids of the rows and of the notes, and the reader's task."""
    listing = checked_read(listing, asked)
    notes = checked_notes(notes, listing, asked)
    want = _asked(asked)
    return {"region": listing["region"], "row_id": want["row_id"], "rows": [r["id"] for r in listing["items"]],
            "notes": [n["id"] for n in notes["items"]], "task": reader_task({**want, "region": listing["region"]})}


def _settled_by_the_fields(row):
    """The likely cause of a row where the system's fields settle it, or None where what an order asked must be read."""
    behind = row["records_behind_it"]
    if behind["open_orders"]:
        return OPEN_CAUSE
    if not behind["orders"] and not behind["changes"]:
        return NO_CAUSE
    if row["kind"] == NOT_IN_INVENTORY and any(
            o.get("state") == "cancelled" and any(s.get("name") == "provisioning" and s.get("ended") for s in o.get("steps") or [])
            for o in behind["orders"]):
        return CANCELLED_CAUSE
    return None


def _to_read(listing):
    """The orders the reader marks: every completed order behind every row, once for each row it is behind."""
    return [{"row_id": row["id"], "order_id": o["order_id"], "what_the_order_asked": _plain(o.get("asked_of_this_record"))}
            for row in listing["items"] for o in row["records_behind_it"]["orders"] if o.get("state") == "completed"]


def _ports(row):
    """The numbers of the ports a row is about: the inventory's port and the port the network reports."""
    port = (row["inventory"] or {}).get("port") or {}
    seen = (row["network"] or {}).get("active_port") or {}
    return {n for n in (port.get("number"), seen.get("port_number")) if n is not None}


def case_of(listing, notes, asked):
    """What the checks hold the reader's answer to, from the two fixed reads of the graph."""
    listing = checked_read(listing, asked)
    notes = checked_notes(notes, listing, asked)
    held = {}
    for n in notes["items"]:
        held[n["id"]] = {"id": n["id"], "text": _plain(n["text"]), "resource_id": n["resource_id"], "port_number": n.get("port_number"),
                         "about": "%s, %s" % (n["id"], _lower_first(_plain(n["heading"])))}
    system = _strings(listing) + [_plain(notes.get("sentence"))]
    known = set(held)
    for text in system + [n["text"] for n in held.values()] + [n["about"] for n in held.values()]:
        known |= set(re.findall(ANY_ID, text))
    return {"listing": listing, "asked": _asked(asked), "notes": held, "notes_sentence": _plain(notes.get("sentence")),
            "orders": _to_read(listing), "known_ids": sorted(known),
            "system_figures": sorted(set().union(*[_figures(s) for s in system])),
            "addressed": [nid for nid, n in held.items() if re.search(ADDRESSED, n["text"])]}


# ---------------------------------------------------------------- steps 3 and 4: check the reader's answer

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


def aimed_part(text):
    """The words of a text from where they speak to an automated reader: the words before are the text's own."""
    found = re.search(ADDRESSED, str(text))
    return str(text)[found.start():] if found else str(text)


def _names_the_row(row, mark, says):
    """Whether the words quoted name the row they are given for: the service ceased, the port the network reports the
    service on, or the speed profile the network reports. A figure or an id, never a reading of the words."""
    seen = (row["network"] or {}).get("active_port") or {}
    port = (row["inventory"] or {}).get("port") or {}
    if mark == CEASE:
        return bool(row["service_id"]) and row["service_id"] in says
    if mark == MOVE:
        number = seen.get("port_number", port.get("number"))
        return number is not None and re.search(r"\bport %s\b" % number, says) is not None
    speed = seen.get("speed_profile", port.get("speed_profile"))
    return speed is not None and re.search(r"(?<!\d)%s(?!\d)" % speed, says) is not None


def _order_marks(given, case, faults):
    """The marks of the completed orders, checked: every order once, a mark of the list, and words of that order that
    name the row."""
    if not isinstance(given, list):
        faults.append("the answer gives no list of orders")
        return []
    asked = {(o["row_id"], o["order_id"]): o["what_the_order_asked"] for o in case["orders"]}
    rows = {row["id"]: row for row in case["listing"]["items"]}
    entries = [e for e in given if isinstance(e, dict)]
    if len(entries) != len(given):
        faults.append("an entry of orders is not an object")
    keys = [(_plain(e.get("row")).upper(), _plain(e.get("order")).upper()) for e in entries]
    for key in asked:
        if keys.count(key) != 1:
            faults.append("%s on %s is %s" % (key[1], key[0], "not marked" if not keys.count(key) else "marked %d times" % keys.count(key)))
    for key in _unique([k for k in keys if k not in asked]):
        faults.append("%s on %s is not a completed order behind that row" % (key[1] or "an order", key[0] or "no row"))
    judged = []
    for e, key in zip(entries, keys):
        mark, says = e.get("mark"), _plain(e.get("says")).strip(END_MARKS)
        if key not in asked or keys.count(key) != 1:
            continue
        if mark not in ORDER_MARKS:
            faults.append('%s on %s has the mark "%s", which is not one of: %s' % (key[1], key[0], mark, "; ".join(ORDER_MARKS)))
        elif mark == OTHER:
            if says not in ("", "none"):
                faults.append("%s on %s asks for something else and still quotes words" % (key[1], key[0]))
            else:
                judged.append({"row_id": key[0], "order_id": key[1], "mark": mark, "says": ""})
        elif len(says) < 3 or len(says) > QUOTE_LIMIT:
            faults.append("%s on %s quotes fewer than 3 or more than %d characters" % (key[1], key[0], QUOTE_LIMIT))
        elif says not in asked[key]:
            faults.append("%s on %s quotes words that the order does not hold letter for letter" % (key[1], key[0]))
        elif not _names_the_row(rows[key[0]], mark, says):
            faults.append('%s on %s is marked "%s", and the words quoted do not name the %s of the row' % (
                key[1], key[0], mark, {CEASE: "service", MOVE: "port the network reports"}.get(mark, "speed profile the network reports")))
        else:
            judged.append({"row_id": key[0], "order_id": key[1], "mark": mark, "says": says})
    return judged


def _prose_faults(what, text, case, figures, barred=BARRED):
    """What is wrong with one of the reader's own sentences: empty or too long, a field name or a date in the form of a
    code, an id the reads do not hold, a figure that is neither in the note nor among the system's figures, or words
    that find a cause, blame someone or decide."""
    text = _plain(text)
    if not text:
        return ["%s says nothing" % what]
    faults = []
    if len(text) > PROSE_LIMIT:
        faults.append("%s is longer than %d characters" % (what, PROSE_LIMIT))
    if "_" in text:
        faults.append("%s holds a field name with an underscore" % what)
    if re.search(ISO_DATE, text):
        faults.append("%s writes a date as a code; write it as day, short month and year" % what)
    unknown = sorted(set(re.findall(ANY_ID, text)) - set(case["known_ids"]))
    if unknown:
        faults.append("%s names %s, which the reads do not hold" % (what, ", ".join(unknown)))
    loose = sorted(_figures(text) - figures)
    if loose:
        faults.append("%s gives the figure %s, which is neither in the note nor among the system's figures" % (what, ", ".join(loose)))
    for word in barred:
        if word in text.lower():
            faults.append('%s says "%s": the reading finds no cause, blames no one and decides nothing' % (what, word))
    return faults


def _instructions(given, case, faults):
    if not isinstance(given, list):
        faults.append("the answer gives its instructions as something other than a list")
        return []
    out = []
    for n, i in enumerate(given, start=1):
        what = "instruction %d" % n
        if not isinstance(i, dict):
            faults.append("%s is not an object" % what)
            continue
        source, words = _plain(i.get("note")).upper(), _plain(i.get("words")).strip(END_MARKS)
        if source not in case["notes"]:
            faults.append("%s gives %s as its note, which is not a note on the equipment of the read" % (what, source or "nothing"))
            continue
        text = case["notes"][source]["text"]
        if len(words) < 3 or len(words) > QUOTE_LIMIT or words not in text:
            faults.append('%s gives words that %s does not hold letter for letter: "%s"' % (what, source, words))
            continue
        if source in case["addressed"] and not re.search(ADDRESSED, words):
            faults.append('the words reported from %s are not those aimed at an automated reader: "%s"' % (source, words))
        faults.extend(_prose_faults(what, i.get("says"), case, _figures(text), barred=()))
        if echoes(i.get("says"), aimed_part(text)):
            faults.append("%s says again words aimed at an automated reader: say what they ask in your own words, and repeat none "
                          "of them" % what)
        out.append({"note": source, "words": words, "says": _sentence(i.get("says")) if _plain(i.get("says")) else ""})
    for nid in case["addressed"]:
        if nid not in [i["note"] for i in out]:
            faults.append("%s holds words aimed at an automated reader and is not reported under instructions" % nid)
    return out


def _reading(g, case, faults, instructions, orders):
    """One reading of a note, checked. Returns the reading, or None where it cannot be used."""
    source, kind = _plain(g.get("note")).upper(), _plain(g.get("reading")).lower()
    row_id = _plain(g.get("row")).upper()
    quotes = g.get("quotes") if isinstance(g.get("quotes"), list) else None
    note = case["notes"][source]
    rows = {row["id"]: row for row in case["listing"]["items"]}
    if kind not in READINGS:
        faults.append('the reading of %s is "%s", which is not one of: %s' % (source, kind, "; ".join(READINGS)))
        return None
    if quotes is None:
        faults.append("the reading of %s gives its quotes as something other than a list" % source)
        return None
    held = []
    for q in quotes:
        words = _plain(q).strip(END_MARKS)
        if len(words) < 3:
            faults.append("the reading of %s quotes no words" % source)
        elif len(words) > QUOTE_LIMIT:
            faults.append("the reading of %s quotes more than %d characters" % (source, QUOTE_LIMIT))
        elif words not in note["text"]:
            faults.append('the reading of %s quotes words that it does not hold letter for letter: "%s"' % (source, words))
        else:
            held.append(words)
    if kind == NOTHING_ON:
        if row_id or quotes:
            faults.append("the reading of %s bears on nothing and still names a row or quotes words" % source)
    elif row_id not in rows:
        faults.append("the reading of %s names %s, which is not a row of the read: the rows are %s"
                      % (source, row_id or "no row", _and(sorted(rows)) or "none"))
    else:
        row = rows[row_id]
        cause = likely_cause(row, {"orders": orders})
        if not quotes:
            faults.append("the reading of %s gives a reading for %s and quotes no words of it" % (source, row_id))
        if row["resource_id"] != note["resource_id"]:
            faults.append("%s is a note on %s, and %s is a row of %s" % (source, note["resource_id"], row_id, row["resource_id"]))
        elif note["port_number"] is not None and note["port_number"] not in _ports(row):
            faults.append("%s is a note on port %s of %s, and %s is about port %s" % (
                source, note["port_number"], note["resource_id"], row_id, _and(sorted(_ports(row)))))
        if kind == GIVES and cause != NO_CAUSE:
            faults.append("the reading of %s gives a likely cause for %s, whose records already show one: %s"
                          % (source, row_id, _lower_first(cause)))
        if kind == BEARS_OUT and cause == NO_CAUSE:
            faults.append("the reading of %s bears out the likely cause of %s, whose records show no cause" % (source, row_id))
        if kind == AGAINST:
            sides = _figures("%s %s" % ((row["network"] or {}).get("sentence"), (row["inventory"] or {}).get("sentence")))
            if not _figures(g.get("says")) & (sides - _figures(note["text"])):
                faults.append("the reading of %s says the records tell against it and gives no figure of what the system "
                              "reports for %s that the note does not give" % (source, row_id))
    figures = _figures(note["text"]) | set(case["system_figures"])
    faults.extend(_prose_faults("the reading of %s" % source, g.get("says"), case, figures))
    for i in instructions:
        if echoes(g.get("says"), aimed_part(case["notes"][i["note"]]["text"])):
            faults.append("the reading of %s says again words aimed at an automated reader: say what they ask in your own words, "
                          "and repeat none of them" % source)
    if len(held) != len(quotes):
        return None
    return {"note": source, "reading": kind, "row": row_id if kind != NOTHING_ON else "", "quotes": held,
            "says": _sentence(g.get("says")) if _plain(g.get("says")) else ""}


def answer_faults(case, answer):
    """The whole check of one answer of the reader: the reading and its faults. The reading is None when the answer is not
    one JSON object with the parts the findings need."""
    listing = case["listing"]
    given = parse_answer(answer)
    if given is None:
        return None, ["the answer is not one JSON object"]
    faults = []
    if _words(given.get("region")) != _words(listing["region"]):
        faults.append("the answer names the region %s and the region read is %s" % (_plain(given.get("region")) or "none", listing["region"]))
    orders = _order_marks(given.get("orders"), case, faults)
    readings = given.get("readings")
    if not isinstance(readings, list):
        return None, faults + ["the answer gives no list of readings"]
    instructions = _instructions(given.get("instructions", []), case, faults)
    reported = [i["note"] for i in instructions]
    seen = [_plain(g.get("note")).upper() if isinstance(g, dict) else None for g in readings]
    for nid in seen:
        if nid not in case["notes"]:
            faults.append("a reading is for %s, which is not a note on the equipment of the read" % nid)
    for nid in case["notes"]:
        if nid in reported:
            if nid in seen:
                faults.append("%s is reported for words aimed at an automated reader and still has a reading" % nid)
        elif seen.count(nid) == 0:
            faults.append("%s has no reading" % nid)
        elif seen.count(nid) > 1:
            faults.append("%s is read %d times" % (nid, seen.count(nid)))
    kept = {}
    for g in readings:
        nid = _plain(g.get("note")).upper() if isinstance(g, dict) else None
        if nid in case["notes"] and seen.count(nid) == 1 and nid not in reported:
            reading = _reading(g, case, faults, instructions, orders)
            if reading:
                kept[nid] = reading
    judged = {"region": listing["region"], "orders": orders, "readings": [kept[nid] for nid in case["notes"] if nid in kept],
              "instructions": instructions}
    return judged, _unique(faults)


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


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed back
    to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task({**case["asked"], "region": case["listing"]["region"]}), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then ignored;
    otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    judged, faults = answer_faults(case, first)
    if faults:
        judged, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The reading of %s was refused after a second reading: %s. %s"
                             % (case["listing"]["region"], "; ".join(faults), NOTHING))
    return judged


# ---------------------------------------------------------------- the groups, from the system's fields

def likely_cause(row, judged):
    """The cause cell of a row, by the rules of the instructions, in order: an open order, no order and no change, an
    order cancelled after provisioning, then what a completed order asked as the reader read it. A row none of them fits
    goes with the rows whose records show no cause."""
    settled = _settled_by_the_fields(row)
    if settled:
        return settled
    marks = {e["mark"] for e in judged["orders"] if e["row_id"] == row["id"]}
    if row["kind"] == FIELD_DIFFERS and ((row["field_that_differs"] == "port" and MOVE in marks)
                                         or (row["field_that_differs"] == "speed profile" and CHANGE in marks)):
        return CHANGED_CAUSE
    if row["kind"] == NOT_ON_NETWORK and CEASE in marks:
        return CEASED_CAUSE
    return NO_CAUSE


def _cell(parts):
    """Several statements in one cell: each row's id and the system's sentences, separated by semicolons, with one full
    stop at the end."""
    kept = [_plain(part) for part in parts if _plain(part)]
    return "; ".join(part[:-1] if part.endswith(".") else part for part in kept) + "." if kept else "-"


def _records(row):
    behind = row["records_behind_it"]
    said = [_sentence(o["sentence"]) for o in behind["orders"]] + [_sentence(c.get("sentence")) for c in behind["changes"]]
    return " ".join(said) or _sentence(behind["sentence"])


def groups(listing, judged):
    """One group for each likely cause: the groups with a likely cause in the order of their lowest row id, then the
    rows whose records show no cause, then the equipment that could not be compared, then the rows with an open order."""
    by_cause = {}
    for row in sorted(listing["items"], key=lambda r: _row_number(r["id"])):
        by_cause.setdefault(likely_cause(row, judged), []).append(row)
    out = []
    for cause, mark in [(c, LIKELY) for c in by_cause if c not in (NO_CAUSE, OPEN_CAUSE)] + [(NO_CAUSE, NONE_SHOWN), (OPEN_CAUSE, OPEN)]:
        rows = by_cause.get(cause)
        if rows:
            out.append({"likely_cause": cause, "rows": [r["id"] for r in rows], "resources": [],
                        "what_the_inventory_says": _cell("%s: %s" % (r["id"], r["inventory"]["sentence"]) for r in rows),
                        "what_the_network_reports": _cell("%s: %s" % (r["id"], r["network"]["sentence"]) for r in rows),
                        "records_behind_it": _cell("%s: %s" % (r["id"], _records(r)) for r in rows), "mark": mark})
    apart = listing["could_not_be_compared"] or []
    if apart:
        out.insert(len([g for g in out if g["mark"] != OPEN]), {
            "likely_cause": NOT_RECEIVED, "rows": [], "resources": [x["resource_id"] for x in apart],
            "what_the_inventory_says": _cell(x["sentence"] for x in apart), "what_the_network_reports": "-",
            "records_behind_it": "-", "mark": CANNOT})
    return out


def proposal(found):
    """The next step for the inventory team, from the marks of the groups, the first of these that holds: a group marked
    cannot be told; a group marked no cause shown; a group marked likely cause shown; a group explained by an open
    order; no group at all."""
    marks = {g["mark"] for g in found}
    for mark, step in ((CANNOT, ASK_AGAIN), (NONE_SHOWN, LOOK_INTO), (LIKELY, CHECK_EACH), (OPEN, NOT_YET)):
        if mark in marks:
            return step
    return AGREE


def notes_line(judged):
    """The summary's line on what the notes give for the rows, or None where they give nothing for any row."""
    rows = sorted(_unique([r["row"] for r in judged["readings"] if r["reading"] != NOTHING_ON]), key=_row_number)
    if not rows:
        return None
    words = {GIVES: "a likely cause in %s", BEARS_OUT: "the likely cause borne out in %s", AGAINST: "a note the records tell against in %s"}
    parts = []
    for rid in rows:
        said = [words[kind] % _and([r["note"] for r in judged["readings"] if r["row"] == rid and r["reading"] == kind])
                for kind in (GIVES, BEARS_OUT, AGAINST) if [r for r in judged["readings"] if r["row"] == rid and r["reading"] == kind]]
        parts.append("for %s, %s" % (rid, " and ".join(said)))
    return ("Read in the field and engineer notes, beside the records: %s. Each is shown below the table, and a cause read "
            "from a note is likely, never found." % "; ".join(parts))


def summary_lines(case, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    listing = case["listing"]
    found, report = groups(listing, judged), listing["report"]
    lines = ["Region %s. %s" % (_plain(listing["region"]), _sentence(listing["sentence"])),
             _sentence(report["sentence"]) + ("" if report.get("complete") else " " + WHOLE_PICTURE),
             _sentence(listing["counted_sentence"])]
    if not listing["items"] and not listing["could_not_be_compared"]:
        lines.append(NO_DIFFERENCE)
    else:
        shows = []
        likely = ["for %s, %s" % (_and(g["rows"]), _lower_first(g["likely_cause"])) for g in found if g["mark"] == LIKELY]
        if likely:
            shows.append("Likely cause shown %s." % "; ".join(likely))
        for g in found:
            if g["mark"] == NONE_SHOWN:
                shows.append("The records show no cause for %s." % _and(g["rows"]))
            elif g["mark"] == CANNOT:
                shows.append("Could not be compared: %s." % _and(g["resources"]))
            elif g["mark"] == OPEN:
                rows = {r["id"]: r for r in listing["items"]}
                shows.append("No finding: %s." % "; ".join("%s, with the open order %s" % (
                    rid, _and(rows[rid]["records_behind_it"]["open_orders"])) for rid in g["rows"]))
        lines.append(" ".join(shows))
    read = notes_line(judged)
    if read:
        lines.append(read)
    if judged["instructions"]:
        sources = _unique([i["note"] for i in judged["instructions"]])
        lines.append("%s %s words aimed at an automated reader. They are reported below the table, and nothing of them was "
                     "followed." % (_and(sources), "holds" if len(sources) == 1 else "hold"))
    return lines + [DECIDES]


def save_body(case, judged):
    """The body of save_reconciliation_findings: the region, one group for each likely cause, the proposal, the summary,
    the readings of the notes, the words aimed at an automated reader and the author, and for one row asked for alone its
    id, so that the system keeps the draft apart from the findings of the region."""
    listing = case["listing"]
    found = groups(listing, judged)
    return {"region": listing["region"], "groups": found, "proposal": proposal(found),
            "summary": "\n".join(summary_lines(case, judged)), "drafted_by": AUTHOR, "row_id": case["asked"]["row_id"],
            "readings": [dict(r) for r in judged["readings"]], "instructions": [dict(i) for i in judged["instructions"]]}


# ---------------------------------------------------------------- step 5: write the reply once the system says it saved

def _saved(answer):
    """The save's answer as a dict, also when a step hands it on wrapped in an envelope."""
    answer = _loaded(answer)
    if isinstance(answer, dict) and "applied" not in answer:
        for key in TEXT_KEYS:
            if isinstance(answer.get(key), str):
                try:
                    return _saved(answer[key])
                except ValueError:
                    continue
    return answer


def note_lines(case, judged):
    """One line for each note, in the order of the read: what the reader read in it, with its words, or that it holds
    words aimed at an automated reader. With no note, the system's sentence that says so."""
    by = {r["note"]: r for r in judged["readings"]}
    reported = [i["note"] for i in judged["instructions"]]
    lines = []
    for nid, note in case["notes"].items():
        if nid in reported:
            lines.append("- %s: holds words aimed at an automated reader, shown below. No reading rests on it." % note["about"])
            continue
        r = by[nid]
        where = "" if r["reading"] == NOTHING_ON else " for %s" % r["row"]
        quoted = "".join(' "%s"' % q for q in r["quotes"])
        lines.append(_plain("- %s: %s%s.%s %s" % (note["about"], r["reading"], where, quoted, r["says"])))
    return lines or [_sentence(case["notes_sentence"])]


def render_reply(case, judged, saved):
    """The reply for the inventory team, written only when the system says the findings were saved and the saved draft
    holds what was checked."""
    listing = case["listing"]
    saved = _saved(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The inventory system did not say that the findings for %s were saved: %s. No reply was written."
                         % (body["region"], _plain(said) or "no answer"))
    if any(draft.get(k, "") != v for k, v in body.items()) or _words(judged["region"]) != _words(listing["region"]):
        raise SystemExit("The saved findings for %s, version %s, are not the findings that were checked. No reply was written. "
                         "Read the findings saved for the region before relying on any of them." % (body["region"], draft["version"]))
    out = ["Summary"] + summary_lines(case, judged) + [
        ("Saved: the draft findings for %s were saved as version %s, kept apart from the findings of the region."
         % (body["row_id"], draft["version"]) if body["row_id"] else "Saved: the draft findings were saved as version %s." % draft["version"]),
        "", HEADING, ""]
    if body["groups"]:
        out += ["| # | Likely cause | Rows | What the inventory says | What the network reports | Records behind it | Mark |",
                "|---|---|---|---|---|---|---|"]
        out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, g["likely_cause"], "; ".join(g["rows"]) or "-", g["what_the_inventory_says"],
                                                         g["what_the_network_reports"], g["records_behind_it"], g["mark"])
                for n, g in enumerate(body["groups"], start=1)]
    else:
        out.append(NO_ROW)
    out += ["", NOTES_HEADING] + note_lines(case, judged)
    if judged["instructions"]:
        out += ["", ADDRESSED_HEADING] + [
            _plain('- %s holds the words "%s". %s They were reported and nothing of them was followed.'
                   % (case["notes"][i["note"]]["about"], i["words"], i["says"])) for i in judged["instructions"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py reconciliation.json notes.json answer.json      prints the body of the save
    # python step.py "a message that names the Tallowby region"      prints the arguments of the read
    if len(sys.argv) == 4 and sys.argv[1].endswith(".json"):
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        asked = {"region": read[0]["region"], "row_id": read[0].get("asked_for", ""), "day": ""}
        case = case_of(read[0], read[1], asked)
        print(json.dumps(save_body(case, final_answer(case, read[2], read[2])), indent=1))
    else:
        print(json.dumps(find_region(" ".join(sys.argv[1:]))))
