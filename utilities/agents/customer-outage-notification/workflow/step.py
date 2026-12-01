"""Customer Outage Notification, the code steps of the workflow. Plain Python, standard library only.

The utility's outage system already does the whole of this job but the writing. One read of the notice case gives the
outage as recorded, who is affected with the usage points registered for life support or the priority customers, each
estimate with the minutes it moved, the notices and phone calls recorded, a measure for each notice rule with its
sentence, and the rows: who is to be told, how, under which rule, the last time to send, the standing, the template,
the value of every gap of the template and the template's text with those values put in. Then the notice rules and the
templates. So code writes every row, every notice, the summary and the proposal, and the workflow has no model step.

find_outage_id(message)          the one outage id in the message
checked_read(case, asked_for)    holds the read to the outage asked for and to its own templates, or stops
save_body(case)                  the body of save_outage_notices: rows, proposal, summary, author
render_reply(case, saved)        the reply, in the shape the agent's instructions set
version_to_send(case, saved)     the version the save gave and the count of notices in it, for the send after approval

case is what get_outage_notice_case returns and saved what save_outage_notices returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

OUTAGE_ID = r"\bOUT-\d{4}\b"
AUTHOR = "Customer Outage Notification (workflow form)"
NOTHING = "No notice was drafted and nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MARKS = ("due now", "inside the term", "term missed", "no notice needed", "not stated")
WITH_NOTICE = ("due now", "inside the term", "term missed")
APPROVE_AND_SEND = "for the duty manager to approve and send"
TERM_IS_MISSED = "for the duty manager, a notice term is missed"
NO_AREA_NOTICE = "for the duty manager, no area notice is needed"
READ_KEYS = ("id", "kind", "service", "status", "title", "start", "end", "device_id", "area_id", "main_id", "switching_plan_id",
             "customers_affected", "customers_affected_basis", "estimates", "water_point", "notices_sent", "phone_calls",
             "added_by_the_utility", "notice_rules", "notice_templates")
WORKED_KEYS = ("affected", "estimates_worked_out", "notices_recorded", "phone_calls_recorded", "rule_measures", "rows", "sentence")
ROW_KEYS = ("who_is_told", "usage_point_id", "how", "rule_id", "last_time_to_send", "standing", "template_id", "sentence",
            "template_values", "template_text_with_the_values")
GAP = r"\{([a-z_]+)\}"
APPROVES = "The duty manager approves the notices and sends them after approving."
NO_NOTICE = "No notice is drafted: the rules ask for none."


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


def at(iso):
    """2026-11-30T11:30 as 11:30 on 30 Nov 2026, as the templates write a time."""
    return "%s on %s" % (iso[11:16], when(iso[:10]))


def find_outage_id(message):
    """The one outage id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(OUTAGE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one outage by its id, for example OUT-7001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def filled(text, values):
    """A template's text with the value of every gap put in, one space between words. A gap with no value stops."""
    gaps = [g for g in re.findall(GAP, text) if g not in values]
    if gaps:
        raise SystemExit("The system gives no value for %s of its template. %s" % (", ".join(gaps), NOTHING))
    return _plain(re.sub(GAP, lambda found: str(values[found.group(1)] or ""), text))


def _people(case):
    """Each usage point registered for life support and each priority customer the system names among the affected."""
    out = []
    for group in case["added_by_the_utility"]["affected"]:
        out += [("registered for life support", p) for p in group.get("life_support_usage_points") or []]
        out += [("a priority customer", p) for p in group.get("priority_usage_points") or []]
    return out


def _rule(case, rule_id):
    return next((m for m in case["added_by_the_utility"]["rule_measures"] if m.get("rule_id") == rule_id), {})


def checked_read(case, asked_for=""):
    """The read of the notice case, held to the outage asked for, to its own rules and templates, and to its rows."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the outage did not come back as one outage. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the outage that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the notices are written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    if not worked["rows"] or case["status"] == "restored":
        raise SystemExit("%s %s" % (_plain(worked["sentence"]), NOTHING))
    rules = {r["id"] for r in case["notice_rules"]}
    templates = {t["id"]: t for t in case["notice_templates"]}
    faults = []
    for n, row in enumerate(worked["rows"], start=1):
        who = "row %d (%s)" % (n, row.get("who_is_told") or "no party")
        lacks = [k for k in ROW_KEYS if k not in row]
        if lacks or not row["who_is_told"]:
            faults.append("%s lacks %s" % (who, ", ".join(lacks) or "who is told"))
            continue
        if row["standing"] not in MARKS:
            faults.append("%s has the standing %r, which is not one of the five marks" % (who, row["standing"]))
        if row["rule_id"] not in rules:
            faults.append("%s names %s, which is not a rule of the read" % (who, row["rule_id"]))
        if row["standing"] in WITH_NOTICE:
            template = templates.get(row["template_id"])
            if not template:
                faults.append("%s is owed a notice and names no template of the read" % who)
            elif filled(template["text"], row["template_values"] or {}) != _plain(row["template_text_with_the_values"]):
                faults.append("%s: the system's text is not its template %s filled with its values" % (who, row["template_id"]))
            elif "{" in row["template_text_with_the_values"] or "}" in row["template_text_with_the_values"]:
                faults.append("%s: a gap of the template is left in the text" % who)
        elif row["template_id"] or (row["template_text_with_the_values"] or "").strip():
            faults.append("%s is marked %s and still names a template or a text" % (who, row["standing"]))
    for what, person in _people(case):
        if not any(r.get("usage_point_id") == person["usage_point_id"] for r in worked["rows"]):
            faults.append("%s is %s and has no row of its own" % (person["usage_point_id"], what))
    notices = [r for r in worked["rows"] if r.get("standing") in WITH_NOTICE]
    if case["kind"] == "unplanned":
        held = sorted(case["estimates"], key=lambda e: e["given_at"])
        for row in notices:
            value = (row.get("template_values") or {}).get("estimated_restoration")
            if not held and "supply back by" in (row.get("template_text_with_the_values") or ""):
                faults.append("%s gives a time supply is back, and no estimate is held" % row["who_is_told"])
            if held and value is not None and value != at(held[-1]["estimated_restoration"]):
                faults.append("%s gives %s, which is not the estimate held now" % (row["who_is_told"], value))
    if case["water_point"]:
        for row in [r for r in notices if r.get("how", "").startswith("phone call")]:
            if case["water_point"] not in (row.get("template_text_with_the_values") or ""):
                faults.append("%s is a phone call that does not give the bottled water point" % row["who_is_told"])
    if faults:
        raise SystemExit("The notices of %s cannot be written from this read: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def table_rows(case):
    """One row for each row the system gives, in its order, with the system's standing as the mark and the system's text."""
    out = []
    for row in case["added_by_the_utility"]["rows"]:
        notice = row["standing"] in WITH_NOTICE
        out.append({"who_is_told": _plain(row["who_is_told"]), "how": _plain(row["how"]) or "-", "rule_id": row["rule_id"],
                    "last_time_to_send": _plain(row["last_time_to_send"]) or "-", "mark": row["standing"],
                    "template_id": row["template_id"] if notice else None,
                    "notice_text": _plain(row["template_text_with_the_values"]) if notice else ""})
    return out


def proposal(case):
    rows = case["added_by_the_utility"]["rows"]
    if any(r["standing"] == "term missed" for r in rows):
        return TERM_IS_MISSED
    if all(r["standing"] == "no notice needed" for r in rows) and _rule(case, "NR-6").get("applies") is True:
        return NO_AREA_NOTICE
    return APPROVE_AND_SEND


def summary_lines(case):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    rows = worked["rows"]
    # 1. The outage.
    if case["kind"] == "planned" and case.get("end"):
        timing = "on %s from %s to %s" % (when(case["start"][:10]), case["start"][11:16], case["end"][11:16])
        if case["end"][:10] != case["start"][:10]:
            timing = "from %s to %s" % (when(case["start"]), when(case["end"]))
    else:
        timing = "started %s" % when(case["start"])
    if case["area_id"] or case["main_id"]:
        where = "in supply zone %s" % case["area_id"] if case["area_id"] else ""
        where += (" on main %s" % case["main_id"]) if case["main_id"] else ""
    elif case["device_id"]:
        where = "on %s" % case["device_id"]
    else:
        where = "naming no device"
    if case["switching_plan_id"]:
        where += " under switching plan %s" % case["switching_plan_id"]
    lines = ["%s, %s: %s %s %s outage, %s, %s, %s." % (case["id"], case["title"], "an" if case["kind"][:1] in "aeiou" else "a",
                                                        case["kind"], case["service"], case["status"], timing, where.strip())]
    # 2. Who is affected.
    text = "Affected: %s (%s)." % (case["customers_affected"], case["customers_affected_basis"])
    people = _people(case)
    if people:
        for what in ("registered for life support", "a priority customer"):
            named = ["%s (%s)" % (p["usage_point_id"], p["premises"]) for w, p in people if w == what]
            if named:
                text += " %s: %s." % ("Registered for life support" if what.startswith("reg") else "Priority customers", "; ".join(named))
    else:
        text += " No usage point registered for life support and no priority customer is named among them."
    lines.append(text)
    # 3. The notices and phone calls already recorded.
    notices = ["a notice under %s (%s) by %s to %s customers at %s" % (n["rule_id"], n["template_id"], n["channel"], n["customers"],
                                                                         at(n["sent_at"])) for n in worked["notices_recorded"]]
    calls = ["a phone call to %s at %s by %s" % (c["usage_point_id"], at(c["called_at"]), c["called_by"])
             for c in worked["phone_calls_recorded"]]
    lines.append("Recorded so far: %s; %s." % ("; ".join(notices) or "no notice", "; ".join(calls) or "no phone call"))
    # 4. The estimate, or the system's sentence on the last day to send, and a fault at one premises.
    said = []
    if case["kind"] == "planned":
        said.append(_rule(case, "NR-1").get("sentence", ""))
    elif case["estimates"]:
        held = sorted(case["estimates"], key=lambda e: e["given_at"])[-1]
        said.append("The estimate held is %s." % at(held["estimated_restoration"]))
        said += [e["sentence"] for e in worked["estimates_worked_out"] if e.get("moved_by_more_than_60_minutes")]
    elif _rule(case, "NR-4").get("applies") is True:
        said.append(_rule(case, "NR-4")["sentence"])
    else:
        said.append("No estimate of restoration is held.")
    if _rule(case, "NR-6").get("applies") is True:
        said.append(_rule(case, "NR-6")["sentence"])
    lines.append(" ".join(s for s in said if s))
    # 5. What the duty manager must decide.
    text = APPROVES if any(r["standing"] in WITH_NOTICE for r in rows) else "No notice is drafted, so there is nothing to approve or send."
    if any(r["standing"] == "term missed" for r in rows):
        text += (" A notice term is missed: the notices are still drafted, the duty manager decides what follows, and the work "
                 "stays where it is planned.")
    for r in [r for r in rows if r["standing"] not in WITH_NOTICE]:
        text += " For the duty manager to decide, with no notice drafted: %s, %s, %s. %s" % (r["who_is_told"], r["rule_id"],
                                                                                             r["standing"], r["sentence"])
    lines.append(text)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_outage_notices, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"outage_id": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def checked_save(case, saved):
    """The saved draft, once the system said it was applied and it holds exactly the body that was built."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The outage system did not say that the notices of %s were saved. No reply was written and nothing was sent. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "outage_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("outage_id") != case["id"]:
        raise SystemExit("The saved notices of %s, version %s, are not the notices that were built. No reply was written and nothing "
                         "was sent. Read the sets of notices on the outage before relying on any of them." % (case["id"], draft["version"]))
    return draft


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the notices that were built were saved."""
    case = _loaded(case)
    draft = checked_save(case, saved)
    body = save_body(case)
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the notices is saved as a draft. Nothing was sent." % draft["version"],
        "", "Draft customer notices. For the duty manager. Not issued.", "",
        "| # | Who is told | How | Rule | Last time to send | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["who_is_told"], r["how"], r["rule_id"], r["last_time_to_send"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", "The notices"]
    notices = [r for r in body["rows"] if r["notice_text"]]
    for n, r in enumerate(notices, start=1):
        out += ["", "Notice %d" % n, "For %s. Template %s. By %s." % (r["who_is_told"], r["template_id"], r["how"]), r["notice_text"]]
    if not notices:
        out.append(NO_NOTICE)
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


def version_to_send(case, saved):
    """What the send after the duty manager's approval needs from this run: the outage, the version this run saved, and how
    many notices it holds."""
    case = _loaded(case)
    draft = checked_save(case, saved)
    return {"outage_id": case["id"], "draft_version": draft["version"],
            "notice_count": len([r for r in draft["rows"] if (r.get("notice_text") or "").strip()])}


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names OUT-7001"   prints the outage id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_outage_id(" ".join(sys.argv[1:])))
