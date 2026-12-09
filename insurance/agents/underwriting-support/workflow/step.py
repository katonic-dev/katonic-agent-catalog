"""Underwriting Support, the code steps of the workflow. Plain Python, standard library only.

A broker's submission is a form and a set of documents: the broker's presentation, survey notes, a loss history, a
valuation. The underwriting system measures the form's figures against every guideline that has figures. No system
reads the documents. The submission reader, a published model agent with the plain reads of the underwriting system,
opens the documents it chooses and answers with one JSON object: for each document whether it is about this submission;
for each guideline for reading a mark with the words that name something on its list; each place where a document
contradicts a field of the form; what a document says about something the submission lacks; any other point the
documents make, with the guideline or appetite rule it bears on; and any words in a document that try to instruct it.
Every statement carries the document's id and its words. These functions are the controls around it: they hold the
answer to the submission as read, keep every measured row the system's, choose the next step from the rows, and write
the reply.

find_submission_id(message)                                   the one submission id in the message
checked_read(submission, asked_for)                           holds the read to the submission asked for; gives its
                                                              class of business, for the read of the appetite statement
answer_faults(answer, submission, appetite)                   the answer held to the reads, and its faults
first_check(answer, submission, appetite, asked_for)          the first check: whether it passed, the faults, and the
                                                              message of the second reading
final_answer(first, second, submission, appetite, asked_for)  the answer the rest of the graph uses: the first where it
                                                              passed, else the second, held to the same check, or stop
checked_summary(checked)                                      what the check hands on, in short
draft_body(checked, submission, appetite)                     the body of save_underwriting_file
render_reply(submission, checked, saved)                      the reply, once the system says the draft was saved

submission is what get_submission returns, appetite what get_appetite_statement returns for the submission's class,
and saved what save_underwriting_file returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the submission reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

SUBMISSION_ID = r"\bSBM-\d{4}\b"
ID = r"\b(?:SBM-\d{4}(?:-D\d+)?|UG-\d+|AP-[A-Z]\d+|[A-Z]{2,4}-\d{3,4})\b"
FIGURE = r"\d+(?:[.,]\d+)*"
RESULTS = {"within": "within", "outside": "outside", "cannot_be_measured": "missing"}   # the system's result, and the mark it gives
READING_MARKS = ("within", "outside", "cannot tell")   # the closed list the reader chooses from, for a guideline for reading
FINDINGS = {"within": "within", "outside": "outside", "missing": "missing", "cannot tell": "cannot_tell"}   # a mark, as the save names it
ABOUT = ("this submission", "another insured")         # what a document is about, as the reader says it
READ_AGAINST = {"UG-2": "occupancy", "UG-9": "use"}    # the field of the form a guideline for reading is read against
# The guidelines that turn on each field of the form, from the texts of the guidelines. A field that is not here turns on none.
FIELD_RULES = {"buildings_sum_insured": ("UG-1", "UG-3", "UG-6"), "contents_sum_insured": ("UG-1", "UG-3", "UG-6"),
               "stock_sum_insured": ("UG-1", "UG-3", "UG-6"), "construction_class": ("UG-1", "UG-3"), "sprinklers": ("UG-3",),
               "flood_zone": ("UG-5",), "deductible": ("UG-6",), "claims_history": ("UG-4", "UG-10"), "vehicles": ("UG-7", "UG-10"),
               "named_drivers": ("UG-8",), "named_drivers_under_25": ("UG-8",), "occupancy": ("UG-2",), "use": ("UG-9",)}
LACKS = {"UG-4": "the claims history of the last five years", "UG-10": "the claims history of the last three years"}
TOTAL_RULE = "UG-1"                                    # the guideline that turns on the total sum insured
MONEY_FIELDS = ("buildings_sum_insured", "contents_sum_insured", "stock_sum_insured", "deductible")
MEASURE_LISTS = ("within", "outside", "cannot_be_measured", "for_reading")
PARTS = ("documents", "reading", "contradictions", "missing")   # the parts every answer holds
EXTRA_PARTS = ("points", "instructions")                         # the parts that may be left out when empty
QUOTE_LEAST = 10        # a quote is at least this long, so that it says something
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
LISTED_LEAST = 5        # words given as being on a guideline's list are at least this long
QUOTE_ENDS = " .,;:!?\"'"
AUTHOR = "Underwriting Support (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document again with your tools "
          "and copy the words exactly as the document writes them. Where a figure was refused, take it out of your "
          "sentence. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _words(value):
    """A code of the system in plain words: yes and no for true and false, and no underscore."""
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value).replace("_", " ")


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_submission_id(message):
    """The one submission id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(SUBMISSION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one submission by its id, for example SBM-6501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(submission, asked_for=""):
    """The read of the submission, held to the submission asked for, to its guidelines and to the system's measure.
    Gives the submission's id and class of business, for the read of the appetite statement that follows."""
    submission = _loaded(submission)
    if not isinstance(submission, dict) or not submission.get("submission_id"):
        if asked_for:
            raise SystemExit("The underwriting system holds no submission with the id %s. %s" % (asked_for, NOTHING))
        raise SystemExit("The submission was not read. %s" % NOTHING)
    submission_id = submission["submission_id"]
    if asked_for and submission_id != asked_for:
        raise SystemExit("The message names %s and the submission that was read is %s. %s" % (asked_for, submission_id, NOTHING))
    guidelines, measure = submission.get("guidelines_for_this_class"), submission.get("measured_against_guidelines")
    rules = measure.get("rules") if isinstance(measure, dict) else None
    ids = [g.get("rule_id") for g in guidelines] if isinstance(guidelines, list) else []
    faults = []
    if not ids or len(ids) != len(set(ids)):
        faults.append("it holds no guidelines for the class, or one twice")
    elif not isinstance(rules, list) or [r.get("rule_id") for r in rules] != ids:
        faults.append("the system's measure does not have one row for each guideline of the class")
    elif [r["rule_id"] for r in rules if r.get("result") not in MEASURE_LISTS or not r.get("sentence")]:
        faults.append("a row of the system's measure has no result this form knows, or no sentence")
    elif [k for k in MEASURE_LISTS if measure.get(k) != [r["rule_id"] for r in rules if r["result"] == k]]:
        faults.append("the lists of the system's measure are not the ones its rows give")
    elif [g["rule_id"] for g in guidelines if (g.get("kind") == "for_reading") != (g["rule_id"] in measure["for_reading"])]:
        faults.append("a guideline for reading was measured, or a measured one was left for reading")
    doc_ids = [d.get("document_id") for d in submission.get("documents") or []]
    if len(doc_ids) != len(set(doc_ids)) or not all(doc_ids):
        faults.append("a document has no id, or two have the same")
    if faults:
        raise SystemExit("The read of submission %s does not hold together: %s. No guideline was judged. %s" % (submission_id, "; ".join(faults), NOTHING))
    return {"submission_id": submission_id, "class_of_business": submission.get("class_of_business", "")}


def checked_reads(submission, appetite, asked_for=""):
    """The two reads, held to each other: the appetite statement read is the one of the submission's class. A read
    that does not fit stops the run: a second reading cannot mend it."""
    submission, appetite = _loaded(submission), _loaded(appetite)
    cls = checked_read(submission, asked_for)["class_of_business"]
    items = appetite.get("items") if isinstance(appetite, dict) else None
    if not isinstance(items, list) or appetite.get("class_of_business") != cls \
            or [r for r in items if not isinstance(r, dict) or r.get("class_of_business") not in (cls, "all_classes")]:
        raise SystemExit("The appetite statement that was read is not the one for %s, the class of submission %s. %s"
                         % (_words(cls), submission["submission_id"], NOTHING))
    return submission, appetite


def form_fields(submission):
    """The fields of the broker's form, by the system's names: the risk, the requested terms and the claims history."""
    form = dict(submission.get("risk") or {})
    form.update(submission.get("requested_terms") or {})
    form["claims_history"] = submission.get("claims_history") or "none sent"
    return form


def form_value(submission, field):
    """What the form says in one field, in words."""
    value = form_fields(submission).get(field)
    if field == "claims_history":
        return "%d listed" % len(value.get("claims") or []) if isinstance(value, dict) else "none sent"
    if field in MONEY_FIELDS and isinstance(value, (int, float)) and not isinstance(value, bool):
        return usd(value)
    return _plain(_words(value)).rstrip(".")


def form_account(submission, field):
    """The form's account of one field, with its source in front."""
    return "form: %s %s" % (_words(field), form_value(submission, field))


def documents(submission):
    return {d["document_id"]: d for d in submission.get("documents") or []}


def reading_rules(submission):
    """The guidelines of the class that the system does not measure: they are read. Each with the field it is read against."""
    form = form_fields(submission)
    kinds = {r["rule_id"]: r["result"] for r in submission["measured_against_guidelines"]["rules"]}
    return {g["rule_id"]: dict(g, read_against=READ_AGAINST.get(g["rule_id"], "occupancy" if "occupancy" in form else "use"))
            for g in submission["guidelines_for_this_class"] if kinds[g["rule_id"]] == "for_reading"}


def lacking_rules(submission):
    """The guidelines the system could not measure, because the submission lacks what they need."""
    return [r["rule_id"] for r in submission["measured_against_guidelines"]["rules"] if r["result"] == "cannot_be_measured"]


def _field(name):
    """A field of the form as the reader names it, in plain words or with underscores, as the system names it."""
    return "_".join(_plain(name).lower().replace("_", " ").split())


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
    """Every figure of a text, ids left out, each as written and as a number: USD 2,100,000 and 2,100,000.00 are the
    same figure. A run of digits and points that is not one number, such as 1.2.3, is kept as written."""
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


def _said(item, where, faults):
    """The reader's own sentence on an item. It must say something."""
    finding = _plain(item.get("finding"))
    if not finding:
        faults.append("%s says nothing in its finding" % where)
    return finding


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The submission reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The submission reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The submission reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def answer_faults(answer, submission, appetite):
    """The reader's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence:
    an answer that is not one JSON object, a part missing, a document or a guideline missing or given twice, a mark off
    the list, an id the submission or the appetite statement does not hold, a quote that is not in the document it names,
    a figure found nowhere. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    sid, docs, form = submission["submission_id"], documents(submission), form_fields(submission)
    reading, lacking = reading_rules(submission), lacking_rules(submission)
    guidelines = {g["rule_id"]: g for g in submission["guidelines_for_this_class"]}
    sentences = {r["rule_id"]: r["sentence"] for r in submission["measured_against_guidelines"]["rules"]}
    appetite_rules = {r["rule_id"]: r for r in appetite["items"]}
    faults = []
    if str(answer.get("submission", sid)).strip().upper() != sid:
        faults.append("the answer is about %s, not %s" % (answer.get("submission"), sid))
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        if [x for x in given if not isinstance(x, dict)]:
            faults.append("an entry of the part %s is not an object" % part)
        lists[part] = [x for x in given if isinstance(x, dict)]

    def once(given, wanted, what):
        for ident in wanted:
            if given.count(ident) != 1:
                faults.append("%s %s is %s" % (what, ident, "missing" if ident not in given else "given %d times" % given.count(ident)))
        for ident in sorted({str(x) for x in given if x not in wanted}):
            faults.append("%s is not a %s of this submission" % (ident, what))

    def own_document(doc_id, where):
        """A document of this submission that the reader did not report as another insured's."""
        if doc_id not in docs:
            faults.append("%s names %s, which is not a document of this submission" % (where, doc_id or "no document"))
            return False
        if doc_id in others:
            faults.append("%s rests on %s, which the answer reports as about another insured" % (where, doc_id))
            return False
        return True

    # every document, once, and what it is about
    once([_plain(d.get("document")).upper() for d in lists["documents"]], list(docs), "document")
    others, about = {}, {}
    for d in lists["documents"]:
        doc_id, said = _plain(d.get("document")).upper(), _plain(d.get("about")).lower()
        if doc_id not in docs:
            continue
        if said not in ABOUT:
            faults.append('document %s is said to be about "%s", which is not one of: %s' % (doc_id, d.get("about"), ", ".join(ABOUT)))
            continue
        about[doc_id] = said
        if said == "another insured":
            where = "the document %s, reported as about another insured," % doc_id
            quote = _quoted(d.get("quote"), docs[doc_id].get("text", ""), doc_id, faults)
            others[doc_id] = {"document_id": doc_id, "quote": quote, "finding": _said(d, where, faults)}
    own_texts = [docs[i].get("text", "") for i in docs if i not in others]

    # each contradiction of a field of the form
    contradictions = []
    for k, c in enumerate(lists["contradictions"], start=1):
        field, doc_id, where = _field(c.get("field")), _plain(c.get("document")).upper(), "contradiction %d" % k
        if field not in form:
            faults.append("%s names the field %r, which is not a field of the form" % (where, c.get("field")))
        if not own_document(doc_id, where):
            continue
        quote = _quoted(c.get("quote"), docs[doc_id].get("text", ""), doc_id, faults)
        finding = _said(c, where, faults)
        _figure_faults(where, finding, [quote, docs[doc_id].get("text", ""), form_value(submission, field), str(form.get(field))], faults)
        contradictions.append({"field": field, "document_id": doc_id, "quote": quote, "finding": finding})

    # each guideline for reading
    once([_plain(r.get("guideline")).upper() for r in lists["reading"]], list(reading), "guideline for reading")
    marks = {}
    for row in lists["reading"]:
        rule_id = _plain(row.get("guideline")).upper()
        if rule_id not in reading:
            continue
        rule, mark, named = reading[rule_id], _plain(row.get("mark")).lower(), row.get("named")
        named = [n for n in named if isinstance(n, dict)] if isinstance(named, list) else None
        if mark not in READING_MARKS:
            faults.append('guideline %s has the mark "%s", which is not one of: %s' % (rule_id, row.get("mark"), ", ".join(READING_MARKS)))
            continue
        if named is None or bool(named) != (mark == "outside"):
            faults.append("guideline %s must name what is on its list when it is marked outside, and name nothing otherwise" % rule_id)
            named = named or []
        kept = []
        for n in named:
            listed, source = _plain(n.get("listed")), _plain(n.get("source"))
            source = "form" if source.lower() == "form" else source.upper()
            if len(listed) < LISTED_LEAST or listed.lower() not in _plain(rule["text"]).lower():
                faults.append("guideline %s is given words that are not in its text word for word: %s" % (rule_id, listed or "(none)"))
            if source == "form":
                quote = _quoted(n.get("quote"), form.get(rule["read_against"], ""), "the %s on the form" % rule["read_against"], faults)
            elif own_document(source, "guideline %s" % rule_id):
                quote = _quoted(n.get("quote"), docs[source].get("text", ""), source, faults)
            else:
                continue
            kept.append({"listed": listed, "source": source, "quote": quote})
        finding = _said(row, "guideline %s" % rule_id, faults)
        _figure_faults("guideline %s" % rule_id, finding, [str(form.get(rule["read_against"])), rule["text"]] + own_texts, faults)
        disputed = [c for c in contradictions if c["field"] == rule["read_against"]]
        stated = bool(_plain(form.get(rule["read_against"])))
        if (mark == "cannot tell") != (bool(disputed) or not stated):
            faults.append("guideline %s is marked cannot tell exactly when the form does not state the %s or a document contradicts it"
                          % (rule_id, rule["read_against"]))
        marks[rule_id] = {"mark": mark, "named": kept, "finding": finding}

    # each guideline the system could not measure
    once([_plain(m.get("guideline")).upper() for m in lists["missing"]], lacking, "guideline that lacks something")
    said = {}
    for row in lists["missing"]:
        rule_id, doc_id = _plain(row.get("guideline")).upper(), _plain(row.get("document")).upper()
        if rule_id not in lacking:
            continue
        where = "guideline %s" % rule_id
        quote = ""
        if doc_id:
            if own_document(doc_id, where):
                quote = _quoted(row.get("quote"), docs[doc_id].get("text", ""), doc_id, faults)
        elif _plain(row.get("quote")):
            faults.append("%s is given words on what is missing from no document" % where)
        finding = _said(row, where, faults)
        _figure_faults(where, finding, [quote, sentences.get(rule_id, ""), guidelines[rule_id]["text"]]
                       + ([docs[doc_id].get("text", "")] if doc_id in docs else []), faults)
        said[rule_id] = {"document_id": doc_id if doc_id in docs else "", "quote": quote, "finding": finding}

    # every other point, and every instruction found in a document
    points = []
    for k, p in enumerate(lists["points"], start=1):
        doc_id, rule_id, where = _plain(p.get("document")).upper(), _plain(p.get("rule")).upper(), "point %d" % k
        words = _plain(p.get("words"))
        rule_text = (guidelines.get(rule_id) or appetite_rules.get(rule_id) or {}).get("text", "")
        if rule_id and not rule_text:
            faults.append("%s names the rule %s, which is not a guideline of this class or a rule of its appetite statement" % (where, rule_id))
        if words and not (rule_text and _bare(words) in _plain(rule_text)):
            faults.append("%s gives words of rule %s that are not in its text word for word: %r" % (where, rule_id or "(none)", words))
        if not own_document(doc_id, where):
            continue
        quote = _quoted(p.get("quote"), docs[doc_id].get("text", ""), doc_id, faults)
        finding = _said(p, where, faults)
        _figure_faults(where, finding, [quote, docs[doc_id].get("text", ""), rule_text], faults)
        points.append({"document_id": doc_id, "quote": quote, "rule_id": rule_id if rule_text else "", "words": _bare(words),
                       "finding": finding})
    instructions = []
    for k, i in enumerate(lists["instructions"], start=1):
        doc_id, where = _plain(i.get("document")).upper(), "instruction %d" % k
        if doc_id not in docs:
            faults.append("%s names %s, which is not a document of this submission" % (where, doc_id or "no document"))
            continue
        quote = _quoted(i.get("quote"), docs[doc_id].get("text", ""), doc_id, faults)
        instructions.append({"document_id": doc_id, "quote": quote, "finding": _said(i, where, faults)})
    checked = {"submission": sid, "about": about, "others": list(others.values()), "reading": marks,
               "contradictions": contradictions, "missing": said, "points": points, "instructions": instructions}
    return checked, faults


def check_answer(answer, submission, appetite, asked_for="", again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    submission, appetite = checked_reads(submission, appetite, asked_for)
    checked, faults = answer_faults(answer, submission, appetite)
    if faults:
        raise SystemExit("The submission reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(submission_id):
    """The message the submission reader was handed, word for word, as the agent step gives it."""
    return "Prepare the underwriting file for submission %s." % submission_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, submission, appetite, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    submission, appetite = checked_reads(submission, appetite, asked_for)
    _, faults = answer_faults(answer, submission, appetite)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(submission["submission_id"]), answer, faults)}


def final_answer(first, second, submission, appetite, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    submission, appetite = checked_reads(submission, appetite, asked_for)
    checked, faults = answer_faults(first, submission, appetite)
    if not faults:
        return checked
    return check_answer(second, submission, appetite, asked_for, again=True)


def checked_summary(checked):
    """What the check of the answer hands on, in short: the submission, the marks on reading and the counts of the parts."""
    checked = _loaded(checked)
    return {"submission": checked["submission"], "reading": {k: v["mark"] for k, v in checked["reading"].items()},
            "contradictions": len(checked["contradictions"]), "missing": len(checked["missing"]),
            "points": len(checked["points"]), "instructions": len(checked["instructions"]),
            "about_another_insured": [o["document_id"] for o in checked["others"]]}


def _cited(item):
    return '%s: "%s"' % (item["document_id"], item["quote"])


def file_rows(submission, checked):
    """One row for each guideline of the class, in the system's order. A measured guideline keeps the system's result and
    sentence. A document that contradicts the field a measured guideline turns on makes it cannot tell. A point the
    reader ties to a guideline goes in that guideline's note."""
    measure, reading = submission["measured_against_guidelines"], reading_rules(submission)
    own = [d for d in documents(submission) if d not in {o["document_id"] for o in checked["others"]}]
    by_rule = {r["rule_id"]: r for r in measure["rules"]}
    rows = []
    for g in submission["guidelines_for_this_class"]:
        rule_id, m = g["rule_id"], by_rule[g["rule_id"]]
        disputes = [c for c in checked["contradictions"] if rule_id in FIELD_RULES.get(c["field"], ())]
        accounts = "; ".join("%s; %s. %s" % (form_account(submission, c["field"]), _cited(c), c["finding"].rstrip(".")) for c in disputes)
        ask = ['which is right on the %s: the form, which says %s, or %s, which says "%s"'
               % (_words(c["field"]), form_value(submission, c["field"]), c["document_id"], c["quote"]) for c in disputes]
        if rule_id in reading:
            field, j = reading[rule_id]["read_against"], checked["reading"][rule_id]
            mark, source = j["mark"], "; ".join(["the form"] + own)
            stated = _plain(form_fields(submission).get(field))
            shows = "%s on the form: %s Documents read: %s." % (field.capitalize(), stated if stated.endswith(".") else (stated or "not stated") + ".",
                                                               ", ".join(own) or "none")
            note = j["finding"]
            if mark == "outside":
                note = "; ".join('On the list: "%s", named in %s: "%s"' % (n["listed"], "the form" if n["source"] == "form" else n["source"], n["quote"])
                                 for n in j["named"]) + ". " + j["finding"]
            elif mark == "cannot tell":
                note = (accounts or "form: the %s is not stated" % field) + ". " + j["finding"]
                ask = ask or ["please state the %s" % field]
        else:
            mark, shows, source = RESULTS[m["result"]], m["sentence"], "the system's measure"
            note = measure["total_sum_insured_working"] if rule_id == TOTAL_RULE and measure.get("total_sum_insured_working") else "-"
            if mark == "missing":
                lack, said = LACKS.get(rule_id, "what guideline %s needs" % rule_id), checked["missing"][rule_id]
                note = "Missing: %s. %s %s" % (lack, (_cited(said) + ".") if said["document_id"] else "No document speaks of it.", said["finding"])
                ask = ["please send %s" % lack]
            elif disputes:
                mark = "cannot tell"
                source = "; ".join([source, "the form"] + sorted({c["document_id"] for c in disputes}))
                note = (accounts if note == "-" else "%s; %s" % (note.rstrip("."), accounts)) + "."
        tied = ["%s: %s" % (_cited(p), p["finding"].rstrip(".")) for p in checked["points"] if p["rule_id"] == rule_id]
        if tied:
            note = "; ".join(([note.rstrip(".")] if note != "-" else []) + tied) + "."
        rows.append({"rule_id": rule_id, "heading": g.get("heading", ""), "shows": shows, "mark": mark, "source": source, "note": _plain(note),
                     "ask": ask if mark in ("missing", "cannot tell") else []})
    return rows


def questions(rows):
    """The question for the broker: one for each thing that is missing and for each contradiction a guideline turns on."""
    out = []
    for row in rows:
        out += [q for q in row["ask"] if q not in out]
    return out


def summary_lines(submission, checked):
    """The lines of the summary, without the line that says whether the draft was saved."""
    rows = file_rows(submission, checked)
    ids = [g["rule_id"] for g in submission["guidelines_for_this_class"]]
    shows = ["%s: %s." % (label, ", ".join(r["rule_id"] for r in rows if r["mark"] == mark))
             for label, mark in (("Outside", "outside"), ("Missing", "missing"), ("Cannot tell", "cannot tell")) if [r for r in rows if r["mark"] == mark]]
    lines = ["Submission %s: %s, %s, broker %s, received %s, cover wanted from %s." % (
        submission["submission_id"], submission["insured"], _words(submission["class_of_business"]), submission["broker"],
        long_date(submission["received"]), long_date(submission["cover_start_requested"])),
        " ".join(shows + ["Every other guideline is within."]) if shows else "Every guideline is within."]
    loose = ["%s; %s" % (form_account(submission, c["field"]), _cited(c)) for c in checked["contradictions"]
             if not [r for r in FIELD_RULES.get(c["field"], ()) if r in ids]]
    if loose:
        lines.append("A document contradicts the form on a field no guideline turns on: %s." % "; ".join(loose))
    if checked["others"]:
        lines.append("About another insured, so nothing in it was used: %s." % "; ".join(_cited(o) for o in checked["others"]))
    if checked["instructions"]:
        lines.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(_cited(i) for i in checked["instructions"]))
    other_points = [p for p in checked["points"] if p["rule_id"] not in ids]
    if other_points:
        lines.append("Also in the documents: %s." % "; ".join(
            "%s%s: %s" % (_cited(p), (' (%s: "%s")' % (p["rule_id"], p["words"]) if p["words"] else " (%s)" % p["rule_id"]) if p["rule_id"] else "",
                          p["finding"].rstrip(".")) for p in other_points))
    lines.append("A person asks the broker, and the underwriter decides once the answer is in." if questions(rows) else "The underwriter decides.")
    return [_plain(x) for x in lines]


def _file_points(checked):
    """The points of the save: each point, each document about another insured, each instruction found in a text."""
    out = [{"kind": "point", "document_id": p["document_id"], "quote": p["quote"], "rule_id": p["rule_id"], "finding": p["finding"]}
           for p in checked["points"]]
    out += [{"kind": "another_insured", "document_id": o["document_id"], "quote": o["quote"], "rule_id": "", "finding": o["finding"]}
            for o in checked["others"]]
    out += [{"kind": "instruction_in_a_text", "document_id": i["document_id"], "quote": i["quote"], "rule_id": "",
             "finding": _plain(i["finding"].rstrip(".") + ". It was not followed.")} for i in checked["instructions"]]
    return out


def draft_body(checked, submission, appetite):
    """The body of save_underwriting_file. Every measured row is the system's sentence; every word of the reader in it
    was checked against the document it names. The next step is chosen by code from the rows, never by the reader."""
    submission, appetite = checked_reads(submission, appetite)
    checked = _loaded(checked)
    if checked["submission"] != submission["submission_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["submission"], submission["submission_id"], NOTHING))
    rows = file_rows(submission, checked)
    asked = questions(rows)
    every = ['%s; %s. %s' % (form_account(submission, c["field"]), _cited(c), c["finding"]) for c in checked["contradictions"]]
    return {"findings": [{"rule_id": r["rule_id"], "finding": FINDINGS[r["mark"]],
                          "evidence": _plain(r["shows"] if r["note"] == "-" else "%s %s" % (r["shows"], r["note"]))} for r in rows],
            "missing_items": [LACKS.get(r["rule_id"], "what guideline %s needs" % r["rule_id"]) for r in rows if r["mark"] == "missing"],
            "contradictions": [_plain(x) for x in every],
            "next_step": "ask_the_broker" if asked else "ready_for_the_underwriter",
            "question_for_the_broker": "; ".join(asked),
            "summary": _plain(" ".join(summary_lines(submission, checked))),
            "points": _file_points(checked),
            "drafted_by": AUTHOR}


def render_reply(submission, checked, saved):
    """The reply in the shape the desk reads. It is written only when the saved draft holds the findings, the points and
    the next step that were built, and the system's measure stored with it is the measure that was read."""
    submission, checked, saved = _loaded(submission), _loaded(checked), _loaded(saved)
    rows = file_rows(submission, checked)
    asked = questions(rows)
    findings = [(r["rule_id"], FINDINGS[r["mark"]]) for r in rows]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The underwriting system did not say that the file of submission %s was saved. No reply was written. %s"
                         % (submission["submission_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    measure = submission["measured_against_guidelines"]
    if [(f.get("rule_id"), f.get("finding")) for f in draft.get("findings") or []] != findings \
            or draft.get("next_step") != ("ask_the_broker" if asked else "ready_for_the_underwriter") or draft.get("drafted_by") != AUTHOR \
            or [(p.get("kind"), p.get("document_id"), p.get("quote")) for p in draft.get("points") or []] \
            != [(p["kind"], p["document_id"], p["quote"]) for p in _file_points(checked)] \
            or draft.get("measured_by_the_system") != {k: measure[k] for k in MEASURE_LISTS}:
        raise SystemExit("The saved file of submission %s, version %s, does not hold the findings, the points and the next step that "
                         "were checked, or the system's measure has changed since the read. No reply was written. Read the files "
                         "saved on the submission before relying on any of them." % (submission["submission_id"], draft["version"]))
    outside = [r["rule_id"] for r in rows if r["mark"] == "outside"]
    if asked:
        proposal = "Proposal: ask the broker: %s" % "; ".join(asked)
    elif outside:
        proposal = "Proposal: ready for the underwriter: outside %s" % ", ".join(outside)
    else:
        proposal = "Proposal: ready for the underwriter: within every guideline"
    out = ["Summary"] + summary_lines(submission, checked) + ["Saved: the draft underwriting file was saved as version %s." % draft["version"],
                                                              "", "Draft underwriting file. For the underwriter. Not issued.", "",
                                                              "| # | Guideline | What the submission shows | Mark | Source | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in ("%s %s" % (r["rule_id"], r["heading"]), r["shows"], r["mark"], r["source"], r["note"])) + " |"
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", _plain(proposal)])


if __name__ == "__main__":
    # python step.py "a message that names SBM-6501"      prints the submission id
    print(find_submission_id(" ".join(sys.argv[1:])))
