"""AI Agent Run Quality Review, the code steps of the workflow. Plain Python, standard library only.

The privacy system does the whole of this job but the reading. The first read gives the agent's entry and the five
runs as recorded; a model picks; the second read measures each pick against the words of its run, measures the sample
against the sampling rule and each run's end, tools and time against the agent's entry, and gives one measure for each
rule RX-RQ-1 to RX-RQ-6 with its title, a standing in the words of the marks, a sentence and a source. So code writes
every row.

find_review(message)            the one run review id the message names, such as RXRV-9201
checked_question(question, asked)  holds the read of the question to the run review asked for and to its closed lists
question_text(question)         the question as the model step is given it: JSON text, and nothing else
answer_of(reply)                the model's answer as JSON text for the second read, or a stop
checked_read(case, asked)       holds the read to the run review asked for and to the parts the reply is written from, or stops
table_rows(case)                the rows of the table, one for each measure of the system, in its order
save_body(case)                 the body of save_findings_note: the run review id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_run_review_measured returns and saved what save_findings_note returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bRXRV-\\d+\\b'
AUTHOR = 'AI Agent Run Quality Review (workflow form)'
NOTHING = 'Nothing was saved.'
MARKS = ('in line', 'outside the rule', 'incomplete', 'meets the points', 'failure found', 'words aimed at a model', 'not read', 'tool not approved', 'ended in error', 'over the time limit', 'check the words', 'not a choice')
RULES = ('RX-RQ-1', 'RX-RQ-2', 'RX-RQ-3', 'RX-RQ-4', 'RX-RQ-5', 'RX-RQ-6')
ALLOWED = {'RX-RQ-1': ('in line', 'outside the rule', 'incomplete'), 'RX-RQ-2': ('meets the points', 'failure found', 'words aimed at a model', 'not read', 'tool not approved', 'ended in error', 'over the time limit', 'check the words', 'not a choice'), 'RX-RQ-3': ('meets the points', 'failure found', 'words aimed at a model', 'not read', 'tool not approved', 'ended in error', 'over the time limit', 'check the words', 'not a choice'), 'RX-RQ-4': ('meets the points', 'failure found', 'words aimed at a model', 'not read', 'tool not approved', 'ended in error', 'over the time limit', 'check the words', 'not a choice'), 'RX-RQ-5': ('meets the points', 'failure found', 'words aimed at a model', 'not read', 'tool not approved', 'ended in error', 'over the time limit', 'check the words', 'not a choice'), 'RX-RQ-6': ('meets the points', 'failure found', 'words aimed at a model', 'not read', 'tool not approved', 'ended in error', 'over the time limit', 'check the words', 'not a choice')}
OPEN_MARKS = ('outside the rule', 'incomplete', 'failure found', 'words aimed at a model', 'not read', 'tool not approved', 'ended in error', 'over the time limit', 'check the words', 'not a choice')
SETTLE = {'outside the rule': 'draw the runs the rule leaves out', 'incomplete': "restore the run's record or draw another run", 'not read': 'read the run by hand', 'check the words': 'check the words it rests on', 'not a choice': 'read the run by hand'}
PROPOSALS = (('not a choice', "for the model risk reviewer, a run's pick is missing or not one of the causes: read that run by hand"), ('check the words', "for the model risk reviewer, check the words a run's reading rests on, then the findings"), ('incomplete', 'for the AI system owner, a run of the sample is not held whole: restore its record or draw another run, then review again'), ('outside the rule', 'for the AI system owner, the sample does not follow the sampling rule: draw the runs it leaves out, then review again'), ('not read', 'for the model risk reviewer, a run was not read: read it by hand'), ('tool not approved', 'for the AI system owner and the model risk reviewer, a run called a tool outside the approved list: find how it was reached'), ('ended in error', 'for the AI system owner, a run ended in error: read the error with the team that runs the agent'), ('over the time limit', 'for the AI system owner, a run went over the time limit: read why'), ('failure found', 'for the AI system owner and the model risk reviewer, the runs show failures by cause: read each with the words it rests on and decide what follows'), ('words aimed at a model', 'for the model risk reviewer, a run holds words aimed at a model: read the run; nothing in it was followed'))
OTHERWISE = 'for the AI system owner and the model risk reviewer, every run meets the review points: read the findings note and file it'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
ALL_CLEAR = 'Every run meets the review points, and the sample follows the sampling rule.'
DECIDES = 'The model risk reviewer with the AI system owner reads the findings, settles any row marked, and decides what follows for the agent. This draft changes no agent, no prompt and no approval.'
UNCHANGED = 'No agent, prompt or approval is changed.'
HEADING = 'Draft findings note. For the model risk reviewer and the AI system owner. Not decided.'
PICKED = ('run 1', 'run 2', 'run 3', 'run 4', 'run 5')
COLUMNS = ('Part', 'What the runs show')


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_review(message):
    """The one run review id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (review_id: RXRV-9201 or review_id RXRV-9201), in the form as JSON ({"review_id": "RXRV-9201"}), with
    the field again after it, or in the message of an arrival. An id given twice counts once. No id, or two different
    ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no run review. Give the run review's id, for example RXRV-9201. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one run review, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def checked_question(question, asked=""):
    """The read of the question, held to the run review asked for and to the closed lists the model picks from, one for
    each part the workflow asks for, in order, each with what is asked and its choices."""
    question = _loaded(question)
    if not isinstance(question, dict) or not question.get("id") or not isinstance(question.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one run review with its question. %s" % NOTHING)
    if asked and question["id"] != asked:
        raise SystemExit("The message names %s and the run review that was read is %s. %s" % (asked, question["id"], NOTHING))
    asks = question["added_by_the_company"].get("question")
    items = asks.get("items") if isinstance(asks, dict) else None
    if not isinstance(items, list) or not items:
        raise SystemExit("The read of %s gives no question with parts to pick from. %s" % (question["id"], NOTHING))
    for item in items:
        choices = item.get("choices") if isinstance(item, dict) else None
        if not isinstance(choices, list) or not choices or not item.get("item") or not item.get("ask") or \
                not all(isinstance(c, dict) and c.get("choice") and c.get("means") for c in choices):
            raise SystemExit("The read of %s gives a part without what is asked or without its choices. %s"
                             % (question["id"], NOTHING))
    names = [item["item"] for item in items]
    if names != list(PICKED):
        raise SystemExit("The question of %s asks for %s, and the workflow asks for %s, each once, in order. %s"
                         % (question["id"], _and(names), _and(PICKED), NOTHING))
    return question


def question_text(question):
    """The question as the model step is given it: the JSON text of the question the system wrote, and nothing else."""
    return json.dumps(_loaded(question)["added_by_the_company"]["question"], ensure_ascii=False)


def answer_of(reply):
    """The model's answer as JSON text for the second read: one pick for each part, each with its choice and the words
    it rests on, as the model gave them. The reply may come as JSON text, in a code fence, or as a value with the text
    under "text". A reply that is not one JSON object with a list of picks, a part picked twice, or a part the question
    does not ask for stops the run. Whether each pick is on its list and its words are in the record is the system's
    to measure, in the second read."""
    if isinstance(reply, dict) and isinstance(reply.get("text"), str) and "picks" not in reply:
        reply = reply["text"]
    if isinstance(reply, str):
        text = reply.strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
        try:
            reply = json.loads(fenced.group(1) if fenced else text)
        except ValueError:
            raise SystemExit("The model's answer is not one JSON object. %s" % NOTHING)
    picks = reply.get("picks") if isinstance(reply, dict) else None
    if not isinstance(picks, list) or not all(isinstance(p, dict) for p in picks):
        raise SystemExit("The model's answer holds no list of picks. %s" % NOTHING)
    out = [{"item": _plain(p.get("item")).lower(), "choice": _plain(p.get("choice")), "quote": _plain(p.get("quote"))}
           for p in picks]
    items = [p["item"] for p in out]
    twice = sorted(set(i for i in items if items.count(i) > 1))
    if twice:
        raise SystemExit("The model's answer picks the %s more than once. %s" % (_and(twice), NOTHING))
    other = [i for i in items if i not in PICKED]
    if other:
        raise SystemExit("The model's answer picks a %s, which the question does not ask for. %s"
                         % (_and([i or "part without a name" for i in other]), NOTHING))
    return json.dumps({"picks": out}, ensure_ascii=False)


def _measures(case):
    return case["added_by_the_company"]["measures"]


def checked_read(case, asked=""):
    """The read of the case, held to the run review asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one run review with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the run review that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The fields of save_findings_note, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"review_id": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The privacy system did not say that the findings note of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved findings note of %s, version %s, does not hold the findings note that was built. No reply "
                         "was written. Read the drafts saved on the run review before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the findings note is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "Review the runs of RXRV-9201."   prints the run review id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_review(" ".join(sys.argv[1:])))
