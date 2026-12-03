"""Variable Pay Check, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The payroll system's read of a quarter gives every row of the check: one row for each result
that needs a look, with a personal data point row after a result whose note is withheld, or one row that names every
result where all agree, each with the item, the rule, the standing in the words of the marks and the system's
sentence, then the system's summary sentence and the proposal its rules give. A leave is given only as its category,
and a note marked as holding personal details never leaves the system. Nothing is left for a model to judge. The code
here does the rest:

find_the_quarter(message)      the quarter the message names, or the result it names, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the quarter and its results, or stops
save_body(read, asked_for)     the body of save_variable_pay_check
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_variable_pay_check returns and saved what save_variable_pay_check returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

RESULT_ID = r"\bVPR-\d{4}\b"
QUARTER_IN_WORDS = r"\b(first|second|third|fourth)\s+quarter\s+of\s+(\d{4})\b"
QUARTER_SHORT = r"\bQ([1-4])\s*(\d{4})\b"
QUARTER_KEY = r"\b(\d{4})-Q([1-4])\b"
ORDINALS = ("first", "second", "third", "fourth")
AUTHOR = "Variable Pay Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("agrees", "difference", "not eligible", "approval missing", "disagree", "rules silent", "personal data point")
TO_CORRECT = ("difference", "not eligible", "approval missing")   # a mark that puts the result back before payment
PROPOSALS = ("for the reward manager, every result agrees with the plan",
             "for the reward manager, results to correct before payment", "for the reward manager, the records disagree",
             "for the reward manager, the rules do not cover it")
NAMED_IN_THE_SUMMARY = ("difference", "not eligible", "approval missing", "disagree", "rules silent")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft variable pay check. For the reward manager. Not issued."
COLUMNS = "| # | Result | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. On a cluster an MCP tool's output
    comes as {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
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


def written_date(value):
    """2026-10-16 as 16 Oct 2026, and 2026-10-16T10:00 as 16 Oct 2026 at 10:00. Any other text is given as it is."""
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}:\d{2}).*)?", str(value or ""))
    if not found:
        return _plain(value)
    day = "%d %s %s" % (int(found.group(3)), MONTHS[int(found.group(2)) - 1], found.group(1))
    return day + (" at " + found.group(4) if found.group(4) else "")


def find_the_quarter(message):
    """The quarter the message names, as JSON text {"quarter": "2026-Q3", "result_id": ""}. The quarter is taken from
    anywhere in the message in any of its three forms, "the third quarter of 2026", "Q3 2026" and "2026-Q3", so a
    sentence, the bare words, "quarter: Q3 2026", "quarter Q3 2026" and the form as JSON all give it, and the same quarter
    given twice counts once. A message that names a result by its id instead asks for that result's quarter. A message
    that names neither, as the clock's run does ("Check variable pay results for ."), gives both empty: the system then
    reads the last quarter closed. Two different quarters, two results, or a quarter and a result stop the run."""
    text = " ".join(str(message or "").split())
    quarters = []
    for word, year in re.findall(QUARTER_IN_WORDS, text, re.I):
        quarters.append("%s-Q%d" % (year, ORDINALS.index(word.lower()) + 1))
    quarters += ["%s-Q%s" % (year, n) for n, year in re.findall(QUARTER_SHORT, text, re.I)]
    quarters += ["%s-Q%s" % (year, n) for year, n in re.findall(QUARTER_KEY, text, re.I)]
    quarters = sorted(set(quarters))
    results = sorted(set(re.findall(RESULT_ID, text)))
    if len(quarters) > 1 or len(results) > 1 or (quarters and results):
        raise SystemExit("The message must name one quarter or one result, and it names %s. %s"
                         % (", ".join(quarters + results), NOTHING))
    return json.dumps({"quarter": quarters[0] if quarters else "", "result_id": results[0] if results else ""})


def proposal_of(rows):
    """The proposal the plan's rules give for these rows: a result to correct (a difference, not eligible, an approval
    missing), then disagree, then rules silent, otherwise every result agrees with the plan."""
    marks = [r.get("standing") for r in rows]
    if any(m in TO_CORRECT for m in marks):
        return PROPOSALS[1]
    if "disagree" in marks:
        return PROPOSALS[2]
    if "rules silent" in marks:
        return PROPOSALS[3]
    return PROPOSALS[0]


def result_of(row):
    """The result id a row names first."""
    found = re.findall(RESULT_ID, str(row.get("item") or ""))
    return found[0] if found else ""


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the quarter that was read. Returns the rows. A quarter that has not closed, or that
    holds no result, stops the run with the system's sentence. Any fault stops the run before anything is saved. No
    figure is worked out here and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("quarter"):
        raise SystemExit("The quarter was not read. %s" % NOTHING)
    asked = _loaded(asked_for) if asked_for else {}
    if asked.get("quarter") and read["quarter"] != asked["quarter"]:
        raise SystemExit("The message names %s and the quarter that was read is %s. %s" % (asked["quarter"], read["quarter"], NOTHING))
    if not read.get("results"):
        said = _plain(read.get("sentence")) or "The payroll system gave no result for the quarter."
        raise SystemExit(said if "Nothing was saved" in said else "%s %s" % (said, NOTHING))
    added = read.get("added_by_the_company")
    rows = added.get("check_rows") if isinstance(added, dict) else None
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for %s. %s" % (_plain(read.get("quarter_written")), NOTHING))
    faults = []
    held = [r.get("id") for r in read["results"] if isinstance(r, dict)]
    if asked.get("result_id") and asked["result_id"] not in held:
        faults.append("the result %s is not among the results of the quarter read" % asked["result_id"])
    quiet = added.get("results_taking_no_row") or []
    looked = [result_of(r) for r in rows if r.get("standing") != "personal data point"]
    everyone = len(looked) == 1 and rows[0].get("standing") == "agrees" and re.findall(RESULT_ID, str(rows[0].get("item"))) == held
    if not everyone and (len(set(looked)) != len(looked) or set(looked) & set(quiet) or set(looked) | set(quiet) != set(held)):
        faults.append("the rows and the results taking no row are not each result of the quarter once")
    withheld = sorted(r.get("id") for r in read["results"] if isinstance(r, dict) and r.get("notes_withheld"))
    if sorted(result_of(r) for r in rows if r.get("standing") == "personal data point") != withheld:
        faults.append("the personal data point rows do not match the results whose notes are withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not result_of(row) or name.startswith("-"):
            faults.append("a row names no result")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's check of %s does not hang together: %s. %s"
                         % (_plain(read.get("quarter_written")), "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the quarter, the system's summary sentence, what the records show,
    the personal data points, and who decides."""
    quarter = _plain(read.get("quarter_written"))
    plan, terms = read.get("plan") or {}, read.get("quarter_terms") or {}
    out = ["%s, %s, payment date %s." % (quarter[:1].upper() + quarter[1:], _plain(plan.get("name")), written_date(terms.get("payment_date"))),
           _plain(read["added_by_the_company"].get("summary"))]
    found = []
    for mark in NAMED_IN_THE_SUMMARY:
        items = [result_of(r) for r in rows if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every result agrees with the plan"))
    points = [result_of(r) for r in rows if r["standing"] == "personal data point"]
    if points:
        out.append("Personal data point: %s, a note withheld by the system and not used." % "; ".join(points))
    out.append("The reward manager approves a discretionary change and corrects or releases the results before payment; "
               "the plan's owner corrects a result.")
    return out


def save_body(read, asked_for=""):
    """The body of save_variable_pay_check: the quarter, one row for each row the system gives, with its result,
    sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    asked = _loaded(asked_for) if asked_for else {}
    return {"quarter": read["quarter_written"], "result_id": asked.get("result_id") or "",
            "rows": [{"result": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r.get("rule")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    quarter = _plain(read.get("quarter_written"))
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the checks saved for the quarter before relying on any of them."
                             % (quarter, draft["version"]))
        return ("Saved: version %s of the variable pay check is saved as a draft. No result was changed and nothing was paid."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The payroll system did not say that the check of %s was saved. No reply was written." % quarter)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["result"], row["what_the_records_show"], row["rule"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                                             prints the body of the save
    # py step.py "Check variable pay results for the third quarter of 2026."   prints the quarter and the result
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_the_quarter(" ".join(sys.argv[1:])))
