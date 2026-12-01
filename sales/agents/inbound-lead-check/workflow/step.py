"""Inbound Lead Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The sales system's read gives every row of the check: the check, the rule, the standing in
the words of the marks and the system's sentence with every figure, date and record, and then the proposal its rules
give. The chat form's instructions tell the model to judge no row again, to quote each sentence in full and to give the
system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_lead_id(message)          the one lead id in the message
checked_rows(read, asked_for)  holds the system's rows to the lead that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_inbound_lead_check
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_inbound_lead_check returns and saved what save_inbound_lead_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

LEAD_ID = r"\bLD-\d{4}\b"
AUTHOR = "Inbound Lead Check (workflow form)"
NOTHING = "Nothing was checked or saved."
ITEMS = ("Kind of enquiry", "Country", "Company size", "Industry", "Consent", "Email domain", "Competitor list",
         "Existing records", "Score")
MARKS = ("met", "not met", "found", "nothing found", "sales-ready", "nurture", "control point", "disagree", "rules silent")
ORDER = ((("rules silent",), "for the sales development lead, the rules do not cover it"),
         (("disagree",), "for the sales development lead, the records disagree"),
         (("control point",), "for the sales development lead, a control point first"),
         (("not met",), "back to marketing, a requirement not met"),
         (("nurture",), "for the sales development lead, to nurture"))
OTHERWISE = "for the sales development lead, ready for an account executive"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("names the records only",)
DISAGREE_WORDS = ("Neither is chosen",)
HEADING = "Draft inbound lead check. For the sales development lead. Not issued."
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


def find_lead_id(message):
    """The one lead id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(LEAD_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one lead by its id, for example LD-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the lead that was read. Returns the rows, one for each check in the rules' order. Any
    fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not read.get("company") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The lead was not read. %s" % NOTHING)
    lid, added = read["id"], read["added_by_the_company"]
    if asked_for and lid != asked_for:
        raise SystemExit("The message names %s and the lead that was read is %s. %s" % (asked_for, lid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (lid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != list(ITEMS):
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
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's check of lead %s does not hang together: %s. %s" % (lid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added, contact = read["added_by_the_company"], read.get("contact") or {}
    out = ["Inbound lead check of %s, %s (%s), %s, %s, %s employees by the form, %s; received %s by the %s %s; contact %s, %s."
           % (read["id"], read.get("company"), read.get("web_domain"), read.get("town"), read.get("country"),
              read.get("employees"), read.get("industry"), added.get("received_written_out"), read.get("channel"),
              read.get("source_reference"), contact.get("name"), contact.get("role")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The sales development lead decides on the lead%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, asked_for=""):
    """The body of save_inbound_lead_check: one row for each row the system gives, with its check, sentence, rule and
    mark as given, the system's proposal and the summary."""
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
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or saved.get("lead_id") != read["id"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the checks saved on the lead before relying on any of them."
                             % (read["id"], draft["version"]))
        return ("Saved: version %s of the inbound lead check is saved as a draft. No one was contacted and the lead was "
                "assigned to no one." % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The sales system did not say that the check of lead %s was saved. No reply was written." % read["id"])


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the lead."""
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
    # python step.py "Check inbound lead LD-0000."    prints the lead id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_lead_id(" ".join(sys.argv[1:])))
