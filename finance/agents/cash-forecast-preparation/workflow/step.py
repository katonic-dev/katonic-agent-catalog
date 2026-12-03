"""Cash Forecast Preparation, the code steps of the workflow. Plain Python, standard library only.

The company's ledger already does the whole of this job but the writing. One read of a week's cash forecast input gives
the cash at the start, the minimum cash balance, each customer's average days late and the receivables, payables and
payment calendar items, and under added_by_the_company a head sentence and one measure for each of the 13 weeks
(opening, items in and out, closing against the minimum), each item left out or not placed, and the assumptions, each
with its rule, its standing and a sentence, then the proposal the rules give. So code writes every row of the forecast
and every line of the summary from those fields and sentences, and the workflow has no model step.

find_week(message)             the one date in the message, in any shape the platform sends it, or empty
checked_read(case, asked_for)  holds the read to the week asked for and to the parts the forecast is written from
table_rows(case)               the rows of the table, in the system's order
save_body(case)                the fields of save_cash_forecast: week, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_cash_forecast returns and saved what save_cash_forecast returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
DATE_WRITTEN = r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
DATE_ISO = r"\b(\d{4})-(\d{2})-(\d{2})\b"
AUTHOR = "Cash Forecast Preparation (workflow form)"
NOTHING = "Nothing was forecast or saved."
MARKS = ("at or above minimum", "below minimum", "left out", "cannot tell", "worked out")
PROPOSALS = (("cannot tell", "for the treasury analyst, items with no date first"),
             ("below minimum", "for the treasury analyst, weeks below the minimum first"),
             (None, "for the treasury analyst, ready to share"))
SHOWN = ("below minimum", "left out", "cannot tell")
ALWAYS = ("worked out",)
ALL_CLEAR = "Every week closes at or above the minimum cash balance, and every item is placed."
ASKED_KEY = "week_starting"
READ_KEYS = ("id", "week_starting", "opening_cash", "minimum_cash", "items", "added_by_the_company")
WORKED_KEYS = ("head_sentence", "rule_measures", "proposal_the_rules_give")
ROW_KEY = "week_or_item"
DECIDES = "The treasury analyst decides what the forecast leads to and with whom it is shared."
HEADING = "Draft 13-week cash forecast. For the treasury analyst. Not issued."
COLUMNS = "| # | Week or item | What the records show | Rule | Mark |"
SAVED = "Saved: version %s of the cash forecast is saved as a draft. No cash was moved."


def _month_number(name):
    """The number of a month written in full or by its first three letters, or None."""
    name = name.lower().rstrip(".")
    for n, full in enumerate(MONTH_NAMES, start=1):
        if name == full or (len(name) >= 3 and full.startswith(name)):
            return n
    return None


def find_week(message):
    """The one date the message names, as 2026-11-30, or an empty text where it names none. A date is read wherever it
    stands: the bare date, a sentence that holds it, "week_starting: 30 Nov 2026", "week_starting 30 Nov 2026" and the
    form as JSON text all give it, written as 2026-11-30, 30 Nov 2026 or 30 November 2026. An empty text, or the word
    today, is the week that holds the company's date, as the ledger reads it. Two different dates, or a day or a month
    that is not in the calendar, stop the run."""
    text = str(message or "")
    found, wrong = [], []
    for day, name, year in re.findall(DATE_WRITTEN, text):
        number = _month_number(name)
        if number is not None:
            found.append("%s-%02d-%02d" % (year, number, int(day)))
    for year, month, day in re.findall(DATE_ISO, text):
        found.append("%s-%s-%s" % (year, month, day))
    for iso in found:
        year, month, day = (int(x) for x in iso.split("-"))
        last = [31, 29 if year % 4 == 0 and (year % 100 or year % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31,
                30, 31][month - 1] if 1 <= month <= 12 else 0
        if not 1 <= day <= last:
            wrong.append(iso)
    found = sorted(set(found) - set(wrong))
    if wrong:
        raise SystemExit("The message names %s, which is not a date. %s" % (", ".join(sorted(set(wrong))), NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one date, and it names %s. %s" % (", ".join(found), NOTHING))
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
    """The read of the cash forecast input, held to the one asked for and to the parts the forecast is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the cash forecast input did not come back as one record. %s" % NOTHING)
    if asked_for and case.get(ASKED_KEY) != asked_for:
        raise SystemExit("The message names %s and the record that was read is %s. %s" % (asked_for, case.get(ASKED_KEY), NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the forecast is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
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
    """The fields of save_cash_forecast, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"week_starting": case[ASKED_KEY], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The ledger did not say that the forecast of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k in ("rows", "proposal", "summary")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved forecast of %s, version %s, does not hold the forecast that was built. No reply was "
                         "written. Read the drafts saved on it before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r[ROW_KEY], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names 30 Nov 2026"   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_week(" ".join(sys.argv[1:])))
