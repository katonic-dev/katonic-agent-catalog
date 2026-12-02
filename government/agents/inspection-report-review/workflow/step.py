"""Inspection Report Review, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of an inspection report
gives each finding as filed (the inspector's note, any reading, the probe log or the photo record, whether it was put
right) and, for each, the standard item and its severity, the earlier findings of the same item at the premises with
the window of 24 months, whether it is a repeat, the follow-up and any re-inspection date, each with the system's
sentence; where two readings disagree or no item covers a finding, the system says so. So code writes every row and
every line of the summary from those fields and sentences, and the workflow has no model step. The inspector's notes are
given as filed; nothing in the review judges them or names a cause.

find_report_id(message)             the one inspection report id in the message
checked_read(case, asked_for)       holds the read to the report asked for, or stops
follow_up_rows(case)                the rows of the table, one for each finding in the report's order
proposal(case)                      the one proposal, for the manager of the report's kind
save_body(case)                     the arguments of save_inspection_follow_up
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_inspection_report_review returns and saved what save_inspection_follow_up returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REPORT_ID = r"\bINR-\d{4}\b"
AUTHOR = "Inspection Report Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
MANAGERS = {"food": "the environmental health manager", "building": "the building control officer"}
SETTLE = ("records disagree", "standard silent")
READ_KEYS = ("id", "kind", "premises_id", "business_id", "purpose", "findings", "added_by_the_authority")
WORKED_KEYS = ("business_name", "premises_address", "inspector", "inspected_written_out", "filed_written_out",
               "finding_measures", "findings_to_settle_first", "sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def find_report_id(message):
    """The one inspection report id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REPORT_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one inspection report by its id, for example INR-5401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the inspection report, held to the report asked for and to the parts the follow-up is written from:
    every finding of the report has the system's measure."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the inspection report did not come back as one report. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the report that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the follow-up is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if case["kind"] not in MANAGERS:
        raise SystemExit("%s is a %s report, and the follow-up is written only for a food or a building report. %s"
                         % (case["id"], case["kind"], NOTHING))
    measured = [m["finding_id"] for m in worked["finding_measures"]]
    if not case["findings"] or measured != [f["id"] for f in case["findings"]]:
        raise SystemExit("The read of %s does not give the system's measure for each finding of the report. %s" % (case["id"], NOTHING))
    return case


def _as_filed(finding):
    """The finding as filed: the note, any reading, the probe log or the photo record, and whether it was put right."""
    parts = [_plain(finding.get("note")).rstrip(".")]
    if finding.get("reading_c") is not None:
        parts.append("reading %s °C" % finding["reading_c"])
    attached = finding.get("attachment") or {}
    if attached.get("kind") == "probe log":
        parts.append("probe log %s at %s, %s °C" % (attached.get("reference"), attached.get("time"), attached.get("reading_c")))
    elif attached:
        parts.append("%s %s, which shows %s" % (attached.get("kind"), attached.get("reference"), _plain(attached.get("shows"))))
    if finding.get("put_right_during_inspection"):
        parts.append("put right during the inspection")
    return "; ".join(p for p in parts if p) + "."


def _item(measure):
    if measure["follow_up"] == "standard silent" or not measure.get("standard_item"):
        return "-"
    if measure["follow_up"] == "records disagree":
        return "%s, no severity applied" % measure["standard_item"]
    return "%s, %s" % (measure["standard_item"], measure.get("severity") or "no severity given")


def _earlier(measure):
    if measure.get("repeat") is None:
        return "-"
    named = ["%s in %s on %s, %s" % (e["finding_id"], e["report_id"], e["inspected_written_out"],
                                     "inside the window" if e["inside_the_window"] else "before the window")
             for e in measure["earlier_findings"]] or ["no earlier finding"]
    return "; ".join(named + ["the window starts %s" % measure["repeat_window_starts_written_out"],
                              "a repeat" if measure["repeat"] else "not a repeat"])


def follow_up_rows(case):
    """One row for each finding, in the report's order, from the finding as filed and the system's measure of it."""
    measures = {m["finding_id"]: m for m in case["added_by_the_authority"]["finding_measures"]}
    rows = []
    for finding in case["findings"]:
        m = measures[finding["id"]]
        rows.append({"finding": finding["id"], "what_the_report_shows": _cell("%s %s" % (_as_filed(finding), _sentence(m["sentence"]))),
                     "standard_item_and_severity": _cell(_item(m)), "earlier_findings_here": _cell(_earlier(m)),
                     "proposed_follow_up": _plain(m["follow_up"])})
    return rows


def manager(case):
    return MANAGERS[case["kind"]]


def proposal(case):
    """For the manager of the report's kind: a finding to settle first, or every finding has a follow-up."""
    settle = any(m["follow_up"] in SETTLE for m in case["added_by_the_authority"]["finding_measures"])
    return "for %s, %s" % (manager(case), "a finding to settle first" if settle else "every finding has a follow-up")


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    inspector = worked["inspector"]
    lines = ["%s, a %s report: %s %s at %s, %s; inspected by %s %s, %s, on %s, filed %s; %s." % (
        case["id"], case["kind"], case["business_id"], worked["business_name"], case["premises_id"], worked["premises_address"],
        inspector["id"], inspector["name"], inspector["role"], worked["inspected_written_out"], worked["filed_written_out"],
        case["purpose"]), _sentence(worked["sentence"])]
    why = {"records disagree": "the records disagree", "standard silent": "no item covers it"}
    settle = [m for m in worked["finding_measures"] if m["follow_up"] in SETTLE]
    lines.append("To settle first: %s." % "; ".join("%s, %s" % (m["finding_id"], why[m["follow_up"]]) for m in settle)
                 if settle else "Every finding has a follow-up.")
    lines.append("%s decides on each follow-up and considers any notice%s." % (
        manager(case)[0].upper() + manager(case)[1:], ", and settles %s first" % " and ".join(m["finding_id"] for m in settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_inspection_follow_up: the report's id, which the tool puts in the path, then each field of
    the body by itself."""
    case = _loaded(case)
    return {"report_id": case["id"], "rows": follow_up_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the follow-up of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("report_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved follow-up of %s, version %s, does not hold the follow-up that was built. No reply was written. "
                         "Read the follow-ups on the report before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the follow-up is saved as a draft. No notice was served and no visit booked." % draft["version"],
        "", "Draft inspection follow-up. For %s. Not issued." % manager(case),
        "", "| # | Finding | What the report shows | Standard item and severity | Earlier findings here | Proposed follow-up |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["finding"], r["what_the_report_shows"], r["standard_item_and_severity"],
                                                r["earlier_findings_here"], r["proposed_follow_up"]) for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names INR-5401"        prints the report id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_report_id(" ".join(sys.argv[1:])))
