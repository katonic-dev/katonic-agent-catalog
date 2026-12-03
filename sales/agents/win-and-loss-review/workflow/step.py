"""Win and Loss Review, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The sales system's read gives every row of the win and loss review: the closed deals, one row for each group of outcome and reason the read lists, then the deals with no reason, the reasons recorded late and the deals reopened, each with the rule,
the standing in the words of the marks and the system's sentence; then the proposal its rules give. The chat form's
instructions tell the model to judge no row again, to give each sentence as the system gives it and to give the system's
proposal. So nothing is left for a model to judge. The code here does the rest:

find_review(message)           the review's id from the one month in the message
checked_rows(read, asked_for)  holds the system's rows to the closed deals, one row for each group of outcome and reason the read lists, then the deals with no reason, the reasons recorded late and the deals reopened, or stops
save_body(read, asked_for)     the body of save_win_loss_review
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_win_loss_review returns and saved what save_win_loss_review returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

MONTH = r"\b(\d{4})-(0[1-9]|1[0-2])\b"
LAST = r"\blast[\s_-]+month\b"
ID_FIELD = "review_id"
ROW_NAME = "group_or_check"
AUTHOR = "Win and Loss Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("given", "not met", "nothing found", "control point", "rules silent")
HEAD = ("Closed deals",)   # the rows before the listed ones, in order
LISTED = "groups"   # the field of the read that lists the records with a row each, in order; empty when none
TAIL = ("No reason recorded", "Reasons recorded late", "Deals reopened")   # the rows after the listed ones, in order
EMPTY = ""   # the one row the system gives in place of the listed rows when it lists none
ORDER = ((("rules silent",), "for the sales director, the rules do not cover it"),
         (("control point",), "for the sales director, a control point first"),
         (("not met",), "back to the owners, reasons to record"))
OTHERWISE = "for the sales director, the review is complete"
SETTLE = ("rules silent",)   # marks a person settles before deciding
DECIDES = "The sales director decides, and each owner records a missing reason"
HEADING = "Draft win and loss review. For the sales director. Not issued."
COLUMNS = "| # | Group or check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."
SAVED = "Saved: version %s of the review %s is saved as a draft. No deal or reason was changed."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")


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


def long_date(iso):
    """A date as the system's sentences write it: 30 Nov 2026."""
    d = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def month_words(month):
    """A month as the system's sentences write it: 2026-06 is June 2026."""
    return "%s %s" % (FULL_MONTHS[int(str(month)[5:7]) - 1], str(month)[:4])


def find_review(message):
    """The review's id, WLR- and the one month the message names as the year, a hyphen and two digits (2026-01), found
    anywhere in it: the bare month, a sentence, the form's field and its value, or the form as JSON. The words last
    month, and no month, give WLR-last-month, which the system reads as the month before the company's date. Two
    different months, or a month and the words last month, stop the run."""
    text = message or ""
    months = sorted(set("%s-%s" % m for m in re.findall(MONTH, text)))
    last = re.search(LAST, text, re.I)
    if len(months) == 1 and not last:
        return "WLR-" + months[0]
    if not months and last:
        return "WLR-last-month"
    raise SystemExit("The message must name one month as the year, a hyphen and the month's two digits, for example "
                     "2026-01, or the words last month. It names %s. %s"
                     % (", ".join(months + (["last month"] if last else [])) or "none", NOTHING))


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def wanted(read):
    """The rows the read must give, in order: HEAD, one for each record LISTED names, then TAIL. With nothing listed
    the system gives the EMPTY row in their place, where the form has one."""
    listed = [str(x) for x in (read["added_by_the_company"].get(LISTED) or [])] if LISTED else []
    middle = listed if (listed or not EMPTY) else [EMPTY]
    return list(HEAD) + middle + list(TAIL), set(listed)


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the case that was read. Returns the rows, each once, in the order wanted() gives. Any
    fault stops the run before anything is saved. No amount, count of days or percentage is worked out here and no row
    is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The review was not read. %s" % NOTHING)
    rid, added = read["id"], read["added_by_the_company"]
    if asked_for and rid != asked_for and not asked_for.endswith("last-month"):
        raise SystemExit("The message names %s and the review that was read is %s. %s" % (asked_for, rid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (rid, NOTHING))
    faults = []
    want, listed = wanted(read)
    got = [_plain(r.get("item")) if isinstance(r, dict) else None for r in rows]
    if len(got) != len(want) or not all(g == w or (w in listed and g.startswith(w + ", ") and len(g) > len(w) + 2)
                                        for g, w in zip(got, want)):
        faults.append("the rows are not the closed deals, one row for each group of outcome and reason the read lists, then the deals with no reason, the reasons recorded late and the deals reopened, each once, in their order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        standing, sentence = row.get("standing"), str(row.get("sentence"))
        if standing not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if standing == "control point" and "names the record" not in sentence:
            faults.append("the control point row %s does not say that it names the records only" % name)
        if standing == "rules silent" and not re.search(r"\bholds? nothing\b", sentence):
            faults.append("the rules silent row %s does not say that the rules hold nothing" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's win and loss review %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def case_line(read):
    """The first line of the summary: the review, its month and the month's first and last day, as the read gives them."""
    return "Win and loss review %s of %s, %s to %s." % (read["id"], _plain(read.get("month_written_out")),
                                                       _plain(read.get("first_day")), _plain(read.get("last_day")))


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = [case_line(read), "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [_plain(r["item"]) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [_plain(r["item"]) for r in rows if r["standing"] in SETTLE]
    out.append("%s%s." % (DECIDES, (", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_win_loss_review: the case's id, one row for each row the system gives, with its name, sentence, rule
    and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {ID_FIELD: read["id"],
            "rows": [{ROW_NAME: _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the drafts saved on %s before relying on any of them."
                             % (rid, draft["version"], rid))
        return SAVED % (draft["version"], rid)
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The sales system did not say that the win and loss review %s was saved. No reply was written." % rid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure, date and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                      prints the body of the save
    # python step.py "a message that names the case"   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_review(" ".join(sys.argv[1:])))
