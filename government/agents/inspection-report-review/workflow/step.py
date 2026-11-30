"""Inspection Report Review, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of an inspection report
gives the report as filed with each finding (the inspector's note, any reading, the probe log or photo record attached,
whether it was put right, the standard item), and what the system worked out: the business name, the address, the
inspector by name and role, the dates written out, for whom the follow-up is, and for each finding the item's words and
severity, the earlier findings of the same item at the premises with their dates and whether each is inside the window,
the first day of the window, whether it is a repeat, the follow-up in the words of the table with the last date of a
re-inspection, and a sentence. So code writes every row of the follow-up and every line of the summary from those fields
and sentences, and the workflow has no model step.

find_report_id(message)          the one inspection report id in the message
checked_read(report, asked_for)  holds the read to the report asked for, or stops
follow_up_rows(report)           the rows of the table, one for each finding in the report's order
proposal(report)                 the one proposal, for the manager of the report's kind
save_body(report)                the fields of save_inspection_follow_up: rows, proposal, summary, author
render_reply(report, saved)      the reply, in the shape the agent's instructions set

report is what get_inspection_report_review returns and saved what save_inspection_follow_up returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REPORT_ID = r"\bINR-\d{4}\b"
AUTHOR = "Inspection Report Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
SETTLE = ("standard silent", "records disagree")
MANAGERS = ("environmental health manager", "building control officer")
READ_KEYS = ("id", "premises_id", "business_id", "kind", "inspector_id", "purpose", "findings", "added_by_the_authority")
WORKED_KEYS = ("business_name", "premises_address", "inspector", "inspected_written_out", "filed_written_out", "for_whom",
               "finding_measures", "findings_to_settle_first", "sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if not text or text.endswith(".") else text + "."


def find_report_id(message):
    """The one inspection report id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REPORT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one inspection report by its id, for example INR-5401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(report, asked_for=""):
    """The read of the inspection report, held to the report asked for and to the parts the follow-up is written from.
    Every finding of the report must have its one measure, in the report's order."""
    report = _loaded(report)
    if not isinstance(report, dict) or not report.get("id"):
        raise SystemExit("The read of the inspection report did not come back as one report. %s" % NOTHING)
    if asked_for and report["id"] != asked_for:
        raise SystemExit("The message names %s and the report that was read is %s. %s" % (asked_for, report["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in report]
    missing += [k for k in WORKED_KEYS if k not in (report.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the follow-up is written from. %s"
                         % (report["id"], ", ".join(missing), NOTHING))
    findings = [f.get("id") for f in report["findings"]]
    measured = [m.get("finding_id") for m in report["added_by_the_authority"]["finding_measures"]]
    if not findings or findings != measured:
        raise SystemExit("The findings of %s and the system's measures of them do not match one for one. %s"
                         % (report["id"], NOTHING))
    if _manager(report) not in MANAGERS:
        raise SystemExit("The read of %s does not say whether the follow-up is for the environmental health manager or "
                         "the building control officer. %s" % (report["id"], NOTHING))
    return report


def _manager(report):
    """The environmental health manager or the building control officer, as the system names them."""
    return _plain(report["added_by_the_authority"]["for_whom"]).replace("the ", "", 1)


def _measures(report):
    return report["added_by_the_authority"]["finding_measures"]


def _shows(finding, measure):
    """What the report shows: the finding as filed, then the system's sentence for it, whole."""
    parts = ["Inspector's note: " + _sentence(finding.get("note"))]
    attached = finding.get("attachment") or {}
    if attached.get("kind") == "probe log":
        parts.append("Probe log %s at %s: %.1f °C." % (attached.get("reference"), attached.get("time"), attached.get("reading_c")))
    elif attached.get("kind"):
        parts.append("%s %s shows %s." % (attached["kind"][0].upper() + attached["kind"][1:], attached.get("reference"),
                                          _plain(attached.get("shows")).rstrip(".")))
    if finding.get("put_right_during_inspection") and "Put right during the inspection" not in measure["sentence"]:
        parts.append("Put right during the inspection.")
    parts.append(_sentence(measure["sentence"]))
    return " ".join(parts)


def _item_and_severity(measure):
    """The standard item and its severity as the system gives them; a hyphen where no item covers the finding."""
    if measure["follow_up"] == "standard silent" or not measure.get("standard_item"):
        return "-"
    if measure["follow_up"] == "records disagree":
        return "%s; no severity is applied" % measure["standard_item"]
    if measure.get("severity") == "meets the item":
        return "%s; the reading meets the item" % measure["standard_item"]
    return "%s, %s" % (measure["standard_item"], measure.get("severity"))


def _earlier(measure, premises_id):
    """Each earlier finding of the same item here with its report and date, then the window and whether this is a repeat."""
    if measure["follow_up"] == "standard silent" or not measure.get("standard_item"):
        return "-"
    earlier = measure.get("earlier_findings") or []
    out = ["%s in %s on %s, %s the window" % (e["finding_id"], e["report_id"], e["inspected_written_out"],
                                             "inside" if e.get("inside_the_window") else "before") for e in earlier]
    if not earlier:
        out.append("no earlier finding of %s at %s" % (measure["standard_item"], premises_id))
    out.append("the window starts on %s" % measure["repeat_window_starts_written_out"])
    out.append("a repeat" if measure.get("repeat") else "not a repeat")
    return "; ".join(out)


def follow_up_rows(report):
    """One row for each finding, in the report's order, each written from the report and the system's measure of it."""
    findings = {f["id"]: f for f in report["findings"]}
    return [{"finding": m["finding_id"],
             "what_the_report_shows": _plain(_shows(findings[m["finding_id"]], m)),
             "standard_item_and_severity": _plain(_item_and_severity(m)),
             "earlier_findings_here": _plain(_earlier(m, report["premises_id"])),
             "proposed_follow_up": _plain(m["follow_up"])} for m in _measures(report)]


def _to_settle(report):
    return [m["finding_id"] for m in _measures(report) if m["follow_up"] in SETTLE]


def proposal(report):
    """For the manager of the report's kind: a finding to settle first, or every finding has a follow-up."""
    return "for the %s, %s" % (_manager(report), "a finding to settle first" if _to_settle(report)
                               else "every finding has a follow-up")


def summary_lines(report):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = report["added_by_the_authority"]
    inspector = worked["inspector"] or {}
    lines = ["%s, a %s inspection of %s %s at %s, %s, by %s %s, %s, inspected %s, filed %s, %s." % (
        report["id"], report["kind"], report["business_id"], worked["business_name"], report["premises_id"],
        worked["premises_address"], inspector.get("id"), inspector.get("name"), inspector.get("role"),
        worked["inspected_written_out"], worked["filed_written_out"], report["purpose"]), worked["sentence"]]
    settle = []
    for m in _measures(report):
        if m["follow_up"] == "records disagree":
            settle.append("%s to settle first: the inspector's note and the probe log give different readings" % m["finding_id"])
        elif m["follow_up"] == "standard silent":
            settle.append("%s to settle first: no item of the inspection standard covers it" % m["finding_id"])
    lines.append("; ".join(settle) + "." if settle else "Every finding has a follow-up.")
    manager = _manager(report)
    decide = "The %s decides on each follow-up and considers any notice" % manager
    lines.append(decide + ("; %s to be settled first." % " and ".join(_to_settle(report)) if settle else "."))
    return [_plain(line) for line in lines]


def save_body(report):
    """The fields of save_inspection_follow_up, each given to the Tool step as its own argument."""
    report = _loaded(report)
    return {"report_id": report["id"], "rows": follow_up_rows(report), "proposal": proposal(report),
            "summary": "\n".join(summary_lines(report)), "drafted_by": AUTHOR}


def render_reply(report, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    report, saved = _loaded(report), _loaded(saved)
    body = save_body(report)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the follow-up of %s was saved. No reply was written. %s"
                         % (report["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "report_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved follow-up of %s, version %s, does not hold the follow-up that was built. No reply was "
                         "written. Read the follow-ups on the report before relying on any of them."
                         % (report["id"], draft["version"]))
    out = ["Summary"] + summary_lines(report) + [
        "Saved: version %s of the follow-up is saved as a draft. No notice was served and no visit booked." % draft["version"],
        "", "Draft inspection follow-up. For the %s. Not issued." % _manager(report), "",
        "| # | Finding | What the report shows | Standard item and severity | Earlier findings here | Proposed follow-up |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["finding"], r["what_the_report_shows"], r["standard_item_and_severity"],
                                              r["earlier_findings_here"], r["proposed_follow_up"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py report.json                          prints the body of the save
    # python step.py "a message that names INR-5401"      prints the report id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_report_id(" ".join(sys.argv[1:])))
