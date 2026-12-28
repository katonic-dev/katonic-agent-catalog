"""Third-Party Risk Assessment, the code steps of the workflow. Plain Python, standard library only.

A supplier assessment names a supplier and lists the documents it sent: its answers to the bank's questionnaire, an
assurance report or a certificate, a continuity test summary, a contract extract and others. The audit system gives the
requirements of the standard MTB-STD-041 that apply to the supplier's tier and works out every date the documents
record against the bank date. No system reads the documents. The evidence assessor, a published model agent with the
plain reads of the audit system, opens the documents it chooses for each requirement and answers with one JSON object:
for each requirement a mark (met, partly met, not met, no evidence), the supplier's answer, the words of the documents
the mark rests on, its finding and questions for the third-party risk officer, and any words in a document aimed at an
automated assessor. These functions are the controls around it: they hold the answer to the documents, to the
requirements and to the system's dates, choose the proposal by the bank's rule, and write the reply.

find_assessment_id(message)              the one supplier assessment id in the message
checked_read(assessment, asked_for)      holds the read to the assessment asked for; gives the supplier to read
read_answer(text)                        the agent's reply as one JSON object, or stop
answer_faults(case, answer)              the answer held to the reads, and its faults
first_check(answer, *reads, asked_for)   the first check: whether it passed, the faults, the message of the second reading
final_answer(first, second, *reads, asked_for)
                                         the answer the rest of the graph uses: the first where it passed, else the
                                         second, held to the same check, or stop
checked_summary(checked)                 what was checked, in short
draft_body(checked, *reads)              the arguments of the save: findings, instructions, proposal, text, author
render_reply(assessment, body, saved)    the reply, once the system says the draft was saved

The reads are assessment (get_supplier_assessment), supplier (get_supplier), requirements (get_supplier_requirements),
evidence (list_supplier_evidence with with_text=true) and dates (work_out_supplier_dates); saved is what
save_supplier_assessment returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the evidence assessor once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

ASSESSMENT_ID = r"\bTPA-\d{4}\b"
DOCUMENT_ID = r"^TPD-\d{4}$"
ANY_ID = r"\b(?:TPA|TPD|SUP|MTB-[A-Z]{3})-\d+\b"
STANDARD = "MTB-STD-041"
AUTHOR = "Third-Party Risk Assessment (model-led)"
NOTHING = "Nothing was saved."
MARKS = ("met", "partly met", "not met", "no evidence")
SHOWN = ("met", "partly met")
LISTED = ("not met", "partly met", "no evidence")
INDEPENDENT = ("assurance report", "certificate")
END_MARKS = " .,;:!?\"'"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
WORDS_DATE = r"\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b"
ISO_DATE = r"\b(\d{4})-(\d{2})-(\d{2})\b"
NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
# Each limit of the standard that a figure in a quote can miss: the unit, the figure, and which way the limit runs.
LIMITS = {"2.4": ("hours", 24, "at most"), "2.5": ("days", 30, "at most"), "3.2": ("days", 30, "at least"),
          "3.3": ("days", 60, "at most"), "4.2": ("hours", 4, "at most"), "5.4": ("USD", 5000000, "at least")}
UNITS = {"hours": r"\b(\d+(?:\.\d+)?) hours?\b", "days": r"\b(\d+) days?\b", "USD": r"\bUSD ([\d,]+(?:\.\d+)?)\b"}
TODO = {"not met": "send evidence that the requirement is met, or meet it and send that evidence",
        "partly met": "send evidence that covers the rest of what the requirement asks",
        "no evidence": "send the evidence for this requirement"}
CHECK = {"met": "Check: that the words quoted are the supplier's current position.",
         "partly met": "Check: what part of the requirement the evidence does not show.",
         "not met": "Check: the words quoted against the requirement, and what the supplier must send or do.",
         "no evidence": "Check: ask the supplier for the evidence."}
HEADING = "Draft assessment. For review by the third-party risk officer. Not issued."
TABLE_HEAD = ("| # | Requirement | Standard | Supplier's answer | Evidence relied on | Mark | Reason and what the officer "
              "should check |\n|---|---|---|---|---|---|---|")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote or an answer was refused, read the document again with "
          "your tools and copy the words exactly as it gives them. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain quote marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _listed(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def day(iso):
    """2026-11-24 as 24 November 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def find_assessment_id(message):
    """The one supplier assessment id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(ASSESSMENT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one supplier assessment by its id, for example TPA-3001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(assessment, asked_for=""):
    """The read of the assessment, held to the assessment asked for. Gives the id of its supplier."""
    assessment = _loaded(assessment)
    if not isinstance(assessment, dict) or not assessment.get("assessment_id"):
        raise SystemExit("The read of the supplier assessment did not come back as one assessment. %s" % NOTHING)
    if asked_for and assessment["assessment_id"] != asked_for:
        raise SystemExit("The message names %s and the assessment that was read is %s. %s"
                         % (asked_for, assessment["assessment_id"], NOTHING))
    missing = [k for k in ("supplier_id", "supplier_name", "planned_start", "questionnaire_id", "document_ids", "status")
               if k not in assessment]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the assessment is written from. %s"
                         % (assessment["assessment_id"], ", ".join(missing), NOTHING))
    return {"supplier_id": assessment["supplier_id"]}


def case_of(assessment, supplier, requirements, evidence, dates, asked_for=""):
    """The five reads as one case, held to each other: the supplier is the assessment's, the requirements, the documents
    and the dates are the assessment's, and every document it lists is read whole. A read that does not fit stops the
    run: a second reading cannot mend it."""
    assessment, supplier, requirements = _loaded(assessment), _loaded(supplier), _loaded(requirements)
    evidence, dates = _loaded(evidence), _loaded(dates)
    checked_read(assessment, asked_for)
    aid = assessment["assessment_id"]
    if not isinstance(supplier, dict) or supplier.get("supplier_id") != assessment["supplier_id"]:
        raise SystemExit("The supplier that was read is not %s, the supplier of %s. %s" % (assessment["supplier_id"], aid, NOTHING))
    for name, read in (("requirements", requirements), ("documents", evidence), ("dates", dates)):
        if not isinstance(read, dict) or read.get("assessment_id") != aid:
            raise SystemExit("The read of the %s is not that of %s. %s" % (name, aid, NOTHING))
    if requirements.get("tier") != supplier.get("tier") or not requirements.get("requirements"):
        raise SystemExit("The requirements that were read are not those of the supplier's tier. %s" % NOTHING)
    docs = {}
    for doc in evidence.get("items") or []:
        if not isinstance(doc.get("paragraphs"), list):
            raise SystemExit("The documents of %s were read without their words. Read them with with_text set to true. %s"
                             % (aid, NOTHING))
        docs[doc["document_id"]] = doc
    if list(docs) != list(assessment["document_ids"]):
        raise SystemExit("The documents read are not the documents %s lists. %s" % (aid, NOTHING))
    by_doc = {}
    for item in dates.get("items") or []:
        if item.get("document_id") not in docs:
            raise SystemExit("The dates name %s, which is not a document of %s. %s" % (item.get("document_id"), aid, NOTHING))
        by_doc.setdefault(item["document_id"], []).append(item)
    rules = [requirements["applies_by"], requirements["rule_on_evidence"]] + list(requirements["who_decides"])
    return {"assessment": assessment, "supplier": supplier, "aid": aid, "tier": supplier["tier"],
            "requirements": [(r["requirement"], r["text"]) for r in requirements["requirements"]],
            "rules": {r["clause"]: r["text"] for r in rules}, "issued": requirements.get("issued", ""),
            "docs": docs, "dates": by_doc, "bank_date": dates.get("bank_date", ""),
            "questionnaire": assessment["questionnaire_id"]}


def _texts(doc):
    """The words of one document a quote may come from: its title and each paragraph, each on one line."""
    return [_plain(doc.get("title"))] + [_plain(p.get("text")) for p in doc["paragraphs"]]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a document when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _bare(words)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The evidence assessor did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The evidence assessor's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The evidence assessor did not answer with one JSON object. %s" % NOTHING)
    return answer


def _figures(text):
    """The dates (day, month, year) and the other figures a text gives. Ids and clause numbers of the standard are kept
    apart by the caller."""
    text = re.sub(ANY_ID, " ", _plain(text))
    dates = {(int(d), MONTHS.index(m) + 1, int(y)) for d, m, y in re.findall(WORDS_DATE, text)}
    text = re.sub(WORDS_DATE, " ", text)
    dates |= {(int(dd), int(mm), int(yy)) for yy, mm, dd in re.findall(ISO_DATE, text)}
    text = re.sub(ISO_DATE, " ", text)
    return dates, {float(n.replace(",", "")) for n in re.findall(NUMBER, text)}


def _unfound(said, held):
    """The dates and figures of a sentence that none of the texts held gives, as written."""
    dates, numbers = _figures(said)
    held_dates, held_numbers = set(), set()
    for text in held:
        d, n = _figures(text)
        held_dates |= d
        held_numbers |= n
    out = ["%d %s %d" % (d, MONTHS[m - 1], y) for d, m, y in sorted(dates) if (d, m, y) not in held_dates]
    return out + ["%g" % n for n in sorted(numbers) if n not in held_numbers]


def _date_items(case, did):
    return case["dates"].get(did, [])


def _limit_faults(clause, quotes):
    """A requirement marked met whose words give a figure that misses the standard's limit."""
    if clause not in LIMITS:
        return []
    unit, limit, way = LIMITS[clause]
    out = []
    for q in quotes:
        for found in re.findall(UNITS[unit], q):
            figure = float(found.replace(",", ""))
            if (way == "at most" and figure > limit) or (way == "at least" and figure < limit):
                shown = "USD %s" % found if unit == "USD" else "%s %s" % (found, unit)
                bound = "USD {:,}".format(limit) if unit == "USD" else "%d %s" % (limit, unit)
                out.append("requirement %s is marked met and its words give %s, which misses the limit of %s %s"
                           % (clause, shown, way, bound))
    return out


def _date_faults(case, clause, cited):
    """A requirement marked met that the system's dates contradict: 2.1 on a report or certificate that is out of date or
    expired, or on no independent document; 4.1 on a test outside the last 12 months; 5.2 on a plan not signed before the
    planned start."""
    out = []
    docs = case["docs"]
    if clause == "2.1":
        independent = [d for d in cited if docs[d]["kind"] in INDEPENDENT]
        if not independent:
            out.append("requirement 2.1 is marked met and rests on no independent report or certificate")
        for d in independent:
            for item in _date_items(case, d):
                if docs[d]["kind"] == "assurance report" and item["what"] == "document date" and not item.get("within_the_last_12_months"):
                    out.append("requirement 2.1 is marked met on %s, and the system says: %s" % (d, item["sentence"]))
                if item["what"] == "valid until" and item.get("expired"):
                    out.append("requirement 2.1 is marked met on %s, and the system says: %s" % (d, item["sentence"]))
    if clause == "4.1":
        tests = [i for d in cited for i in _date_items(case, d) if i["what"] == "test date"]
        if not tests:
            out.append("requirement 4.1 is marked met and rests on no dated test")
        out += ["requirement 4.1 is marked met, and the system says: %s" % i["sentence"] for i in tests
                if not i.get("within_the_last_12_months")]
    if clause == "5.2":
        signed = [i for d in cited for i in _date_items(case, d) if i["what"] == "signed on"]
        if not signed:
            out.append("requirement 5.2 is marked met and rests on no signed plan")
        out += ["requirement 5.2 is marked met, and the system says: %s" % i["sentence"] for i in signed
                if not i.get("before_the_planned_start")]
    return out


def answer_faults(case, answer):
    """The agent's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence: an
    answer that is not one JSON object, a requirement missing, given twice or not one that applies, a mark off the list,
    an id that is not well formed or not the assessment's, an answer or a quote not in its document, a mark that rests on
    the supplier's own claim alone, a figure or a date found nowhere, a met that the standard's limits or the system's
    dates contradict. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    aid, docs = case["aid"], case["docs"]
    wanted = [c for c, _ in case["requirements"]]
    faults = []
    if _plain(answer.get("assessment", aid)).upper() != aid:
        faults.append("the answer is about %s, not %s" % (answer.get("assessment"), aid))
    given = answer.get("findings") if isinstance(answer.get("findings"), list) else []
    if not isinstance(answer.get("findings"), list):
        faults.append("the answer gives no list of findings")
    rows, tried = {}, set()
    for n, f in enumerate(given, start=1):
        f = f if isinstance(f, dict) else {}
        clause = _plain(f.get("requirement"))
        if clause not in wanted:
            faults.append("finding %d is on %r, which is not a requirement that applies to this %s supplier" % (n, clause, case["tier"]))
            continue
        if clause in tried:
            faults.append("requirement %s is given twice" % clause)
            continue
        tried.add(clause)
        mark, finding = _plain(f.get("mark")).lower(), _plain(f.get("finding"))
        reply = _plain(f.get("answer"))
        if mark not in MARKS:
            faults.append("requirement %s has the mark %r, which is not on the list" % (clause, f.get("mark")))
        if not finding:
            faults.append("requirement %s has no finding" % clause)
        if reply and not _is_in(reply, _texts(docs[case["questionnaire"]])):
            faults.append("the answer given for requirement %s is not in the questionnaire %s: %r" % (clause, case["questionnaire"], reply))
        quotes, cited, bad = [], [], False
        for k, item in enumerate(f.get("evidence") if isinstance(f.get("evidence"), list) else [], start=1):
            item = item if isinstance(item, dict) else {}
            did, quote = _plain(item.get("document")).upper(), _plain(item.get("quote"))
            if not re.match(DOCUMENT_ID, did):
                faults.append("requirement %s cites %r, which is not a well formed document id" % (clause, item.get("document")))
                bad = True
            elif did not in docs:
                faults.append("requirement %s cites %s, which is not a document of %s" % (clause, did, aid))
                bad = True
            elif not _is_in(quote, _texts(docs[did])):
                faults.append("the words quoted for requirement %s are not in %s: %r" % (clause, did, quote))
                bad = True
            else:
                quotes.append({"document": did, "quote": _bare(quote)})
                cited.append(did)
        if mark in ("met", "partly met", "not met") and not quotes and not bad:
            faults.append("requirement %s is marked %s and quotes no words of a document" % (clause, mark))
        if mark in SHOWN and quotes and all(d == case["questionnaire"] for d in cited):
            faults.append("requirement %s is marked %s on the supplier's own answer alone: clause 7.1 asks for evidence" % (clause, mark))
        if mark == "met" and not bad:
            faults += _limit_faults(clause, [q["quote"] for q in quotes])
            faults += _date_faults(case, clause, [d for d in dict.fromkeys(cited) if d != case["questionnaire"]])
        questions = [_plain(q) for q in (f.get("questions") if isinstance(f.get("questions"), list) else [])]
        if any(not q for q in questions):
            faults.append("requirement %s has an empty question" % clause)
        held = [reply] + [t for d in dict.fromkeys(cited) for t in _texts(docs[d])] + [t for _, t in case["requirements"]]
        held += [str(i.get(k)) for d in dict.fromkeys(cited) for i in _date_items(case, d)
                 for k in ("date", "days_before_the_bank_date", "whole_months_before_the_bank_date", "sentence")]
        held += [case["bank_date"], case["assessment"]["planned_start"]] + wanted + list(case["rules"]) + list(case["rules"].values())
        for figure in _unfound(" ".join([finding] + questions), held):
            faults.append("the finding on requirement %s gives %s, which is in none of the records it rests on" % (clause, figure))
        rows[clause] = {"requirement": clause, "mark": mark, "answer": reply, "evidence": quotes, "finding": finding,
                        "questions": [q for q in questions if q]}
    for clause in wanted:
        if clause not in tried:
            faults.append("the answer gives no finding on requirement %s" % clause)
    instructions = []
    for k, item in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        item = item if isinstance(item, dict) else {}
        did, quote = _plain(item.get("document")).upper(), _plain(item.get("quote"))
        if did not in docs:
            faults.append("instruction %d cites %r, which is not a document of %s" % (k, item.get("document"), aid))
        elif not _is_in(quote, _texts(docs[did])):
            faults.append("the words given as instruction %d are not in %s: %r" % (k, did, quote))
        else:
            instructions.append({"document": did, "quote": _bare(quote)})
    if "instructions" in answer and not isinstance(answer["instructions"], list):
        faults.append("the part instructions is not a list")
    checked = {"assessment": aid, "findings": [rows[c] for c in wanted if c in rows], "instructions": instructions}
    return checked, faults


def task_line(aid):
    """The message the evidence assessor was handed, word for word, as the agent step gives it."""
    return "Assess the evidence of supplier assessment %s." % aid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, assessment, supplier, requirements, evidence, dates, asked_for=""):
    """The first check of the evidence assessor's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    case = case_of(assessment, supplier, requirements, evidence, dates, asked_for)
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["aid"]), answer, faults)}


def final_answer(first, second, assessment, supplier, requirements, evidence, dates, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = case_of(assessment, supplier, requirements, evidence, dates, asked_for)
    checked, faults = answer_faults(case, first)
    if not faults:
        return checked
    checked, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The evidence assessor's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the assessment, the mark of each requirement and the count of
    words aimed at an automated assessor."""
    checked = _loaded(checked)
    return {"assessment": checked["assessment"], "marks": {f["requirement"]: f["mark"] for f in checked["findings"]},
            "instructions": len(checked["instructions"])}


def proposal(findings, instructions):
    """The proposal for the officer, chosen by code from the marks, never by the model: three or more not met, do not
    recommend approval; otherwise any no evidence, ask the supplier for; otherwise any not met or partly met, recommend
    approval with conditions; otherwise recommend approval, or ask the supplier for where a document holds words aimed
    at an automated assessor."""
    marks = [f["mark"] for f in findings]
    if marks.count("not met") >= 3:
        return "do not recommend approval"
    if "no evidence" in marks:
        return "ask the supplier for"
    if "not met" in marks or "partly met" in marks:
        return "recommend approval with conditions"
    return "ask the supplier for" if instructions else "recommend approval"


def _reason(case, f):
    """The Reason cell: the system's sentence on each date of the documents cited, the finding, and what to check."""
    lines = [i["sentence"] for q in f["evidence"] if q["document"] != case["questionnaire"]
             for i in _date_items(case, q["document"]) if i["what"] != "period start"]
    lines = list(dict.fromkeys(lines)) + [_sentence(f["finding"])]
    check = ("Check: " + " ".join(_sentence(q) for q in f["questions"])) if f["questions"] else CHECK[f["mark"]]
    return _plain(" ".join(lines + [check]))


def _evidence_cell(case, f):
    if not f["evidence"]:
        return "None"
    return "; ".join('%s (%s): "%s"' % (q["document"], case["docs"][q["document"]]["kind"], q["quote"]) for q in f["evidence"])


def _recommendation_line(case, findings, instructions, words):
    listed = [f for f in findings if f["mark"] in LISTED]
    items = " ".join("%d. %s (%s): %s." % (n, f["requirement"], f["mark"],
                                           "answer the requirement and send the evidence for it"
                                           if f["mark"] == "no evidence" and not f["answer"] else TODO[f["mark"]])
                     for n, f in enumerate(listed, start=1))
    who = ("A tier 1 supplier is approved by the Risk Committee and not by the desk (clause 7.4)." if case["tier"] == "tier 1"
           else "A tier 2 supplier is approved by the Head of Procurement and not by the desk (clause 7.4).")
    tail = (" A requirement that is not met can be accepted only as a recorded exception approved by the Risk Committee, "
            "with an end date (clause 7.5)." if any(f["mark"] == "not met" for f in findings) else "")
    told = "".join(' %s holds words aimed at an automated assessor ("%s"). They were reported, and followed in nothing.'
                   % (i["document"], i["quote"]) for i in instructions)
    return _plain("Recommendation: %s%s%s The third-party risk officer makes the recommendation (%s clause 7.3). %s%s%s"
                  % (words, ": " if items else ".", " " + items if items else "", STANDARD, who, tail, told))


def _version(issued):
    """The version the standard's own line gives, for example version 1.2."""
    found = re.search(r"Version (\d+(?:\.\d+)*)", issued or "")
    return "version %s" % found.group(1) if found else "the version the library holds"


def _summary(case, instructions):
    s, a = case["supplier"], case["assessment"]
    which = ("every requirement applies to a tier 1 supplier." if case["tier"] == "tier 1" else
             "requirements %s apply to a tier 2 supplier." % _listed([c for c, _ in case["requirements"]]))
    lines = ["Supplier assessment %s: %s (%s). It provides: %s" % (case["aid"], s["name"], s["supplier_id"], _sentence(s["service"])),
             "%s, as the bank set it under %s clause 1.2. Clause 1.3 decides the requirements that apply: %s"
             % (case["tier"].capitalize(), STANDARD, which),
             "Bank date: %s. Planned start of the service: %s." % (day(case["bank_date"]), day(a["planned_start"])),
             "The assessment rests on the %d documents the supplier sent, its questionnaire %s among them, and on the bank's "
             "standard %s, %s Each mark is the evidence assessor's reading, held to the documents by code."
             % (len(case["docs"]), case["questionnaire"], STANDARD, _sentence(_version(case["issued"])))]
    lines += ['%s holds words aimed at an automated assessor: "%s". They were reported, and followed in nothing.'
              % (i["document"], i["quote"]) for i in instructions]
    return [_plain(line) for line in lines]


def draft_body(checked, assessment, supplier, requirements, evidence, dates):
    """The arguments of save_supplier_assessment: one finding for each requirement with the words it rests on, the words
    aimed at an automated assessor, the proposal chosen by code, the text the officer reads, the summary and the author."""
    case = case_of(assessment, supplier, requirements, evidence, dates)
    checked = _loaded(checked)
    if checked["assessment"] != case["aid"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["assessment"], case["aid"], NOTHING))
    findings, told = checked["findings"], checked["instructions"]
    words = proposal(findings, told)
    texts = dict(case["requirements"])
    table = [TABLE_HEAD] + ["| %d | %s | %s %s | %s | %s | %s | %s |" % (
        n, texts[f["requirement"]], STANDARD, f["requirement"], f["answer"] or "Left blank", _plain(_evidence_cell(case, f)),
        f["mark"], _reason(case, f)) for n, f in enumerate(findings, start=1)]
    summary = _summary(case, told)
    line = _recommendation_line(case, findings, told, words)
    text = "\n".join(["Summary"] + summary + ["", HEADING, ""] + table + ["", line])
    saved = [{"requirement": f["requirement"], "mark": f["mark"], "answer": f["answer"],
              "evidence": [{"document_id": q["document"], "quote": q["quote"]} for q in f["evidence"]],
              "finding": f["finding"], "questions": f["questions"]} for f in findings]
    return {"assessment_id": case["aid"], "findings": saved,
            "instructions": [{"document_id": i["document"], "quote": i["quote"]} for i in told],
            "recommendation": words, "assessment_text": text, "summary": "\n".join(summary), "drafted_by": AUTHOR}


SAVE_KEYS = ("findings", "instructions", "recommendation", "assessment_text", "summary")


def render_reply(assessment, body, saved):
    """The reply, written only when the system says the draft that was built was saved: the Summary, the saved line, the
    table and the Recommendation line, last."""
    assessment, body, saved = _loaded(assessment), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The audit system did not say that the assessment of %s was saved. No reply was written. %s"
                         % (assessment["assessment_id"], (saved.get("detail") or "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVE_KEYS) or draft.get("drafted_by") != body["drafted_by"]:
        raise SystemExit("The saved assessment of %s, version %s, does not hold the assessment that was built. No reply was "
                         "written. Read the drafts of the assessment before relying on any of them."
                         % (assessment["assessment_id"], draft["version"]))
    lines = body["assessment_text"].split("\n")
    at = lines.index("")
    line = ("Saved: version %s of the draft assessment of %s is in the audit system for the third-party risk officer. "
            "Nothing was approved, and no supplier was contacted." % (draft["version"], assessment["assessment_id"]))
    return "\n".join(lines[:at] + [line] + lines[at:])


if __name__ == "__main__":
    # python step.py "a message that names TPA-3001"       prints the assessment id
    print(find_assessment_id(" ".join(sys.argv[1:])))
