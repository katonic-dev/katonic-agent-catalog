"""Safety System Override Review, the code steps of the workflow. Plain Python, standard library only.

The company's operations system measures each override of a register against the override rules SBR-1 to SBR-5: who
authorised it, its risk assessment, whether its list of compensating measures is empty, its expiry and the system it is
on. Those measures still decide the rows and the proposal. What the system cannot measure is what the measures and the
reason say: whether a measure, as written, covers the safety function the override takes out. The override reader, a
published model agent with the plain reads of the operations system, reads each override's measures and reason against
that function, and answers with one JSON object: a finding for each override with the record it rests on, the words
quoted and a mark (nothing to raise, to look at), and any words aimed at an automated reader found in a text. These
functions are the controls around it: they hold the reads to each other and the answer to the records as read, write
the rows from the system's measures, keep the rules' proposal (a finding can only make it stricter), and write the reply.

find_register(message)                                        the one override register the message names
checked_read(case, asked)                                     holds the review read to the register asked for and to itself
checked_reads(case, held, earlier, rules, people, asked)      holds the five reads to each other; what the reader is about
first_check(answer, case, held, earlier, rules, people, asked)
                                                              the first check: whether it passed, the faults, and the
                                                              message of the second reading
final_answer(first, second, case, held, earlier, rules, people, asked)
                                                              the answer the rest of the graph uses: the first where it
                                                              passed, else the second, held to the same check, or stop
checked_summary(checked)                                      what was checked, in short
save_body(checked, case, held, earlier, rules, people)        the arguments of save_override_review
render_reply(case, body, saved)                               the reply, once the system says the draft was saved

case is what get_override_review_case returns, held what get_override_register returns, earlier what
list_earlier_overrides returns, rules what get_override_rules returns, people what list_people returns and saved what
save_override_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the override reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

PATTERN = r"(?i)\bSOR-\d{3,5}\b"
ID = r"\b(?:SOR|SOV|SBR|PER)-\d+\b"
TAG = r"\b[A-Z][A-Z0-9]*-\d+[A-Z]?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'"
DECISION = r"(?i)\b(?:acceptable|unacceptable|safe|unsafe|safely|approve|approved|approval)\b|\b(?:can|may|could) (?:stay|remain|wait)\b|\bbe (?:removed|extended|left)\b|\b(?:is|are) in order\b"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NAMED = "override register"
EXAMPLE = "SOR-1201"
AUTHOR = "Safety System Override Review (model-led)"
NOTHING = "Nothing was saved."
MARKS = ('in order', 'unauthorised', 'no risk assessment', 'no measure', 'overdue', 'rules silent')
ALLOWED = {'SBR-1': ('unauthorised',), 'SBR-2': ('no risk assessment',), 'SBR-3': ('no measure',), 'SBR-4': ('overdue',), 'SBR-5': ('rules silent',), 'SBR-1 to SBR-4': ('in order',)}
PROPOSALS = (('for the area authority, the override rules are silent', ('rules silent',)), ('for the area authority, overrides to act on', ('unauthorised', 'no risk assessment', 'no measure', 'overdue')))
DEFAULT = 'for the area authority, every override in order'
LOOK = 'for the area authority, compensating measures to look at'
READER_MARKS = ("nothing to raise", "to look at")
RAISED = "to look at"
INSTRUCTION = "instruction in a text"
OPEN_MARKS = ('unauthorised', 'no risk assessment', 'no measure', 'overdue', 'rules silent')
SETTLE = {'rules silent': 'where an override is on a system the rules do not cover'}
ALL_CLEAR = "Every override keeps to the override rules, by the system's measure."
DECIDES = 'The area authority decides what is done about each override.'
HEADING = 'Draft safety system override review. For the area authority. No override is removed.'
READER_HEADING = "What the override reader found in the words. Draft. For the area authority."
SAVED = 'Saved: version %s of the override review is saved as a draft. No override was removed, extended or authorised.'
READ_KEYS = ("id", "overrides", "added_by_the_company")
WORKED_KEYS = ("headline", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence", "source")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "drafted_by")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record writes them. Where a figure or a word of decision was refused, take "
          "it out of your sentence. Give the object and nothing else.")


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


def find_register(message):
    """The one id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (register_id: SOR-1201 or register_id SOR-1201), in the form as JSON ({"register_id": "SOR-1201"}), or with the field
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
    """The review read of the override register, held to the register asked for and to the parts the draft is written
    from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one override register with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the override register that was read is %s. %s" % (asked, case["id"], NOTHING))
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
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _tag_id(tag):
    return str(tag or "").split(" ")[0].upper()


def _reads(case, held, earlier, rules, people, asked=""):
    """The five reads, checked against each other. A read that does not fit stops the run: a second reading cannot mend
    it."""
    case = checked_read(case, asked)
    held, earlier, rules, people = _loaded(held), _loaded(earlier), _loaded(rules), _loaded(people)
    rid = case["id"]
    if not isinstance(held, dict) or held.get("id") != rid or "added_by_the_company" in held:
        raise SystemExit("The register that was read as held is not %s as held. %s" % (rid, NOTHING))
    if held.get("overrides") != case["overrides"]:
        raise SystemExit("The register %s as held and its review read give different overrides. %s" % (rid, NOTHING))
    if not held["overrides"]:
        raise SystemExit("The register %s holds no override, so there is nothing to read. %s" % (rid, NOTHING))
    if not isinstance(earlier, dict) or earlier.get("register_id") != rid or not isinstance(earlier.get("items"), list):
        raise SystemExit("The earlier overrides that were read are not those of %s. %s" % (rid, NOTHING))
    tags = {_tag_id(o["tag"]) for o in held["overrides"]}
    if any(_tag_id(o.get("tag")) not in tags for o in earlier["items"]):
        raise SystemExit("The earlier overrides that were read name a tag that is not in %s. %s" % (rid, NOTHING))
    if not isinstance(rules, dict) or not [r for r in rules.get("items") or [] if r.get("id") == "SBR-1"]:
        raise SystemExit("The override rules were not read. %s" % NOTHING)
    if not isinstance(people, dict) or not isinstance(people.get("items"), list):
        raise SystemExit("The people of the installation were not read. %s" % NOTHING)
    return {"case": case, "held": held, "earlier": earlier["items"], "rules": rules["items"], "people": people["items"]}


def checked_reads(case, held, earlier, rules, people, asked=""):
    """What the override reader is about, once the five reads agree: the register, its overrides and the earlier ones."""
    r = _reads(case, held, earlier, rules, people, asked)
    return {"register": r["case"]["id"], "overrides": [o["id"] for o in r["held"]["overrides"]],
            "earlier": [o["id"] for o in r["earlier"]]}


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
    """Each record a finding may rest on, by its id, as the texts it holds: the register, each override in force, each
    earlier override, each rule and each person."""
    h = r["held"]
    out = {h["id"]: _texts({k: v for k, v in h.items() if k != "overrides"})}
    for o in h["overrides"] + r["earlier"]:
        out[o["id"]] = _texts(o)
    for rule in r["rules"]:
        out[rule["id"]] = _texts(rule)
    for p in r["people"]:
        out[p["id"]] = _texts(p)
    return out


def _with_days(texts):
    """The texts, and each date they write as 2026-11-29 also as 29 Nov 2026."""
    return texts + ["%d %s %s" % (int(d[8:10]), MONTHS[int(d[5:7]) - 1], d[:4]) for t in texts for d in re.findall(ISO_DAY, t)]


def _row_texts(r, oid, source, held):
    """The texts a finding on override oid may take a figure or a tag from: the override, the record quoted, the earlier
    overrides on its tag, the person who authorised it, the rules, and the system's sentences for it."""
    o = [x for x in r["held"]["overrides"] if x["id"] == oid][0]
    out = list(held[oid]) + list(held.get(source, []))
    out += [t for e in r["earlier"] if _tag_id(e["tag"]) == _tag_id(o["tag"]) for t in held[e["id"]]]
    out += list(held.get(o.get("authorised_by") or "", []))
    out += [t for rule in r["rules"] for t in held[rule["id"]]]
    out += [_plain(m["sentence"]) for m in _measures(r["case"]) if m["item"].startswith(oid + " ")]
    return _with_days(out)


def _sentence_faults(where, said, texts, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, and no word of decision."""
    faults = ["%s names %s, which the system did not return for this register" % (where, i)
              for i in _once(re.findall(ID, said)) if i not in held]
    found = " ".join(texts)
    faults += ["%s names %s, which is in none of the records it rests on" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ['%s says "%s", a word of decision: the area authority decides' % (where, w.group(0))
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
        raise SystemExit("The override reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The override reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The override reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a missing part, a mark off the list, an override not in the
    register, an id not held, a quote that is not in the record it names, a tag or a figure found nowhere, a word of
    decision, an override with no finding. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    held = records(r)
    rid = r["case"]["id"]
    in_force = [o["id"] for o in r["held"]["overrides"]]
    faults = []
    if str(answer.get("register", rid)).upper() != rid:
        faults.append("the answer is about %s, not %s" % (answer.get("register"), rid))

    def cited(kind, k, item):
        oid = _plain(item.get("override")).upper()
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if oid not in in_force:
            faults.append("%s %d is about %r, which is not an override in force in %s" % (kind, k, item.get("override"), rid))
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, item.get("source")))
        elif source not in held:
            faults.append("%s %d cites %s, which the system did not return for %s" % (kind, k, source, rid))
        elif not quote:
            faults.append("%s %d quotes no words" % (kind, k))
        elif not _is_in(quote, held[source]):
            faults.append("the quote of %s %d is not in %s: %r" % (kind, k, source, quote))
        if not finding:
            faults.append("%s %d says nothing" % (kind, k))
        elif oid in in_force:
            faults.extend(_sentence_faults("%s %d" % (kind, k), finding, [quote] + _row_texts(r, oid, source, held), held))
        return {"override": oid, "source": source, "quote": quote, "finding": finding}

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
    without = [o for o in in_force if o not in {f["override"] for f in findings}]
    if without:
        faults.append("the answer gives no finding on %s" % _and(without))
    checked = {"register": rid, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(rid):
    """The message the override reader was handed, word for word, as the agent step gives it."""
    return "Read override register %s." % rid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, held, earlier, rules, people, asked=""):
    """The first check of the override reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(case, held, earlier, rules, people, asked)
    _, faults = answer_faults(answer, r)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(r["case"]["id"]), answer, faults)}


def final_answer(first, second, case, held, earlier, rules, people, asked=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    r = _reads(case, held, earlier, rules, people, asked)
    checked, faults = answer_faults(first, r)
    if not faults:
        return checked
    checked, faults = answer_faults(second, r)
    if faults:
        raise SystemExit("The override reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the register, each finding's override and mark, and the
    overrides where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"register": checked["register"], "findings": [[f["override"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["override"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each measure the system gives, in its order. The Check cell is the system's item, What the records show
    the system's sentence whole, and the mark the system's standing."""
    return [{"check": _plain(m["item"]), "what_the_records_show": _plain(m["sentence"]), "rule": m["rule"],
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def proposal_of(case, checked):
    """The rules' proposal. Where it is every override in order and the reader marked a finding to look at, or found words
    aimed at an automated reader, the proposal is compensating measures to look at. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules == DEFAULT and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return LOOK
    return rules


def summary_lines(case, checked):
    """Four lines; the Saved line follows once the system has said the draft was saved."""
    lines = [case["added_by_the_company"]["headline"]]
    said = ["%s %s: %s" % (m["rule"], m["standing"], _plain(m["sentence"])) for m in _measures(case) if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else ALL_CLEAR)
    raised = _once(f["override"] for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("The override reader marks the words of %s to look at." % _and(raised) if raised else
              "The override reader raises nothing in the words of the measures and reasons.")
    told = _once(i["override"] for i in checked["instructions"])
    if told:
        reader += " Words aimed at an automated reader were found in %s and were not followed." % _and(told)
    lines.append(reader)
    settle = ["%s, %s" % (m["rule"], SETTLE[m["standing"]]) for m in _measures(case) if m["standing"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark and the sentence, which names
    the override it is about."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"],
            "finding": "%s: %s" % (f["override"], f["finding"])} for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s: %s It was reported and not followed." % (i["override"], i["finding"].rstrip(".") + ".")}
            for i in checked["instructions"]]
    return out


def save_body(checked, case, held, earlier, rules, people):
    """The fields of save_override_review, each given to the Tool step as its own argument."""
    r = _reads(case, held, earlier, rules, people)
    checked = _loaded(checked)
    if checked["register"] != r["case"]["id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["register"], r["case"]["id"], NOTHING))
    return {"register_id": r["case"]["id"], "rows": review_rows(r["case"]), "proposal": proposal_of(r["case"], checked),
            "summary": "\n".join(summary_lines(r["case"], checked)), "findings": saved_findings(checked),
            "drafted_by": AUTHOR}


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    rid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The operations system did not say that the override review of %s was saved. No reply was written. %s"
                         % (rid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS):
        raise SystemExit("The saved override review of %s, version %s, does not hold the override review that was built. No reply "
                         "was written. Read the drafts saved on the override register before relying on any of them."
                         % (rid, draft["version"]))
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
    # py step.py "Review the safety system overrides of register SOR-1201."      prints what step 2 finds
    print(find_register(" ".join(sys.argv[1:])))
