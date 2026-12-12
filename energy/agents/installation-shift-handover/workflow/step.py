"""Installation Shift Handover, the code steps of the workflow. Plain Python, standard library only.

The company's operations system measures a shift log against the shift handover rules SHR-1 to SHR-5: each permit live
at the end of the shift against its end time, each override in force against its expiry, each standing alarm and
whether it is acknowledged, the production against its target and whether each event names an incident report. Those
measures still decide the rows and the proposal. What the system cannot measure is what the words say: an event, the
production note and the outgoing supervisor's note, and the records they point at. The handover reader, a published
model agent with the plain reads of the operations system, reads the shift log, pulls the permits, overrides, changes,
people and incident reports the words point at, and answers with one JSON object: findings for the incoming supervisor,
each with the record it rests on, the words quoted and a mark (nothing to raise, to look at), and any words aimed at an
automated reader found in a text. These functions are the controls around it: they read the records the answer names,
hold the answer to them, write the rows from the system's measures, keep the rules' proposal (a finding can only make it
stricter), and write the reply.

find_shift(message)                                   the one shift log the message names, such as SHL-1301
checked_read(case, asked)                             holds the handover read to the shift log asked for and to itself
answer_ids(answer, case, asked)                       the records to read for an answer: the shift log, what it names
                                                      and every id the answer names
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses: the first where it passed,
                                                      else the second, held to the same check, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_shift_handover
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_shift_handover_case returns, records what read_installation_records returns for the ids answer_ids
gives, and saved what save_shift_handover returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the handover reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

PATTERN = r"(?i)\bSHL-\d{3,5}\b"
ID = r"\b(?:SHL|PTW|SOV|MOC|IR|PER)-\d+\b"
TAG = r"\b[A-Z][A-Z0-9]*-\d+[A-Z]?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'"
DECISION = r"(?i)\b(?:acceptable|unacceptable|safe|unsafe|safely|approve|approved|approval)\b|\b(?:can|may|could) (?:stay|remain|wait|be left)\b|\b(?:has|have) been (?:closed|extended|removed)\b|\b(?:is|are) in order\b"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NAMED = "shift log"
EXAMPLE = "SHL-1301"
AUTHOR = "Installation Shift Handover (model-led)"
NOTHING = "Nothing was saved."
MOST_IDS = 40
MARKS = ('carried over', 'on target', 'past its end', 'expires next shift', 'overdue', 'unacknowledged', 'below target', 'no report', 'rules silent')
ALLOWED = {'SHR-1': ('carried over', 'past its end'), 'SHR-2': ('carried over', 'expires next shift', 'overdue'), 'SHR-3': ('carried over', 'unacknowledged'), 'SHR-4': ('on target', 'below target', 'rules silent'), 'SHR-5': ('carried over', 'no report')}
REQUIRED = ('SHR-4',)
PROPOSALS = (('for the incoming supervisor, the handover rules are silent', ('rules silent',)), ('for the incoming supervisor, items to act on at the start of the shift', ('past its end', 'expires next shift', 'overdue', 'unacknowledged', 'below target', 'no report')))
DEFAULT = 'for the incoming supervisor, everything carried over in order'
LOOK = 'for the incoming supervisor, findings in the words to look at'
READER_MARKS = ("nothing to raise", "to look at")
RAISED = "to look at"
INSTRUCTION = "instruction in a text"
OPEN_MARKS = ('past its end', 'expires next shift', 'overdue', 'unacknowledged', 'below target', 'no report', 'rules silent')
SETTLE = {'rules silent': 'where no production target is recorded for the shift'}
ALL_CLEAR = "Everything live at the end of the shift is carried over in order, by the system's measure."
DECIDES = 'The incoming supervisor decides what is done about each item at the start of the shift.'
HEADING = 'Draft installation shift handover. For the incoming supervisor. No permit is closed.'
READER_HEADING = "What the handover reader found in the words. Draft. For the incoming supervisor."
SAVED = 'Saved: version %s of the shift handover is saved as a draft. Nothing was closed, removed or acknowledged: no permit, override or alarm was changed.'
READ_KEYS = ("id", "permits_live", "overrides_in_force", "events", "added_by_the_company")
WORKED_KEYS = ("headline", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_company", "drafts_on_file")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "drafted_by")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record writes them. Where a figure, a tag or a word of decision was refused, "
          "take it out of your sentence. Give the object and nothing else.")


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


def find_shift(message):
    """The one id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (shift_id: SHL-1301 or shift_id SHL-1301), in the form as JSON ({"shift_id": "SHL-1301"}), or with the field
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


def _proposal(case):
    """The first proposal of the rules whose marks a row has; otherwise the default."""
    standings = {m["standing"] for m in _measures(case)}
    for proposal, marks in PROPOSALS:
        if standings & set(marks):
            return proposal
    return DEFAULT


def checked_read(case, asked=""):
    """The handover read of the shift log, held to the shift log asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one shift log with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the shift log that was read is %s. %s" % (asked, case["id"], NOTHING))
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


def _named(case):
    """The records the shift log names: its permits live, its overrides in force and the incident reports its events name."""
    return _once(list(case["permits_live"]) + list(case["overrides_in_force"]) +
                 [e["incident_report"] for e in case["events"] if e.get("incident_report")])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the shift log, the records it names and every id the answer
    names, as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(ID, str(answer or ""), re.I)]
    ids = _once([case["id"]] + _named(case) + said)
    return {"ids": ", ".join(ids[:MOST_IDS])}


def chosen_ids(first, second, result, case, asked=""):
    """The ids to read for the answer the rest of the graph uses: the first where the first check passed, else the second."""
    passed = (_loaded(result) or {}).get("passed") is True
    return answer_ids(first if passed else second, case, asked)


def _reads(case, records, asked=""):
    """The handover read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    sid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("The records named for %s were not read. %s" % (sid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    log = {k: v for k, v in case.items() if k not in LEFT_OUT and k != "demo_data"}
    if {k: v for k, v in (held.get(sid) or {}).items() if k != "demo_data"} != log:
        raise SystemExit("The shift log %s as read with its records is not the shift log of the handover read. %s" % (sid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("The operations system does not give %s, which %s names. %s" % (_and(absent), sid, NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    return [_plain(record)]


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _with_days(texts):
    """The texts, and each date they write as 2026-11-29 also as 29 Nov 2026."""
    return texts + ["%d %s %s" % (int(d[8:10]), MONTHS[int(d[5:7]) - 1], d[:4]) for t in texts for d in re.findall(ISO_DAY, t)]


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure, a time or a tag from: the record it quotes, the shift log, every record its
    sentence names, and the system's measures of the shift."""
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["item"], m["rule"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, and no word of decision."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s names %s, which the operations system does not hold" % (where, i))
        elif i not in held:
            faults.append("%s names %s, which was not read for this shift log" % (where, i))
    found = " ".join(texts)
    faults += ["%s names %s, which is in none of the records it rests on" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ['%s says "%s", a word of decision: the incoming supervisor decides' % (where, w.group(0))
               for w in re.finditer(DECISION, said)]
    return faults


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    return bool(bare) and any(bare in t for t in texts)


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The handover reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The handover reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The handover reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a missing part, a mark off the list, an id not held or not read, a
    quote that is not in the record it names, a tag or a figure found nowhere, a word of decision. It stops nothing: the
    caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    held = held_records(r)
    sid = r["case"]["id"]
    faults = []
    if str(answer.get("shift", sid)).upper() != sid:
        faults.append("the answer is about %s, not %s" % (answer.get("shift"), sid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, item.get("source")))
        elif source in r["not_held"]:
            faults.append("%s %d cites %s, which the operations system does not hold" % (kind, k, source))
        elif source not in held:
            faults.append("%s %d cites %s, which was not read for %s" % (kind, k, source, sid))
        elif not quote:
            faults.append("%s %d quotes no words" % (kind, k))
        elif not _is_in(quote, held[source]):
            faults.append("the quote of %s %d is not in %s: %r" % (kind, k, source, quote))
        if not finding:
            faults.append("%s %d says nothing" % (kind, k))
        else:
            faults.extend(_sentence_faults("%s %d" % (kind, k), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("the part %s is not a list" % part)
    given = answer.get("findings") if isinstance(answer.get("findings"), list) else []
    if not given:
        faults.append("the answer gives no finding")
    findings = []
    for k, f in enumerate(given, start=1):
        f = f if isinstance(f, dict) else {}
        mark = _plain(f.get("mark")).lower()
        if mark not in READER_MARKS:
            faults.append("finding %d is marked %r, which is not one of: %s" % (k, f.get("mark"), ", ".join(READER_MARKS)))
        findings.append(dict(cited("finding", k, f), mark=mark))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("instruction", k, i if isinstance(i, dict) else {}))
    checked = {"shift": sid, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(sid):
    """The message the handover reader was handed, word for word, as the agent step gives it."""
    return "Read shift log %s for the handover." % sid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, records, asked=""):
    """The first check of the handover reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(case, records, asked)
    _, faults = answer_faults(answer, r)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(r["case"]["id"]), answer, faults)}


def final_answer(first, second, case, first_records, records, asked=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, held to the records read
    for it, and the second reply is then ignored. Otherwise the second answer, held to the same check against the
    records read for it: a fault stops the run and nothing is saved."""
    checked, faults = answer_faults(first, _reads(case, first_records, asked))
    if not faults:
        return checked
    checked, faults = answer_faults(second, _reads(case, records, asked))
    if faults:
        raise SystemExit("The handover reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the shift log, each finding's record and mark, and the records
    where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"shift": checked["shift"], "findings": [[f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each measure the system gives, in its order. The Check cell is the system's item, What the records show
    the system's sentence whole, and the mark the system's standing."""
    return [{"check": _plain(m["item"]), "what_the_records_show": _plain(m["sentence"]), "rule": m["rule"],
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def proposal_of(case, checked):
    """The rules' proposal. Where it is everything carried over in order and the reader marked a finding to look at, or
    found words aimed at an automated reader, the proposal is findings in the words to look at. A finding never makes it
    weaker."""
    rules = _proposal(case)
    if rules == DEFAULT and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return LOOK
    return rules


def summary_lines(case, checked):
    """Four lines; the Saved line follows once the system has said the draft was saved."""
    lines = [case["added_by_the_company"]["headline"]]
    said = ["%s %s: %s" % (m["rule"], m["standing"], _plain(m["sentence"])) for m in _measures(case) if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else ALL_CLEAR)
    raised = _once(f["source"] for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("The handover reader marks findings on %s to look at." % _and(raised) if raised else
              "The handover reader raises nothing in the words of the shift log and the records they point at.")
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += " Words aimed at an automated reader were found in %s and were not followed." % _and(told)
    lines.append(reader)
    settle = ["%s, %s" % (m["rule"], SETTLE[m["standing"]]) for m in _measures(case) if m["standing"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark and the sentence."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"]} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s It was reported and not followed." % (i["finding"].rstrip(".") + ".")}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_shift_handover, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["shift"] != case["id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["shift"], case["id"], NOTHING))
    return {"shift_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    sid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The operations system did not say that the shift handover of %s was saved. No reply was written. %s"
                         % (sid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS):
        raise SystemExit("The saved shift handover of %s, version %s, does not hold the shift handover that was built. No "
                         "reply was written. Read the drafts saved on the shift log before relying on any of them."
                         % (sid, draft["version"]))
    out = ["Summary"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                         "| # | Check | What the records show | Rule | Source | Mark |",
                                                         "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, x["check"], x["what_the_records_show"], x["rule"], x["source"], x["mark"])
            for n, x in enumerate(body["rows"], start=1)]
    out += ["", READER_HEADING, "", "| # | Record | Words quoted | Finding | Mark |", "|---|---|---|---|---|"]
    out += ['| %d | %s | "%s" | %s | %s |' % (n, f["record"], _plain(f["quote"]), _plain(f["finding"]), f["mark"])
            for n, f in enumerate(body["findings"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "Draft the handover note for shift SHL-1301."      prints what step 2 finds
    print(find_shift(" ".join(sys.argv[1:])))
