"""Matter Budget Report, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the report: each phase of the budget with its
budget, spend, share and standing in the words of the marks, any phase the budget does not hold, any firm that billed
the matter with no engagement on it, the matter's total (each way where the budget record and the fees estimate differ),
then the proposal its rules give. The chat form's instructions tell the model to judge no row again, to quote each
sentence in full and to give the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_matter_id(message)               the one matter id in the message
find_month(message)                   the one month the message names, as its name and year
checked_rows(read, matter, month)     holds the system's rows to the matter, the month and the budget's phases, or stops
save_body(read, matter, month)        the body of save_matter_budget_report
render_reply(read, saved)             the reply, in the shape the chat form's instructions set

read is what get_matter_budget_report returns and saved what save_matter_budget_report returns. A function that cannot
go on stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MATTER_ID = r"\bMAT-\d{4}\b"
MONTH = r"\b(January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b"
AUTHOR = "Matter Budget Report (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("within", "near", "over", "control point", "disagree", "rules silent")
PHASE_MARKS = ("within", "near", "over")
FIRM = "Firm not engaged, "
TOTAL = "Matter total"
ORDER = ((("rules silent",), "for the responsible lawyer, the rules do not cover it"),
         (("disagree",), "for the responsible lawyer, the records disagree"),
         (("control point",), "for the responsible lawyer, a control point first"),
         (("over",), "for the responsible lawyer, over budget"),
         (("near",), "for the responsible lawyer, near the budget"))
OTHERWISE = "for the responsible lawyer, within budget"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft matter budget report. For the responsible lawyer. Not issued."
COLUMNS = "| # | Phase or check | Budget and spend | Share | Mark |"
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


def _first_up(text):
    return text[:1].upper() + text[1:]


def find_matter_id(message):
    """The one matter id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(MATTER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one matter by its id and one month, for example MAT-4401 for October 2026. It "
                         "names %s. %s" % (", ".join(found) if found else "no matter", NOTHING))
    return found[0]


def find_month(message):
    """The one month the message names, as its name and year. No month, or two different months, stops the run."""
    found = sorted(set("%s %s" % m for m in re.findall(MONTH, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one matter by its id and one month, for example MAT-4401 for October 2026. It "
                         "names %s. %s" % (", ".join(found) if found else "no month", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def standings_sentence(rows):
    """The rows listed by mark, in the form the legal system's other reads give it: each mark once, in the order it first
    stands, with the rows that carry it."""
    by = {}
    for r in rows:
        by.setdefault(r["standing"], []).append(_plain(r["item"]))
    return "; ".join("%s: %s" % (_first_up(k), ", ".join(v)) for k, v in by.items()) + "."


def checked_rows(read, matter="", month=""):
    """Hold the system's rows to the matter and the month that were read. Returns the rows in the system's order: each phase
    of the budget in the budget's order, each phase the budget does not hold, each firm not engaged, and the matter's total
    last. Any fault stops the run before anything is saved. No spend or share is worked out here and no row is judged again:
    the code only checks that the read hangs together, row by row and against the matter's own budget and invoices."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("matter_id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The matter's budget was not read. %s" % NOTHING)
    mid, added = read["matter_id"], read["added_by_the_company"]
    if matter and mid != matter:
        raise SystemExit("The message names %s and the matter that was read is %s. %s" % (matter, mid, NOTHING))
    if month and read.get("month") != month:
        raise SystemExit("The message names %s and the month that was read is %s. %s" % (month, read.get("month"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for matter %s. %s" % (mid, NOTHING))
    faults = []
    phases = [_first_up(_plain(b.get("phase"))) for b in read.get("budget") or [] if isinstance(b, dict)]
    items = [_plain(r.get("item")) if isinstance(r, dict) else "" for r in rows]
    firms = [x for x in items if x.startswith(FIRM)]
    outside = [x for x in items if x not in phases and x != TOTAL and not x.startswith(FIRM)]
    if not phases or items != phases + outside + firms + [TOTAL]:
        faults.append("the rows are not the phases of the budget in its order, the phases outside it, the firms not engaged "
                      "and the matter's total, in that order")
    spent = [_first_up(_plain(p)) for p in added.get("spend_by_phase") or {}]
    if [p for p in spent if p not in phases] != outside:
        faults.append("the phases the spend holds outside the budget are not the ones the rows name")
    invoices = set(read.get("invoices_read") or [])
    for row, item in zip(rows, items):
        if not isinstance(row, dict):
            continue
        name = item or "(no name)"
        mark = row.get("standing")
        allowed = PHASE_MARKS if item in phases else PHASE_MARKS + ("disagree",) if item == TOTAL else \
            ("control point",) if item.startswith(FIRM) else ("rules silent",)
        if mark not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, mark))
        elif mark not in allowed:
            faults.append('the row %s has the standing "%s", which that row cannot have' % (name, mark))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or not _plain(row.get("source")):
            faults.append("the row %s has no sentence, no rule or no share" % name)
        if item.startswith(FIRM) and item[len(FIRM):] not in invoices:
            faults.append("the row %s names an invoice the read does not hold" % name)
        if mark == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if item in phases and mark in PHASE_MARKS and not _plain(row.get("sentence")).endswith(", %s." % mark):
            faults.append("the row %s is marked %s and its sentence says otherwise" % (name, mark))
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    proposal = added.get("proposal_the_rules_give")
    if proposal != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (proposal, proposal_of(marks)))
    if faults:
        raise SystemExit("The system's budget report of matter %s for %s does not hang together: %s. %s"
                         % (mid, read.get("month"), "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the matter and the month, the rows by mark, the control points, what
    to settle and who decides."""
    out = ["Matter %s, %s, for %s; responsible lawyer %s; the invoices read: %s."
           % (read["matter_id"], _plain(read.get("title")), read.get("month"), _plain(read.get("responsible_lawyer")),
              ", ".join(read.get("invoices_read") or []) or "none"),
           "The rows by mark: %s" % standings_sentence(rows)]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append(("To settle first: %s. " % "; ".join(settle) if settle else "") +
               "The responsible lawyer decides whether the budget stands or the general counsel is asked to change it.")
    return out


def save_body(read, matter="", month=""):
    """The body of save_matter_budget_report: the month, one row for each row the system gives, with its phase or check,
    sentence, share and mark as given, the system's proposal, and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, matter, month)
    return {"month": read["month"],
            "rows": [{"phase_or_check": _plain(r["item"]), "budget_and_spend": _plain(r["sentence"]), "share": _plain(r["source"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    mid = read["matter_id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("month", "rows", "proposal")] != [body[k] for k in ("month", "rows", "proposal")] or \
                saved.get("report_id") != read.get("report_id"):
            raise SystemExit("The saved draft for matter %s, version %s, does not hold the month, the rows and the proposal that "
                             "were checked. No reply was written. Read the budget reports saved for the matter and month before "
                             "relying on any of them." % (mid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The legal system did not say that the budget report of matter %s was saved. No reply was written." % mid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every budget, spend and share is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else ("Saved: version %s of the budget report is saved as a draft. No budget was changed."
                                        % draft["version"])
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["source"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                     prints the body of the save
    # python step.py "a message that names MAT-4401 for October 2026"   prints the matter id and the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        message = " ".join(sys.argv[1:])
        print(find_matter_id(message), find_month(message))
