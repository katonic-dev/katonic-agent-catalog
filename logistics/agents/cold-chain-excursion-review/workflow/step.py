"""Cold Chain Excursion Review, the code steps of the workflow. Plain Python, standard library only.

The operator's freight system already does the whole of this job but the writing. One read of a reefer shipment gives
the product, its limit and the reefer unit's log, and one measure for the log and for each run outside the limit and
each gap, with a rule, a standing in the words of the marks and a sentence, with a headline sentence, a sentence of the
readings and the proposal the rules give. So code writes every row of the review and every line of the summary from
those fields and sentences, and the workflow has no model step.

find_shipment_id(message)  the one reefer shipment id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the reefer shipment asked for and to the parts the cold chain excursion review is written from
check_rows(case)                the rows of the table, one for each measure, in the system's order
save_body(case)                 the fields of save_cold_chain_excursion_review: the reefer shipment, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_cold_chain_excursion_review returns and saved what save_cold_chain_excursion_review returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

RECORD_ID = r"\bRFS-\d{4}\b"
ID_FIELD = "shipment_id"
AUTHOR = "Cold Chain Excursion Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
HEADING = "Draft cold chain excursion review. For the quality manager. Not issued."
COLUMNS = "| # | Item | What the records show | Rule | Mark |"
MARKS = ('within the limit', 'recorded', 'brief excursion', 'excursion', 'cannot tell', 'rules silent')
ORDER = (('for the quality manager, excursions to assess', ('excursion',)), ('for the quality manager, a log or a limit to complete first', ('cannot tell', 'rules silent')))
DEFAULT = "for the quality manager, no excursion beyond the allowance"
READ_KEYS = ("id", "added_by_the_operator")
WORKED_KEYS = ("headline", "totals_sentence", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TOLD = ('excursion', 'brief excursion', 'cannot tell', 'rules silent')
TO_SETTLE = ('cannot tell', 'rules silent')
ALL_CLEAR = "Every reading is within the limit."
DECIDES = "The quality manager decides whether the goods are released, held or rejected."
SAVED = "of the review is saved as a draft. No goods were released, held, rejected or destroyed."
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


def find_shipment_id(message):
    """The one reefer shipment id the message names. The id is taken by one pattern from anywhere in the message, so a bare id, a
    sentence, "shipment_id: RFS-7701", "shipment_id RFS-7701" and the form as JSON all give it. The same id given twice is
    one id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(RECORD_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one reefer shipment by its id, for example RFS-7701. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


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
    """The read of the reefer shipment, held to the reefer shipment asked for and to the parts the cold chain excursion review is written from. A read
    that is the system's refusal stops with the system's own sentence."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit("%s %s" % (_plain(case["detail"]), NOTHING))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read did not come back as one reefer shipment. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the reefer shipment that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the cold chain excursion review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no measure. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the cold chain excursion review cannot be written from: %s. %s"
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
    """The fields of save_cold_chain_excursion_review, each given to the Tool step as its own argument."""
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
        raise SystemExit("The freight system did not say that the cold chain excursion review of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in (ID_FIELD, "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved cold chain excursion review of %s, version %s, does not hold the cold chain excursion review that was built. No reply was "
                         "written. Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names RFS-7701"   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_shipment_id(" ".join(sys.argv[1:])))
