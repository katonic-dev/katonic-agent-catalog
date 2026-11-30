"""Month-End Close Checklist, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The ledger's read of one month's close checklist gives every row of the review: the
task, the rule, the standing in the words of the marks, the system's sentence and the dependency cell, and then the
proposal its rules give. The agent's instructions tell the model to judge no row again, to quote each sentence in full
and to give the system's proposal. So nothing is left for a model to judge, and code does the whole job:

find_month(message, month)     the month the message or the form's field names, or "-" when none is named
checked_rows(read, asked_for)  holds the system's rows to the checklist's tasks in the rules' order, or stops
save_body(read, asked_for)     the body of save_close_checklist_review
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_close_checklist returns and saved what save_close_checklist_review returns. The ledger reads "-" as
the month whose close window holds the company's date. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH = r"\b((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}|\d{4}-\d{2})\b"
NO_MONTH = r"\bfor\s*\.?\s*$"
AUTHOR = "Month-End Close Checklist (workflow)"
NOTHING = "Nothing was reviewed or saved."
LOCK_TASK = "CL-20"
LAST = "Days of the close left"
MARKS = ("met", "due today", "not yet due", "overdue", "blocked", "evidence missing", "no owner named", "control point",
         "disagree", "rules silent", "worked out")
ORDER = ((("rules silent",), "for the finance controller, the checklist does not cover it"),
         (("disagree",), "for the finance controller, the records disagree"),
         (("control point",), "for the finance controller, a control point first"),
         (("blocked", "overdue", "evidence missing", "no owner named"), "for the finance controller, tasks to chase"))
OTHERWISE = "for the finance controller, nothing to chase"
DONE_WITH_A_ROW = ("disagree", "rules silent")   # a task marked done whose reconciliation takes a row
SHOWN = ("blocked", "overdue", "evidence missing", "no owner named", "disagree", "rules silent")
SETTLE = ("disagree", "rules silent")             # marks a person settles before deciding
HEADING = "Draft close checklist review. For the finance controller. Not issued."
COLUMNS = "| # | Task | Owner, due and state | Dependency | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_month(message, month=""):
    """The month the message or the form's field names, as written. A message that ends "for ." names none, and the
    month is then "-", which the ledger reads as the month whose close window holds the company's date. No month and
    no empty place, or two months, stop the run."""
    message, month = message or "", (month or "").strip()
    found = set(re.findall(MONTH, message)) | ({month} if month else set())
    if len(found) > 1 or (not found and not re.search(NO_MONTH, message)):
        raise SystemExit("The message must name one month as the month and the year, for example November 2026, or leave the "
                         "month empty for the month in its close window. It names %s. %s" % (", ".join(sorted(found)) or "none", NOTHING))
    return found.pop() if found else "-"


def _tasks(read):
    """The checklist's tasks by id, in the checklist's order."""
    return {t.get("id"): t for t in read.get("tasks") or [] if isinstance(t, dict)}


def rows_hold_the_tasks(read, rows):
    """Whether the rows are the ones the rules give, in their order: the tasks before the lock date task in the
    checklist's order, each once, among them every task not done and every task with no owner, and a task marked done
    only where its reconciliation takes a row; then the lock date task; and last the days of the close left."""
    tasks, worked = _tasks(read), read["added_by_the_company"].get("tasks_worked_out") or {}
    order = [t for t in tasks if t != LOCK_TASK]
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got[-2:] != [LOCK_TASK, LAST] or not all(g in order for g in got[:-2]):
        return False
    places = [order.index(g) for g in got[:-2]]
    if places != sorted(set(places)):
        return False
    must = [t for t in order if not (worked.get(t) or {}).get("done") or not tasks[t].get("owner_id")]
    done_rows = [r for r in rows[:-2] if isinstance(r, dict) and (worked.get(r.get("item")) or {}).get("done")
                 and tasks[r["item"]].get("owner_id")]
    return all(t in got for t in must) and all(r.get("standing") in DONE_WITH_A_ROW for r in done_rows)


def proposal_of(rows):
    """The proposal the rules give for these rows: the first group of ORDER among the marks, otherwise nothing to chase."""
    marks = [r["standing"] for r in rows]
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the checklist that was read. Returns the rows, in the rules' order. Any fault stops the
    run before anything is saved. No date or count is worked out here and no row is judged again: the code only checks
    that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("month_written_out") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The close checklist was not read. %s" % NOTHING)
    month, added = read["month_written_out"], read["added_by_the_company"]
    if asked_for not in (None, "", "-") and asked_for not in (month, read.get("month")):
        raise SystemExit("The message names %s and the checklist that was read is of %s. %s" % (asked_for, month, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (month, NOTHING))
    faults = []
    if not rows_hold_the_tasks(read, rows):
        faults.append("the rows are not each open task in the checklist's order, then %s, then %s" % (LOCK_TASK, LAST))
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
        raise SystemExit("The system's close checklist of %s does not hang together: %s. %s" % (month, "; ".join(faults), NOTHING))
    return rows


def task_cell(read, row):
    """The Task cell: the task's id and its title as the checklist gives them, or the words Days of the close left."""
    title = (_tasks(read).get(row["item"]) or {}).get("title")
    return "%s, %s" % (row["item"], _plain(title)) if title else _plain(row["item"])


def _dependency(row):
    """The Dependency cell: the system's cell, or "-" where the system gives none."""
    return _plain((row.get("facts") or {}).get("dependency")) or "-"


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the month and its window, what the records show, the control
    points, who decides."""
    out = ["%s, close window %s to %s; %s"
           % (read["month_written_out"], read.get("window_start_written_out"), read.get("close_day_written_out"), _plain(rows[-1]["sentence"]))]
    shown = [r for r in rows if r["standing"] in SHOWN]
    if shown:
        out.append("What the records show: %s" % " ".join("%s, %s: %s" % (r["item"], r["standing"], _plain(r["sentence"])) for r in shown))
    else:
        out.append("What the records show: every other task is plain done or not yet due.")
    control = [task_cell(read, r) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s, the lock date set while other tasks were not done. Each row names the record that holds "
                   "it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("Each task's owner marks it done, and the finance controller chases the tasks and sets the lock date%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_close_checklist_review: the month the system read, one row for each row the system gives, with
    its task and title, sentence, dependency cell and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"month": read["month_written_out"],
            "rows": [{"task": task_cell(read, r), "owner_due_and_state": _plain(r["sentence"]), "dependency": _dependency(r),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    month = read["month_written_out"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved for the month before relying on any of them."
                             % (month, draft["version"]))
        return ("Saved: version %s of the close checklist review is saved as a draft. No task was marked done and no lock date was set."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The ledger did not say that the review of the close checklist of %s was saved. No reply was written." % month)


def render_reply(read, saved):
    """The reply in the shape the agent's instructions set. Every date and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, task_cell(read, r), _plain(r["sentence"]), _dependency(r), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                        prints the body of the save
    # python step.py "for November 2026"              prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
