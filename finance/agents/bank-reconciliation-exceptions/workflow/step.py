"""Bank Reconciliation Exceptions, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The ledger's read of one bank account on one statement date gives every row of the
review: the item, the rule, the standing in the words of the marks and the system's sentence, and then the proposal its
rules give. The agent's instructions tell the model to judge no row again, to quote each sentence in full and to give
the system's proposal. So nothing is left for a model to judge, and code does the whole job:

find_account_and_date(message, account, date)  the one bank account and the statement date, from the message or the form
checked_rows(read, asked_for)  holds the system's rows to the lines and items of the read, in the rules' order, or stops
save_body(read, asked_for)     the body of save_bank_reconciliation_review
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_bank_reconciliation returns and saved what save_bank_reconciliation_review returns. asked_for is what
find_account_and_date returns: {"account_id": "1010", "statement_date": "27 Nov 2026"}, with the date "-" when none is
named, which the ledger reads as the latest statement held before the company date. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ACCOUNT = r"\baccount\s+(\d{4})\b"
DATE = r"\b(\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}|\d{4}-\d{2}-\d{2})\b"
NO_DATE = r"\bon\s*\.?\s*$"
AUTHOR = "Bank Reconciliation Exceptions (workflow)"
NOTHING = "Nothing was reviewed or saved."
LAST = "Unexplained difference"
CLOSING = "Closing balance"
MARKS = ("candidate", "entry needed", "unknown receipt", "within days", "overdue", "one side only", "amounts differ", "zero",
         "unexplained", "disagree", "rules silent")
KINDS_WITH_A_CANDIDATE = ("payment", "receipt", "fee", "interest", "transfer")
TO_CLEAR = ("candidate", "entry needed", "unknown receipt", "overdue", "amounts differ")
SHOWN_ALWAYS = ("within days", "zero")   # marks the summary does not give with their facts
SETTLE = ("disagree", "rules silent")    # marks a person settles before deciding
HEADING = "Draft bank reconciliation exceptions. For the treasury accountant. Not issued."
COLUMNS = "| # | Item | What the records show | Rule | Mark |"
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


def find_account_and_date(message, account="", date=""):
    """The one bank account and the statement date the message or the form's fields name. The date is taken as
    written, and "-" when none is named: a message that ends "on ." names none. No account, two accounts or two dates
    stop the run."""
    message, account, date = message or "", (account or "").strip(), (date or "").strip()
    accounts = set(re.findall(ACCOUNT, message)) | ({account} if account else set())
    dates = set(re.findall(DATE, message)) | ({date} if date else set())
    if len(accounts) != 1 or len(dates) > 1 or (not dates and not re.search(NO_DATE, message) and not account):
        raise SystemExit("The message must name one bank account by its number in the chart and one statement date, for example "
                         "account 1010 on 27 Nov 2026, or leave the date empty for the latest statement. It names %s. %s"
                         % (", ".join(sorted(accounts | dates)) or "none", NOTHING))
    return {"account_id": accounts.pop(), "statement_date": dates.pop() if dates else "-"}


def expected_items(read):
    """The rows the rules give for this statement, in their order, as three parts: first each bank line the system did
    not match, in statement order, then each ledger item not yet matched, by date, leaving out an item a line offers as
    its candidate; then the transfers whose other side is looked at (any number of rows, each named by a transfer's
    reference); then each match by a person that holds a difference, the closing balance where the printed and
    worked-out figures differ, and last the unexplained difference."""
    added = read["added_by_the_company"]
    persons = [m for m in read.get("matches_by_a_person_with_a_difference") or [] if isinstance(m, dict)]
    by_person = [x for m in persons for x in m.get("line_ids") or []]
    matched = set(added.get("lines_matched_by_the_system") or []) | set(by_person)
    lines = [ln for ln in (read.get("statement") or {}).get("lines") or [] if isinstance(ln, dict)]
    unmatched = [ln for ln in lines if ln.get("id") not in matched]
    offered = {ln.get("reference") for ln in unmatched if ln.get("kind") in KINDS_WITH_A_CANDIDATE}
    items = [it for it in read.get("ledger_items_not_matched") or [] if isinstance(it, dict)]
    first = [ln.get("id") for ln in unmatched] + [it.get("reference") for it in items if it.get("reference") not in offered]
    transfers = {ln.get("reference") for ln in lines if ln.get("kind") == "transfer"} | \
                {it.get("reference") for it in items if it.get("kind") == "transfer"}
    last = [m["line_ids"][0] for m in persons if m.get("line_ids")]
    last += [CLOSING] if added.get("closing_difference_printed_less_worked_out") else []
    return first, transfers, last + [LAST]


def proposal_of(rows):
    """The proposal the rules give for these rows: rules silent, then disagree, then one side only, then the last row
    marked unexplained, then any row with an item to clear, otherwise reconciled."""
    marks = [r["standing"] for r in rows]
    if "rules silent" in marks:
        return "for the treasury accountant, the rules do not cover it"
    if "disagree" in marks:
        return "for the treasury accountant, the records disagree"
    if "one side only" in marks:
        return "for the treasury accountant, a control point first"
    if rows[-1]["standing"] == "unexplained":
        return "for the treasury accountant, an unexplained difference to find"
    if any(m in TO_CLEAR for m in marks):
        return "for the treasury accountant, items to clear"
    return "for the treasury accountant, reconciled"


def _same_day(asked, read):
    """Whether the date the message names is the statement date that was read: as written out or as stored."""
    return re.sub(r"^0", "", asked) in (read.get("statement_date_written_out"), read.get("statement_date"))


def checked_rows(read, asked_for=None):
    """Hold the system's rows to the statement that was read. Returns the rows, in the rules' order. Any fault stops the
    run before anything is saved. No figure is worked out here and no row is judged again: the code only checks that the
    read hangs together."""
    read, asked_for = _loaded(read), _loaded(asked_for) or {}
    if not isinstance(read, dict) or not isinstance(read.get("account"), dict) or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The bank reconciliation was not read. %s" % NOTHING)
    acct, added, day = read["account"].get("id"), read["added_by_the_company"], read.get("statement_date_written_out")
    if asked_for.get("account_id") and asked_for["account_id"] != acct:
        raise SystemExit("The message names account %s and the account that was read is %s. %s" % (asked_for["account_id"], acct, NOTHING))
    if asked_for.get("statement_date") not in (None, "", "-") and not _same_day(asked_for["statement_date"], read):
        raise SystemExit("The message names %s and the statement that was read is of %s. %s" % (asked_for["statement_date"], day, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not day:
        raise SystemExit("The system gave no rows for account %s on %s. %s" % (acct, day, NOTHING))
    faults = []
    first, transfers, last = expected_items(read)
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    middle = got[len(first):len(got) - len(last)]
    if (len(got) < len(first) + len(last) or got[:len(first)] != first or got[len(got) - len(last):] != last
            or not all(m in transfers for m in middle) or len(set(middle)) != len(middle)):
        faults.append("the rows are not %s, in that order" % "; ".join(first + ["a transfer's other side, where there is one"] + last))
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
        raise SystemExit("The system's reconciliation of account %s on %s does not hang together: %s. %s"
                         % (acct, day, "; ".join(faults), NOTHING))
    return rows


def _fact(row):
    """A row as the summary gives it: the item, its mark and the system's sentence, without the item said twice."""
    text = _plain(row["sentence"])
    if text.startswith(row["item"] + ", "):
        text = text[len(row["item"]) + 2:]
    return "%s, %s: %s" % (row["item"], row["standing"], text)


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the account, the balances, what the records show, the control
    points, who decides."""
    acct, added, st = read["account"], read["added_by_the_company"], read.get("statement") or {}
    count = added.get("matched_count") or 0
    out = ["Account %s, %s, ending %s; the statement of %s."
           % (acct.get("id"), acct.get("name"), acct.get("account_ending"), read["statement_date_written_out"]),
           "Opening balance %s, printed closing balance %s, the ledger's balance at the end of the day %s; %s matched by the system %s no row."
           % (usd(st["opening_balance"]), usd(st["closing_balance_printed"]), usd(read["ledger_balance_end_of_day"]),
              "1 line" if count == 1 else "%s lines" % count, "takes" if count == 1 else "take")]
    shown = [r for r in rows if r["standing"] not in SHOWN_ALWAYS]
    if shown:
        out.append("What the records show: %s" % " ".join(_fact(r) for r in shown))
    else:
        out.append("What the records show: every item is within days; %s" % _fact(rows[-1]))
    control = [r["item"] for r in rows if r["standing"] == "one side only"]
    if control:
        out.append("Control point: %s, a transfer seen on one side only. Each row names the record that holds it, and no person is accused."
                   % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The treasury accountant matches and enters items and decides when the account is reconciled%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=None):
    """The body of save_bank_reconciliation_review: the statement date the system read, one row for each row the system
    gives, with its item, sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"statement_date": read["statement_date_written_out"],
            "rows": [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    where = "account %s on %s" % (read["account"].get("id"), read.get("statement_date_written_out"))
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved on the account before relying on any of them."
                             % (where, draft["version"]))
        return "Saved: version %s of the bank reconciliation review is saved as a draft. Nothing was matched or entered." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The ledger did not say that the review of %s was saved. No reply was written." % where)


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
    # python step.py read.json                                       prints the body of the save
    # python step.py "for account 1010 on 27 Nov 2026"               prints the account and the date
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(json.dumps(find_account_and_date(" ".join(sys.argv[1:]))))
