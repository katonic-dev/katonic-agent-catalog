"""Onboarding Readiness, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of an onboarding case gives every row of the check: ON-1 to ON-8 with
the item, the rule, the standing in the words of the marks, the system's sentence, its facts (the owner and the due
date among them) and the proposed action, then a personal data point row for a withheld note, and the proposal its
rules give. Notes on the case never leave the system. Nothing is left for a model to judge. The code here does the rest:

find_case_id(message)                 the one case id in the message, or an empty text where it names none
choose_case(named, due)               the case to check: the one named, or the first the list of cases due gives
checked_rows(read, asked_for)         holds the system's rows to the case and to the rules' order, or stops
save_body(read, asked_for, due, named)  the body of save_onboarding_readiness
render_reply(read, saved, due, named)   the reply, in the shape ../instructions.md sets

due is what list_onboarding_due returns, read is what get_onboarding_readiness returns and saved what
save_onboarding_readiness returns. named is what find_case_id gave. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CASE_ID = r"\bONB-\d{4}\b"
AUTHOR = "Onboarding Readiness (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("done", "reported done", "open", "due today", "late", "disagree", "rules silent", "personal data point")
ACTIONS = ("no action", "ask the owner for the record", "keep on the list", "confirm with the owner today",
           "chase the owner today", "settle the two records first", "for the onboarding coordinator to decide",
           "for the onboarding coordinator to read in the people system")   # the action of each mark, in the order of MARKS
RULES = ("ON-1", "ON-2", "ON-3", "ON-4", "ON-5", "ON-6", "ON-7", "ON-8")   # one row each, in this order, before any other row
PROPOSALS = ("for the onboarding coordinator, on track", "for the onboarding coordinator, tasks due today",
             "for the onboarding coordinator, tasks late", "for the onboarding coordinator, the records disagree",
             "for the onboarding coordinator, the rules do not cover it")
NAMED_IN_THE_SUMMARY = ("late", "due today", "reported done", "disagree", "rules silent")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft onboarding readiness. For the onboarding coordinator. Not issued."
COLUMNS = "| # | Task | What the records show | Proposed action | Mark |"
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
    """2026-12-07 as 7 Dec 2026. Any other text is given as it is."""
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(value or ""))
    if not found:
        return _plain(value)
    return "%d %s %s" % (int(found.group(3)), MONTHS[int(found.group(2)) - 1], found.group(1))


def find_case_id(message):
    """The one onboarding case id the message names, or an empty text where it names none, as the clock's run does
    ("Check onboarding readiness for ."). It is taken by one pattern from anywhere in the message, so the bare id, a
    sentence that holds it, "case_id: ONB-5401" and the form as JSON all give it. Two different ids stop the run."""
    found = sorted(set(re.findall(CASE_ID, message or "")))
    if len(found) > 1:
        raise SystemExit("The message must name one onboarding case at most, and it names %s. %s" % (", ".join(found), NOTHING))
    return found[0] if found else ""


def choose_case(named, due):
    """The case to check: the one the message names, or else the first the list of cases due gives. An empty list
    stops the run with the system's sentence."""
    if named:
        return named
    due = _loaded(due)
    items = due.get("items") if isinstance(due, dict) else None
    if not isinstance(items, list):
        raise SystemExit("The list of onboarding cases due was not read. %s" % NOTHING)
    if not items:
        raise SystemExit("%s %s" % (_plain(due.get("sentence")), NOTHING))
    return items[0]["id"]


def proposal_of(rows):
    """The proposal the onboarding rules give for these rows: rules silent, then disagree, then late, then due today,
    otherwise on track."""
    marks = [r.get("standing") for r in rows]
    for mark, proposal in (("rules silent", PROPOSALS[4]), ("disagree", PROPOSALS[3]), ("late", PROPOSALS[2]),
                           ("due today", PROPOSALS[1])):
        if mark in marks:
            return proposal
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the case that was read. Returns the rows: ON-1 to ON-8 in order, then the withheld
    note. Any fault stops the run before anything is saved. No date is worked out here and no row is judged again: the
    code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The onboarding case was not read. %s" % NOTHING)
    cid, added = read["id"], read["added_by_the_company"]
    if asked_for and cid != asked_for:
        raise SystemExit("The case to check is %s and the case that was read is %s. %s" % (asked_for, cid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows) or not isinstance(read.get("starter"), dict):
        raise SystemExit("The system gave no rows or no starter for case %s. %s" % (cid, NOTHING))
    faults = []
    if [r.get("rule") for r in rows[:len(RULES)]] != list(RULES):
        faults.append("the rows do not start with %s in that order" % ", ".join(RULES))
    after = rows[len(RULES):]
    if [r.get("standing") for r in after] not in ([], ["personal data point"]):
        faults.append("after ON-8 there is a row that is not the one withheld note")
    if bool(after) != bool(read.get("notes_withheld")):
        faults.append("the withheld note row does not match the count of notes withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        elif row.get("proposed_action") != ACTIONS[MARKS.index(row["standing"])]:
            faults.append('the row %s proposes "%s", which is not the action of its mark' % (name, row.get("proposed_action")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's check of case %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows, due=None, named=""):
    """The lines of the summary above the Saved line: the list the case was taken from where no case was named, the
    case, what the records show, the withheld note, and who decides."""
    out = []
    due = _loaded(due) if due else None
    if not named and isinstance(due, dict) and due.get("items"):
        others = [x["id"] for x in due["items"] if x["id"] != read["id"]]
        out.append("%s The first case it lists, %s, is checked%s." % (_plain(due.get("sentence")), read["id"],
                                                                      ("; not checked in this run: " + ", ".join(others)) if others else ""))
    starter, added = read["starter"], read["added_by_the_company"]
    out.append("Onboarding case %s: %s, %s %s, %s, manager %s, start %s%s. %s"
               % (read["id"], _plain(starter.get("employee")), _plain(starter.get("position_id")), _plain(starter.get("title")),
                  _plain(starter.get("entity")), _plain(starter.get("manager")), written_date(read.get("start_date")),
                  ", rejoining" if read.get("rejoining") else "", _plain(added.get("start_sentence"))))
    found = []
    for mark in NAMED_IN_THE_SUMMARY:
        items = ["%s (%s, due %s)" % (_plain(r["item"]), _plain((r.get("facts") or {}).get("owner")),
                                      _plain((r.get("facts") or {}).get("due_date_written_out")))
                 for r in rows[:len(RULES)] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every task is done or not yet due"))
    if any(r["standing"] == "personal data point" for r in rows):
        out.append("Personal data point: a note on the case withheld by the system and not used.")
    out.append("The onboarding coordinator decides whom to chase, and each task's owner records that a task is done.")
    return out


def save_body(read, asked_for="", due=None, named=""):
    """The body of save_onboarding_readiness: one row for each row the system gives, with its task, sentence, proposed
    action and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"task": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "proposed_action": r["proposed_action"], "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows, due, named)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    cid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for case %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the checks saved on the case before relying on any of them."
                             % (cid, draft["version"]))
        return "Saved: version %s of the onboarding readiness check is saved as a draft. No task was changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the check of case %s was saved. No reply was written." % cid)


def render_reply(read, saved, due=None, named=""):
    """The reply in the shape ../instructions.md sets. Every date and sentence is the system's, from the reads."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read, "", due, named)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows, due, named) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["task"], row["what_the_records_show"], row["proposed_action"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                          prints the body of the save
    # py step.py "a message that names ONB-5401"    prints the case id, or nothing where the message names none
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_case_id(" ".join(sys.argv[1:])))
