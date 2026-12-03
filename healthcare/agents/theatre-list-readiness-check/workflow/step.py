"""Theatre List Readiness Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system already does the whole of this job but the writing. One read of a theatre list's
readiness gives the list as received and what the system worked out: a heading sentence, and one row for each case in the
order of the list with the case in words, a standing (ready, not ready, cannot tell), a sentence that gives each of the
rules TR-1 to TR-3 with its standing and its record, a source, and the facts with each rule's measure. So code writes
every row of the check and every line of its Summary from those fields and sentences, and the workflow has no model
step: the theatre store's note is free text, but it reaches the check only inside the system's sentence, already
measured.

find_list(message)              the one theatre list id the message names, such as THL-4101
checked_read(case, asked)       holds the read to the list asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each case of the list, in order
save_body(case)                 the body of save_theatre_readiness_check: the list id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_theatre_list_readiness returns and saved what save_theatre_readiness_check returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

THEATRE_LIST = r"(?i)\bTHL-\d+\b(?!-\d)"
AUTHOR = "Theatre List Readiness Check (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("ready", "not ready", "cannot tell")
RULE_STANDINGS = ("met", "not met", "cannot tell")
RULES = ("TR-1", "TR-2", "TR-3")
PRE_ASSESSMENT_DAYS = 84
NOT_READY = "for the theatre manager, a case not ready"
CANNOT_SETTLE = "for the theatre manager, a case the records cannot settle"
ALL_READY = "for the theatre manager, every case ready"
READ_KEYS = ("id", "list_date", "theatre", "session", "lead_surgeon_id", "cases", "added_by_the_organisation")
WORKED_KEYS = ("heading", "lead_surgeon", "list_date_written_out", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
ALL_READY_LINE = "Every case is ready, by the system's measure."
DECIDES_NOT_READY = "The theatre manager decides whether a case that is not ready stays on the list."
DECIDES_CANNOT = "The theatre manager decides how a case the records cannot settle is dealt with."
DECIDES_LIST = "The theatre manager decides the list."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_list(message):
    """The one theatre list id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (list_id: THL-4101 or list_id THL-4101), in the form as JSON ({"list_id": "THL-4101"}), or with the field again after
    it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for list_id in re.findall(THEATRE_LIST, str(message or "")):
        list_id = list_id.upper()
        if list_id not in found:
            found.append(list_id)
    if not found:
        raise SystemExit("The message names no theatre list. Give the list's id, for example THL-4101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one theatre list, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _rows(case):
    return _worked(case)["rows"]


def _case_faults(case):
    """Each standing held to the record beside it."""
    faults = []
    if len(_rows(case)) != len(case["cases"]):
        return ["the read gives %d rows and the list holds %d cases" % (len(_rows(case)), len(case["cases"]))]
    for row, held in zip(_rows(case), case["cases"]):
        facts = row["facts"] or {}
        if facts.get("order") != held.get("order") or facts.get("patient_id") != held.get("patient_id"):
            faults.append("the row %s is not case %s of the list" % (row["item"], held.get("order")))
            continue
        measures = facts.get("rule_measures") or []
        if tuple(m.get("rule") for m in measures) != RULES or any(m.get("standing") not in RULE_STANDINGS for m in measures):
            faults.append("the row %s does not measure %s each with a standing" % (row["item"], ", ".join(RULES)))
            continue
        standings = [m["standing"] for m in measures]
        wanted = "not ready" if "not met" in standings else "cannot tell" if "cannot tell" in standings else "ready"
        if row["standing"] != wanted:
            faults.append("%s is %s and its rules give %s" % (row["item"], row["standing"], wanted))
        if any(not _plain(m.get("sentence")) or m["sentence"] not in row["sentence"] for m in measures):
            faults.append("the sentence of %s does not hold each rule's sentence" % row["item"])
        consent, pre, equipment = measures
        signed = (held.get("consent") or {}).get("status") == "signed"
        if (consent["standing"] == "met") is not signed:
            faults.append("TR-1 of %s is %s and the consent form is %s" % (
                row["item"], consent["standing"], (held.get("consent") or {}).get("status") or "not held"))
        days = (pre.get("facts") or {}).get("days_before")
        fit = (held.get("pre_assessment") or {}).get("outcome") == "fit for the procedure"
        if (pre["standing"] == "met") is not (fit and days is not None and days <= PRE_ASSESSMENT_DAYS):
            faults.append("TR-2 of %s is %s with a pre-assessment %s days before the day of the list" % (
                row["item"], pre["standing"], days))
        if (equipment["standing"] == "cannot tell") is not (not held.get("equipment_stated")):
            faults.append("TR-3 of %s is %s and the case %s what equipment it needs" % (
                row["item"], equipment["standing"], "says" if held.get("equipment_stated") else "does not say"))
    return faults


def checked_read(case, asked=""):
    """The read of the theatre list's readiness, held to the list asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the theatre list did not come back as one readiness read. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the theatre list that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["rows"]:
        raise SystemExit("The inpatient system gives no case for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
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
        faults.append("the standing of each case is not the standing of its row")
    if not faults:
        faults += _case_faults(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """The proposal of the instructions: the first of the three that holds."""
    marks = [r["standing"] for r in _rows(case)]
    if "not ready" in marks:
        return NOT_READY
    if "cannot tell" in marks:
        return CANNOT_SETTLE
    return ALL_READY


def check_rows(case):
    """One row for each case of the list, in order: the case in words, the system's sentence whole, its source and its
    standing."""
    return [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "source": _plain(r["source"]) or "-",
             "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """At most three lines; the Saved line follows once the system has said the draft was saved."""
    points = []
    for r in _rows(case):
        if r["standing"] != "ready":
            held = [m for m in r["facts"]["rule_measures"] if m["standing"] != "met"]
            points.append("%s, %s: %s" % (r["item"], r["standing"], " ".join(
                "%s %s, %s: %s" % (m["rule"], m["title"], m["standing"], m["sentence"]) for m in held)))
    proposal = _proposal(case)
    decides = DECIDES_NOT_READY if proposal == NOT_READY else DECIDES_CANNOT if proposal == CANNOT_SETTLE else DECIDES_LIST
    lines = [_worked(case)["heading"], " ".join(points) if points else ALL_READY_LINE, decides]
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_theatre_readiness_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"list_id": case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The inpatient system did not say that the readiness check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "list_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("list_id", case["id"]) != case["id"]:
        raise SystemExit("The saved readiness check of %s, version %s, does not hold the check that was built. No reply was "
                         "written. Read the checks saved on the list before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the readiness check is saved as a draft. The theatre list is unchanged." % draft["version"],
        "", "Draft theatre list readiness check. For the theatre manager. Not issued.", "",
        "| # | Case | What the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py readiness.json                              prints the body of the save
    # python step.py "Check the readiness of theatre list THL-4101."   prints the list id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_list(" ".join(sys.argv[1:])))
