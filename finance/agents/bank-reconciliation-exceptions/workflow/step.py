"""Bank Reconciliation Exceptions, the code steps of the workflow. Plain Python, standard library only.

The company's ledger already does the whole of this job but the writing. One read of a bank account on a statement
date gives the account, the statement with its opening balance, lines and printed closing balance, the ledger's
balance at the end of the day, the ledger items not matched and the matches a person made with a difference, and under
added_by_the_company the closing balance worked out, the unexplained difference, the count of lines the system matched,
and one measure for each line and item the system did not match, the closing balance where its two figures differ and
the unexplained difference, each with its rule, its standing and a sentence, then the proposal the rules give. So code
writes every row of the review and every line of the summary from those fields and sentences, and the workflow has no
model step.

find_account_and_date(message)  the account and the statement date in the message, in any shape the platform sends them
checked_read(case, asked_for)   holds the read to the account and date asked for and to the parts the review is written from
review_rows(case)               the rows of the table, in the system's order
save_body(case)                 the fields of save_bank_reconciliation_review: account, date, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_bank_reconciliation returns and saved what save_bank_reconciliation_review returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import datetime
import json
import re
import sys

AUTHOR = "Bank Reconciliation Exceptions (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
DAY_WRITTEN = r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
DAY_ISO = r"\b(\d{4})-(\d{2})-(\d{2})\b"
ACCOUNT = r"(?<![\d-])\b(\d{4})\b(?![-\d])"
TODAY = "today"
MARKS = ("candidate", "entry needed", "unknown receipt", "within days", "overdue", "one side only", "amounts differ", "zero",
         "unexplained", "disagree", "rules silent")
PROPOSALS = ((("rules silent",), "for the treasury accountant, the rules do not cover it"),
             (("disagree",), "for the treasury accountant, the records disagree"),
             (("one side only",), "for the treasury accountant, a control point first"),
             (("last unexplained",), "for the treasury accountant, an unexplained difference to find"),
             (("candidate", "entry needed", "unknown receipt", "overdue", "amounts differ"), "for the treasury accountant, items to clear"),
             ((), "for the treasury accountant, reconciled"))
QUIET = ("within days", "zero", "one side only")
LAST_ITEM = "Unexplained difference"
READ_KEYS = ("id", "account", "statement_date", "statement_date_written_out", "statement", "ledger_balance_end_of_day",
             "added_by_the_company")
WORKED_KEYS = ("matched_count", "rule_measures", "proposal_the_rules_give")
DECIDES = "The treasury accountant matches and enters items and decides when the account is reconciled."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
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


def _cell(value):
    """A table cell: one plain line, "-" where it is empty, and never starting with a dash otherwise."""
    text = _plain(value)
    return text if text and not text.startswith("-") else (text.lstrip("- ") or "-")


def _ended(text):
    """A sentence of the system with its full stop, so that two sentences of the summary do not run together."""
    text = _plain(text)
    return text if text.endswith(".") else text + "."


def money(amount):
    """1250.5 as USD 1,250.50, the way the system's sentences write money."""
    return "USD " + format(float(amount), ",.2f")


def _month_number(name):
    """The number of a month written in full or by its first three letters, or None."""
    name = name.lower().rstrip(".")
    for n, full in enumerate(MONTH_NAMES, start=1):
        if name == full or (len(name) >= 3 and full.startswith(name)):
            return n
    return None


def find_account_and_date(message):
    """The bank account and the statement date the message names, as {"account_id": "1010", "statement_date":
    "2026-11-27"}. Both are read wherever they stand: the bare values, a sentence that holds them, "account_id: 1010",
    "account_id 1010", "statement_date: 27 Nov 2026" and the form as JSON text all give them. A date is written as
    27 Nov 2026, 27 November 2026 or 2026-11-27; the word today, or no date, is the latest statement before the
    company's date. The account is the one number of four digits that is not part of a date. No account, two accounts,
    two dates or a date that does not exist stop the run."""
    text = str(message or "")
    days, wrong = [], []
    for day, month, year in re.findall(DAY_WRITTEN, text):
        number = _month_number(month)
        if number is None:
            continue
        try:
            days.append(datetime.date(int(year), number, int(day)).isoformat())
        except ValueError:
            wrong.append("%s %s %s" % (day, month, year))
    for year, month, day in re.findall(DAY_ISO, text):
        try:
            days.append(datetime.date(int(year), int(month), int(day)).isoformat())
        except ValueError:
            wrong.append("%s-%s-%s" % (year, month, day))
    if re.search(r"\btoday\b", text, re.I):
        days.append(TODAY)
    days = sorted(set(days))
    rest = re.sub(DAY_ISO, " ", re.sub(DAY_WRITTEN, " ", text))
    accounts = sorted(set(re.findall(ACCOUNT, rest)))
    if wrong:
        raise SystemExit("The message names %s, which is not a date. %s" % (", ".join(wrong), NOTHING))
    if len(accounts) != 1:
        raise SystemExit("The message must name one bank account by its number, for example 1010. It names %s. %s"
                         % (", ".join(accounts) if accounts else "none", NOTHING))
    if len(days) > 1:
        raise SystemExit("The message must name one statement date, and it names %s. %s" % (", ".join(days), NOTHING))
    return {"account_id": accounts[0], "statement_date": days[0] if days else TODAY}


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set. Only the last row, the
    unexplained difference, counts as unexplained."""
    measures = case["added_by_the_company"]["rule_measures"]
    standings = [m["standing"] for m in measures] + (["last unexplained"] if measures[-1]["standing"] == "unexplained" else [])
    return next(words for marks, words in PROPOSALS if not marks or set(marks) & set(standings))


def checked_read(case, asked_for=None):
    """The read of the reconciliation, held to the account and the date asked for and to the parts the review is
    written from."""
    case = _loaded(case)
    asked = _loaded(asked_for) if asked_for else {}
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the bank reconciliation did not come back as one statement. %s" % NOTHING)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if asked.get("account_id") and case["account"].get("id") != asked["account_id"]:
        raise SystemExit("The message names the account %s and the account that was read is %s. %s"
                         % (asked["account_id"], case["account"].get("id"), NOTHING))
    if asked.get("statement_date") not in (None, "", TODAY) and case["statement_date"] != asked["statement_date"]:
        raise SystemExit("The message names the statement of %s and the statement that was read is of %s. %s"
                         % (asked["statement_date"], case["statement_date"], NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if not measures or measures[-1].get("item") != LAST_ITEM:
        raise SystemExit("The read of %s gives the rows %s, with no unexplained difference last. %s"
                         % (case["id"], ", ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def review_rows(case):
    """One row for each measure, in the system's order: the item, the system's sentence whole, the rule and the standing."""
    return [{"item": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    account, statement = case["account"], case["statement"]
    matched = worked["matched_count"]
    lines = ["Account %s, %s, ending %s, statement of %s." % (account.get("id"), account.get("name"), account.get("account_ending"),
                                                            case["statement_date_written_out"]),
             "Opening balance %s; printed closing balance %s; the ledger's balance at the end of the day %s; the system "
             "matched %d line%s." % (money(statement["opening_balance"]), money(statement["closing_balance_printed"]),
                                     money(case["ledger_balance_end_of_day"]), matched, "" if matched == 1 else "s")]
    shown = [m for m in measures if m["standing"] not in QUIET]
    points = [m for m in measures if m["standing"] == "one side only"]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["item"], m["standing"], _ended(m["sentence"])) for m in shown))
    else:
        lines.append("Every %sitem is within days and the unexplained difference is USD 0.00." % ("other " if points else ""))
    if points:
        lines.append("Control point: " + " ".join("%s: %s" % (m["item"], _ended(m["sentence"])) for m in points))
    settle = ["%s, %s" % (m["item"], "where the records disagree and neither is chosen" if m["standing"] == "disagree"
                          else "which the rules do not cover") for m in measures if m["standing"] in ("disagree", "rules silent")]
    lines.append(DECIDES + (" To settle first, for the treasury accountant: " + "; ".join(settle) + "." if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_bank_reconciliation_review, each given to the Tool step as its own argument: the account in
    the path, and the statement date as the system read it."""
    case = _loaded(case)
    return {"account_id": case["account"]["id"], "statement_date": case["statement_date"], "rows": review_rows(case),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The ledger did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("account_id", "statement_date", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the account before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the bank reconciliation review is saved as a draft. Nothing was matched or entered." % draft["version"],
        "", "Draft bank reconciliation exceptions. For the treasury accountant. Not issued.", "",
        "| # | Item | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                                       prints the body of the save
    # python step.py "a message that names 1010 and 27 Nov 2026"     prints the account and the date
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(json.dumps(find_account_and_date(" ".join(sys.argv[1:]))))
