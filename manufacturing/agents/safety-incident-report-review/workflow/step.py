"""Safety Incident Report Review, the code steps of the workflow. Plain Python, standard library only.

The company's EHS system already does the whole of this job but the writing. One read of an incident report's
review gives the report as held and what the system worked out: whether it was reported in time (SI-1), whether it is
reportable to the regulator (SI-2), the regulator's report against its due date (SI-3), the witness statements (SI-4) and
the immediate actions (SI-5), each with the rule, a standing in the words of the marks, a sentence and a source with its
facts, the headline, who decides, and the proposal the rules give. The account in the reporter's words is quoted in the
headline and judged nowhere. So code writes every row of the review, and the workflow has no model step.

find_incident(message)          the one safety incident report the message names, such as SIR-2101
checked_read(case, asked)       holds the read to the safety incident report asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each row the system gives, in its order
save_body(case)                 the body of save_incident_review: the id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_incident_review returns and saved what save_incident_review returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

IDS = r"(?i)\bSIR-\d+\b(?!-\d)"
AUTHOR = "Safety Incident Report Review (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "incident_id"
MARKS = ("in time", "late", "reportable", "not reportable", "cannot tell", "filed", "due", "overdue", "recorded", "missing")
EXCEPTIONS = ("late", "reportable", "cannot tell", "due", "overdue", "missing")
PROPOSALS = ("for the safety manager, a regulator report overdue", "for the safety manager, cannot tell: days lost not recorded", "for the safety manager, a regulator report to file by its due date", "for the safety manager, report incomplete", "for the safety manager, report complete")
RULES = ("SI-1", "SI-2", "SI-3", "SI-4", "SI-5", "SI-6")
HEADING = "Draft incident report review. For the safety manager. Nothing filed."
SAVED = "of the incident report review is saved as a draft. Nothing was filed with the regulator and the report is as it was."
NOTHING_OPEN = "No row is late, reportable, cannot tell, due, overdue or missing, by the system's measure."
READ_KEYS = ("id", "kind", "line_id", "occurred_at", "reported_at", "title", "days_lost", "statements", "regulator_report", "added_by_the_company")
WORKED_KEYS = ("headline", "check_rows", "standing_by_row", "proposal_the_rules_give", "decides")
ROW_KEYS = ("item", "rule", "standing", "sentence", "source", "facts")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_incident(message):
    """The one safety incident report id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (incident_id: SIR-2101 or incident_id SIR-2101), in the form as JSON ({"incident_id": "SIR-2101"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(IDS, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no safety incident report. Give its id, for example SIR-2101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one safety incident report, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _rows(case):
    return _worked(case)["check_rows"]


def _row_faults(case):
    """Each standing held to the facts beside it: the time to report to 24 hours, reportable to the kind and the days
    lost, the regulator's report to its due date, the statements to their count, the actions to whether they are recorded."""
    faults = []
    points = []
    for r in _rows(case):
        f, point, standing = r["facts"], r["item"], r["standing"]
        points.append(point)
        if point == "reported":
            want = "in time" if f["minutes"] <= 24 * 60 else "late"
        elif point == "reportable to the regulator":
            if f["kind"] == "dangerous occurrence":
                want = "reportable"
            elif f["kind"] == "near miss":
                want = "not reportable"
            elif f.get("days_lost") is None:
                want = "cannot tell"
            else:
                want = "reportable" if f["days_lost"] > 7 else "not reportable"
        elif point == "regulator report":
            want = "filed" if f.get("filed") else ("overdue" if f.get("days_past_due", 0) > 0 else "due")
        elif point == "witness statements":
            want = "recorded" if f.get("count", 0) > 0 else "missing"
        elif point == "immediate actions":
            want = "recorded" if f.get("recorded") else "missing"
        else:
            faults.append("the row %s is not one an incident review gives" % point)
            continue
        if standing != want:
            faults.append("the %s is %s and its facts give %s" % (point, standing, want))
    if points[:2] != ["reported", "reportable to the regulator"] or points[-1] != "immediate actions":
        faults.append("the rows are not the reporting time and whether it is reportable first and the immediate actions last")
    marks = {r["item"]: r["standing"] for r in _rows(case)}
    if (marks.get("reportable to the regulator") == "reportable") != ("regulator report" in marks):
        faults.append("a regulator report row is given only for a reportable incident, and always for one")
    return faults


def _proposal(case):
    """The first of the five proposals of the instructions that holds."""
    marks = [r["standing"] for r in _rows(case)]
    if "overdue" in marks:
        return PROPOSALS[0]
    if "cannot tell" in marks:
        return PROPOSALS[1]
    if "due" in marks:
        return PROPOSALS[2]
    if "late" in marks or "missing" in marks:
        return PROPOSALS[3]
    return PROPOSALS[4]


def checked_read(case, asked=""):
    """The read of the safety incident report with its check worked out, held to the safety incident report asked for and to the parts the check is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read of the safety incident report did not come back as one safety incident report with its check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the safety incident report that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["check_rows"]:
        raise SystemExit("The EHS system gives no row for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
    faults = []
    for r in worked["check_rows"]:
        lacks = [k for k in ROW_KEYS if k not in r] if isinstance(r, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("a row lacks %s" % ", ".join(lacks))
        elif r["standing"] not in MARKS:
            faults.append('the row %s has the standing "%s", which is not one of: %s' % (r["item"], r["standing"], ", ".join(MARKS)))
        elif not _plain(r["item"]) or not _plain(r["sentence"]) or not _plain(r["source"]):
            faults.append("a row of %s has no point, sentence or source" % r["rule"])
        elif r["rule"] not in RULES:
            faults.append("the row %s turns on %s, which is not one of the rules %s" % (r["item"], r["rule"], ", ".join(RULES)))
    if not faults and len({r["item"] for r in worked["check_rows"]}) != len(worked["check_rows"]):
        faults.append("two rows have the same point")
    if not faults and worked["standing_by_row"] != {r["item"]: r["standing"] for r in worked["check_rows"]}:
        faults.append("the standing of each row is not the standing the read gives by row")
    if not faults:
        faults += _row_faults(case)
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks of the rows give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def check_rows(case):
    """One row for each row the system gives, in its order. The Point is the system's item, what the records show is the
    system's sentence whole, the Rule and the Source are the system's, and the mark is its standing."""
    return [{"point": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]) or "-",
             "source": _plain(r["source"]) or "-", "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """Three lines; the Saved line is the fourth and is written once the system has said the draft was saved. The first
    is the system's headline, the second names each row to look at by its point, its rule and its mark, and the third is
    the system's sentence on who decides."""
    worked = _worked(case)
    looks = ["%s (%s): %s" % (r["item"], r["rule"], r["standing"]) for r in _rows(case) if r["standing"] in EXCEPTIONS]
    return [_plain(worked["headline"]), "To look at: %s." % "; ".join(looks) if looks else NOTHING_OPEN,
            _plain(worked["decides"])]


def save_body(case):
    """The fields of save_incident_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {ID_FIELD: case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The EHS system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", ID_FIELD)}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get(ID_FIELD, case["id"]) != case["id"]:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on it before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "",
        "| # | Point | What the records show | Rule | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["point"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json            prints the body of the save
    # python step.py "Review safety incident report SIR-2101."   prints the id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_incident(" ".join(sys.argv[1:])))
