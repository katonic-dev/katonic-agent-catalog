"""Medication Reconciliation Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system already does the whole of this job but the writing. One read of a medicines
reconciliation gives the reconciliation as received (the patient, the ward, the source of the admission list, the
admission list, the chart and the changes a prescriber recorded) and what the system worked out: a heading sentence and
one row for each medicine with a standing (same, explained, difference, cannot tell), a sentence that gives the admission
list and the chart, a source and the facts. So code writes every row of the check and every line of its Summary from
those fields and sentences, and the workflow has no model step: a prescriber's reason is free text, but it reaches the
check only inside the system's sentence, quoted whole.

find_reconciliation(message)    the one reconciliation id the message names, such as MRC-5101
checked_read(case, asked)       holds the read to the reconciliation asked for and to itself, or stops
check_rows(case)                the rows of the table: one for each medicine
save_body(case)                 the body of save_medicines_reconciliation_check
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_medicines_reconciliation_check returns and saved what save_medicines_reconciliation_check returns. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

RECONCILIATION = r"(?i)\bMRC-\d+\b(?!-\d)"
AUTHOR = "Medication Reconciliation Check (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("same", "explained", "difference", "cannot tell")
DIFFERENCES = "for the pharmacist, differences to resolve"
CANNOT_SETTLE = "for the pharmacist, a medicine the records cannot settle"
NO_DIFFERENCE = "for the pharmacist, no difference to resolve"
READ_KEYS = ("id", "patient_id", "ward_id", "list_source", "admission_list", "chart", "chart_changes",
             "added_by_the_organisation")
WORKED_KEYS = ("heading", "patient", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
NO_DIFFERENCE_LINE = "Every medicine is the same or explained, by the system's measure."
DECIDES_DIFFERENCE = "The pharmacist resolves each difference with the prescriber."
DECIDES_CANNOT = "The pharmacist confirms each medicine the records cannot settle."
DECIDES_NONE = "The pharmacist signs off the reconciliation."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_reconciliation(message):
    """The one reconciliation id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (reconciliation_id: MRC-5101 or reconciliation_id MRC-5101), in the form as JSON ({"reconciliation_id": "MRC-5101"}),
    or with the field again after it. An id given twice counts once. No id, or two different ones, stop the run."""
    found = []
    for rid in re.findall(RECONCILIATION, str(message or "")):
        rid = rid.upper()
        if rid not in found:
            found.append(rid)
    if not found:
        raise SystemExit("The message names no medicines reconciliation. Give its id, for example MRC-5101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one medicines reconciliation, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _rows(case):
    return _worked(case)["rows"]


def _wanted(listed, charted, change):
    """The standing the rules give a medicine, from the admission list, the chart and a prescriber's change."""
    if listed and (not listed.get("dose") or not listed.get("how_often")):
        return "cannot tell"
    if listed and charted and (listed["dose"], listed["how_often"]) == (charted["dose"], charted["how_often"]):
        return "same"
    return "explained" if change else "difference"


def _medicine_faults(case):
    """Each row is one medicine of the reconciliation, each once, and each standing is the one its records give."""
    faults = []
    listed = [m["name"] for m in case["admission_list"]]
    names = listed + [m["name"] for m in case["chart"] if m["name"] not in listed]
    if [r["item"] for r in _rows(case)] != names:
        return ["the rows are %s and the reconciliation holds %s" % (", ".join(r["item"] for r in _rows(case)), ", ".join(names))]
    on_list = {m["name"]: m for m in case["admission_list"]}
    on_chart = {m["name"]: m for m in case["chart"]}
    changes = {c["name"]: c for c in case["chart_changes"]}
    for r in _rows(case):
        wanted = _wanted(on_list.get(r["item"]), on_chart.get(r["item"]), changes.get(r["item"]))
        if r["standing"] != wanted:
            faults.append("%s is %s and its records give %s" % (r["item"], r["standing"], wanted))
        change = changes.get(r["item"])
        if r["standing"] == "explained" and change and change["reason"] not in r["sentence"]:
            faults.append("%s is explained and its sentence does not give the prescriber's reason whole" % r["item"])
    return faults


def checked_read(case, asked=""):
    """The read of the reconciliation, held to the one asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the medicines reconciliation did not come back as one check read. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the reconciliation that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["rows"]:
        raise SystemExit("The inpatient system gives no medicine for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
    faults = []
    for row in worked["rows"]:
        lacks = [k for k in ROW_KEYS if k not in row] if isinstance(row, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("a row lacks %s" % ", ".join(lacks))
        elif row["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (row["item"], row["standing"], ", ".join(MARKS)))
        elif not _plain(row["item"]) or not _plain(row["sentence"]) or not _plain(row["source"]):
            faults.append("a row has no item, sentence or source")
    if not faults and worked["standing_by_item"] != {r["item"]: r["standing"] for r in worked["rows"]}:
        faults.append("the standing of each medicine is not the standing of its row")
    if not faults:
        faults += _medicine_faults(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """The proposal of the instructions: the first of the three that holds."""
    marks = [r["standing"] for r in _rows(case)]
    if "difference" in marks:
        return DIFFERENCES
    if "cannot tell" in marks:
        return CANNOT_SETTLE
    return NO_DIFFERENCE


def check_rows(case):
    """One row for each medicine: its name, the system's sentence whole, its source and its standing."""
    return [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "source": _plain(r["source"]) or "-",
             "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """At most three lines; the Saved line follows once the system has said the draft was saved."""
    points = ["%s, %s: %s" % (r["item"], r["standing"], r["sentence"]) for r in _rows(case)
              if r["standing"] in ("difference", "cannot tell")]
    proposal = _proposal(case)
    decides = DECIDES_DIFFERENCE if proposal == DIFFERENCES else DECIDES_CANNOT if proposal == CANNOT_SETTLE else DECIDES_NONE
    if proposal == DIFFERENCES and any(r["standing"] == "cannot tell" for r in _rows(case)):
        decides += " " + DECIDES_CANNOT
    lines = [_worked(case)["heading"], " ".join(points) if points else NO_DIFFERENCE_LINE, decides]
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_medicines_reconciliation_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"reconciliation_id": case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The inpatient system did not say that the reconciliation check of %s was saved. No reply was "
                         "written. %s" % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "reconciliation_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("reconciliation_id", case["id"]) != case["id"]:
        raise SystemExit("The saved reconciliation check of %s, version %s, does not hold the check that was built. No reply "
                         "was written. Read the checks saved on the reconciliation before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the reconciliation check is saved as a draft. The chart is unchanged." % draft["version"],
        "", "Draft medication reconciliation check. For the pharmacist. Not issued.", "",
        "| # | Medicine | What the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py check.json                                       prints the body of the save
    # python step.py "Check the medicines reconciliation MRC-5101."   prints the reconciliation id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_reconciliation(" ".join(sys.argv[1:])))
