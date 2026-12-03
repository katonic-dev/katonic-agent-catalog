"""Flight Disruption Summary, the code steps of the workflow. Plain Python, standard library only.

One flight that did not run as planned, summarised for the duty manager. The operations system's read gives the flight
with its status, cause and events, and its passengers in groups: those who end their journey at the destination, and
those connecting to each onward flight. Each group comes with a standing, a sentence and its bookings as the source. The
code checks the read and writes the summary from those fields: no model reads or writes anything.

find_flight(message)           the one flight the message names, such as LEG-4101
checked_read(case, asked)      holds the read to the flight asked for and to the parts the disruption summary is written from, or stops
table_rows(case)               the rows of the table: one for each group of passengers, in the order the system gives them
save_body(case)                the body of save_disruption_summary: the id, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_flight_disruption returns and saved what save_disruption_summary returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"(?i)\bLEG-\d+\b"
AUTHOR = "Flight Disruption Summary (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("rebooked", "partly rebooked", "not rebooked", "connection holds", "no action needed", "cannot tell")
RULES = ((("cannot tell",), (), "for the duty manager, a rebooking record to check"), (("not rebooked", "partly rebooked"), (), "for the duty manager, passengers still to rebook"))
OTHERWISE = "for the duty manager, every passenger accounted for"
OPEN_MARKS = ("partly rebooked", "not rebooked", "cannot tell")
SETTLE_MARKS = ("cannot tell",)
READ_KEYS = ("flight_number", "origin", "destination", "status", "events")
WORKED_KEYS = ("day_of_the_review", "headline", "detail", "rows", "standing_by_item", "passengers_booked")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
EVERY_ONE = "Every group of passengers is rebooked, keeps its connection or needs no action."
DECIDES = "The duty manager decides on any further rebooking, care or compensation."
SETTLE = "Rebooking records to check"
HEADING = "Draft disruption summary. For the duty manager. Not issued."
COLUMNS = "| # | Passenger group | What the records show | Source | Mark |"
SAVED = "as a draft disruption summary. No passenger was rebooked and the flight is unchanged."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_flight(message):
    """The one flight id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (flight_id: LEG-4101 or flight_id LEG-4101), in the form as JSON ({"flight_id": "LEG-4101"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no flight. Give the flight's id, for example LEG-4101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one flight, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _rows(case):
    return case["added_by_the_system"]["rows"]


def _agrees(case):
    """The passengers of the rows add up to the passengers the read says are booked."""
    faults = []
    counted = sum(r["facts"].get("passengers", 0) for r in _rows(case) if isinstance(r.get("facts"), dict))
    if counted != case["added_by_the_system"]["passengers_booked"]:
        faults.append("the passengers of the rows are %s and the passengers booked %s" % (counted, case["added_by_the_system"]["passengers_booked"]))
    return faults


def checked_read(case, asked=""):
    """The read, held to the flight asked for and to the parts the disruption summary is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one flight with its passengers grouped and measured. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the disruption summary is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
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
    """One row for each group of passengers, in the order the system gives them. The item is the system's, what the records show is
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
    """The fields of save_disruption_summary, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"flight_id": case["id"], "rows": table_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the disruption summary of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved disruption summary of %s, version %s, does not hold the disruption summary that was built. No reply was written. "
                         "Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                 prints the body of the save
    # python step.py "Summarise the disruption of flight LEG-4101."   prints the flight
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_flight(" ".join(sys.argv[1:])))
