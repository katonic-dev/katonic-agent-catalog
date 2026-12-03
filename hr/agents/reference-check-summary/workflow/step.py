"""Reference Check Summary, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a reference check gives every row of the summary: RK-1 to RK-3, an
RK-4 row for each reference received, each with the condition, the rule, the standing in the words of the marks, the
system's sentence and its source, then a personal data point row for a withheld note, the case sentence and the proposal
its rules give. A referee's opinions, the candidate's name and protected fields, and a note marked as holding personal
details never leave the system. Nothing is left for a model to judge. The code here does the rest:

find_check_id(message)         the one reference check id in the message, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the check, its references and the conditions' order, or stops
save_body(read, asked_for)     the body of save_reference_check_summary
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_reference_check_summary returns and saved what save_reference_check_summary returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CHECK_ID = r"\bRFC-\d{4}\b(?!-)"
AUTHOR = "Reference Check Summary (workflow form)"
NOTHING = "Nothing was summarised or saved."
MARKS = ("met", "gap", "contradiction", "cannot tell", "personal data point")
RULES = ("RK-1", "RK-2", "RK-3")   # one row each, in this order, then an RK-4 row for each reference
EACH_REFERENCE = "RK-4"
PROPOSALS = ("for the HR business partner, the reference conditions are met",
             "for the HR business partner, contradictions to resolve before the offer is confirmed",
             "for the recruiter, references to chase", "for the recruiter, references to complete")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft reference check summary. For the HR business partner. Not issued."
COLUMNS = "| # | Condition | What the records show | Source | Mark |"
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


def find_check_id(message):
    """The one reference check id the message names. It is taken by one pattern from anywhere in the message, so the bare
    id, a sentence that holds it, "check_id: RFC-5401", "check_id RFC-5401" and the form as JSON all give it. A
    reference's own id, such as RFC-5401-1, is not a check's id. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CHECK_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one reference check by its id, for example RFC-5401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the reference rules give for these rows: a contradiction, then a gap, then cannot tell, otherwise
    the conditions are met."""
    marks = [r.get("standing") for r in rows]
    for mark, proposal in (("contradiction", PROPOSALS[1]), ("gap", PROPOSALS[2]), ("cannot tell", PROPOSALS[3])):
        if mark in marks:
            return proposal
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the reference check that was read. Returns the rows: RK-1 to RK-3 in order, an RK-4 row
    for each reference received, then the withheld note. Any fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the
    code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The reference check was not read. %s" % NOTHING)
    nid, added = read["id"], read["added_by_the_company"]
    expected = list(RULES) + [EACH_REFERENCE] * len(read.get("references") or [])
    if asked_for and nid != asked_for:
        raise SystemExit("The message names %s and the reference check that was read is %s. %s" % (asked_for, nid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows) \
            or not _plain(added.get("case_sentence")):
        raise SystemExit("The system gave no rows or no case sentence for reference check %s. %s" % (nid, NOTHING))
    faults = []
    if [r.get("rule") for r in rows[:len(expected)]] != expected:
        faults.append("the rows are not %s, then an RK-4 row for each of the %d references" % (", ".join(RULES), len(expected) - len(RULES)))
    after = rows[len(expected):]
    if [r.get("standing") for r in after] not in ([], ["personal data point"]):
        faults.append("after the last RK-4 row there is a row that is not the one withheld note")
    if bool(after) != bool(read.get("notes_withheld")):
        faults.append("the withheld note row does not match the count of notes withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's summary of reference check %s does not hang together: %s. %s" % (nid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case sentence, what the records show, the withheld note, and
    who decides."""
    measured = len(RULES) + len(read.get("references") or [])
    out = [_plain(read["added_by_the_company"]["case_sentence"])]
    found = []
    for mark in ("contradiction", "gap", "cannot tell"):
        items = [_plain(r["item"]) for r in rows[:measured] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every condition is met"))
    if any(r["standing"] == "personal data point" for r in rows):
        out.append("Personal data point: a note on the reference check withheld by the system and not used.")
    out.append("The HR business partner resolves a contradiction and confirms the offer; the recruiter chases or "
               "completes a reference.")
    return out


def save_body(read, asked_for=""):
    """The body of save_reference_check_summary: one row for each row the system gives, with its condition, sentence,
    source and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"condition": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "source": _plain(r.get("source")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    nid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for reference check %s, version %s, does not hold the rows and the proposal that "
                             "were checked. No reply was written. Read the summaries saved on the check before relying on "
                             "any of them." % (nid, draft["version"]))
        return ("Saved: version %s of the reference check summary is saved as a draft. No offer was confirmed and no record "
                "was changed." % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the summary of reference check %s was saved. No reply was written." % nid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["condition"], row["what_the_records_show"], row["source"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                           prints the body of the save
    # py step.py "a message that names RFC-5401"     prints the reference check id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_check_id(" ".join(sys.argv[1:])))
