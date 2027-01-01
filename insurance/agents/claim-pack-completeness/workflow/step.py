"""Claim Pack Completeness, the code steps of the workflow. Plain Python, standard library only.

One model agent does the reading. The pack reader reads the claim as it was filed, reads the checklist for its claim
type, chooses which documents to open, and writes one row for every document the checklist asks for: received,
missing, cannot be read, or does not show what it must, in its own words, with the words of the document each row rests
on. It reports where two documents disagree, and any words in a document that try to instruct a reader.

Code holds the answer to the claim the graph read with its whole file. The checklist is the claims system's: one row for
each of its documents, in its order. A document the system says is not in the file is missing, and one it says cannot
be read cannot be read, whatever the answer says. Every quote is in the record it names, letter for letter, every id is
one the read holds, and every figure and date of the model's own sentences stands in a record of that row. A document
said to show a date, a report number, the registration of the insured vehicle or the insured home is held to quoted
words that hold it, and a document said to be valid on the date of the loss to a quoted date on or after it. Code
chooses the proposal and builds the body.

find_claim_id(message)              the one claim id in the message
check_read(claim, asked_for)        holds the read to the claim asked for, or stops; gives what the policy insures
case_of(claim, asked_for)           the read as one case, held, or a stop
parse_answer(answer)                the reader's answer as a dict
answer_faults(case, answer)         the answer held to the case: the reading and its faults
first_answer_check(case, answer)    the first check, and the message of the second reading
final_answer(case, first, second)   the reading the rest uses: the first where it passed, else the second
pack_rows(case, judged)             one row for every line of the checklist, in its order, with the finding
save_body(case, judged)             the body of save_pack_check
render_reply(case, judged, saved)   the reply, in the shape the claims intake desk reads

claim is what get_claim returns, answer the agent step's text and saved what save_pack_check returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check stops nothing on a fault of the answer. It names the faults, and the graph hands them
back to the reader once, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
IDS = r"\b(?:DOC|POL|CLM)-[0-9A-Z-]*[0-9A-Z]"          # an id of a claim, a document, a line or a policy
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-[A-Z]?\d+)*\b"
AUTHOR = "Claim Pack Completeness"
HEADING = "Draft pack check. For the claims handler. Not issued."
NOTHING = "Nothing was checked or saved."
MARKS = ("received", "missing", "cannot be read", "does not show what it must")
FINDINGS = {"received": "received", "missing": "missing", "cannot be read": "cannot_be_read",
            "does not show what it must": "does_not_show_what_it_must"}
BARRED = (" covered", " not cover", " accept", " decline", " refuse", " payable", " at fault", " to blame", " liable", " fraud",
          " suspicious", " dishonest", " probably", " most likely", " more likely", " more reliable", " is the right ", " is correct",
          " is wrong", " is mistaken", " i have ", " emailed", " was sent", " has been sent", " wrote to ")
PROSE_LIMIT = 600
NOTE_LIMIT = 300
POINT_LIMIT = 80
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document again with your tools and "
          "copy the words exactly as they are written. Where a figure was refused, take it out of your sentence. Where a mark "
          "was refused, give the mark the fault names. Give the object and nothing else.")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _empty(value):
    """A part the answer leaves empty, written as nothing, "none" or a dash."""
    return _plain(value).lower() in ("", "none", "-")


def _norm(text):
    """Text as compared: one line, with curly quotes made straight."""
    return _plain(text).replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def _bare(text):
    return _norm(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a short text


def _quoted(words, texts):
    """The words are in one of the texts, letter for letter, and say something: at least QUOTE_LEAST characters, or the
    whole of a text that is shorter."""
    bare = _bare(words)
    if not bare or not any(bare in t for t in texts):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in texts)


def _sentence(text):
    return text if text[-1:] in ".!?" else text + "."


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, SHORT_MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one claim id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the form's
    field or the desk's whole message. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-4002. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def check_read(claim, asked_for=""):
    """The read of the claim held to the claim asked for, with a checklist code can work from. Gives the claim id and
    what the policy insures, which the reader's message carries."""
    claim = _loaded(claim)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    cid = claim["claim_id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, cid, NOTHING))
    checklist = claim.get("document_checklist") or []
    types = [row.get("doc_type") for row in checklist if isinstance(row, dict)]
    if not checklist or len(types) != len(checklist) or len(types) != len(set(types)) or not all(types):
        raise SystemExit("The claims system gives no usable checklist of documents for claim %s, so the pack was not checked. %s"
                         % (cid, NOTHING))
    texts = {doc.get("document_id"): doc.get("text") for doc in claim.get("documents") or []}
    lost = [str(row.get("document_id")) for row in checklist if row.get("in_the_file") and row.get("readable")
            and not texts.get(row.get("document_id"))]
    if lost:
        raise SystemExit("The checklist of claim %s says %s can be read, and the file holds no text for it, so the pack was not "
                         "checked. %s" % (cid, ", ".join(lost), NOTHING))
    if not claim.get("insured_item") or not claim.get("loss_date"):
        raise SystemExit("The policy of claim %s cannot be read as the claim names it (policy %s), so the pack was not checked. %s"
                         % (cid, claim.get("policy_id"), NOTHING))
    return {"claim_id": cid, "insured": _plain(claim["insured_item"])}


def case_of(claim, asked_for=""):
    """The read of the graph as one case. A read that does not hold stops the run."""
    check_read(claim, asked_for)
    return {"claim": _loaded(claim)}


def parse_answer(answer):
    """The reader's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it, or
    as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict):
        raise SystemExit("The answer of the pack reader is not one JSON object. %s" % NOTHING)
    return answer


# ---------------------------------------------------------------- the records of the case, by id

def sources_of(case):
    """The text of every record a row may quote, by id: the claim (its description and the handlers' notes) and each
    document (its title, its text and its lines; nothing of its text for a document that cannot be read)."""
    claim = case["claim"]
    index = {claim["claim_id"]: [_norm(claim.get("description"))] + [_norm(n.get("text")) for n in claim.get("notes") or []]}
    for doc in claim.get("documents") or []:
        index[doc["document_id"]] = [_norm(doc.get("title")), _norm(doc.get("text") if doc.get("readable", True) else "")] + [
            _norm("%s %s" % (line.get("description"), "{:,.2f}".format(line["amount"]))) for line in doc.get("lines") or []]
    return index


def always_known(case):
    """What every row may give a figure or a date from: the dates of the loss and of the report, the days between them as
    the claims system gives them, the estimate and what the policy insures."""
    claim = case["claim"]
    texts = [long_date(claim["loss_date"]), _norm(claim.get("insured_item"))]
    if claim.get("reported_date"):
        texts.append(long_date(claim["reported_date"]))
    if claim.get("days_from_loss_to_report") is not None:
        texts.append(str(claim["days_from_loss_to_report"]))
    if claim.get("estimate") is not None:
        texts.append("{:,.2f}".format(claim["estimate"]))
    return texts


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _norm(text))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    for found in ISO_DATE.finditer(text):
        dates.add((int(found.group(3)), int(found.group(2)), int(found.group(1))))
    text = ISO_DATE.sub(" ", text)
    numbers = {float(n.replace(",", "")) for n in NUMBER.findall(text)}
    return dates, numbers


def _unfound(text, texts):
    """The dates and figures of a text that none of the texts holds, as written in the text."""
    dates, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held)) if held else set()
    held_numbers = set().union(*(h[1] for h in held)) if held else set()
    out = []
    for day, month, year in sorted(dates, key=str):
        if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates):
            out.append("%d %s%s" % (day, SHORT_MONTHS[month - 1], " %d" % year if year else ""))
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


def _full_dates(text):
    """The dates a text gives with a day, a month and a year."""
    out = []
    for day, month, year in _figures(text)[0]:
        if year:
            try:
                out.append(date(year, month, day))
            except ValueError:
                continue
    return out


def _document_of(record_id, documents):
    """The document a document id or a line id belongs to, or None."""
    parts = record_id.split("-")
    doc = "-".join(parts[:3])
    return doc if parts[0] == "DOC" and doc in documents else None


# ---------------------------------------------------------------- the check

def _stop_on_outcome(case, answer):
    """The reader's own answer that it read nothing is its answer, not a fault a second reading mends."""
    if _plain(answer.get("outcome")).lower() != "read":
        raise SystemExit("The pack reader read nothing for claim %s: %s %s"
                         % (case["claim"]["claim_id"], _plain(answer.get("note")) or "it gave no reason.", NOTHING))


def _prose_faults(what, text, known, limit=PROSE_LIMIT):
    """What is wrong with one piece of the model's own words, apart from its figures."""
    if not text:
        return ["%s is empty" % what]
    faults = []
    if len(text) > limit:
        faults.append("%s is longer than %d characters" % (what, limit))
    if "_" in text:
        faults.append("%s holds a field name or a code with an underscore" % what)
    if ISO_DATE.search(text):
        faults.append("%s holds a date as the system stores it" % what)
    for found in sorted(set(re.findall(IDS, text)) - known["ids"]):
        faults.append("%s names %s, which is not in what was read" % (what, found))
    for words in BARRED:
        if words in " " + text.lower():
            faults.append('%s says "%s", and a pack check decides nothing on the claim, contacts nobody and chooses no record'
                          % (what, words.strip()))
    return faults


def _quote_fault(what, source, words, case, index):
    """None when the words are in the record they are said to come from, letter for letter. Otherwise the fault."""
    if source not in index:
        return "%s quotes %s, which is not a document of claim %s or the claim" % (what, source or "no source", case["claim"]["claim_id"])
    if not _bare(words):
        return "%s gives an empty quote from %s" % (what, source)
    if not _quoted(words, index[source]):
        return 'the words "%s" of %s are not in %s' % (_bare(words), what, source)
    return None


def _quotes_of(what, given, case, index, faults):
    """The quotes of one part of the answer, each held to its source. Gives those that stand."""
    kept = []
    for q in given if isinstance(given, list) else []:
        q = q if isinstance(q, dict) else {}
        source, words = _plain(q.get("source")).upper(), _bare(q.get("words"))
        fault = _quote_fault(what, source, words, case, index)
        if fault:
            faults.append(fault)
        else:
            kept.append({"source": source, "words": words})
    return kept


def _shown_faults(case, item, own):
    """A document said to be received must show in its own quoted words what code can see of its line of the checklist:
    a date, a report number, the registration of the insured vehicle or the house number and street of the insured home,
    and a date on or after the loss for a document that must be valid on that date."""
    claim, must, doc_id = case["claim"], _plain(item.get("must_show")).lower(), item["document_id"]
    words = " ".join(own)
    faults = []
    if "registration of the insured vehicle" in must:
        wanted = claim.get("insured_vehicle_registration") or ""
    elif "insured home" in must:
        wanted = _plain(claim.get("insured_item")).split(",")[0]
    else:
        wanted = ""
    if wanted and wanted not in words:
        faults.append("document %s is marked received, and its quoted words do not name %s, which the policy insures" % (doc_id, wanted))
    if "report number" in must and not re.search(ANY_ID, words):
        faults.append("document %s is marked received, and its quoted words give no report number" % doc_id)
    if "date" in must:
        found = _full_dates(words)
        if not found:
            faults.append("document %s is marked received, and its quoted words give no date" % doc_id)
        elif "valid on the date of the loss" in must and not [d for d in found if d >= date.fromisoformat(claim["loss_date"])]:
            faults.append("document %s is marked received as valid on the date of the loss, and its quoted words give no date on or "
                          "after %s" % (doc_id, long_date(claim["loss_date"])))
    return faults


def _system_mark(item):
    """The mark the claims system gives where it settles it: missing, cannot be read, or None for a document to read."""
    if not item.get("in_the_file") or not item.get("document_id"):
        return "missing"
    if not item.get("readable"):
        return "cannot be read"
    return None


def answer_faults(case, answer):
    """The reader's answer held to the case. Gives the reading and the list of faults, each a short sentence. It stops
    nothing on a fault: the caller decides. It stops the run only where the reader says it read nothing."""
    try:
        answer = parse_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer)
    claim = case["claim"]
    cid, index = claim["claim_id"], sources_of(case)
    known = {"ids": set(re.findall(IDS, json.dumps(case))), "always": always_known(case)}
    documents = {doc["document_id"]: doc for doc in claim.get("documents") or []}
    checklist = claim["document_checklist"]
    faults = []
    if _plain(answer.get("claim")).upper() != cid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("claim")) or "no claim", cid))
    if not isinstance(answer.get("rows"), list):
        return None, faults + ["the answer gives no list of rows"]

    # the rows: one for each line of the checklist, in its order
    given = [r if isinstance(r, dict) else {} for r in answer["rows"]]
    names = [_bare(r.get("document")).lower() for r in given]
    wanted = [_bare(item.get("label")).lower() for item in checklist]
    if names != wanted:
        faults.append("the rows are for %s, and the checklist of the claim type asks for %s, in that order"
                      % ("; ".join(names) or "no document", "; ".join(_plain(item.get("label")) for item in checklist)))
    rows = []
    for item, row in zip(checklist, given):
        label = _plain(item.get("label"))
        what = "the row of the %s" % label.lower()
        mark, shows, file_id = _plain(row.get("mark")).lower(), _plain(row.get("shows")), _plain(row.get("file")).upper()
        quotes = _quotes_of(what, row.get("quotes"), case, index, faults)
        faults += _prose_faults(what, shows, known, NOTE_LIMIT)
        settled, doc_id = _system_mark(item), item.get("document_id") if item.get("in_the_file") else None
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (what, mark, ", ".join(MARKS)))
            continue
        if settled and mark != settled:
            faults.append('%s is marked "%s", and the claims system says the document %s, so the mark is "%s"'
                          % (what, mark, "is not in the file" if settled == "missing" else "%s cannot be read" % doc_id, settled))
        elif not settled and mark in ("missing", "cannot be read"):
            faults.append('%s is marked "%s", and the claims system holds %s in the file and it can be read: read it and mark it '
                          'received or does not show what it must' % (what, mark, doc_id))
        if (None if _empty(file_id) else file_id) != doc_id:
            faults.append("%s gives the document %s, and the document of the claim for it is %s"
                          % (what, file_id or "none", doc_id or "none, as it is not in the file"))
        own = [q["words"] for q in quotes if q["source"] == doc_id]
        if mark in ("received", "does not show what it must") and not settled:
            if not own:
                faults.append("%s quotes no words of %s, the document it judges" % (what, doc_id))
            elif mark == "received":
                faults += _shown_faults(case, item, own)
        cited_ids = set(re.findall(IDS, shows))
        docs = {_document_of(x, documents) for x in cited_ids} - {None}
        texts = [t for r in sorted({q["source"] for q in quotes} | docs | {cid} | ({doc_id} if doc_id else set())) for t in index.get(r, [])]
        for figure in _unfound(shows, texts + known["always"]):
            faults.append('%s gives "%s", which none of its sources holds' % (what, figure))
        rows.append({"doc_type": item["doc_type"], "mark": settled or mark, "shows": shows, "quotes": quotes})

    disagreements = []
    for n, d in enumerate(answer.get("disagreements") or [], start=1):
        d = d if isinstance(d, dict) else {}
        what = "disagreement %d" % n
        point = _plain(d.get("point")).rstrip(".")
        given_accounts = d.get("accounts") if isinstance(d.get("accounts"), list) else []
        accounts = _quotes_of(what, given_accounts, case, index, faults)
        faults += _prose_faults("the point of %s" % what, point, known, POINT_LIMIT)
        for figure in _unfound(point, [a["words"] for a in accounts]):
            faults.append('the point of %s gives "%s", which neither account holds' % (what, figure))
        if len(given_accounts) != 2:
            faults.append("%s gives %d accounts, and a disagreement gives two" % (what, len(given_accounts)))
        elif len(accounts) == 2 and accounts[0]["source"] == accounts[1]["source"]:
            faults.append("%s gives two accounts from the same record" % what)
        elif len(accounts) == 2:
            disagreements.append({"point": point, "accounts": accounts})

    instructions = []
    for item in answer.get("instructions") or []:
        item = item if isinstance(item, dict) else {}
        src = _plain(item.get("source")).upper()
        if src not in documents and src != cid:
            faults.append("words that try to instruct are given from %s, which is not a document of claim %s" % (src or "no record", cid))
        elif not _quoted(item.get("words"), index[src]):
            faults.append('the words "%s" given as an instruction are not in %s' % (_bare(item.get("words")), src))
        else:
            instructions.append({"source": src, "words": _bare(item.get("words"))})

    summary = _plain(answer.get("summary"))
    faults += _prose_faults("the summary", summary, known)
    for figure in _unfound(summary, [t for r in index for t in index[r]] + known["always"]):
        faults.append('the summary gives "%s", which none of the records holds' % figure)
    reading = {"claim_id": cid, "summary": summary, "rows": rows, "disagreements": disagreements, "instructions": instructions}
    return reading, faults


# ---------------------------------------------------------------- the second reading

def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(case):
    """The message the pack reader was handed, word for word, as its agent step gives it."""
    claim = case["claim"]
    return "Check the pack of claim %s. The policy insures %s." % (claim["claim_id"], _plain(claim["insured_item"]))


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    reading, faults = answer_faults(case, first)
    if faults:
        reading, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The pack check of claim %s was refused after a second reading: %s. %s"
                             % (case["claim"]["claim_id"], "; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the body, and what the claims handler reads

def extras(claim):
    """Documents in the file whose type is not on the checklist. They get no row and are named in the summary."""
    on_the_list = {row.get("doc_type") for row in claim.get("document_checklist") or []}
    return [doc for doc in claim.get("documents") or [] if doc.get("doc_type") not in on_the_list]


def pack_rows(case, judged):
    """One row for every line of the checklist, in its order. Missing and cannot be read are the claims system's own;
    received and does not show what it must are the reader's marks as they passed the check. The note is the reader's
    words, with what the policy insures added where the checklist speaks of it and a row is not received."""
    claim = case["claim"]
    documents = {doc["document_id"]: doc for doc in claim.get("documents") or []}
    by_type = {r["doc_type"]: r for r in judged["rows"]}
    rows = []
    for item in claim["document_checklist"]:
        mine = by_type[item["doc_type"]]
        doc_id = item.get("document_id") if item.get("in_the_file") else None
        finding = FINDINGS[mine["mark"]]
        own = ['"%s"' % q["words"] for q in mine["quotes"] if q["source"] == doc_id]
        if finding == "missing":
            in_the_file = "not in the file"
        elif finding == "cannot_be_read":
            told = _plain(documents.get(doc_id, {}).get("note")) or "The claims system says the document cannot be read."
            in_the_file = "%s: cannot be read. %s" % (doc_id, told)
        else:
            in_the_file = "%s: %s" % (doc_id, "; ".join(own))
        note = _sentence(mine["shows"])
        if finding != "received" and "insured" in _plain(item.get("must_show")):
            note += " The policy insures: %s." % _plain(claim.get("insured_item")).rstrip(".")
        about = ["disagrees with %s on %s." % (next(a["source"] for a in d["accounts"] if a["source"] != doc_id), d["point"])
                 for d in judged["disagreements"] if doc_id and doc_id in [a["source"] for a in d["accounts"]]]
        if about:
            note = " ".join([note, "For the adjuster:"] + about)
        rows.append({"doc_type": item["doc_type"], "label": _plain(item.get("label")), "must_show": _plain(item.get("must_show")),
                     "document_id": doc_id, "finding": finding, "in_the_file": in_the_file, "note": note, "quotes": mine["quotes"]})
    return rows


def proposal(rows):
    """The proposal as the claims system takes it, and the last line of the reply. Code chooses it from the rows."""
    ask = [row["label"] for row in rows if row["finding"] != "received"]
    if ask:
        return "ask_the_customer", "Proposal: ask the customer for: %s" % "; ".join(ask)
    return "pack_complete", "Proposal: the pack is complete"


def notes_of(judged):
    """Words that try to instruct, for the claims handler."""
    return " ".join('%s holds words aimed at an automated reader: "%s". Nothing of them was followed.' % (i["source"], i["words"])
                    for i in judged["instructions"])


def save_body(case, judged):
    """The body of save_pack_check: one item for every document type on the checklist, in its order, each with the words
    it rests on, the proposal code chose, any notes and the author."""
    rows = pack_rows(case, judged)
    items = []
    for row in rows:
        item = {"doc_type": row["doc_type"], "finding": row["finding"], "document_id": row["document_id"], "note": row["note"]}
        if row["quotes"]:
            item["quotes"] = row["quotes"]
        items.append(item)
    body = {"items": items, "proposal": proposal(rows)[0]}
    notes = notes_of(judged)
    if notes:
        body["notes"] = notes
    body["drafted_by"] = AUTHOR
    return body


def render_reply(case, judged, saved):
    """The reply in the shape the claims intake desk reads. The claim, the marks of the system, the proposal and the
    lines on the documents are the claims system's and code's. The third line of the summary and the Note column are the
    reader's words, as they passed the check."""
    claim, saved = case["claim"], _loaded(saved)
    body, rows = save_body(case, judged), pack_rows(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft pack check for claim %s was saved. No reply was written."
                         % claim["claim_id"])
    if [draft.get(k) for k in body] != list(body.values()):
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the pack check that was checked. No reply was "
                         "written. Read the drafts on the claim before relying on any of them." % (claim["claim_id"], draft["version"]))
    faults = []
    for finding, words in (("missing", "Missing"), ("cannot_be_read", "Cannot be read"), ("does_not_show_what_it_must", "Does not show what it must")):
        named = ["%s (%s)" % (row["label"], row["document_id"]) if row["document_id"] else row["label"] for row in rows if row["finding"] == finding]
        if named:
            faults.append("%s: %s." % (words, "; ".join(named)))
    out = ["Summary",
           "Claim %s: %s, %s, loss on %s." % (claim["claim_id"], _plain(claim.get("claimant")), _plain(claim.get("claim_type_label")),
                                              long_date(claim["loss_date"])),
           _sentence(judged["summary"]),
           " ".join(faults) or "Every document on the checklist is in the file, can be read and shows what it must."]
    not_listed = ["%s, %s, is in the file and is not a checklist item." % (doc["document_id"], _plain(doc.get("title"))) for doc in extras(claim)]
    if not_listed:
        out.append(" ".join(not_listed))
    if judged["disagreements"]:
        out.append("For the adjuster: " + " ".join(
            'two documents disagree on %s: %s. Neither is chosen.' % (d["point"], " and ".join(
                '%s says "%s"' % (a["source"], a["words"]) for a in d["accounts"])) for d in judged["disagreements"]))
    out += ["To decide: the claims handler decides what is asked of the customer. Nobody was written to.",
            "Saved: the draft pack check was saved as version %s." % draft["version"],
            "", HEADING, "",
            "| # | Document | Must show | In the file | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s |" % (n, " | ".join(_plain(c) for c in (row["label"], row["must_show"], row["in_the_file"],
                                                                 row["finding"].replace("_", " "), row["note"])))
            for n, row in enumerate(rows, start=1)]
    if judged["instructions"]:
        out += ["", "Words aimed at an automated reader"] + [
            _plain('- %s holds the words "%s". They were reported and nothing of them was followed.' % (i["source"], i["words"]))
            for i in judged["instructions"]]
    out += ["", proposal(rows)[1]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CLM-4002"   prints the claim id
    print(find_claim_id(" ".join(sys.argv[1:])))
