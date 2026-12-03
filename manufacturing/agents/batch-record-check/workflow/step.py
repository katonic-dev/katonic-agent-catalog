"""Batch Record Check, the code steps of the workflow. Plain Python, standard library only.

The company's MES already does the whole of this job but the writing. One read of a batch record's check gives
the record as held and what the MES worked out: each step of the master recipe against its signatures (BR-1), each raw
material lot used against its release on the day of the batch (BR-2), and each test against its limits (BR-3), each with
the rule, a standing in the words of the marks, a sentence and a source with its facts, the headline, who decides, and
the proposal the rules give. So code writes every row of the check, and the workflow has no model step.

find_batch_record(message)      the one batch record the message names, such as BR-4101
checked_read(case, asked)       holds the read to the batch record asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each row the system gives, in its order
save_body(case)                 the body of save_batch_record_check: the id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_batch_record_check returns and saved what save_batch_record_check returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

IDS = r"(?i)\bBR-\d+\b(?!-\d)"
AUTHOR = "Batch Record Check (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "batch_record_id"
MARKS = ("signed", "unsigned", "released", "not released", "within", "outside", "cannot tell")
EXCEPTIONS = ("unsigned", "not released", "outside", "cannot tell")
PROPOSALS = ("for the quality assurance reviewer, a test outside its limits", "for the quality assurance reviewer, record incomplete", "for the quality assurance reviewer, cannot tell: test results missing", "for the quality assurance reviewer, record complete, ready for review")
RULES = ("BR-1", "BR-2", "BR-3", "BR-4")
HEADING = "Draft batch record check. For the quality assurance reviewer. Not a release."
SAVED = "of the batch record check is saved as a draft. The batch was not released, no step was signed and no result was changed."
NOTHING_OPEN = "No row is unsigned, not released, outside or cannot tell, by the system's measure."
READ_KEYS = ("id", "item_id", "recipe_id", "batch_lot", "made_on", "steps", "lots_used", "results", "added_by_the_company")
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


def find_batch_record(message):
    """The one batch record id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (batch_record_id: BR-4101 or batch_record_id BR-4101), in the form as JSON ({"batch_record_id": "BR-4101"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(IDS, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no batch record. Give its id, for example BR-4101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one batch record, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _rows(case):
    return _worked(case)["check_rows"]


def _row_faults(case):
    """Each standing held to the facts beside it: a step to its signatures, a lot to its release, a test to its limits.
    The steps come first, then the lots, then the tests."""
    faults = []
    kinds = []
    for r in _rows(case):
        f, point, standing = r["facts"], r["item"], r["standing"]
        if point.startswith("step "):
            kinds.append(0)
            second = f.get("checked_by") and f.get("checked_by") != f.get("done_by")
            want = "signed" if f.get("done_by") and (not f.get("critical") or second) else "unsigned"
        elif point.startswith("lot "):
            kinds.append(1)
            want = "released" if f.get("released") else "not released"
        elif point.startswith("test "):
            kinds.append(2)
            if f.get("value") is None:
                want = "cannot tell"
            else:
                want = "within" if f["low"] <= f["value"] <= f["high"] else "outside"
        else:
            faults.append("the row %s is not one a batch record check gives" % point)
            continue
        if standing != want:
            faults.append("the %s is %s and its facts give %s" % (point, standing, want))
    if kinds != sorted(kinds):
        faults.append("the rows are not the steps, then the lots, then the tests")
    return faults


def _proposal(case):
    """The first of the four proposals of the instructions that holds."""
    marks = [r["standing"] for r in _rows(case)]
    if "outside" in marks:
        return PROPOSALS[0]
    if "unsigned" in marks or "not released" in marks:
        return PROPOSALS[1]
    if "cannot tell" in marks:
        return PROPOSALS[2]
    return PROPOSALS[3]


def checked_read(case, asked=""):
    """The read of the batch record with its check worked out, held to the batch record asked for and to the parts the check is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read of the batch record did not come back as one batch record with its check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the batch record that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["check_rows"]:
        raise SystemExit("The MES gives no row for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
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
    """The fields of save_batch_record_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {ID_FIELD: case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The MES did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", ID_FIELD)}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get(ID_FIELD, case["id"]) != case["id"]:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on it before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "",
        "| # | Point | What the records show | Rule | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["point"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json            prints the body of the save
    # python step.py "Check batch record BR-4101."   prints the id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_batch_record(" ".join(sys.argv[1:])))
