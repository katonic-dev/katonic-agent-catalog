"""Promotion Case Preparation, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a promotion nomination gives every row of the case: PM-1 to PM-6
with the criterion, the rule, the standing in the words of the marks, the system's sentence and its source, then a
personal data point row for a withheld note, the case sentence and the proposal its rules give. A formal warning's
detail and a note marked as holding personal details never leave the system. Nothing is left for a model to judge. The
code here does the rest:

find_nomination_id(message)    the one nomination id in the message, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the nomination and to the criteria's order, or stops
save_body(read, asked_for)     the body of save_promotion_case
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_promotion_case returns and saved what save_promotion_case returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

NOMINATION_ID = r"\bPRN-\d{4}\b"
AUTHOR = "Promotion Case Preparation (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("met", "not met", "disagree", "cannot tell", "personal data point")
RULES = ("PM-1", "PM-2", "PM-3", "PM-4", "PM-5", "PM-6")   # one row each, in this order, before any other row
PROPOSALS = ("for the promotion panel, every criterion met", "for the promotion panel, a criterion not met",
             "for the line manager, the records disagree", "for the HR business partner, records to complete before the panel")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft promotion case. For the promotion panel. Not issued."
COLUMNS = "| # | Criterion | What the records show | Source | Mark |"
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


def find_nomination_id(message):
    """The one promotion nomination id the message names. It is taken by one pattern from anywhere in the message, so the
    bare id, a sentence that holds it, "nomination_id: PRN-5601", "nomination_id PRN-5601" and the form as JSON all give
    it. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(NOMINATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one promotion nomination by its id, for example PRN-5601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the promotion rules give for these rows: a criterion not met, then disagree, then cannot tell,
    otherwise every criterion met."""
    marks = [r.get("standing") for r in rows]
    for mark, proposal in (("not met", PROPOSALS[1]), ("disagree", PROPOSALS[2]), ("cannot tell", PROPOSALS[3])):
        if mark in marks:
            return proposal
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the nomination that was read. Returns the rows: PM-1 to PM-6 in order, then the withheld
    note. Any fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the
    code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The promotion nomination was not read. %s" % NOTHING)
    nid, added = read["id"], read["added_by_the_company"]
    if asked_for and nid != asked_for:
        raise SystemExit("The message names %s and the nomination that was read is %s. %s" % (asked_for, nid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows) \
            or not _plain(added.get("case_sentence")):
        raise SystemExit("The system gave no rows or no case sentence for nomination %s. %s" % (nid, NOTHING))
    faults = []
    if [r.get("rule") for r in rows[:len(RULES)]] != list(RULES):
        faults.append("the rows do not start with %s in that order" % ", ".join(RULES))
    after = rows[len(RULES):]
    if [r.get("standing") for r in after] not in ([], ["personal data point"]):
        faults.append("after PM-6 there is a row that is not the one withheld note")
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
        raise SystemExit("The system's case for nomination %s does not hang together: %s. %s" % (nid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case sentence, what the records show, the withheld note, and
    who decides."""
    out = [_plain(read["added_by_the_company"]["case_sentence"])]
    found = []
    for mark in ("not met", "disagree", "cannot tell"):
        items = [_plain(r["item"]) for r in rows[:len(RULES)] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every criterion is met"))
    if any(r["standing"] == "personal data point" for r in rows):
        out.append("Personal data point: a note on the nomination withheld by the system and not used.")
    out.append("The promotion panel decides on the promotion; the line manager settles a disagreement in the records and "
               "the HR business partner completes a record that is missing.")
    return out


def save_body(read, asked_for=""):
    """The body of save_promotion_case: one row for each row the system gives, with its criterion, sentence, source and
    mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"criterion": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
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
            raise SystemExit("The saved draft for nomination %s, version %s, does not hold the rows and the proposal that were "
                             "checked. No reply was written. Read the cases saved on the nomination before relying on any "
                             "of them." % (nid, draft["version"]))
        return "Saved: version %s of the promotion case is saved as a draft. No one was promoted and no record was changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the case for nomination %s was saved. No reply was written." % nid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["criterion"], row["what_the_records_show"], row["source"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                           prints the body of the save
    # py step.py "a message that names PRN-5601"     prints the nomination id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_nomination_id(" ".join(sys.argv[1:])))
