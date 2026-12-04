"""IT Problem Record Proposal, the code steps of the workflow. Plain Python, standard library only.

The service desk system already does the whole of this job but the writing. One read of a problem candidate gives the
candidate as flagged and what the system worked out: one measure for each rule IT-PB-1 to IT-PB-4 with its title, a
standing in the words of the marks, a sentence and a source. The tickets, problem records and changes are records with
kinds, priorities, dates and times, and the titles and descriptions are read by people: no rule turns on what they
say. So the workflow has no model step.

find_problem_candidate(message) the one problem candidate id the message names, such as PBC-4401
checked_read(case, asked)       holds the read to the problem candidate asked for and to the parts the reply is written from, or stops
table_rows(case)                the rows of the table, one for each measure of the system, in its order
save_body(case)                 the body of save_problem_record_proposal: the problem candidate id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_problem_candidate_review returns and saved what save_problem_record_proposal returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bPBC-\\d+\\b'
AUTHOR = 'IT Problem Record Proposal (workflow form)'
NOTHING = 'Nothing was saved.'
MARKS = ('calls for a record', 'add to the open record', 'change to name', 'nothing called for', 'rules silent')
RULES = ('IT-PB-1', 'IT-PB-2', 'IT-PB-3', 'IT-PB-4')
ALLOWED = {'IT-PB-1': ('calls for a record', 'nothing called for', 'rules silent'), 'IT-PB-2': ('calls for a record', 'nothing called for', 'rules silent'), 'IT-PB-3': ('add to the open record', 'nothing called for'), 'IT-PB-4': ('change to name', 'nothing called for')}
OPEN_MARKS = ('calls for a record', 'add to the open record', 'change to name', 'rules silent')
SETTLE = {'rules silent': 'where the problem rules hold nothing for the case'}
PROPOSALS = (('rules silent', 'for the IT manager, the rules do not cover it'), ('add to the open record', 'for the problem manager, add the incidents to the open problem record'), ('calls for a record', 'for the problem manager, open a problem record'))
OTHERWISE = 'for the problem manager, no problem record is called for'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
ALL_CLEAR = 'No rule calls for a problem record.'
DECIDES = 'The problem manager decides whether a problem record is opened, or the incidents added to the open one, and which changes it names. The IT manager decides where the problem rules hold nothing. This proposal opens nothing and adds nothing.'
UNCHANGED = 'The candidate and its tickets are unchanged; no problem record is opened, changed or closed, and no incident is added to one.'
HEADING = 'Draft problem record proposal. For the problem manager. Not issued.'
COLUMNS = ('Rule', 'What the records show')


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_problem_candidate(message):
    """The one problem candidate id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (problem_candidate_id: PBC-4401 or problem_candidate_id PBC-4401), in the form as JSON ({"problem_candidate_id": "PBC-4401"}), with
    the field again after it, or in the message of an arrival. An id given twice counts once. No id, or two different
    ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no problem candidate. Give the problem candidate's id, for example PBC-4401. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one problem candidate, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_company"]["measures"]


def checked_read(case, asked=""):
    """The read of the case, held to the problem candidate asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one problem candidate with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the problem candidate that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_company"]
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
    worked = case["added_by_the_company"]
    lines = ["%s: %s." % (case["id"], "; ".join("%s %s" % (f["label"], f["value"]) for f in worked["facts"]))]
    said = ["%s %s: %s" % (m["item"], m["standing"], _plain(m["sentence"])) for m in _measures(case)
            if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else ALL_CLEAR)
    settle = ["%s, %s" % (m["item"], SETTLE[m["standing"]]) for m in _measures(case) if m["standing"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_problem_record_proposal, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"problem_candidate_id": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The service desk system did not say that the problem record proposal of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved problem record proposal of %s, version %s, does not hold the problem record proposal that was built. No reply "
                         "was written. Read the drafts saved on the problem candidate before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the problem record proposal is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "Prepare the problem record proposal for PBC-4401."   prints the problem candidate id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_problem_candidate(" ".join(sys.argv[1:])))
