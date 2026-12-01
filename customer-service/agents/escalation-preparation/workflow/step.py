"""Escalation Preparation, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The support system's read gives every row of the escalation check: for one ticket, the
check, the rule, the standing in the words of the marks and the system's sentence; for the day's list, the open tickets
checked and one row for each open ticket that meets an escalation rule, with every rule it meets; and the proposal its
rules give. The chat form's instructions tell the model to judge no row again, to quote each sentence in full and to give
the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_escalation(message)       the one ticket id in the message, or today for the day's list
checked_rows(read, asked_for)  holds the system's rows to the ticket or the day and to the rules' order, or stops
save_body(read, asked_for)     the body of save_escalation_check
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_escalation_check returns and saved what save_escalation_check returns. A function that cannot go on
stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

TICKET_ID = r"\bTKT-\d{4}\b"
TODAY = r"\btoday\b"
AUTHOR = "Escalation Preparation (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("escalate", "nothing found", "listed", "control point", "disagree", "rules silent")
CHECKS = ("Age", "Repeat contact", "Targets", "Promised update", "Complaint", "Words", "Reopened")   # one ticket, in order
LAST_IF_FOUND = "Priority"   # a row only where a priority was lowered by the ticket's own owner after its target passed
FIRST_OF_THE_DAY = "Open tickets checked"
LISTED_ROW = re.compile(r"^(TKT-\d{4}), \S.*$")   # a ticket on the day's list: its id, a comma and the customer
ORDER = ((("rules silent",), "for the customer service lead, the rules do not cover it"),
         (("disagree",), "for the customer service lead, the records disagree"),
         (("control point",), "for the customer service lead, a control point first"),
         (("escalate",), "for the customer service lead: escalate"))
OTHERWISE = "nothing to escalate"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft escalation list. For the customer service lead. Not escalated."
COLUMNS = "| # | Ticket or check | What the records show | Rule | Mark |"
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


def find_escalation(message):
    """The one ticket id the message names, or today where it names no ticket and asks for today's list. Two different
    ids, or neither an id nor today, stops the run."""
    found = sorted(set(re.findall(TICKET_ID, message or "")))
    if len(found) == 1:
        return found[0]
    if not found and re.search(TODAY, message or "", re.I):
        return "today"
    raise SystemExit("The message must name one ticket by its id, for example TKT-0000, or ask for today's escalation list. "
                     "It names %s. %s" % (", ".join(found) if found else "neither", NOTHING))


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def is_the_day(read):
    return not str(read.get("read", "")).startswith("TKT-")


def order_faults(read, rows):
    """What is wrong with the rows' names and order, as a list: for one ticket the checks of CHECKS and any priority row
    last; for the day the open tickets checked first, then one row for each ticket listed, in id order, each once."""
    names = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if not is_the_day(read):
        if names not in (list(CHECKS), list(CHECKS) + [LAST_IF_FOUND]):
            return ["the rows are not %s, in that order, with any priority row last" % ", ".join(CHECKS)]
        return []
    faults = []
    ids = [LISTED_ROW.match(str(n)).group(1) if LISTED_ROW.match(str(n)) else None for n in names[1:]]
    if not names or names[0] != FIRST_OF_THE_DAY or None in ids or ids != sorted(set(ids)):
        faults.append("the rows are not the open tickets checked and then one row for each ticket listed, in id order")
    elif ids != list(read["added_by_the_company"].get("tickets_listed") or []):
        faults.append("the rows are not the tickets the system lists")
    if rows and isinstance(rows[0], dict) and rows[0].get("standing") != "listed":
        faults.append("the open tickets checked are not marked listed")
    for row in rows[1:]:
        if isinstance(row, dict) and row.get("standing") in ("listed", "nothing found"):
            faults.append("the ticket row %s is marked %s, and a ticket is listed only where it meets a rule" % (_plain(row.get("item")), row.get("standing")))
    return faults


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the ticket or the day that was read. Returns the rows in the system's order. Any fault
    stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The escalation check was not read. %s" % NOTHING)
    key, added = read["id"], read["added_by_the_company"]
    if asked_for and (("ESC-" + asked_for) != key if asked_for != "today" else not is_the_day(read)):
        raise SystemExit("The message names %s and the escalation check that was read is %s. %s" % (asked_for, read.get("read"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (read.get("read"), NOTHING))
    faults = order_faults(read, rows)
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    proposal = added.get("proposal_the_rules_give")
    if proposal != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (proposal, proposal_of(marks)))
    if faults:
        raise SystemExit("The system's escalation check of %s does not hang together: %s. %s" % (read.get("read"), "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: what was checked, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    if is_the_day(read):
        listed = added.get("tickets_listed") or []
        first = "Escalation list for %s; %s." % (_plain(read.get("read")), ("tickets listed: " + ", ".join(listed)) if listed
                                                 else "no open ticket meets an escalation rule")
    else:
        first = "Escalation check of %s on the company's date." % read.get("read")
    out = [first, "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The customer service lead decides each escalation and records the owner and the next step%s."
               % ((", after settling first: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_escalation_check: the ticket or today, one row for each row the system gives, with its ticket or
    check, sentence, rule and mark as given, the system's proposal, and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"ticket": "today" if is_the_day(read) else read["read"],
            "rows": [{"ticket_or_check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r["rule"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    what = read.get("read")
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if saved.get("id") != read["id"] or [draft.get(k) for k in ("rows", "proposal")] != [body[k] for k in ("rows", "proposal")]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the escalation checks saved for it before relying on any of them."
                             % (what, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The support system did not say that the escalation check of %s was saved. No reply was written." % what)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    what = "escalation list" if is_the_day(read) else "escalation check"
    line = WAITS if draft is None else ("Saved: version %s of the %s is saved as a draft. Nothing was escalated or "
                                        "reassigned." % (draft["version"], what))
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names TKT-4151"   prints the ticket id, or today
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_escalation(" ".join(sys.argv[1:])))
