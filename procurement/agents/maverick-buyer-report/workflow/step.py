"""Maverick Buyer Report, the code steps of the workflow. Plain Python, standard library only.

The company's procurement system already does the whole of this job but the writing. One read of a closed month gives
every spend line outside a purchase order across the cost centres, and under added_by_the_company one measure for each
group of lines outside the agreed routes (cost centre, supplier and category) and the company's month last, each with
its rule, its standing and a sentence, the month's sentence, then the proposal the rules give. So code writes every row
of the report and every line of the summary from those fields and sentences, and the workflow has no model step.

find_month(message)            the one month in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the month asked for, to its groups and to the company's month last
report_rows(case)              the rows of the table, in the system's order
save_body(case)                the fields of save_maverick_report: month, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_maverick_report returns and saved what save_maverick_report returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
MONTH = r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b|\b(\d{4})-(0[1-9]|1[0-2])\b"
AUTHOR = "Maverick Buyer Report (workflow form)"
NOTHING = "Nothing was reported or saved."
GROUP_MARKS = ("repeat off contract", "repeat no contract", "once or twice", "cannot tell")
MONTH_MARKS = ("within", "follow up", "cannot tell")
MONTH_ROW = "Company's month"
PROPOSALS = (("cannot tell", "for the procurement lead, the records cannot tell"),
             ("repeat off contract", "for the procurement lead, repeat buying off contract to follow up"),
             ("repeat no contract", "for the procurement lead, repeat buying with no contract to source"),
             (None, "for the procurement lead, no repeat buying outside the agreed routes"))
SETTLE = ("repeat off contract", "repeat no contract", "cannot tell")
READ_KEYS = ("id", "month", "spend_lines", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "standings_sentence", "month_sentence", "proposal_the_rules_give")
HEADING = "Draft maverick buyer report. For the procurement lead. Not issued."
COLUMNS = "| # | Cost centre, supplier and category | Lines and route | Rule | Mark |"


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


def find_month(message):
    """The one month the message names, as its name and year ("July 2026"). The month is taken by one pattern from
    anywhere in the message, as a name and a year or as 2026-07, so the bare month, a sentence that holds it,
    "month: July 2026", "month July 2026" and the form as JSON text all give it. No month, or two different months, stops
    the run."""
    found = set()
    for name, year, iso_year, iso_month in re.findall(MONTH, str(message or "")):
        found.add("%s %s" % (name, year) if name else "%s %s" % (MONTHS[int(iso_month) - 1], iso_year))
    if len(found) != 1:
        raise SystemExit("The message must name one month that has ended, for example July 2026. It names %s. %s"
                         % (", ".join(sorted(found)) if found else "none", NOTHING))
    return found.pop()


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the month's spend outside a purchase order, held to the month asked for, to one row for each group in
    the system's order with the company's month last and once, and to the parts the report is written from. A month with
    no spend line stops with the system's sentence."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The month's spend lines were not read. %s" % NOTHING)
    if asked_for and case.get("month") != asked_for:
        raise SystemExit("The message names %s and the month that was read is %s. %s" % (asked_for, case.get("month"), NOTHING))
    if not case.get("spend_lines"):
        raise SystemExit("%s %s" % (_plain(case["added_by_the_company"].get("sentence")) or "No spend line was read.", NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in case["added_by_the_company"]]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the report is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    items = [str(m.get("item")) for m in measures]
    if not items or items[-1] != MONTH_ROW or items.count(MONTH_ROW) != 1 or items[:-1] != sorted(items[:-1]):
        raise SystemExit("The read of %s gives the rows %s, which are not one for each group in order and then %s. %s"
                         % (case["id"], "; ".join(items) or "none", MONTH_ROW, NOTHING))
    for m in measures:
        allowed = MONTH_MARKS if m.get("item") == MONTH_ROW else GROUP_MARKS
        if m.get("standing") not in allowed or not _plain(m.get("sentence")) or not _plain(m.get("rule")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words, a rule and a "
                             "sentence. %s" % (case["id"], m.get("item"), NOTHING))
    groups = [m["standing"] for m in measures[:-1]]
    month = "cannot tell" if "cannot tell" in groups else "follow up" if any(g.startswith("repeat") for g in groups) else "within"
    if measures[-1]["standing"] != month:
        raise SystemExit("The read of %s marks the company's month %s, and its groups give %s. %s"
                         % (case["id"], measures[-1]["standing"], month, NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def report_rows(case):
    """One row for each group in the system's order and the company's month last: the group, the system's sentence whole,
    the rule and the standing."""
    return [{"group": _cell(m["item"]), "lines_and_route": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most four lines; the Saved line is the fifth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    lines = ["Spend outside a purchase order in %s, across the cost centres." % case["month"],
             "The month: %s" % worked["month_sentence"],
             "The rows by mark: %s" % worked["standings_sentence"]]
    settle = [m["item"] for m in worked["rule_measures"] if m["standing"] in SETTLE]
    lines.append("The procurement lead decides any follow-up with a cost centre%s. Each row names the records, and no "
                 "person is accused." % ((", first: " + "; ".join(settle)) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_maverick_report, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"month": case["month"], "rows": report_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the maverick buyer report of %s was saved. No reply was written. %s"
                         % (case["month"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("month", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved maverick buyer report of %s, version %s, does not hold the report that was built. No reply "
                         "was written. Read the reports saved for the month before relying on any of them."
                         % (case["month"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the maverick buyer report is saved as a draft. No card was blocked and no one was written "
        "to." % draft["version"],
        "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["group"], r["lines_and_route"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names a month" prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
