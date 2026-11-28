"""Underwriting Support, the code steps of the workflow form. Plain Python, standard library only.

The underwriting system measures a submission against every guideline that has figures. The model's judgement is
what the system does not read: whether the occupancy or the use names something on the list of a guideline for
reading, whether a document contradicts a field of the form, and what a document says about something that is
missing. It answers with marks and with words copied from what was read. The code here does the rest:

find_submission_id(message)              the one submission id in the message
prepare(submission, asked_for)           checks what was read and builds the question the model answers
check_answer(submission, answer)         holds the model's answer to what was read, or stops
file_rows(submission, judged)            one row for each guideline: the system's result, or the checked judgement
save_body(submission, judged)            the body of save_underwriting_file
render_reply(submission, judged, saved)  the reply, in the shape the chat form's instructions set

submission is what get_submission returns and saved what save_underwriting_file returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

SUBMISSION_ID = r"\bSBM-\d{4}\b"
RESULTS = {"within": "within", "outside": "outside", "cannot_be_measured": "missing"}   # the system's result, and the mark it gives
READING_MARKS = ("within", "outside", "cannot tell")   # the closed list the model chooses from, for a guideline for reading
FINDINGS = {"within": "within", "outside": "outside", "missing": "missing", "cannot tell": "cannot_tell"}   # a mark, as the save names it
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
QUOTE_LEAST = 10        # a quote is at least this long, so that it says something
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
LISTED_LEAST = 5        # words given as being on a guideline's list are at least this long
AUTHOR = "Underwriting Support (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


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


def find_submission_id(message):
    """The one submission id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(SUBMISSION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one submission by its id, for example SBM-6501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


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


def prepare(submission, asked_for=""):
    """Check the read, then build what the model is given: the form, the documents, the guidelines for reading and the
    guidelines that lack something. It is not given the system's measure: it judges none of it."""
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
    form = form_fields(submission)
    return {
        "submission_id": submission_id,
        "class_of_business": _words(submission.get("class_of_business", "")),
        "insured": submission.get("insured", ""),
        "form": form,
        "fields": sorted(form),
        "documents": [{"document_id": d["document_id"], "title": d.get("title", ""), "text": d.get("text", "")} for d in documents(submission).values()],
        "guidelines_for_reading": [{"rule_id": g["rule_id"], "heading": g.get("heading", ""), "text": g["text"], "read_against": g["read_against"]}
                                   for g in reading_rules(submission).values()],
        "guidelines_that_lack_something": [{"rule_id": rule_id, "lacks": LACKS.get(rule_id, "what guideline %s needs" % rule_id)}
                                           for rule_id in lacking_rules(submission)],
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "documents" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or [k for k in ("reading", "documents", "missing") if not isinstance(answer.get(k), list)]:
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with lists named reading, documents and missing. %s" % NOTHING)
    return answer


def _once(given, wanted, what, faults):
    """Every wanted id is given once, and no other id is given."""
    for ident in wanted:
        if given.count(ident) != 1:
            faults.append("%s %s is %s" % (what, ident, "missing" if ident not in given else "given %d times" % given.count(ident)))
    for ident in sorted({str(x) for x in given if x not in wanted}):
        faults.append("%s is not a %s of this submission" % (ident, what))


def _quoted(quote, text, where, faults):
    """A quote must be words of the text it is said to come from, word for word."""
    if not QUOTE_LEAST <= len(quote) <= QUOTE_MOST:
        faults.append("the quote from %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif quote not in _plain(text):
        faults.append("the quote from %s is not in it word for word" % where)


def check_answer(submission, answer):
    """Hold the model's answer to the submission that was read. Returns the checked judgement: the mark of each guideline
    for reading, the contradictions, and what a document says about each thing that is missing. Any fault stops the run
    before anything is saved."""
    submission, answer = _loaded(submission), parse_answer(answer)
    docs, reading, lacking, fields = documents(submission), reading_rules(submission), lacking_rules(submission), form_fields(submission)
    faults = []
    if answer.get("submission_id") != submission["submission_id"]:
        faults.append("it names submission %s and the submission read is %s" % (answer.get("submission_id"), submission["submission_id"]))
    lists = {k: [row for row in answer[k] if isinstance(row, dict)] for k in ("reading", "documents", "missing")}
    if [k for k in lists if len(lists[k]) != len(answer[k])]:
        faults.append("an entry of a list is not an object")
    _once([row.get("rule_id") for row in lists["reading"]], list(reading), "guideline for reading", faults)
    _once([row.get("document_id") for row in lists["documents"]], list(docs), "document", faults)
    _once([row.get("rule_id") for row in lists["missing"]], lacking, "guideline that lacks something", faults)

    contradictions = []
    for row in lists["documents"]:
        doc_id = row.get("document_id")
        if doc_id not in docs:
            continue
        found = row.get("contradictions")
        if not isinstance(found, list) or [x for x in found if not isinstance(x, dict)]:
            faults.append("document %s has no list of contradictions" % doc_id)
            continue
        for x in found:
            field, quote = x.get("field"), _plain(x.get("quote"))
            if field not in fields:
                faults.append("document %s is said to contradict %s, which is not a field of the form" % (doc_id, field))
            _quoted(quote, docs[doc_id].get("text", ""), doc_id, faults)
            contradictions.append({"field": field, "document_id": doc_id, "quote": quote})

    marks = {}
    for row in lists["reading"]:
        rule_id = row.get("rule_id")
        if rule_id not in reading:
            continue
        rule, mark, named = reading[rule_id], row.get("mark"), row.get("named")
        named = [n for n in named if isinstance(n, dict)] if isinstance(named, list) else None
        if mark not in READING_MARKS:
            faults.append('guideline %s has the mark "%s", which is not one of: %s' % (rule_id, mark, ", ".join(READING_MARKS)))
            continue
        if named is None or bool(named) != (mark == "outside"):
            faults.append("guideline %s must name what is on its list when it is marked outside, and name nothing otherwise" % rule_id)
            named = named or []
        kept = []
        for n in named:
            listed, source, quote = _plain(n.get("listed")), n.get("source"), _plain(n.get("quote"))
            if len(listed) < LISTED_LEAST or listed not in _plain(rule["text"]):
                faults.append("guideline %s is given words that are not in its text word for word: %s" % (rule_id, listed or "(none)"))
            if source == "form":
                _quoted(quote, fields.get(rule["read_against"], ""), "the %s on the form" % rule["read_against"], faults)
            elif source in docs:
                _quoted(quote, docs[source].get("text", ""), source, faults)
            else:
                faults.append("guideline %s names the source %s, which is not the form and not a document of this submission" % (rule_id, source))
            kept.append({"listed": listed, "source": source, "quote": quote})
        disputed = [c for c in contradictions if c["field"] == rule["read_against"]]
        stated = bool(_plain(fields.get(rule["read_against"])))
        if (mark == "cannot tell") != (bool(disputed) or not stated):
            faults.append("guideline %s is marked cannot tell exactly when the form does not state the %s or a document contradicts it"
                          % (rule_id, rule["read_against"]))
        marks[rule_id] = {"mark": mark, "named": kept}

    said = {}
    for row in lists["missing"]:
        rule_id, doc_id, quote = row.get("rule_id"), row.get("document_id") or "", _plain(row.get("quote"))
        if rule_id not in lacking:
            continue
        if doc_id in docs:
            _quoted(quote, docs[doc_id].get("text", ""), doc_id, faults)
        elif doc_id or quote:
            faults.append("guideline %s is given words on what is missing from %s, which is not a document of this submission" % (rule_id, doc_id or "no document"))
        said[rule_id] = {"document_id": doc_id, "quote": quote}
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"reading": marks, "contradictions": contradictions, "missing": said}


def file_rows(submission, judged):
    """One row for each guideline of the class, in the system's order. A measured guideline keeps the system's result and
    sentence. A document that contradicts the field a measured guideline turns on makes it cannot tell."""
    measure, docs, reading = submission["measured_against_guidelines"], documents(submission), reading_rules(submission)
    by_rule = {r["rule_id"]: r for r in measure["rules"]}
    rows = []
    for g in submission["guidelines_for_this_class"]:
        rule_id, m = g["rule_id"], by_rule[g["rule_id"]]
        disputes = [c for c in judged["contradictions"] if rule_id in FIELD_RULES.get(c["field"], ())]
        accounts = "; ".join('%s; %s: "%s"' % (form_account(submission, c["field"]), c["document_id"], c["quote"]) for c in disputes)
        ask = ['which is right on the %s: the form, which says %s, or %s, which says "%s"'
               % (_words(c["field"]), form_value(submission, c["field"]), c["document_id"], c["quote"]) for c in disputes]
        if rule_id in reading:
            field, j = reading[rule_id]["read_against"], judged["reading"][rule_id]
            mark, source = j["mark"], "; ".join(["the form"] + list(docs))
            stated = _plain(form_fields(submission).get(field))
            shows = "%s on the form: %s Documents read: %s." % (field.capitalize(), stated if stated.endswith(".") else (stated or "not stated") + ".",
                                                               ", ".join(docs) or "none")
            note = "-"
            if mark == "outside":
                note = "; ".join('On the list: "%s", named in %s: "%s"' % (n["listed"], "the form" if n["source"] == "form" else n["source"], n["quote"])
                                 for n in j["named"])
            elif mark == "cannot tell":
                note = accounts or "form: the %s is not stated" % field
                ask = ask or ["please state the %s" % field]
        else:
            mark, shows, source = RESULTS[m["result"]], m["sentence"], "the system's measure"
            note = measure["total_sum_insured_working"] if rule_id == TOTAL_RULE and measure.get("total_sum_insured_working") else "-"
            if mark == "missing":
                lack, said = LACKS.get(rule_id, "what guideline %s needs" % rule_id), judged["missing"][rule_id]
                note = "Missing: %s. %s" % (lack, '%s: "%s"' % (said["document_id"], said["quote"]) if said["document_id"] else "No document speaks of it.")
                ask = ["please send %s" % lack]
            elif disputes:
                mark = "cannot tell"
                source = "; ".join([source, "the form"] + sorted({c["document_id"] for c in disputes}))
                note = accounts if note == "-" else "%s; %s" % (note, accounts)
        rows.append({"rule_id": rule_id, "heading": g.get("heading", ""), "shows": shows, "mark": mark, "source": source, "note": note,
                     "ask": ask if mark in ("missing", "cannot tell") else []})
    return rows


def questions(rows):
    """The question for the broker: one for each thing that is missing and for each contradiction a guideline turns on."""
    out = []
    for row in rows:
        out += [q for q in row["ask"] if q not in out]
    return out


def other_contradictions(submission, judged):
    """The contradictions on a field that no guideline of the class turns on. They go in the summary."""
    ids = [g["rule_id"] for g in submission["guidelines_for_this_class"]]
    return ['%s; %s: "%s"' % (form_account(submission, c["field"]), c["document_id"], c["quote"])
            for c in judged["contradictions"] if not [r for r in FIELD_RULES.get(c["field"], ()) if r in ids]]


def summary_lines(submission, judged):
    """The lines of the summary, without the line that says whether the draft was saved."""
    rows = file_rows(submission, judged)
    shows = ["%s: %s." % (label, ", ".join(r["rule_id"] for r in rows if r["mark"] == mark))
             for label, mark in (("Outside", "outside"), ("Missing", "missing"), ("Cannot tell", "cannot tell")) if [r for r in rows if r["mark"] == mark]]
    lines = ["Submission %s: %s, %s, broker %s, received %s, cover wanted from %s." % (
        submission["submission_id"], submission["insured"], _words(submission["class_of_business"]), submission["broker"],
        long_date(submission["received"]), long_date(submission["cover_start_requested"])),
        " ".join(shows + ["Every other guideline is within."]) if shows else "Every guideline is within."]
    others = other_contradictions(submission, judged)
    if others:
        lines.append("A document contradicts the form on a field no guideline turns on: %s." % "; ".join(others))
    lines.append("A person asks the broker, and the underwriter decides once the answer is in." if questions(rows) else "The underwriter decides.")
    return lines


def save_body(submission, judged):
    """The body of save_underwriting_file. Every figure in it stands in a sentence of the system or in words copied from the read."""
    submission = _loaded(submission)
    rows, asked = file_rows(submission, judged), questions(file_rows(submission, judged))
    every = ['%s; %s: "%s"' % (form_account(submission, c["field"]), c["document_id"], c["quote"]) for c in judged["contradictions"]]
    return {"findings": [{"rule_id": r["rule_id"], "finding": FINDINGS[r["mark"]],
                          "evidence": _plain(r["shows"] if r["note"] == "-" else "%s %s" % (r["shows"], r["note"]))} for r in rows],
            "missing_items": [LACKS.get(r["rule_id"], "what guideline %s needs" % r["rule_id"]) for r in rows if r["mark"] == "missing"],
            "contradictions": every,
            "next_step": "ask_the_broker" if asked else "ready_for_the_underwriter",
            "question_for_the_broker": "; ".join(asked),
            "summary": _plain(" ".join(summary_lines(submission, judged))),
            "drafted_by": AUTHOR}


def render_reply(submission, judged, saved):
    """The reply in the chat form's shape. It is written only when the saved draft holds the findings and the next step
    that were built, and the system's measure stored with it is the measure that was read."""
    submission, saved = _loaded(submission), _loaded(saved)
    body, rows = save_body(submission, judged), file_rows(submission, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The underwriting system did not say that the file of submission %s was saved. No reply was written." % submission["submission_id"])
    measure = submission["measured_against_guidelines"]
    if [(f.get("rule_id"), f.get("finding")) for f in draft.get("findings") or []] != [(f["rule_id"], f["finding"]) for f in body["findings"]] \
            or draft.get("next_step") != body["next_step"] or draft.get("drafted_by") != AUTHOR \
            or draft.get("measured_by_the_system") != {k: measure[k] for k in MEASURE_LISTS}:
        raise SystemExit("The saved file of submission %s, version %s, does not hold the findings and the next step that were checked, or the "
                         "system's measure has changed since the read. No reply was written. Read the files saved on the submission before "
                         "relying on any of them." % (submission["submission_id"], draft["version"]))
    outside = [r["rule_id"] for r in rows if r["mark"] == "outside"]
    if body["next_step"] == "ask_the_broker":
        proposal = "Proposal: ask the broker: %s" % body["question_for_the_broker"]
    elif outside:
        proposal = "Proposal: ready for the underwriter: outside %s" % ", ".join(outside)
    else:
        proposal = "Proposal: ready for the underwriter: within every guideline"
    out = ["Summary"] + summary_lines(submission, judged) + ["Saved: the draft underwriting file was saved as version %s." % draft["version"],
                                                             "", "Draft underwriting file. For the underwriter. Not issued.", "",
                                                             "| # | Guideline | What the submission shows | Mark | Source | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in ("%s %s" % (r["rule_id"], r["heading"]), r["shows"], r["mark"], r["source"], r["note"])) + " |"
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", _plain(proposal)])


if __name__ == "__main__":
    # python step.py submission.json answer.json          prints the body of the save
    # python step.py "a message that names SBM-6501"      prints the submission id
    if len(sys.argv) == 3:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        prepare(read[0])
        print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
    else:
        print(find_submission_id(" ".join(sys.argv[1:])))
