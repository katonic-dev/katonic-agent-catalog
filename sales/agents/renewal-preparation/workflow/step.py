"""Renewal Preparation, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The sales system's read gives every row of the renewal: the term and the notice date, the
renewal type, the usage, the price after the index uplift and its cap, the open support cases and any change to the
usage record, each with the rule, the standing in the words of the marks and the system's sentence with every date,
amount and percentage; then the proposal its rules give. The chat form's instructions tell the model to judge no row
again, to give each sentence as the system gives it and to give the system's proposal. So nothing is left for a model
to judge. The code here does the rest:

find_subscription(message)    the one subscription id in the message
checked_rows(read, asked_for) holds the system's rows to the six checks in their order, or stops
save_body(read, asked_for)    the body of save_renewal_preparation
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_renewal_preparation returns and saved what save_renewal_preparation returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

SUBSCRIPTION_ID = r"\bSUB-\d{4}\b"
AUTHOR = "Renewal Preparation (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("met", "within", "passed", "low use", "capped", "review", "nothing found", "control point", "disagree", "rules silent")
CHECKS = ("Term and notice", "Renewal type", "Usage", "Price", "Support cases", "Usage record")
ORDER = ((("rules silent",), "for the renewals manager, the rules do not cover it"),
         (("disagree",), "for the renewals manager, the records disagree"),
         (("control point",), "for the renewals manager, a control point first"),
         (("low use", "review"), "for the renewals manager, renew with a review"))
OTHERWISE = "for the renewals manager, renew as it stands"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft renewal. For the renewals manager. Not issued."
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


def find_subscription(message):
    """The one subscription id the message names. None, or two different ids, stops the run."""
    found = sorted(set(re.findall(SUBSCRIPTION_ID, message or "")))
    if len(found) == 1:
        return found[0]
    raise SystemExit("The message must name one maintenance subscription by its id, for example SUB-0000. It names %s. %s"
                     % (", ".join(found) or "none", NOTHING))


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the subscription that was read. Returns the rows: the six checks, each once, in their
    order. Any fault stops the run before anything is saved. No date, rate or price is worked out here and no row is
    judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The renewal was not read. %s" % NOTHING)
    added = read["added_by_the_company"]
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message asks for the renewal of %s and the subscription that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("%s %s" % (_plain(added.get("standings_sentence")) or "The system gave no rows.", NOTHING))
    faults = []
    got = [_plain(r.get("item")) if isinstance(r, dict) else None for r in rows]
    if tuple(got) != CHECKS:
        faults.append("the rows are not the six checks, each once, in their order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        standing = row.get("standing")
        if standing not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if standing == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if standing == "disagree" and "Neither is chosen" not in str(row.get("sentence")):
            faults.append("the row %s is marked disagree and does not say that neither is chosen" % name)
        if standing == "rules silent" and "hold nothing" not in str(row.get("sentence")):
            faults.append("the row %s is marked rules silent and does not say that the rules hold nothing on it" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's renewal of %s does not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the subscription, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Renewal preparation for %s, the maintenance subscription of the account %s (customer %s)."
           % (read["id"], _plain(read.get("account_id")), _plain(read.get("customer_id"))),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [_plain(r["item"]) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [_plain(r["item"]) for r in rows if r["standing"] in SETTLE]
    out.append("The renewals manager decides the renewal%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_renewal_preparation: the subscription, one row for each row the system gives, with its check,
    sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"subscription_id": read["id"],
            "rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    sid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft on %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the renewals saved before relying on any of them." % (sid, draft["version"]))
        return "Saved: version %s of the renewal of %s is saved as a draft. Nothing was renewed and no price was changed." % (draft["version"], sid)
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The sales system did not say that the renewal of %s was saved. No reply was written." % sid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every date, amount, percentage and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names SUB-0000"   prints the subscription id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_subscription(" ".join(sys.argv[1:])))
