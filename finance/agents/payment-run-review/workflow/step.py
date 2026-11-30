"""Payment Run Review, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The payables system's read of the payment run of a date gives every row of the review:
each payment named by the vendor, each control point right after the payment it belongs to, each vendor invoice number
twice, and the run total last, each with its rule, its standing in the words of the marks and the system's sentence, and
then the proposal its rules give. The agent's instructions tell the model to judge no row again, to quote each sentence
in full and to give the system's proposal. So nothing is left for a model to judge, and code does the whole job:

find_run_date(message)         the run date the message or the form's field names, or "today" when it names none
checked_rows(read, asked_for)  holds the system's rows to the run and to the rules' order, or stops
save_body(read, asked_for)     the body of save_payment_run_review
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_payment_run_review returns and saved what save_payment_run_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import datetime
import json
import re
import sys

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
RUN_DATE = r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{4})\b"
FRAME = r"review the payment run for|\btoday\b"   # the words of the message, and the word today
AUTHOR = "Payment Run Review (workflow)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("clear", "discount taken", "discount missed", "over the limit", "control point", "short", "disagree", "rules silent")
ORDER = ((("rules silent",), "for the finance controller, the rules do not cover it"),
         (("disagree",), "for the finance controller, the records disagree"),
         (("control point",), "for the finance controller, a control point first"),
         (("over the limit", "discount missed", "short"), "for the finance controller, findings to clear first"))
OTHERWISE = "for the finance controller, ready to release"
FIRST = ("over the limit", "discount missed", "short", "disagree", "rules silent")   # marks a person clears or settles first
HEADING = "Draft payment run review. For the finance controller. Not issued."
COLUMNS = "| # | Payment or check | What the run shows | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_run_date(message):
    """The run date the message names, as day, short month and year (1 Dec 2026). A message that names no date, such as
    "Review the payment run for ." or one that names the date as today, asks for the run of the company's day: the read
    is then asked for "today", and the system names the date it read. Two different dates, a date that is not a day of
    the calendar, or other words in the place of the date stop the run."""
    text = message or ""
    found = []
    for day, month, year in re.findall(RUN_DATE, text, re.I):
        month = month[:1].upper() + month[1:3].lower()
        try:
            datetime.date(int(year), MONTHS.index(month) + 1, int(day))
        except ValueError:
            raise SystemExit("The message must name the run date as a day of the calendar, for example 1 Dec 2026. It names %s %s %s. %s"
                             % (day, month, year, NOTHING))
        if "%d %s %s" % (int(day), month, year) not in found:
            found.append("%d %s %s" % (int(day), month, year))
    if len(found) > 1:
        raise SystemExit("The message must name one run date. It names %s. %s" % (" and ".join(found), NOTHING))
    if found:
        return found[0]
    left = re.sub(FRAME, " ", text, flags=re.I).replace(".", " ").split()
    if left:
        raise SystemExit("The message must name the run date as day, short month and year, for example 1 Dec 2026, or name none "
                         "for the company's day. It names %s. %s" % (" ".join(left), NOTHING))
    return "today"


def expected_items(read):
    """The rows the rules give for this run, in their order: each payment named by the vendor, each followed by its bank
    changes in the 30 days and its open change requests; then any vendor invoice number twice; then the run total. A
    vendor invoice number that appears twice in the run takes a row; a number of the run also paid in an earlier run may
    take one, which the read does not show apart, so such a row is allowed and not required."""
    added = read["added_by_the_company"]
    payments = [p for p in added.get("payments") or [] if isinstance(p, dict)]
    items = []
    for p in payments:
        items.append(p.get("vendor"))
        items += ["%s, bank change %s" % (p.get("vendor"), c.get("request_id")) for c in p.get("bank_changes_in_the_30_days") or []
                  if isinstance(c, dict)]
        items += ["%s, open request %s" % (p.get("vendor"), r) for r in p.get("change_requests_open") or []]
    numbers, twice = [], []
    for p in payments:
        seen = []
        for x in p.get("invoices") or []:
            key = "%s, duplicate %s" % (p.get("vendor"), x.get("vendor_invoice_number"))
            if key in seen and key not in twice:
                twice.append(key)
            if key not in seen:
                seen.append(key)
        numbers += seen
    return items, numbers, twice


def rows_in_order(read, got):
    """Whether the items of the rows are the ones the rules give for this run, in their order."""
    items, numbers, twice = expected_items(read)
    if len(got) < len(items) + 1 or got[:len(items)] != items or got[-1] != "Run total":
        return False
    duplicates = got[len(items):-1]
    places = [numbers.index(g) if g in numbers else -1 for g in duplicates]
    return -1 not in places and places == sorted(set(places)) and all(t in duplicates for t in twice)


def proposal_of(rows):
    """The proposal the rules give for these rows: the first group in ORDER that is among the marks, otherwise ready to
    release."""
    marks = [r["standing"] for r in rows]
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the run that was read. Returns the rows, one for each measure in the rules' order. Any
    fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The payment run was not read. %s" % NOTHING)
    rid, added = read["id"], read["added_by_the_company"]
    if asked_for and asked_for != "today" and added.get("run_date_written_out") != asked_for:
        raise SystemExit("The message names the run of %s and the run that was read is %s of %s. %s"
                         % (asked_for, rid, added.get("run_date_written_out"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not isinstance(added.get("payments"), list):
        raise SystemExit("The system gave no rows for the payment run %s. %s" % (rid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if not rows_in_order(read, got):
        items, _, twice = expected_items(read)
        faults.append("the rows are not %s, in that order" % "; ".join(items + twice + ["Run total"]))
    for row in rows:
        if not isinstance(row, dict):
            faults.append("a row is not a record")
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if name.startswith("-"):
            faults.append("a row has no name")
    if not faults and added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's review of the payment run %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the run and its state, the run total against the cash, the rows by
    mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Payment run %s of %s. %s" % (read["id"], added.get("run_date_written_out"), _plain(added.get("state_in_words"))),
           _plain(rows[-1]["sentence"]),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it, and no person is accused." % "; ".join(control))
    first = [r["item"] for r in rows if r["standing"] in FIRST]
    out.append("The finance controller releases the run and changes its payments%s."
               % ((", after clearing or settling: " + "; ".join(first)) if first else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_payment_run_review: one row for each row the system gives, with its item, sentence, rule and mark
    as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"payment_or_check": _plain(r["item"]), "what_the_run_shows": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for the payment run %s, version %s, does not hold the rows and the proposal that were "
                             "checked. No reply was written. Read the reviews saved on the run before relying on any of them."
                             % (rid, draft["version"]))
        return ("Saved: version %s of the payment run review is saved as a draft. Nothing was released and no money moved."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The payables system did not say that the review of the payment run %s was saved. No reply was written." % rid)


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
    # python step.py read.json                                     prints the body of the save
    # python step.py "Review the payment run for 1 Dec 2026."      prints the run date
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_run_date(" ".join(sys.argv[1:])))
