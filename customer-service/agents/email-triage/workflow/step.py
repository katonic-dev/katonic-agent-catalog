"""Email Triage, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The support system's read gives every row of the triage: the check, the rule, the standing
in the words of the marks and the system's sentence with every sender, ticket, team, word, attachment and masked card
number, and then the proposal its rules give. The chat form's instructions tell the model to judge no row again, to
quote each sentence in full and to give the system's proposal. So nothing is left for a model to judge. The code here
does the rest:

find_email_id(message)         the one email id in the message
checked_rows(read, asked_for)  holds the system's rows to the email that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_email_triage
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_email_triage returns and saved what save_email_triage returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

EMAIL_ID = r"\bEML-\d{4}\b"
AUTHOR = "Email Triage (workflow form)"
NOTHING = "Nothing was triaged or saved."
ITEMS = ("Sender", "Automatic reply", "Ticket reference", "Team", "Priority", "Attachments", "Card number")
OPTIONAL = ("Automatic reply",)   # a row only an automatic reply has, after the sender (EM-9)
MARKS = ("met", "found", "nothing found", "placed", "not placed", "does not apply", "control point", "disagree",
         "rules silent")
PROPOSALS = {"silent": "for the triage lead, the rules do not cover it",
             "disagree": "for the triage lead, the records disagree",
             "control": "for the triage lead, a control point first",
             "automatic": "no ticket: an automatic reply",
             "not placed": "for the triage lead: the email cannot be placed",
             "joins": "for the triage lead: add to the ticket named",
             "otherwise": "for the triage lead: place as proposed"}
JOINS_WORDS = ("the email joins it",)
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("names the record only", "names the records only")
DISAGREE_WORDS = ("Neither is chosen",)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft email triage. For the triage lead. Not placed."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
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


def _when(stamp):
    """A time as the system stores it (2026-11-30T08:12) written out as 30 Nov 2026 at 08:12; a date alone as 30 Nov 2026."""
    found = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}:\d{2}))?", str(stamp or ""))
    if not found:
        return _plain(stamp)
    year, month, day, time = found.groups()
    written = "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)
    return written + (" at " + time if time else "")


def find_email_id(message):
    """The one email id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(EMAIL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one email by its id, for example EML-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the rules give for these rows: the first that holds of rules silent, disagree, control point, an
    automatic reply, an email that cannot be placed and an email that joins a ticket; otherwise place as proposed."""
    marks = [r.get("standing") for r in rows]
    if "rules silent" in marks:
        return PROPOSALS["silent"]
    if "disagree" in marks:
        return PROPOSALS["disagree"]
    if "control point" in marks:
        return PROPOSALS["control"]
    if any(r.get("item") == "Automatic reply" and r.get("standing") == "found" for r in rows):
        return PROPOSALS["automatic"]
    if "not placed" in marks:
        return PROPOSALS["not placed"]
    if any(r.get("item") == "Ticket reference" and r.get("standing") == "found"
           and any(w in str(r.get("sentence")) for w in JOINS_WORDS) for r in rows):
        return PROPOSALS["joins"]
    return PROPOSALS["otherwise"]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the email that was read. Returns the rows, one for each check in the rules' order. Any
    fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not read.get("from") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The email was not read. %s" % NOTHING)
    eid, added = read["id"], read["added_by_the_company"]
    if asked_for and eid != asked_for:
        raise SystemExit("The message names %s and the email that was read is %s. %s" % (asked_for, eid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (eid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != [i for i in ITEMS if i not in OPTIONAL or i in got]:
        faults.append("the rows are not one for each check in the rules' order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if row.get("standing") == "control point" and not any(w in str(row.get("sentence")) for w in CONTROL_WORDS):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if row.get("standing") == "disagree" and not any(w in str(row.get("sentence")) for w in DISAGREE_WORDS):
            faults.append("the row %s marked disagree does not say that neither record is chosen" % name)
    if re.search(r"\d{13}", str(read.get("subject")) + " " + str(read.get("body"))):
        faults.append("the email as read holds a card number that is not masked")
    proper = proposal_of([r for r in rows if isinstance(r, dict)])
    if added.get("proposal_the_rules_give") != proper:
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proper))
    if faults:
        raise SystemExit("The system's triage of email %s does not hang together: %s. %s" % (eid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    attachments = read.get("attachments") or []
    out = ["Email triage of %s, from %s to %s, received %s; subject: %s; %s."
           % (read["id"], read.get("from"), read.get("to"), _when(read.get("received_at")), read.get("subject"),
              ("attachments: " + ", ".join(attachments)) if attachments else "no attachment"),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The triage lead places the email%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, asked_for=""):
    """The body of save_email_triage: one row for each row the system gives, with its check, sentence, rule and mark as
    given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or saved.get("email_id") != read["id"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the triages saved on the email before relying on any of them."
                             % (read["id"], draft["version"]))
        return ("Saved: version %s of the email triage is saved as a draft. The email was not placed, no ticket was opened "
                "and nothing was answered." % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The support system did not say that the triage of email %s was saved. No reply was written." % read["id"])


def render_reply(read, saved):
    """The reply in the chat form's shape. Every sentence is the system's, from the read of the email."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                    prints the body of the save
    # python step.py "Triage email EML-0000."     prints the email id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_email_id(" ".join(sys.argv[1:])))
