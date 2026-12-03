"""Accrual Review, the code steps of the workflow. Plain Python, standard library only.

The company's ledger already does the whole of this job but the writing. One read of a month's accrual worksheet gives
each purchase order line still open at the month's last day with its order, receipts, confirmations and invoiced
quantity, and under added_by_the_company a head sentence, one measure for each line (the quantity received by the
month's end, the accrual at the order's price, no support, over the order, cannot tell) and the accruals to book added
up, each with its rule, its standing and a sentence, then the proposal the rules give. So code writes every row of the
review and every line of the summary from those fields and sentences, and the workflow has no model step.

find_month(message)            the one month in the message, in any shape the platform sends it, or empty
checked_read(case, asked_for)  holds the read to the month asked for and to the parts the review is written from
table_rows(case)               the rows of the table, in the system's order
save_body(case)                the fields of save_accrual_review: month, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_accrual_review returns and saved what save_accrual_review returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
MONTH_WRITTEN = r"\b([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
MONTH_ISO = r"\b(\d{4})-(\d{2})\b(?!-\d)"
AUTHOR = "Accrual Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("to accrue", "nothing to accrue", "no support", "over the order", "cannot tell", "worked out")
PROPOSALS = (("cannot tell", "for the management accountant, lines that cannot be told first"),
             ("no support", "for the management accountant, lines with no support first"),
             ("over the order", "for the management accountant, receipts over the order first"),
             (None, "for the management accountant, ready to book"))
SHOWN = ("no support", "over the order", "cannot tell")
ALWAYS = ("worked out",)
ALL_CLEAR = "Every line received by the month's end has its support, none is over the order and none cannot be told."
ASKED_KEY = "period"
READ_KEYS = ("id", "period", "month_end", "lines", "added_by_the_company")
WORKED_KEYS = ("month_written_out", "head_sentence", "rule_measures", "proposal_the_rules_give")
ROW_KEY = "order_line"
DECIDES = ("The management accountant decides which accruals are booked, and settles each line with no support with its "
           "requester.")
HEADING = "Draft accrual review. For the management accountant. Not issued."
COLUMNS = "| # | Order line | What the records show | Rule | Mark |"
SAVED = "Saved: version %s of the accrual review is saved as a draft. Nothing was booked or posted."


def _month_number(name):
    """The number of a month written in full or by its first three letters, or None."""
    name = name.lower().rstrip(".")
    for n, full in enumerate(MONTH_NAMES, start=1):
        if name == full or (len(name) >= 3 and full.startswith(name)):
            return n
    return None


def find_month(message):
    """The one month the message names, as 2026-10, or an empty text where it names none. A month is read wherever it
    stands: the bare month, a sentence that holds it, "month: October 2026", "month October 2026" and the form as JSON
    text all give it, written as October 2026, Oct 2026 or 2026-10. An empty text, or the word today, is the last month
    ended, as the ledger reads it. Two different months, or a month numbered past 12, stop the run."""
    text = str(message or "")
    found, wrong = [], []
    for name, year in re.findall(MONTH_WRITTEN, text):
        number = _month_number(name)
        if number is not None:
            found.append("%s-%02d" % (year, number))
    for year, month in re.findall(MONTH_ISO, text):
        if 1 <= int(month) <= 12:
            found.append("%s-%s" % (year, month))
        else:
            wrong.append("%s-%s" % (year, month))
    found = sorted(set(found))
    if wrong:
        raise SystemExit("The message names %s, which is not a month. %s" % (", ".join(wrong), NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one month, and it names %s. %s" % (", ".join(found), NOTHING))
    return found[0] if found else ""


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


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the accrual worksheet, held to the one asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the accrual worksheet did not come back as one record. %s" % NOTHING)
    if asked_for and case.get(ASKED_KEY) != asked_for:
        raise SystemExit("The message names %s and the record that was read is %s. %s" % (asked_for, case.get(ASKED_KEY), NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no row. %s" % (case["id"], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def table_rows(case):
    """One row for each measure, in the system's order: the item, the system's sentence whole, the rule and the standing."""
    return [{ROW_KEY: _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """The head sentence, the rows to look at (or the sentence that there is none), any row given always, and who decides.
    The Saved line follows once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    lines = [worked["head_sentence"]]
    shown = [m for m in measures if m["standing"] in SHOWN]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["item"], m["standing"], m["sentence"]) for m in shown))
    else:
        lines.append(ALL_CLEAR)
    lines += [m["sentence"] for m in measures if m["standing"] in ALWAYS]
    lines.append(DECIDES)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_accrual_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"month": case[ASKED_KEY], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The ledger did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k in ("rows", "proposal", "summary")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was "
                         "written. Read the drafts saved on it before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r[ROW_KEY], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names October 2026"   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
