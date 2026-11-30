"""Intercompany Reconciliation, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The ledger's read of one month gives every row of the reconciliation: the pair or the
control point, the rule, the standing in the words of the marks, the system's sentence and the cell the Unexplained
column shows, and then the proposal its rules give. The agent's instructions tell the model to judge no row again, to
quote each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and code does
the whole job:

find_month(message, month)     the month the message or the form's field names, or "-" when none is named
checked_rows(read, asked_for)  holds the system's rows to the three pairs and their control points, or stops
save_body(read, asked_for)     the body of save_intercompany_reconciliation
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_intercompany_reconciliation returns and saved what save_intercompany_reconciliation returns. The ledger
reads "-" as the last month ended. A month not yet ended is read with a sentence and no rows: the run stops there with
that sentence. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not
run.
"""
import json
import re
import sys

MONTH = r"\b((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}|\d{4}-\d{2})\b"
NO_MONTH = r"\bfor\s*\.?\s*$"
AUTHOR = "Intercompany Reconciliation (workflow)"
NOTHING = "Nothing was reconciled or saved."
MARKS = ("agree", "explained", "within tolerance", "unexplained", "control point", "disagree", "rules silent")
ORDER = (("rules silent", "for the group reporting accountant, the rules do not cover it"),
         ("disagree", "for the group reporting accountant, the records disagree"),
         ("control point", "for the group reporting accountant, a control point first"),
         ("unexplained", "for the group reporting accountant, an unexplained difference"),
         ("within tolerance", "for the group reporting accountant, differences explained"),
         ("explained", "for the group reporting accountant, differences explained"))
OTHERWISE = "for the group reporting accountant, the balances agree"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft intercompany reconciliation. For the group reporting accountant. Not issued."
COLUMNS = "| # | Pair | Balances and items | Unexplained | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_month(message, month=""):
    """The month the message or the form's field names, as written. A message that ends "for ." names none, and the
    month is then "-", which the ledger reads as the last month ended. No month and no empty place, or two months,
    stop the run."""
    message, month = message or "", (month or "").strip()
    found = set(re.findall(MONTH, message)) | ({month} if month else set())
    if len(found) > 1 or (not found and not re.search(NO_MONTH, message)):
        raise SystemExit("The message must name one month as the month and the year, for example October 2026, or leave the "
                         "month empty for the last month ended. It names %s. %s" % (", ".join(sorted(found)) or "none", NOTHING))
    return found.pop() if found else "-"


def expected_items(read):
    """The rows the rules give for this month, in their order: each pair, both entities and its record, then right
    after it a control point row for each journal of the pair with no link to its other side and no dispute noted."""
    want = []
    for pair in read.get("pairs") or []:
        rec = (pair or {}).get("record") or {}
        want.append("%s and %s, %s" % (rec.get("receivable_entity"), rec.get("payable_entity"), rec.get("id")))
        loose = [j for j in pair.get("journals") or [] if isinstance(j, dict) and not j.get("link")
                 and not (isinstance(j.get("note"), dict) and j["note"].get("disputes_the_charge"))]
        want += ["%s, %s" % (j.get("id"), j.get("entity_id")) for j in sorted(loose, key=lambda j: j.get("posting_date") or "")]
    return want


def proposal_of(rows):
    """The proposal the rules give for these rows: the first mark of ORDER among them, otherwise the balances agree."""
    marks = [r["standing"] for r in rows]
    for mark, proposal in ORDER:
        if mark in marks:
            return proposal
    return OTHERWISE


def _unexplained_cell(row):
    """The cell the Unexplained column shows: the system's cell, or "-" where the system gives none."""
    return _plain((row.get("facts") or {}).get("unexplained_cell")) or "-"


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the month that was read. Returns the rows, one for each pair and each control point in
    the rules' order. A month not yet ended stops the run with the system's sentence. Any fault stops the run before
    anything is saved. No figure is worked out here and no row is judged again: the code only checks that the read
    hangs together."""
    read = _loaded(read)
    if isinstance(read, dict) and read.get("month_ended") is False and read.get("sentence"):
        raise SystemExit("%s %s" % (_plain(read["sentence"]), NOTHING))
    if not isinstance(read, dict) or not read.get("month_written_out") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The intercompany month was not read. %s" % NOTHING)
    month, added = read["month_written_out"], read["added_by_the_company"]
    if asked_for not in (None, "", "-") and asked_for not in (month, read.get("month")):
        raise SystemExit("The message names %s and the month that was read is %s. %s" % (asked_for, month, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (month, NOTHING))
    faults = []
    want = expected_items(read)
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if len(want) < 3 or got != want:
        faults.append("the rows are not %s, in that order" % "; ".join(want))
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
        raise SystemExit("The system's reconciliation of %s does not hang together: %s. %s" % (month, "; ".join(faults), NOTHING))
    return rows


def _pair_fact(row):
    """A pair as the summary gives it: the pair, its mark and the system's sentence, then what is left unexplained where
    the sentence does not already say it."""
    text, cell = _plain(row["sentence"]).rstrip("."), _unexplained_cell(row)
    return "%s, %s: %s%s." % (row["item"], row["standing"], text, "" if cell in text else "; unexplained: %s" % cell)


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the month and its records, what the records show, the control
    points, who decides."""
    records = [((p or {}).get("record") or {}).get("id") for p in read.get("pairs") or []]
    out = ["%s, month end %s; the pair records %s and %s."
           % (read["month_written_out"], read.get("month_end_written_out"), ", ".join(records[:-1]), records[-1])]
    shown = [r for r in rows if r["standing"] not in ("agree", "control point")]
    if shown:
        out.append("What the records show: %s" % " ".join(_pair_fact(r) for r in shown))
    else:
        out.append("What the records show: every pair agrees.")
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s, a journal with no link to its other side. Each row names the record that holds it, and "
                   "no entity or person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The group reporting accountant decides on any entry%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_intercompany_reconciliation: the month the system read, one row for each row the system gives,
    with its pair, sentence, unexplained cell and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"month": read["month_written_out"],
            "rows": [{"pair": _plain(r["item"]), "balances_and_items": _plain(r["sentence"]), "unexplained": _unexplained_cell(r),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    month = read["month_written_out"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reconciliations saved for the month before relying on any of them."
                             % (month, draft["version"]))
        return "Saved: version %s of the intercompany reconciliation is saved as a draft. Nothing was posted or settled." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The ledger did not say that the reconciliation of %s was saved. No reply was written." % month)


def render_reply(read, saved):
    """The reply in the shape the agent's instructions set. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _unexplained_cell(r), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                        prints the body of the save
    # python step.py "for October 2026"               prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
