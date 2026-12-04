"""Business Data Question Answer, the code steps of the workflow. Plain Python, standard library only.

The reporting and metrics system does the whole of this job but the picking. The first read gives a question's own
words and the three closed lists; a model picks; the second read measures each pick against its list and the
question's words, writes the query from the metric's definition, checks the tables it reads, runs it, and gives one
measure for each rule DT-QA-1 to DT-QA-5 with its title, a standing in the words of the marks, a sentence and a
source. So code writes every row.

find_question(message)          the one business question id the message names, such as DTJ-301
checked_question(question, asked)  holds the read of the question to the business question asked for and to its closed lists
question_text(question)         the question as the model step is given it: JSON text, and nothing else
answer_of(reply)                the model's answer as JSON text for the second read, or a stop
checked_read(case, asked)       holds the read to the business question asked for and to the parts the reply is written from, or stops
table_rows(case)                the rows of the table, one for each measure of the system, in its order
save_body(case)                 the body of save_answer_draft: the business question id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_question_answer_review returns and saved what save_answer_draft returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bDTJ-\\d+\\b'
AUTHOR = 'Business Data Question Answer (workflow form)'
NOTHING = 'Nothing was saved.'
MARKS = ('proposed', 'check the words', 'not a choice', 'none fits', 'not a breakdown', 'written', 'not allowed', 'answered', 'not worked out')
RULES = ('DT-QA-1', 'DT-QA-2', 'DT-QA-3', 'DT-QA-4', 'DT-QA-5')
ALLOWED = {'DT-QA-1': ('proposed', 'check the words', 'not a choice', 'none fits'), 'DT-QA-2': ('proposed', 'check the words', 'not a choice', 'none fits', 'not a breakdown'), 'DT-QA-3': ('proposed', 'check the words', 'not a choice', 'none fits'), 'DT-QA-4': ('written', 'not allowed', 'not worked out'), 'DT-QA-5': ('answered', 'not worked out')}
OPEN_MARKS = ('check the words', 'not a choice', 'none fits', 'not a breakdown', 'not allowed', 'not worked out')
SETTLE = {'check the words': 'check the words it rests on', 'not a choice': 'answer it by hand', 'none fits': 'answer it by hand or ask the person who asked', 'not a breakdown': 'answer it by hand or ask the person who asked', 'not allowed': 'answer it through the data owner'}
PROPOSALS = (('not a choice', 'for the analyst, a pick is missing or not on its list: answer the question by hand'), ('none fits', 'for the analyst, no choice fits a part of the question: answer it by hand or ask the person who asked'), ('not a breakdown', 'for the analyst, the metric has no such breakdown: answer by hand or ask the person who asked'), ('not allowed', 'for the analyst, the answer needs a table this agent may not read: answer it through the data owner'), ('check the words', 'for the analyst, check the words a pick rests on, then check the answer before anyone sees it'))
OTHERWISE = 'for the analyst, check the answer, its query and the tables it read before anyone shares it'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
ALL_CLEAR = "The metric, the breakdown and the period are proposed from the question's own words, and the query read only tables an answer may read."
DECIDES = 'An analyst checks the answer, its query and the tables it read, and decides whether it is shared and with whom. This draft shares nothing and writes to no one.'
UNCHANGED = 'The question is unchanged and not marked answered; no answer is shared and no one is written to.'
HEADING = 'Draft answer to a business question. For an analyst. Not shared.'
PICKED = ('metric', 'breakdown', 'period')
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


def find_question(message):
    """The one business question id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (question_id: DTJ-301 or question_id DTJ-301), in the form as JSON ({"question_id": "DTJ-301"}), with
    the field again after it, or in the message of an arrival. An id given twice counts once. No id, or two different
    ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no business question. Give the business question's id, for example DTJ-301. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one business question, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def checked_question(question, asked=""):
    """The read of the question, held to the business question asked for and to the closed lists the model picks from, one for
    each part the workflow asks for, in order, each with what is asked and its choices."""
    question = _loaded(question)
    if not isinstance(question, dict) or not question.get("id") or not isinstance(question.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one business question with its question. %s" % NOTHING)
    if asked and question["id"] != asked:
        raise SystemExit("The message names %s and the business question that was read is %s. %s" % (asked, question["id"], NOTHING))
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
    """The read of the case, held to the business question asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one business question with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the business question that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The fields of save_answer_draft, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"question_id": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The reporting and metrics system did not say that the answer draft of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved answer draft of %s, version %s, does not hold the answer draft that was built. No reply "
                         "was written. Read the drafts saved on the business question before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the answer draft is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "Answer business question DTJ-301."   prints the business question id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_question(" ".join(sys.argv[1:])))
