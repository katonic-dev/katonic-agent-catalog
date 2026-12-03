"""Medical Device Recall Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's quality system already does the whole of this job but the writing. One read of a recall notice gives the
notice as received (the maker, the model, the range of serial numbers, the days issued and received, and the action the
maker asks) and what the system worked out: a heading sentence, and one row for each device of the notice's maker and model
in the register with a standing (affected; affected, on loan; not affected; cannot tell), a sentence that gives the serial
number against the range and where the device is, a source and the facts. So code writes every row of the check and every
line of its Summary from those fields and sentences, and the workflow has no model step: the action the maker asks is free
text, but the check only quotes it whole.

find_notice(message)            the one recall notice id the message names, such as RCL-7702
checked_read(case, asked)       holds the read to the notice asked for and to itself, or stops
check_rows(case)                the rows of the table: one for each device of the model
save_body(case)                 the body of save_device_recall_check
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_device_recall_check returns and saved what save_device_recall_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

NOTICE = r"(?i)\bRCL-\d+\b(?!-\d)"
SERIAL = r"^([A-Z0-9]+)-(\d+)$"
AUTHOR = "Medical Device Recall Check (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("affected", "affected, on loan", "not affected", "cannot tell")
ACT_ON = "for the medical devices officer, affected devices to act on"
FIND_FIRST = "for the medical devices officer, serial numbers to find first"
NONE_AFFECTED = "for the medical devices officer, nothing held is affected"
READ_KEYS = ("id", "maker", "model", "serial_from", "serial_to", "issued_on", "received_on", "action_asked",
             "added_by_the_organisation")
WORKED_KEYS = ("heading", "action_asked", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
NONE_HELD_LINE = "The register holds no device of the notice's model."
NONE_AFFECTED_LINE = "No device the register holds is in the notice's range, by the system's measure."
DECIDES = {"affected": "The medical devices officer decides what is done with each affected device and tells the ward.",
           "affected, on loan": "The medical devices officer decides how each affected device on loan is got back or checked where it is.",
           "cannot tell": "The medical devices officer has the serial number of each device without one found."}
DECIDES_NONE = "The medical devices officer signs off the notice as checked."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_notice(message):
    """The one recall notice id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (notice_id: RCL-7702 or notice_id RCL-7702), in the form as JSON ({"notice_id": "RCL-7702"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run."""
    found = []
    for nid in re.findall(NOTICE, str(message or "")):
        nid = nid.upper()
        if nid not in found:
            found.append(nid)
    if not found:
        raise SystemExit("The message names no recall notice. Give its id, for example RCL-7702. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one recall notice, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _rows(case):
    return _worked(case)["rows"]


def _serial(text):
    found = re.match(SERIAL, _plain(text).upper()) if text else None
    return (found.group(1), int(found.group(2))) if found else None


def _row_faults(case):
    """Each standing is the one the facts give: the serial number against the notice's range, both ends included, and
    whether the device is on loan."""
    faults = []
    low, high = _serial(case["serial_from"]), _serial(case["serial_to"])
    if not low or not high or low[0] != high[0] or low[1] > high[1]:
        return ["the notice's range %s to %s is not one range of one model" % (case["serial_from"], case["serial_to"])]
    for r in _rows(case):
        f = r["facts"]
        if f.get("serial_from") != case["serial_from"] or f.get("serial_to") != case["serial_to"]:
            faults.append("%s is checked against another range" % r["item"])
            continue
        mine = _serial(f.get("serial_number"))
        if mine is None:
            wanted = "cannot tell"
        elif mine[0] == low[0] and low[1] <= mine[1] <= high[1]:
            wanted = "affected, on loan" if f.get("on_loan") else "affected"
        else:
            wanted = "not affected"
        if r["standing"] != wanted:
            faults.append("%s is %s and its facts give %s" % (r["item"], r["standing"], wanted))
    return faults


def checked_read(case, asked=""):
    """The read of the recall notice, held to the notice asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the recall notice did not come back as one check read. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the recall notice that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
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
        faults.append("the standing of each device is not the standing of its row")
    if not faults:
        faults += _row_faults(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """The proposal of the instructions: the first of the three that holds."""
    marks = [r["standing"] for r in _rows(case)]
    if "affected" in marks or "affected, on loan" in marks:
        return ACT_ON
    if "cannot tell" in marks:
        return FIND_FIRST
    return NONE_AFFECTED


def check_rows(case):
    """One row for each device of the model: the device, the system's sentence whole, its source and its standing."""
    return [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "source": _plain(r["source"]) or "-",
             "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """At most four lines; the Saved line follows once the system has said the draft was saved."""
    rows = _rows(case)
    points = ["%s, %s: %s" % (r["item"], r["standing"], r["sentence"]) for r in rows if r["standing"] != "not affected"]
    marks = [r["standing"] for r in rows]
    decides = " ".join(DECIDES[m] for m in ("affected", "affected, on loan", "cannot tell") if m in marks) or DECIDES_NONE
    lines = [_worked(case)["heading"],
             " ".join(points) if points else NONE_AFFECTED_LINE if rows else NONE_HELD_LINE,
             'The notice asks: "%s"' % _plain(_worked(case)["action_asked"]),
             decides]
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_device_recall_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    rows = check_rows(case) or [{"item": "No device of the model", "what_the_records_show": NONE_HELD_LINE,
                                 "source": "the device register", "mark": "not affected"}]
    return {"notice_id": case["id"], "rows": rows, "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The quality system did not say that the device recall check of %s was saved. No reply was written. "
                         "%s" % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "notice_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("notice_id", case["id"]) != case["id"]:
        raise SystemExit("The saved device recall check of %s, version %s, does not hold the check that was built. No reply "
                         "was written. Read the checks saved on the notice before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the device recall check is saved as a draft. No device was taken out of use and no one was "
        "told." % draft["version"],
        "", "Draft device recall check. For the medical devices officer. Not issued.", "",
        "| # | Device | What the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py check.json                               prints the body of the save
    # python step.py "Check the device recall notice RCL-7702."  prints the id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_notice(" ".join(sys.argv[1:])))
