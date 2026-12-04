"""Cloud Commitment Purchase Brief, the code steps of the workflow. Plain Python, standard library only.

The cloud system already does the whole of this job but the writing. One read of a commitment proposal's review gives
the proposal as raised and what the system worked out: the units to commit, the cost, and one measure for each rule
IT-CM-1 to IT-CM-5 with its title, a standing in the words of the marks, a sentence and a source. Days run, processor
use, units held and prices are records with numbers and days: nothing is left to read as text. So the workflow has no
model step.

find_commitment_proposal(message) the one commitment proposal id the message names, such as CCP-8603
checked_read(case, asked)       holds the read to the commitment proposal asked for and to the parts the reply is written from, or stops
table_rows(case)                the rows of the table, one for each measure of the system, in its order
save_body(case)                 the body of save_commitment_purchase_brief: the commitment proposal id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_commitment_proposal_review returns and saved what save_commitment_purchase_brief returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bCCP-\\d+\\b'
AUTHOR = 'Cloud Commitment Purchase Brief (workflow form)'
NOTHING = 'Nothing was saved.'
MARKS = ('in order', 'not counted', 'nothing to commit', 'for the chief financial officer', 'rules silent')
RULES = ('IT-CM-1', 'IT-CM-2', 'IT-CM-3', 'IT-CM-4', 'IT-CM-5')
ALLOWED = {'IT-CM-1': ('in order', 'not counted'), 'IT-CM-2': ('in order', 'not counted'), 'IT-CM-3': ('in order', 'rules silent'), 'IT-CM-4': ('in order', 'nothing to commit'), 'IT-CM-5': ('in order', 'for the chief financial officer')}
OPEN_MARKS = ('not counted', 'nothing to commit', 'for the chief financial officer', 'rules silent')
SETTLE = {'rules silent': 'where the commitment rules hold nothing for the case'}
PROPOSALS = (('rules silent', 'for the IT manager, the rules do not cover it'), ('for the chief financial officer', 'for the IT finance manager and the chief financial officer, approve the commitment proposed'), ('nothing to commit', 'for the IT finance manager, nothing to commit'))
OTHERWISE = 'for the IT finance manager, approve the commitment proposed'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
ALL_CLEAR = 'Every rule is in order.'
DECIDES = 'The IT finance manager decides whether the commitment is bought, and the chief financial officer approves one of USD 10,000 or more as well. The IT manager decides where the commitment rules hold nothing. This brief buys nothing.'
UNCHANGED = 'The proposal, the commitments held and the resources are unchanged; nothing is bought, renewed or cancelled and no one is told.'
HEADING = 'Draft commitment purchase brief. For the IT finance manager. Not issued.'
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


def find_commitment_proposal(message):
    """The one commitment proposal id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (commitment_proposal_id: CCP-8603 or commitment_proposal_id CCP-8603), in the form as JSON ({"commitment_proposal_id": "CCP-8603"}), with
    the field again after it, or in the message of an arrival. An id given twice counts once. No id, or two different
    ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no commitment proposal. Give the commitment proposal's id, for example CCP-8603. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one commitment proposal, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_company"]["measures"]


def checked_read(case, asked=""):
    """The read of the case, held to the commitment proposal asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one commitment proposal with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the commitment proposal that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The fields of save_commitment_purchase_brief, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"commitment_proposal_id": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The cloud system did not say that the commitment purchase brief of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved commitment purchase brief of %s, version %s, does not hold the commitment purchase brief that was built. No reply "
                         "was written. Read the drafts saved on the commitment proposal before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the commitment purchase brief is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "Brief commitment proposal CCP-8603."   prints the commitment proposal id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_commitment_proposal(" ".join(sys.argv[1:])))
