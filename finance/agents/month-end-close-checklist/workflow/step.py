"""Month-End Close Checklist, the code steps of the workflow. Plain Python, standard library only.

The company's ledger already does the whole of this job but the writing. One read of a month's close checklist gives
the month with its close window, each task with its title, owner, due day, dependencies, state and evidence, and the
lock dates, and under added_by_the_company each task worked out, and one measure for each task that is not plain done,
the lock date task and the working days of the close left, each with its standing, a sentence and the dependency the
system gives, then the proposal the rules give. So code writes every row of the review and every line of the summary
out of those fields and sentences, and the workflow has no model step.

find_month(message)            the one month in the message, in any shape the platform sends it, or today
checked_read(case, asked_for)  holds the read to the month asked for and to the parts the review is written from
review_rows(case)              the rows of the table, in the system's order
save_body(case)                the fields of save_close_checklist_review: month, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_close_checklist returns and saved what save_close_checklist_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

AUTHOR = "Month-End Close Checklist (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
MONTH_WRITTEN = r"\b([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
MONTH_ISO = r"\b(\d{4})-(\d{2})\b(?!-\d)"
TODAY = "today"
MARKS = ("met", "due today", "not yet due", "overdue", "blocked", "evidence missing", "no owner named", "control point",
         "disagree", "rules silent", "worked out")
PROPOSALS = ((("rules silent",), "for the finance controller, the checklist does not cover it"),
             (("disagree",), "for the finance controller, the records disagree"),
             (("control point",), "for the finance controller, a control point first"),
             (("blocked", "overdue", "evidence missing", "no owner named"), "for the finance controller, tasks to chase"),
             ((), "for the finance controller, nothing to chase"))
SHOWN = ("blocked", "overdue", "evidence missing", "no owner named", "disagree", "rules silent")
DAYS_ITEM = "Days of the close left"
READ_KEYS = ("id", "month", "month_written_out", "window_start_written_out", "close_day_written_out", "tasks", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "proposal_the_rules_give")
DECIDES = "Each task's owner marks it done, and the finance controller chases the tasks and sets the lock date."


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


def find_month(message):
    """The one month the message names, as 2026-11, or today where it names none. A month is read wherever it stands:
    the bare month, a sentence that holds it, "month: November 2026", "month November 2026" and the form as JSON text
    all give it, written as November 2026, Nov 2026 or 2026-11. The word today, or nothing, is the month whose close
    window holds the company's date. Two different months, or a month numbered past 12, stop the run."""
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
    if re.search(r"\btoday\b", text, re.I):
        found.append(TODAY)
    found = sorted(set(found))
    if wrong:
        raise SystemExit("The message names %s, which is not a month. %s" % (", ".join(wrong), NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one month, and it names %s. %s" % (", ".join(found), NOTHING))
    return found[0] if found else TODAY


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for marks, words in PROPOSALS if not marks or set(marks) & set(standings))


def checked_read(case, asked_for=""):
    """The read of the close checklist, held to the month asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the close checklist did not come back as one month's checklist. %s" % NOTHING)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if asked_for and asked_for != TODAY and case["month"] != asked_for:
        raise SystemExit("The message names the month %s and the checklist that was read is %s of %s. %s"
                         % (asked_for, case["id"], case["month"], NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    titles = {t.get("id"): t.get("title") for t in case["tasks"]}
    if not measures or measures[-1].get("item") != DAYS_ITEM or any(m.get("item") not in titles for m in measures[:-1]):
        raise SystemExit("The read of %s gives the rows %s, not tasks of the checklist with the days of the close left last. %s"
                         % (case["id"], ", ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or "dependency" not in (m.get("facts") or {}):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words, a sentence and "
                             "a dependency. %s" % (case["id"], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def _task(case, m):
    """The Task cell: the task's id and its title, or the words Days of the close left."""
    if m["item"] == DAYS_ITEM:
        return DAYS_ITEM
    title = next(t.get("title") for t in case["tasks"] if t.get("id") == m["item"])
    return "%s, %s" % (m["item"], title)


def review_rows(case):
    """One row for each measure, in the system's order: the task, the system's sentence whole, the system's dependency
    cell and the standing."""
    return [{"task": _cell(_task(case, m)), "owner_due_and_state": _cell(m["sentence"]), "dependency": _cell(m["facts"]["dependency"]),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    measures = case["added_by_the_company"]["rule_measures"]
    lines = ["%s, %s: the close window runs from %s to the close day, %s. %s" % (
        case["id"], case["month_written_out"], case["window_start_written_out"], case["close_day_written_out"], measures[-1]["sentence"])]
    shown = [m for m in measures if m["standing"] in SHOWN]
    points = [m for m in measures if m["standing"] == "control point"]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (_task(case, m), m["standing"], m["sentence"]) for m in shown))
    else:
        lines.append("Every %stask is plain done or not yet due." % ("other " if points else ""))
    if points:
        lines.append("Control point: " + " ".join("%s: %s" % (_task(case, m), m["sentence"]) for m in points))
    settle = ["%s, %s" % (m["item"], "where the records disagree and neither is chosen" if m["standing"] == "disagree"
                          else "which the checklist does not cover") for m in measures if m["standing"] in ("disagree", "rules silent")]
    lines.append(DECIDES + (" To settle first, for the finance controller: " + "; ".join(settle) + "." if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_close_checklist_review, each given to the Tool step as its own argument: the month as the
    system read it, which the save takes as its query."""
    case = _loaded(case)
    return {"month": case["month"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The ledger did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("month", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the checklist before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the close checklist review is saved as a draft. No task was marked done and no lock date was set." % draft["version"],
        "", "Draft close checklist review. For the finance controller. Not issued.", "",
        "| # | Task | Owner, due and state | Dependency | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["task"], r["owner_due_and_state"], r["dependency"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                                prints the body of the save
    # python step.py "a message that names November 2026"     prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
