"""Medication Reconciliation Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system measures a medicines reconciliation against the rules MR-1 to MR-4: each medicine
of the admission list against the current chart, and each medicine only on the chart against the changes a prescriber
recorded, as same, explained, difference or cannot tell. Those measures still decide the rows and the proposal. What the
system cannot measure is what the documents say: the letter from the patient's practice or the summary care record
print, and the note of the medicines interview with the patient or a carer. The medicines reader, a published model
agent with the plain reads of the inpatient system, reads each document against the admission list, the chart and the
prescriber's reasons, pulls the patient and the practitioners the case names, and answers with one JSON object: findings
for the pharmacist, each about one medicine, with the record it rests on, the words quoted and a mark (nothing to raise,
to look at), and any words aimed at an automated reader found in a document. These functions are the controls around
it: they read the records the answer names, hold the answer to them, make sure every document and every prescriber's
reason is quoted and every item of the system's cross-list is raised, write the rows from the system's measures, keep
the rules' proposal (a finding can only make it stricter) and write the reply.

find_reconciliation(message)                          the one reconciliation the message names, such as MRC-5101
checked_read(case, asked)                             holds the check read to the reconciliation asked for and to itself
answer_ids(answer, case, asked)                       the records to read for an answer: the patient, the practitioners
                                                      the case names and every id of a record the answer names
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses: the first where it passed,
                                                      else the second, held to the same check, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_medicines_reconciliation_check
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_medicines_reconciliation_check returns, records what read_ward_records returns for the ids answer_ids
gives, and saved what save_medicines_reconciliation_check returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the medicines reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

RECONCILIATION = r"(?i)\bMRC-\d+\b(?!-\d)"
ID = r"\b(?:MRC|MRD|PAT|PRC|ENC)-\d+\b"
READ_BY_ID = r"\b(?:PAT|PRC|ENC)-\d+\b"
TAG = r"\b[A-Z][A-Z0-9]*-\d+[A-Z]?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
FREQUENCY = r"(?i)\b(?:once|twice|three times|four times|five times|six times) (?:a|each|every) (?:day|week)\b"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'"
DECISION = r"(?i)\b(?:acceptable|unacceptable|safe|unsafe|safely|approve|approved|approval|recommend|recommends|recommended|advise|advised|prescribe|prescribes|resolved)\b|\b(?:the )?(?:right|correct|wrong) dose\b|\b(?:is|are) (?:right|correct|wrong)\b|\b(?:can|may|could) (?:stay|remain|wait|continue|be left)\b|\b(?:is|are) in order\b|\b(?:should|must|needs? to|ought to) (?:be )?(?:give|given|start|started|restart|restarted|continue|continued|stop|stopped|increase|increased|reduce|reduced|withhold|withheld|change|changed|add|added|prescribe|prescribed)\b"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
AUTHOR = "Medication Reconciliation Check (model-led)"
NOTHING = "Nothing was saved."
MOST_IDS = 40
MARKS = ("same", "explained", "difference", "cannot tell")
DIFFERENCES = "for the pharmacist, differences to resolve"
CANNOT_SETTLE = "for the pharmacist, a medicine the records cannot settle"
NO_DIFFERENCE = "for the pharmacist, no difference to resolve"
LOOK = "for the pharmacist, findings in the documents to look at"
READER_MARKS = ("nothing to raise", "to look at")
RAISED = "to look at"
INSTRUCTION = "instruction in a text"
NO_MEDICINE = "none"
READ_KEYS = ("id", "patient_id", "ward_id", "list_source", "admission_list", "chart", "chart_changes", "source_documents",
             "added_by_the_organisation")
WORKED_KEYS = ("heading", "patient", "rows", "standing_by_item", "cross_list")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
CROSS_KEYS = ("item", "why", "source", "sentence")
DOCUMENT_KEYS = ("id", "kind", "written_by", "written_at", "text")
LEFT_OUT = ("added_by_the_organisation", "drafts_on_file", "demo_data")
SAVED_KEYS = ("rows", "proposal", "summary", "findings", "drafted_by")
NO_DIFFERENCE_LINE = "Every medicine is the same or explained, by the system's measure."
DECIDES_DIFFERENCE = "The pharmacist resolves each difference with the prescriber."
DECIDES_CANNOT = "The pharmacist confirms each medicine the records cannot settle."
DECIDES_LOOK = "The pharmacist reads each finding to look at against the documents and takes it up with the prescriber."
DECIDES_NONE = "The pharmacist signs off the reconciliation."
HEADING = "Draft medication reconciliation check. For the pharmacist. Not issued."
FINDINGS_HEADING = "Findings in the documents, for the pharmacist to look at with the prescriber"
SAVED = "Saved: version %s of the reconciliation check is saved as a draft. The chart is unchanged."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record writes them. Where a document or a prescriber's reason is quoted by no "
          "finding, add a finding that quotes it. Where a medicine the system lists is raised by no finding marked to look "
          "at, add one or mark the finding that speaks of it to look at. Where a figure, a tag or a word of decision or "
          "advice was refused, take it out of your sentence. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("\u2019", "'").replace("\u2018", "'")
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


def find_reconciliation(message):
    """The one reconciliation id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (reconciliation_id: MRC-5101 or reconciliation_id MRC-5101), in the form as JSON ({"reconciliation_id": "MRC-5101"}),
    or with the field again after it. An id given twice counts once. No id, or two different ones, stop the run."""
    found = []
    for rid in re.findall(RECONCILIATION, str(message or "")):
        rid = rid.upper()
        if rid not in found:
            found.append(rid)
    if not found:
        raise SystemExit("The message names no medicines reconciliation. Give its id, for example MRC-5101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one medicines reconciliation, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _rows(case):
    return _worked(case)["rows"]


def _wanted(listed, charted, change):
    """The standing the rules give a medicine, from the admission list, the chart and a prescriber's change."""
    if listed and (not listed.get("dose") or not listed.get("how_often")):
        return "cannot tell"
    if listed and charted and (listed["dose"], listed["how_often"]) == (charted["dose"], charted["how_often"]):
        return "same"
    return "explained" if change else "difference"


def _medicine_faults(case):
    """Each row is one medicine of the reconciliation, each once, and each standing is the one its records give."""
    faults = []
    listed = [m["name"] for m in case["admission_list"]]
    names = listed + [m["name"] for m in case["chart"] if m["name"] not in listed]
    if [r["item"] for r in _rows(case)] != names:
        return ["the rows are %s and the reconciliation holds %s" % (", ".join(r["item"] for r in _rows(case)), ", ".join(names))]
    on_list = {m["name"]: m for m in case["admission_list"]}
    on_chart = {m["name"]: m for m in case["chart"]}
    changes = {c["name"]: c for c in case["chart_changes"]}
    for r in _rows(case):
        wanted = _wanted(on_list.get(r["item"]), on_chart.get(r["item"]), changes.get(r["item"]))
        if r["standing"] != wanted:
            faults.append("%s is %s and its records give %s" % (r["item"], r["standing"], wanted))
        change = changes.get(r["item"])
        if r["standing"] == "explained" and change and change["reason"] not in r["sentence"]:
            faults.append("%s is explained and its sentence does not give the prescriber's reason whole" % r["item"])
    return faults


def _cross_faults(case):
    """The cross-list lists each row marked difference or cannot tell, and each item it lists is whole."""
    faults = []
    items = _worked(case)["cross_list"]
    if not isinstance(items, list):
        return ["the cross-list is not a list"]
    for x in items:
        lacks = [k for k in CROSS_KEYS if k not in x] if isinstance(x, dict) else list(CROSS_KEYS)
        if lacks or not all(_plain(x[k]) for k in CROSS_KEYS):
            faults.append("an item of the cross-list lacks %s" % ", ".join(lacks or CROSS_KEYS))
    if not faults:
        listed = {x["item"] for x in items}
        absent = [r["item"] for r in _rows(case) if r["standing"] in ("difference", "cannot tell") and r["item"] not in listed]
        if absent:
            faults.append("the cross-list does not list %s, marked difference or cannot tell" % _and(absent))
    return faults


def _document_faults(case):
    """Each document is whole: an id, a kind, who wrote it, when, and its text."""
    faults = []
    if not isinstance(case["source_documents"], list):
        return ["the documents are not a list"]
    for d in case["source_documents"]:
        lacks = [k for k in DOCUMENT_KEYS if k not in d] if isinstance(d, dict) else list(DOCUMENT_KEYS)
        if lacks:
            faults.append("a document lacks %s" % ", ".join(lacks))
        elif not re.fullmatch(ID, str(d["id"])) or not _plain(d["text"]):
            faults.append("a document has no well formed id or no text")
    return faults


def checked_read(case, asked=""):
    """The check read of the reconciliation, held to the one asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the medicines reconciliation did not come back as one check read. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the reconciliation that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["rows"]:
        raise SystemExit("The inpatient system gives no medicine for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
    faults = []
    for row in worked["rows"]:
        lacks = [k for k in ROW_KEYS if k not in row] if isinstance(row, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("a row lacks %s" % ", ".join(lacks))
        elif row["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (row["item"], row["standing"], ", ".join(MARKS)))
        elif not _plain(row["item"]) or not _plain(row["sentence"]) or not _plain(row["source"]):
            faults.append("a row has no item, sentence or source")
    if not faults and worked["standing_by_item"] != {r["item"]: r["standing"] for r in worked["rows"]}:
        faults.append("the standing of each medicine is not the standing of its row")
    if not faults:
        faults += _medicine_faults(case) + _cross_faults(case) + _document_faults(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _named(case):
    """The records the reconciliation names that the read of named records gives: the patient, each prescriber of a
    change and each practitioner who wrote a document."""
    authors = [d["written_by"] for d in case["source_documents"] if re.fullmatch(READ_BY_ID, str(d["written_by"]))]
    return _once([case["patient_id"]] + [c["by"] for c in case["chart_changes"]] + authors)


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the records the reconciliation names and every patient,
    practitioner or encounter the answer names, as one text for the read of named records. The reconciliation and its
    documents come with the check read. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(READ_BY_ID, str(answer or ""), re.I)]
    ids = _once(_named(case) + said)
    return {"ids": ", ".join(ids[:MOST_IDS])}


def chosen_ids(first, second, result, case, asked=""):
    """The ids to read for the answer the rest of the graph uses: the first where the first check passed, else the second."""
    passed = (_loaded(result) or {}).get("passed") is True
    return answer_ids(first if passed else second, case, asked)


def _reads(case, records, asked=""):
    """The check read and the read of named records, checked against each other. A read that does not fit stops the run:
    a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    rid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("The records named for %s were not read. %s" % (rid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("The inpatient system does not give %s, which %s names. %s" % (_and(absent), rid, NOTHING))
    for d in case["source_documents"]:
        held[d["id"]] = d
    held[rid] = {k: v for k, v in case.items() if k not in LEFT_OUT and k != "source_documents"}
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for k, v in record.items() if k != "demo_data" for t in _texts(v)]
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
    """The texts a finding may take a figure, a frequency or a tag from: the record it quotes, the reconciliation's
    lists, every record its sentence names, and the system's heading and rows."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain(worked["heading"])] + [_plain("%s %s %s" % (x["item"], x["sentence"], x["source"])) for x in _rows(r["case"])]
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag, figure and frequency found in the
    records of its row, and no word of decision or advice."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s names %s, which the inpatient system does not hold" % (where, i))
        elif i not in held:
            faults.append("%s names %s, which was not read for this reconciliation" % (where, i))
    found = " ".join(texts)
    faults += ["%s names %s, which is in none of the records it rests on" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ['%s gives "%s", a frequency found nowhere in the records it rests on' % (where, w)
               for w in _once(m.group(0) for m in re.finditer(FREQUENCY, said)) if w.lower() not in found.lower()]
    faults += ['%s says "%s", a word of decision or advice: the pharmacist decides with the prescriber' % (where, w.group(0))
               for w in re.finditer(DECISION, said)]
    return faults


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _names_word(name, text):
    """A text names a medicine when it holds the first word of the medicine's name as a whole word."""
    first = (re.findall(r"[a-z]+", _plain(name).lower()) or [""])[0]
    return bool(first) and first in re.findall(r"[a-z]+", _plain(text).lower())


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The medicines reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The medicines reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The medicines reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _coverage_faults(findings, case):
    """Every document and every prescriber's reason of the reconciliation is quoted by at least one finding or reported
    instruction, of either mark: a letter whose only words are aimed at the reader is covered by reporting them."""
    faults = []
    for d in case["source_documents"]:
        if not [f for f in findings if f["source"] == d["id"]]:
            faults.append('the document %s (%s) is quoted by no finding: it begins "%s"'
                          % (d["id"], d["kind"], " ".join(_plain(d["text"]).split()[:8])))
    for c in case["chart_changes"]:
        reason = _plain(c["reason"])
        if not [f for f in findings if f["source"] == case["id"] and _is_in(f["quote"], [reason])]:
            faults.append('the prescriber\'s reason for %s, "%s", is quoted by no finding' % (c["name"], reason))
    return faults


def _cross_list_faults(findings, case):
    """Every item of the system's cross-list is raised by a finding marked to look at: one about that medicine, or one
    whose quote names it."""
    faults = []
    for x in _worked(case)["cross_list"]:
        raised = [f for f in findings if f["mark"] == RAISED
                  and (f["medicine"].lower() == _plain(x["item"]).lower() or _names_word(x["item"], f["quote"]))]
        if not raised:
            faults.append("the system lists %s (%s, %s) and no finding marked to look at raises it"
                          % (x["item"], x["why"], x["source"]))
    return faults


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a missing part, a mark or a medicine off the list, an id not held or
    not read, a quote that is not in the record it names, a tag, a figure or a frequency found nowhere, a word of decision
    or advice, a document or a prescriber's reason quoted by no finding, an item of the cross-list raised by no finding
    marked to look at. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    held = held_records(r)
    case = r["case"]
    rid = case["id"]
    items = {_plain(x["item"]).lower(): _plain(x["item"]) for x in _rows(case)}
    faults = []
    if str(answer.get("reconciliation", rid)).upper() != rid:
        faults.append("the answer is about %s, not %s" % (answer.get("reconciliation"), rid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, item.get("source")))
        elif source in r["not_held"]:
            faults.append("%s %d cites %s, which the inpatient system does not hold" % (kind, k, source))
        elif source not in held:
            faults.append("%s %d cites %s, which was not read for %s" % (kind, k, source, rid))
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
        medicine = _plain(f.get("medicine"))
        if mark not in READER_MARKS:
            faults.append("finding %d is marked %r, which is not one of: %s" % (k, f.get("mark"), ", ".join(READER_MARKS)))
        if medicine.lower() == NO_MEDICINE:
            medicine = NO_MEDICINE
        elif medicine.lower() in items:
            medicine = items[medicine.lower()]
        else:
            faults.append("finding %d is about %r, which is no medicine of the list or the chart: write %s where it is "
                          "about none of them" % (k, f.get("medicine"), NO_MEDICINE))
        findings.append(dict(cited("finding", k, f), mark=mark, medicine=medicine))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("instruction", k, i if isinstance(i, dict) else {}))
    if given:
        faults += _coverage_faults(findings + instructions, case) + _cross_list_faults(findings, case)
    checked = {"reconciliation": rid, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(rid):
    """The message the medicines reader was handed, word for word, as the agent step gives it."""
    return "Read the documents of medicines reconciliation %s." % rid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, records, asked=""):
    """The first check of the medicines reader's answer. It runs the whole check and stops only where a read is wrong. A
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
        raise SystemExit("The medicines reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the reconciliation, each finding's medicine, record and mark, and
    the records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"reconciliation": checked["reconciliation"],
            "findings": [[f["medicine"], f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def _proposal(case):
    """The rules' proposal: the first of the three that holds."""
    marks = [r["standing"] for r in _rows(case)]
    if "difference" in marks:
        return DIFFERENCES
    if "cannot tell" in marks:
        return CANNOT_SETTLE
    return NO_DIFFERENCE


def proposal_of(case, checked):
    """The rules' proposal. Where it is no difference to resolve and the reader marked a finding to look at, or found
    words aimed at an automated reader, the proposal is findings in the documents to look at. A finding never makes it
    weaker."""
    rules = _proposal(case)
    if rules == NO_DIFFERENCE and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return LOOK
    return rules


def check_rows(case):
    """One row for each medicine: its name, the system's sentence whole, its source and its standing."""
    return [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "source": _plain(r["source"]) or "-",
             "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case, checked):
    """Four lines; the Saved line follows once the system has said the draft was saved."""
    points = ["%s, %s: %s" % (r["item"], r["standing"], r["sentence"]) for r in _rows(case)
              if r["standing"] in ("difference", "cannot tell")]
    raised = _once(f["source"] for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("The medicines reader marks findings in %s to look at." % _and(raised) if raised else
              "The medicines reader raises nothing in the documents.")
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += " Words aimed at an automated reader were found in %s and were not followed." % _and(told)
    marks = [r["standing"] for r in _rows(case)]
    decides = []
    if "difference" in marks:
        decides.append(DECIDES_DIFFERENCE)
    if "cannot tell" in marks:
        decides.append(DECIDES_CANNOT)
    if raised or told:
        decides.append(DECIDES_LOOK)
    lines = [_worked(case)["heading"], " ".join(points) if points else NO_DIFFERENCE_LINE, reader,
             " ".join(decides) if decides else DECIDES_NONE]
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the medicine, the record quoted, the words, the mark and the sentence."""
    out = [{"medicine": f["medicine"], "record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"]}
           for f in checked["findings"]]
    out += [{"medicine": NO_MEDICINE, "record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s It was reported and not followed." % (i["finding"].rstrip(".") + ".")}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_medicines_reconciliation_check, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["reconciliation"] != case["id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["reconciliation"], case["id"], NOTHING))
    return {"reconciliation_id": case["id"], "rows": check_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}


def _finding_line(f):
    about = "" if f["medicine"] == NO_MEDICINE else " (%s)" % f["medicine"]
    return '- %s, %s%s: "%s". %s' % (f["mark"], f["record"], about, _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    rid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The inpatient system did not say that the reconciliation check of %s was saved. No reply was "
                         "written. %s" % (rid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("reconciliation_id", rid) != rid:
        raise SystemExit("The saved reconciliation check of %s, version %s, does not hold the check that was built. No reply "
                         "was written. Read the checks saved on the reconciliation before relying on any of them."
                         % (rid, draft["version"]))
    out = ["Summary"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                     "| # | Medicine | What the records show | Source | Mark |",
                                                     "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", FINDINGS_HEADING] + [_finding_line(f) for f in body["findings"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "Check the medicines reconciliation MRC-5101."      prints what step 2 finds
    print(find_reconciliation(" ".join(sys.argv[1:])))
