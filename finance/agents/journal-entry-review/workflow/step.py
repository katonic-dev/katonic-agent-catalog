"""Journal Entry Review, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The ledger's read of a journal gives every row of the review: the check, the rule,
the standing in the words of the marks and the system's sentence, and then the proposal its rules give. The agent's
instructions tell the model to judge no row again, to quote each sentence in full and to give the system's proposal.
So nothing is left for a model to judge, and code does the whole job:

find_journal_id(message)       the one journal id in the message or the form's field
checked_rows(read, asked_for)  holds the system's rows to the nine checks in the rules' order, or stops
save_body(read, asked_for)     the body of save_journal_review
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_journal_review returns and saved what save_journal_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

JOURNAL_ID = r"\bJE-\d{4}\b"
AUTHOR = "Journal Entry Review (workflow)"
NOTHING = "Nothing was reviewed or saved."
CHECKS = ("Balance", "Preparer and approver", "Approver's limit", "Period", "Restricted accounts", "Supporting document",
          "Reversal", "Round amounts", "Working hours")
MARKS = ("met", "error", "control point", "flag", "not flagged", "disagree", "rules silent", "does not apply")
ORDER = (("rules silent", "for the finance controller, the rules do not cover it"),
         ("disagree", "for the finance controller, the records disagree"),
         ("control point", "for the finance controller, a control point first"),
         ("error", "back to the preparer, corrections first"),
         ("flag", "for the finance controller, flags to weigh"))
OTHERWISE = "for the finance controller, ready to post"
SHOWN = ("error", "flag", "disagree", "rules silent")   # marks the summary gives with their facts
SETTLE = ("disagree", "rules silent")                    # marks a person settles before deciding
HEADING = "Draft journal entry review. For the finance controller. Not issued."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def usd(amount):
    return "USD {:,.2f}".format(amount)


def find_journal_id(message):
    """The one journal id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(JOURNAL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one journal by its id, for example JE-8101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the rules give for these rows: the first mark of ORDER among them, otherwise ready to post."""
    marks = [r["standing"] for r in rows]
    for mark, proposal in ORDER:
        if mark in marks:
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the journal that was read. Returns the rows, one for each of the nine checks in the
    rules' order. Any fault stops the run before anything is saved. No figure is worked out here and no row is judged
    again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The journal was not read. %s" % NOTHING)
    jid, added = read["id"], read["added_by_the_company"]
    if asked_for and jid != asked_for:
        raise SystemExit("The message names %s and the journal that was read is %s. %s" % (asked_for, jid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for journal %s. %s" % (jid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != list(CHECKS):
        faults.append("the rows are not %s, in that order" % "; ".join(CHECKS))
    for row in rows:
        if not isinstance(row, dict):
            faults.append("a row is not a record")
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
    if not faults and added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's review of journal %s does not hang together: %s. %s" % (jid, "; ".join(faults), NOTHING))
    return rows


def _person(who):
    """An employee from the register as the system's sentences write one: the name with the id."""
    who = who if isinstance(who, dict) else {}
    return "%s (%s)" % (who.get("name"), who.get("id")) if who.get("name") else str(who.get("id"))


def _control_name(read, row):
    """How the summary names a control point: by the record that holds it."""
    added = read["added_by_the_company"]
    if row["item"] == "Preparer and approver":
        return "the entry and the approval of %s, both by %s" % (read["id"], _person(added.get("approver")))
    if row["item"] == "Approver's limit":
        return "the approval of %s by %s" % (read["id"], _person(added.get("approver")))
    if row["item"] == "Restricted accounts":
        wanted = (row.get("facts") or {}).get("lines") or []
        named = ["line %s on %s %s" % (ln.get("line"), ln.get("account"), ln.get("account_name"))
                 for ln in added.get("lines") or [] if isinstance(ln, dict) and ln.get("line") in wanted]
        return "; ".join(named) or row["item"]
    return row["item"]


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the journal, what the records show, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ['Journal %s of %s, %s, "%s", posting date %s, total debits %s.'
           % (read["id"], added.get("entity"), read.get("type"), _plain(read.get("description")),
              added.get("posting_date_written_out"), usd(added["total_debits"]))]
    shown = [r for r in rows if r["standing"] in SHOWN]
    control = [r for r in rows if r["standing"] == "control point"]
    if shown:
        out.append("What the records show: %s" % " ".join("%s, %s: %s" % (r["item"], r["standing"], _plain(r["sentence"])) for r in shown))
    elif control:
        out.append("What the records show: apart from the control points, every check is met, not flagged or does not apply.")
    else:
        out.append("What the records show: every check is met, not flagged or does not apply.")
    if control:
        out.append("Control point: %s. Each row names the record that holds it, and no person is accused."
                   % "; ".join(_control_name(read, r) for r in control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The finance controller posts the journal or sends it back%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_journal_review: one row for each row the system gives, with its check, sentence, rule and mark
    as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    jid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for journal %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved on the journal before relying on any of them."
                             % (jid, draft["version"]))
        return "Saved: version %s of the journal entry review is saved as a draft. Nothing was posted or changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The ledger did not say that the review of journal %s was saved. No reply was written." % jid)


def render_reply(read, saved):
    """The reply in the shape the agent's instructions set. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                        prints the body of the save
    # python step.py "a message that names JE-8101"   prints the journal id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_journal_id(" ".join(sys.argv[1:])))
