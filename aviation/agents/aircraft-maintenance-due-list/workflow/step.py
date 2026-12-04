"""Aircraft Maintenance Due List, the code steps of the workflow. Plain Python, standard library only.

The tasks of the maintenance programme that apply to one aircraft, measured against the window for the maintenance
controller. The engineering system's read gives one row for each task with its interval, its last accomplishment and
what is left by each measure, with a standing and a sentence, overdue first. The code checks the read and writes the due
list from those fields: no model reads or writes anything.

find_aircraft(message)         the one aircraft the message names, such as ACF-301
checked_read(case, asked)      holds the read to the aircraft asked for and to the parts the maintenance due list is written from, or stops
table_rows(case)               the rows of the table: one for each task of the maintenance programme that applies to the aircraft, in the order the system gives them
save_body(case)                the body of save_maintenance_due_list: the id, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_maintenance_due_list returns and saved what save_maintenance_due_list returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"(?i)\bACF-\d+\b"
AUTHOR = "Aircraft Maintenance Due List (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("overdue", "due", "not due", "cannot tell")
RULES = ((("overdue",), (), "for the maintenance controller, a task overdue"), (("cannot tell",), (), "for the maintenance controller, a task record to complete"), (("due",), (), "for the maintenance controller, tasks due to plan"))
OTHERWISE = "for the maintenance controller, no task due in the window"
OPEN_MARKS = ("overdue", "due", "cannot tell")
SETTLE_MARKS = ("cannot tell",)
READ_KEYS = ("aircraft", "utilisation")
WORKED_KEYS = ("day_of_the_review", "headline", "detail", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
WINDOW = {"hours_left": 100, "cycles_left": 100, "days_left": 30}
ORDER = ("overdue", "due", "cannot tell", "not due")
EVERY_ONE = "No task falls due within the window."
DECIDES = "The maintenance controller decides when each task is planned, and signs off nothing on the strength of this list."
SETTLE = "Task records to complete"
HEADING = "Draft maintenance due list. For the maintenance controller. Not a sign-off or a release to service."
COLUMNS = "| # | Task | What the records show | Source | Mark |"
SAVED = "as a draft maintenance due list. No task was signed off and nothing was released."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_aircraft(message):
    """The one aircraft id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (aircraft_id: ACF-301 or aircraft_id ACF-301), in the form as JSON ({"aircraft_id": "ACF-301"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no aircraft. Give the aircraft's id, for example ACF-301. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one aircraft, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _rows(case):
    return case["added_by_the_system"]["rows"]


def _agrees(case):
    """A row marked cannot tell has nothing left by any measure; every other row's mark is the worst of its measures, and
    the rows come overdue first, then due, then cannot tell, then not due."""
    faults = []
    for r in _rows(case):
        facts = r["facts"] if isinstance(r.get("facts"), dict) else {}
        left = [(k, facts.get(k)) for k in WINDOW if facts.get(k) is not None]
        states = ["overdue" if n < 0 else "due" if n <= WINDOW[k] else "not due" for k, n in left]
        want = "cannot tell" if not left else min(states, key=ORDER.index)
        if r["standing"] != want:
            faults.append("the mark of %s does not agree with what is left" % r["item"])
    ranks = [ORDER.index(r["standing"]) for r in _rows(case) if r.get("standing") in ORDER]
    if ranks != sorted(ranks):
        faults.append("the rows are not overdue first")
    return faults


def checked_read(case, asked=""):
    """The read, held to the aircraft asked for and to the parts the maintenance due list is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one aircraft with its programme tasks measured. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the maintenance due list is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    if not isinstance(_rows(case), list) or not _rows(case):
        faults.append("it holds no row")
    else:
        for r in _rows(case):
            lacks = [k for k in ROW_KEYS if k not in r] if isinstance(r, dict) else list(ROW_KEYS)
            if lacks:
                faults.append("a row lacks %s" % ", ".join(lacks))
            elif r["standing"] not in MARKS:
                faults.append('%s has the standing "%s", which is not one of: %s' % (r["item"], r["standing"], ", ".join(MARKS)))
            elif not _plain(r["sentence"]) or not _plain(r["item"]):
                faults.append("a row has no item or no sentence")
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    items = [r["item"] for r in _rows(case)]
    if len(items) != len(set(items)):
        faults.append("an item is given twice")
    if worked["standing_by_item"] != {r["item"]: r["standing"] for r in _rows(case)}:
        faults.append("the standings by item are not the standings of the rows")
    faults += _agrees(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """The first rule of the instructions that holds, from the marks. Otherwise the last."""
    for marks, items, proposal in RULES:
        if any(r["standing"] in marks and (not items or r["item"].split(" ")[0] in items) for r in _rows(case)):
            return proposal
    return OTHERWISE


def table_rows(case):
    """One row for each task of the maintenance programme, in the order the system gives them. The item is the system's, what the records show is
    the system's sentence whole, the source is the system's and the mark is the system's standing."""
    return [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "source": _plain(r["source"]) or "-",
             "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """At most four lines; the Saved line comes after them and is written once the system has said the draft was saved."""
    worked = case["added_by_the_system"]
    lines = [worked["headline"], worked["detail"]]
    said = ["%s, %s: %s" % (r["item"], r["standing"], _plain(r["sentence"])) for r in _rows(case) if r["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else EVERY_ONE)
    settle = [r["item"] for r in _rows(case) if r["standing"] in SETTLE_MARKS]
    lines.append(DECIDES + (" %s: %s." % (SETTLE, "; ".join(settle)) if settle else ""))
    return [_plain(line) for line in lines if _plain(line)]


def save_body(case):
    """The fields of save_maintenance_due_list, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"aircraft_id": case["id"], "rows": table_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the maintenance due list of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved maintenance due list of %s, version %s, does not hold the maintenance due list that was built. No reply was written. "
                         "Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                 prints the body of the save
    # python step.py "List the maintenance tasks due on aircraft ACF-301."   prints the aircraft
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_aircraft(" ".join(sys.argv[1:])))
