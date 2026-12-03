"""Payment Run Review, the code steps of the workflow. Plain Python, standard library only.

The company's payables system already does the whole of this job but the writing. One read of the payment run proposed
for a date gives the run with its payments, the treasury's cash forecast and any bank balance, and under
added_by_the_company the date it read, the run's state in words, each payment with its invoices, the run total set
against each cash record, and one measure for each payment, each control point and the run total, each with its rule,
its standing and a sentence, then the proposal the rules give. So code writes every row of the review and every line
of the summary from those fields and sentences, and the workflow has no model step.

find_run_date(message)         the one run date in the message, in any shape the platform sends it, or today
checked_read(case, asked_for)  holds the read to the date asked for and to the parts the review is written from
review_rows(case)              the rows of the table, in the system's order
save_body(case)                the fields of save_payment_run_review: run date, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_payment_run_review returns and saved what save_payment_run_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import datetime
import json
import re
import sys

AUTHOR = "Payment Run Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
DAY_WRITTEN = r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
DAY_ISO = r"\b(\d{4})-(\d{2})-(\d{2})\b"
TODAY = "today"
MARKS = ("clear", "discount taken", "discount missed", "over the limit", "control point", "short", "disagree", "rules silent")
PROPOSALS = ((("rules silent",), "for the finance controller, the rules do not cover it"),
             (("disagree",), "for the finance controller, the records disagree"),
             (("control point",), "for the finance controller, a control point first"),
             (("over the limit", "discount missed", "short"), "for the finance controller, findings to clear first"),
             ((), "for the finance controller, ready to release"))
SHOWN = ("over the limit", "discount missed", "short", "disagree", "rules silent")
TOTAL_ITEM = "Run total"
READ_KEYS = ("id", "run_date", "added_by_the_company")
WORKED_KEYS = ("date_read", "run_date_written_out", "state_in_words", "rule_measures", "proposal_the_rules_give")
DECIDES = "The finance controller releases the run and changes its payments."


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


def _month_number(name):
    """The number of a month written in full or by its first three letters, or None."""
    name = name.lower().rstrip(".")
    for n, full in enumerate(MONTH_NAMES, start=1):
        if name == full or (len(name) >= 3 and full.startswith(name)):
            return n
    return None


def find_run_date(message):
    """The one run date the message names, as 2026-12-01, or today where it names none. A date is read wherever it
    stands: the bare date, a sentence that holds it, "run_date: 1 Dec 2026", "run_date 1 Dec 2026" and the form as JSON
    text all give it, written as 1 Dec 2026, 1 December 2026 or 2026-12-01. The word today, or nothing, is the
    company's day. Two different dates, or a date that does not exist, stop the run."""
    text = str(message or "")
    found, wrong = [], []
    for day, month, year in re.findall(DAY_WRITTEN, text):
        number = _month_number(month)
        if number is None:
            continue
        try:
            found.append(datetime.date(int(year), number, int(day)).isoformat())
        except ValueError:
            wrong.append("%s %s %s" % (day, month, year))
    for year, month, day in re.findall(DAY_ISO, text):
        try:
            found.append(datetime.date(int(year), int(month), int(day)).isoformat())
        except ValueError:
            wrong.append("%s-%s-%s" % (year, month, day))
    if re.search(r"\btoday\b", text, re.I):
        found.append(TODAY)
    found = sorted(set(found))
    if wrong:
        raise SystemExit("The message names %s, which is not a date. %s" % (", ".join(wrong), NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one run date, and it names %s. %s" % (", ".join(found), NOTHING))
    return found[0] if found else TODAY


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for marks, words in PROPOSALS if not marks or set(marks) & set(standings))


def checked_read(case, asked_for=""):
    """The read of the payment run, held to the date asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the payment run did not come back as one run. %s" % NOTHING)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if asked_for and asked_for != TODAY and case["run_date"] != asked_for:
        raise SystemExit("The message names the run of %s and the run that was read is %s of %s. %s"
                         % (asked_for, case["id"], case["run_date"], NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if not measures or measures[-1].get("item") != TOTAL_ITEM:
        raise SystemExit("The read of %s gives the rows %s, with no run total last. %s"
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
    """One row for each measure, in the system's order: the payment or check, the system's sentence whole, the rule and
    the standing."""
    return [{"payment_or_check": _cell(m["item"]), "what_the_run_shows": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    total = measures[-1]
    lines = ["%s, the run of %s: %s" % (case["id"], worked["run_date_written_out"], worked["state_in_words"]), total["sentence"]]
    shown = [m for m in measures if m["standing"] in SHOWN]
    points = [m for m in measures if m["standing"] == "control point"]
    if shown:
        # The run total's sentence is the second line already: its row is named, and its sentence is not given twice.
        lines.append(" ".join("%s, %s%s" % (m["item"], m["standing"], "." if m is total else ": " + m["sentence"]) for m in shown))
    else:
        lines.append("Every %spayment is clear or takes its discount." % ("other " if points else ""))
    if points:
        lines.append("Control point: " + " ".join("%s: %s" % (m["item"], m["sentence"]) for m in points))
    settle = ["%s, %s" % (m["item"], "where the records disagree and neither is chosen" if m["standing"] == "disagree"
                          else "which the rules do not cover") for m in measures if m["standing"] in ("disagree", "rules silent")]
    lines.append(DECIDES + (" To settle first, for the finance controller: " + "; ".join(settle) + "." if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_payment_run_review, each given to the Tool step as its own argument: the run's date as the
    system read it, which the save takes in its path."""
    case = _loaded(case)
    return {"run_date": case["run_date"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payables system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("run_date", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the run before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the payment run review is saved as a draft. Nothing was released and no money moved." % draft["version"],
        "", "Draft payment run review. For the finance controller. Not issued.", "",
        "| # | Payment or check | What the run shows | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["payment_or_check"], r["what_the_run_shows"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                              prints the body of the save
    # python step.py "a message that names 1 Dec 2026"      prints the run date
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_run_date(" ".join(sys.argv[1:])))
