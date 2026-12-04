"""Student Finance Enquiry Reply, the code steps of the workflow. Plain Python, standard library only.

The university's finance system already does nearly all of this job. One read of a finance enquiry gives the enquiry as
held and what the system worked out: the facts the reply opens with, one measure for each enquiry topic FET-1 to FET-4
with its title, a standing in the words of the marks, a sentence with every amount and date from the fee account and
the aid applications and a source, the topics with what each covers, and the student's words split into sentences. So
code writes the row of each topic and every line of the Summary from those fields and sentences.

What only a reader can give is one thing: which topic each sentence of the student's words asks about. The model step
gives each sentence one topic of the list, "greeting" or "none", and copies words from that sentence letter for letter.
Code holds the answer to the sentences and writes the row of each topic the student asked about.

find_enquiry(message)                 the one enquiry id the message names, such as FEQ-6401
checked_read(case, asked)             holds the read to the enquiry asked for and to the parts the reply is written from, or stops
prepare(case)                         builds the question the model answers: the topics and the sentences to read
check_answer(case, answer)            holds the model's answer to the sentences, or stops
table_rows(case, judged)              the row of each topic, in the system's order, then a row for the sentences no topic fits
save_body(case, judged)               the body of save_finance_enquiry_reply: the id, rows, proposal, summary, author
render_reply(case, judged, saved)     the reply, in the shape the agent's instructions set

case is what get_finance_enquiry_review returns, answer what the model step returns and saved what
save_finance_enquiry_reply returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bFEQ-\\d+\\b'
AUTHOR = 'Student Finance Enquiry Reply (workflow form)'
NOTHING = 'Nothing was saved.'
RECORD = 'finance enquiry'
SYSTEM = 'finance system'
DRAFT = 'finance enquiry reply'
MARKS = ('explained', 'records disagree', 'pending a decision', 'cannot tell')
TOPICS = ('FET-1', 'FET-2', 'FET-3', 'FET-4')
NO_TOPIC = 'none'
GREETING = 'greeting'
QUOTE_LIMIT = 200
OPEN_MARKS = ('records disagree', 'cannot tell', 'left for the officer')
SETTLE = {'records disagree': 'where the records disagree', 'left for the officer': 'the sentences no topic fits'}
PROPOSALS = (('records disagree', 'for the student finance officer, records to settle before a reply'), ('left for the officer', 'for the student finance officer, a question the records do not answer'), ('cannot tell', 'for the student finance officer, a record to confirm'))
OTHERWISE = 'for the student finance officer, the draft reply is ready to check'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item', 'topics', 'sentences_to_read')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
TEXT_KEYS = ('text', 'result', 'output', 'content', 'response')
ALL_CLEAR = 'Every topic asked is explained from the records.'
DECIDES = 'The student finance officer decides what is sent to the student. This draft sends nothing, changes no account and says nothing of whether aid will be given.'
UNCHANGED = 'The enquiry is unchanged; no reply is sent, no account is changed and no aid is decided.'
HEADING = 'Draft reply to the student. For the student finance officer. Not sent.'
COLUMNS = ('Topic', 'What the records show')
NOT_ASKED_ROW = 'Not asked in the enquiry.'
NO_TOPIC_ITEM = 'No topic fits'
NO_TOPIC_MARK = 'left for the officer'
NOT_ASKED_MARK = 'not asked'


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_enquiry(message):
    """The one enquiry id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (enquiry_id: FEQ-6401 or enquiry_id FEQ-6401), in the form as JSON ({"enquiry_id": "FEQ-6401"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no %s. Give the %s's id, for example FEQ-6401. %s" % (RECORD, RECORD, NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one %s, and it names %s. %s" % (RECORD, _and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_university"]["measures"]


def _sentences(case):
    return {s["id"]: s["text"] for s in case["added_by_the_university"]["sentences_to_read"]}


def checked_read(case, asked=""):
    """The read of the case, held to the enquiry asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_university"), dict):
        raise SystemExit("The read did not come back as one %s with its measures. %s" % (RECORD, NOTHING))
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the %s that was read is %s. %s" % (asked, RECORD, case["id"], NOTHING))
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
        elif not _plain(m["sentence"]) or not _plain(m["title"]):
            faults.append("%s has no sentence or no title" % m["item"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    items = [m["item"] for m in _measures(case)]
    if items != list(TOPICS):
        raise SystemExit("The read of %s does not agree with itself: the measures are %s and the topics are %s, each once, in "
                         "order. %s" % (case["id"], "; ".join(items) or "none", ", ".join(TOPICS), NOTHING))
    if worked["standing_by_item"] != {m["item"]: m["standing"] for m in _measures(case)}:
        raise SystemExit("The read of %s does not agree with itself: the standings by item are not the standings of the "
                         "measures. %s" % (case["id"], NOTHING))
    if [t.get("id") for t in worked["topics"]] != list(TOPICS):
        raise SystemExit("The read of %s does not agree with itself: the topics are not %s, each once, in order. %s"
                         % (case["id"], ", ".join(TOPICS), NOTHING))
    if not worked["sentences_to_read"]:
        raise SystemExit("The read of %s gives no sentence to read. %s" % (case["id"], NOTHING))
    return case


def prepare(case, asked=""):
    """Check the read, then build what the model is given: the enquiry's id, the topics with their ids, titles and
    words, and the sentences with their ids and the student's words. It is given nothing else: no amount, no date and
    no standing."""
    case = checked_read(case, asked)
    worked = case["added_by_the_university"]
    return {"enquiry_id": case["id"],
            "topics": [{"id": t["id"], "title": t["title"], "words": t.get("words", "")} for t in worked["topics"]],
            "sentences": [{"id": s["id"], "text": s["text"]} for s in worked["sentences_to_read"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "sentences" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("sentences"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of sentences. %s" % NOTHING)
    return answer


def _bare(words):
    """Copied words with the quote marks around them and an end mark taken off."""
    return _plain(words).strip('"').rstrip(".?!").strip()


def check_answer(case, answer):
    """Hold the model's answer to the sentences that were given: the enquiry is the one read, every sentence is given
    once and no other, each topic is one of the list, greeting or none, and the words are in the sentence, letter for
    letter. Any fault stops the run. Gives {sentence id: (topic, words)}."""
    case = checked_read(case)
    answer = parse_answer(answer)
    given = _sentences(case)
    faults, judged = [], {}
    if answer.get("enquiry_id") != case["id"]:
        faults.append("it names enquiry %s and the enquiry read is %s" % (answer.get("enquiry_id"), case["id"]))
    for item in answer["sentences"]:
        sid = item.get("sentence_id") if isinstance(item, dict) else None
        topic, words = (item.get("topic"), _bare(item.get("words"))) if isinstance(item, dict) else (None, "")
        if sid not in given:
            faults.append("it gives %s, which is not a sentence of the enquiry" % sid)
        elif sid in judged:
            faults.append("it gives %s twice" % sid)
        elif topic not in TOPICS + (GREETING, NO_TOPIC):
            faults.append('it gives %s the topic "%s", which is not one of: %s' % (sid, topic, ", ".join(TOPICS + (GREETING, NO_TOPIC))))
        elif len(words) < 3 or len(words) > QUOTE_LIMIT:
            faults.append("it quotes fewer than 3 or more than %d characters for %s" % (QUOTE_LIMIT, sid))
        elif words not in _plain(given[sid]):
            faults.append("it quotes words for %s that the sentence does not hold letter for letter" % sid)
        else:
            judged[sid] = (topic, words)
    left = [sid for sid in given if sid not in judged and not any(f for f in faults if sid in f)]
    if left:
        faults.append("it gives no topic for %s" % _and(left))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {sid: judged[sid] for sid in given}


def _quoted(case, sids):
    """The whole sentence that holds each quote, so that the row does not turn on the span the model chose."""
    given = _sentences(case)
    return "; ".join('%s "%s"' % (sid, _plain(given[sid])) for sid in sids)


def table_rows(case, judged):
    """One row for each topic, in the system's order. A topic the student asked about gives the sentences that ask it,
    whole, then the system's sentence, its source and its standing; a topic not asked gives one fixed line. Then one
    row for the sentences no topic fits, where there are any. A greeting has no row."""
    rows = []
    for m in _measures(case):
        sids = [sid for sid, (topic, _) in judged.items() if topic == m["item"]]
        item = _plain("%s %s" % (m["item"], m["title"]))
        if not sids:
            rows.append({"item": item, "what_the_records_show": NOT_ASKED_ROW, "source": "-", "mark": NOT_ASKED_MARK})
            continue
        rows.append({"item": item, "what_the_records_show": _plain("Asked in %s. %s" % (_quoted(case, sids), m["sentence"])),
                     "source": _plain("%s; %s" % (", ".join(sids), m["source"])), "mark": m["standing"]})
    none = [sid for sid, (topic, _) in judged.items() if topic == NO_TOPIC]
    if none:
        rows.append({"item": NO_TOPIC_ITEM, "what_the_records_show": _plain("%s. No topic of the records answers it." % _quoted(case, none)),
                     "source": ", ".join(none), "mark": NO_TOPIC_MARK})
    return rows


def proposal(rows):
    """The proposal: the first of the instructions' list whose mark a row holds, else the last."""
    marks = [r["mark"] for r in rows]
    for mark, words in PROPOSALS:
        if mark in marks:
            return words
    return OTHERWISE


def summary_lines(case, judged):
    """At most five lines; the Saved line is written once the system has said the draft was saved."""
    worked = case["added_by_the_university"]
    rows = table_rows(case, judged)
    lines = ["%s: %s." % (case["id"], "; ".join("%s %s" % (f["label"], f["value"]) for f in worked["facts"]))]
    asked = [r["item"] for r in rows if r["mark"] not in (NOT_ASKED_MARK, NO_TOPIC_MARK)]
    lines.append("Topics asked: %s." % "; ".join(asked) if asked else "The enquiry asks about no topic of the records.")
    said = ["%s %s" % (r["item"], r["mark"]) for r in rows if r["mark"] in OPEN_MARKS]
    lines.append("To look at: %s." % "; ".join(said) if said else ALL_CLEAR)
    settle = ["%s, %s" % (r["item"], SETTLE[r["mark"]]) for r in rows if r["mark"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case, judged):
    """The fields of save_finance_enquiry_reply, each given to the Tool step as its own argument."""
    case = _loaded(case)
    rows = table_rows(case, judged)
    return {"enquiry_id": case["id"], "rows": rows, "proposal": proposal(rows),
            "summary": "\n".join(summary_lines(case, judged)), "drafted_by": AUTHOR}


def render_reply(case, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The %s did not say that the %s of %s was saved. No reply was written. %s"
                         % (SYSTEM, DRAFT, case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved %s of %s, version %s, does not hold the %s that was built. No reply was written. Read "
                         "the drafts saved on the %s before relying on any of them." % (DRAFT, case["id"], draft["version"], DRAFT, RECORD))
    out = ["Summary"] + summary_lines(case, judged) + [
        "Saved: version %s of the %s is saved as a draft. %s" % (draft["version"], DRAFT, UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json answer.json          prints the body of the save
    # python step.py "Draft a reply to finance enquiry FEQ-6401."   prints the enquiry id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = json.load(open(sys.argv[1], encoding="utf-8"))
        answer = open(sys.argv[2], encoding="utf-8").read()
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_enquiry(" ".join(sys.argv[1:])))
