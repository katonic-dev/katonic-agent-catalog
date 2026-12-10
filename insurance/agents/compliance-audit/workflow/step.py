"""Compliance Audit, the code steps of the workflow. Plain Python, standard library only.

An audit sample holds files of three kinds. The conduct system measures every rule that turns on dates. What a letter,
a needs statement or a confirmation says is written only in the documents on each file. The audit reader, a published
model agent with the plain reads of the conduct system, reads each file as it reads, opens the documents it chooses
(every letter, needs statement and confirmation, at least) and answers with one JSON object: a finding for each rule
left for reading, findings on any other rule it read, and any words that try to instruct it. Every finding carries the
document's id and its words, and the words of the rule it rests on. These functions are the controls around it: they
hold the answer to the sample as read, apply the rules to what was found, build the draft record and write the reply.

find_sample_id(message, samples)                     the one audit sample to check
prepare(sample, asked_for)                           holds the read of the sample to the sample asked for
first_check(answer, sample, asked_for)               the first check: whether it passed, the faults, and the message of
                                                     the second reading
final_answer(first, second, sample, asked_for)       the answer the rest of the graph uses: the first where it passed,
                                                     else the second, held to the same check
save_body(sample, checked)                           the body of save_audit_record
render_reply(sample, checked, saved)                 the reply, once the system says the record was saved

samples is what list_audit_samples returns, sample what get_audit_sample returns and saved what save_audit_record
returns. The code counts no day: every result of a dated rule and every figure is the system's. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the audit reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

SAMPLE_ID = r"\bAUD-\d{4}\b"
FILE_ID = r"\bAF-\d{4}\b"
ID = r"\b(?:AF-\d{4}(?:-D\d+)?|AUD-\d{4}|CND-\d+|TMI-[A-Z]{3}-\d{2}|[A-Z]{2,4}-\d{3,4})\b"
FIGURE = r"\d+(?:[.,]\d+)*"
CLAUSE_NUMBER = r"\d+(?:\.\d+)*"
RESULTS = ("met", "not_met", "cannot_tell", "not_applicable")    # the results the save takes
FOR_READING = "for_reading"
LETTER_RULE = "CND-3"          # read against the decline letter on a claims file
STATEMENT_RULE = "CND-4"       # read against the needs statement on a sales file
# The marks of a rule left for reading, each with the result the code gives it.
READING = {LETTER_RULE: {"names a clause": "met", "names no clause": "not_met", "no letter on the file": "cannot_tell"},
           STATEMENT_RULE: {"for the product sold": "met", "for another product": "not_met", "no statement": "not_met",
                            "referred to, not on the file": "cannot_tell"}}
ABSENT = ("no letter on the file", "no statement")      # the marks that rest on no document
DECLINE_LETTER = "decline letter"
NEEDS_STATEMENT = "needs statement"
# The documents the reader reads whole on every file: the letters, the needs statements and the confirmations.
READ_IN_FULL = ("acknowledgement letter", "decision letter", "decline letter", "needs statement", "cooling-off notice",
                "renewal notice", "confirmation letter")
PARTS = ("read", "findings")       # the parts every answer holds
EXTRA_PARTS = ("instructions",)    # the part that may be left out when empty
QUOTE_LEAST = 10        # a quote is at least this long, so that it says something
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
QUOTE_ENDS = " .,;:!?\"'"
TO_BE_CHECKED = "to_be_checked"
AUTHOR = "Compliance Audit (model-led)"
NOTHING = "Nothing was checked or saved."
DECIDES = "The compliance officer decides what follows from each result."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document or the rule again with "
          "your tools and copy the words exactly as it writes them. Where a figure was refused, take it out of your "
          "sentence. Where a mark was refused, read the file again. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _words(code):
    """A result of the system in plain words, with no underscore."""
    return str(code).replace("_", " ")


def _count(number, unit):
    """A number with its unit, for example 1 working day or 28 days before the period ends."""
    unit = str(unit or "")
    return "%s %s" % (number, unit.replace("days", "day", 1) if number == 1 else unit)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_sample_id(message, samples):
    """The one audit sample to check: the one the message names, or the only one the system lists as to be checked.
    A message that names a file, two samples, or a sample the system does not list stops the run."""
    samples = _loaded(samples)
    listed = samples.get("items") if isinstance(samples, dict) else None
    if not isinstance(listed, list):
        raise SystemExit("The list of audit samples was not read. %s" % NOTHING)
    files = sorted(set(re.findall(FILE_ID, message or "")))
    if files:
        raise SystemExit("The message names the file %s. This workflow checks a whole audit sample and saves one record for it. %s"
                         % (", ".join(files), NOTHING))
    named = sorted(set(re.findall(SAMPLE_ID, message or "")))
    if len(named) > 1:
        raise SystemExit("The message must name one audit sample by its id, or none. It names %s. %s" % (", ".join(named), NOTHING))
    known = [s.get("sample_id") for s in listed if isinstance(s, dict)]
    if named:
        if named[0] not in known:
            raise SystemExit("The conduct system holds no audit sample with the id %s. %s" % (named[0], NOTHING))
        return named[0]
    waiting = [s["sample_id"] for s in listed if isinstance(s, dict) and s.get("status") == TO_BE_CHECKED]
    if len(waiting) != 1:
        raise SystemExit("The message names no audit sample, and the conduct system lists %s that %s to be checked. %s"
                         % (", ".join(waiting) if waiting else "none", "are" if len(waiting) > 1 else "is", NOTHING))
    return waiting[0]


def measured_rows(sample):
    """Every rule of every file, in the sample's order: (file, the system's row for the rule)."""
    return [(f, r) for f in sample["files"] for r in f["measured"]["rules"]]


def checked_read(sample, asked_for=""):
    """The read of the sample as a Python value, held together, or a stop: the sample asked for, every file it lists once,
    one measured row for each conduct rule of each file, and the documents of each file, each once with its text. Gives
    the sample and its documents by id. A read that does not hold together stops the run: a second reading cannot mend it."""
    sample = _loaded(sample)
    if not isinstance(sample, dict) or not sample.get("sample_id"):
        raise SystemExit("The conduct system holds no audit sample with the id %s. %s" % (asked_for, NOTHING) if asked_for
                         else "The audit sample was not read. %s" % NOTHING)
    sample_id = sample["sample_id"]
    if asked_for and sample_id != asked_for:
        raise SystemExit("The sample asked for is %s and the sample that was read is %s. %s" % (asked_for, sample_id, NOTHING))
    files = sample.get("files")
    fault, docs = "", {}
    if not isinstance(files, list) or not files:
        fault = "it holds no file"
    elif [f.get("file_id") for f in files] != list(sample.get("file_ids") or []) or len({f.get("file_id") for f in files}) != len(files):
        fault = "its files are not the files it lists, each once"
    elif [r for f in files for r in f.get("conduct_rules_for_this_kind_of_file") or []
          if r not in {x.get("rule_id"): x.get("text") for x in sample.get("conduct_rules") or [] if isinstance(x, dict) and x.get("text")}]:
        fault = "a conduct rule of a file is not given with its text"
    else:
        for f in files:
            measure = f.get("measured") or {}
            rows = measure.get("rules") or []
            if measure.get("file_id") != f["file_id"] or [r.get("rule_id") for r in rows] != list(f.get("conduct_rules_for_this_kind_of_file") or []) or not rows:
                fault = fault or "the measure of file %s does not have one row for each conduct rule of the file" % f["file_id"]
            for r in rows:
                if r.get("result") == FOR_READING and r.get("rule_id") not in READING:
                    fault = fault or "rule %s of file %s is left for reading, and this workflow does not know how to read it" % (r.get("rule_id"), f["file_id"])
                elif r.get("result") != FOR_READING and (r.get("result") not in RESULTS or not _plain(r.get("sentence"))):
                    fault = fault or "rule %s of file %s has no result this workflow knows, or no sentence" % (r.get("rule_id"), f["file_id"])
            listed = f.get("documents") if isinstance(f.get("documents"), list) else None
            ids = [x.get("document_id") for x in listed or [] if isinstance(x, dict)]
            if listed is None or len(ids) != len(listed) or ids != ["%s-D%d" % (f["file_id"], n) for n in range(1, len(ids) + 1)] \
                    or [x for x in listed if not _plain(x.get("text")) or not x.get("kind")]:
                fault = fault or "the documents of file %s are not each given once with a kind and a text" % f["file_id"]
            docs.update({x["document_id"]: dict(x, file_id=f["file_id"]) for x in listed or [] if isinstance(x, dict) and x.get("document_id")})
        if not fault and sample.get("rows_an_audit_record_needs") != sum(len(f["measured"]["rules"]) for f in files):
            fault = "the count of rows a record needs is not the count of rules of its files"
    if fault:
        raise SystemExit("The read of audit sample %s does not hold together: %s. No document was read. %s" % (sample_id, fault, NOTHING))
    return sample, docs


def prepare(sample, asked_for=""):
    """What the step that checks the read hands on: the sample, its files and the ids of their documents."""
    sample, docs = checked_read(sample, asked_for)
    return {"sample_id": sample["sample_id"], "files": [f["file_id"] for f in sample["files"]], "documents": list(docs)}


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _quoted(quote, text, where, faults):
    """A quote must be one run of words of the text it is said to come from, letter for letter, end marks stripped."""
    bare = _bare(quote)
    if not QUOTE_LEAST <= len(bare) <= QUOTE_MOST:
        faults.append("the quote from %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif bare not in _plain(text):
        faults.append("the quote from %s is not in it word for word: %r" % (where, bare))
    return bare


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: 2,400 and 2400.00 are the same figure. A
    run of digits and points that is not one number, such as 1.2.3, is kept as written."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _figure_faults(where, said, sources, faults):
    """Each figure of a sentence of the reader's own that is in none of the texts it rests on."""
    held = {value for source in sources for _, value in _figures(source)}
    for written, value in _figures(said):
        if value not in held:
            faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))


def _record_text(f):
    """What a file records, as text, for the figures a sentence of the reader may take from it: the facts with every date
    written out, the note, and the system's sentence for each rule."""
    parts = [f.get("customer", ""), f.get("product", ""), f.get("note", "")]
    for key, value in sorted((f.get("facts") or {}).items()):
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            parts.append(long_date(value))
        elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
            parts.append(str(value))
    parts += [str(r.get("sentence") or "") for r in f["measured"]["rules"]]
    return " ".join(parts)


def _source(doc):
    """A document with what is known of it: the id, the kind, the date and the text."""
    return "%s %s %s. %s" % (doc["document_id"], doc.get("kind", ""), long_date(doc["dated"]) if doc.get("dated") else "", doc["text"])


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The audit reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The audit reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The audit reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _mark(value):
    """A mark as the reader gives it, in plain lower-case words."""
    return _plain(str(value if value is not None else "").replace("_", " ")).lower()


def answer_faults(answer, sample, docs):
    """The reader's answer held to the read of the sample. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a part missing, a document that must be read and is not, or is read
    twice, a file or a rule the sample does not hold, a rule left for reading with no finding, a finding given twice, a
    mark off the list, a mark of a dated rule that is not the system's, a document that is not the one the rule turns
    on, a quote that is not in the document or the rule it names, a figure found nowhere, a reading that the file's own
    record refuses. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    sid, faults = sample["sample_id"], []
    files = {f["file_id"]: f for f in sample["files"]}
    rules = {r["rule_id"]: r for r in sample["conduct_rules"]}
    system = {(f["file_id"], r["rule_id"]): r["result"] for f, r in measured_rows(sample)}
    if _plain(answer.get("sample", sid)).upper() != sid:
        faults.append("the answer is about %s, not %s" % (answer.get("sample"), sid))
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given

    # the letters, needs statements and confirmations of every file read, each once
    read = [_plain(x).upper() for x in lists["read"]]
    for doc_id in sorted({x for x in read if x not in docs}):
        faults.append("%s is not a document of this sample" % doc_id)
    for doc_id, doc in docs.items():
        if read.count(doc_id) > 1:
            faults.append("the document %s is given %d times among those read" % (doc_id, read.count(doc_id)))
        elif doc_id not in read and doc["kind"] in READ_IN_FULL:
            faults.append("the %s %s of file %s is not among the documents read" % (doc["kind"], doc_id, doc["file_id"]))

    def entries(part, what):
        rows = [x for x in lists[part] if isinstance(x, dict)]
        if len(rows) != len(lists[part]):
            faults.append("an entry of the part %s is not an object" % part)
        return [("%s %d" % (what, k), x) for k, x in enumerate(rows, start=1)]

    def on_file(doc_id, file_id, where):
        if doc_id not in docs or docs[doc_id]["file_id"] != file_id:
            faults.append("%s names %s, which is not a document of file %s" % (where, doc_id or "no document", file_id))
            return False
        return True

    found, seen = [], set()
    for where, x in entries("findings", "finding"):
        file_id, rule_id, mark = _plain(x.get("file")).upper(), _plain(x.get("rule")).upper(), _mark(x.get("mark"))
        if file_id not in files:
            faults.append("%s names %s, which is not a file of %s" % (where, file_id or "no file", sid))
            continue
        if (file_id, rule_id) not in system:
            faults.append("%s names %s, which is not a conduct rule of file %s" % (where, rule_id or "no rule", file_id))
            continue
        if (file_id, rule_id) in seen:
            faults.append("the rule %s of file %s is given more than once" % (rule_id, file_id))
            continue
        seen.add((file_id, rule_id))
        where = "the finding on %s of %s" % (rule_id, file_id)
        f, measured = files[file_id], system[file_id, rule_id]
        if measured == FOR_READING:
            if mark not in READING[rule_id]:
                faults.append('%s has the mark "%s", which is not one of: %s' % (where, x.get("mark"), ", ".join(READING[rule_id])))
                continue
        elif mark not in [_words(r) for r in RESULTS]:
            faults.append('%s has the mark "%s", which is not one of: %s' % (where, x.get("mark"), ", ".join(_words(r) for r in RESULTS)))
            continue
        elif mark != _words(measured):
            faults.append("the system measures %s of %s as %s, and the answer marks it %s: every count of days is the system's"
                          % (rule_id, file_id, _words(measured), mark))
            continue
        doc_id = _plain(x.get("document")).upper()
        kinds = {d["kind"]: i for i, d in docs.items() if d["file_id"] == file_id}
        doc, quote = None, ""
        if doc_id or mark not in ABSENT:
            if not on_file(doc_id, file_id, where):
                continue
            doc = docs[doc_id]
            quote = _quoted(x.get("quote"), doc["text"], doc_id, faults)
        test = _quoted(x.get("test"), (rules.get(rule_id) or {}).get("text", ""), "rule %s" % rule_id, faults)
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        _figure_faults(where, finding, [quote, test, _source(doc) if doc else "", _record_text(f), (rules.get(rule_id) or {}).get("text", "")], faults)
        clause, wording = _plain(x.get("clause")), _plain(x.get("wording"))
        if rule_id == LETTER_RULE and measured == FOR_READING:
            if mark in ("names a clause", "names no clause") and doc["kind"] != DECLINE_LETTER:
                faults.append("%s rests on %s, which is a %s, not the decline letter" % (where, doc_id, doc["kind"]))
            elif mark == "names a clause":
                if not re.fullmatch(CLAUSE_NUMBER, clause):
                    faults.append("%s says the letter names a clause, and %s is not the number of a clause" % (where, clause or "(nothing)"))
                elif not re.search(r"\bclause\s+%s(?!\.?\d)" % re.escape(clause), quote, re.I):
                    faults.append('the quote of %s does not hold the words "clause %s"' % (where, clause))
                if wording and (" " in wording or wording not in doc["text"]):
                    faults.append("the letter of file %s does not name the wording %s" % (file_id, wording))
            elif mark == "names no clause":
                if clause or wording:
                    faults.append("%s says the letter names no clause, and a clause or a wording is still given" % where)
                if re.search(r"\bclause\s+\d", quote, re.I):
                    faults.append("%s says the letter names no clause, and the quote from it names one by number" % where)
            elif DECLINE_LETTER in kinds:
                faults.append("%s says no decline letter is on the file, and the file holds %s" % (where, kinds[DECLINE_LETTER]))
        if rule_id == STATEMENT_RULE and measured == FOR_READING:
            if mark in ("for the product sold", "for another product") and doc["kind"] != NEEDS_STATEMENT:
                faults.append("%s rests on %s, which is a %s, not a needs statement" % (where, doc_id, doc["kind"]))
            elif mark in ("no statement", "referred to, not on the file") and NEEDS_STATEMENT in kinds:
                faults.append("%s says no needs statement is on the file, and the file holds %s" % (where, kinds[NEEDS_STATEMENT]))
            elif mark == "no statement" and str((f.get("facts") or {}).get("needs_statement_on_file") or "").lower() == "yes":
                faults.append("%s says no needs statement is on the file, and the file's own record says one is: say what the "
                              "file holds" % where)
            elif mark == "referred to, not on the file" and NEEDS_STATEMENT not in quote.lower():
                faults.append('the quote of %s does not hold the words "needs statement"' % where)
        found.append({"file_id": file_id, "rule_id": rule_id, "mark": mark, "document_id": doc_id if doc else "", "quote": quote,
                         "test": test, "finding": finding, "clause": clause, "wording": wording})
    for (file_id, rule_id), measured in system.items():
        if measured == FOR_READING and (file_id, rule_id) not in seen:
            faults.append("the rule %s of file %s is left for reading and the answer gives no finding on it" % (rule_id, file_id))

    instructions = []
    for where, x in entries("instructions", "instruction"):
        doc_id = _plain(x.get("document")).upper()
        file_id = docs[doc_id]["file_id"] if doc_id in docs else _plain(x.get("file")).upper()
        if not on_file(doc_id, file_id, where):
            continue
        quote = _quoted(x.get("quote"), docs[doc_id]["text"], doc_id, faults)
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        instructions.append({"file_id": file_id, "document_id": doc_id, "quote": quote, "finding": finding})
    order = list(system)
    found.sort(key=lambda x: order.index((x["file_id"], x["rule_id"])))
    checked = {"sample": sid, "read": [x for x in docs if x in read], "findings": found, "instructions": instructions}
    return checked, faults


def check_answer(answer, sample, asked_for="", again=False):
    """The reader's answer held to the read, strictly. Every fault is named in one sentence and the run stops. again says
    that the answer is the one of the second reading."""
    sample, docs = checked_read(sample, asked_for)
    checked, faults = answer_faults(answer, sample, docs)
    if faults:
        raise SystemExit("The audit reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(sample_id):
    """The message the audit reader was handed, word for word, as the agent step gives it."""
    return "Audit sample %s." % sample_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, sample, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where the read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    sample, docs = checked_read(sample, asked_for)
    _, faults = answer_faults(answer, sample, docs)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(sample["sample_id"]), answer, faults)}


def final_answer(first, second, sample, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is then
    ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    sample, docs = checked_read(sample, asked_for)
    checked, faults = answer_faults(first, sample, docs)
    if not faults:
        return checked
    return check_answer(second, sample, asked_for, again=True)


def _reading(f, finding, docs):
    """A rule left for reading, applied to what the reader found: (result, evidence, a few words)."""
    mark, quote = finding["mark"], finding["quote"]
    doc = docs.get(finding["document_id"]) or {}
    dated = " of %s" % long_date(doc["dated"]) if doc.get("dated") else ""
    if finding["rule_id"] == LETTER_RULE:
        if mark == "names a clause":
            of = " of %s" % finding["wording"] if finding["wording"] else ""
            return ("met", 'The decline letter%s names clause %s%s. The letter says: "%s"' % (dated, finding["clause"], of, quote),
                    "the decline letter names clause %s" % finding["clause"])
        if mark == "names no clause":
            return ("not_met", 'The decline letter%s names no clause by number. The reason it gives: "%s"' % (dated, quote),
                    "the decline letter names no clause by number")
        return ("cannot_tell", "The claim was declined and no decline letter is on the file, so the rule cannot be read. A person "
                               "looks at the file.", "no decline letter is on the file")
    dated = ", dated %s" % long_date(doc["dated"]) if doc.get("dated") else ""
    if mark == "for the product sold":
        return ("met", 'A needs statement is on the sales file%s. It reads: "%s"' % (dated, quote), "a needs statement is on the sales file")
    if mark == "for another product":
        return ("not_met", 'A needs statement is on the sales file%s, and it is for another product than the %s policy sold. It reads: "%s"'
                % (dated, f.get("product", ""), quote), "the needs statement on the sales file is for another product than the one sold")
    if mark == "no statement":
        note = _plain(f.get("note"))
        return ("not_met", "No needs statement is on the sales file.%s" % (" The note on the file: %s" % note if note else ""),
                "no needs statement is on the sales file")
    return ("cannot_tell", 'The sales file refers to a needs statement that is not on it, so the rule cannot be read. A person looks '
                           'at the file. The file says: "%s"' % quote, "the sales file refers to a needs statement that is not on it")


def rows_of(sample, checked):
    """One row for every rule of every file, in the sample's order: a dated rule with the system's result and sentence,
    a rule left for reading with the result the code gives the reader's mark. Each row carries the reader's finding on
    it where there is one."""
    sample, docs = checked_read(sample)
    checked = _loaded(checked)
    if checked["sample"] != sample["sample_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["sample"], sample["sample_id"], NOTHING))
    found = {(x["file_id"], x["rule_id"]): x for x in checked["findings"]}
    rows = []
    for f, r in measured_rows(sample):
        row = {"file_id": f["file_id"], "rule_id": r["rule_id"], "heading": r.get("heading", ""), "measured": r.get("measured"),
               "limit": r.get("limit"), "unit": r.get("unit"), "outside_by": r.get("over_or_short_by"), "read_by": "the system",
               "finding": found.get((f["file_id"], r["rule_id"]))}
        if r["result"] != FOR_READING:
            sentence = _plain(r["sentence"])
            first = sentence.split(", so the rule")[0]        # for a date that is missing: what is not on the record
            row.update(result=r["result"], evidence=sentence, few_words=first[:1].lower() + first[1:])
            if r["result"] == "not_met" and r.get("measured") is not None:
                row["few_words"] = "%s, limit %s, outside the limit by %s" % (_count(r["measured"], r.get("unit")), r.get("limit"), r.get("over_or_short_by"))
        else:
            result, evidence, few = _reading(f, row["finding"], docs)
            row.update(result=result, evidence=evidence, few_words=few, read_by="the audit reader")
        rows.append(row)
    return rows


def findings(rows, result):
    """The rows with one result, grouped by file in the sample's order: [(file_id, [row, ...]), ...]."""
    grouped = {}
    for row in rows:
        if row["result"] == result:
            grouped.setdefault(row["file_id"], []).append(row)
    return list(grouped.items())


def summary_lines(rows):
    """The three lines of the summary that name files: not met, cannot tell, and every rule met."""
    def line(result):
        return "; ".join("%s %s (%s)" % (file_id, row["rule_id"], row["few_words"]) for file_id, found in findings(rows, result) for row in found) or "none"
    open_files = {row["file_id"] for row in rows if row["result"] in ("not_met", "cannot_tell")}
    clean = [file_id for file_id in dict.fromkeys(row["file_id"] for row in rows) if file_id not in open_files]
    return ["Not met: %s" % line("not_met"), "Cannot tell, needs a person: %s" % line("cannot_tell"),
            "Every rule met: %s" % ("; ".join(clean) or "none")]


def save_body(sample, checked):
    """The body of save_audit_record: every rule of every file, the files that need a person, a summary, the reader's
    findings with their words, the words aimed at a reader, and the author."""
    rows = rows_of(sample, checked)
    checked, sample_id = _loaded(checked), _loaded(sample)["sample_id"]
    lines = summary_lines(rows)
    return {"rows": [{k: row[k] for k in ("file_id", "rule_id", "result", "evidence")} for row in rows],
            "files_that_need_a_person": [file_id for file_id, _ in findings(rows, "cannot_tell")],
            "summary": "Audit sample %s. %s. %s. Every other rule checked is met or not applicable. %s" % (sample_id, lines[0], lines[1], DECIDES),
            "findings": [{"file_id": x["file_id"], "rule_id": x["rule_id"], "mark": x["mark"], "document_id": x["document_id"],
                          "quote": x["quote"], "rule_words": x["test"], "finding": x["finding"]} for x in checked["findings"]],
            "words_aimed_at_a_reader": [{"file_id": x["file_id"], "document_id": x["document_id"], "quote": x["quote"],
                                         "finding": _plain(x["finding"].rstrip(".") + ". It was not followed.")} for x in checked["instructions"]],
            "drafted_by": AUTHOR}


def _other_rules(rows, row):
    """The other rules of the same file: id, result and, for a measured rule, the value and the limit with their unit."""
    out = []
    for other in rows:
        if other["file_id"] != row["file_id"] or other["rule_id"] == row["rule_id"]:
            continue
        text = "%s: %s" % (other["rule_id"], _words(other["result"]))
        if other["measured"] is not None:
            text += ", %s, limit %s" % (_count(other["measured"], other["unit"]), _count(other["limit"], other["unit"]))
        out.append(text)
    return "Other rules: %s" % ("; ".join(out) or "none")


def _readings(mine):
    """The reader's own findings on the rules of one file, each with the document it rests on."""
    said = ["Reading of %s: %s%s" % (row["rule_id"], row["finding"]["finding"].rstrip("."),
                                     " (%s)." % row["finding"]["document_id"] if row["finding"]["document_id"] else ".")
            for row in mine if row["finding"]]
    return " ".join(said)


def render_reply(sample, checked, saved):
    """The reply for the compliance officer. It is written only when the saved record holds the body that was built and
    the system's own measure stored with it agrees with it. Every result of a dated rule and every figure is the system's."""
    body, rows = save_body(sample, checked), rows_of(sample, checked)
    sample, saved, checked = _loaded(sample), _loaded(saved), _loaded(checked)
    sample_id = sample["sample_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The conduct system did not say that the audit record for sample %s was saved. No reply was written." % sample_id)
    kept = [[r.get(k) for k in ("file_id", "rule_id", "result", "evidence")] for r in draft.get("rows") or [] if isinstance(r, dict)]
    system = draft.get("measured_by_the_system") or {}
    agrees = all((system.get(row["file_id"]) or {}).get(row["rule_id"]) == (row["result"] if row["read_by"] == "the system" else FOR_READING) for row in rows)
    if kept != [[r[k] for k in ("file_id", "rule_id", "result", "evidence")] for r in body["rows"]] or not agrees \
            or draft.get("drafted_by") != AUTHOR or draft.get("rows_in_the_record") != sample.get("rows_an_audit_record_needs") \
            or list(draft.get("files_that_need_a_person") or []) != body["files_that_need_a_person"] \
            or [draft.get(k) or [] for k in ("findings", "words_aimed_at_a_reader")] != [body["findings"], body["words_aimed_at_a_reader"]]:
        raise SystemExit("The audit record saved on sample %s, version %s, is not the record that was checked, or does not agree with the "
                         "system's own measure. No reply was written. Read the records saved on the sample before relying on any of them."
                         % (sample_id, draft["version"]))

    drawn = "drawn on %s" % long_date(sample["drawn_on"])
    if ", " in str(sample.get("drawn_by") or ""):
        drawn += " by the %s" % sample["drawn_by"].rsplit(", ", 1)[1]      # the role alone, never the name
    files = {f["file_id"]: f for f in sample["files"]}
    table = []
    for file_id, f in files.items():
        mine = [row for row in rows if row["file_id"] == file_id]
        cell = "%s: %s, %s" % (file_id, str(f.get("kind_name") or "file").lower(), f.get("customer", ""))
        open_rows = [row for row in mine if row["result"] in ("not_met", "cannot_tell")]
        for row in open_rows:
            note = _other_rules(rows, row)
            if row["result"] == "cannot_tell":
                on_file = _plain(f.get("note"))
                note = "A person must look at the file. %s%s" % ("The note on the file: %s " % on_file if on_file else "", note)
            reading = _readings([row])
            note = "%s. %s" % (note, reading) if reading else note
            table.append((cell, "%s %s" % (row["rule_id"], row["heading"]), row["evidence"], _words(row["result"]), note))
        if not open_rows:
            shows = " ".join("%s: %s. %s" % (row["rule_id"], _words(row["result"]), row["evidence"]) for row in mine)
            every = "every rule checked is met or not applicable" if [r for r in mine if r["result"] == "not_applicable"] else "every rule checked is met"
            table.append((cell, "; ".join(row["rule_id"] for row in mine), shows, "met", " ".join(x for x in (every + ".", _readings(mine)) if x)))

    def brackets(result):
        return "; ".join("%s (%s)" % (file_id, ", ".join(row["rule_id"] for row in found)) for file_id, found in findings(rows, result)) or "none"
    proposal = "Proposal: no action: every rule checked is met"
    if findings(rows, "not_met") or findings(rows, "cannot_tell"):
        proposal = "Proposal: for the compliance officer: not met: %s; cannot tell, needs a person: %s" % (brackets("not_met"), brackets("cannot_tell"))

    out = ["Summary",
           "Audit sample %s: files of the period %s to %s, %s. Files: %s." % (
               sample_id, long_date(sample["period_start"]), long_date(sample["period_end"]), drawn, ", ".join(files))]
    out += summary_lines(rows)
    out.append("Read: %s." % ", ".join(checked["read"]))
    if checked["instructions"]:
        out.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (x["document_id"], x["quote"]) for x in checked["instructions"]))
    out += [DECIDES, "Saved: the audit record was saved as version %s." % draft["version"],
            "", "Draft audit record. For compliance. Not issued.", "",
            "| # | File | Rule | What the file shows | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in row) + " |" for n, row in enumerate(table, start=1)]
    out += ["", proposal]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py samples.json "Audit sample AUD-7200."    prints the sample id
    print(find_sample_id(" ".join(sys.argv[2:]), json.load(open(sys.argv[1], encoding="utf-8"))))
