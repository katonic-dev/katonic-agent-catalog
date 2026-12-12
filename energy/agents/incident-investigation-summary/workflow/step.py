"""Incident Investigation Summary, the code steps of the workflow. Plain Python, standard library only.

The company's HSE system measures an incident against the investigation rules IS-1 to IS-5: the timeline, who involved
has given no statement, how far apart the statements put the key event, each action's owner and due date, and the
regulator's notification date. What it cannot do is read what people wrote: the report's entries, the witness statements
and the actions, beside each other and beside the records around the incident. The incident reader, a published model
agent with the plain reads of the HSE system, reads them and answers with one JSON object: its account of the incident in
its own words, each finding with the record it rests on, the words quoted and a mark, and questions for the investigation
lead. These functions are the controls around it: they hold the reads to each other and the answer to the records as
read, write the rule rows from the system's measures, choose the proposal by the rules and by a fixed rule on the
findings, and write the reply. Every date, day count and deadline is the system's.

find_incident(message)                                     the one incident the message names, such as IR-9101
checked_read(case, asked)                                  holds the rules read to the incident asked for, or stops
first_check(answer, case, incident, related, asked)        the first check: whether it passed, the faults, and the
                                                           message of the second reading
final_answer(first, second, case, incident, related, asked)
                                                           the answer the rest of the graph uses: the first where it
                                                           passed, else the second, held to the same check, or stop
save_body(checked, case, incident, related)                the arguments of save_investigation_summary, with the lines
                                                           of the reply
render_reply(case, body, saved)                            the reply, once the system says the draft was saved

case is what get_investigation_summary_case returns, incident what read_incident returns, related what
list_incident_related_records returns and saved what save_investigation_summary returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the incident reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

PATTERN = r"(?i)\bIR-\d{3,5}\b"
NAMED = "incident"
EXAMPLE = "IR-9101"
AUTHOR = "Incident Investigation Summary (model-led)"
NOTHING = "Nothing was saved."
ID_FIELD = "incident_id"
ID = r"\b(?:IR|STM|ACT|PER|MOC|SOV|SOR|PTW|AST|TRA|ISC)-\d{4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)"
QUOTE_ENDS = " .,;:!?\"'"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MARKS = ('recorded', 'complete', 'missing', 'met', 'disagree', 'overdue', 'does not apply', 'rules silent')
ALLOWED = {'IS-1': ('recorded',), 'IS-2': ('complete', 'missing'), 'IS-3': ('met', 'disagree', 'does not apply'), 'IS-4': ('met', 'overdue', 'missing'), 'IS-5': ('met', 'overdue', 'missing', 'does not apply', 'rules silent')}
REQUIRED = ('IS-1', 'IS-2', 'IS-3', 'IS-5')
PROPOSALS = (('for the investigation lead, the classification is silent', ('rules silent',)), ('for the investigation lead, statements disagree', ('disagree',)), ('for the investigation lead, open points to close', ('missing', 'overdue')))
DEFAULT = 'for the investigation lead, ready to review'
LOOK = "for the investigation lead, findings of the reading to look at"
FINDING_MARKS = ("accounts differ", "no action covers it", "missing from the record", "instruction in a text", "nothing to raise")
QUIET = "nothing to raise"
INSTRUCTION = "instruction in a text"
OPEN_MARKS = ('missing', 'disagree', 'overdue', 'rules silent')
SETTLE = {'rules silent': "where the classification does not cover the incident's type", 'disagree': 'which time the investigation takes'}
ALL_CLEAR = "Every statement is in, the statements agree on the time, every action is on time and the notification is in order, by the system's measure."
DECIDES = 'The investigation lead decides the findings and whether the investigation is closed.'
HEADING = 'Draft investigation summary. For the investigation lead. Not closed.'
FOUND_HEADING = "What the reading found. Draft. Not decided."
SAVED = 'Saved: version %s of the investigation summary is saved as a draft. The incident is unchanged, the investigation is not closed and nothing was sent to the regulator.'
READ_KEYS = ("id", "added_by_the_company")
WORKED_KEYS = ("headline", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence", "source")
INCIDENT_KEYS = ("id", "title", "report_entries", "statements", "actions", "people_involved", "asset_id")
RELATED_KEYS = ("incident_id", "people", "changes", "override_registers")
# Words that state a decision the investigation lead makes: a cause as settled, blame, or an investigation closed.
DECISION = (r"(?i)\b(?:the (?:root )?cause (?:is|was)|(?:is|was|were) caused by|(?:is|was|are|were) to blame|at fault|"
            r"(?:investigation|report|incident) (?:is|was|has been|is now|can be) closed)\b")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record writes them. Where a figure was refused, take it out of your "
          "sentence. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _once(ids):
    """The ids in their order, each once."""
    out = []
    for i in ids:
        if i not in out:
            out.append(i)
    return out


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def when(stamp):
    """2026-11-22 as 22 Nov 2026."""
    stamp = str(stamp)
    return "%d %s %s" % (int(stamp[8:10]), MONTHS[int(stamp[5:7]) - 1], stamp[:4])


def find_incident(message):
    """The one id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (incident_id: IR-9101 or incident_id IR-9101), in the form as JSON ({"incident_id": "IR-9101"}), or with the field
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


def _measures(case):
    return case["added_by_the_company"]["rule_measures"]


def checked_read(case, asked=""):
    """The read of the incident with every rule measured, held to the incident asked for and to the parts the draft is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one incident with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the incident that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    """The first proposal of the rules whose marks a row has; otherwise the last one."""
    standings = {m["standing"] for m in _measures(case)}
    for proposal, marks in PROPOSALS:
        if standings & set(marks):
            return proposal
    return DEFAULT


def _reads(case, incident, related, asked=""):
    """The three reads, held to the incident asked for and to each other. A read that does not fit stops the run: a
    second reading cannot mend it."""
    case = checked_read(case, asked)
    incident, related = _loaded(incident), _loaded(related)
    iid = case["id"]
    if not isinstance(incident, dict) or incident.get("id") != iid or [k for k in INCIDENT_KEYS if k not in incident]:
        raise SystemExit("The incident as written that was read is not %s whole. %s" % (iid, NOTHING))
    if "key_time" in json.dumps(incident) or "added_by_the_company" in incident:
        raise SystemExit("The incident as written of %s holds what the system worked out, and the reader is not to be "
                         "given it. %s" % (iid, NOTHING))
    if [s["statement"] for s in incident["statements"]] != [s["statement"] for s in case["statements"]] or \
            [a["action"] for a in incident["actions"]] != [a["action"] for a in case["actions"]]:
        raise SystemExit("The incident as written and the incident measured hold different statements or actions. %s" % NOTHING)
    if not isinstance(related, dict) or related.get("incident_id") != iid or [k for k in RELATED_KEYS if k not in related]:
        raise SystemExit("The records around the incident that were read are not those of %s. %s" % (iid, NOTHING))
    return {"case": case, "incident": incident, "related": related}


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    return [_plain(record)]


def records(r):
    """Each record a finding may rest on, by its id, as the texts it holds: the incident as written (with its entries,
    statements and actions), each statement, each action, each person named, the permit named, each change on the same
    asset, each override register and each override in force."""
    i, rel = r["incident"], r["related"]
    out = {}

    def add(rid, record):
        out.setdefault(rid, []).extend(_texts(record))

    add(i["id"], {k: v for k, v in i.items() if k != "demo_data"})
    for s in i["statements"]:
        add(s["statement"], s)
    for a in i["actions"]:
        add(a["action"], a)
    for p in rel.get("people") or []:
        add(p["id"], p)
    if rel.get("permit"):
        add(rel["permit"]["id"], rel["permit"])
    for c in rel.get("changes") or []:
        add(c["id"], c)
    for g in rel.get("override_registers") or []:
        add(g["id"], {k: v for k, v in g.items() if k != "overrides"})
        for o in g.get("overrides") or []:
            add(o["id"], o)
    return out


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    return bool(bare) and any(bare in t for t in texts)


def _with_days(texts):
    """The texts, and each date they write as 2026-11-22 also as 22 Nov 2026."""
    return texts + [when(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _figure_faults(where_said, said, where):
    """Each figure of a sentence of the model's own that is in none of the texts given."""
    said = re.sub(ID, " ", said)
    found = " ".join(_with_days(where))
    return ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where_said, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def _id_faults(where_said, said, known):
    return ["%s names %s, which the system did not return for this incident" % (where_said, i)
            for i in _once(re.findall(ID, said)) if i not in known]


def _decision_faults(where_said, said):
    return ["%s states a decision of the investigation lead: %r" % (where_said, m.group(0)) for m in re.finditer(DECISION, said)]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The incident reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The incident reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The incident reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def answer_faults(answer, r):
    """The agent's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a missing part, a mark off the list, an id that is not well formed
    or not held, a quote that is not in the record it names, a figure found nowhere, a decision stated. It stops nothing:
    the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    held = records(r)
    everything = [t for texts in held.values() for t in texts]
    known = set(held) | set(re.findall(ID, " ".join(everything)))
    iid = r["incident"]["id"]
    faults = []
    if str(answer.get("incident", iid)).upper() != iid:
        faults.append("the answer is about %s, not %s" % (answer.get("incident"), iid))
    account = _plain(answer.get("account"))
    if not account:
        faults.append("the answer gives no account of the incident")
    faults += _id_faults("the account", account, known) + _figure_faults("the account", account, everything)
    faults += _decision_faults("the account", account)
    given = answer.get("findings")
    if not isinstance(given, list) or not given:
        faults.append("the answer gives no finding")
        given = given if isinstance(given, list) else []
    findings = []
    for k, f in enumerate(given, start=1):
        f = f if isinstance(f, dict) else {}
        mark = _plain(f.get("mark")).lower()
        source = _plain(f.get("record")).upper()
        quote, finding = _plain(f.get("quote")), _plain(f.get("finding"))
        if mark not in FINDING_MARKS:
            faults.append("finding %d is marked %r, which is not on the list" % (k, f.get("mark")))
        if not re.fullmatch(ID, source):
            faults.append("finding %d cites %r, which is not a well formed id" % (k, f.get("record")))
        elif source not in held:
            faults.append("finding %d cites %s, which the system did not return for %s" % (k, source, iid))
        elif not quote:
            faults.append("finding %d quotes no words" % k)
        elif not _is_in(quote, held[source]):
            faults.append("the quote of finding %d is not in %s: %r" % (k, source, quote))
        if not finding:
            faults.append("finding %d says nothing" % k)
        else:
            faults += _id_faults("finding %d" % k, finding, known) + _decision_faults("finding %d" % k, finding)
            if source in held:
                faults += _figure_faults("finding %d" % k, finding, [quote] + held[source])
        findings.append({"record": source, "quote": quote, "mark": mark, "finding": finding})
    if "questions" in answer and not isinstance(answer["questions"], list):
        faults.append("the part questions is not a list")
    questions = [_plain(q) for q in answer.get("questions") or [] if isinstance(answer.get("questions"), list)]
    if any(not q for q in questions):
        faults.append("a question is empty")
    for k, q in enumerate(questions, start=1):
        faults += _id_faults("question %d" % k, q, known) + _figure_faults("question %d" % k, q, everything)
        faults += _decision_faults("question %d" % k, q)
    checked = {"incident": iid, "account": account, "findings": findings, "questions": [q for q in questions if q]}
    return checked, faults


def task_line(iid):
    """The message the incident reader was handed, word for word, as the agent step gives it."""
    return "Read incident %s." % iid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, incident, related, asked=""):
    """The first check of the incident reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(case, incident, related, asked)
    _, faults = answer_faults(answer, r)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(r["case"]["id"]), answer, faults)}


def final_answer(first, second, case, incident, related, asked=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    r = _reads(case, incident, related, asked)
    checked, faults = answer_faults(first, r)
    if not faults:
        return checked
    checked, faults = answer_faults(second, r)
    if faults:
        raise SystemExit("The incident reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def review_rows(case):
    """One row for each measure the system gives, in its order. The Check cell is the system's item, What the records show
    the system's sentence whole, and the mark the system's standing."""
    return [{"check": _plain(m["item"]), "what_the_records_show": _plain(m["sentence"]), "rule": m["rule"],
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def _to_look_at(checked):
    return [f for f in checked["findings"] if f["mark"] != QUIET]


def proposal(case, checked):
    """The proposal: the rules' proposal, made stricter by the reading and never weaker. Where the rules give ready to
    review and a finding of the reading is marked anything but nothing to raise, the draft is not ready to review."""
    given = _proposal(case)
    return LOOK if given == DEFAULT and _to_look_at(checked) else given


def saved_findings(checked):
    """The findings as saved: an instruction found in a text says that it was not followed."""
    return [dict(f, finding=f["finding"].rstrip(".") + ". It was reported and not followed.") if f["mark"] == INSTRUCTION
            else dict(f) for f in checked["findings"]]


def summary_lines(case, checked):
    """At most four lines; the Saved line follows once the system has said the draft was saved."""
    lines = [case["added_by_the_company"]["headline"]]
    said = ["%s %s: %s" % (m["rule"], m["standing"], _plain(m["sentence"])) for m in _measures(case) if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else ALL_CLEAR)
    look = _to_look_at(checked)
    if look:
        groups = []
        for mark in FINDING_MARKS:
            ids = _once(f["record"] for f in look if f["mark"] == mark)
            if ids:
                groups.append("%s (%s)" % (mark, _and(ids)))
        reading = "The reading raises: %s." % "; ".join(groups)
    else:
        reading = "The reading raises nothing beyond the rules; it quoted %s." % _and(_once(f["record"] for f in checked["findings"]))
    told = _once(f["record"] for f in look if f["mark"] == INSTRUCTION)
    if told:
        reading += " Words aimed at an automated reader in %s were not followed." % _and(told)
    lines.append(reading)
    settle = ["%s, %s" % (m["rule"], SETTLE[m["standing"]]) for m in _measures(case) if m["standing"] in SETTLE]
    if look:
        settle.append("the findings of the reading")
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def _summary(case, checked):
    """The summary saved with the draft: the lines, the reader's account and its questions."""
    parts = ["\n".join(summary_lines(case, checked)), "The reader's account: " + checked["account"]]
    if checked["questions"]:
        parts.append("Questions for the investigation lead: " + " ".join(q if q[-1:] in ".?!" else q + "?" for q in checked["questions"]))
    return "\n\n".join(parts)


def save_body(checked, case, incident, related):
    """The fields of save_investigation_summary, each given to the Tool step as its own argument, and the lines the reply
    is written from."""
    r = _reads(case, incident, related)
    checked = _loaded(checked)
    if checked["incident"] != r["case"]["id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["incident"], r["case"]["id"], NOTHING))
    return {ID_FIELD: r["case"]["id"], "rows": review_rows(r["case"]), "proposal": proposal(r["case"], checked),
            "summary": _summary(r["case"], checked), "findings": saved_findings(checked), "drafted_by": AUTHOR,
            "lines": summary_lines(r["case"], checked), "account": checked["account"], "questions": checked["questions"]}


SAVED_KEYS = ("rows", "proposal", "summary", "findings", "drafted_by")


def render_reply(case, body, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The hse system did not say that the investigation summary of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS):
        raise SystemExit("The saved investigation summary of %s, version %s, does not hold the investigation summary that was built. No reply was written. "
                         "Read the drafts saved on the incident before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + body["lines"] + [SAVED % draft["version"], "", HEADING, "",
                                         "| # | Check | What the records show | Rule | Source | Mark |",
                                         "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, x["check"], x["what_the_records_show"], x["rule"], x["source"], x["mark"])
            for n, x in enumerate(body["rows"], start=1)]
    out += ["", FOUND_HEADING, "", "| # | Record | Words quoted | Mark | Finding |", "|---|---|---|---|---|"]
    out += ['| %d | %s | "%s" | %s | %s |' % (n, f["record"], f["quote"], f["mark"], f["finding"])
            for n, f in enumerate(body["findings"], start=1)]
    out += ["", "The reader's account: " + body["account"]]
    if body["questions"]:
        out += ["", "Questions for the investigation lead: " + " ".join(q if q[-1:] in ".?!" else q + "?" for q in body["questions"])]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "Summarise incident IR-9101."      prints what step 2 finds
    print(find_incident(" ".join(sys.argv[1:])))
