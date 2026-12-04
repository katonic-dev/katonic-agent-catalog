"""Equipment Failure Cause Draft, the code steps of the workflow. Plain Python, standard library only.

The integrity system does the whole of this job but the picking. The first read gives a failure's own words, the
possible causes of its failure mode as the failure mode library gives them, and its records, numbered; a model picks,
for each cause, the record that shows it, with the words it rests on; the second read measures each pick against the
failure's records and the words of the record picked, says whether the failure is a repeat failure, and gives one
measure for each cause and rule with a standing, a sentence and a source. So code writes every row.

find_failure(message)           the one failure the message names, such as EFR-2501
checked_question(question, asked)  holds the read of the question to the failure asked for and to its closed lists
question_text(question)         the question as the model step is given it: JSON text, and nothing else
answer_of(reply, question)      the model's answer as JSON text for the second read, or a stop
checked_read(case, asked)       holds the read to the failure asked for and to the parts the draft is written from, or stops
review_rows(case)               the rows of the table: one for each measure, in the system's order
save_body(case)                 the body of save_cause_map: the failure's id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

question is what get_cause_map_question returns, case what get_cause_map_case returns with the answer, and saved what save_cause_map returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"(?i)\bEFR-\d{3,5}\b"
NAMED = "failure"
EXAMPLE = "EFR-2501"
AUTHOR = "Equipment Failure Cause Draft (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "failure_id"
MARKS = ('supported', 'check the words', 'not a choice', 'no record', 'first failure', 'repeat failure', 'rules silent')
ALLOWED = {'EFC-1': ('supported', 'check the words', 'not a choice', 'no record'), 'EFC-2': ('first failure', 'repeat failure'), 'EFC-3': ('rules silent',)}
REQUIRED = ('EFC-2',)
PROPOSALS = (('for the reliability engineer, a pick is missing or not one of the records: write the cause map by hand', ('not a choice',)), ('for the reliability engineer, check the words a cause rests on, then the cause map', ('check the words',)), ('for the reliability engineer, the failure mode library is silent: map the causes by hand', ('rules silent',)), ('for the reliability engineer, a repeat failure: check the cause map before accepting or rejecting it', ('repeat failure',)))
DEFAULT = 'for the reliability engineer, check the cause map and accept or reject it'
OPEN_MARKS = ('check the words', 'not a choice', 'no record', 'repeat failure', 'rules silent')
SETTLE = {'check the words': 'check the words it rests on', 'not a choice': 'write it by hand', 'rules silent': 'where the failure mode is not in the library'}
ALL_CLEAR = "Every possible cause of the failure mode is shown by a record or by none, by the system's measure, and the failure is a first failure."
DECIDES = 'The reliability engineer accepts or rejects the cause map. This draft closes no failure and accepts no cause.'
HEADING = 'Draft equipment failure cause map. For the reliability engineer. No cause is accepted.'
SAVED = 'Saved: version %s of the cause map is saved as a draft. The failure is not closed and no cause was accepted.'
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


def find_failure(message):
    """The one id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (failure_id: EFR-2501 or failure_id EFR-2501), in the form as JSON ({"failure_id": "EFR-2501"}), or with the field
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


def checked_question(question, asked=""):
    """The read of the question, held to the failure asked for and to the closed lists the model picks from: each part
    with what is asked and its choices, each part once. A failure whose question has no part is held as it is: the
    second read says why."""
    question = _loaded(question)
    if not isinstance(question, dict) or not question.get("id") or not isinstance(question.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one %s with its question. %s" % (NAMED, NOTHING))
    if asked and question["id"] != asked:
        raise SystemExit("The message names %s and the %s that was read is %s. %s" % (asked, NAMED, question["id"], NOTHING))
    asks = question["added_by_the_company"].get("question")
    items = asks.get("items") if isinstance(asks, dict) else None
    if not isinstance(items, list):
        raise SystemExit("The read of %s gives no question to pick from. %s" % (question["id"], NOTHING))
    for item in items:
        choices = item.get("choices") if isinstance(item, dict) else None
        if not isinstance(choices, list) or not choices or not item.get("item") or not item.get("ask") or \
                not all(isinstance(c, dict) and c.get("choice") and c.get("means") for c in choices):
            raise SystemExit("The read of %s gives a part without what is asked or without its choices. %s"
                             % (question["id"], NOTHING))
    names = [item["item"] for item in items]
    if len(names) != len(set(names)):
        raise SystemExit("The question of %s asks for one part twice. %s" % (question["id"], NOTHING))
    return question


def question_text(question):
    """The question as the model step is given it: the JSON text of the question the system wrote, and nothing else."""
    return json.dumps(_loaded(question)["added_by_the_company"]["question"], ensure_ascii=False)


def answer_of(reply, question):
    """The model's answer as JSON text for the second read: one pick for each part, each with its choice and the words
    it rests on, as the model gave them. The reply may come as JSON text, in a code fence, or as a value with the text
    under "text". A reply that is not one JSON object with a list of picks, a part picked twice, or a part the question
    does not ask for stops the run. Whether each pick is on its list and its words are in the record is the system's
    to measure, in the second read."""
    asked = [item["item"] for item in _loaded(question)["added_by_the_company"]["question"]["items"]]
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
        raise SystemExit("The model's answer picks for %s more than once. %s" % (_and(twice), NOTHING))
    other = [i for i in items if i not in asked]
    if other:
        raise SystemExit("The model's answer picks for %s, which the question does not ask for. %s"
                         % (_and([i or "a part without a name" for i in other]), NOTHING))
    return json.dumps({"picks": out}, ensure_ascii=False)


def _measures(case):
    return case["added_by_the_company"]["rule_measures"]


def checked_read(case, asked=""):
    """The read of the failure, held to the failure asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one failure with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the failure that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The fields of save_cause_map, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {ID_FIELD: case["id"], "rows": review_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The integrity system did not say that the cause map of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved cause map of %s, version %s, does not hold the cause map that was built. No reply was written. "
                         "Read the drafts saved on the failure before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "",
                                               "| # | Check | What the records show | Rule | Source | Mark |",
                                               "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                prints the body of the save
    # py step.py "Draft the cause map of failure EFR-2501."      prints what step 2 finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_failure(" ".join(sys.argv[1:])))
