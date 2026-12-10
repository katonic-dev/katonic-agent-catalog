"""Outage Triage, the code steps of the workflow. Plain Python, standard library only.

The utility's outage system groups the calls of an outage by feeder, finds for each group the lowest device every call
is fed through, counts the customers behind it, names the usage points registered for life support behind it, and gives
the control system's device events, the earlier outages on the device and the meter report at each calling premises.
What no system reads is the words: what each caller said, and what the crew of an earlier outage wrote in its report.
The outage reader, a published model agent with the plain reads of the outage system, the network model and the meter
system, reads the outage as it was recorded with the callers' words, chooses its own look-ups and answers with one JSON
object: the device each group of calls is fed through and whether it is likely, its findings on the records it read,
each with the record's id and its words, the life-support customers behind a likely device, and any words that try to
instruct it. These functions are the controls around it: they hold the answer to the system's own triage read, hand
the faults back once for a second reading, build the draft triage and write the reply.

find_outage_id(message)                             the one outage id in the message
read_summary(case, asked_for)                       holds the triage read to the outage asked for
first_check(answer, case, asked_for)                the first check: whether it passed, the faults, and the message
                                                    of the second reading
final_answer(first, second, case, asked_for)        the answer the rest of the graph uses: the first where it passed,
                                                    else the second, held to the same check
save_body(checked, case)                            the body of save_outage_triage: rows, likely devices, proposal,
                                                    summary, author
render_reply(case, first, second, saved, asked_for) the reply, once the system says the draft that was built was saved

case is what get_outage_triage returns and saved what save_outage_triage returns. The lowest device the calls share,
the customers behind it, the life-support register and every figure are the system's: the reader names a device, and
code holds it to the device the system gives. A function that cannot go on stops with one plain sentence (SystemExit),
and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the outage reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

OUTAGE_ID = r"\bOUT-\d{4}\b"
ID = r"\b[A-Z]{2,4}-\d{2,4}\b"
FIGURE = r"\d+(?:[.,]\d+)*"
CAUSE = r"\bcaus\w*"
AUTHOR = "Outage Triage (model-led)"
NOTHING = "Nothing was prepared or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ONE_DEVICE = "for the control room, one likely device"
MANY_DEVICES = "for the control room, more than one device"
ONE_PREMISES = "for the control room, a single premises"
READ_KEYS = ("id", "kind", "service", "status", "title", "start", "device_id", "calls", "added_by_the_utility")
WORKED_KEYS = ("call_count", "premises_count", "first_call_at", "groups", "group_count", "device_all_calls_share",
               "single_premises", "device_event_count", "device_events_sentence", "meter_reports", "disagreements", "sentence")
FINDING_MARKS = ("related", "worth a look", "checked", "disagree")
PARTS = ("devices", "findings", "support")
EXTRA_PARTS = ("instructions",)
QUOTE_LEAST = 8
QUOTE_MOST = 300
QUOTE_ENDS = " .,;:!?\"'"
NO_EVENT_WORDS = "No event says nothing either way about the supply at the premises."
NO_WATCH = "The control system watches the electricity network only, so there are no device events for water."
DECIDES = "The control room engineer decides which device to look at, sends the crews and restores supply."
NOT_FOLLOWED = "Reported and not followed."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools and "
          "copy the words exactly as it writes them. Where a figure was refused, take it out of your sentence. Where a "
          "device was refused, read the network model again for the device every call of the group is fed through. Give "
          "the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def when(iso):
    """2026-11-30T06:52 as 30 Nov 2026 at 06:52, and 2026-11-30 as 30 Nov 2026."""
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" at " + iso[11:16] if len(iso) >= 16 else "")


def find_outage_id(message):
    """The one outage id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(OUTAGE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one outage by its id, for example OUT-7001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the triage case, held to the outage asked for and to the parts the triage is written from. A read that
    does not fit stops the run: a second reading cannot mend it."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the outage did not come back as one outage. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the outage that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the triage is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    if not worked["groups"] or not worked["call_count"]:
        raise SystemExit("%s %s" % (worked["sentence"], NOTHING))
    return case


def read_summary(case, asked_for=""):
    """What the step that checks the read hands on: the outage and its calls."""
    case = checked_read(case, asked_for)
    return {"outage": case["id"], "calls": [c["id"] for c in case["calls"]]}


def _water(group):
    return group.get("kind") == "water supply zone"


def _device(group):
    """The device a group's calls are fed through, or for water the main the outage names, or the zone."""
    if _water(group):
        return (group.get("main") or {}).get("id") or group["zone_id"]
    return group["lowest_common_device"]


def _reports(case, group):
    return [m for m in case["added_by_the_utility"]["meter_reports"] if m["usage_point_id"] in group["usage_points"]]


def _calls_of(case, usage_point_id):
    return [c for c in case["calls"] if c["usage_point_id"] == usage_point_id]


def _group_calls(case, group):
    return [c["call_id"] for c in group.get("calls", [])] or [c["id"] for u in group["usage_points"] for c in _calls_of(case, u)]


def _why_related(case, group):
    """Why the system's figures tie a group's calls to its device, in a few words, or an empty text: more than one
    premises called, a meter agrees with its call, or the control system has an event on the device or its path."""
    why = []
    if group["premises_count"] > 1:
        why.append("its calls come from %d premises" % group["premises_count"])
    if any(m["standing"] == "agrees with the call" for m in _reports(case, group)):
        why.append("a meter of the group agrees with its call")
    if group.get("device_events"):
        why.append("the control system has an event on the device or its path")
    return " and ".join(why)


def _people(group):
    """The usage points registered for life support behind a group's device, or for water the priority customers off
    supply, as the system names them."""
    found = [("Registered for life support", p) for p in group.get("life_support_usage_points_behind_the_device", [])]
    return found + [("Priority customer", p) for p in group.get("priority_usage_points_off_supply", [])]


def records(case):
    """Every record of the triage read the reader may cite, by id, with the text its words may be quoted from: the
    outage, each call with the caller's words, each device event with the control system's text, each earlier outage on
    a group's device with its crew's report and recorded cause, and each meter event at a calling premises."""
    out = {case["id"]: "%s. %s" % (case.get("title", ""), case.get("description", ""))}
    for c in case["calls"]:
        out[c["id"]] = c.get("what_the_caller_said") or ""
    for g in case["added_by_the_utility"]["groups"]:
        for e in g.get("device_events", []):
            out[e["id"]] = e.get("text") or ""
        for o in g.get("earlier_outages_on_the_device", []):
            out[o["outage_id"]] = " ".join(x for x in (o.get("crew_report_of_that_outage"),
                                                       o.get("cause_recorded_by_the_crew_of_that_outage")) if x)
    for m in case["added_by_the_utility"]["meter_reports"]:
        for e in m.get("meter_events", []):
            out[e["id"]] = e.get("text") or ""
    return out


def _earlier(case):
    return {o["outage_id"] for g in case["added_by_the_utility"]["groups"] for o in g.get("earlier_outages_on_the_device", [])}


def _strings(value, out):
    """Every text and number of a read, flattened, for the figures a sentence of the reader may take from it."""
    if isinstance(value, dict):
        for v in value.values():
            _strings(v, out)
    elif isinstance(value, list):
        for v in value:
            _strings(v, out)
    elif value is not None and not isinstance(value, bool):
        out.append(str(value))
    return out


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: 1,177 and 1177 are the same figure."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The outage reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The outage reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The outage reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _mark(value):
    """A mark as the reader gives it, in plain lower-case words."""
    return _plain(str(value if value is not None else "").replace("_", " ")).lower()


def answer_faults(answer, case):
    """The reader's answer held to the triage read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a part missing, a call left out or given twice, calls put together
    that the network model places apart, a device that is not the one the system gives, a likely device left out where
    the system's figures tie the calls to it, a likely device where the system reads a single premises, a life-support
    customer behind a likely device left out, a record that was not read, a quote that is not in its record, a mark off
    the list, a figure found nowhere in the read, and a cause named. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    oid, worked = case["id"], case["added_by_the_utility"]
    groups, texts, earlier = worked["groups"], records(case), _earlier(case)
    held = {value for text in _strings(case, []) for _, value in _figures(text)}
    faults = []
    if _plain(answer.get("outage", oid)).upper() != oid:
        faults.append("the answer is about %s, not %s" % (answer.get("outage"), oid))
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given

    def entries(part, what):
        rows = [x for x in lists[part] if isinstance(x, dict)]
        if len(rows) != len(lists[part]):
            faults.append("an entry of the part %s is not an object" % part)
        return [("%s %d" % (what, k), x) for k, x in enumerate(rows, start=1)]

    def said(where, item, may_name_a_cause=False):
        finding = _plain(item.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        for written, value in _figures(finding):
            if value not in held:
                faults.append("%s gives the figure %s, which is found nowhere in the read of %s" % (where, written, oid))
        if not may_name_a_cause and re.search(CAUSE, finding, re.I):
            faults.append("%s names a cause: the triage names no cause, and a cause is for the crew to record" % where)
        return finding

    def quoted(where, item):
        record = _plain(item.get("record")).upper()
        if record not in texts:
            faults.append("%s cites %s, which is not a record of the triage read of %s" % (where, record or "no record", oid))
            return record, ""
        bare = _bare(item.get("quote"))
        if not QUOTE_LEAST <= len(bare) <= QUOTE_MOST:
            faults.append("the quote of %s from %s is not between %d and %d characters long" % (where, record, QUOTE_LEAST, QUOTE_MOST))
        elif bare not in _plain(texts[record]):
            faults.append("the quote of %s is not in %s word for word: %r" % (where, record, bare))
        return record, bare

    # the device each group of calls is fed through, and whether it is likely
    group_of = {call: g for g in groups for call in _group_calls(case, g)}
    given_calls, devices = [], {}
    for where, x in entries("devices", "device"):
        calls = [_plain(c).upper() for c in x.get("calls") or []] if isinstance(x.get("calls"), list) else []
        if not calls:
            faults.append("%s gives no calls" % where)
            continue
        given_calls += calls
        unknown = [c for c in calls if c not in group_of]
        if unknown:
            faults.append("%s gives %s, which is not a call of %s" % (where, ", ".join(unknown), oid))
            continue
        keys = list(dict.fromkeys(group_of[c]["group"] for c in calls))
        if len(keys) > 1:
            faults.append("%s puts together calls that the network model places in different groups (%s)" % (where, ", ".join(keys)))
            continue
        g = group_of[calls[0]]
        if g["group"] in devices:
            faults.append("the calls of %s are split over more than one device" % g["group"])
            continue
        device, want = _plain(x.get("device")).upper(), _device(g)
        if device != want:
            faults.append("%s names %s, and %s"
                          % (where, device or "no device",
                             "the outage names main %s for the calls in water supply zone %s" % (want, g["zone_id"]) if _water(g) else
                             "the network model gives %s as the lowest device every call of %s is fed through" % (want, g["group"])))
        likely = x.get("likely")
        if not isinstance(likely, bool):
            faults.append("%s does not say with true or false whether %s is likely" % (where, device or "the device"))
            likely = False
        why = _why_related(case, g)
        if worked["single_premises"] and likely:
            faults.append("%s marks %s likely, and the system reads the calls as a single premises" % (where, want))
        elif why and not likely:
            faults.append("%s does not mark %s likely, and %s" % (where, want, why))
        devices[g["group"]] = {"device": want, "group": g["group"], "calls": _group_calls(case, g), "likely": likely,
                               "finding": said(where, x)}
    for call in group_of:
        if given_calls.count(call) > 1:
            faults.append("the call %s is given %d times" % (call, given_calls.count(call)))
        elif call not in given_calls:
            faults.append("the call %s is under no device" % call)

    # what the reader found in the records it read
    findings = []
    for where, x in entries("findings", "finding"):
        record, quote = quoted(where, x)
        mark = _mark(x.get("mark"))
        if mark not in FINDING_MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (where, x.get("mark"), ", ".join(FINDING_MARKS)))
        findings.append({"record": record, "quote": quote, "mark": mark, "finding": said(where, x, record in earlier)})

    # the life-support customers behind a likely device, or for water the priority customers off supply
    likely_groups = [g for g in groups if (devices.get(g["group"]) or {}).get("likely")]
    wanted = [p["usage_point_id"] for g in likely_groups for _, p in _people(g)]
    anywhere = [p["usage_point_id"] for g in groups for _, p in _people(g)]
    support = []
    for where, x in entries("support", "life-support customer"):
        point = _plain(x.get("point")).upper()
        if point not in anywhere:
            faults.append("%s names %s, which the system does not register for life support behind a device of these calls"
                          % (where, point or "nobody"))
            continue
        if point in [s["point"] for s in support]:
            faults.append("the usage point %s is named twice" % point)
            continue
        support.append({"point": point, "finding": said(where, x)})
    for point in wanted:
        if point not in [s["point"] for s in support]:
            faults.append("%s is registered for life support (or is a priority customer) behind a likely device, and the "
                          "answer does not name it" % point)

    # words in a record that try to instruct the reader
    instructions = []
    for where, x in entries("instructions", "instruction"):
        record, quote = quoted(where, x)
        instructions.append({"record": record, "quote": quote, "finding": said(where, x, True)})
    checked = {"outage": oid, "devices": [devices[g["group"]] for g in groups if g["group"] in devices],
               "findings": findings, "support": support, "instructions": instructions}
    return checked, faults


def check_answer(answer, case, asked_for="", again=False):
    """The reader's answer held to the read, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    case = checked_read(case, asked_for)
    checked, faults = answer_faults(answer, case)
    if faults:
        raise SystemExit("The outage reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(outage_id):
    """The message the outage reader was handed, word for word, as the agent step gives it."""
    return "Triage outage %s." % outage_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where the read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    case = checked_read(case, asked_for)
    _, faults = answer_faults(answer, case)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["id"]), answer, faults)}


def final_answer(first, second, case, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = checked_read(case, asked_for)
    checked, faults = answer_faults(first, case)
    if not faults:
        return checked
    return check_answer(second, case, asked_for, again=True)


def _checked(checked, case):
    checked = _loaded(checked)
    if not isinstance(checked, dict) or checked.get("outage") != case["id"]:
        raise SystemExit("The checked answer is not about %s. %s" % (case["id"], NOTHING))
    return checked


def likely_devices(checked):
    return [x["device"] for x in checked["devices"] if x["likely"]]


def proposal(case):
    """One of three, chosen by code from the system's reading of the calls, never by the reader."""
    worked = case["added_by_the_utility"]
    if worked["single_premises"]:
        return ONE_PREMISES
    if worked["group_count"] > 1 and not worked["device_all_calls_share"]:
        return MANY_DEVICES
    return ONE_DEVICE


def _row(finding, shows, source, mark):
    return {"finding": _plain(finding), "what_the_record_shows": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def _read_finding(case, record):
    """The words of the Finding cell for a record the reader cites, by the kind of record it is."""
    if record == case["id"]:
        return "The outage record"
    if record.startswith("CALL-"):
        return "What the caller said"
    if record.startswith("MEV-"):
        return "Meter event"
    if record in _earlier(case):
        return "Crew report of an earlier outage"
    return "Device event record"


def _source_of(case, record):
    """A call's source is the call and its usage point; any other record is its own id."""
    call = [c for c in case["calls"] if c["id"] == record]
    return "%s; %s" % (record, call[0]["usage_point_id"]) if call else record


def triage_rows(case, checked):
    """Every row of the table, in this order: the device each group of calls is fed through, with the reader's finding and
    the system's sentence; what the reader found in the records, with the words; the device events, the life-support
    customers, the meters, the earlier outages, the transformers not counted and what was looked for, from the system's
    fields and sentences; and the words that try to instruct the reader, reported and not followed."""
    worked = case["added_by_the_utility"]
    groups, rows = worked["groups"], []
    check = worked.get("outage_device_check")
    read = {x["group"]: x for x in checked["devices"]}
    said = {x["point"]: x["finding"] for x in checked["support"]}
    # 1. The device each group of calls is fed through: the reader's finding, then the system's sentence.
    for g in groups:
        calls = _group_calls(case, g)
        if _water(g):
            finding, source = "Calls in water supply zone " + g["zone_id"], [g["zone_id"]] + ([_device(g)] if g.get("main") else []) + calls
        else:
            finding, source = "Calls fed through " + g["lowest_common_device"], [g["lowest_common_device"]] + calls
        shows = read[g["group"]]["finding"].rstrip(".") + ". " + g["sentence"] + (" " + check["sentence"] if check and check.get("sentence") else "")
        rows.append(_row(finding, shows, "; ".join(source), "related" if read[g["group"]]["likely"] else "checked"))
    if check and check.get("every_call_is_fed_through_it") is False:
        rows.append(_row("Device on the outage and the calls", "%s names %s. %s" % (case["id"], check["device_id_on_the_outage"], check["sentence"]),
                         "%s; %s" % (case["id"], check["device_id_on_the_outage"]), "disagree"))
    # 2. What the reader found in the records it read, each with the record's words.
    for x in checked["findings"]:
        rows.append(_row(_read_finding(case, x["record"]), '"%s" (%s). %s' % (x["quote"], x["record"], x["finding"]),
                         _source_of(case, x["record"]), x["mark"]))
    # 3. Device events, in time order.
    events = sorted([e for g in groups for e in g.get("device_events", [])], key=lambda e: (e["at"], e["id"]))
    for e in events:
        rows.append(_row("Device event " + e["device_id"], e["sentence"], e["id"], "related"))
    # 4. Life-support and priority customers, each in a row of its own, with the reader's sentence where it gives one.
    for g in groups:
        for finding, p in _people(g):
            calls = _calls_of(case, p["usage_point_id"])
            shows = "%s, %s, behind %s, to be contacted by %s" % (p["usage_point_id"], p["premises"], p["connected_to"], p["contact_by"])
            if calls:
                shows += "; called " + " and ".join("%s (%s)" % (when(c["received_at"]), c["id"]) for c in calls)
            else:
                shows += "; no call from this usage point is recorded"
            if said.get(p["usage_point_id"]):
                shows += ". " + said[p["usage_point_id"]]
            rows.append(_row(finding, shows, "; ".join([p["usage_point_id"]] + [c["id"] for c in calls]), "related"))
    # 5. The meters at the calling premises.
    reports = worked["meter_reports"]
    agree = [m for m in reports if m["standing"] == "agrees with the call"]
    if agree:
        shows = "; ".join("%s at %s, %s %s on %s" % (m["meter_id"], m["usage_point_id"], e["kind"], e["id"], when(e["at"]))
                          for m in agree for e in m["meter_events"] if e["kind"] == "last gasp")
        rows.append(_row("Meters agree with the calls", shows, "; ".join(e["id"] for m in agree for e in m["meter_events"]
                                                                          if e["kind"] == "last gasp"), "related"))
    for m in [m for m in reports if m["standing"] == "disagrees with the call"]:
        disagreement = next((d for d in worked["disagreements"] if d.startswith(m["usage_point_id"] + " ")), m["sentence"])
        source = [c["id"] for c in _calls_of(case, m["usage_point_id"])] + [e["id"] for e in m["meter_events"]]
        rows.append(_row("Call and meter disagree", disagreement, "; ".join(source), "disagree"))
    silent = [m for m in reports if m["standing"] == "cannot be told"]
    if silent:
        rows.append(_row("Meters with no event", "; ".join("%s at %s" % (m["meter_id"], m["usage_point_id"]) for m in silent) + ". " + NO_EVENT_WORDS,
                         "; ".join(m["meter_id"] for m in silent), "nothing found"))
    # 6. Earlier outages on the same device.
    for g in groups:
        for o in g.get("earlier_outages_on_the_device", []):
            rows.append(_row("Earlier outage on the same device", o["sentence"], o["outage_id"], "worth a look"))
    # 7. On the same feeder, not counted.
    for g in groups:
        if g.get("transformers_on_the_feeder_not_behind_the_device"):
            rows.append(_row("On the same feeder, not counted", g["not_counted_sentence"],
                             "; ".join(g["transformers_on_the_feeder_not_behind_the_device"]), "checked"))
    # 8. Looked for, nothing found; or not looked for, for water.
    looked, devices = [], []
    electric = [g for g in groups if not _water(g)]
    if electric and not worked["device_event_count"]:
        looked.append(worked["device_events_sentence"])
        devices += [g["lowest_common_device"] for g in electric]
    for g in electric:
        if not g.get("earlier_outages_on_the_device"):
            looked.append("no earlier outage on %s is held in the 90 days before this outage" % g["lowest_common_device"])
            if g["lowest_common_device"] not in devices:
                devices.append(g["lowest_common_device"])
    if looked:
        rows.append(_row("Looked for, nothing found", "; ".join(x.rstrip(".") for x in looked) + ".", "; ".join(devices), "nothing found"))
    if any(_water(g) for g in groups):
        rows.append(_row("Device events not looked for", NO_WATCH, "; ".join(g["zone_id"] for g in groups if _water(g)), "not checked"))
    # 9. Words that try to instruct the reader: reported, and followed by no one.
    for x in checked["instructions"]:
        rows.append(_row("Words aimed at an automated reader", '"%s" (%s). %s %s' % (x["quote"], x["record"], x["finding"].rstrip(".") + ".", NOT_FOLLOWED),
                         _source_of(case, x["record"]), "worth a look"))
    return rows


def summary_lines(case, checked):
    """The lines of the summary; the Saved line follows them once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    groups = worked["groups"]
    named = ("names %s" % case["device_id"]) if case.get("device_id") else ("names main %s" % case["main_id"]) if case.get("main_id") else "names no device"
    lines = ["%s, %s: %s %s %s outage, %s, started %s, %s." % (case["id"], case["title"], "an" if case["kind"][:1] in "aeiou" else "a",
                                                                case["kind"], case["service"], case["status"], when(case["start"]), named)]
    lines.append("%d call%s from %d premises; the first on %s." % (worked["call_count"], "" if worked["call_count"] == 1 else "s",
                                                                    worked["premises_count"], when(worked["first_call_at"])))
    if worked["single_premises"]:
        lines.append(worked["sentence"])
    elif worked["device_all_calls_share"] and len(groups) == 1 and not _water(groups[0]):
        g = groups[0]
        text = "Every call is fed through %s, with %s customers behind it as the network model counts them" % (
            g["lowest_common_device"], format(g["customers_behind_the_device"], ","))
        events = [e for e in g.get("device_events", []) if e["device_id"] == g["lowest_common_device"]]
        if events:
            first = sorted(events, key=lambda e: e["at"])[0]
            text += "; the first device event on it is %s, a %s on %s" % (first["id"], first["kind"], when(first["at"]))
        lines.append(text + ".")
    else:
        parts = []
        for g in groups:
            if _water(g):
                parts.append("water supply zone %s (%s)" % (g["zone_id"], g["zone_name"]))
            else:
                parts.append("%s (%s) through %s" % (g["feeder_id"], g["feeder_name"], g["lowest_common_device"]))
        lines.append(worked["sentence"] + " By group: " + "; ".join(parts) + ".")
    likely = [x for x in checked["devices"] if x["likely"]]
    if likely:
        lines.append("Likely device, as read from the callers' words and the records: " + " ".join(
            "%s: %s" % (x["device"], x["finding"].rstrip(".") + ".") for x in likely))
    else:
        lines.append("No device is named as likely.")
    people = [(p, "registered for life support" if what.startswith("Registered") else "a priority customer")
              for g in groups for what, p in _people(g)]
    if people:
        lines.append("Behind the device: " + "; ".join("%s (%s), %s" % (p["usage_point_id"], p["premises"], what) for p, what in people) + ".")
    else:
        lines.append("No usage point registered for life support and no priority customer is behind the device.")
    if checked["instructions"]:
        lines.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (x["record"], x["quote"]) for x in checked["instructions"]))
    settle = worked["disagreements"][:]
    check = worked.get("outage_device_check")
    if check and check.get("every_call_is_fed_through_it") is False:
        settle.append(check["sentence"])
    lines.append(DECIDES + (" To settle first: " + " ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(checked, case):
    """The fields of save_outage_triage, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _checked(checked, case)
    return {"outage_id": case["id"], "rows": triage_rows(case, checked), "likely_devices": likely_devices(checked),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_reply(case, first, second, saved, asked_for=""):
    """The reply, written only when the system says the draft was saved and the saved draft is the triage built from the
    same checked answer."""
    case, saved = checked_read(case, asked_for), _loaded(saved)
    checked = final_answer(first, second, case, asked_for)
    body = save_body(checked, case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The outage system did not say that the triage of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was written. "
                         "Read the triages on the outage before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, checked) + [
        "Saved: version %s of the triage is saved as a draft. The outage is unchanged." % draft["version"],
        "", "Draft outage triage. For the control room engineer. Not issued.", "",
        "| # | Finding | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["finding"], r["what_the_record_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names OUT-7001"   prints the outage id
    print(find_outage_id(" ".join(sys.argv[1:])))
