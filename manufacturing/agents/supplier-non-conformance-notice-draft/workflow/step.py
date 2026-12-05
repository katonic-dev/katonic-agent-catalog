"""Supplier Non-Conformance Notice Draft, the code steps of the workflow. Plain Python, standard library only.

The company's QMS already does the whole of this job but the writing. One read of a non-conformance report caused
by supplier material gives the report as held and what the QMS worked out for the company date: the supplier (SN-1), the
supplier lot and goods receipt with the quantity affected and each measurement outside its specification (SN-2), each cost
recorded with the total (SN-3) and the request with its days (SN-4), each with the rule, a standing in the words of the
marks, a sentence and a source with its facts, the headline that opens the notice, who decides, and the proposal the
rules give. Every row turns on recorded facts. So code writes every row, and the workflow has no model step.

find_report(message)            the one non-conformance report caused by supplier material the message names, such as NCR-7821
checked_read(case, asked)       holds the read to the non-conformance report caused by supplier material asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each row the system gives, in its order
save_body(case)                 the body of save_supplier_notice: the id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_supplier_notice returns and saved what save_supplier_notice returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

IDS = r"(?i)\bNCR-\d+\b(?!-\d)"
AUTHOR = "Supplier Non-Conformance Notice Draft (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "ncr_id"
MARKS = ("listed", "missing", "cannot tell")
EXCEPTIONS = ("missing", "cannot tell")
PROPOSALS = ("for the supplier quality engineer, evidence missing before the notice", "for the supplier quality engineer, cannot tell: records missing", "for the supplier quality engineer, notice ready to send")
PROPOSAL_MARKS = (("missing",), ("cannot tell",), ())
RULES = ("SN-1", "SN-2", "SN-3", "SN-4", "SN-5")
HEADING = "Draft supplier non-conformance notice. For the supplier quality engineer. Nothing sent."
SAVED = "of the supplier non-conformance notice is saved as a draft. Nothing is sent to the supplier and no one is charged."
NOTHING_OPEN = "No row is missing or cannot tell, by the system's measure."
READ_KEYS = ("id", "item_id", "specification_id", "supplier_id", "quantity_affected", "lot_quantity", "raised_on", "work_centre_id", "added_by_the_company")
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


def find_report(message):
    """The one non-conformance report caused by supplier material id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (ncr_id: NCR-7821 or ncr_id NCR-7821), in the form as JSON ({"ncr_id": "NCR-7821"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(IDS, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no non-conformance report caused by supplier material. Give its id, for example NCR-7821. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one non-conformance report caused by supplier material, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _rows(case):
    return _worked(case)["check_rows"]


def _row_faults(case):
    """Each standing held to the facts beside it: the supplier listed only when held; the lot listed only with both
    the supplier lot and the goods receipt; the measurements listed only with one outside its specification, and not
    told when the specification is not held; the cost listed only when one is recorded; the request always listed."""
    faults = []
    for r in _rows(case):
        f, point, standing = r["facts"], r["item"], r["standing"]
        if point == "supplier":
            want = "listed" if f.get("held") else "cannot tell"
        elif point == "lot":
            want = "listed" if f.get("supplier_lot") and f.get("receipt_id") else "missing"
        elif point == "measurements":
            want = "cannot tell" if f.get("spec_held") is False else "listed" if f.get("outside") else "missing"
        elif point == "cost":
            want = "listed" if (f.get("count") or 0) > 0 else "missing"
        elif point == "request":
            want = "listed" if f.get("contain_by") and f.get("answer_by") else "missing"
        else:
            faults.append("the row %s is not one a supplier notice gives" % point)
            continue
        if standing != want:
            faults.append("the %s is %s and its facts give %s" % (point, standing, want))
    return faults


def _proposal(case):
    """The first of the proposals of the instructions that holds: the first whose marks a row has, else the last."""
    marks = [r["standing"] for r in _rows(case)]
    for proposal, wanted in zip(PROPOSALS, PROPOSAL_MARKS):
        if not wanted or set(wanted) & set(marks):
            return proposal
    return PROPOSALS[-1]


def checked_read(case, asked=""):
    """The read of the non-conformance report caused by supplier material with its check worked out, held to the non-conformance report caused by supplier material asked for and to the parts the check is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read of the non-conformance report caused by supplier material did not come back as one non-conformance report caused by supplier material with its check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the non-conformance report caused by supplier material that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["check_rows"]:
        raise SystemExit("The QMS gives no row for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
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
    """The fields of save_supplier_notice, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {ID_FIELD: case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The QMS did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", ID_FIELD)}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get(ID_FIELD, case["id"]) != case["id"]:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the supplier notices saved on it before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "",
        "| # | Point | What the records show | Rule | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["point"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json            prints the body of the save
    # python step.py "Draft the supplier notice for non-conformance report NCR-7821."   prints the id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_report(" ".join(sys.argv[1:])))
