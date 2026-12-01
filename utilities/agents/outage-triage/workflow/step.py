"""Outage Triage, the code steps of the workflow. Plain Python, standard library only.

The utility's outage system already does the whole of this job but the writing. One read of the triage case groups
the calls by feeder (or water supply zone), finds for each group the lowest device every call is fed through, counts
the customers behind it, names the usage points registered for life support behind it, gives the control system's
device events on it and its path, the transformers on the same feeder that are not counted, the earlier outages on
the device, the meter report at each calling premises with its standing, the disagreements, and a sentence for each.
So code writes every row of the triage and every line of the summary from those fields and sentences, and the
workflow has no model step.

find_outage_id(message)       the one outage id in the message
checked_read(case, asked_for) holds the read to the outage asked for, or stops
triage_rows(case)             the rows of the table, in the order the instructions set
save_body(case)               the body of save_outage_triage: rows, likely devices, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_outage_triage returns and saved what save_outage_triage returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

OUTAGE_ID = r"\bOUT-\d{4}\b"
AUTHOR = "Outage Triage (workflow form)"
NOTHING = "Nothing was prepared or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ONE_DEVICE = "for the control room, one likely device"
MANY_DEVICES = "for the control room, more than one device"
ONE_PREMISES = "for the control room, a single premises"
READ_KEYS = ("id", "kind", "service", "status", "title", "start", "device_id", "calls", "added_by_the_utility")
WORKED_KEYS = ("call_count", "premises_count", "first_call_at", "groups", "group_count", "device_all_calls_share",
               "single_premises", "device_event_count", "device_events_sentence", "meter_reports", "disagreements", "sentence")
NO_EVENT_WORDS = "No event says nothing either way about the supply at the premises."
NO_WATCH = "The control system watches the electricity network only, so there are no device events for water."
DECIDES = "The control room engineer decides which device to look at, sends the crews and restores supply."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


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
    """The read of the triage case, held to the outage asked for and to the parts the triage is written from."""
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


def _group_is_related(case, group):
    """Related when the calls come from more than one premises, a meter agrees with its call, or the device has an event."""
    return (group["premises_count"] > 1 or bool(group.get("device_events"))
            or any(m["standing"] == "agrees with the call" for m in _reports(case, group)))


def likely_devices(case):
    return [_device(g) for g in case["added_by_the_utility"]["groups"] if _group_is_related(case, g)]


def proposal(case):
    worked = case["added_by_the_utility"]
    if worked["single_premises"]:
        return ONE_PREMISES
    if worked["group_count"] > 1 and not worked["device_all_calls_share"]:
        return MANY_DEVICES
    return ONE_DEVICE


def _row(finding, shows, source, mark):
    return {"finding": _plain(finding), "what_the_record_shows": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def triage_rows(case):
    """Every row of the table, from the system's fields and sentences, in the order of the instructions' steps."""
    worked = case["added_by_the_utility"]
    groups, rows = worked["groups"], []
    check = worked.get("outage_device_check")
    # 1. The device each group of calls is fed through.
    for g in groups:
        calls = [c["call_id"] for c in g.get("calls", [])] or [c["id"] for u in g["usage_points"] for c in _calls_of(case, u)]
        if _water(g):
            finding, source = "Calls in water supply zone " + g["zone_id"], [g["zone_id"]] + ([_device(g)] if g.get("main") else []) + calls
        else:
            finding, source = "Calls fed through " + g["lowest_common_device"], [g["lowest_common_device"]] + calls
        shows = g["sentence"] + (" " + check["sentence"] if check and check.get("sentence") else "")
        rows.append(_row(finding, shows, "; ".join(source), "related" if _group_is_related(case, g) else "checked"))
    if check and check.get("every_call_is_fed_through_it") is False:
        rows.append(_row("Device on the outage and the calls", "%s names %s. %s" % (case["id"], check["device_id_on_the_outage"], check["sentence"]),
                         "%s; %s" % (case["id"], check["device_id_on_the_outage"]), "disagree"))
    # 2. Device events, in time order.
    events = sorted([e for g in groups for e in g.get("device_events", [])], key=lambda e: (e["at"], e["id"]))
    for e in events:
        rows.append(_row("Device event " + e["device_id"], e["sentence"], e["id"], "related"))
    # 3. Life-support and priority customers, each in a row of its own.
    for g in groups:
        people = [("Registered for life support", p) for p in g.get("life_support_usage_points_behind_the_device", [])]
        people += [("Priority customer", p) for p in g.get("priority_usage_points_off_supply", [])]
        for finding, p in people:
            calls = _calls_of(case, p["usage_point_id"])
            shows = "%s, %s, behind %s, to be contacted by %s" % (p["usage_point_id"], p["premises"], p["connected_to"], p["contact_by"])
            if calls:
                shows += "; called " + " and ".join("%s (%s)" % (when(c["received_at"]), c["id"]) for c in calls)
            else:
                shows += "; no call from this usage point is recorded"
            rows.append(_row(finding, shows, "; ".join([p["usage_point_id"]] + [c["id"] for c in calls]), "related"))
    # 4. The meters at the calling premises.
    reports = worked["meter_reports"]
    agree = [m for m in reports if m["standing"] == "agrees with the call"]
    if agree:
        shows = "; ".join("%s at %s, %s %s on %s" % (m["meter_id"], m["usage_point_id"], e["kind"], e["id"], when(e["at"]))
                          for m in agree for e in m["meter_events"] if e["kind"] == "last gasp")
        rows.append(_row("Meters agree with the calls", shows, "; ".join(e["id"] for m in agree for e in m["meter_events"]
                                                                          if e["kind"] == "last gasp"), "related"))
    for m in [m for m in reports if m["standing"] == "disagrees with the call"]:
        said = next((d for d in worked["disagreements"] if d.startswith(m["usage_point_id"] + " ")), m["sentence"])
        source = [c["id"] for c in _calls_of(case, m["usage_point_id"])] + [e["id"] for e in m["meter_events"]]
        rows.append(_row("Call and meter disagree", said, "; ".join(source), "disagree"))
    silent = [m for m in reports if m["standing"] == "cannot be told"]
    if silent:
        rows.append(_row("Meters with no event", "; ".join("%s at %s" % (m["meter_id"], m["usage_point_id"]) for m in silent) + ". " + NO_EVENT_WORDS,
                         "; ".join(m["meter_id"] for m in silent), "nothing found"))
    # 5. Earlier outages on the same device.
    for g in groups:
        for o in g.get("earlier_outages_on_the_device", []):
            rows.append(_row("Earlier outage on the same device", o["sentence"], o["outage_id"], "worth a look"))
    # 6. On the same feeder, not counted.
    for g in groups:
        if g.get("transformers_on_the_feeder_not_behind_the_device"):
            rows.append(_row("On the same feeder, not counted", g["not_counted_sentence"],
                             "; ".join(g["transformers_on_the_feeder_not_behind_the_device"]), "checked"))
    # 7. Looked for, nothing found; or not looked for, for water.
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
    return rows


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    groups = worked["groups"]
    named = ("names %s" % case["device_id"]) if case.get("device_id") else "names no device"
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
    people = [(p, "registered for life support") for g in groups for p in g.get("life_support_usage_points_behind_the_device", [])]
    people += [(p, "a priority customer") for g in groups for p in g.get("priority_usage_points_off_supply", [])]
    if people:
        lines.append("Behind the device: " + "; ".join("%s (%s), %s" % (p["usage_point_id"], p["premises"], what) for p, what in people) + ".")
    else:
        lines.append("No usage point registered for life support and no priority customer is behind the device.")
    settle = worked["disagreements"][:]
    check = worked.get("outage_device_check")
    if check and check.get("every_call_is_fed_through_it") is False:
        settle.append(check["sentence"])
    lines.append(DECIDES + (" To settle first: " + " ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_outage_triage, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"outage_id": case["id"], "rows": triage_rows(case), "likely_devices": likely_devices(case),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The outage system did not say that the triage of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was written. "
                         "Read the triages on the outage before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the triage is saved as a draft. The outage is unchanged." % draft["version"],
        "", "Draft outage triage. For the control room engineer. Not issued.", "",
        "| # | Finding | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["finding"], r["what_the_record_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names OUT-7001"   prints the outage id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_outage_id(" ".join(sys.argv[1:])))
