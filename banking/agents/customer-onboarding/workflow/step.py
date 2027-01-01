"""Customer Onboarding, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the checking of records. The document reader reads every document of an
individual's account opening application as it reads: the identity card front and back, the bill or the statement as a
letter, a statement in the applicant's own words, with the scan notes. It gives each field it read with the line it
was read from, and everything that does not fit. The records checker is handed those checked facts, the comparisons
code made, the dates the onboarding system worked out and the screenings, chooses its own look-ups, and says whether
the stated occupation and source of funds fit the product and the expected activity, each point with its sources.
Code compares the hard fields, holds both answers to what was read, chooses the proposal and saves the draft.

find_application_id(message)                       the one application id in the message
checked_application(application, asked_for)        holds the read of the application to the one asked for, or stops
parse_answer(answer, what)                         a model agent's answer as a dict
reading_faults(application, answer)                the reader's fields held to the documents' words, and the faults
first_reading_check(application, answer)           the first check of the reader's answer, and the message of its
                                                   second reading
final_reading(application, first, second)          the checked facts, the dates to work out and the names to screen
entries_to_read(application, facts, by_form, by_document, by_other)
                                                   the ids of every hit of the three screenings, for one read of the list
checker_message(application, facts, dates, by_form, by_document, by_other, entries, customers)
                                                   the message the records checker is handed
finding_faults(application, facts, dates, by_form, by_document, by_other, entries, customers, answer)
                                                   the checker's points held to the records, and the faults
first_finding_check(...)                           the first check of the checker's answer, and the message of its
                                                   second reading
final_finding(..., first, second)                  the checker's answer: the first where it passed, else the second
save_body(..., answer)                             the arguments of save_onboarding_file
render_reply(..., answer, saved)                   the reply, in the shape the onboarding and review desk reads

application is what read_onboarding_application returns with the words of every document, facts what final_reading
gives, dates what work_out_onboarding_dates returns, by_form, by_document and by_other what screen_name returns for
the name on the form, the name on the identity document and the other name the card gives, entries what
get_watchlist_entries returns, customers what search_customers returns for the name on the form and saved what
save_onboarding_file returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

APPLICATION_ID = r"\bONB-\d{4}\b"
RECORD_ID = re.compile(r"^(?:ONB-\d{4}|OND-\d{4}-\d{2}|WL-\d{4}|CUS-\d{4})$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Customer Onboarding (model-led)"
NOTHING = "Nothing was saved."
IDENTITY = "identity_document"
ADDRESS = "proof_of_address"
DOCUMENT_NAMES = {IDENTITY: "Identity document", ADDRESS: "Proof of address"}
REQUIRED = {IDENTITY: ("full name", "date of birth", "nationality", "document number", "date of expiry"),
            ADDRESS: ("full name", "address", "document date")}
OPTIONAL = {IDENTITY: ("date of issue", "place of birth", "former name"), ADDRESS: ()}
OTHER_FIELDS = ("full name",)
DATE_FIELDS = ("date of birth", "date of expiry", "date of issue", "document date")
NOT_SHOWN = "not shown"
MISFIT_KINDS = ("name", "date", "address", "number", "scan", "instruction", "other")
TOPICS = ("occupation", "source of funds", "screening", "existing customer", "document", "instruction", "other")
FIT_TOPICS = ("occupation", "source of funds")
FIT_MARKS = {"fits": "agrees", "does not fit": "differs", "cannot tell": "needs a person"}
FORM_FIELDS = (("full_name", "full name", "Full name"), ("date_of_birth", "date of birth", "Date of birth"),
               ("nationality", "nationality", "Nationality"), ("id_number", "document number", "Identity number"),
               ("address", "address", "Address"))
COMPARED_ON = {"full_name": (IDENTITY, ADDRESS), "date_of_birth": (IDENTITY,), "nationality": (IDENTITY,),
               "id_number": (IDENTITY,), "address": (ADDRESS,)}
ACCENTS = {"a": "àáâãäåā", "c": "çćč", "e": "èéêëēė", "i": "ìíîïī", "n": "ñń", "o": "òóôõöøō", "u": "ùúûüū", "y": "ýÿ",
           "s": "šś", "z": "žźż"}
SHORT_WORDS = {"rd": "road", "st": "street"}
NO_NAMES = ("", "none", "no", "n/a", "-")
CLOSE_SCORE = 90
DECIDES = ("recommend approv", "recommend declin", "should be approved", "should be declined", "i approve", "i decline",
           "is approved", "is declined", "be approved", "be declined", "open the account", "account is open",
           "account can be opened", "be opened", "has been opened", "mark every check as passed", "checks as passed")
COUNTS = 12  # a whole number up to this is a count (two names, three screenings), not a figure to hold to a record
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
HEADING = "Draft file. For the onboarding officer. Not issued."
COLUMNS = "| # | Item | Checked against | The file shows | Source | Mark | Note |"
NOT_TOLD = "the branch is not to open the account, and nothing is to be said to the applicant about the reason"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the documents or the records "
          "again with your tools and copy the words exactly as they stand. Give the object and nothing else.")
READ_KEYS = ("application_id", "kind", "status", "applicant", "product", "received", "form", "documents")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _bare(text):
    return _plain(text).strip(END_MARKS)


QUOTE_LEAST = 4         # a quote is at least this long, unless it is the whole of a text that is shorter


def _in(quote, text):
    """True when the quote stands in the text, letter for letter, with the end marks at either end stripped."""
    bare = _bare(quote)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == _bare(held)


def _and(items):
    items = list(items)
    return "" if not items else items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def read_date(text):
    """18 APR 1990, 12 August 2026, 12 Aug 2026 or 2026-08-12 as 2026-08-12; None when it is not a date."""
    text = _plain(text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def day(iso):
    """2026-11-24 as 24 Nov 2026. A value that is not a date is given as it is."""
    text = str(iso or "")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", text):
        return _plain(text)
    return "%d %s %s" % (int(text[8:10]), SHORT_MONTHS[int(text[5:7]) - 1], text[:4])


def ending(number):
    """An identity number shown by its last four characters only, as in ending 2045."""
    kept = re.sub(r"[^A-Za-z0-9]", "", str(number or ""))
    return "ending %s" % kept[-4:]


def numbers_in(text):
    """The figures a text holds, in order. Ids are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]


def figures_in(text):
    """The dates (as 2026-11-12) and the other figures a text holds."""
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
    return dates, set(numbers_in(text))


def _folded(text):
    """Letters without accents, in lower case."""
    out = str(text or "").lower()
    for plain, marked in ACCENTS.items():
        for letter in marked:
            out = out.replace(letter, plain)
    return out


def _name_words(name):
    return re.sub(r"[^a-z\- ]", " ", _folded(name)).split()


def _address_words(address):
    return sorted(SHORT_WORDS.get(w, w) for w in re.sub(r"[^a-z0-9 ]", " ", _folded(address)).split())


def same_value(field, form_value, document_value):
    """Whether the form and the document say the same, and a note when they do only by a rule that lets a small
    difference stand: capital letters and accents, the order of words in an address, Rd for Road and St for Street, a
    middle name left off the form. A one-letter difference in a name is a difference. Dates are compared as dates."""
    if field == "full_name":
        f, d = _name_words(form_value), _name_words(document_value)
        if f == d:
            return True, "" if str(form_value).strip() == str(document_value).strip() else "Only capital letters or accents differ, which the bank does not count."
        if len(f) == 2 and len(d) > 2 and f == [d[0], d[-1]]:
            return True, "The form leaves off a middle name the document shows, with the same first and last names, which the bank does not count."
        return False, ""
    if field == "address":
        if _address_words(form_value) == _address_words(document_value):
            return True, "" if str(form_value).strip() == str(document_value).strip() else "Only capital letters, accents, the order of words or Rd and St differ, which the bank does not count."
        return False, ""
    if field == "id_number":
        return re.sub(r"\s", "", str(form_value)).upper() == re.sub(r"\s", "", str(document_value)).upper(), ""
    if field == "nationality":
        return _folded(form_value).strip() == _folded(document_value).strip(), ""
    if field == "date_of_birth":
        return (read_date(form_value) or str(form_value).strip()) == (read_date(document_value) or str(document_value).strip()), ""
    return str(form_value).strip() == str(document_value).strip(), ""


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, the desk's message or the published form as JSON. A document id (OND-1001-01) is
    not an application id. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one account opening application by its id, for example ONB-1001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        raise SystemExit("%s %s" % (_plain(read["detail"]), NOTHING))


def checked_application(application, asked_for=""):
    """The read of the application as it was received, held to the application asked for, to the parts the file is
    written from and to an application from an individual with at least one of the two documents the bank requires."""
    application = _loaded(application)
    _stop(application, "application_id")
    if not isinstance(application, dict) or not application.get("application_id"):
        raise SystemExit("The read of the application did not come back as one account opening application. %s" % NOTHING)
    aid = application["application_id"]
    if asked_for and aid != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, aid, NOTHING))
    missing = [k for k in READ_KEYS if k not in application]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the file is written from. %s" % (aid, ", ".join(missing), NOTHING))
    if application["kind"] != "individual":
        raise SystemExit("%s is an application from a %s. This workflow prepares the file of an application from an individual. %s"
                         % (aid, application["kind"], NOTHING))
    if any(not d.get("text") for d in application["documents"]):
        raise SystemExit("The read of %s does not give the words of every document: read it with the words. %s" % (aid, NOTHING))
    if not [d for d in application["documents"] if d.get("kind") in DOCUMENT_NAMES]:
        raise SystemExit("%s holds neither an identity document nor a proof of address, so there is no document to check. "
                         "Ask the applicant for both. %s" % (aid, NOTHING))
    return application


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


def _passages(item, held, aid, what, kinds=None):
    """The notes or the things that do not fit, each held to its document's words."""
    out, faults = [], []
    for note in item if isinstance(item, list) else []:
        note = note if isinstance(note, dict) else {}
        did = _bare(note.get("document")).upper()
        kind = _bare(note.get("kind")).lower()
        if did not in held:
            faults.append("a %s names %s, which is not a document of %s" % (what, did or "no document", aid))
        elif not _in(note.get("quote"), held[did]["text"]):
            faults.append("the quote of a %s on %s is not in the document" % (what, did))
        elif not _plain(note.get("note")):
            faults.append("a %s on %s says nothing" % (what, did))
        elif kinds is not None and kind not in kinds:
            faults.append("the kind of a %s on %s is %s, which is not one of %s" % (what, did, kind or "empty", ", ".join(kinds)))
        else:
            row = {"document": did, "quote": _bare(note["quote"]), "note": _sentence(note["note"])}
            if kinds is not None:
                row["kind"] = kind
            out.append(row)
    return out, faults


def reading_faults(application, answer):
    """The reader's answer held to the documents' words: the application is the one read; every document is answered
    once; every field is one its document's kind gives; every quote is in its document; every value stands in its
    quote; every date is a date; every field the bank compares is given, or given as not shown; every note and every
    thing that does not fit quotes its document. Gives the checked facts or None, and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    application = _loaded(application)
    try:
        answer = parse_answer(answer, "The reading of the documents")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    aid = application["application_id"]
    held = {d["document_id"]: d for d in application["documents"]}
    faults, docs, seen = [], [], set()
    if _bare(answer.get("application")).upper() != aid:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("application")) or "no application", aid))
    given = answer.get("documents")
    if not isinstance(given, list):
        faults.append("the reading must give the documents as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        did = _bare(item.get("document")).upper()
        if did not in held:
            faults.append("%s is not a document of %s" % (did or "a document with no id", aid))
            continue
        if did in seen:
            faults.append("%s is answered twice" % did)
            continue
        seen.add(did)
        doc = held[did]
        kind, text = doc.get("kind"), doc["text"]
        allowed = REQUIRED.get(kind, ()) + OPTIONAL.get(kind, ()) if kind in REQUIRED else OTHER_FIELDS
        fields, named = [], set()
        for f in item.get("fields") if isinstance(item.get("fields"), list) else []:
            f = f if isinstance(f, dict) else {}
            name, value, quote = _bare(f.get("field")).lower(), _plain(f.get("value")), f.get("quote") or ""
            if name not in allowed:
                faults.append("%s is not a field of a %s (%s)" % (name or "a field with no name", str(kind).replace("_", " "), did))
                continue
            if name in named and name != "former name":
                faults.append("%s gives the %s twice" % (did, name))
                continue
            named.add(name)
            if value.lower() == NOT_SHOWN:
                if name not in REQUIRED.get(kind, ()):
                    faults.append("%s gives the %s as not shown: leave out a field the document does not show" % (did, name))
                    continue
                fields.append({"field": name, "value": NOT_SHOWN, "quote": "", "date": ""})
                continue
            if not _in(quote, text):
                faults.append("the quote given for the %s of %s is not in the document" % (name, did))
                continue
            if not value or value not in _plain(quote):
                faults.append("the %s given for %s, %s, does not stand in its quote" % (name, did, value or "empty"))
                continue
            iso = read_date(value) if name in DATE_FIELDS else ""
            if name in DATE_FIELDS and not iso:
                faults.append("the %s of %s, %s, is not a date as the document writes it" % (name, did, value))
                continue
            fields.append({"field": name, "value": value, "quote": _bare(quote), "date": iso or ""})
        lacking = [n for n in REQUIRED.get(kind, ()) if n not in named]
        if lacking:
            faults.append("%s gives no %s (give a field the document does not show as not shown)" % (did, "; ".join(lacking)))
        docs.append({"document": did, "kind": str(kind).replace("_", " "), "title": doc.get("title", ""), "fields": fields})
    faults += ["%s is not answered" % did for did in held if did not in seen]
    notes, more = _passages(answer.get("notes"), held, aid, "note")
    misfits, other = _passages(answer.get("misfits"), held, aid, "thing that does not fit", MISFIT_KINDS)
    faults += more + other
    if faults:
        return None, list(dict.fromkeys(faults))
    order = {d["document_id"]: n for n, d in enumerate(application["documents"])}
    docs.sort(key=lambda d: order[d["document"]])
    return {"application_id": aid, "documents": docs, "notes": notes, "misfits": misfits}, []


def check_reading(application, answer, again=False):
    """The reader's answer held to the documents' words, strictly. Any fault stops the run before anything is saved,
    with one sentence that names each fault. again says that the answer is the one of the second reading."""
    application = _loaded(application)
    facts, faults = reading_faults(application, answer)
    if faults:
        raise SystemExit("The reading of the documents of %s was refused%s, so nothing was saved: %s."
                         % (application["application_id"], " after a second reading" if again else "", "; ".join(faults)))
    return facts


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(application):
    """The message the document reader was handed, word for word, as its agent step gives it."""
    return "Read the documents of account opening application %s." % _loaded(application)["application_id"]


def first_reading_check(application, answer):
    """The first check of the document reader's answer: the whole check of the reading. A fault does not stop the run:
    it is named and handed back to the document reader for a second reading. Gives whether it passed, the faults and
    that message."""
    _, faults = reading_faults(application, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(application), answer, faults)}


def _field(doc, name):
    """The first value of a field the reader gave for a document, "" when it gave none or gave it as not shown."""
    for f in (doc or {}).get("fields") or []:
        if f["field"] == name and f["value"] != NOT_SHOWN:
            return f
    return None


def _value(doc, name, iso=False):
    f = _field(doc, name)
    return (f["date"] if iso else f["value"]) if f else ""


def _read_docs(facts):
    """The reader's documents by the kind the bank requires: the first of each kind, None where none was received."""
    out = {IDENTITY: None, ADDRESS: None}
    for d in facts["documents"]:
        kind = d["kind"].replace(" ", "_")
        if kind in out and out[kind] is None:
            out[kind] = d
    return out


def final_reading(application, first, second):
    """The checked facts the rest of the graph uses: those of the first answer where it has no fault, and the second
    reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops the run.
    Adds the form, the dates for the onboarding system to work out and the names to screen: the name on the form, the
    name on the identity document and the other name the card gives (or the card's name again where it gives none)."""
    application = _loaded(application)
    facts, faults = reading_faults(application, first)
    if faults:
        facts = check_reading(application, second, again=True)
    form = application["form"]
    docs = _read_docs(facts)
    card = docs[IDENTITY]
    dates = []
    for kind, names in ((IDENTITY, ("date of birth", "date of issue", "date of expiry")), (ADDRESS, ("document date",))):
        for name in names:
            iso = _value(docs[kind], name, iso=True)
            if iso:
                dates.append({"document_id": docs[kind]["document"], "what": name, "date": iso})
    on_card = {"name": _value(card, "full name") or form.get("full_name") or "",
               "date_of_birth": _value(card, "date of birth", iso=True) or form.get("date_of_birth") or "",
               "country": _value(card, "nationality") or form.get("nationality") or ""}
    former = [f["value"] for f in (card or {}).get("fields") or [] if f["field"] == "former name"]
    facts.update(form={k.replace("_", " "): v for k, v in form.items()}, dates=dates,
                 form_name=form.get("full_name") or "", form_date_of_birth=form.get("date_of_birth") or "",
                 form_country=form.get("nationality") or "", document_name=on_card["name"],
                 document_date_of_birth=on_card["date_of_birth"], document_country=on_card["country"],
                 other_name=former[0] if former else on_card["name"], other_date_of_birth=on_card["date_of_birth"],
                 other_country=on_card["country"], former_names=former)
    return facts


# ---------------------------------------------------------------- the reads after the reading

def _checked_facts(facts, application):
    facts = _loaded(facts)
    if not isinstance(facts, dict) or facts.get("application_id") != application["application_id"] or "dates" not in facts:
        raise SystemExit("The facts of the documents of %s were not handed on. %s" % (application["application_id"], NOTHING))
    return facts


def _screened(screening, name, what, aid):
    screening = _loaded(screening)
    _stop(screening, "items")
    if not isinstance(screening, dict) or not isinstance(screening.get("items"), list) \
            or _plain((screening.get("query") or {}).get("name")) != _plain(name):
        raise SystemExit("The screening of %s for %s is not a screening of %s. %s" % (what, aid, name or "no name", NOTHING))
    return screening


def _screenings(application, facts, by_form, by_document, by_other):
    aid = application["application_id"]
    return [("the name on the form", facts["form_name"], _screened(by_form, facts["form_name"], "the name on the form", aid)),
            ("the name on the identity document", facts["document_name"],
             _screened(by_document, facts["document_name"], "the name on the identity document", aid)),
            ("the other name on the identity document" if facts["former_names"] else "the name on the identity document again",
             facts["other_name"], _screened(by_other, facts["other_name"], "the other name", aid))]


def _hit_ids(screenings):
    hits = sorted([h for _, _, s in screenings for h in s["items"]], key=lambda h: -h.get("score", 0))
    return list(dict.fromkeys(h["entry_id"] for h in hits))


def entries_to_read(application, facts, by_form, by_document, by_other):
    """The ids of every hit of the three screenings, best first, separated by commas, for one read of the list. Empty
    when no screening finds a hit. A screening that is not of the name planned stops the run."""
    application = checked_application(application)
    facts = _checked_facts(facts, application)
    return {"entry_ids": ",".join(_hit_ids(_screenings(application, facts, by_form, by_document, by_other)))}


def _held(application, facts, dates, by_form, by_document, by_other, entries, customers):
    """Every read of the run, each held to this application: the facts, the dates worked out, the three screenings,
    the entries of their hits and the customers found by the name on the form."""
    application = checked_application(application)
    facts = _checked_facts(facts, application)
    aid = application["application_id"]
    dates = _loaded(dates)
    _stop(dates, "dates")
    if not isinstance(dates, dict) or dates.get("application_id") != aid or not isinstance(dates.get("dates"), list):
        raise SystemExit("The dates worked out are not those of %s. %s" % (aid, NOTHING))
    screenings = _screenings(application, facts, by_form, by_document, by_other)
    entries = _loaded(entries)
    _stop(entries, "items")
    wanted = _hit_ids(screenings)
    got = [e.get("entry_id") for e in (entries.get("items") if isinstance(entries, dict) else None) or []]
    if not isinstance(entries, dict) or got != wanted:
        raise SystemExit("The entries read are not the entries of the hits of %s (%s). %s"
                         % (aid, ", ".join(wanted) or "none", NOTHING))
    customers = _loaded(customers)
    _stop(customers, "items")
    if not isinstance(customers, dict) or not isinstance(customers.get("items"), list):
        raise SystemExit("The search of the bank's customers for %s did not come back as a list. %s" % (aid, NOTHING))
    return {"application": application, "facts": facts, "dates": dates, "screenings": screenings,
            "entries": {e["entry_id"]: e for e in entries["items"]}, "customers": customers["items"]}


def _plain_keys(value):
    if isinstance(value, dict):
        return {str(k).replace("_", " "): _plain_keys(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain_keys(v) for v in value]
    return value


# ---------------------------------------------------------------- the rows code writes

def _date_item(run, document, what):
    for x in run["dates"]["dates"]:
        if x.get("document_id") == document and x.get("what") == what:
            return x
    return None


def _judged(run, entry):
    """A hit judged from the entry's own values against the identity document: strong only when the score is 90 or
    more, the entry's date of birth and nationality (code or name) are the applicant's, and the entry's identity
    number, where it has one, is the applicant's own. Gives the strength and what agrees and differs."""
    facts = run["facts"]
    card = _read_docs(facts)[IDENTITY]
    dob = _value(card, "date of birth", iso=True) or facts["form_date_of_birth"]
    nat = _folded(_value(card, "nationality") or facts["form_country"]).strip()
    number = _value(card, "document number") or facts["form"].get("id number", "")
    checks = [("date of birth", entry.get("date_of_birth"), (entry.get("date_of_birth") or "") == dob),
              ("nationality", entry.get("nationality_name") or entry.get("nationality"),
               nat in (_folded(entry.get("nationality")).strip(), _folded(entry.get("nationality_name")).strip())),
              ("identity number", entry.get("id_number"),
               re.sub(r"[^A-Z0-9]", "", str(entry.get("id_number") or "").upper()) == re.sub(r"[^A-Z0-9]", "", str(number).upper()))]
    said = ["%s %s" % (what, "not on the entry" if not value else "matches" if same else "differs") for what, value, same in checks]
    best = max([h.get("score", 0) for _, _, s in run["screenings"] for h in s["items"] if h["entry_id"] == entry["entry_id"]] or [0])
    strong = best >= CLOSE_SCORE and checks[0][2] and checks[1][2] and (not entry.get("id_number") or checks[2][2])
    return ("a strong match" if strong else "a possible match for Compliance to decide"), best, said


def _hits(run):
    """Each hit once, best first, with the name that found it, its score and its entry judged."""
    out = []
    for eid in _hit_ids(run["screenings"]):
        found = [(name, h) for _, name, s in run["screenings"] for h in s["items"] if h["entry_id"] == eid]
        name, hit = max(found, key=lambda x: x[1].get("score", 0))
        strength, score, said = _judged(run, run["entries"][eid])
        out.append({"entry_id": eid, "entry_name": hit.get("name", ""), "category": hit.get("category", ""), "score": score,
                    "screened": name, "strength": strength, "said": said})
    return out


def table_rows(run, found):
    """One row for each document the bank requires, then one for each field of the form a document gives, then the
    other names, the screening, the occupation and the source of funds, then one for each thing the reader found that
    does not fit. Each row has an item, what it is checked against, what the file shows, a source, a mark, a note, and
    what to ask the applicant for when it does not agree."""
    facts, application = run["facts"], run["application"]
    form, docs, rows = facts["form"], _read_docs(facts), []
    limit = run["dates"].get("proof_of_address_max_age_days", 90)
    for kind, label, rule in ((IDENTITY, "Identity document", "valid, not expired"),
                              (ADDRESS, "Proof of address", "dated within the last %d days" % limit)):
        doc = docs[kind]
        row = {"item": label, "against": "The bank's requirement: %s" % rule, "source": "The application's documents"}
        if doc is None:
            row.update(shows="Not received", mark="missing", note="The application holds no %s." % label.lower(),
                       ask="a %s %s, since none was received" % (label.lower(), rule))
            rows.append(row)
            continue
        what = "date of expiry" if kind == IDENTITY else "document date"
        item = _date_item(run, doc["document"], what)
        row["source"] = "%s, %s" % (doc["document"], what)
        if not _field(doc, what) or item is None:
            row.update(shows="%s shows no %s" % (doc["document"], what), mark="missing",
                       note="The reader found no %s on %s." % (what, doc["document"]),
                       ask="a %s that shows its %s, since %s shows none" % (label.lower(), what, doc["document"]))
        elif kind == IDENTITY:
            bad = bool(item.get("expired"))
            row.update(shows="Expired on %s, %s days before the bank date" % (day(item["date"]), "{:,}".format(
                           abs(item["days_before_the_bank_date"]))) if bad else "Valid until %s" % day(item["date"]),
                       mark="differs" if bad else "agrees", note=_sentence(item.get("sentence", "")))
            if bad:
                row["ask"] = "an identity document that is valid, since %s expired on %s" % (doc["document"], day(item["date"]))
        else:
            ok = bool(item.get("within_the_rule"))
            row.update(shows="%s dated %s, %s days old" % (doc["document"], day(item["date"]), "{:,}".format(item["age_days"])),
                       mark="agrees" if ok else "differs", note=_sentence(item.get("sentence", "")))
            if not ok:
                row["ask"] = ("a proof of address dated within the last %d days, since %s is dated %s, %s days old"
                              % (limit, doc["document"], day(item["date"]), "{:,}".format(item["age_days"])))
        rows.append(row)
    mismatches = []
    for key, name, label in FORM_FIELDS:
        given = form.get(key.replace("_", " "), "")
        values = [(docs[k]["document"], _field(docs[k], name)) for k in COMPARED_ON[key] if docs[k] is not None]
        printed = [(did, f) for did, f in values if f]
        shown = (lambda v: ending(v)) if key == "id_number" else (lambda v: day(read_date(v) or v)) if key == "date_of_birth" else _plain
        row = {"item": label, "against": "The application form"}
        if not printed:
            row.update(shows="Form: %s; no document on file shows it" % shown(given), source="The application form",
                       mark="missing", note="No document on file shows the %s." % label.lower(),
                       ask="a document that shows the %s" % label.lower())
            rows.append(row)
            continue
        differ, notes = [], []
        for did, f in printed:
            same, why = same_value(key, given, f["date"] or f["value"] if key == "date_of_birth" else f["value"])
            if not same:
                differ.append((did, f))
            elif why:
                notes.append(why)
        row.update(shows="Form: %s; %s" % (shown(given), "; ".join("%s: %s" % (did, shown(f["value"])) for did, f in printed)),
                   source="; ".join("%s, %s" % (did, name) for did, _ in printed))
        if differ:
            row.update(mark="differs", note="The form and %s differ. Neither value is chosen: the officer and the applicant "
                                            "settle which is right." % _and(did for did, _ in differ),
                       ask="which %s is right: %s on the application form or %s, and a document that shows it"
                           % (label.lower(), shown(given), _and("%s on %s" % (shown(f["value"]), did) for did, f in differ)))
            mismatches += [{"field": key, "form_value": str(given), "document_value": f["value"], "source_document_id": did,
                            "note": "The form and the document differ. Neither value is chosen."} for did, f in differ]
        else:
            row.update(mark="agrees", note=" ".join(dict.fromkeys(notes)) or "The form and every document that shows it say the same.")
        rows.append(row)
    card = docs[IDENTITY]
    former = facts.get("former_names") or []
    if former or "other names" in form:
        typed = _plain(form.get("other names", ""))
        none_typed = typed.lower() in NO_NAMES
        missing = [n for n in former if none_typed or _name_words(n) not in [_name_words(x) for x in typed.split(";")]]
        row = {"item": "Other names", "against": "The application form",
               "shows": "Form: %s; %s" % (typed or "none given", "%s: %s" % (card["document"], "; ".join(former)) if former else "no document gives another name"),
               "source": "%s, former name" % card["document"] if former else "The application form"}
        if missing:
            row.update(mark="differs", note="The identity document gives a name the form does not. It was screened.",
                       ask="every name the applicant has used, since %s gives %s and the form gives %s, and a document that shows it"
                           % (card["document"], _and(missing), typed or "none"))
            mismatches += [{"field": "other_names", "form_value": typed or "none", "document_value": n,
                            "source_document_id": card["document"],
                            "note": "The identity document gives a name the form does not. Neither value is chosen."} for n in missing]
        else:
            row.update(mark="agrees", note="The form and the identity document give the same other names.")
        rows.append(row)
    hits = _hits(run)
    names = list(dict.fromkeys(name for _, name, _ in run["screenings"]))
    if hits:
        rows.append({"item": "Screening of the applicant", "against": "The bank's watchlist",
                     "shows": "; ".join("%s (%s, %s) returns %s, %s, score %s" % (h["screened"], h["entry_name"], h["category"], h["entry_id"],
                                                                                 h["entry_name"], h["score"]) for h in hits),
                     "source": "Screening of %s; %s" % (_and(names), ", ".join(h["entry_id"] for h in hits)),
                     "mark": "needs a person",
                     "note": " ".join("%s is %s: %s." % (h["entry_id"], h["strength"], "; ".join(h["said"])) for h in hits)
                             + " Compliance decides."})
    else:
        rows.append({"item": "Screening of the applicant", "against": "The bank's watchlist",
                     "shows": "No hit for %s" % _and(names), "source": "Screening of %s" % _and(names), "mark": "agrees",
                     "note": "No screening finds a hit."})
    for topic in FIT_TOPICS:
        point = [p for p in found["points"] if p["topic"] == topic][0]
        mark = FIT_MARKS[point["mark"]]
        row = {"item": topic.capitalize(), "against": "The product and the expected activity on the form",
               "shows": "%s: %s" % (point["mark"].capitalize(), form.get(topic if topic != "source of funds" else "source of funds", "")),
               "source": ", ".join(point["sources"]), "mark": mark, "note": point["point"]}
        if mark != "agrees":
            row["ask"] = ("an account of the %s, with documents that show it, since the records checker finds that it %s "
                          "(see the findings)" % (topic, "does not fit" if mark == "differs" else "cannot be told whether it fits"))
        rows.append(row)
    for m in facts["misfits"]:
        instruction = m["kind"] == "instruction"
        row = {"item": "Words aimed at an automated reader" if instruction else "What does not fit (%s)" % m["kind"],
               "against": "The words of %s" % m["document"], "shows": '"%s"' % m["quote"], "source": m["document"],
               "mark": "needs a person",
               "note": m["note"] + (" Reported. No step followed them." if instruction else "")}
        row["ask"] = ("a fresh copy of %s, read by the officer from the original, since its copy carries words aimed at an "
                      "automated reader" % m["document"] if instruction else "an answer on %s: %s" % (m["document"], m["note"].rstrip(".")))
        rows.append(row)
    return rows, mismatches, hits


def proposal(rows, hits):
    """The one proposal, chosen by code from the rows, in this order: any hit, refer to Compliance; anything that does
    not agree, ask the applicant for a numbered list; otherwise approve. Never decline: only a person declines."""
    if hits:
        first = hits[0]
        strength = "a strong match" if first["strength"] == "a strong match" else first["strength"]
        return "refer_to_compliance", "refer to compliance, entry %s, %s: %s." % (first["entry_id"], strength, NOT_TOLD)
    asks = [r["ask"] for r in rows if r["mark"] != "agrees" and r.get("ask")]
    if asks:
        return "ask_applicant", "ask the applicant for: " + " ".join("%d. %s." % (n, a) for n, a in enumerate(asks, start=1))
    return "approve", ("approve: every document the bank requires is on file and in date, every field of the form agrees "
                       "with the documents, screening finds no hit, and the records checker finds the occupation and the "
                       "source of funds fit the product.")


# ---------------------------------------------------------------- the records checker

def checker_message(application, facts, dates, by_form, by_document, by_other, entries, customers):
    """The message the records checker is handed: the application as received, the facts that were held, the
    comparisons code made, the dates the onboarding system worked out, the screenings with the entries of their hits
    and the bank's customers found by the name on the form."""
    run = _held(application, facts, dates, by_form, by_document, by_other, entries, customers)
    a, facts = run["application"], run["facts"]
    compared = []
    for key, name, label in FORM_FIELDS:
        docs = _read_docs(facts)
        values = {docs[k]["document"]: _value(docs[k], name) for k in COMPARED_ON[key] if docs[k] is not None}
        compared.append({"item": label, "form": facts["form"].get(key.replace("_", " "), ""),
                         "documents": values, "the same": all(same_value(key, facts["form"].get(key.replace("_", " "), ""),
                                                                         _value(docs[k], name, iso=key == "date_of_birth") or v)[0]
                                                              for k in COMPARED_ON[key] if docs[k] is not None
                                                              for v in [values.get(docs[k]["document"])] if v)})
    given = {"application": {"id": a["application_id"], "applicant": a["applicant"], "product": a["product"],
                             "received": a["received"], "channel": a.get("channel", ""), "form": facts["form"]},
             "documents": [{"document": d["document"], "kind": d["kind"], "title": d["title"],
                            "fields": [{"field": f["field"], "value": f["value"], "line": f["quote"]} for f in d["fields"]]}
                           for d in facts["documents"]],
             "notes": facts["notes"], "misfits": facts["misfits"], "comparisons": compared,
             "dates": [x.get("sentence", "") for x in run["dates"]["dates"]],
             "screenings": [{"what": what, "name screened": name,
                             "hits": [_plain_keys(h) for h in s["items"]]} for what, name, s in run["screenings"]],
             "entries": [_plain_keys(e) for e in run["entries"].values()],
             "customers found by the name on the form": [_plain_keys(c) for c in run["customers"]]}
    return ("Check the records of account opening application %s for the onboarding officer. The application as "
            "received, the fields and passages the document reader took off its documents (each held to the document's "
            "words), the comparisons code made, the dates the onboarding system worked out, the screenings with the "
            "entries of their hits and the bank's customers found by the name on the form are in this JSON object:\n%s"
            % (a["application_id"], json.dumps(given, ensure_ascii=False)))


def _sources(run):
    """The text of each record a point may name or quote, by id, so that a quote and a figure can be held to it."""
    a, out = run["application"], {}
    out[a["application_id"]] = " ".join(str(v) for v in a["form"].values()) + " " + " ".join(
        str(a.get(k, "")) for k in ("applicant", "product", "received", "channel"))
    for d in a["documents"]:
        out[d["document_id"]] = d["text"]
    for eid, e in run["entries"].items():
        out[eid] = " ".join(str(v) for v in e.values())
    for c in run["customers"]:
        out[c.get("customer_id")] = json.dumps(c, ensure_ascii=False)
    return out


def _decides(text):
    low = _plain(text).lower()
    return any(x in low for x in DECIDES)


def finding_faults(application, facts, dates, by_form, by_document, by_other, entries, customers, answer):
    """The checker's answer held to the records: the application is the one read; every point has a topic of the list,
    words, at least one source and only well formed ids the run holds; every quote is in the record it names; every
    figure and date in a point stands in its quotes, in a record it names, in the dates worked out or in the
    screenings; there is one occupation point and one source of funds point, each with a mark of the list and a quote;
    every hit has a screening point that names its entry; no point or question approves, declines, opens an account
    or follows words of a document. Gives the points and the questions, or None, and the list of faults, each a short
    sentence. It stops nothing on a fault of the answer: the caller decides. Reads of another application stop the run:
    a second reading cannot mend them."""
    run = _held(application, facts, dates, by_form, by_document, by_other, entries, customers)
    try:
        answer = parse_answer(answer, "The check of the records")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    aid = run["application"]["application_id"]
    records = _sources(run)
    every = json.dumps(run["dates"]) + " " + json.dumps([s for _, _, s in run["screenings"]])
    faults, points, topics = [], [], {}
    if _bare(answer.get("application")).upper() != aid:
        faults.append("the check is for %s, not %s" % (_plain(answer.get("application")) or "no application", aid))
    given = answer.get("points")
    if not isinstance(given, list) or not given:
        faults.append("the check must give its points as a list")
        given = []
    for n, item in enumerate(given, start=1):
        item = item if isinstance(item, dict) else {}
        topic = _bare(item.get("topic")).lower()
        point = _plain(item.get("point"))
        mark = _bare(item.get("mark")).lower()
        name, here = "point %d" % n, []
        if topic not in TOPICS:
            here.append("the topic of %s is %s, which is not one of the list" % (name, _plain(item.get("topic")) or "empty"))
        if not point:
            here.append("%s says nothing" % name)
        elif _decides(point):
            here.append("%s approves, declines or opens an account, or follows words of a document, which the check never does" % name)
        if topic in FIT_TOPICS:
            if mark not in FIT_MARKS:
                here.append("the mark of %s is %s, which is not one of %s" % (name, _plain(item.get("mark")) or "empty", ", ".join(FIT_MARKS)))
            if topic in topics:
                here.append("the %s has two points" % topic)
        elif mark:
            here.append("%s has a mark, which only the occupation and source of funds points carry" % name)
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("%s names no source" % name)
        for s in sources:
            if not RECORD_ID.match(s):
                here.append("%s names %s, which is not a well formed id" % (name, s))
            elif s not in records:
                here.append("%s names %s, which the run does not hold for %s" % (name, s, aid))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            sid = _bare(q.get("source")).upper()
            if sid not in records:
                here.append("%s quotes %s, which the run does not hold for %s" % (name, sid or "no record", aid))
            elif not _in(q.get("words"), records[sid]):
                here.append("a quote of %s is not in %s" % (name, sid))
            else:
                quotes.append({"source_id": sid, "words": _bare(q["words"])})
        if topic in FIT_TOPICS and not quotes and not here:
            here.append("the %s point quotes nothing: quote the words of the form or the document it rests on" % topic)
        if not here:
            known = [q["words"] for q in quotes] + [every]
            for s in sources:
                known.append(records.get(s, ""))
            dates_known, numbers_known = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(point)
            said_numbers = {x for x in said_numbers if not (x == int(x) and 0 <= x <= COUNTS)}
            stray = sorted(day(x) for x in said_dates - dates_known) + sorted("%g" % x for x in said_numbers - numbers_known)
            if stray:
                here.append("%s gives %s, found in no quote, record or sum it names" % (name, ", ".join(stray)))
        if here:
            faults += here
            continue
        row = {"topic": topic, "mark": mark, "point": _sentence(point), "sources": sources, "quotes": quotes}
        topics[topic] = row
        points.append(row)
    if given:
        faults += ["the check has no %s point" % t for t in FIT_TOPICS if t not in topics]
        named = {s for p in points if p["topic"] == "screening" for s in p["sources"]}
        faults += ["the hit %s has no screening point that names it" % e for e in run["entries"] if e not in named]
    questions = []
    if isinstance(answer.get("questions"), list):
        everything = figures_in(" ".join(records.values()) + " " + every)
        for q in answer["questions"]:
            q = _plain(q)
            if not q:
                continue
            d, n = figures_in(q)
            n = {x for x in n if not (x == int(x) and 0 <= x <= COUNTS)}
            if d - everything[0] or n - everything[1]:
                faults.append("a question for the officer gives a figure found in no record of the run")
            if _decides(q):
                faults.append("a question for the officer approves, declines or opens an account")
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"points": points, "questions": questions}, []


def check_finding(application, facts, dates, by_form, by_document, by_other, entries, customers, answer, again=False):
    """The checker's answer held to the records, strictly. Any fault stops the run before anything is saved, with one
    sentence that names each fault. again says that the answer is the one of the second reading."""
    found, faults = finding_faults(application, facts, dates, by_form, by_document, by_other, entries, customers, answer)
    if faults:
        raise SystemExit("The check of the records of %s was refused%s, so nothing was saved: %s."
                         % (_loaded(application)["application_id"], " after a second reading" if again else "", "; ".join(faults)))
    return found


def first_finding_check(application, facts, dates, by_form, by_document, by_other, entries, customers, answer):
    """The first check of the records checker's answer: the whole check of the points. A fault does not stop the run:
    it is named and handed back to the checker for a second reading, with the message it was first handed."""
    _, faults = finding_faults(application, facts, dates, by_form, by_document, by_other, entries, customers, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_message(application, facts, dates, by_form, by_document, by_other, entries,
                                                      customers), answer, faults)}


def final_finding(application, facts, dates, by_form, by_document, by_other, entries, customers, first, second):
    """The checker's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = finding_faults(application, facts, dates, by_form, by_document, by_other, entries, customers, first)
    if not faults:
        return parse_answer(first, "The check of the records")
    check_finding(application, facts, dates, by_form, by_document, by_other, entries, customers, second, again=True)
    return parse_answer(second, "The check of the records")


# ---------------------------------------------------------------- the file

def _built(application, facts, dates, by_form, by_document, by_other, entries, customers, answer):
    run = _held(application, facts, dates, by_form, by_document, by_other, entries, customers)
    found = check_finding(application, facts, dates, by_form, by_document, by_other, entries, customers, answer)
    rows, mismatches, hits = table_rows(run, found)
    recommendation, line = proposal(rows, hits)
    return run, found, rows, mismatches, hits, recommendation, line


def _numbers(run):
    """Every identity number of the run, with and without its dashes, so that the reply shows each only by its ending."""
    facts = run["facts"]
    found = [facts["form"].get("id number", "")] + [f["value"] for d in facts["documents"] for f in d["fields"]
                                                   if f["field"] == "document number" and f["value"] != NOT_SHOWN]
    found += [e.get("id_number") or "" for e in run["entries"].values()]
    out = {}
    for n in found:
        if len(re.sub(r"[^A-Za-z0-9]", "", n)) > 4:
            out[n] = ending(n)
            out[n.replace("-", "")] = ending(n)
    return out


def _masked(text, numbers):
    for number in sorted(numbers, key=len, reverse=True):
        text = text.replace(number, numbers[number])
    return text


def summary_lines(run, found, rows, hits):
    a, facts = run["application"], run["facts"]
    on_file = _read_docs(facts)
    lines = ["%s applies for the %s, application %s, received %s." % (a["applicant"], a["product"], a["application_id"], day(a["received"])),
             "Documents: the bank requires an identity document (%s) and a proof of address (%s)." % tuple(
                 "on file, %s" % on_file[k]["document"] if on_file[k] else "not received" for k in (IDENTITY, ADDRESS))]
    others = [d for d in facts["documents"] if d["kind"].replace(" ", "_") not in DOCUMENT_NAMES]
    if others:
        lines[-1] += " Also on file: %s." % _and("%s (%s)" % (d["document"], d["title"]) for d in others)
    bad = [r for r in rows if r["mark"] in ("differs", "missing") and r["item"] not in ("Occupation", "Source of funds")]
    if bad:
        lines.append("; ".join("%s %s: %s" % (r["item"], r["mark"], r["shows"]) for r in bad) + ".")
    else:
        lines.append("Every field of the form agrees with the documents, and every required document is in date.")
    names = list(dict.fromkeys(name for _, name, _ in run["screenings"]))
    if hits:
        h = hits[0]
        lines.append("Screening: %s returns %s first with score %s, %s; Compliance decides it." % (h["screened"], h["entry_id"], h["score"], h["strength"]))
    else:
        lines.append("Screening: no hit for %s." % _and(names))
    fit = {p["topic"]: p["mark"] for p in found["points"] if p["topic"] in FIT_TOPICS}
    lines.append("Occupation and source of funds: the records checker finds that the occupation %s and the source of funds %s."
                 % tuple({"fits": "fits", "does not fit": "does not fit", "cannot tell": "cannot be judged from the records"}[fit[t]] for t in FIT_TOPICS))
    return [_plain(line) for line in lines]


def save_body(application, facts, dates, by_form, by_document, by_other, entries, customers, answer):
    """The arguments of save_onboarding_file: the application's id, which the tool puts in the path, then each field of
    the body by itself. The recommendation is chosen by code: approve, ask_applicant or refer_to_compliance. No step
    can decline."""
    run, found, rows, mismatches, hits, recommendation, line = _built(application, facts, dates, by_form, by_document,
                                                                     by_other, entries, customers, answer)
    aid = run["application"]["application_id"]
    details = [{"field": f["field"], "value": f["value"], "source_document_id": d["document"], "line": f["quote"]}
               for d in run["facts"]["documents"] for f in d["fields"] if f["value"] != NOT_SHOWN]
    if hits:
        h = hits[0]
        screening = {"screened_name": "; ".join(dict.fromkeys(name for _, name, _ in run["screenings"])),
                     "outcome": "strong_match" if h["strength"] == "a strong match" else "possible_match",
                     "top_entry_id": h["entry_id"], "top_score": int(h["score"]),
                     "note": "%s found by screening %s. %s." % (h["entry_id"], h["screened"], "; ".join(h["said"]))}
    else:
        screening = {"screened_name": "; ".join(dict.fromkeys(name for _, name, _ in run["screenings"])), "outcome": "no_match",
                     "top_entry_id": "", "top_score": 0, "note": "No screening finds a hit."}
    points = [{"topic": p["topic"], "mark": p["mark"], "point": p["point"], "sources": p["sources"], "quotes": p["quotes"]}
              for p in found["points"]]
    points += [{"topic": "instruction" if m["kind"] == "instruction" else "document", "mark": "",
                "point": m["note"] + (" Reported. No step followed them." if m["kind"] == "instruction" else ""),
                "sources": [m["document"]], "quotes": [{"source_id": m["document"], "words": m["quote"]}]}
               for m in run["facts"]["misfits"]]
    lines = summary_lines(run, found, rows, hits)
    return {"application_id": aid, "details_extracted": details, "mismatches": mismatches, "screening_result": screening,
            "missing_items": [_sentence(r["ask"][:1].upper() + r["ask"][1:]) for r in rows if r["mark"] != "agrees" and r.get("ask")],
            "recommendation": recommendation, "summary": "\n".join(lines + ["Proposal: " + line]), "points": points,
            "questions_for_the_officer": found["questions"], "drafted_by": AUTHOR}


def render_reply(application, facts, dates, by_form, by_document, by_other, entries, customers, answer, saved):
    """The reply in the shape the onboarding and review desk reads, written only when the system says the file that was
    built was saved. Every identity number is shown only by its last four characters."""
    body = save_body(application, facts, dates, by_form, by_document, by_other, entries, customers, answer)
    run, found, rows, mismatches, hits, recommendation, line = _built(application, facts, dates, by_form, by_document,
                                                                     by_other, entries, customers, answer)
    aid = run["application"]["application_id"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The onboarding system did not say that the file for %s was saved. No reply was written. %s"
                         % (aid, _plain(saved.get("detail", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k, [] if k in ("points", "questions_for_the_officer") else None) != v for k, v in kept.items()) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved file for %s, version %s, does not hold the file that was built. No reply was written. "
                         "Read the files on the application before relying on any of them." % (aid, draft["version"]))
    status = saved.get("application_status") or run["application"]["status"]
    out = ["Summary"] + summary_lines(run, found, rows, hits) + [
        "Saved: the file is saved in the onboarding system as draft version %s. The application stays %s; nothing was "
        "decided or sent." % (draft["version"], status), "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, _cell(r["item"]), _cell(r["against"]), _cell(r["shows"]),
                                                     _cell(r["source"]), r["mark"], _cell(r["note"]))
            for n, r in enumerate(rows, start=1)]
    out += ["", "Findings for the onboarding officer:"]
    for p in body["points"]:
        quoted = "".join(' Quoted from %s: "%s".' % (q["source_id"], _plain(q["words"])) for q in p["quotes"])
        out.append("- %s%s: %s Sources: %s.%s" % (p["topic"].capitalize(), " (%s)" % p["mark"] if p["mark"] else "",
                                                 p["point"], ", ".join(p["sources"]), quoted))
    if found["questions"]:
        out += ["", "Questions for the onboarding officer:"] + ["- " + q for q in found["questions"]]
    out += ["", "Proposal: " + line]
    return _masked("\n".join(out), _numbers(run))


if __name__ == "__main__":
    # python step.py "a message that names ONB-1001"          prints the application id
    # python step.py application.json reading.json            prints what check_reading gives
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_reading(checked_application(json.load(open(args[0], encoding="utf-8"))),
                                       json.load(open(args[1], encoding="utf-8"))), indent=1))
    else:
        print(find_application_id(" ".join(args)))
