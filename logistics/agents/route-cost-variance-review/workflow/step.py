"""Route Cost Variance Review, the code steps of the workflow. Plain Python, standard library only.

The operator's freight system already does the whole of this job but the writing. One read of a month of route costs
gives each route with its trips, the planned and the actual cost and any cause the transport planner recorded, and one
measure for each route with a rule, a standing in the words of the marks and a sentence that gives the cause in the
planner's words, with a headline sentence, a sentence of the totals and the proposal the rules give. The cause is quoted
whole, so no step judges it, and the workflow has no model step.

find_month(message)  the one month in the message, in any shape the platform sends it, as 2026-11
checked_read(case, asked_for)   holds the read to the route cost month asked for and to the parts the route cost review is written from
check_rows(case)                the rows of the table, one for each measure, in the system's order
save_body(case)                 the fields of save_route_cost_review: the route cost month, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_route_cost_review returns and saved what save_route_cost_review returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
ISO_MONTH = r"\b(\d{4})-(\d{1,2})\b(?!-\d)"
WORDS_MONTH = r"\b([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
ID_FIELD = "month"
AUTHOR = "Route Cost Variance Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
HEADING = "Draft route cost variance review. For the transport manager. Not issued."
COLUMNS = "| # | Route | What the records show | Rule | Mark |"
MARKS = ('within plan', 'under plan', 'over plan', 'over plan, no cause recorded', 'cannot tell', 'rules silent')
ORDER = (('for the transport manager, a cause to record first', ('over plan, no cause recorded',)), ('for the transport manager, routes over plan to review', ('over plan',)), ('for the transport manager, records to complete first', ('cannot tell', 'rules silent')))
DEFAULT = "for the transport manager, every route within plan"
READ_KEYS = ("id", "added_by_the_operator")
WORKED_KEYS = ("headline", "totals_sentence", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TOLD = ('over plan, no cause recorded', 'over plan', 'cannot tell', 'rules silent')
TO_SETTLE = ('cannot tell', 'rules silent')
ALL_CLEAR = "Every route is within plan or under it."
DECIDES = "The transport manager decides which routes are looked into and what changes."
SAVED = "of the review is saved as a draft. No plan, cost or booking was changed."
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value, key):
    """A step's output as a Python value. Some steps hand it on as JSON text, and some wrap it in an envelope whose text
    holds the JSON: that is unwrapped until a dict that has key is found."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    if isinstance(value, dict) and key not in value:
        for name in TEXT_KEYS:
            if isinstance(value.get(name), str):
                inner = _loaded(value[name], key)
                if isinstance(inner, dict) and key in inner:
                    return inner
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one line, never empty and never starting with a dash unless it is the dash of an empty cell."""
    text = _plain(value).lstrip("-").strip()
    return text or "-"


def find_month(message):
    """The one month the message names, as 2026-11. A month is read from anywhere in the message, written as November
    2026, Nov 2026 or 2026-11, so a bare month, a sentence, "month: November 2026", "month November 2026" and the form as
    JSON all give it, and the same month given twice is one. No month, two different months, or a month that is not one
    of the twelve stops the run."""
    text = " ".join(str(message or "").replace('\\"', '"').split())
    found, rest = [], text
    for match in re.finditer(ISO_MONTH, text):
        number = int(match.group(2))
        found.append("%s-%02d" % (match.group(1), number) if 1 <= number <= 12 else None)
        rest = rest.replace(match.group(0), " ")
    for match in re.finditer(WORDS_MONTH, rest):
        name = [m for m in MONTHS if m.lower().startswith(match.group(1).lower()) and len(match.group(1)) >= 3]
        if name and match.group(1).lower() in (name[0].lower(), name[0][:3].lower()):
            found.append("%s-%02d" % (match.group(2), MONTHS.index(name[0]) + 1))
    months = []
    for month in found:
        if month not in months:
            months.append(month)
    if None in months:
        raise SystemExit("The message names a month that is not one of the twelve. Name the month by its name and year, for "
                         "example November 2026. %s" % NOTHING)
    if len(months) > 1:
        raise SystemExit("The message must name one month, and it names %s. %s" % (" and ".join(months), NOTHING))
    if not months:
        raise SystemExit("The message must name the month by its name and year, for example November 2026. %s" % NOTHING)
    return months[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def proposal_of(case):
    """The first proposal of ORDER whose marks a row holds; otherwise DEFAULT."""
    marks = [m["standing"] for m in _measures(case)]
    for proposal, wanted in ORDER:
        if [m for m in marks if m in wanted]:
            return proposal
    return DEFAULT


def checked_read(case, asked_for=""):
    """The read of the route cost month, held to the route cost month asked for and to the parts the route cost review is written from. A read
    that is the system's refusal stops with the system's own sentence."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit("%s %s" % (_plain(case["detail"]), NOTHING))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read did not come back as one route cost month. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the route cost month that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the route cost review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no measure. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the route cost review cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def check_rows(case):
    """One row for each measure the system gives, in its order: the item, the system's sentence, the rule, the mark."""
    return [{"item": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """Four lines; the Saved line is the fifth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    lines = [worked["headline"]]
    shown = [m for m in _measures(case) if m["standing"] in TOLD]
    lines.append(" ".join("%s, %s (%s): %s" % (m["item"], m["standing"], m["rule"], m["sentence"]) for m in shown)
                 if shown else ALL_CLEAR)
    lines.append(worked["totals_sentence"])
    settle = [m for m in _measures(case) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_route_cost_review, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {ID_FIELD: case["id"], "rows": check_rows(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The freight system did not say that the route cost review of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in (ID_FIELD, "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved route cost review of %s, version %s, does not hold the route cost review that was built. No reply was "
                         "written. Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names November 2026"   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
