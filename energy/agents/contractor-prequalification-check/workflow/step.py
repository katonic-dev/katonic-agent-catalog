"""Contractor Prequalification Check, the code steps of the workflow. Plain Python, standard library only.

The company's HSE system already does the whole of this job but the writing. One read of a submission's check
gives the submission as held and what the system worked out: one measure for each certificate, the safety record and the
declaration, each with the requirement PQ-1 to PQ-6 it turns on, a standing in the words of the marks, a sentence with
every date and figure, a source and the facts, a headline sentence and the proposal the rules give. So code writes every
row and every line of the Summary from those fields and sentences, and the workflow has no model step.

find_submission(message) the one prequalification submission the message names, such as PQ-6101
checked_read(case, asked)       holds the read to the prequalification submission asked for and to the parts the draft is written from, or stops
review_rows(case)               the rows of the table: one for each measure, in the system's order
save_body(case)                 the body of save_prequalification_check: the submission's id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_prequalification_check_case returns and saved what save_prequalification_check returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"(?i)\bPQ-\d{3,5}\b"
NAMED = "prequalification submission"
EXAMPLE = "PQ-6101"
AUTHOR = "Contractor Prequalification Check (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "submission_id"
MARKS = ('met', 'expired', 'missing', 'failed', 'does not apply', 'rules silent')
ALLOWED = {'PQ-1': ('met', 'expired', 'missing'), 'PQ-2': ('met', 'expired', 'missing'), 'PQ-6': ('rules silent',), 'PQ-3': ('met', 'failed', 'does not apply'), 'PQ-4': ('met', 'expired', 'missing'), 'PQ-5': ('met', 'missing')}
REQUIRED = ('PQ-1', 'PQ-2', 'PQ-5')
PROPOSALS = (('for the contractor HSE adviser, the requirements are silent', ('rules silent',)), ('for the contractor HSE adviser, items expired, missing or failed', ('expired', 'missing', 'failed')))
DEFAULT = 'for the contractor HSE adviser, ready for review'
OPEN_MARKS = ('expired', 'missing', 'failed', 'rules silent')
SETTLE = {'rules silent': 'where the requirements do not cover the service category'}
ALL_CLEAR = "Every requirement is met on the day of the review, by the system's measure."
DECIDES = 'The contractor HSE adviser decides whether the contractor is prequalified.'
HEADING = 'Draft prequalification check. For the contractor HSE adviser. Not prequalified.'
SAVED = 'Saved: version %s of the prequalification check is saved as a draft. The submission is unchanged and the contractor is neither prequalified nor refused.'
READ_KEYS = ("id", "added_by_the_company")
WORKED_KEYS = ("headline", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence", "source")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_submission(message):
    """The one id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (submission_id: PQ-6101 or submission_id PQ-6101), in the form as JSON ({"submission_id": "PQ-6101"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no %s. Give its id, for example %s. %s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one %s, and it names %s. %s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_company"]["rule_measures"]


def checked_read(case, asked=""):
    """The read of the prequalification submission, held to the prequalification submission asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one prequalification submission with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the prequalification submission that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_company"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the draft is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    if not _measures(case):
        faults.append("it gives no measure")
    for m in _measures(case):
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["rule"] not in ALLOWED:
            faults.append('a measure has the rule "%s", which is not one of %s' % (m["rule"], ", ".join(ALLOWED)))
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["rule"], m["standing"], ", ".join(MARKS)))
        elif m["standing"] not in ALLOWED[m["rule"]]:
            faults.append('%s has the standing "%s", which that rule does not give' % (m["rule"], m["standing"]))
        elif not _plain(m["sentence"]) or not _plain(m["item"]):
            faults.append("%s has no sentence or no item" % m["rule"])
    if not faults:
        given = [m["rule"] for m in _measures(case)]
        absent = [r for r in REQUIRED if r not in given]
        if absent:
            faults.append("the measures give no row for %s" % ", ".join(absent))
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """The first proposal of the instructions whose marks a row has; otherwise the last one."""
    standings = {m["standing"] for m in _measures(case)}
    for proposal, marks in PROPOSALS:
        if standings & set(marks):
            return proposal
    return DEFAULT


def review_rows(case):
    """One row for each measure the system gives, in its order. The Check cell is the system's item, What the records show
    the system's sentence whole, and the mark the system's standing."""
    return [{"check": _plain(m["item"]), "what_the_records_show": _plain(m["sentence"]), "rule": m["rule"],
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most three lines; the Saved line follows once the system has said the draft was saved."""
    lines = [case["added_by_the_company"]["headline"]]
    said = ["%s %s: %s" % (m["rule"], m["standing"], _plain(m["sentence"])) for m in _measures(case) if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else ALL_CLEAR)
    settle = ["%s, %s" % (m["rule"], SETTLE[m["standing"]]) for m in _measures(case) if m["standing"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_prequalification_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {ID_FIELD: case["id"], "rows": review_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The hse system did not say that the prequalification check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved prequalification check of %s, version %s, does not hold the prequalification check that was built. No reply was written. "
                         "Read the drafts saved on the prequalification submission before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "",
                                               "| # | Check | What the records show | Rule | Source | Mark |",
                                               "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                prints the body of the save
    # py step.py "Check prequalification submission PQ-6101."      prints what step 2 finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_submission(" ".join(sys.argv[1:])))
