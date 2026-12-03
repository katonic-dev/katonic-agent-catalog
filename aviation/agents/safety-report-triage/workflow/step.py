"""Safety Report Triage, the code steps of the workflow. Plain Python, standard library only.

One safety report, triaged against the criteria SRT-1 to SRT-3 of the airline's safety management manual for the safety
manager. The engineering system's read gives three rows, one for each criterion, each with a standing and a sentence
worked out of the report's fixed fields; the narrative is given as received and no criterion reads it. The code checks
the read and writes the triage out of those fields alone: no model reads or writes anything.

find_report(message)           the one safety report the message names, such as ASR-8101
checked_read(case, asked)      holds the read to the safety report asked for and to the parts the safety report triage is written from, or stops
table_rows(case)               the rows of the table: one for each triage criterion, in the order the system gives them
save_body(case)                the body of save_safety_report_triage: the id, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_safety_report_triage returns and saved what save_safety_report_triage returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"(?i)\bASR-\d+\b"
AUTHOR = "Safety Report Triage (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("applies", "does not apply", "cannot tell")
RULES = ((("applies",), ("SRT-1",), "for the safety manager, an accident to notify"), (("applies",), ("SRT-2",), "for the safety manager, a serious incident to notify"), (("cannot tell",), (), "for the safety manager, a safety report to complete"), (("applies",), ("SRT-3",), "for the safety manager, a mandatory report to file"))
OTHERWISE = "for the safety manager, a voluntary report to review"
OPEN_MARKS = ("applies", "cannot tell")
SETTLE_MARKS = ("cannot tell",)
READ_KEYS = ("event_category", "narrative")
WORKED_KEYS = ("day_of_the_review", "headline", "detail", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
EVERY_ONE = "No criterion applies: a voluntary report."
DECIDES = "The safety manager decides the classification, any report to the authority and any investigation."
SETTLE = "Safety records to complete"
HEADING = "Draft safety report triage. For the safety manager. Not a report to the authority."
COLUMNS = "| # | Criterion | What the records show | Source | Mark |"
SAVED = "as a draft safety report triage. Nothing was filed with the authority and no investigation was opened."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_report(message):
    """The one safety report id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (report_id: ASR-8101 or report_id ASR-8101), in the form as JSON ({"report_id": "ASR-8101"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no safety report. Give the safety report's id, for example ASR-8101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one safety report, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _rows(case):
    return case["added_by_the_system"]["rows"]


def _agrees(case):
    """The row of SRT-3 gives the days left exactly when it is marked applies."""
    faults = []
    for r in _rows(case):
        if not r["item"].startswith("SRT-3"):
            continue
        dated = isinstance(r.get("facts"), dict) and "days_left" in r["facts"]
        if (r["standing"] == "applies") != dated:
            faults.append("the row of SRT-3 does not agree with the days left it gives")
    return faults


def checked_read(case, asked=""):
    """The read, held to the safety report asked for and to the parts the safety report triage is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one safety report with the triage criteria measured. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the safety report triage is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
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
    """One row for each triage criterion, in the order the system gives them. The item is the system's, what the records show is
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
    """The fields of save_safety_report_triage, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"report_id": case["id"], "rows": table_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the safety report triage of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved safety report triage of %s, version %s, does not hold the safety report triage that was built. No reply was written. "
                         "Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                 prints the body of the save
    # python step.py "Triage safety report ASR-8101."   prints the safety report
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_report(" ".join(sys.argv[1:])))
