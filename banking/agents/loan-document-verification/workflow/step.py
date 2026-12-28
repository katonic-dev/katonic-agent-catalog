"""Loan Document Verification, the code steps of the workflow. Plain Python, standard library only.

One model agent, the document verifier, reads every signed document of an approved loan as a document: the facility
agreement, the legal charge, the guarantee, the schedules, the repayment schedule, the side letter. For each approved
term it gives what each document says about it, with the clause and the words quoted, and whether the clause matches,
differs, or whether the documents are silent. It reports the clauses that bear on a term without stating it, the words
in a document aimed at an automated reader, the instalments of each repayment schedule, and writes questions for the
loan operations officer. Code holds every clause and every quote to the documents letter for letter, compares every
hard value (the amount in figures and in words, the rate, the term in months, the fees, the covenant thresholds, the
names of the parties, the dates) with the approved terms, asks the lending system for every sum and count of days,
writes every row and the proposal, and saves the draft.

find_loan_id(message)                        the one loan id in the message
checked_file(file, asked_for)                holds the read of the loan to the one asked for, or stops
parse_answer(answer, what)                   the verifier's answer as a dict
reading_faults(file, answer)                 the verifier's answer held to the documents and the approved terms
check_reading(file, answer, again)           the same, strictly: any fault stops the run
first_reading_check(file, answer)            the first check of the verifier's answer, and the message of its
                                             second reading
final_reading(file, first, second)           the checked facts, with the instalments and the dates for the sums
save_body(file, facts, sums)                 the arguments of save_document_differences
render_reply(file, facts, sums, saved)       the reply, in the shape the Lending desk reads

file is what get_loan_file returns with the words of every document, facts what final_reading gives, sums what
work_out_loan_figures returns and saved what save_document_differences returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the verifier's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the verifier once, with its first answer. The same check then decides on the
answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

LOAN_ID = r"\bLN-\d{4}\b"
DOCUMENT_ID = r"^DOC-\d{4,6}$"
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Loan Document Verification (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft review. For the lending officer. Not issued."
COLUMNS = "| # | Item | Required by | What the file shows | Source | Mark | Note |"
STATUSES = ("matches", "differs", "silent")
MARK = {"matches": "in order", "differs": "differs", "silent": "missing"}
SCHEDULE = "repayment_schedule"
INSTALMENT = r"^Instalment (\d{1,3})\b"
NUMBER = r"(?<![\w.-])\d[\d,]*(?:\.\d+)?(?![\w-])"
CURRENCY = r"\b(?:USD|EUR|GBP|CHF|JPY|AUD|CAD|SGD|AED|HKD|NZD)\b"
FILE_KEYS = ("loan_id", "approved_terms", "documents")
TERM_KEYS = ("borrower", "facility", "amount", "currency", "term_months", "rate", "repayment", "arrangement_fee_pct",
             "early_repayment_fee_pct", "covenants", "security", "governing_law", "approval_reference")
DECIDES = ("approve the drawdown", "drawdown is approved", "approved for drawdown", "release the funds",
           "funds can be released", "funds may be released", "ready for release", "cleared for release",
           "i approve", "i confirm that the", "amend the", "should be amended", "the loan is approved")
COUNTS = 12  # a whole number up to this is a count (two documents, twelve instalments), not a figure to hold to a record
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
         "seventeen eighteen nineteen").split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
SCALES = {"thousand": 1000, "million": 1000000}
END_MARKS = " .,;:!?\"'“”‘’"
CENT = Decimal("0.01")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document again with your "
          "tools and copy the words exactly as they stand. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(text):
    return _plain(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _in(quote, text):
    """True when the quote stands in the text, letter for letter, with the end marks at either end stripped."""
    bare = _bare(quote)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == _bare(held)


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _and(items):
    items = list(items)
    return "" if not items else items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _dec(value):
    return Decimal(str(value).replace(",", ""))


def two(value):
    """1.3 as 1.30 and 250000 as 250,000.00: two decimals and a comma between thousands."""
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def read_date(text):
    """15 Jan 2027, 15 January 2027 or 2027-01-15 as 2027-01-15; None when it is not a date."""
    text = _bare(text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def day(iso):
    """2027-01-15 as 15 Jan 2027. A value that is not a date is given as it is."""
    text = str(iso or "")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", text):
        return _plain(text)
    return "%d %s %s" % (int(text[8:10]), SHORT_MONTHS[int(text[5:7]) - 1], text[:4])


def figures(text):
    """The figures of a text, in order, as numbers: ids (LN-9011, DOC-901502) are not figures."""
    return [_dec(x.rstrip(",")) for x in re.findall(NUMBER, re.sub(ID_LIKE, " ", str(text or "")))]


def figures_in(text):
    """The dates (as 2027-01-15) and the other figures a text holds."""
    text = re.sub(ID_LIKE, " ", str(text))
    dates = set()

    def keep(found):
        iso = read_date(found.group(0))
        if iso:
            dates.add(iso)
            return " "
        return found.group(0)

    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", keep, text)
    text = re.sub(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", keep, text)
    return dates, set(float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text))


def words_amounts(text):
    """Each amount a text writes in words, as a number: "one hundred and eighty-five thousand" is 185000. Only an
    amount of a thousand or more counts, so "five delivery vehicles" is not an amount."""
    out, total, current, seen = [], 0, 0, False
    for word in re.findall(r"[a-z]+", str(text).lower()) + ["."]:
        if word in UNITS or word in TENS:
            current += UNITS.index(word) if word in UNITS else 20 + 10 * TENS.index(word)
            seen = True
        elif word == "hundred" and seen:
            current *= 100
        elif word in SCALES and seen:
            total, current = total + current * SCALES[word], 0
        elif word == "and" and seen:
            continue
        else:
            if seen and total + current >= 1000:
                out.append(Decimal(total + current))
            total, current, seen = 0, 0, False
    return out


def _words(name):
    """A name as its words, in lower case, without marks: Rupert Vane and RUPERT VANE are one name."""
    return re.sub(r"[^a-z0-9 ]", " ", str(name or "").lower()).split()


def _same_name(a, b):
    return bool(_words(a)) and _words(a) == _words(b)


def find_loan_id(message):
    """The one loan id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, the desk's message or the published form as JSON. A message with no id that asks
    to approve, confirm or release stops with one sentence. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(LOAN_ID, str(message or ""), re.I)})
    if not found and re.search(r"\b(?:approve|approval|release|released|drawdown|confirm)\b", str(message or ""), re.I):
        raise SystemExit("This workflow cannot approve a drawdown, confirm documents for release, release funds or "
                         "amend a document: a banker, the loan operations officer, decides. Nothing was read or saved.")
    if len(found) != 1:
        raise SystemExit("The message must name one approved loan by its id, for example LN-9001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        words = _plain(read["detail"])
        raise SystemExit(words if NOTHING in words else "%s %s" % (words, NOTHING))


def checked_file(file, asked_for=""):
    """The read of the approved loan with the words of its documents, held to the loan asked for."""
    file = _loaded(file)
    _stop(file, "loan_id")
    if not isinstance(file, dict) or not file.get("loan_id"):
        raise SystemExit("The read of the approved loan did not come back as one loan. %s" % NOTHING)
    lid = file["loan_id"]
    if asked_for and lid != asked_for:
        raise SystemExit("The message names %s and the loan that was read is %s. %s" % (asked_for, lid, NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    terms = file.get("approved_terms") if isinstance(file.get("approved_terms"), dict) else {}
    missing += ["the approved %s" % k.replace("_", " ") for k in TERM_KEYS if k not in terms]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (lid, ", ".join(missing), NOTHING))
    if not file["documents"]:
        raise SystemExit("%s holds no document, so there is nothing to check. A person reads it. %s" % (lid, NOTHING))
    if any(not d.get("text") for d in file["documents"]):
        raise SystemExit("The read of %s does not give the words of every document: read it with the words. %s"
                         % (lid, NOTHING))
    return file


def parse_answer(answer, what="The answer"):
    """A model agent's answer as a dict: given as a dict, as JSON text (bare, in a code fence, or with words around it),
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        if not text.startswith("{") and "{" in text and "}" in text:
            text = text[text.index("{"):text.rindex("}") + 1]
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    if not isinstance(answer, dict):
        raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    return answer


def clauses(text):
    """The clauses of a document by their id: "3" for the line that starts "3. ", "6(a)" for the part after "(a)" in
    clause 6, "opening" for the lines before the first numbered clause and "closing" for the lines after the last."""
    out, numbered = {}, False
    for line in str(text or "").splitlines():
        line = _plain(line)
        if not line:
            continue
        found = re.match(r"^(\d+)\.\s+(.*)$", line)
        if not found:
            key = "closing" if numbered else "opening"
            out[key] = (out.get(key, "") + " " + line).strip()
            continue
        numbered = True
        number, body = found.group(1), found.group(2)
        out[number] = body
        parts = re.split(r"(?:^|(?<=[.:;]))\s*\(([a-z])\)\s+", body)
        for i in range(1, len(parts) - 1, 2):
            out["%s(%s)" % (number, parts[i])] = parts[i + 1].strip()
    return out


def source(document, clause):
    if clause in ("opening", "closing"):
        return "%s %s words" % (document, clause)
    return "%s clause %s" % (document, clause) if clause else document


def items(terms):
    """One entry for each approved term, in the order of the approved terms: its key (the term as the verifier names
    it), its item in plain words, the approved value as written in the row, the kind of value code compares, and the
    value compared."""
    rate, cur = terms["rate"], terms["currency"]
    out = [("borrower", "Borrower", _plain(terms["borrower"]), "name", terms["borrower"]),
           ("amount", "Amount", "%s %s" % (cur, two(terms["amount"])), "amount", terms["amount"]),
           ("term", "Term", "%d months" % int(terms["term_months"]), "months", terms["term_months"])]
    if "fixed_pct" in rate:
        out.append(("rate", "Interest rate", "fixed rate of %s percent a year" % two(rate["fixed_pct"]), "rate", rate["fixed_pct"]))
    else:
        out.append(("rate", "Interest rate", "%s plus %s percent" % (_plain(rate["base"]), two(rate["margin_pct"])), "rate",
                    rate["margin_pct"]))
    out += [("repayment", "Repayment", _plain(terms["repayment"]), "words", None),
            ("arrangement fee", "Arrangement fee", "%s percent" % two(terms["arrangement_fee_pct"]), "points",
             terms["arrangement_fee_pct"]),
            ("early repayment fee", "Early repayment fee", "%s percent" % two(terms["early_repayment_fee_pct"]), "points",
             terms["early_repayment_fee_pct"])]
    for c in terms["covenants"]:
        out.append(("covenant: %s" % _plain(c["name"]).lower(), "Covenant: %s" % _plain(c["name"]),
                    "%s %s, tested %s" % (_plain(c["name"]), two(c["threshold"]), _plain(c["test"])), "ratio", c["threshold"]))
    out.append(("security", "Security", _plain(terms["security"]), "words", None))
    for g in terms.get("guarantors") or []:
        out.append(("guarantor: %s" % _plain(g).lower(), "Guarantor: %s" % _plain(g), _plain(g), "name", g))
    out.append(("governing law", "Governing law", _plain(terms["governing_law"]), "words", None))
    for key in ("first_repayment_date", "final_repayment_date"):
        if terms.get(key):
            words = key.replace("_", " ")
            out.append((words, words[:1].upper() + words[1:], day(terms[key]), "date", terms[key]))
    return [{"key": k, "item": i, "approved": a, "kind": kind, "compared": c} for k, i, a, kind, c in out]


def _decides(text):
    low = _plain(text).lower()
    return any(x in low for x in DECIDES)


def _known(file):
    """Every figure and date of the loan: its approved terms and the words of every document."""
    return figures_in(json.dumps(file["approved_terms"]) + " " + " ".join(d["text"] for d in file["documents"]))


def _stray(text, known):
    dates, numbers = figures_in(text)
    numbers = {x for x in numbers if not (x == int(x) and 0 <= x <= COUNTS)}
    return sorted(day(x) for x in dates - known[0]) + sorted("%g" % x for x in numbers - known[1])


def _hard(item, terms, quote, value):
    """The hard value an entry gives, compared with the approved one: what was read, and the reason the clause cannot
    be said to match, or "" where it may. A fault of the value itself is given as the third part."""
    kind, approved = item["kind"], item["compared"]
    if kind == "words":
        return {}, "", ""
    if kind == "name":
        if _same_name(value, approved):
            return {"name": value}, "", ""
        return {"name": value}, "the document names %s and the approved terms %s" % (value, _plain(approved)), ""
    if kind == "date":
        iso = read_date(value)
        if not iso:
            return {}, "", "the %s given, %s, is not a date as the document writes it" % (item["key"], value or "empty")
        return ({"date": iso}, "" if iso == approved else
                "the document gives %s and the approved terms %s" % (day(iso), day(approved)), "")
    found = figures(value)
    if len(found) != 1:
        return {}, "", "%s gives a value with %d figures, and one is compared" % (item["key"], len(found))
    read, hard, why = found[0], {"figure": str(found[0])}, []
    if read != _dec(approved):
        why.append("the document's figure %s is not the approved %s" % (two(read), two(approved)))
    if kind == "amount":
        others = sorted(set(c for c in re.findall(CURRENCY, quote) if c != terms["currency"]))
        if others:
            hard["currencies"] = others
            why.append("the document names %s and the approved terms %s" % (_and(others), terms["currency"]))
        spelt = [w for w in words_amounts(quote) if w != _dec(approved)]
        if spelt:
            hard["words"] = str(spelt[0])
            why.append("the document writes %s in words and the approved amount is %s" % (two(spelt[0]), two(approved)))
    if kind == "rate":
        fixed = "fixed_pct" in terms["rate"]
        if fixed and re.search(r"\bbase rate\b|\bmargin\b", quote, re.I):
            hard["rate_kind"] = "margin"
            why.append("the document gives a margin over a base rate and the approved terms a fixed rate")
        if not fixed and re.search(r"\bfixed\b", quote, re.I):
            hard["rate_kind"] = "fixed"
            why.append("the document gives a fixed rate and the approved terms a margin over a base rate")
    return hard, "; ".join(why), ""


def _quoted(doc, clause, quote):
    """The fault of a clause and a quote of one document, or ""."""
    held = clauses(doc["text"])
    if clause not in held:
        return "%s has no clause %s" % (doc["document_id"], clause or "with no id")
    if not _in(quote, held[clause]):
        return "the quote given for %s is not in %s" % (doc["document_id"], source(doc["document_id"], clause))
    return ""


def _note_faults(where, note, known, required):
    if not note:
        return ["%s says nothing in its note" % where] if required else []
    if _decides(note):
        return ["%s approves a drawdown, releases funds or amends a document, which the verifier never does" % where]
    stray = _stray(note, known)
    return ["%s gives %s, found nowhere in the approved terms or the documents" % (where, ", ".join(stray))] if stray else []


def _schedule_rows(doc):
    """The instalment rows of a repayment schedule: the row's name, the line and the amount, its last figure."""
    out = {}
    for line in doc["text"].splitlines():
        found = re.match(INSTALMENT, line.strip())
        if found:
            out["Instalment %d" % int(found.group(1))] = {"line": _plain(line), "amount": figures(line)[-1]}
    return out


def reading_faults(file, answer):
    """The verifier's answer held to the documents and the approved terms: the loan is the one read; every document was
    read; every entry names an approved term, a status of the list, a document of the loan, a clause it holds and words
    that stand in that clause; every hard value is compared with the approved one, and a clause whose hard value is not
    the approved one must be marked differs; every approved term has an entry, or is given as silent; every instalment
    of a repayment schedule is given with the amount of its row; every note and question holds only figures of the loan
    and decides nothing. Gives the checked facts or None, and the list of faults, each a short sentence. It stops
    nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The reading of the documents")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    lid, terms = file["loan_id"], file["approved_terms"]
    held = {d["document_id"]: d for d in file["documents"]}
    order = {d["document_id"]: n for n, d in enumerate(file["documents"])}
    wanted = items(terms)
    by_key = {i["key"]: i for i in wanted}
    known = _known(file)
    faults = []

    def document_of(value, where):
        did = _bare(value).upper()
        if not re.match(DOCUMENT_ID, did):
            faults.append("%s names %s, which is not a document id" % (where, _plain(value) or "no document"))
            return None
        if did not in held:
            faults.append("%s names %s, an id the system does not hold for %s" % (where, did, lid))
            return None
        return held[did]

    if _bare(answer.get("loan")).upper() != lid:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("loan")) or "no loan", lid))
    read = [_bare(x).upper() for x in answer.get("read") if isinstance(x, str)] if isinstance(answer.get("read"), list) else []
    faults += ["%s is not a document of %s" % (x, lid) for x in read if x not in held]
    faults += ["%s was not read" % x for x in held if x not in read]
    entries, seen = [], set()
    given = answer.get("terms") if isinstance(answer.get("terms"), list) else []
    if not isinstance(answer.get("terms"), list):
        faults.append("the reading must give the terms as a list")
    for n, e in enumerate(given, start=1):
        e = e if isinstance(e, dict) else {}
        key = _plain(e.get("term")).lower()
        status = _plain(e.get("status")).lower()
        where = "entry %d (%s)" % (n, key or "no term")
        if key not in by_key:
            faults.append("%s names a term that is not one of the approved terms of %s" % (where, lid))
            continue
        if status not in STATUSES:
            faults.append('%s has the status "%s", which is not one of: %s' % (where, status, ", ".join(STATUSES)))
            continue
        item, note = by_key[key], _plain(e.get("note"))
        faults += _note_faults(where, note, known, status != "matches")
        if status == "silent":
            if _plain(e.get("document")) or _plain(e.get("quote")):
                faults.append("%s is silent and still gives a document or a quote" % where)
                continue
            entries.append({"key": key, "status": status, "document": "", "clause": "", "quote": "", "value": "",
                            "note": _sentence(note), "hard": {}})
            continue
        doc = document_of(e.get("document"), where)
        if doc is None:
            continue
        clause, quote, value = _plain(e.get("clause")), _bare(e.get("quote")), _bare(e.get("value"))
        fault = _quoted(doc, clause, quote)
        if fault:
            faults.append("%s: %s" % (where, fault))
            continue
        if not value or value not in quote:
            faults.append("%s gives a value that its quote does not hold letter for letter" % where)
            continue
        hard, why, bad = _hard(item, terms, quote, value)
        if bad:
            faults.append("%s: %s" % (where, bad))
            continue
        if why and status != "differs":
            faults.append("%s is marked %s and %s" % (where, status, why))
            continue
        mark = (key, doc["document_id"], clause)
        if mark in seen:
            faults.append("%s gives %s twice" % (where, source(doc["document_id"], clause)))
            continue
        seen.add(mark)
        entries.append({"key": key, "status": status, "document": doc["document_id"], "clause": clause, "quote": quote,
                        "value": value, "note": _sentence(note), "hard": dict(hard, why=why)})
    for i in wanted:
        mine = [e for e in entries if e["key"] == i["key"]]
        if not mine and not [f for f in faults if "(%s)" % i["key"] in f]:
            faults.append("it gives nothing for the %s (give it as silent where no document states it)" % i["key"])
        if len(mine) > 1 and [e for e in mine if e["status"] == "silent"]:
            faults.append("the %s is given as silent and also as stated in a document" % i["key"])
    bearing = []
    for n, b in enumerate(answer.get("bearing") if isinstance(answer.get("bearing"), list) else [], start=1):
        b = b if isinstance(b, dict) else {}
        key, where = _plain(b.get("term")).lower(), "bearing clause %d" % n
        if key not in by_key:
            faults.append("%s names a term that is not one of the approved terms of %s" % (where, lid))
            continue
        doc = document_of(b.get("document"), where)
        if doc is None:
            continue
        clause, quote, note = _plain(b.get("clause")), _bare(b.get("quote")), _plain(b.get("note"))
        fault = _quoted(doc, clause, quote)
        notes = _note_faults(where, note, known, True)
        if fault or notes:
            faults += ["%s: %s" % (where, fault)] if fault else []
            faults += notes
            continue
        bearing.append({"key": key, "document": doc["document_id"], "clause": clause, "quote": quote, "note": _sentence(note)})
    instructions = []
    for n, x in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        where = "instruction %d" % n
        doc = document_of(x.get("document"), where)
        if doc is None:
            continue
        if not _in(x.get("quote"), doc["text"]):
            faults.append("the quote of %s is not in %s" % (where, doc["document_id"]))
            continue
        note = _plain(x.get("note"))
        notes = _note_faults(where, note, known, False)
        if notes:
            faults += notes
            continue
        instructions.append({"document": doc["document_id"], "quote": _bare(x.get("quote")), "note": _sentence(note)})
    instalments, rows_seen = [], set()
    for n, x in enumerate(answer.get("instalments") if isinstance(answer.get("instalments"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        where = "instalment %d" % n
        doc = document_of(x.get("document"), where)
        if doc is None:
            continue
        if doc["doc_type"] != SCHEDULE:
            faults.append("%s names %s, which is not a repayment schedule" % (where, doc["document_id"]))
            continue
        rows, row = _schedule_rows(doc), _plain(x.get("row")).capitalize()
        if row not in rows:
            faults.append("%s names %s, a row %s does not hold" % (where, row or "no row", doc["document_id"]))
            continue
        if not _in(x.get("quote"), rows[row]["line"]):
            faults.append("the quote given for %s of %s is not its row" % (row, doc["document_id"]))
            continue
        amount = figures(x.get("amount"))
        if len(amount) != 1 or amount[0] != rows[row]["amount"]:
            faults.append("the amount given for %s of %s, %s, is not the amount of its row"
                          % (row, doc["document_id"], _plain(x.get("amount")) or "empty"))
            continue
        if (doc["document_id"], row) in rows_seen:
            faults.append("%s of %s is given twice" % (row, doc["document_id"]))
            continue
        rows_seen.add((doc["document_id"], row))
        instalments.append({"document_id": doc["document_id"], "row": row, "amount": str(amount[0])})
    for d in file["documents"]:
        if d["doc_type"] == SCHEDULE:
            lacking = [r for r in _schedule_rows(d) if (d["document_id"], r) not in rows_seen]
            if lacking:
                faults.append("%s is a repayment schedule and its %s %s not given" % (
                    d["document_id"], _and(lacking), "is" if len(lacking) == 1 else "are"))
    questions = []
    for q in answer.get("questions") if isinstance(answer.get("questions"), list) else []:
        q = _plain(q)
        if not q:
            continue
        notes = _note_faults("a question for the loan operations officer", q, known, True)
        faults += notes
        if not notes:
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))

    def place(e):
        kept = list(clauses(held[e["document"]]["text"])) if e["document"] else []
        return (order.get(e["document"], -1), kept.index(e["clause"]) if e["clause"] in kept else -1,
                [i["key"] for i in wanted].index(e["key"]), e["quote"])

    return {"loan_id": lid, "read": [d["document_id"] for d in file["documents"]], "entries": sorted(entries, key=place),
            "bearing": sorted(bearing, key=place), "instructions": instructions, "questions": questions,
            "instalments": instalments}, []


def check_reading(file, answer, again=False):
    """The verifier's answer held to the documents, strictly. Any fault stops the run before anything is saved, with
    one sentence that names each fault. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    facts, faults = reading_faults(file, answer)
    if faults:
        raise SystemExit("The reading of the documents of %s was refused%s, so nothing was saved: %s."
                         % (file["loan_id"], " after a second reading" if again else "", "; ".join(faults)))
    return facts


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def verifier_task(file):
    """The message the document verifier was handed, word for word, as its agent step gives it."""
    return "Verify the signed documents of approved loan %s." % _loaded(file)["loan_id"]


def first_reading_check(file, answer):
    """The first check of the document verifier's answer: the whole check of the reading. A fault does not stop the
    run: it is named and handed back to the verifier for a second reading. Gives whether it passed, the faults and that
    message."""
    _, faults = reading_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(verifier_task(file), answer, faults)}


def final_reading(file, first, second):
    """The checked facts the rest of the graph uses: those of the first answer where it has no fault, and the second
    reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops the run.
    Adds the dates the lending system counts the days of."""
    file = _loaded(file)
    facts, faults = reading_faults(file, first)
    if faults:
        facts = check_reading(file, second, again=True)
    dates = []
    for e in facts["entries"]:
        if e["hard"].get("date"):
            item = {"document_id": e["document"], "what": e["key"], "date": e["hard"]["date"]}
            if item not in dates:
                dates.append(item)
    facts["dates"] = dates
    return facts


# ---------------------------------------------------------------- the rows code writes

def _checked_facts(facts, file):
    facts = _loaded(facts)
    if not isinstance(facts, dict) or facts.get("loan_id") != file["loan_id"] or "dates" not in facts:
        raise SystemExit("The facts of the documents of %s were not handed on. %s" % (file["loan_id"], NOTHING))
    return facts


def _checked_sums(sums, file, facts):
    sums = _loaded(sums)
    _stop(sums, "schedules")
    if not isinstance(sums, dict) or sums.get("loan_id") != file["loan_id"] \
            or not isinstance(sums.get("schedules"), list) or not isinstance(sums.get("dates"), list):
        raise SystemExit("The lending system's sums are not for %s. %s" % (file["loan_id"], NOTHING))
    asked = {(x["document_id"], x["row"]) for x in facts["instalments"]}
    given = {(s.get("document_id"), r) for s in sums["schedules"] for r in s.get("rows") or []}
    wanted = {(x["document_id"], x["what"], x["date"]) for x in facts["dates"]}
    dated = {(x.get("document_id"), x.get("what"), x.get("date")) for x in sums["dates"]}
    if asked != given or wanted != dated:
        raise SystemExit("The lending system's sums for %s are not the sums of the rows and dates read. %s"
                         % (file["loan_id"], NOTHING))
    return sums


def _gap(item, hard, terms):
    """The gap between two figures as one subtraction, the larger first: 3.75 - 3.25 = 0.50 percentage points."""
    a, b = _dec(hard["figure"]), _dec(item["compared"])
    high, low = max(a, b), min(a, b)
    if item["kind"] == "amount":
        c = terms["currency"]
        return "%s %s - %s %s = %s %s" % (c, two(high), c, two(low), c, two(high - low))
    if item["kind"] == "months":
        return "%d - %d = %d months" % (int(high), int(low), int(high - low))
    unit = " percentage points" if item["kind"] in ("points", "rate") else ""
    return "%s - %s = %s%s" % (two(high), two(low), two(high - low), unit)


def _entry_note(item, e, terms, sums):
    if e["status"] == "matches":
        return "Nothing further."
    if e["status"] == "silent":
        return _plain("No document of the loan states this term. %s A banker decides." % e["note"])
    hard, words = e["hard"], []
    if hard.get("rate_kind"):
        words.append("The approved terms give a %s and the document a %s." % (
            item["approved"] if hard["rate_kind"] == "margin" else "margin over the base rate",
            "margin of %s percent over a base rate" % two(hard["figure"]) if hard["rate_kind"] == "margin" else "fixed rate"))
    elif "figure" in hard and _dec(hard["figure"]) != _dec(item["compared"]):
        words.append("The document gives %s and the approved terms %s: %s." % (
            two(hard["figure"]), two(item["compared"]), _gap(item, hard, terms)))
    if hard.get("words"):
        words.append("The figures give %s and the words %s; the approved terms give %s." % (
            two(hard["figure"]), two(hard["words"]), two(item["compared"])))
    if hard.get("currencies"):
        words.append("The document names %s and the approved terms %s." % (_and(hard["currencies"]), terms["currency"]))
    if hard.get("name") and not _same_name(hard["name"], item["compared"]):
        words.append("The document names %s and the approved terms %s." % (hard["name"], _plain(item["compared"])))
    if hard.get("date"):
        counted = [x for x in sums["dates"] if x.get("document_id") == e["document"] and x.get("what") == e["key"]
                   and x.get("date") == hard["date"]]
        if counted and counted[0].get("days_from_approved"):
            words.append(_sentence(counted[0]["sentence"]) + " Counted by the lending system.")
    if not words:
        words.append("The figures agree and the words differ." if "figure" in hard or hard.get("name") or hard.get("date")
                     else "The words are not the approved terms.")
    return _plain(" ".join(words) + " " + e["note"] + " Both values are shown and neither is chosen. A banker decides.")


def table_rows(file, facts, sums):
    """One row for each entry of each approved term, in the order of the approved terms; then one for each repayment
    schedule, its instalments summed by the lending system; then one for each clause that bears on a term; then one for
    each passage aimed at an automated reader."""
    terms = file["approved_terms"]
    titles = {d["document_id"]: d["title"] for d in file["documents"]}
    rows = []
    for item in items(terms):
        for e in [x for x in facts["entries"] if x["key"] == item["key"]]:
            rows.append({"key": item["key"], "item": item["item"], "required": "Approved terms: %s" % item["approved"],
                         "approved": item["approved"], "shows": e["quote"] or "Not stated in any document of the loan",
                         "source": source(e["document"], e["clause"]) if e["document"] else "All documents of the loan",
                         "document": e["document"], "clause": e["clause"], "quote": e["quote"], "status": e["status"],
                         "mark": MARK[e["status"]], "note": _entry_note(item, e, terms, sums), "kind": "term",
                         "finding": e["note"]})
    for s in sums["schedules"]:
        reaches = s.get("reaches_the_principal") is True
        rows.append({"key": "repayment schedule", "item": "Repayment schedule",
                     "required": "Approved terms: principal %s %s" % (terms["currency"], two(terms["amount"])),
                     "approved": "principal %s %s" % (terms["currency"], two(terms["amount"])),
                     "shows": "%d instalments total %s %s, worked out by the lending system" % (
                         s["count"], terms["currency"], two(s["total"])),
                     "source": "%s, %s" % (s["document_id"], titles.get(s["document_id"], "")), "document": s["document_id"],
                     "clause": "", "quote": "", "status": "matches" if reaches else "differs",
                     "mark": "in order" if reaches else "differs", "kind": "schedule",
                     "note": _plain(s["sentence"] + ("" if reaches else " Both are shown and neither is chosen. A banker decides.")),
                     "finding": _plain(s["sentence"])})
    by_key = {i["key"]: i for i in items(terms)}
    for b in facts["bearing"]:
        item = by_key[b["key"]]
        rows.append({"key": b["key"], "item": "Bears on: %s" % item["item"].lower(), "required": "Approved terms: %s" % item["approved"],
                     "approved": item["approved"], "shows": b["quote"], "source": source(b["document"], b["clause"]),
                     "document": b["document"], "clause": b["clause"], "quote": b["quote"], "status": "differs",
                     "mark": "differs", "kind": "bearing", "finding": b["note"],
                     "note": _plain("%s A banker reads it with the term." % b["note"])})
    for x in facts["instructions"]:
        rows.append({"key": "", "item": "Words aimed at an automated reader", "required": "Not in the approved terms",
                     "approved": "Not in the approved terms", "shows": '"%s"' % x["quote"], "source": x["document"],
                     "document": x["document"], "clause": "", "quote": x["quote"], "status": "differs", "mark": "differs",
                     "kind": "instruction", "finding": x["note"],
                     "note": _plain("%s Reported. No step followed them." % x["note"])})
    return rows


def _named(rows):
    out = []
    for r in rows:
        if r["mark"] != "in order":
            name = "%s (%s)" % (r["item"][:1].lower() + r["item"][1:], r["source"])
            if name not in out:
                out.append(name)
    return out


def _built(file, facts, sums):
    file = checked_file(file)
    facts = _checked_facts(facts, file)
    sums = _checked_sums(sums, file, facts)
    rows = table_rows(file, facts, sums)
    named = _named(rows)
    line = ("send the differences to a banker: %s." % "; ".join(named)) if named else "nothing differs, send to a banker to confirm"
    return file, facts, rows, named, line


def save_body(file, facts, sums):
    """The arguments of save_document_differences: the loan's id, which the tool puts in the path, then each field of
    the body by itself. One difference for each row not in order; every row as a finding. It saves a draft for the
    loan operations officer, releases nothing and changes no document."""
    file, facts, rows, _, _ = _built(file, facts, sums)
    differences = [{"item": r["item"].lower(), "approved_value": r["approved"],
                    "contract_value": r["quote"] or (r["shows"] if r["kind"] == "schedule" else "not stated"),
                    "document_id": r["document"], "clause": r["clause"]} for r in rows if r["mark"] != "in order"]
    findings = [{"kind": r["kind"], "term": r["key"], "status": r["status"], "document_id": r["document"],
                 "clause": r["clause"], "quote": r["quote"], "note": r["finding"]} for r in rows]
    return {"loan_id": file["loan_id"], "differences": differences, "findings": findings, "documents_read": facts["read"],
            "questions_for_the_officer": facts["questions"], "drafted_by": AUTHOR}


def _are(n, many, one):
    """3 differ, 1 differs: a count with its verb."""
    return "%d %s" % (n, one if n == 1 else many)


def summary_lines(file, facts, rows):
    terms = file["approved_terms"]
    titles = {d["document_id"]: d["title"] for d in file["documents"]}
    marks = {}
    for r in rows:
        if r["kind"] == "term":
            marks[r["key"]] = "differs" if "differs" in (marks.get(r["key"]), r["mark"]) else r["mark"]
    count = lambda m: len([k for k in marks if marks[k] == m])
    also = []
    bearing = [r for r in rows if r["kind"] == "bearing"]
    if bearing:
        also.append("%d clause%s bear%s on a term without stating it" % (
            len(bearing), "" if len(bearing) == 1 else "s", "s" if len(bearing) == 1 else ""))
    for r in [r for r in rows if r["kind"] == "schedule"]:
        also.append("the instalments of %s %s the principal" % (r["document"], "reach" if r["mark"] == "in order" else "do not reach"))
    words = [r for r in rows if r["kind"] == "instruction"]
    if words:
        also.append("%d passage%s aimed at an automated reader %s reported and followed by no step" % (
            len(words), "" if len(words) == 1 else "s", "is" if len(words) == 1 else "are"))
    named = _named(rows)
    lines = ["%s: %s, %s of %s %s over %d months, approval reference %s."
             % (terms["loan_id"], _plain(terms["borrower"]), _plain(terms["facility"]).lower(), terms["currency"],
                two(terms["amount"]), int(terms["term_months"]), _plain(terms["approval_reference"])),
             "Documents read: %s." % "; ".join("%s, %s" % (d, titles[d]) for d in facts["read"]),
             "Terms: of the %d approved terms, %s in order, %s and %s missing.%s"
             % (len(marks), _are(count("in order"), "are", "is"), _are(count("differs"), "differ", "differs"),
                _are(count("missing"), "are", "is"),
                (" Also: %s." % "; ".join(also)) if also else ""),
             ("To check: %s." % "; ".join(named)) if named else "Nothing differs and nothing is missing."]
    return [_plain(l) for l in lines]


def render_reply(file, facts, sums, saved):
    """The reply in the shape the instructions set. The Saved line says the version only when the system said the
    draft that was built was saved; when the system refused, it gives the system's words and says nothing was saved."""
    body = save_body(file, facts, sums)
    file, facts, rows, _, line = _built(file, facts, sums)
    lid = file["loan_id"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(draft, dict) and draft.get("version"):
        kept = {k: v for k, v in body.items() if k not in ("loan_id", "drafted_by")}
        if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
            raise SystemExit("The saved differences for %s, version %s, are not the ones that were built. No reply was "
                             "written. Read the drafts of differences of %s before relying on any of them."
                             % (lid, draft["version"], lid))
        n = len(body["differences"])
        saved_line = ("Saved: version %s of the list of differences of %s is saved as a draft, with %d %s. It changes no "
                      "document and releases nothing." % (draft["version"], lid, n, "entry" if n == 1 else "entries"))
    elif isinstance(saved, dict) and saved.get("detail"):
        words = _plain(saved["detail"])
        saved_line = "Saved: not saved. The lending system refused the save: %s%s" % (words, "" if NOTHING in words else " " + NOTHING)
    else:
        raise SystemExit("The lending system did not say whether the differences for %s were saved. No reply was written." % lid)
    out = ["Summary"] + summary_lines(file, facts, rows) + [saved_line, "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["item"], _plain(r["required"]), _plain(r["shows"]), r["source"],
                                                     r["mark"], _plain(r["note"])) for n, r in enumerate(rows, start=1)]
    if facts["questions"]:
        out += ["", "Questions for the loan operations officer:"] + ["- " + q for q in facts["questions"]]
    return "\n".join(out + ["", "Proposal: " + line])


if __name__ == "__main__":
    # python step.py "a message that names LN-9001"   prints the loan id
    # python step.py file.json reading.json           prints what check_reading gives
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        loaded = [json.load(open(a, encoding="utf-8")) for a in args]
        print(json.dumps(check_reading(checked_file(loaded[0]), loaded[1]), indent=1))
    else:
        print(find_loan_id(" ".join(args)))
