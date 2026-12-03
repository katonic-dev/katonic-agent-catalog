"""Scrap and Rework Analysis, the code steps of the workflow. Plain Python, standard library only.

The company's MES already does the whole of this job but the writing. One read of a month's scrap analysis gives
the month as held and what the MES worked out: one row for each work centre with a scrap or rework entry, with the units
scrapped and reworked, the units produced and the scrap rate against the work centre's target (SR-2), or cannot tell
where no production count is recorded (SR-3), each with the rule, a standing in the words of the marks, a sentence and a
source with its facts, the headline, who decides, and the proposal the rules give. The operators' words are quoted and
judged nowhere. So code writes every row of the analysis, and the workflow has no model step.

find_month(message)             the one month the message names, such as 2026-11
checked_read(case, asked)       holds the read to the month asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each row the system gives, in its order
save_body(case)                 the body of save_scrap_analysis: the id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_scrap_analysis returns and saved what save_scrap_analysis returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH = r"\b(20\d{2})-(0[1-9]|1[0-2])\b(?!-\d)"
AUTHOR = "Scrap and Rework Analysis (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "month"
MARKS = ("above target", "within target", "cannot tell")
EXCEPTIONS = ("above target", "cannot tell")
PROPOSALS = ("for the quality manager, cannot tell: production counts missing", "for the quality manager, scrap above target to look at", "for the quality manager, every work centre within target")
RULES = ("SR-1", "SR-2", "SR-3", "SR-4")
HEADING = "Draft scrap and rework analysis. For the quality manager. Not acted on."
SAVED = "of the scrap and rework analysis is saved as a draft. No scrap entry and no production count was changed."
NOTHING_OPEN = "No row is above target or cannot tell, by the system's measure."
READ_KEYS = ("id", "starts_on", "ends_on", "added_by_the_company")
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


def find_month(message):
    """The one month the message names, written YYYY-MM, wherever it stands: alone, in a sentence, after the form's field
    id (month: 2026-11 or month 2026-11), in the form as JSON ({"month": "2026-11"}), or with the
    field again after it. A whole date such as 2026-11-30 is not a month and is passed over. A month given twice counts
    once. No month, or two different ones, stop the run before any read."""
    found = []
    for year, number in re.findall(MONTH, str(message or "")):
        month = "%s-%s" % (year, number)
        if month not in found:
            found.append(month)
    if not found:
        raise SystemExit("The message names no month. Give it as year and month, for example 2026-11. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one month, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_company"]


def _rows(case):
    return _worked(case)["check_rows"]


def _row_faults(case):
    """Each standing held to the facts beside it: a work centre with no production count to cannot tell, and one with a
    count to its units scrapped against its target, in units for each thousand produced."""
    faults = []
    for r in _rows(case):
        f, point, standing = r["facts"], r["item"], r["standing"]
        if f.get("produced") is None:
            want = "cannot tell"
        elif f["scrapped"] * 1000 > f["target_per_thousand"] * f["produced"]:
            want = "above target"
        else:
            want = "within target"
        if standing != want:
            faults.append("the %s is %s and its facts give %s" % (point, standing, want))
    return faults


def _proposal(case):
    """The first of the three proposals of the instructions that holds."""
    marks = [r["standing"] for r in _rows(case)]
    if "cannot tell" in marks:
        return PROPOSALS[0]
    if "above target" in marks:
        return PROPOSALS[1]
    return PROPOSALS[2]


def checked_read(case, asked=""):
    """The read of the month with its check worked out, held to the month asked for and to the parts the check is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read of the month did not come back as one month with its check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the month that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The fields of save_scrap_analysis, each given to the Tool step as its own argument."""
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
    # python step.py "Analyse the scrap and rework of 2026-11."   prints the id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
