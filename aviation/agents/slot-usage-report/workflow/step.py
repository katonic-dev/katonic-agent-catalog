"""Slot Usage Report, the code steps of the workflow. Plain Python, standard library only.

One slot-coordinated station's slot series this season, each one's usage measured against the threshold, for the network
planner. The operations system's read gives one row for each series, with a standing and a sentence with the slots held
and used and the share, at risk first. The code checks the read and writes the report out of those fields: no model
reads or writes anything.

find_station(message)          the one station the message names, such as STN-12
checked_read(case, asked)      holds the read to the station asked for and to the parts the slot usage report is written from, or stops
table_rows(case)               the rows of the table: one for each of the airline's slot series at the station this season, in the order the system gives them
save_body(case)                the body of save_slot_usage_report: the id, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_slot_usage_report returns and saved what save_slot_usage_report returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"(?i)\bSTN-\d+\b"
AUTHOR = "Slot Usage Report (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("kept", "at risk", "cannot tell")
RULES = ((("at risk",), (), "for the network planner, slot series at risk"), (("cannot tell",), (), "for the network planner, slot records to complete"))
OTHERWISE = "for the network planner, every slot series kept"
OPEN_MARKS = ("at risk", "cannot tell")
SETTLE_MARKS = ("cannot tell",)
READ_KEYS = ("station",)
WORKED_KEYS = ("day_of_the_review", "headline", "detail", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
THRESHOLD = 80
ORDER = ("at risk", "cannot tell", "kept")
EVERY_ONE = "Every slot series is kept."
DECIDES = "The network planner decides what is done about each series at risk, and no slot is handed back on the strength of this report."
SETTLE = "Slot records to complete"
HEADING = "Draft slot usage report. For the network planner. Not a slot return or a schedule change."
COLUMNS = "| # | Slot series | What the records show | Source | Mark |"
SAVED = "as a draft slot usage report. No slot was handed back and no record was changed."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_station(message):
    """The one station id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (station_id: STN-12 or station_id STN-12), in the form as JSON ({"station_id": "STN-12"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no station. Give the station's id, for example STN-12. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one station, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _rows(case):
    return case["added_by_the_system"]["rows"]


def _agrees(case):
    """A row with no slots used counted cannot be told; a row using under 80% of the slots held is at risk; any other row
    is kept. The rows come at risk first, then cannot tell, then kept."""
    faults = []
    for r in _rows(case):
        f = r["facts"] if isinstance(r.get("facts"), dict) else {}
        used, held = f.get("slots_used"), f.get("slots_held_to_date")
        if not isinstance(used, int) or not isinstance(held, int) or held <= 0:
            want = "cannot tell"
        else:
            want = "at risk" if used * 100 < THRESHOLD * held else "kept"
        if r["standing"] != want:
            faults.append("the mark of %s does not agree with its usage" % r["item"])
    ranks = [ORDER.index(r["standing"]) for r in _rows(case) if r.get("standing") in ORDER]
    if ranks != sorted(ranks):
        faults.append("the rows are not at risk first")
    return faults


def checked_read(case, asked=""):
    """The read, held to the station asked for and to the parts the slot usage report is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one station with its slot series measured. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the slot usage report is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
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
    """One row for each slot series, in the order the system gives them. The item is the system's, what the records show is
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
    """The fields of save_slot_usage_report, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"station_id": case["id"], "rows": table_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the slot usage report of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved slot usage report of %s, version %s, does not hold the slot usage report that was built. No reply was written. "
                         "Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                 prints the body of the save
    # python step.py "Report the slot usage at station STN-12."   prints the station
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_station(" ".join(sys.argv[1:])))
