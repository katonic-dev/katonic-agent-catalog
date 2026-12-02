"""Grievance Case Triage, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a grievance gives every row of the triage: the stage, the three
last dates, the hearer, the specialist route, each related grievance or the one row that says there is none, and a
personal data point row for a withheld note, each with the item, the rule, the standing in the words of the marks and
the system's sentence, then the proposal its rules give. The raiser's statement, the evidence, any witness account and
any note marked as holding personal details never leave the system, and the one-line summary the HR officer wrote is
quoted, never weighed. Nothing is left for a model to judge. The code here does the rest:

find_grievance_id(message)     the one grievance id in the message, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the grievance and to the rules' order, or stops
save_body(read, asked_for)     the body of save_grievance_triage
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_grievance_triage returns and saved what save_grievance_triage returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

GRIEVANCE_ID = r"\bGRV-\d{4}\b"
AUTHOR = "Grievance Case Triage (workflow form)"
NOTHING = "Nothing was triaged or saved."
MARKS = ("informal stage", "formal stage", "met", "due", "overdue", "late", "no conflict", "conflict of interest",
         "specialist route", "does not apply", "counted", "not counted", "disagree", "rules silent", "personal data point")
PROPOSALS = ("for the employee relations lead, the informal stage as routed",
             "for the employee relations lead, the formal stage as routed",
             "for the employee relations lead, a hearer to appoint",
             "for the employee relations lead, to the equality case specialist",
             "for the employee relations lead, the records disagree",
             "for the employee relations lead, the rules do not cover it")
NAMED_IN_THE_SUMMARY = ("due", "overdue", "late", "disagree", "rules silent", "conflict of interest", "specialist route")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft grievance triage. For the employee relations lead. Not issued."
COLUMNS = "| # | Point | What the records show | Rule | Mark |"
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


def find_grievance_id(message):
    """The one grievance id the message names. It is taken by one pattern from anywhere in the message, so the bare id,
    a sentence that holds it, "grievance_id: GRV-5801" and the form as JSON all give it. No id, or two different ids,
    stops the run."""
    found = sorted(set(re.findall(GRIEVANCE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one grievance by its id, for example GRV-5801. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the grievance rules give for these rows: rules silent, then disagree, then a conflict of interest,
    then the specialist route, then the formal stage, otherwise the informal stage. A step overdue or late keeps its
    mark and does not change the proposal."""
    marks = [r.get("standing") for r in rows]
    for mark, proposal in (("rules silent", PROPOSALS[5]), ("disagree", PROPOSALS[4]), ("conflict of interest", PROPOSALS[2]),
                           ("specialist route", PROPOSALS[3]), ("formal stage", PROPOSALS[1])):
        if mark in marks:
            return proposal
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the grievance that was read. Returns the rows: the stage, the three last dates, the
    hearer, the specialist route, the related grievances, then the withheld note. Any fault stops the run before
    anything is saved. No date is worked out here and no row is judged again: the code only checks that the read hangs
    together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The grievance was not read. %s" % NOTHING)
    gid, added = read["id"], read["added_by_the_company"]
    if asked_for and gid != asked_for:
        raise SystemExit("The message names %s and the grievance that was read is %s. %s" % (asked_for, gid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or len(rows) < 7 or not all(isinstance(r, dict) for r in rows) or not isinstance(read.get("raiser"), dict):
        raise SystemExit("The system gave no rows or no raiser for grievance %s. %s" % (gid, NOTHING))
    faults = []
    rules = [r.get("rule") for r in rows]
    withheld = rows[-1].get("standing") == "personal data point"
    related = rules[6:len(rows) - (1 if withheld else 0)]
    if rules[:6] != ["GR-1", "GR-2", "GR-2", "GR-2", rules[4], "GR-5"] or rules[4] not in ("GR-3", "GR-4") \
            or rows[4].get("item") != "Hearer" or not related or set(related) != {"GR-6"}:
        faults.append("the rows are not the stage, the three last dates, the hearer, the specialist route and the related grievances in that order")
    if withheld != bool(read.get("notes_withheld")) or [r.get("standing") for r in rows[:-1]].count("personal data point"):
        faults.append("the withheld note row does not match the count of notes withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
        if row.get("standing") == "conflict of interest" and "no motive" not in str(row.get("sentence")):
            faults.append("the conflict of interest row does not say that it names no motive")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's triage of grievance %s does not hang together: %s. %s" % (gid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the grievance, what the records show, the withheld note, and who
    decides. The HR officer's one-line summary is quoted as it stands."""
    raiser = read["raiser"]
    about = "; ".join("%s, %s" % (_plain(a.get("employee")), _plain(a.get("title"))) for a in read.get("about") or [] if isinstance(a, dict))
    out = ['Grievance %s: raised by %s, %s; category "%s"; about %s; summary as the HR officer wrote it: "%s"; status %s.'
           % (read["id"], _plain(raiser.get("employee")), _plain(raiser.get("title")), _plain(read.get("category")),
              about or "no person", _plain(read.get("summary")), _plain(read.get("status")))]
    stage = rows[0]["standing"]
    found = ["Stage: %s" % stage]
    for mark in NAMED_IN_THE_SUMMARY:
        items = [_plain(r["item"]) for r in rows[1:] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s, each with the system's sentence in its row." % ". ".join(found))
    if any(r["standing"] == "personal data point" for r in rows):
        out.append("Personal data point: a note on the case withheld by the system and not used.")
    out.append("The employee relations lead decides the route and appoints the hearer; the hearer decides the grievance.")
    return out


def save_body(read, asked_for=""):
    """The body of save_grievance_triage: one row for each row the system gives, with its point, sentence, rule and mark
    as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"point": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r.get("rule")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    gid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for grievance %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the triages saved on the grievance before relying on any of them."
                             % (gid, draft["version"]))
        return ("Saved: version %s of the grievance triage is saved as a draft. No status was changed and no hearer was appointed."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the triage of grievance %s was saved. No reply was written." % gid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every date and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["point"], row["what_the_records_show"], row["rule"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                         prints the body of the save
    # py step.py "a message that names GRV-5801"   prints the grievance id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_grievance_id(" ".join(sys.argv[1:])))
