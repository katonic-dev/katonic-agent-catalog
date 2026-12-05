"""Order Fallout, the code steps of the workflow. Plain Python, standard library only.

The operator's orders system does every count of this job. One read of the morning's list gives every order the clock
counts as stopped and every order near its limit, each whole: its steps with the message each left, the clock with the
system's words and its sentence, what the inventory holds for the service, the equipment and the port the order names
(with whether the inventory holds the service on the port the order names), and any porting request that holds the
order's number. Where an order stopped, and why, follows from those records by the rules of the agent's instructions,
and each rule is a fixed pattern over those fields. What the system does not do is read a step's message. Only one
reading needs that: whether the message says the order waits for the customer. That is the one judgement of this job,
and the model step gives it, only for the stopped orders whose open step left a message. Code writes every row, the
summary, the body of the save and the reply.

find_the_list(message)                          what the run asks for: one order or the whole list, and the day, or a stop
checked_read(listing, asked)                    the read of the list, or a stop
prepare(listing, asked)                         the question for the model: each stopped order's open step and its message
check_answer(listing, answer, asked)            the model's answer held to the messages, or a stop
save_body(listing, judged, asked)               the body of save_fallout_list
render_reply(listing, judged, saved, asked)     the reply, in the shape the agent's instructions set

listing is what list_stopped_orders returns, called with the arguments find_the_list gives; asked is what find_the_list
gives, as JSON text or as a dict; answer is the model's JSON and saved what save_fallout_list returns. With an order's id
the read holds that one order, and every function below writes its row by the same rules as for the whole list. A
function that cannot go on stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re

WHOLE_LIST = "this morning's stopped orders"
ASKED_FOR = r"\bfallout\s+list\b|\bstopped\s+orders\b"
ORDER_ID = r"\bORD-\d+\b"
DATE = r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}\b"
DAY_ASKED = r"\bmorning\s+of\b(.*)$"
HELD_CHANGE = r"\b(?:retry|cancel|assign|free\s+(?:a|the)\s+port|tell\s+the\s+customer)\b"
WAITS, SAYS_NOT = "waits for the customer", "does not say so"
ANSWER_MARKS = (WAITS, SAYS_NOT)
STOPPED, SAME_CAUSE, NOT_STATED, DISAGREE = "stopped", "stopped, same cause", "not stated", "disagree"
WAITING, ON_TIME = "waiting for the customer", "on the allowed time"
MARKS = (STOPPED, SAME_CAUSE, NOT_STATED, DISAGREE, WAITING, ON_TIME)
SETTLE_FIRST = "settle the records that disagree before any retry"
LOOK_FIRST = "look first at the steps the records do not explain"
WORK_THROUGH = "work through the proposed fixes, one row at a time"
NOTHING_TO_FIX = "nothing to fix: the orders listed wait for the customer or are on the allowed time"
AUTHOR = "Order Fallout (workflow form)"
DECIDES = ("The order desk decides and makes each fix. A fix in this list is proposed, not made. No step was retried, no order "
           "was changed and no customer was told.")
CLOCK_READS_NOT = "The clock counts the order as stopped and does not read the message. Waiting for the customer is not a fault to fix."
NOT_SHOWN = "The records do not show why."
NEITHER = "Neither is chosen."
NO_MESSAGE = "The step left no message."
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was saved."
NO_LIST = "No fallout list was written and nothing was saved."
NOT_LISTED = "The order is not stopped and not near its limit, so no fallout row was written and nothing was saved."
NOT_HELD = "The orders system holds no order with the id %s. Nothing else was read and nothing was saved."
STATE_WORDS = {"acknowledged": "acknowledged", "rejected": "rejected", "pending": "pending", "held": "held",
               "inProgress": "in progress", "cancelled": "cancelled", "completed": "completed", "failed": "failed"}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READ_KEYS = ("counted_to", "day", "list_held_for_the_day", "stopped_count", "near_the_limit_count", "sentence", "stopped",
             "near_the_limit")
ORDER_KEYS = ("id", "state", "touches", "steps", "added_by_the_operator")
CLOCK_KEYS = ("step", "started", "stopped", "near_the_limit", "time_without_progress", "sentence")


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
    """Words of a record between quotation marks, closed as a sentence: "No signal on port 3." or "the port"."""
    text = _plain(text)
    return '"%s"' % text if text[-1:] in ".!?" else '"%s".' % text


def _and(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def when(iso):
    """2026-11-26T09:00 as 26 Nov 2026 at 09:00."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s at %s" % (int(day), MONTHS[int(month) - 1], year, str(iso)[11:16])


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
    """The words of the form's fields where the run was started from the form and not from a typed message. The Work Room
    gives the form as JSON text, such as {"preset": null, "order_id": "ORD-4401", "day": "", "sources": []}: only a field
    that holds text or a number is a word of the form. None for a typed message."""
    text = " ".join(str(message or "").split())
    if not text.startswith("{"):
        return None
    try:
        form, end = json.JSONDecoder().raw_decode(text)
    except ValueError:
        return None
    if not isinstance(form, dict):
        return None
    values = [str(v) for v in form.values() if isinstance(v, (str, int, float)) and not isinstance(v, bool)] + [text[end:]]
    return " ".join(" ".join(values).split())


def find_the_list(message):
    """What the run asks for: one order by its id, or none for the whole morning's list, and the day of the list, or none
    for the operator's own date. A typed message must ask for the fallout list or the stopped orders. A message that asks
    for a change held for the order desk, names two orders or gives a day that cannot be read stops the run before any
    read. The answer is the arguments of the read: {"order_id": ..., "day": ...}."""
    words = form_words(message)
    text = words if words is not None else " ".join(str(message or "").split())
    if re.search(HELD_CHANGE, text, re.I):
        raise SystemExit("Cannot retry a step, cancel or change an order, assign or free a port, or tell a customer anything. This "
                         "workflow prepares the draft fallout list and the order desk decides and makes each fix. %s" % NOTHING_READ)
    named = []
    for found in re.findall(ORDER_ID, text, re.I):
        if found.upper() not in named:
            named.append(found.upper())
    if len(named) > 1:
        raise SystemExit("The message must name one order, or none for the whole morning's list, and it names %s. %s"
                         % (_and(named), NOTHING_READ))
    if words is None and not re.search(ASKED_FOR, text, re.I):
        raise SystemExit("Please ask for the morning's fallout list, for example: Prepare the fallout list for %s. %s"
                         % (WHOLE_LIST, NOTHING_READ))
    day = re.search(DATE, text)
    given = re.search(DAY_ASKED, text, re.I)
    if not day and given and given.group(1).strip(" .?!"):
        raise SystemExit("The day the message gives, %s, could not be read as a date. %s" % (given.group(1).strip(" .?!"), NOTHING_READ))
    return {"order_id": named[0] if named else "", "day": _iso(day.group(0)) if day else ""}


def _open_step(order):
    clock = order["added_by_the_operator"]["clock"]
    found = [s for s in order["steps"] if isinstance(s, dict) and s.get("name") == clock.get("step") and s.get("state") == "open"]
    return found[0] if len(found) == 1 and found[0].get("started") == clock.get("started") else None


def _asked(asked):
    """What find_the_list gave, as a dict: {"order_id": ..., "day": ...}. Nothing given is the whole list on the operator's date."""
    asked = _loaded(asked) if asked else {}
    return {"order_id": _plain((asked or {}).get("order_id")).upper(), "day": _plain((asked or {}).get("day"))}


def checked_read(listing, asked=None):
    """The read of the morning's list as a Python value, or a stop. An order the system does not hold, a day the system
    holds no list for, a list with no order stopped and none near its limit, and one order that is neither, each stop with
    the two sentences the instructions set. Otherwise the read must be what was asked for, hold every part the list is
    written from, and agree with itself: each order in the stopped list is stopped by the clock, each in the other is near
    its limit and not stopped, and each has the open step its clock names."""
    listing, asked = _loaded(listing), _asked(asked)
    if isinstance(listing, dict) and "stopped" not in listing and asked["order_id"] and "holds no order" in _plain(listing.get("detail")):
        raise SystemExit(NOT_HELD % asked["order_id"])
    if not isinstance(listing, dict) or not isinstance(listing.get("stopped"), list) or not isinstance(listing.get("near_the_limit"), list):
        raise SystemExit("The list of stopped orders was not read. %s" % NOTHING)
    missing = [key for key in READ_KEYS if key not in listing]
    if missing:
        raise SystemExit("The read of the list does not hold %s, so the fallout list cannot be written from it. %s"
                         % (", ".join(missing), NOTHING))
    sentence = _plain(listing["sentence"])
    if asked["day"] and _iso(asked["day"]) != listing["day"]:
        raise SystemExit("The message asks for the list of %s and the list read is of %s. %s"
                         % (_plain(asked["day"]), _plain(listing.get("day_written_out")) or listing["day"], NOTHING))
    if _plain(listing.get("asked_for")).upper() != asked["order_id"]:
        raise SystemExit("The message asks for %s and the list read is for %s. %s"
                         % (asked["order_id"] or "the whole list", _plain(listing.get("asked_for")) or "the whole list", NOTHING))
    if listing["list_held_for_the_day"] is not True:
        raise SystemExit("%s %s" % (_sentence(sentence), NO_LIST))
    if asked["order_id"] and not listing["stopped"] and not listing["near_the_limit"]:
        raise SystemExit("%s %s" % (_sentence(sentence), NOT_LISTED))
    if not sentence.startswith("Counted to"):
        raise SystemExit("The read of the list has no sentence on the count. %s" % NOTHING)
    if listing["stopped_count"] != len(listing["stopped"]) or listing["near_the_limit_count"] != len(listing["near_the_limit"]):
        raise SystemExit("The read of the list gives %s stopped and %s near the limit, and lists %d and %d. %s"
                         % (listing["stopped_count"], listing["near_the_limit_count"], len(listing["stopped"]),
                            len(listing["near_the_limit"]), NOTHING))
    if not listing["stopped"] and not listing["near_the_limit"]:
        raise SystemExit("%s %s" % (_sentence(sentence), NO_LIST))
    faults, ids = [], []
    for part, stopped in (("stopped", True), ("near_the_limit", False)):
        for n, order in enumerate(listing[part], start=1):
            lacks = [key for key in ORDER_KEYS if key not in order] if isinstance(order, dict) else list(ORDER_KEYS)
            added = (order.get("added_by_the_operator") or {}) if not lacks else {}
            lacks += [key for key in ("clock", "inventory", "porting_requests_that_name_the_number") if key not in added] if not lacks else []
            lacks += [key for key in CLOCK_KEYS if key not in (added.get("clock") or {})] if not lacks else []
            if lacks:
                faults.append("order %d of the list does not hold %s" % (n, ", ".join(lacks)))
                continue
            oid, clock = order["id"], added["clock"]
            ids.append(oid)
            if not re.fullmatch(r"ORD-\d{4}", str(oid)):
                faults.append("%s is not an order id" % oid)
            if stopped and clock["stopped"] is not True:
                faults.append("%s is in the stopped list and the clock does not count it as stopped" % oid)
            if not stopped and (clock["stopped"] is not False or clock["near_the_limit"] is not True):
                faults.append("%s is in the list of orders near the limit and the clock does not count it so" % oid)
            if not _plain(clock["time_without_progress"]) or not _plain(clock["sentence"]):
                faults.append("%s has no words for its time without progress" % oid)
            elif _open_step(order) is None:
                faults.append("%s has no open step %s as its clock names" % (oid, clock["step"]))
            if not isinstance(added["inventory"], dict) or not isinstance(added["inventory"].get("resources"), list):
                faults.append("%s has no inventory records" % oid)
            if not isinstance(added["porting_requests_that_name_the_number"], list):
                faults.append("%s has no list of porting requests" % oid)
    if len(ids) != len(set(ids)):
        faults.append("an order is listed twice")
    if asked["order_id"] and ids != [asked["order_id"]]:
        faults.append("the read for %s holds %s" % (asked["order_id"], _and(ids) if ids else "no order"))
    if faults:
        raise SystemExit("The read of the list was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return listing


def prepare(listing, asked=None):
    """The question for the model: each stopped order whose open step left a message, with the step and the message. An
    order near its limit is not asked about, and neither is a stopped order whose step left no message."""
    listing = checked_read(listing, asked)
    out = []
    for order in listing["stopped"]:
        step = _open_step(order)
        if _plain(step["message"]):
            out.append({"order": order["id"], "step": step["name"], "message": step["message"]})
    return {"counted_to": when(listing["counted_to"]), "orders": out}


def check_answer(listing, answer, asked=None):
    """The model's answer held to the messages. Every order the question gave is judged once, with one of two marks.
    "waits for the customer" quotes the order's message letter for letter, and the quote speaks of the customer. "does
    not say so" quotes nothing. Any fault stops the run before the save."""
    question = prepare(listing, asked)
    answer = _loaded(answer)
    put = {o["order"]: o for o in question["orders"]}
    if not isinstance(answer, dict) or not isinstance(answer.get("orders"), list):
        raise SystemExit("The model's answer holds no list of orders. %s" % NOTHING)
    judged, faults = {}, []
    for entry in answer["orders"]:
        oid = _plain((entry or {}).get("order")).upper()
        mark = _plain((entry or {}).get("mark")).lower()
        quote = str((entry or {}).get("quote") or "").strip()
        if oid not in put:
            faults.append("the answer judges %s, which it was not asked about" % (oid or "an entry with no id"))
            continue
        if oid in judged:
            faults.append("the answer judges %s twice" % oid)
            continue
        if mark not in ANSWER_MARKS:
            faults.append('the mark of %s, "%s", is not one of: %s' % (oid, mark, ", ".join(ANSWER_MARKS)))
        elif mark == WAITS and not quote:
            faults.append("%s is marked %s and quotes nothing" % (oid, WAITS))
        elif quote and (len(quote) > 300 or quote not in put[oid]["message"]):
            faults.append("the quote given for %s is not in the message of its step letter for letter" % oid)
        elif mark == WAITS and "customer" not in quote.lower():
            faults.append("the quote given for %s says nothing of the customer" % oid)
        elif mark == SAYS_NOT and quote:
            faults.append("%s is marked %s and still quotes the message" % (oid, SAYS_NOT))
        else:
            judged[oid] = {"mark": mark, "quote": quote}
    left = [oid for oid in put if oid not in judged]
    if left and not faults:
        faults.append("the answer leaves out %s" % ", ".join(left))
    if faults:
        raise SystemExit("The model's answer was not used: %s. %s" % ("; ".join(faults), NOTHING))
    for order in checked_read(listing, asked)["stopped"]:
        judged.setdefault(order["id"], {"mark": SAYS_NOT, "quote": ""})
    return judged


def _port_words(port_id):
    """PORT-2512-03 as port 3 of RES-2512, the way the system's sentences write a port."""
    found = re.fullmatch(r"PORT-(\d+)-(\d+)", str(port_id))
    return "port %d of RES-%s" % (int(found.group(2)), found.group(1)) if found else "port %s" % port_id


def cause(order):
    """What the records show stopped an order, by the first of these that holds: the inventory holds the order's service
    on another port than the one the order names (disagree); the port the order names carries a service that is not the
    order's; a piece of equipment the order names is disabled; an open porting request holds the order's number. Each is
    a field of the read. None of them: the records do not show why."""
    added, touches = order["added_by_the_operator"], order["touches"]
    inventory = added["inventory"]
    if (inventory.get("port_of_the_service") or {}).get("result") == "different":
        return {"kind": DISAGREE, "key": None}
    port = inventory.get("port_named_by_the_order") or {}
    if port.get("held_by_the_inventory") and port.get("service_id") and port["service_id"] != touches.get("service_id"):
        return {"kind": "port", "key": port["id"]}
    for resource in inventory["resources"]:
        if resource.get("held_by_the_inventory") and resource.get("operationalState") == "disabled":
            return {"kind": "equipment", "key": resource["id"]}
    for request in added["porting_requests_that_name_the_number"]:
        if request.get("holds_the_number") is True:
            return {"kind": "porting", "key": request["id"]}
    return {"kind": NOT_STATED, "key": None}


def marked(listing, judged, asked=None):
    """The rows of the list, in the order of the marks: each a list of orders with its mark and the cause behind it.
    Stopped orders that one record stopped share one row. One order alone is a row of one, marked stopped."""
    listing = checked_read(listing, asked)
    groups, by = [], {m: [] for m in (NOT_STATED, DISAGREE, WAITING, ON_TIME)}
    for order in listing["stopped"]:
        if judged[order["id"]]["mark"] == WAITS:
            by[WAITING].append({"orders": [order], "mark": WAITING, "cause": None})
            continue
        found = cause(order)
        if found["kind"] in (DISAGREE, NOT_STATED):
            by[found["kind"]].append({"orders": [order], "mark": found["kind"], "cause": found})
            continue
        same = [g for g in groups if g["cause"] == found]
        if same:
            same[0]["orders"].append(order)
        else:
            groups.append({"orders": [order], "mark": None, "cause": found})
    for group in groups:
        group["mark"] = SAME_CAUSE if len(group["orders"]) > 1 else STOPPED
    by[ON_TIME] = [{"orders": [order], "mark": ON_TIME, "cause": None} for order in listing["near_the_limit"]]
    return ([g for g in groups if g["mark"] == STOPPED] + [g for g in groups if g["mark"] == SAME_CAUSE]
            + by[NOT_STATED] + by[DISAGREE] + by[WAITING] + by[ON_TIME])


def _step_of(row):
    steps = [o["added_by_the_operator"]["clock"]["step"] for o in row["orders"]]
    return steps[0] if len(set(steps)) == 1 else "open"


def _stopped_at(row):
    clocks = [(o["id"], o["added_by_the_operator"]["clock"]) for o in row["orders"]]
    if len(clocks) == 1:
        return "%s, started %s" % (clocks[0][1]["step"], when(clocks[0][1]["started"]))
    if _step_of(row) != "open":
        return "; ".join([_step_of(row)] + ["%s started %s" % (oid, when(c["started"])) for oid, c in clocks])
    return "; ".join("%s %s, started %s" % (oid, c["step"], when(c["started"])) for oid, c in clocks)


def _time(row):
    clocks = [(o["id"], o["added_by_the_operator"]["clock"]) for o in row["orders"]]
    if len(clocks) == 1:
        return _plain(clocks[0][1]["time_without_progress"])
    return "; ".join("%s: %s" % (oid, _plain(c["time_without_progress"])) for oid, c in clocks)


def _message(order):
    text = _plain(_open_step(order)["message"])
    return _quoted(text) if text else NO_MESSAGE


def _messages(row):
    out = []
    for order in row["orders"]:
        if _message(order) not in out:
            out.append(_message(order))
    return out


def _resource(order, resource_id):
    found = [r for r in order["added_by_the_operator"]["inventory"]["resources"] if r.get("id") == resource_id]
    return found[0] if found else {}


def _why(row):
    first = row["orders"][0]
    added = first["added_by_the_operator"]
    inventory = added["inventory"]
    if row["mark"] == ON_TIME:
        return _sentence(added["clock"]["sentence"])
    if row["mark"] == WAITING:
        return "%s %s" % (_message(first), CLOCK_READS_NOT)
    if row["mark"] == DISAGREE:
        step = _open_step(first)
        port = _port_words(first["touches"].get("port_id"))
        parts = [_message(first)]
        for earlier in first["steps"]:
            if earlier is step:
                break
            if earlier.get("state") == "done" and port in _plain(earlier.get("message")):
                parts.append("The %s step left %s" % (earlier["name"], _quoted(earlier["message"])))
        return " ".join(parts + [_sentence(inventory["port_of_the_service"]["sentence"]), NEITHER])
    if row["mark"] == NOT_STATED:
        parts = [_message(first)]
        parts.append(_sentence((inventory.get("service") or {}).get("sentence") or inventory.get("service_sentence") or ""))
        parts += [_sentence(r["sentence"]) for r in inventory["resources"]] or [_sentence(inventory.get("resources_sentence") or "")]
        if inventory.get("port_named_by_the_order"):
            parts.append(_sentence(inventory["port_named_by_the_order"]["sentence"]))
        return " ".join([p for p in parts if p not in ("", ".")] + [NOT_SHOWN])
    kind, key = row["cause"]["kind"], row["cause"]["key"]
    parts = _messages(row)
    if kind == "port":
        port = inventory["port_named_by_the_order"]
        parts.append(_sentence(port["sentence"]))
        if _resource(first, port.get("resource_id")).get("sentence"):
            parts.append(_sentence(_resource(first, port["resource_id"])["sentence"]))
    elif kind == "equipment":
        parts.append(_sentence(_resource(first, key)["sentence"]))
    else:
        request = [r for r in added["porting_requests_that_name_the_number"] if r.get("id") == key][0]
        parts.append(_sentence(request["sentence"]))
    return " ".join(parts)


def _fix(row):
    if row["mark"] in (WAITING, ON_TIME):
        return "-"
    step = _step_of(row)
    if row["mark"] == DISAGREE:
        return "The order desk settles which port is right before any retry."
    if row["mark"] == NOT_STATED:
        return "The order desk looks at the %s step." % step
    each = " of each order" if len(row["orders"]) > 1 else ""
    kind, key = row["cause"]["kind"], row["cause"]["key"]
    if kind == "port":
        port = row["orders"][0]["added_by_the_operator"]["inventory"]["port_named_by_the_order"]
        free = _resource(row["orders"][0], port.get("resource_id")).get("free_ports") or []
        if free:
            return "Assign one of the free ports the inventory names (%s) and retry the %s step%s." % (_and(free), step, each)
        return "Find a free port, since the inventory names none, and retry the %s step%s." % (step, each)
    if kind == "equipment":
        return "Retry the %s step%s once %s is back in service; the network operations desk says when." % (step, each, key)
    return "None on the order%s until the porting desk has decided %s; then retry the %s step%s." % (
        "s" if each else "", key, step, each)


def table_rows(listing, judged, asked=None):
    """One row for each order, or for the orders one record stopped, in the order of the marks."""
    return [{"orders": [o["id"] for o in row["orders"]], "stopped_at": _plain(_stopped_at(row)),
             "time_without_progress": _plain(_time(row)), "why_as_the_records_show": _plain(_why(row)),
             "proposed_fix": _plain(_fix(row)), "mark": row["mark"]} for row in marked(listing, judged, asked)]


def proposal(rows):
    """The next step for the order desk, from the marks of the rows, the first of these that holds: a row marked disagree;
    a row marked not stated; a row marked stopped or stopped, same cause; otherwise nothing to fix."""
    marks = {r["mark"] for r in rows}
    if DISAGREE in marks:
        return SETTLE_FIRST
    if NOT_STATED in marks:
        return LOOK_FIRST
    if marks & {STOPPED, SAME_CAUSE}:
        return WORK_THROUGH
    return NOTHING_TO_FIX


def _reading(row):
    """The mark of one order's row with its reason in a few words, from the record behind it."""
    kind, key = (row["cause"] or {}).get("kind"), (row["cause"] or {}).get("key")
    why = {NOT_STATED: "the records do not show why", DISAGREE: "the order and the inventory give two different ports",
           WAITING: "the message of its step says the order waits for the customer",
           ON_TIME: "the clock gives it as near the limit and not stopped"}.get(row["mark"])
    if why is None:
        why = {"port": "the port the order names carries another service", "equipment": "%s is disabled" % key,
               "porting": "%s holds the number" % key}.get(kind, "a record shows why")
    return "Reading: %s, because %s." % (row["mark"], why)


def summary_lines(listing, judged, asked=None):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    listing = checked_read(listing, asked)
    rows = table_rows(listing, judged, asked)
    if _asked(asked)["order_id"]:
        order = (listing["stopped"] + listing["near_the_limit"])[0]
        item, party = order["orderItem"][0], order["relatedParty"][0]
        return ["Order %s, %s, %s (%s), %s. %s" % (order["id"], _plain(item["product"]["name"]), _plain(party["name"]), party["id"],
                                                  STATE_WORDS.get(order["state"], order["state"]),
                                                  _sentence(order["added_by_the_operator"]["clock"]["sentence"])),
                _reading(marked(listing, judged, asked)[0]), DECIDES]

    def ids(marks, with_mark):
        found = [("%s (%s)" % (oid, r["mark"]) if with_mark else oid) for r in rows if r["mark"] in marks for oid in r["orders"]]
        return ("; " if with_mark else ", ").join(found) or "none"

    return [_sentence(listing["sentence"]),
            "Stopped, cause shown: %s." % ids((STOPPED, SAME_CAUSE), False),
            "Stopped, not explained by the records: %s." % ids((NOT_STATED, DISAGREE), True),
            "Not fallout: %s." % ids((WAITING, ON_TIME), True),
            DECIDES]


def save_body(listing, judged, asked=None):
    """The body of save_fallout_list: the rows, the proposal, the summary and the author, and for one order its id, so
    that the system keeps the row apart from the morning's fallout list."""
    rows = table_rows(listing, judged, asked)
    return {"rows": rows, "proposal": proposal(rows), "summary": "\n".join(summary_lines(listing, judged, asked)),
            "drafted_by": AUTHOR, "order_id": _asked(asked)["order_id"]}


def render_reply(listing, judged, saved, asked=None):
    """The reply in the shape the instructions set. Written only when the system says the draft was applied, the draft it
    holds is the body that was checked, and the clock's own figures it stored beside the draft agree with every mark."""
    listing, saved = checked_read(listing, asked), _loaded(saved)
    body = save_body(listing, judged, asked)
    said = saved if isinstance(saved, dict) else {}
    draft = said.get("draft")
    if not isinstance(draft, dict) or said.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The orders system did not say that the fallout list was saved: %s No reply was written."
                         % _sentence(said.get("detail") or "no answer"))
    clocks = {c.get("order"): c for c in draft.get("clock_by_the_system") or []}
    named = [oid for r in body["rows"] for oid in r["orders"]]
    differs = [oid for r in body["rows"] for oid in r["orders"]
               if (clocks.get(oid) or {}).get("stopped") is not (r["mark"] in (STOPPED, SAME_CAUSE, NOT_STATED, DISAGREE, WAITING))]
    if (any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or sorted(clocks) != sorted(named) or differs
            or _plain(draft.get("order_id")).upper() != body["order_id"]):
        raise SystemExit("The saved fallout list, version %s, is not the list that was checked. No reply was written. Read the saved "
                         "fallout lists before relying on any of it." % draft["version"])
    saved_words = ("Saved: the draft fallout row of %s was saved as version %s, kept apart from the morning's fallout list."
                   % (body["order_id"], draft["version"]) if body["order_id"] else
                   "Saved: the draft fallout list was saved as version %s." % draft["version"])
    out = ["Summary"] + summary_lines(listing, judged, asked) + [saved_words,
        "", "Draft fallout list. For the order desk. Not issued.", "",
        "| # | Order | Stopped at | Time without progress | Why, as the records show | Proposed fix | Mark |",
        "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, "; ".join(r["orders"]), r["stopped_at"], r["time_without_progress"],
                                                     r["why_as_the_records_show"], r["proposed_fix"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
