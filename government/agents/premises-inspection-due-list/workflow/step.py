"""Premises Inspection Due List, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of a month of the
inspection plan gives the month and each food premises listed with the system's sentence and standing: the risk category
and its intervention frequency, the last food inspection, the next due date worked out, and whether it falls in the
month, is overdue, has no category, or rests on records that disagree. So code writes every row and every line of the
summary from those fields and sentences, and the workflow has no model step. Nothing in it sets a category or books a
visit.

find_month(message)                 the one month in the message
checked_read(case, asked_for)       holds the read to the month of the inspection plan asked for, or stops
file_rows(case)                     the rows of the table, one for each part of the read, in its order
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_inspection_due_list
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_inspection_due_list returns and saved what save_inspection_due_list returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH_ID = r"\b(20\d\d)-(0[1-9]|1[0-2])\b(?!-\d)"
MONTH_NAME = r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d\d)\b"
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
AUTHOR = "Premises Inspection Due List (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft food inspection due list. For the environmental health manager. No visit is booked."
PART_HEADER = "Month or premises"
SETTLE = {"records disagree": "the records disagree", "overdue": "overdue", "no category": "no risk category"}
PROPOSALS = ((("records disagree",), "for the environmental health manager, the records disagree: settle them before the visits are booked"), (("overdue",), "for the environmental health manager, inspections are overdue: book them first"), (("no category",), "for the environmental health manager, premises have no risk category: set one before a visit is due"), (("due this month",), "for the environmental health manager, the inspections due in the month are listed: book them"))
DEFAULT = "for the environmental health manager, no inspection falls due in the month"
DECIDES = {"for the environmental health manager, the records disagree: settle them before the visits are booked": "The environmental health manager settles which business is at the premises before the visit is booked.", "for the environmental health manager, inspections are overdue: book them first": "The environmental health manager books the overdue inspections first, then those due in the month.", "for the environmental health manager, premises have no risk category: set one before a visit is due": "The environmental health manager sets a risk category for each premises that has none.", "for the environmental health manager, the inspections due in the month are listed: book them": "The environmental health manager books a visit for each inspection due in the month.", "for the environmental health manager, no inspection falls due in the month": "The environmental health manager has no inspection to book for the month."}
ALL_CLEAR = "Nothing to settle before the visits are booked."
SAVED = "Saved: version %s of the due list is saved as a draft. No category is set and no visit is booked."
READ_KEYS = ("id", "added_by_the_authority")
WORKED_KEYS = ("case_line", "for_whom", "parts", "sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def find_month(message):
    """The one month the message names, by one pattern from anywhere in it: a year and month (2026-12) or a month and year
    in words (December 2026), in a typed sentence, the bare month, the builder's test line of the form, or the published
    form as JSON. No month, or two different months, stops the run."""
    text = str(message or "")
    found = {"%s-%s" % (y, m) for y, m in re.findall(MONTH_ID, text)}
    found |= {"%s-%02d" % (y, MONTHS.index(n.lower()) + 1) for n, y in re.findall(MONTH_NAME, text, re.I)}
    found = sorted(found)
    if len(found) != 1:
        raise SystemExit("The message must name one month, for example 2026-12 or December 2026. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the month of the inspection plan, held to the month of the inspection plan asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the month of the inspection plan did not come back as one month of the inspection plan. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the month of the inspection plan that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the draft is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["parts"]:
        raise SystemExit("The read of %s gives no part to write a row for. %s" % (case["id"], NOTHING))
    return case


def file_rows(case):
    """One row for each part the system gives, in its order, each with the system's sentence whole."""
    return [{"part": _cell(p["part"]), "what_the_records_show": _cell(_sentence(p["sentence"])), "source": _cell(p["source"]),
             "standing": _plain(p["standing"])} for p in case["added_by_the_authority"]["parts"]]


def proposal(case):
    """The first proposal whose standings any part has; otherwise the default."""
    standings = {p["standing"] for p in case["added_by_the_authority"]["parts"]}
    for wanted, words in PROPOSALS:
        if standings & set(wanted):
            return words
    return DEFAULT


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    settle = [p for p in worked["parts"] if p["standing"] in SETTLE]
    lines = [_sentence(worked["case_line"]), _sentence(worked["sentence"]),
             "To settle first: %s." % "; ".join("%s, %s" % (_plain(p["part"]), SETTLE[p["standing"]]) for p in settle)
             if settle else ALL_CLEAR, DECIDES[proposal(case)]]
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_inspection_due_list: the month of the inspection plan's id, which the tool puts in the path, then each field of the body by
    itself."""
    case = _loaded(case)
    return {"month": case["id"], "rows": file_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the due list of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("month", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved due list of %s, version %s, does not hold the due list that was built. No reply was "
                         "written. Read the drafts on the month of the inspection plan before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "",
                                               "| # | %s | What the records show | Source | Standing |" % PART_HEADER,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                          prints the arguments of the save
    # py step.py "a message that names 2026-12"   prints the month of the inspection plan's id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
