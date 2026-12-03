"""Budget Variance Commentary, the code steps of the workflow. Plain Python, standard library only.

The company's receivables system already does the whole of this job but the writing. One read of a cost centre's
closed month gives the budget line with its account lines, each explanation part with its kind, amount, words and
record, any stop override, any revision memo and any actual with no budget line, and under added_by_the_company one
measure for each account line and the cost centre total, each with its standing and a sentence, the figures of each
commented line, then the proposal the rules give. The words of an explanation part are text a person wrote: the
commentary gives them in quotation marks, whole, beside their record, and judges nothing in them. So code writes every
row of the table, every line of the summary and every sentence of the commentary from those fields and sentences, and
the workflow has no model step.

find_cost_centre_and_month(message)  the cost centre and the month in the message, in any shape the platform sends them
checked_read(case, asked_for)        holds the read to the cost centre and month asked for and to the parts it is written from
variance_rows(case)                  the rows of the table, in the system's order
commentary(case)                     the commentary, one or two sentences for each commented line
save_body(case)                      the fields of save_variance_commentary
render_reply(case, saved)            the reply, in the shape the agent's instructions set

case is what get_variance_commentary returns and saved what save_variance_commentary returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

AUTHOR = "Budget Variance Commentary (workflow form)"
NOTHING = "Nothing was saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
MONTH_WRITTEN = r"\b([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
MONTH_ISO = r"\b(\d{4})-(\d{2})\b(?!-\d)"
COST_CENTRE = r"\bCC-\d{3}\b"
TODAY = "today"
MARKS = ("within threshold", "explained", "unexplained part", "not checked", "control point", "disagree", "rules silent",
         "worked out")
SPLIT = ("within threshold", "explained", "unexplained part", "not checked", "control point")
PROPOSALS = ((("rules silent",), "for the finance business partner, the rules do not cover it"),
             (("disagree",), "for the finance business partner, the records disagree"),
             (("control point",), "for the finance business partner, a control point first"),
             (("unexplained part",), "for the finance business partner, unexplained variance to follow up"),
             ((), "for the finance business partner, fully explained"))
SHOWN = ("unexplained part", "disagree", "rules silent")
TOTAL_ITEM = "Cost centre total"
NO_LINE = "The system names no line to comment on for this month."
READ_KEYS = ("id", "cost_centre_id", "period", "month_written_out", "cost_centre", "budget_holder", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "commented_lines", "proposal_the_rules_give")
DECIDES = "The finance business partner decides what goes to the budget holder."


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


def find_cost_centre_and_month(message):
    """The cost centre and the month the message names, as {"cost_centre_id": "CC-115", "month": "2026-10"}. Both are
    read wherever they stand: the bare values, a sentence that holds them, "cost_centre_id: CC-115", "month October
    2026" and the form as JSON text all give them. A month is written as October 2026, Oct 2026 or 2026-10; the word
    today, or no month, is the last month ended. No cost centre, two cost centres, two months or a month numbered past
    12 stop the run."""
    text = str(message or "")
    months, wrong = [], []
    for name, year in re.findall(MONTH_WRITTEN, text):
        number = _month_number(name)
        if number is not None:
            months.append("%s-%02d" % (year, number))
    for year, month in re.findall(MONTH_ISO, text):
        if 1 <= int(month) <= 12:
            months.append("%s-%s" % (year, month))
        else:
            wrong.append("%s-%s" % (year, month))
    if re.search(r"\btoday\b", text, re.I):
        months.append(TODAY)
    months = sorted(set(months))
    centres = sorted(set(re.findall(COST_CENTRE, text)))
    if wrong:
        raise SystemExit("The message names %s, which is not a month. %s" % (", ".join(wrong), NOTHING))
    if len(centres) != 1:
        raise SystemExit("The message must name one cost centre by its id, for example CC-115. It names %s. %s"
                         % (", ".join(centres) if centres else "none", NOTHING))
    if len(months) > 1:
        raise SystemExit("The message must name one month, and it names %s. %s" % (", ".join(months), NOTHING))
    return {"cost_centre_id": centres[0], "month": months[0] if months else TODAY}


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for marks, words in PROPOSALS if not marks or set(marks) & set(standings))


def checked_read(case, asked_for=None):
    """The read of the cost centre's month, held to the cost centre and the month asked for and to the parts the
    commentary is written from. A month not yet closed stops the run with the system's own sentence."""
    case = _loaded(case)
    asked = _loaded(asked_for) if asked_for else {}
    if isinstance(case, dict) and case.get("month_closed") is False and case.get("sentence"):
        raise SystemExit("%s %s" % (_plain(case["sentence"]), NOTHING))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the budget line did not come back as one cost centre's month. %s" % NOTHING)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the commentary is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if asked.get("cost_centre_id") and case["cost_centre_id"] != asked["cost_centre_id"]:
        raise SystemExit("The message names %s and the cost centre that was read is %s. %s"
                         % (asked["cost_centre_id"], case["cost_centre_id"], NOTHING))
    if asked.get("month") not in (None, "", TODAY) and case["period"] != asked["month"]:
        raise SystemExit("The message names the month %s and the month that was read is %s. %s" % (asked["month"], case["period"], NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if not measures or measures[-1].get("item") != TOTAL_ITEM:
        raise SystemExit("The read of %s gives the rows %s, with no cost centre total last. %s"
                         % (case["id"], ", ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m.get("item"), NOTHING))
    items = [m["item"] for m in measures]
    for line in case["added_by_the_company"]["commented_lines"]:
        if "%s %s" % (line.get("account"), line.get("name")) not in items:
            raise SystemExit("The read of %s gives the commented line %s, which no row holds. %s" % (case["id"], line.get("account"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def variance_rows(case):
    """One row for each measure, in the system's order. For a row the instructions split, the system's sentence up to
    its first semicolon and the rest after it; for any other row and the total, the whole sentence and "-"."""
    rows = []
    for m in case["added_by_the_company"]["rule_measures"]:
        first, rest = m["sentence"], ""
        if m["standing"] in SPLIT and m["item"] != TOTAL_ITEM and ";" in m["sentence"]:
            first, rest = m["sentence"].split(";", 1)
        rows.append({"account_line": _cell(m["item"]), "budget_actual_and_variance": _cell(first),
                     "explained_and_unexplained": _cell(rest), "mark": m["standing"]})
    return rows


def commentary(case):
    """One or two sentences for each line the system gives as commented, in its order, from the system's figures and
    the parts on record, each part's words in quotation marks beside its record."""
    out = []
    for line in case["added_by_the_company"]["commented_lines"]:
        direction = "over budget" if line["variance"] >= 0 else "under budget"
        text = "%s %s: %s %s, %.1f%%." % (line["account"], line["name"], money(abs(line["variance"])), direction, line["percent"])
        parts = ["%s, %s %s, \"%s\" (%s)" % (p["kind"], money(abs(p["amount"])), "over budget" if p["amount"] >= 0 else "under budget",
                                             _plain(p["what_it_says"]), p["record"]) for p in line.get("parts") or []]
        left = "%s is unexplained" % money(abs(line["unexplained"])) if line["unexplained"] else "nothing is unexplained"
        text += (" Parts on record: " + "; ".join(parts) + "; " + left + "." if parts else " No part is on record; " + left + ".")
        out.append(_plain(text))
    return "\n".join(out) if out else NO_LINE


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    total = measures[-1]
    centre = case["cost_centre"]
    lines = ["%s, %s %s, %s, %s, budget holder %s." % (case["id"], case["cost_centre_id"], centre.get("name", ""), centre.get("entity_id", ""),
                                                       case["month_written_out"], case["budget_holder"]),
             "Cost centre total: " + _ended(total["sentence"])]
    shown = [m for m in measures if m["standing"] in SHOWN]
    points = [m for m in measures if m["standing"] == "control point"]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["item"], m["standing"], _ended(m["sentence"])) for m in shown))
    elif worked["commented_lines"]:
        lines.append("Every commented line is explained.")
    else:
        lines.append("No line is commented.")
    if points:
        lines.append("Control point: " + " ".join("%s: %s" % (m["item"], _ended(m["sentence"])) for m in points))
    first = []
    for m in measures:
        if m["standing"] == "disagree":
            first.append("%s, where the records disagree and neither is chosen" % m["item"])
        elif m["standing"] == "rules silent":
            first.append("%s, which the rules do not cover" % m["item"])
        elif m["standing"] == "unexplained part":
            first.append("%s, the unexplained part to follow up" % m["item"])
    lines.append(DECIDES + (" To settle or follow up first: " + "; ".join(first) + "." if first else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_variance_commentary, each given to the Tool step as its own argument: the cost centre and the
    month as the system read them, which the save takes as its query."""
    case = _loaded(case)
    return {"cost_centre_id": case["cost_centre_id"], "month": case["period"], "rows": variance_rows(case),
            "commentary": commentary(case), "proposal": proposal(case), "summary": "\n".join(summary_lines(case)),
            "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the commentary that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The receivables system did not say that the commentary of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("cost_centre_id", "month", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved commentary of %s, version %s, does not hold the commentary that was built. No reply was "
                         "written. Read the commentaries saved on the budget line before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the variance commentary is saved as a draft. No budget was changed." % draft["version"],
        "", "Draft variance commentary. For the finance business partner. Not issued.", "",
        "| # | Account line | Budget, actual and variance | Explained and unexplained | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["account_line"], r["budget_actual_and_variance"], r["explained_and_unexplained"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", "The commentary"] + body["commentary"].split("\n")
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                                          prints the body of the save
    # python step.py "a message that names CC-115 and October 2026"     prints the cost centre and the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(json.dumps(find_cost_centre_and_month(" ".join(sys.argv[1:]))))
