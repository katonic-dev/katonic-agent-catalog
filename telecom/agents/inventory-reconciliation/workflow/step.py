"""Inventory Reconciliation, the code steps of the workflow. Plain Python, standard library only.

The operator's inventory system already does nearly all of this job. One read of a region's reconciliation gives the
report taken from the network and whether it is complete, the count of each kind of row, every row with what the
inventory holds and what the network reports, and behind each row the orders that touched the record (each with its
state, its steps and what the inventory's own log holds of it), the changes carried out on the equipment and the
orders still open. Each comes with the system's own sentence. So code groups the rows, writes every cell and every
line of the summary from those fields, and no model writes any of it.

What only a reader can give is one thing: what a completed order asked of the record, which the order holds in its
own words. Whether it asked to cease the service, to move it to another port, or to change its plan or its speed
decides whether a row's likely cause is shown. The model step answers that, order by order, by choosing a mark from
a closed list and quoting the order's own words. Code holds every quote to the order it is said to come from.

find_region(message)                        the region, one row or none, and the day, as the arguments of the read
prepare(listing, asked)                     checks the read and builds the question the model answers
check_answer(listing, answer, asked)        holds the model's answer to what was read, or stops
save_body(listing, judged, asked)           the body of save_reconciliation_findings
render_reply(listing, judged, saved, asked) the reply, in the shape the agent's instructions set

listing is what get_inventory_reconciliation returns, called with the arguments find_region gives; asked is what
find_region gives, as JSON text or as a dict; saved is what save_reconciliation_findings returns. With a row's id the
read holds that one row as the region's reconciliation gives it, and every function below groups it by the same rules
as for the whole region. A function that cannot go on stops with plain sentences (SystemExit), and the step after it
does not run.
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
NOT_ON_NETWORK = "in the inventory, not on the network"
NOT_IN_INVENTORY = "on the network, not in the inventory"
FIELD_DIFFERS = "both, with a field that differs"
KINDS = (NOT_ON_NETWORK, NOT_IN_INVENTORY, FIELD_DIFFERS)
CEASE, MOVE, CHANGE, OTHER = ("asks to cease the service", "asks to move the service to another port",
                              "asks to change the plan or the speed", "asks for something else")
ORDER_MARKS = (CEASE, MOVE, CHANGE, OTHER)
QUOTE_LIMIT = 200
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
AUTHOR = "Inventory Reconciliation (workflow form)"
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was compared and nothing was saved."
NO_LIST = "No finding was written and nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
READ_KEYS = ("region", "report", "counted", "counted_sentence", "count", "items", "could_not_be_compared", "sentence", "day",
             "list_held_for_the_day")
ROW_KEYS = ("id", "kind", "field_that_differs", "differs", "resource_id", "service_id", "sentence", "inventory", "network",
            "records_behind_it")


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
    """The completed orders the model reads: those behind a row whose likely cause the fields do not settle."""
    out = []
    for row in listing["items"]:
        if _settled_by_the_fields(row) is None:
            out += [{"row_id": row["id"], "order_id": o["order_id"], "what_the_order_asked": _plain(o.get("asked_of_this_record"))}
                    for o in row["records_behind_it"]["orders"] if o.get("state") == "completed"]
    return out


def prepare(listing, asked=None):
    """Check the read, then build what the model is given: for each completed order behind a row whose likely cause
    the fields do not settle, the row's id, the order's id and what the order asked of the record, in its own words.
    It is given nothing else: every cell is written by code from the system's fields."""
    listing = checked_read(listing, asked)
    return {"region": listing["region"], "orders": _to_read(listing)}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "orders" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("orders"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list orders. %s" % NOTHING)
    return answer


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


def check_answer(listing, answer, asked=None):
    """Hold the model's answer to what was read: every order it was given is marked once, every mark is one of its
    list, and the words quoted for an order are in what that order asked, letter for letter, and name the row. Any
    fault stops the run."""
    listing = checked_read(listing, asked)
    answer = parse_answer(answer)
    asked = {(o["row_id"], o["order_id"]): o["what_the_order_asked"] for o in _to_read(listing)}
    rows = {row["id"]: row for row in listing["items"]}
    faults = []
    if _words(answer.get("region")) != _words(listing["region"]):
        faults.append("it names the region %s and the region read is %s" % (answer.get("region"), listing["region"]))
    entries = [e for e in answer["orders"] if isinstance(e, dict)]
    if len(entries) != len(answer["orders"]):
        faults.append("an entry of orders is not an object")
    given = [(e.get("row_id"), e.get("order_id")) for e in entries]
    for key in asked:
        if given.count(key) != 1:
            faults.append("%s on %s is %s" % (key[1], key[0], "missing" if not given.count(key) else "given %d times" % given.count(key)))
    for key in sorted({(str(a), str(b)) for a, b in given if (a, b) not in asked}):
        faults.append("%s on %s is not an order the model was given" % (key[1], key[0]))
    judged = []
    for e in entries:
        key, mark, says = (e.get("row_id"), e.get("order_id")), e.get("mark"), _plain(e.get("says"))
        if key not in asked:
            continue
        if mark not in ORDER_MARKS:
            faults.append('%s on %s has the mark "%s", which is not one of: %s' % (key[1], key[0], mark, ", ".join(ORDER_MARKS)))
        elif mark == OTHER:
            if says not in ("", "none"):
                faults.append("%s on %s asks for something else and still quotes words" % (key[1], key[0]))
            else:
                judged.append({"row_id": key[0], "order_id": key[1], "mark": mark, "says": ""})
        elif len(says) < 3 or len(says) > QUOTE_LIMIT:
            faults.append("%s on %s quotes fewer than 3 or more than %d characters" % (key[1], key[0], QUOTE_LIMIT))
        elif says not in asked[key]:
            faults.append("%s on %s quotes words that the order does not hold word for word" % (key[1], key[0]))
        elif not _names_the_row(rows[key[0]], mark, says):
            faults.append('%s on %s is marked "%s", and the words quoted do not name the %s of the row' % (
                key[1], key[0], mark, {CEASE: "service", MOVE: "port the network reports"}.get(mark, "speed profile the network reports")))
        else:
            judged.append({"row_id": key[0], "order_id": key[1], "mark": mark, "says": says})
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"region": listing["region"], "orders": judged}


# ---------------------------------------------------------------- the groups, from the system's fields

def likely_cause(row, judged):
    """The cause cell of a row, by the rules of the instructions, in order: an open order, no order and no change, an
    order cancelled after provisioning, then what a completed order asked as the model read it. A row none of them fits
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


def _lower_first(text):
    return text[:1].lower() + text[1:]


def _and(items):
    items = [str(x) for x in items]
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else "".join(items)


def summary_lines(listing, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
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
    return lines + [DECIDES]


def save_body(listing, judged, asked=None):
    """The body of save_reconciliation_findings: the region, one group for each likely cause, the proposal and the
    summary, and for one row asked for alone its id, so that the system keeps the draft apart from the findings of the
    region."""
    listing = checked_read(listing, asked)
    found = groups(listing, judged)
    return {"region": listing["region"], "groups": found, "proposal": proposal(found),
            "summary": "\n".join(summary_lines(listing, judged)), "drafted_by": AUTHOR, "row_id": _asked(asked or {})["row_id"]}


def render_reply(listing, judged, saved, asked=None):
    """The reply in the shape the instructions set, written only when the system says the draft that was checked was saved."""
    listing, saved = checked_read(listing, asked), _loaded(saved)
    body = save_body(listing, judged, asked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The inventory system did not say that the findings for %s were saved. No reply was written." % body["region"])
    if any(draft.get(k, "") != v for k, v in body.items()) or _words(judged["region"]) != _words(listing["region"]):
        raise SystemExit("The saved findings for %s, version %s, are not the findings that were checked. No reply was written. "
                         "Read the findings saved for the region before relying on any of them." % (body["region"], draft["version"]))
    out = ["Summary"] + summary_lines(listing, judged) + [
        ("Saved: the draft findings for %s were saved as version %s, kept apart from the findings of the region."
         % (body["row_id"], draft["version"]) if body["row_id"] else "Saved: the draft findings were saved as version %s." % draft["version"]),
        "", "Draft reconciliation findings. For the inventory team. Not issued.", ""]
    if body["groups"]:
        out += ["| # | Likely cause | Rows | What the inventory says | What the network reports | Records behind it | Mark |",
                "|---|---|---|---|---|---|---|"]
        out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, g["likely_cause"], "; ".join(g["rows"]) or "-", g["what_the_inventory_says"],
                                                         g["what_the_network_reports"], g["records_behind_it"], g["mark"])
                for n, g in enumerate(body["groups"], start=1)]
    else:
        out.append(NO_ROW)
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py reconciliation.json answer.json      prints the body of the save
    # python step.py "a message that names the Tallowby region"   prints the arguments of the read
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
    else:
        print(json.dumps(find_region(" ".join(sys.argv[1:]))))
