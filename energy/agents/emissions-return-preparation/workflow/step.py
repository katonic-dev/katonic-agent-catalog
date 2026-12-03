"""Emissions Return Preparation, the code steps of the workflow. Plain Python, standard library only.

The company's hydrocarbons system already does the whole of this job but the writing. One read of a month's draft
return gives the records as held and what the system worked out: one measure for each stream and one for the flaring
consent, each with the rule ER-1 to ER-5 it turns on, a standing in the words of the marks, a sentence with every figure
and its source, the facts, a headline sentence and the proposal the rules give. So code writes every row and every line
of the Summary from those fields and sentences, and the workflow has no model step.

find_period(message)   the one period the message names, such as 2026-10
checked_read(case, asked)       holds the read to the month of emissions records asked for and to the parts the draft is written from, or stops
review_rows(case)               the rows of the table: one for each measure, in the system's order
save_body(case)                 the body of save_emissions_return: the month, as YYYY-MM, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_emissions_return_case returns and saved what save_emissions_return returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

NAMED = "period"
EXAMPLE = "2026-10"
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
NUMERIC = r"\b(20\d\d)-(\d{1,2})\b(?!-\d)"
SLASHED = r"\b(\d{1,2})/(20\d\d)\b"
WRITTEN = r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(20\d\d)\b"
AUTHOR = "Emissions Return Preparation (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "period"
MARKS = ('complete', 'gap', 'within limit', 'over limit', 'rules silent')
ALLOWED = {'ER-1': ('complete', 'gap'), 'ER-2': ('complete', 'gap'), 'ER-3': ('complete',), 'ER-4': ('within limit', 'over limit'), 'ER-5': ('rules silent',)}
REQUIRED = ('ER-1', 'ER-2', 'ER-3', 'ER-4')
PROPOSALS = (('for the environmental adviser, the return rules are silent', ('rules silent',)), ('for the environmental adviser, records missing before the return', ('gap',)), ('for the environmental adviser, a flaring limit exceeded to report', ('over limit',)))
DEFAULT = 'for the environmental adviser, return ready to review'
OPEN_MARKS = ('gap', 'over limit', 'rules silent')
SETTLE = {'rules silent': 'where the rules give a stream no factor'}
ALL_CLEAR = "Every record of the month is complete and flaring is within the consent, by the system's measure."
DECIDES = 'The environmental adviser decides whether the return is filed.'
HEADING = 'Draft emissions return. For the environmental adviser. Not filed.'
SAVED = 'Saved: version %s of the return is saved as a draft. The records are unchanged and nothing was filed.'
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


def find_period(message):
    """The one month the message names, as YYYY-MM, wherever it stands and however it is written: 2026-10, October 2026,
    Oct 2026, 10/2026, after the form's field id (period: 2026-10 or period 2026-10), in the form as JSON
    ({"period": "2026-10"}), or with the field again after it. A month given twice counts once. No month, or two
    different ones, stop the run before any read."""
    text, found = str(message or ""), []
    months = [(int(y), int(m)) for y, m in re.findall(NUMERIC, text)]
    months += [(int(y), int(m)) for m, y in re.findall(SLASHED, text)]
    months += [(int(y), MONTHS.index(name.lower()) + 1) for name, y in re.findall(WRITTEN, text)]
    for year, month in months:
        if 1 <= month <= 12 and "%d-%02d" % (year, month) not in found:
            found.append("%d-%02d" % (year, month))
    if not found:
        raise SystemExit("The message names no period. Give the month, for example %s. %s" % (EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one period, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_company"]["rule_measures"]


def checked_read(case, asked=""):
    """The read of the month of emissions records, held to the month of emissions records asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one month of emissions records with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the month of emissions records that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The fields of save_emissions_return, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {ID_FIELD: case["id"], "rows": review_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The hydrocarbons system did not say that the draft emissions return of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft emissions return of %s, version %s, does not hold the draft emissions return that was built. No reply was written. "
                         "Read the drafts saved on the month of emissions records before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "",
                                               "| # | Check | What the records show | Rule | Source | Mark |",
                                               "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                prints the body of the save
    # py step.py "Prepare the emissions return for 2026-10."      prints what step 2 finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_period(" ".join(sys.argv[1:])))
