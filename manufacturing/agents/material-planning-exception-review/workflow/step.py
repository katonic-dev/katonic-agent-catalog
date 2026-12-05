"""Material Planning Exception Review, the code steps of the workflow. Plain Python, standard library only.

The company's ERP already does the whole of this job but the writing. One read of a planning run's exception review
gives the run as held and what the ERP worked out for the company date: one row for each exception message, grouped by
item (SY-1), with whether it still stands (SY-2, SY-3) and the figures behind it (SY-4), each with the rule, a standing in
the words of the marks, a sentence and a source with its facts, the headline, who decides, and the proposal the rules give.
Every row turns on recorded figures. So code writes every row, and the workflow has no model step.

find_run(message)               the one planning run the message names, such as MPR-7701
checked_read(case, asked)       holds the read to the planning run asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each row the system gives, in its order
save_body(case)                 the body of save_exception_review: the id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_exception_review returns and saved what save_exception_review returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

IDS = r"(?i)\bMPR-\d+\b(?!-\d)"
AUTHOR = "Material Planning Exception Review (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "run_id"
MARKS = ("pull in", "push out", "cancel", "past due", "settled", "cannot tell", "none")
EXCEPTIONS = ("pull in", "push out", "cancel", "past due", "cannot tell")
PROPOSALS = ("for the production planner, actions to confirm", "for the production planner, cannot tell: records missing", "for the production planner, nothing left to act on")
PROPOSAL_MARKS = (("pull in", "push out", "cancel", "past due"), ("cannot tell",), ())
RULES = ("SY-1", "SY-2", "SY-3", "SY-4", "SY-5")
HEADING = "Draft planning exception review. For the production planner. No order moved."
SAVED = "of the planning exception review is saved as a draft. No order is firmed, moved or cancelled."
NOTHING_OPEN = "No row is pull in, push out, cancel, past due or cannot tell, by the system's measure."
READ_KEYS = ("id", "run_on", "planner_id", "plant_id", "message_ids", "added_by_the_company")
WORKED_KEYS = ("headline", "check_rows", "standing_by_row", "proposal_the_rules_give", "decides")
ROW_KEYS = ("item", "rule", "standing", "sentence", "source", "facts")

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_run(message):
    """The one planning run id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (run_id: MPR-7701 or run_id MPR-7701), in the form as JSON ({"run_id": "MPR-7701"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(IDS, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no planning run. Give its id, for example MPR-7701. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one planning run, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _rows(case):
    return _worked(case)["check_rows"]


def _row_faults(case):
    """Each standing held to the facts beside it: a message whose order or stock record is not held cannot be told, one
    whose order is closed or already moved is settled, a past due message stands only when the order is due before the
    company date, and a standing message carries the action of its kind. The messages come grouped by item."""
    faults = []
    today = (case.get("added_by_the_company") or {}).get("company_date") or ""
    action = {"reschedule in": "pull in", "reschedule out": "push out", "cancel": "cancel", "past due": "past due"}
    rows = _rows(case)
    for r in rows:
        f, point, standing = r["facts"], r["item"], r["standing"]
        if point == "messages":
            want = "none" if f.get("count") == 0 else "recorded"
        elif point.startswith("message "):
            kind = f.get("kind")
            if not f.get("order_held") or not f.get("stock_held"):
                want = "cannot tell"
            elif f.get("order_status") != "open":
                want = "settled"
            elif kind in ("reschedule in", "reschedule out"):
                want = action[kind] if f.get("order_due") == f.get("from_day") else "settled"
            elif kind == "past due":
                want = "past due" if (f.get("order_due") or "") < today else "settled"
            else:
                want = action.get(kind, standing)
        else:
            faults.append("the row %s is not one a review gives" % point)
            continue
        if standing != want:
            faults.append("the %s is %s and its facts give %s" % (point, standing, want))
    items = [r["facts"].get("item_id") for r in rows if r["item"].startswith("message ")]
    if items != sorted(items):
        faults.append("the messages are not grouped by item")
    return faults


def _proposal(case):
    """The first of the proposals of the instructions that holds: the first whose marks a row has, else the last."""
    marks = [r["standing"] for r in _rows(case)]
    for proposal, wanted in zip(PROPOSALS, PROPOSAL_MARKS):
        if not wanted or set(wanted) & set(marks):
            return proposal
    return PROPOSALS[-1]


def checked_read(case, asked=""):
    """The read of the planning run with its check worked out, held to the planning run asked for and to the parts the check is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read of the planning run did not come back as one planning run with its check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the planning run that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["check_rows"]:
        raise SystemExit("The ERP gives no row for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
    faults = []
    for r in worked["check_rows"]:
        lacks = [k for k in ROW_KEYS if k not in r] if isinstance(r, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("a row lacks %s" % ", ".join(lacks))
        elif r["standing"] not in MARKS:
            faults.append('the row %s has the standing "%s", which is not one of: %s' % (r["item"], r["standing"], ", ".join(MARKS)))
        elif not _plain(r["item"]) or not _plain(r["sentence"]) or not _plain(r["source"]):
            faults.append("a row of %s has no point, sentence or source" % r["rule"])
        elif r["rule"] not in RULES:
            faults.append("the row %s turns on %s, which is not one of the rules %s" % (r["item"], r["rule"], ", ".join(RULES)))
    if not faults and len({r["item"] for r in worked["check_rows"]}) != len(worked["check_rows"]):
        faults.append("two rows have the same point")
    if not faults and worked["standing_by_row"] != {r["item"]: r["standing"] for r in worked["check_rows"]}:
        faults.append("the standing of each row is not the standing the read gives by row")
    if not faults:
        faults += _row_faults(case)
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks of the rows give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def check_rows(case):
    """One row for each row the system gives, in its order. The Point is the system's item, what the records show is the
    system's sentence whole, the Rule and the Source are the system's, and the mark is its standing."""
    return [{"point": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]) or "-",
             "source": _plain(r["source"]) or "-", "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """Three lines; the Saved line is the fourth and is written once the system has said the draft was saved. The first
    is the system's headline, the second names each row to look at by its point, its rule and its mark, and the third is
    the system's sentence on who decides."""
    worked = _worked(case)
    looks = ["%s (%s): %s" % (r["item"], r["rule"], r["standing"]) for r in _rows(case) if r["standing"] in EXCEPTIONS]
    return [_plain(worked["headline"]), "To look at: %s." % "; ".join(looks) if looks else NOTHING_OPEN,
            _plain(worked["decides"])]


def save_body(case):
    """The fields of save_exception_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {ID_FIELD: case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The ERP did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", ID_FIELD)}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get(ID_FIELD, case["id"]) != case["id"]:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the exception reviews saved on it before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "",
        "| # | Point | What the records show | Rule | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["point"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json            prints the body of the save
    # python step.py "Review the exception messages of planning run MPR-7701."   prints the id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_run(" ".join(sys.argv[1:])))
