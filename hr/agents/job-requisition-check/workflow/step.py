"""Job Requisition Check, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a requisition gives every row of the check: RQ-1 to RQ-7 with
the item, the rule, the standing in the words of the marks, the system's sentence and its source, then a fairness
point row for each criterion RQ-6's list matched and a control point row when the approver is the requester, and the
proposal its rules give. Nothing is left for a model to judge. The code here does the rest:

find_requisition_id(message)   the one requisition id in the message, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the requisition and to the rules' order, or stops
save_body(read, asked_for)     the body of save_requisition_check
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_requisition_check returns and saved what save_requisition_check returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUISITION_ID = r"\bREQ-\d{4}\b"
AUTHOR = "Job Requisition Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("met", "not met", "does not apply", "disagree", "rules silent", "fairness point", "control point")
RULES = ("RQ-1", "RQ-2", "RQ-3", "RQ-4", "RQ-5", "RQ-6", "RQ-7")   # one row each, in this order, before any other row
CORE = ("RQ-1", "RQ-2", "RQ-3", "RQ-4", "RQ-5")                    # a rule not met here is for the HR business partner
PROPOSALS = ("for the HR business partner, every rule met", "back to the hiring manager to correct the requisition",
             "for the HR business partner, a rule not met", "for the HR business partner, the records disagree",
             "for the HR business partner, the rules do not cover it")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft requisition check. For the HR business partner. Not issued."
COLUMNS = "| # | Rule | What the requisition shows | Source | Mark |"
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


def whole(amount):
    """A yearly figure as the system's sentences write it: 41500.0 as 41,500."""
    return "{:,.0f}".format(float(amount))


def find_requisition_id(message):
    """The one requisition id the message names. It is taken by one pattern from anywhere in the message, so the bare
    id, a sentence that holds it, "requisition_id: REQ-5101" and the form as JSON all give it. No id, or two different
    ids, stops the run."""
    found = sorted(set(re.findall(REQUISITION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one job requisition by its id, for example REQ-5101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the requisition rules give for these rows: rules silent, then disagree, then a rule of RQ-1 to RQ-5
    not met, then RQ-6 or RQ-7 not met, otherwise every rule met."""
    marks = [r.get("standing") for r in rows]
    not_met = [r.get("rule") for r in rows if r.get("standing") == "not met"]
    if "rules silent" in marks:
        return PROPOSALS[4]
    if "disagree" in marks:
        return PROPOSALS[3]
    if any(rule in CORE for rule in not_met):
        return PROPOSALS[2]
    if not_met:
        return PROPOSALS[1]
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the requisition that was read. Returns the rows: RQ-1 to RQ-7 in order, then the
    fairness points, then the control point. Any fault stops the run before anything is saved. No figure is worked out
    here and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The job requisition was not read. %s" % NOTHING)
    rid, added = read["id"], read["added_by_the_company"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the requisition that was read is %s. %s" % (asked_for, rid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for requisition %s. %s" % (rid, NOTHING))
    faults = []
    if [r.get("rule") for r in rows[:len(RULES)]] != list(RULES):
        faults.append("the rows do not start with %s in that order" % ", ".join(RULES))
    after = rows[len(RULES):]
    kinds = [r.get("standing") for r in after]
    if kinds != sorted(kinds, key=lambda k: k != "fairness point") or not set(kinds) <= {"fairness point", "control point"} \
            or kinds.count("control point") > 1:
        faults.append("after RQ-7 there is a row that is not a fairness point or the one control point")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
    standing = {r.get("rule"): r.get("standing") for r in rows[:len(RULES)]}
    if ("fairness point" in kinds) != (standing.get("RQ-6") == "not met"):
        faults.append("RQ-6 is %s and the read holds %s fairness point" % (standing.get("RQ-6"), "a" if "fairness point" in kinds else "no"))
    if ("control point" in kinds) != (read.get("requester_id") == read.get("approver_id")):
        faults.append("the control point row does not match the requester and the approver the requisition names")
    for row in after:
        if row.get("standing") == "control point" and "The record only" not in str(row.get("sentence")):
            faults.append("the control point row does not say that it names the record only")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's check of requisition %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def contract_words(read):
    """The contract type in words, with the months of a fixed term or the days a week of a part-time contract."""
    words = _plain(read.get("contract_type"))
    if read.get("fixed_term_months"):
        words += " of %s months" % read["fixed_term_months"]
    if read.get("days_a_week"):
        words += ", %s days a week" % read["days_a_week"]
    return words


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the requisition, what the records show, the fairness and control
    points, and who decides."""
    asked = read.get("positions_asked")
    position = read.get("position_on_the_register") or {}
    out = ["Job requisition %s: %s %s, %s, %s, grade %s, range %s to %s, %s position%s, %s, a %s, raised on %s, state %s."
           % (read["id"], read.get("position_id"), _plain(position.get("title")), read.get("entity_id"), read.get("cost_centre_id"),
              read.get("grade"), whole(read["range_bottom"]), whole(read["range_top"]), asked, "" if asked == 1 else "s",
              contract_words(read), _plain(read.get("reason")), written_date(read.get("raised_at")), _plain(read.get("state")))]
    found = []
    for mark in ("not met", "disagree", "rules silent"):
        items = [_plain(r["item"]) for r in rows[:len(RULES)] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every rule is met or does not apply"))
    points = ["Fairness point: %s" % _plain(r["item"]) for r in rows if r["standing"] == "fairness point"]
    points += ["Control point: %s, as %s shows it" % (_plain(r["item"]).lower(), _plain(r.get("source")) or "the record")
               for r in rows if r["standing"] == "control point"]
    if points:
        out.append("%s. Each names the record only, and no person is accused." % "; ".join(points))
    out.append("The HR business partner reads the check; the approver named, %s, approves the requisition; the hiring manager "
               "corrects anything that needs correcting." % read.get("approver_id"))
    return out


def save_body(read, asked_for=""):
    """The body of save_requisition_check: one row for each row the system gives, with its rule, sentence, source and
    mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"rule": _plain(r["item"]), "what_the_requisition_shows": _plain(r["sentence"]),
                      "source": _plain(r.get("source")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for requisition %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the checks saved on the requisition before relying on any of them."
                             % (rid, draft["version"]))
        return "Saved: version %s of the requisition check is saved as a draft. Nothing was approved or changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the check of requisition %s was saved. No reply was written." % rid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["rule"], row["what_the_requisition_shows"], row["source"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                         prints the body of the save
    # py step.py "a message that names REQ-5101"   prints the requisition id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_requisition_id(" ".join(sys.argv[1:])))
