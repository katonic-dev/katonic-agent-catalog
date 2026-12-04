"""Transfer Credit Evaluation Pack, the code steps of the workflow. Plain Python, standard library only.

The university's admissions system already does the whole of this job but the writing. One read of a transfer
credit request gives the request as held and what the system worked out: the facts the reply opens with, one
measure for each incoming course against the articulation table and the rules TCE-1 to TCE-6, and a last measure
for the credit limit TCE-5, each with a standing in the words of the marks, a sentence and a source. So code writes
every row of the evaluation and every line of its Summary from those fields and sentences, and the workflow has no
model step.

find_transfer_request(message)  the one transfer credit request id the message names, such as TCR-6201
checked_read(case, asked)       holds the read to the transfer credit request asked for and to the parts the reply is written from, or stops
table_rows(case)                the rows of the table, one for each measure of the system, in its order
save_body(case)                 the body of save_transfer_credit_evaluation: the transfer credit request id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_transfer_credit_review returns and saved what save_transfer_credit_evaluation returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bTCR-\\d+\\b'
AUTHOR = 'Transfer Credit Evaluation Pack (workflow form)'
NOTHING = 'Nothing was saved.'
MARKS = ('proposed match', 'not met', 'not in the table', 'cannot tell', 'rules silent', 'within the limit', 'over the limit')
RULES = ()
ALLOWED = {'TCE-5': ('within the limit', 'over the limit')}
OPEN_MARKS = ('not met', 'not in the table', 'cannot tell', 'rules silent', 'over the limit')
SETTLE = {'rules silent': 'where the table says nothing of the grade', 'cannot tell': 'where the transcript lacks a grade or the credits'}
PROPOSALS = (('rules silent', 'for the registrar, the rules do not cover a course'), ('cannot tell', 'for the registrar, a course to complete before it is judged'), ('over the limit', 'for the registrar, credit over the limit'), ('not met', 'for the registrar, matches proposed with courses left unmatched'), ('not in the table', 'for the registrar, matches proposed with courses left unmatched'))
OTHERWISE = 'for the registrar, every course has a proposed match'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
ALL_CLEAR = 'Every course has a proposed match within the limit.'
DECIDES = 'The registrar decides every award of credit. This evaluation awards no credit and changes no application.'
UNCHANGED = 'The request is unchanged; no credit is awarded and no application is changed.'
HEADING = 'Draft transfer credit evaluation. For the registrar. Not issued.'
COLUMNS = ('Course or rule', 'What the records show')

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_transfer_request(message):
    """The one transfer credit request id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (request_id: TCR-6201 or request_id TCR-6201), in the form as JSON ({"request_id": "TCR-6201"}), or
    with the field again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no transfer credit request. Give the transfer credit request's id, for example TCR-6201. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one transfer credit request, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_university"]["measures"]


def checked_read(case, asked=""):
    """The read of the case, held to the transfer credit request asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_university"), dict):
        raise SystemExit("The read did not come back as one transfer credit request with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the transfer credit request that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_university"]
    missing = [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the reply is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    for m in _measures(case):
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["item"], m["standing"], ", ".join(MARKS)))
        elif ALLOWED and m["item"] in ALLOWED and m["standing"] not in ALLOWED[m["item"]]:
            faults.append('%s has the standing "%s", which that rule does not give' % (m["item"], m["standing"]))
        elif not _plain(m["sentence"]) or not _plain(m["title"]):
            faults.append("%s has no sentence or no title" % m["item"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    items = [m["item"] for m in _measures(case)]
    if RULES and items != list(RULES):
        raise SystemExit("The read of %s does not agree with itself: the measures are %s and the rules are %s, each once, in "
                         "order. %s" % (case["id"], "; ".join(items) or "none", ", ".join(RULES), NOTHING))
    if not items or len(items) != len(set(items)):
        raise SystemExit("The read of %s does not agree with itself: it gives no measure, or one item twice. %s" % (case["id"], NOTHING))
    if worked["standing_by_item"] != {m["item"]: m["standing"] for m in _measures(case)}:
        raise SystemExit("The read of %s does not agree with itself: the standings by item are not the standings of the "
                         "measures. %s" % (case["id"], NOTHING))
    return case


def proposal(case):
    """The proposal: the first of the instructions' list whose mark a row holds, else the last."""
    standings = [m["standing"] for m in _measures(case)]
    for mark, words in PROPOSALS:
        if mark in standings:
            return words
    return OTHERWISE


def table_rows(case):
    """One row for each measure of the system, in its order. The item is its id and title, what the records show is the
    system's sentence whole, the source is the system's and the mark is the system's standing."""
    return [{"item": _plain("%s %s" % (m["item"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most five lines; the Saved line is written once the system has said the draft was saved."""
    worked = case["added_by_the_university"]
    lines = ["%s: %s." % (case["id"], "; ".join("%s %s" % (f["label"], f["value"]) for f in worked["facts"]))]
    said = ["%s %s: %s" % (m["item"], m["standing"], _plain(m["sentence"])) for m in _measures(case)
            if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else ALL_CLEAR)
    settle = ["%s, %s" % (m["item"], SETTLE[m["standing"]]) for m in _measures(case) if m["standing"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_transfer_credit_evaluation, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The admissions system did not say that the transfer credit evaluation of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved transfer credit evaluation of %s, version %s, does not hold the transfer credit evaluation that was built. No reply was "
                         "written. Read the drafts saved on the transfer credit request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the transfer credit evaluation is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "Evaluate transfer credit request TCR-6201."   prints the transfer credit request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_transfer_request(" ".join(sys.argv[1:])))
