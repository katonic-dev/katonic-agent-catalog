"""Flight Delay Code Review, the code steps of the workflow. Plain Python, standard library only.

One week's late departures, each delay's codes measured against the delay and the causes its events show, for the
operations control manager. The operations system's read gives one row for each departure 5 minutes or more late, with a
standing and a sentence, and the week's minutes by cause and by station. The code checks the read and writes the review
out of those fields: no model reads or writes anything.

find_week(message)             the one week the message names, such as 2026-W47
checked_read(case, asked)      holds the read to the week asked for and to the parts the delay code review is written from, or stops
table_rows(case)               the rows of the table: one for each departure 5 minutes or more late in the week, in the order the system gives them
save_body(case)                the body of save_delay_code_review: the id, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_delay_code_review returns and saved what save_delay_code_review returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"(?i)\b(20\d\d)-W(0[1-9]|[1-4]\d|5[0-3])\b"
DEFAULT = "last"
AUTHOR = "Flight Delay Code Review (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("coded", "no code", "miscellaneous code", "disagrees")
RULES = ((("no code", "miscellaneous code"), (), "for the operations control manager, delays to code"), (("disagrees",), (), "for the operations control manager, delay codes to review"))
OTHERWISE = "for the operations control manager, every delay coded"
OPEN_MARKS = ("no code", "miscellaneous code", "disagrees")
SETTLE_MARKS = ("no code", "miscellaneous code")
READ_KEYS = ("week",)
WORKED_KEYS = ("day_of_the_review", "headline", "detail", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
EVERY_ONE = "Every delay is coded, and every code agrees with its events."
DECIDES = "The operations control manager decides how each delay is coded, and no delay is recoded on the strength of this review."
SETTLE = "Delays to code"
HEADING = "Draft delay code review. For the operations control manager. Not a recoding."
COLUMNS = "| # | Delay | What the records show | Source | Mark |"
SAVED = "as a draft delay code review. No delay was recoded."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_week(message):
    """The one week the message names, as YYYY-Www, wherever it stands: alone (2026-W47), in a sentence, after the
    form's field id (week: 2026-W47 or week 2026-W47), in the form as JSON ({"week": "2026-W47"}), or with the
    field again after it. A week given twice counts once. With no week, as when the clock starts the run with the field
    empty, it gives "last": the system reads that as the week before the company's week, and the read names the week it read. Two
    different weeks stop the run before any read."""
    found = []
    for year, week in re.findall(PATTERN, str(message or "")):
        period = "%s-W%s" % (year, week)
        if period not in found:
            found.append(period)
    if not found:
        return DEFAULT
    if len(found) > 1:
        raise SystemExit("The message must name one week, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _rows(case):
    return case["added_by_the_system"]["rows"]


def _agrees(case):
    """Every row is a delay of 5 minutes or more. A row with no code is no code; with DC-99, miscellaneous code; with
    coded minutes that do not add up to the delay, disagrees; any other row is coded or disagrees."""
    faults = []
    for r in _rows(case):
        f = r["facts"] if isinstance(r.get("facts"), dict) else {}
        codes, late, coded = f.get("codes") or [], f.get("delay_minutes"), f.get("coded_minutes")
        if not isinstance(late, int) or late < 5:
            faults.append("%s is not a delay of 5 minutes or more" % r["item"])
            continue
        want = ("no code" if not codes else "miscellaneous code" if "DC-99" in codes
                else "disagrees" if coded != late else None)
        if (want and r["standing"] != want) or (not want and r["standing"] not in ("coded", "disagrees")):
            faults.append("the mark of %s does not agree with its codes" % r["item"])
    return faults


def checked_read(case, asked=""):
    """The read, held to the week asked for and to the parts the delay code review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one week's late departures with their delay codes measured. %s" % NOTHING)
    if asked and asked != DEFAULT and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the delay code review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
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
    """One row for each delay, in the order the system gives them. The item is the system's, what the records show is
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
    """The fields of save_delay_code_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"week": case["id"], "rows": table_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the delay code review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved delay code review of %s, version %s, does not hold the delay code review that was built. No reply was written. "
                         "Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                 prints the body of the save
    # python step.py "Review the delay codes for 2026-W47."   prints the week
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_week(" ".join(sys.argv[1:])))
