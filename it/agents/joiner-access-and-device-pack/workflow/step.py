"""Joiner Access and Device Pack, the code steps of the workflow. Plain Python, standard library only.

The identity system already does the whole of this job but the writing. One read of a joiner request's review gives
the request as received and what the system worked out: the starter, the role profile, the groups, software and
devices to give with the seats free and the stock set aside, and one measure for each rule IT-JN-1 to IT-JN-5 with its
title, a standing in the words of the marks, a sentence and a source. The extras are chosen from the directory and the
catalogue, each with its access request or none. So the workflow has no model step.

find_joiner_request(message)    the one joiner request id the message names, such as JNR-6101
checked_read(case, asked)       holds the read to the joiner request asked for and to the parts the reply is written from, or stops
table_rows(case)                the rows of the table, one for each measure of the system, in its order
save_body(case)                 the body of save_joiner_pack: the joiner request id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_joiner_request_review returns and saved what save_joiner_pack returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bJNR-\\d+\\b'
AUTHOR = 'Joiner Access and Device Pack (workflow form)'
NOTHING = 'Nothing was saved.'
MARKS = ('met', 'not met', 'missing', 'rules silent', 'does not apply')
RULES = ('IT-JN-1', 'IT-JN-2', 'IT-JN-3', 'IT-JN-4', 'IT-JN-5')
ALLOWED = {'IT-JN-1': ('met', 'not met', 'missing'), 'IT-JN-2': ('met', 'not met'), 'IT-JN-3': ('met', 'not met', 'missing'), 'IT-JN-4': ('met', 'missing'), 'IT-JN-5': ('met', 'missing', 'rules silent', 'does not apply')}
OPEN_MARKS = ('not met', 'missing', 'rules silent')
SETTLE = {'rules silent': 'where the joiner rules hold nothing for the case'}
PROPOSALS = (('rules silent', 'for the IT manager, the rules do not cover it'), ('not met', 'for the identity administrator, put right what is not met before the start date'), ('missing', 'for the identity administrator, complete what is missing before the start date'))
OTHERWISE = 'for the identity administrator, every rule met'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
ALL_CLEAR = 'Every rule that applies is met.'
DECIDES = 'The identity administrator decides what is made and given, and the IT asset manager issues the devices. The IT manager decides where the joiner rules hold nothing. This pack makes nothing and gives nothing.'
UNCHANGED = 'The joiner request is unchanged; no account is made or enabled, and nothing is given or issued.'
HEADING = 'Draft joiner pack. For the identity administrator and the IT asset manager. Not issued.'
COLUMNS = ('Rule', 'What the request shows')


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_joiner_request(message):
    """The one joiner request id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (joiner_request_id: JNR-6101 or joiner_request_id JNR-6101), in the form as JSON ({"joiner_request_id": "JNR-6101"}), with
    the field again after it, or in the message of an arrival. An id given twice counts once. No id, or two different
    ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no joiner request. Give the joiner request's id, for example JNR-6101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one joiner request, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_company"]["measures"]


def checked_read(case, asked=""):
    """The read of the case, held to the joiner request asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one joiner request with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the joiner request that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The fields of save_joiner_pack, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"joiner_request_id": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The identity system did not say that the joiner pack of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved joiner pack of %s, version %s, does not hold the joiner pack that was built. No reply "
                         "was written. Read the drafts saved on the joiner request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the joiner pack is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "Prepare the joiner pack for joiner request JNR-6101."   prints the joiner request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_joiner_request(" ".join(sys.argv[1:])))
