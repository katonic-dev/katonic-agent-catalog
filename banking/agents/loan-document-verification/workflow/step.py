"""Loan Document Verification, the code steps of the workflow. Plain Python, standard library only.

The bank's lending system gives the approved terms of a loan as fields: the amount, the currency, the term in months,
the base rate and the margin, the repayment, the arrangement and early repayment fees, each covenant with its threshold
and its test, the security, the governing law and the approval reference. It lists the loan's documents with their
type and title, and gives the text of each. The signed contract is that text: numbered clauses written by people.
Whether a clause says the same as an approved term is in its words, so a model step reads the facility agreement and,
for each approved term, copies the one sentence that deals with it and the value in it, and gives a mark. Code holds
that answer to the text letter for letter, compares every figure itself, and writes every row and line of the reply,
each one from the system's fields and the contract's own sentences.

find_loan_id(message)                           the one loan id in the message
checked_terms(terms, asked_for)                 holds the read to the loan asked for, or stops
plan(terms, listed)                             the ids of the three documents the next steps read
question(terms, listed, documents)              the model's question: the approved terms and the documents' sentences
check_answer(terms, listed, documents, answer)  the model's answer, held to the text and to the figures
save_body(terms, listed, documents, answer)     the body of save_document_differences
render_reply(terms, listed, documents, answer, saved)
                                                the reply, in the shape the agent's instructions set

terms is what get_approved_terms returns, listed what list_loan_documents returns, documents the three reads of
get_loan_document, answer the model's answer and saved what save_document_differences returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

LOAN_ID = r"\bLN-\d{4}\b"
AUTHOR = "Loan Document Verification (workflow form)"
NOTHING = "Nothing was saved."
HEADING = "Draft review. For the lending officer. Not issued."
COLUMNS = "| # | Item | Required by | What the file shows | Source | Mark | Note |"
SLOTS = 3
CONTRACT = "facility_agreement"
MARKS = ("in order", "differs", "missing")
TEXT_KEYS = ("text", "result", "output", "content", "response")
TERM_KEYS = ("loan_id", "approval_reference", "borrower", "facility", "amount", "currency", "term_months", "rate", "repayment",
             "arrangement_fee_pct", "early_repayment_fee_pct", "covenants", "security", "governing_law")
NUMBER = r"(?<![\w.-])\d[\d,]*(?:\.\d+)?(?![\w-])"
CURRENCY = r"\b[A-Z]{3}\b"
QUESTION_LIMIT = 30000
NOT_STATED = "not stated"
NOT_APPROVED = "Not in the approved terms"
CENT = Decimal("0.01")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(value):
    """A copied text compared without an end mark: a full stop copied or dropped is not a difference."""
    return _plain(value).rstrip(".;,:")


def _and(items):
    """a, b and c."""
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _dec(value):
    return Decimal(str(value).replace(",", ""))


def two(value):
    """1.3 as 1.30 and 250000 as 250,000.00: two decimals and a comma between thousands."""
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        raise SystemExit("%s %s" % (_plain(read["detail"]), NOTHING))


def find_loan_id(message):
    """The one loan id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(LOAN_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one approved loan by its id, for example LN-9001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_terms(terms, asked_for=""):
    """The read of the approved terms, held to the loan asked for and to every part the rows are written from."""
    terms = _loaded(terms)
    _stop(terms, "loan_id")
    if not isinstance(terms, dict) or not terms.get("loan_id"):
        raise SystemExit("The read of the approved terms did not come back as one loan. %s" % NOTHING)
    lid = terms["loan_id"]
    if asked_for and lid != asked_for:
        raise SystemExit("The message names %s and the approved terms that were read are those of %s. %s" % (asked_for, lid, NOTHING))
    missing = [k for k in TERM_KEYS if k not in terms]
    rate = terms.get("rate") if isinstance(terms.get("rate"), dict) else {}
    missing += ["rate %s" % k for k in ("base", "margin_pct") if k not in rate]
    if not isinstance(terms.get("covenants"), list) or any(not isinstance(c, dict) or not {"name", "threshold", "test"} <= set(c)
                                                            for c in terms.get("covenants") or []):
        missing.append("covenants with a name, a threshold and a test")
    if missing:
        raise SystemExit("The approved terms of %s lack %s, which the rows are written from. %s" % (lid, ", ".join(missing), NOTHING))
    return terms


def _listed(listed, terms):
    """The loan's list of documents, held to the loan: exactly one facility agreement."""
    listed = _loaded(listed)
    _stop(listed, "items")
    lid = terms["loan_id"]
    if not isinstance(listed, dict) or not isinstance(listed.get("items"), list):
        raise SystemExit("The list of the documents of %s did not come back as a list. %s" % (lid, NOTHING))
    if listed.get("loan_id", lid) != lid:
        raise SystemExit("The list of documents read is that of %s, not of %s. %s" % (listed.get("loan_id"), lid, NOTHING))
    rows = listed["items"]
    contracts = [r for r in rows if r.get("doc_type") == CONTRACT]
    if len(contracts) != 1:
        raise SystemExit("The list of the documents of %s holds %d facility agreements, and the check reads one. A person "
                         "reads the loan. %s" % (lid, len(contracts), NOTHING))
    if len(rows) > SLOTS:
        raise SystemExit("%s has %d documents and this workflow reads %d. A person reads the loan. %s" % (lid, len(rows), SLOTS, NOTHING))
    return contracts + [r for r in rows if r.get("doc_type") != CONTRACT]


def plan(terms, listed):
    """The ids the three document reads use: the facility agreement first, then the loan's other documents in the
    list's order, and the facility agreement again in each slot left."""
    terms = checked_terms(terms)
    ids = [r["document_id"] for r in _listed(listed, terms)]
    out = {"loan_id": terms["loan_id"]}
    for i in range(SLOTS):
        out["document_%d" % (i + 1)] = ids[i] if i < len(ids) else ids[0]
    return out


def _clauses(text):
    """The sentences of a document, each with the clause it stands in: "3" for a line that starts "3. ", "6(a)" for the
    part after "(a)" in clause 6, and "" for a line with no number."""
    out = []
    for line in str(text or "").splitlines():
        line = _plain(line)
        if not line:
            continue
        found = re.match(r"^(\d+)\.\s+(.*)$", line)
        number, body = (found.group(1), found.group(2)) if found else ("", line)
        parts = re.split(r"(?:^|(?<=[.:;]))\s*\(([a-z])\)\s+", body)
        labelled = [(number, parts[0])] + [(number + "(%s)" % parts[i], parts[i + 1]) for i in range(1, len(parts) - 1, 2)]
        for clause, part in labelled:
            for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", part):
                if _plain(sentence):
                    out.append({"clause": clause, "text": _plain(sentence)})
    return out


def _documents(terms, listed, documents):
    """Each document of the list, read once, by its id, held to the loan. The facility agreement comes first."""
    terms = checked_terms(terms)
    rows = _listed(listed, terms)
    lid = terms["loan_id"]
    reads = {}
    for doc in _loaded(documents) or []:
        doc = _loaded(doc)
        _stop(doc, "document_id")
        if not isinstance(doc, dict) or not doc.get("document_id"):
            raise SystemExit("A read of a document of %s did not come back as one document. %s" % (lid, NOTHING))
        reads.setdefault(doc["document_id"], doc)
    out = []
    for r in rows:
        doc = reads.get(r["document_id"])
        if doc is None:
            raise SystemExit("The document %s of %s was not read. %s" % (r["document_id"], lid, NOTHING))
        if doc.get("loan_id", lid) != lid or doc.get("doc_type") != r.get("doc_type"):
            raise SystemExit("The read of %s is a %s of %s, and the list gives a %s of %s. %s"
                             % (r["document_id"], doc.get("doc_type"), doc.get("loan_id"), r.get("doc_type"), lid, NOTHING))
        sentences = _clauses(doc.get("text"))
        if not sentences:
            raise SystemExit("The read of %s holds no text. %s" % (r["document_id"], NOTHING))
        out.append({"document_id": r["document_id"], "doc_type": r["doc_type"], "title": _plain(r.get("title")),
                    "sentences": sentences})
    return out


def _terms(terms):
    """One entry for each approved term, in the order of the approved terms: its id for the model, its item in plain
    words, the approved value as written in the row, and the figure code compares, where the term has one."""
    terms = checked_terms(terms)
    rate = terms["rate"]
    out = [("Amount", "%s %s" % (terms["currency"], two(terms["amount"])), terms["amount"], "amount"),
           ("Term", "%d months" % int(terms["term_months"]), terms["term_months"], "months"),
           ("Interest rate and margin", "%s plus %s percent" % (_plain(rate["base"]), two(rate["margin_pct"])), rate["margin_pct"], "points"),
           ("Repayment", _plain(terms["repayment"]), None, ""),
           ("Arrangement fee", "%s percent" % two(terms["arrangement_fee_pct"]), terms["arrangement_fee_pct"], "points"),
           ("Early repayment fee", "%s percent" % two(terms["early_repayment_fee_pct"]),
            terms["early_repayment_fee_pct"], "points")]
    for c in terms["covenants"]:
        out.append(("Covenant: %s" % _plain(c["name"]), "%s %s, tested %s" % (_plain(c["name"]), two(c["threshold"]), _plain(c["test"])),
                    c["threshold"], "ratio"))
    out += [("Security", _plain(terms["security"]), None, ""), ("Governing law", _plain(terms["governing_law"]), None, "")]
    return [{"id": "T%d" % n, "item": item, "approved": approved, "figure": figure, "unit": unit}
            for n, (item, approved, figure, unit) in enumerate(out, start=1)]


def question(terms, listed, documents):
    """What the model reads: the loan's id, each approved term with its id, the facility agreement's sentences, and the
    id and title of each other document."""
    terms = checked_terms(terms)
    docs = _documents(terms, listed, documents)
    out = {"loan_id": terms["loan_id"], "approved_terms": [{"id": t["id"], "term": t["item"], "approved": t["approved"]} for t in _terms(terms)],
           "facility_agreement": {"document_id": docs[0]["document_id"], "sentences": [s["text"] for s in docs[0]["sentences"]]},
           "other_documents": [{"document_id": d["document_id"], "title": d["title"], "sentences": [s["text"] for s in d["sentences"]]}
                               for d in docs[1:]]}
    text = json.dumps(out, ensure_ascii=False)
    if len(text) > QUESTION_LIMIT:
        raise SystemExit("The documents of %s run to %d characters, more than the %d one model step reads. A person reads the "
                         "loan. %s" % (terms["loan_id"], len(text), QUESTION_LIMIT, NOTHING))
    return out


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "terms" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("terms"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of terms. %s" % NOTHING)
    return answer


def _sentence(sentences, copied):
    """The one sentence of the list that the model copied, letter for letter but for an end mark, or None."""
    found = [s for s in sentences if _bare(s["text"]) == _bare(copied)]
    return found[0] if found else None


def _figures(text):
    return [_dec(x.rstrip(",")) for x in re.findall(NUMBER, text or "")]


def check_answer(terms, listed, documents, answer):
    """Hold the model's answer to the question: the loan is the one given; every approved term is answered once, by its
    id, with a mark of the list; a term in order or differing gives one sentence of the facility agreement, letter for
    letter, and a value copied from it; a missing term gives neither; a term with a figure gives exactly one figure in
    its value, and a figure that is not the approved one is marked differs; each sentence given as not in the approved
    terms is one of the facility agreement no term used; and each other document is answered once, with a sentence of
    the facility agreement that refers to it or none. Any fault stops the run."""
    terms = checked_terms(terms)
    docs = _documents(terms, listed, documents)
    contract, others = docs[0], docs[1:]
    wanted = _terms(terms)
    answer = parse_answer(answer)
    faults = []
    if _bare(answer.get("loan_id")) != terms["loan_id"]:
        faults.append("it names loan %s and the loan read is %s" % (answer.get("loan_id"), terms["loan_id"]))
    given = [a for a in answer["terms"] if isinstance(a, dict)]
    ids = [_bare(a.get("id")) for a in given]
    for t in wanted:
        if ids.count(t["id"]) != 1:
            faults.append("it answers %s (%s) %d times" % (t["id"], t["item"].lower(), ids.count(t["id"])))
    unknown = sorted(set(i for i in ids if i not in [t["id"] for t in wanted]))
    if unknown or len(given) != len(answer["terms"]):
        faults.append("it answers terms that were not asked: %s" % (", ".join(unknown) or "an entry that is not an object"))
    rows, used = [], set()
    for t in wanted:
        mine = [a for a in given if _bare(a.get("id")) == t["id"]]
        if len(mine) != 1:
            continue
        a = mine[0]
        mark, copied, value = a.get("mark"), _plain(a.get("sentence")), _bare(a.get("value"))
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (t["id"], mark, ", ".join(MARKS)))
            continue
        if mark == "missing":
            if copied or value:
                faults.append("%s is marked missing and still gives a sentence or a value" % t["id"])
            rows.append(dict(t, mark=mark, sentence=None, value=""))
            continue
        found = _sentence(contract["sentences"], copied)
        if found is None:
            faults.append("%s gives a sentence that the facility agreement %s does not hold letter for letter" % (t["id"], contract["document_id"]))
            continue
        if not value or value not in found["text"]:
            faults.append("%s gives a value that its sentence does not hold letter for letter" % t["id"])
            continue
        used.add(found["text"])
        if t["figure"] is not None:
            figures = _figures(value)
            if len(figures) != 1:
                faults.append("%s gives a value with %d figures, and one is compared" % (t["id"], len(figures)))
                continue
            other = [c for c in re.findall(CURRENCY, found["text"]) if t["unit"] == "amount" and c != terms["currency"]]
            if (figures[0] != _dec(t["figure"]) or other) and mark != "differs":
                faults.append("%s is marked %s and the contract's figure %s is not the approved %s"
                              % (t["id"], mark, two(figures[0]), two(t["figure"])))
                continue
            rows.append(dict(t, mark=mark, sentence=found, value=value, contract_figure=figures[0], other_currency=other))
        else:
            rows.append(dict(t, mark=mark, sentence=found, value=value))
    extras = []
    for e in answer.get("not_in_the_approved_terms") or []:
        found = _sentence(contract["sentences"], e.get("sentence") if isinstance(e, dict) else e)
        if found is None:
            faults.append("it gives as not in the approved terms a sentence the facility agreement does not hold letter for letter")
        elif found["text"] in used:
            faults.append('it gives "%s" both for an approved term and as not in the approved terms' % found["text"])
        elif found["text"] in [x["text"] for x in extras]:
            faults.append('it gives "%s" twice as not in the approved terms' % found["text"])
        else:
            extras.append(found)
    refs = [r for r in answer.get("other_documents") or [] if isinstance(r, dict)]
    referred = {}
    for d in others:
        mine = [r for r in refs if _bare(r.get("document_id")) == d["document_id"]]
        if len(mine) != 1:
            faults.append("it answers the document %s %d times" % (d["document_id"], len(mine)))
            continue
        copied = _plain(mine[0].get("referred_to_in"))
        found = _sentence(contract["sentences"], copied) if copied else None
        if copied and found is None:
            faults.append("it gives for %s a sentence that the facility agreement does not hold letter for letter" % d["document_id"])
            continue
        referred[d["document_id"]] = found
    strange = sorted(set(_bare(r.get("document_id")) for r in refs) - set(d["document_id"] for d in others))
    if strange:
        faults.append("it answers documents that were not asked: %s" % ", ".join(strange))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"rows": rows, "extras": extras, "referred": referred, "contract": contract, "others": others}


def _source(contract, sentence):
    if sentence is None or not sentence["clause"]:
        return contract["document_id"]
    return "%s clause %s" % (contract["document_id"], sentence["clause"])


def _gap(row, terms):
    """The gap between two figures as one subtraction, the larger first: 3.75 - 3.25 = 0.50 percentage points."""
    a, b = row["contract_figure"], _dec(row["figure"])
    high, low = max(a, b), min(a, b)
    if row["unit"] == "amount":
        c = terms["currency"]
        return "%s %s - %s %s = %s %s" % (c, two(high), c, two(low), c, two(high - low))
    if row["unit"] == "months":
        return "%d - %d = %d months" % (int(high), int(low), int(high - low))
    unit = " percentage points" if row["unit"] == "points" else ""
    return "%s - %s = %s%s" % (two(high), two(low), two(high - low), unit)


def _note(row, terms):
    if row["mark"] == "in order":
        return "Nothing further."
    if row["mark"] == "missing":
        return "The facility agreement does not state this term. A banker decides."
    if row.get("figure") is not None and (row["contract_figure"] != _dec(row["figure"]) or row["other_currency"]):
        words = "The contract gives %s and the approved terms %s: %s." % (two(row["contract_figure"]), two(row["figure"]), _gap(row, terms))
        if row["other_currency"]:
            words += " The contract names %s and the approved terms %s." % (_and(row["other_currency"]), terms["currency"])
        return words + " Both values are shown and neither is chosen. A banker decides."
    if row.get("figure") is not None:
        return "The figures agree and the words differ. Both are shown and neither is chosen. A banker decides."
    return "The contract's words are not the approved terms. Both are shown and neither is chosen. A banker decides."


def assembled(terms, listed, documents, answer):
    """Every row, every summary line, the saved entries and the proposal, from the fields and the contract's sentences."""
    terms = checked_terms(terms)
    judged = check_answer(terms, listed, documents, answer)
    contract, others = judged["contract"], judged["others"]
    rows, entries = [], []
    for r in judged["rows"]:
        shows = r["sentence"]["text"] if r["sentence"] else "Not stated in the facility agreement"
        note = _note(r, terms)
        if r["item"] == "Security" and others:
            note += " Other documents read: %s." % "; ".join(
                "%s (%s), %s" % (d["document_id"], d["title"], "referred to in %s" % _source(contract, judged["referred"][d["document_id"]])
                                 if judged["referred"].get(d["document_id"]) else "not referred to in the facility agreement")
                for d in others)
        rows.append({"item": r["item"], "required": "Approved terms: %s" % r["approved"], "shows": shows,
                     "source": _source(contract, r["sentence"]), "mark": r["mark"], "note": note})
        if r["mark"] != "in order":
            entries.append({"item": r["item"].lower(), "approved_value": r["approved"],
                            "contract_value": shows if r["sentence"] else NOT_STATED, "document_id": contract["document_id"],
                            "clause": r["sentence"]["clause"] if r["sentence"] else ""})
    for e in judged["extras"]:
        rows.append({"item": "Term not in the approved terms", "required": NOT_APPROVED, "shows": e["text"],
                     "source": _source(contract, e), "mark": "differs",
                     "note": "The approved terms do not deal with it. A banker decides."})
        entries.append({"item": "term not in the approved terms", "approved_value": NOT_APPROVED, "contract_value": e["text"],
                        "document_id": contract["document_id"], "clause": e["clause"]})
    approved = len(judged["rows"])
    counts = {m: len([r for r in judged["rows"] if r["mark"] == m]) for m in MARKS}
    flagged = [r for r in rows if r["mark"] != "in order"]
    named = "; ".join("%s (%s)" % (r["item"].lower(), r["source"]) for r in flagged)
    lines = ["%s: %s, %s of %s %s over %d months, approval reference %s."
             % (terms["loan_id"], _plain(terms["borrower"]), _plain(terms["facility"]).lower(), terms["currency"], two(terms["amount"]),
                int(terms["term_months"]), _plain(terms["approval_reference"])),
             "Documents read: %s." % "; ".join("%s, %s" % (d["document_id"], d["title"]) for d in [contract] + others),
             "Terms: of the %d approved terms, %d are in order, %d differ and %d are missing; %d sentences of the facility agreement "
             "are not in the approved terms." % (approved, counts["in order"], counts["differs"], counts["missing"], len(judged["extras"])),
             ("To check: %s." % named) if flagged else "Nothing differs and nothing is missing."]
    proposal = ("send the differences to a banker: %s." % named) if flagged else "nothing differs, send to a banker to confirm"
    return {"loan_id": terms["loan_id"], "rows": rows, "entries": entries, "lines": [_plain(l) for l in lines],
            "proposal": _plain(proposal)}


def save_body(terms, listed, documents, answer):
    """The fields of save_document_differences, each given to the Tool step as its own argument: one entry for each row
    marked differs or missing, and the empty list when every term is in order."""
    worked = assembled(terms, listed, documents, answer)
    return {"loan_id": worked["loan_id"], "differences": worked["entries"], "drafted_by": AUTHOR}


def render_reply(terms, listed, documents, answer, saved):
    """The reply in the shape the instructions set. The Saved line says the version only when the system said the
    differences that were built were saved; when the system refused, it gives the system's words and says nothing was
    saved."""
    worked = assembled(terms, listed, documents, answer)
    saved = _loaded(saved)
    lid = worked["loan_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(draft, dict) and draft.get("version"):
        if draft.get("differences") != worked["entries"] or draft.get("drafted_by") != AUTHOR:
            raise SystemExit("The saved differences for %s, version %s, are not the ones that were built. No reply was written. "
                             "Read the drafts of differences of %s before relying on any of them." % (lid, draft["version"], lid))
        line = ("Saved: version %s of the list of differences of %s is saved as a draft, with %d %s. It changes no loan and "
                "releases nothing." % (draft["version"], lid, len(worked["entries"]),
                                       "entry" if len(worked["entries"]) == 1 else "entries"))
    elif isinstance(saved, dict) and saved.get("detail"):
        words = _plain(saved["detail"])
        line = "Saved: not saved. The lending system refused the save: %s%s" % (words, "" if NOTHING in words else " " + NOTHING)
    else:
        raise SystemExit("The lending system did not say whether the differences for %s were saved. No reply was written." % lid)
    out = ["Summary"] + worked["lines"] + [line, "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["item"], r["required"], _plain(r["shows"]), r["source"], r["mark"], _plain(r["note"]))
            for n, r in enumerate(worked["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + worked["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names LN-9001"   prints the loan id
    # python step.py terms.json list.json             prints the ids of the three documents the next steps read
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        print(json.dumps(plan(json.load(open(sys.argv[1], encoding="utf-8")), json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))
    else:
        print(find_loan_id(" ".join(sys.argv[1:])))
