"""Exit and Offboarding Checklist, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a leaver gives every row of the check: the notice, the holiday,
the handover, each asset, the access, the final pay, the exit interview and the final statement, then a control point
row for a final statement marked ready while an asset is still allocated and a personal data point row for a withheld
note, each with the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal
its rules give. What was said at an exit interview, a reason for leaving beyond the record's words and a note marked as
holding personal details never leave the system. Nothing is left for a model to judge. The code here does the rest:

find_leaver_id(message)        the one leaver id in the message, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the leaver and to the rules' order, or stops
save_body(read, asked_for)     the body of save_offboarding_check
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_offboarding_check returns and saved what save_offboarding_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

LEAVER_ID = r"\bLVR-\d{4}\b"
AUTHOR = "Exit and Offboarding Checklist (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("met", "not met", "owed", "overtaken", "nothing owed", "reported done", "open", "due today", "late", "disagree",
         "rules silent", "control point", "personal data point")
PROPOSALS = ("for the HR operations officer, on track for the last day", "for the HR operations officer, steps to chase",
             "for the HR operations officer, hold the final statement", "for the HR operations officer, the records disagree",
             "for the HR operations officer, the rules do not cover it")
STEPS = r"OB-1 OB-2 OB-3 (OB-4 )*OB-5 OB-6 OB-7 OB-8 (OB-8 )?(OB-9 )?"   # the rules of the rows, in order: each asset is an OB-4 row
NAMED_IN_THE_SUMMARY = ("not met", "disagree", "rules silent", "owed", "overtaken", "late", "due today")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft offboarding check. For the HR operations officer. Not issued."
COLUMNS = "| # | Step | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. On a cluster an MCP tool's output
    comes as {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def written_date(value):
    """2026-10-16 as 16 Oct 2026, and 2026-10-16T10:00 as 16 Oct 2026 at 10:00. Any other text is given as it is."""
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}:\d{2}).*)?", str(value or ""))
    if not found:
        return _plain(value)
    day = "%d %s %s" % (int(found.group(3)), MONTHS[int(found.group(2)) - 1], found.group(1))
    return day + (" at " + found.group(4) if found.group(4) else "")


def find_leaver_id(message):
    """The one leaver id the message names. It is taken by one pattern from anywhere in the message, so the bare id, a
    sentence that holds it, "leaver_id: LVR-5901" and the form as JSON all give it. No id, or two different ids, stops
    the run."""
    found = sorted(set(re.findall(LEAVER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one leaver by its id, for example LVR-5901. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the leaving rules give for these rows: rules silent, then disagree, then a control point, then a
    step late or the notice not met, otherwise on track for the last day."""
    marks = [r.get("standing") for r in rows]
    if "rules silent" in marks:
        return PROPOSALS[4]
    if "disagree" in marks:
        return PROPOSALS[3]
    if "control point" in marks:
        return PROPOSALS[2]
    if "late" in marks or (rows and rows[0].get("standing") == "not met"):
        return PROPOSALS[1]
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the leaver that was read. Returns the rows in the rules' order: the notice, the holiday,
    the handover, each asset, the access, the final pay, the exit interview, the final statement, the control point and
    the withheld note. Any fault stops the run before anything is saved. No figure is worked out here and no row is
    judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The leaver was not read. %s" % NOTHING)
    lid, added = read["id"], read["added_by_the_company"]
    if asked_for and lid != asked_for:
        raise SystemExit("The message names %s and the leaver that was read is %s. %s" % (asked_for, lid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows) or not isinstance(read.get("employee"), dict):
        raise SystemExit("The system gave no rows or no employee for leaver %s. %s" % (lid, NOTHING))
    faults = []
    if not re.fullmatch(STEPS, "".join("%s " % r.get("rule") for r in rows)):
        faults.append("the rows are not the notice, the holiday, the handover, each asset, the access, the final pay, the exit "
                      "interview and the final statement in that order")
    kinds = [r.get("standing") for r in rows]
    if kinds.count("control point") > 1 or ("control point" in kinds and rows[kinds.index("control point")].get("rule") != "OB-8"):
        faults.append("a control point row is not the one on the final statement")
    if ("personal data point" in kinds) != bool(read.get("notes_withheld")) or kinds.count("personal data point") > 1:
        faults.append("the withheld note row does not match the count of notes withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
        if row.get("standing") == "control point" and "no one is accused" not in str(row.get("sentence")):
            faults.append("the control point row does not say that no one is accused")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's check of leaver %s does not hang together: %s. %s" % (lid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the leaver, what the records show, the control point and the
    withheld note, and who acts."""
    emp, added = read["employee"], read["added_by_the_company"]
    out = ["Leaver %s: %s, %s, %s, reason as the record words it: %s, last day %s. %s"
           % (read["id"], _plain(emp.get("employee")), _plain(emp.get("title")), _plain(emp.get("grade")), _plain(read.get("reason")),
              written_date(read.get("last_day")), _plain(added.get("last_day_sentence")))]
    found = []
    for mark in NAMED_IN_THE_SUMMARY:
        items = [_plain(r["item"]) for r in rows if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every step is reported done or open and not yet due"))
    points = ["Control point: %s, as %s shows it" % (_plain(r["item"]).lower(), _plain(r.get("source")) or "the record")
              for r in rows if r["standing"] == "control point"]
    points += ["Personal data point: a note on the leaver record withheld by the system and not used"
               for r in rows if r["standing"] == "personal data point"]
    if points:
        out.append("%s. The record only, and no one is accused." % "; ".join(points))
    out.append("Each step's owner reports a step; payroll marks the final statement; the HR operations officer chases.")
    return out


def save_body(read, asked_for=""):
    """The body of save_offboarding_check: one row for each row the system gives, with its step, sentence, rule and mark
    as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"step": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r.get("rule")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    lid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for leaver %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the checks saved on the leaver before relying on any of them."
                             % (lid, draft["version"]))
        return "Saved: version %s of the offboarding check is saved as a draft. No step was changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the check of leaver %s was saved. No reply was written." % lid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["step"], row["what_the_records_show"], row["rule"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                         prints the body of the save
    # py step.py "a message that names LVR-5901"   prints the leaver id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_leaver_id(" ".join(sys.argv[1:])))
