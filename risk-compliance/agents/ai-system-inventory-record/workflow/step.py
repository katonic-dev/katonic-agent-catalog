"""AI System Inventory Record, the code steps of the workflow. Plain Python, standard library only.

The privacy system does the whole of this job but the picking. The first read gives the passages of the sources; a
model picks; the second read measures each pick, checks the owner, the data and the vendor against the records, and
gives one measure for each rule RX-AN-1 to RX-AN-4 with its title, a standing in the words of the marks, a sentence
and a source. So code writes every row.

find_found(message)             the one AI system found id the message names, such as RXAD-9201
checked_question(question, asked)  holds the read of the question to the AI system found asked for and to its closed lists
question_text(question)         the question as the model step is given it: JSON text, and nothing else
answer_of(reply)                the model's answer as JSON text for the second read, or a stop
checked_read(case, asked)       holds the read to the AI system found asked for and to the parts the reply is written from, or stops
table_rows(case)                the rows of the table, one for each measure of the system, in its order
save_body(case)                 the body of save_inventory_record: the AI system found id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_inventory_record_review returns and saved what save_inventory_record returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bRXAD-\\d+\\b'
AUTHOR = 'AI System Inventory Record (workflow form)'
NOTHING = 'Nothing was saved.'
MARKS = ('proposed', 'check the words', 'not a choice', 'none found', 'owner unknown', 'no processing record', 'no vendor record')
RULES = ('RX-AN-1', 'RX-AN-2', 'RX-AN-3', 'RX-AN-4')
ALLOWED = {'RX-AN-1': ('proposed', 'check the words', 'not a choice', 'none found'), 'RX-AN-2': ('proposed', 'check the words', 'not a choice', 'none found', 'owner unknown'), 'RX-AN-3': ('proposed', 'check the words', 'not a choice', 'none found', 'no processing record'), 'RX-AN-4': ('proposed', 'check the words', 'not a choice', 'none found', 'no vendor record')}
OPEN_MARKS = ('check the words', 'not a choice', 'none found', 'owner unknown', 'no processing record', 'no vendor record')
SETTLE = {'check the words': 'check the words it rests on', 'not a choice': 'write the record by hand', 'none found': 'ask the business unit', 'owner unknown': 'find who runs the system', 'no processing record': 'ask the data protection officer', 'no vendor record': 'start a third-party intake'}
PROPOSALS = (('not a choice', 'for the AI governance lead, a pick is missing or not one of the passages: write the record by hand'), ('check the words', 'for the AI governance lead, check the words a pick rests on, then the record'), ('owner unknown', 'for the AI governance lead, the owner named is not in the register: find who runs the system'), ('no processing record', 'for the AI governance lead, the system uses personal data with no processing record: ask the data protection officer'), ('no vendor record', 'for the AI governance lead, the vendor is not in the third-party register: start a third-party intake'), ('none found', 'for the AI governance lead, the sources give no passage for a field: ask the business unit'))
OTHERWISE = 'for the AI governance lead, every field has a source: read the record and accept it into the inventory'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
ALL_CLEAR = 'Every field has a source, the owner is in the register, the data is covered and the vendor is known.'
DECIDES = 'The AI governance lead reads the record, settles any field marked, and accepts it into the inventory. This draft writes nothing in the inventory.'
UNCHANGED = 'The AI inventory is unchanged; no record is accepted.'
HEADING = 'Draft inventory record. For the AI governance lead. Not accepted.'
PICKED = ('purpose', 'owner', 'data', 'vendor')
COLUMNS = ('Field', 'What the sources show')


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_found(message):
    """The one AI system found id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (found_id: RXAD-9201 or found_id RXAD-9201), in the form as JSON ({"found_id": "RXAD-9201"}), with
    the field again after it, or in the message of an arrival. An id given twice counts once. No id, or two different
    ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no AI system found. Give the AI system found's id, for example RXAD-9201. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one AI system found, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def checked_question(question, asked=""):
    """The read of the question, held to the AI system found asked for and to the closed lists the model picks from, one for
    each part the workflow asks for, in order, each with what is asked and its choices."""
    question = _loaded(question)
    if not isinstance(question, dict) or not question.get("id") or not isinstance(question.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one AI system found with its question. %s" % NOTHING)
    if asked and question["id"] != asked:
        raise SystemExit("The message names %s and the AI system found that was read is %s. %s" % (asked, question["id"], NOTHING))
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
    """The read of the case, held to the AI system found asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one AI system found with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the AI system found that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The fields of save_inventory_record, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"found_id": case["id"], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The privacy system did not say that the inventory record of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved inventory record of %s, version %s, does not hold the inventory record that was built. No reply "
                         "was written. Read the drafts saved on the AI system found before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the inventory record is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "Draft the inventory record for RXAD-9201."   prints the AI system found id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_found(" ".join(sys.argv[1:])))
