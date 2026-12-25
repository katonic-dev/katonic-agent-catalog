"""Crew Roster Rule Check, the code steps of the workflow. Plain Python, standard library only.

One month's draft roster, each crew member's planned duties measured against the duty limits DL-1 to DL-3 for the crew
planning manager. The crew system's read gives one row for each crew member with planned duties: the longest planned
duty, the shortest rest between planned duties and the planned flight time, each against its limit, with a standing and
a sentence. The code checks the read and writes the check from those fields: no model reads or writes anything.

find_month(message)            the one month the message names, such as 2027-01
checked_read(case, asked)      holds the read to the month asked for and to the parts the roster rule check is written from, or stops
table_rows(case)               the rows of the table: one for each crew member with planned duties in the month, in the order the system gives them
save_body(case)                the body of save_roster_rule_check: the id, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_roster_rule_check returns and saved what save_roster_rule_check returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"\b(20\d\d)-(0[1-9]|1[0-2])\b(?!-\d)"
WORDS = r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? +(20\d\d)\b"
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
DEFAULT = "next"
AUTHOR = "Crew Roster Rule Check (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("within limits", "at the limit", "over a limit", "cannot tell")
RULES = ((("over a limit",), (), "for the crew planning manager, planned duties over a limit to change"), (("cannot tell",), (), "for the crew planning manager, planned duties to complete"), (("at the limit",), (), "for the crew planning manager, crew planned at a limit"))
OTHERWISE = "for the crew planning manager, every crew member within limits"
OPEN_MARKS = ("over a limit", "at the limit", "cannot tell")
SETTLE_MARKS = ("cannot tell",)
READ_KEYS = ("month",)
WORKED_KEYS = ("day_of_the_review", "headline", "detail", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
EVERY_ONE = "Every crew member is planned within limits."
DECIDES = "The crew planning manager decides what is changed on the roster and when it is published, and nothing is changed on the strength of this check."
SETTLE = "Planned duties to complete"
HEADING = "Draft roster rule check. For the crew planning manager. Not a change to the roster."
COLUMNS = "| # | Crew member | What the records show | Source | Mark |"
SAVED = "as a draft roster rule check. This check changes and publishes nothing."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_month(message):
    """The one month the message names, as YYYY-MM, wherever it stands: alone (2027-01), in words (Jan 2027 or January 2027),
    in a sentence, after the form's field id (month: 2027-01 or month 2027-01), in the form as JSON
    ({"month": "2027-01"}), or with the field again after it. A month given twice counts once. With no month, as when
    the clock starts the run with the field empty, it gives "next": the system reads that as the month after the company's month, and
    the read names the month it read. Two different months stop the run before any read."""
    text = str(message or "")
    found = []
    for year, month in re.findall(PATTERN, text):
        if "%s-%s" % (year, month) not in found:
            found.append("%s-%s" % (year, month))
    for name, year in re.findall(WORDS, text):
        period = "%s-%02d" % (year, MONTHS.index(name.lower()[:3]) + 1)
        if period not in found:
            found.append(period)
    if not found:
        return DEFAULT
    if len(found) > 1:
        raise SystemExit("The message must name one month, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _rows(case):
    return case["added_by_the_system"]["rows"]


def _agrees(case):
    """A row's mark must follow from its facts and the limits the read gives: over a limit when the longest planned
    duty or the planned flight time is above its limit or the shortest rest is below it, cannot tell when a planned duty
    has no end, at the limit when a value is exactly on its limit, and within limits otherwise."""
    limits = {x["id"]: x["limit_minutes"] for x in case["added_by_the_system"].get("limits", [])}
    faults = []
    for r in _rows(case):
        f = r["facts"] if isinstance(r.get("facts"), dict) else {}
        duty, rest, flown = f.get("longest_duty_minutes"), f.get("shortest_rest_minutes"), f.get("flight_minutes")
        if not limits or duty is None or flown is None:
            faults.append("the facts of %s do not hold its planned duties" % r["item"])
            continue
        over = duty > limits["DL-1"] or flown > limits["DL-3"] or (rest is not None and rest < limits["DL-2"])
        at = duty == limits["DL-1"] or flown == limits["DL-3"] or rest == limits["DL-2"]
        want = ("over a limit" if over else "cannot tell" if f.get("duties_without_end") else "at the limit" if at
                else "within limits")
        if r["standing"] != want:
            faults.append("the mark of %s does not agree with its planned duties" % r["item"])
    return faults


def checked_read(case, asked=""):
    """The read, held to the month asked for and to the parts the roster rule check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one month's draft roster with every crew member's planned duties measured. %s" % NOTHING)
    if asked and asked != DEFAULT and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the roster rule check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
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
    """One row for each crew member, in the order the system gives them. The item is the system's, what the records show is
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
    """The fields of save_roster_rule_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"month": case["id"], "rows": table_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the roster rule check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved roster rule check of %s, version %s, does not hold the roster rule check that was built. No reply was written. "
                         "Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                 prints the body of the save
    # python step.py "Check the draft roster for 2027-01."   prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
