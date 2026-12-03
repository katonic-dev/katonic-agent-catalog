"""Savings Tracker Check, the code steps of the workflow. Plain Python, standard library only.

The company's procurement system already does the whole of this job but the writing. One read of a closed month gives
each savings claim recorded in it with the purchase order it names, and under added_by_the_company one measure for each
claim, each with its rule, its standing and a sentence, the month's sentence, then the proposal the rules give. So code
writes every row of the check and every line of the summary from those fields and sentences, and the workflow has no
model step.

find_month(message)            the one month in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the month asked for and to one row for each claim
check_rows(case)               the rows of the table, in the order of the claims' ids
save_body(case)                the fields of save_savings_check: month, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_savings_check returns and saved what save_savings_check returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
MONTH = r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b|\b(\d{4})-(0[1-9]|1[0-2])\b"
AUTHOR = "Savings Tracker Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("supported", "overstated", "no order", "cannot tell")
PROPOSALS = (("cannot tell", "for the procurement lead, the records cannot tell"),
             ("no order", "for the procurement lead, savings with no order behind them"),
             ("overstated", "for the procurement lead, savings to correct"),
             (None, "for the procurement lead, every saving has its order"))
SETTLE = ("overstated", "no order", "cannot tell")
READ_KEYS = ("id", "month", "claims", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "standings_sentence", "month_sentence", "proposal_the_rules_give")
HEADING = "Draft savings tracker check. For the procurement lead. Not issued."
COLUMNS = "| # | Claim | Order and saving it supports | Rule | Mark |"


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
    """The read of the month's savings claims, held to the month asked for, to one row for each claim in the order of
    their ids, and to the parts the check is written from. A month with no claim stops with the system's sentence."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The month's savings claims were not read. %s" % NOTHING)
    if asked_for and case.get("month") != asked_for:
        raise SystemExit("The message names %s and the month that was read is %s. %s" % (asked_for, case.get("month"), NOTHING))
    if not case.get("claims"):
        raise SystemExit("%s %s" % (_plain(case["added_by_the_company"].get("sentence")) or "No claim was read.", NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in case["added_by_the_company"]]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    claims = [c.get("id") for c in case["claims"]]
    if claims != sorted(claims) or [str(m.get("item")).split(",")[0] for m in measures] != claims:
        raise SystemExit("The read of %s gives the rows %s, which are not one for each claim in the order of their ids. %s"
                         % (case["id"], "; ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("rule")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words, a rule and a "
                             "sentence. %s" % (case["id"], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def check_rows(case):
    """One row for each claim, in the order of their ids: the claim, the system's sentence whole, the rule and the standing."""
    return [{"claim": _cell(m["item"]), "order_and_saving": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most four lines; the Saved line is the fifth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    lines = ["Savings claimed in %s: %s." % (case["month"], ", ".join(c["id"] for c in case["claims"])),
             "The month: %s" % worked["month_sentence"],
             "The rows by mark: %s" % worked["standings_sentence"]]
    settle = [m["item"].split(",")[0] for m in worked["rule_measures"] if m["standing"] in SETTLE]
    lines.append("The procurement lead decides what is reported as saved%s." % (
        (", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_savings_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"month": case["month"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the savings check of %s was saved. No reply was written. %s"
                         % (case["month"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("month", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved savings check of %s, version %s, does not hold the check that was built. No reply was "
                         "written. Read the checks saved for the month before relying on any of them."
                         % (case["month"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the savings check is saved as a draft. No claim was corrected." % draft["version"],
        "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["claim"], r["order_and_saving"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names a month" prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
