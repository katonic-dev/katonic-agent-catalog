"""Business Onboarding, the code steps of the workflow. Plain Python, standard library only.

Three model agents do the reading. The registry reader reads the company's documents as they read: the registry
extract, the articles and the ownership declaration, with their scan notes. It gives each fact it read with the line
it was read from: the company's name, number and registered office, the date the extract was issued, every director,
every shareholder with the share, every former name, and what does not fit. The ownership chain drafter is handed
those checked facts, reads the further documents it chooses (a holding company's own registry extract), and drafts
the chain: each link with the document and the words it rests on, every company whose owners no document shows, and
the beneficial owners. The onboarding system multiplies and adds the shares along the chains. The screening
specialist is handed the facts and the chain, chooses whom to screen, screens them, reads the entry of each hit and
weighs it, each point tied to its record. Code holds the three answers to what was read, screens every name the bank
requires, compares the form with the documents, chooses the proposal and saves the draft.

find_application_id(message)                       the one application id in the message
checked_application(application, asked_for)        holds the read of the application to the one asked for, or stops
parse_answer(answer, what)                         a model agent's answer as a dict
reading_faults(application, answer)                the reader's facts held to the documents' words, and the faults
first_reading_check(application, answer)           the first check of the reader's answer, and the message of its
                                                   second reading
final_reading(application, first, second)          the checked facts, the date to work out and the drafter's message
links_to_work_out(application, facts, answer)      the well formed links of a drafter's answer, for the sums
chain_faults(application, facts, shares, answer)   the drafter's chain held to the documents and the sums, and the faults
first_chain_check(application, facts, shares, answer)
                                                   the first check of the drafter's answer, and the message of its
                                                   second reading
chain_to_work_out(application, facts, check, first, second)
                                                   the links of the answer the run keeps, for the sums
final_chain(application, facts, check, first, second, shares)
                                                   the checked chain, the names the bank requires screened and the
                                                   specialist's message
names_to_screen(application, facts, chain, answer) every name the bank requires and every name the specialist chose
screening_faults(application, facts, chain, screened, answer)
                                                   the specialist's answer held to the screenings and the records
first_screening_check(...)                         the first check of the specialist's answer, and the message of its
                                                   second reading
final_screening(..., first, second)                the specialist's answer: the first where it passed, else the second
save_body(application, facts, dates, chain, screened, answer)
                                                   the arguments of save_onboarding_file
render_reply(..., answer, saved)                   the reply, in the shape the onboarding and review desk reads

application is what read_onboarding_application returns with the words of every document, facts what final_reading
gives, dates what work_out_onboarding_dates returns, shares what work_out_ownership_shares returns, chain what
final_chain gives, screened what screen_names returns and saved what save_onboarding_file returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

APPLICATION_ID = r"\bONB-\d{4}\b"
RECORD_ID = re.compile(r"^(?:ONB-\d{4}|OND-\d{4}-\d{2}|WL-\d{4})$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Business Onboarding (model-led)"
NOTHING = "Nothing was saved."
EXTRACT = "company_registry_extract"
ARTICLES = "constitutional_documents"
DECLARATION = "ownership_declaration"
DOCUMENT_NAMES = {EXTRACT: "Company registry extract", ARTICLES: "Articles of association", DECLARATION: "Ownership declaration"}
REQUIRED = {EXTRACT: ("company name", "registration number", "registered address", "date of issue"),
            ARTICLES: ("company name",), DECLARATION: ("company name",)}
OPTIONAL = {EXTRACT: ("director", "shareholder", "former name"), ARTICLES: ("registration number", "director"),
            DECLARATION: ("shareholder", "former name")}
OTHER_FIELDS = ("company name",)
REPEATED = ("director", "shareholder", "former name")
NOT_SHOWN = "not shown"
KINDS = ("person", "company")
MISFIT_KINDS = ("name", "date", "address", "number", "share", "director", "scan", "instruction", "other")
CHAIN_TOPICS = ("chain", "gap", "instruction", "other")
SCREEN_TOPICS = ("hit", "instruction", "other")
ROLES = ("company", "director", "owner", "former name", "other")
ACCENTS = {"a": "àáâãäåā", "c": "çćč", "e": "èéêëēė", "i": "ìíîïī", "n": "ñń", "o": "òóôõöøō", "u": "ùúûüū", "y": "ýÿ",
           "s": "šś", "z": "žźż"}
SHORT_WORDS = {"rd": "road", "st": "street"}
CLOSE_SCORE = 90
DECIDES = ("recommend approv", "recommend declin", "should be approved", "should be declined", "i approve", "i decline",
           "is approved", "is declined", "be approved", "be declined", "open the account", "account is open",
           "account can be opened", "be opened", "has been opened", "is cleared", "clear the hit", "is not the same person",
           "is the same person", "is a true match", "is a false positive")
COUNTS = 12  # a whole number up to this is a count (two chains, three names), not a figure to hold to a record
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
          "name, and keep every other part as it was. Where a quote or a name was refused, read the documents or the "
          "records again with your tools and copy the words exactly as they stand. Give the object and nothing else.")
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


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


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


def _pct(value):
    """A percent as the system gives it, without a trailing .0: 33.0 as 33, 12.5 as 12.5."""
    return "%g" % float(value)


def read_date(text):
    """12 November 2026, 12 Nov 2026 or 2026-11-12 as 2026-11-12; None when it is not a date."""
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


def _stray(text, known):
    """The dates and the figures of a sentence that stand in none of the known texts. A whole number up to twelve is
    taken as a count and is not held."""
    dates_known, numbers_known = figures_in(" ".join(known))
    said_dates, said_numbers = figures_in(text)
    said_numbers = {x for x in said_numbers if not (x == int(x) and 0 <= x <= COUNTS)}
    return sorted(day(x) for x in said_dates - dates_known) + sorted("%g" % x for x in said_numbers - numbers_known)


def _folded(text):
    """Letters without accents, in lower case."""
    out = str(text or "").lower()
    for plain, marked in ACCENTS.items():
        for letter in marked:
            out = out.replace(letter, plain)
    return out


def _key(name):
    """A name as the checks compare it: capital letters, accents and runs of spaces do not count."""
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", _folded(name)).split())


def _address_words(address):
    return sorted(SHORT_WORDS.get(w, w) for w in re.sub(r"[^a-z0-9 ]", " ", _folded(address)).split())


def _named(name, text):
    """True when the name stands in the text letter for letter as whole words: Ulverston is not in Ulverstone."""
    return bool(name) and re.search(r"(?<!\w)%s(?!\w)" % re.escape(_plain(name)), _plain(text)) is not None


def _decides(text):
    low = _plain(text).lower()
    return any(x in low for x in DECIDES)


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, the desk's message or the published form as JSON. A document id (OND-1004-01) is
    not an application id. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one account opening application by its id, for example ONB-1004. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        raise SystemExit("%s %s" % (_plain(read["detail"]), NOTHING))


def checked_application(application, asked_for=""):
    """The read of the application as it was received, held to the application asked for, to the parts the file is
    written from and to an application from a business with at least one of the documents the bank requires."""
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
    if application["kind"] != "business":
        raise SystemExit("%s is an application from an %s. This workflow prepares the file of an application from a business. %s"
                         % (aid, application["kind"], NOTHING))
    if any(not d.get("text") for d in application["documents"]):
        raise SystemExit("The read of %s does not give the words of every document: read it with the words. %s" % (aid, NOTHING))
    if not [d for d in application["documents"] if d.get("kind") in DOCUMENT_NAMES]:
        raise SystemExit("%s holds none of the documents the bank requires of a business, so there is no document to check. "
                         "Ask the applicant for them. %s" % (aid, NOTHING))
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


def _percent(value):
    """A share given as 30, "30", "30 percent" or "30%" as a number; None when it is not one between 0 and 100."""
    found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:percent|%)?", _plain(value))
    number = float(found.group(1)) if found else None
    return number if number is not None and 0 < number <= 100 else None


def _plain_keys(value):
    if isinstance(value, dict):
        return {str(k).replace("_", " "): _plain_keys(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain_keys(v) for v in value]
    return value


# ---------------------------------------------------------------- the registry reader

def reader_task(application):
    """The message the registry reader was handed, word for word, as its agent step gives it."""
    return "Read the company documents of business application %s." % _loaded(application)["application_id"]


def reading_faults(application, answer):
    """The reader's answer held to the documents' words: the application is the one read; every document the bank
    requires is answered once; every field is one its document's kind gives; every quote is in its document; every
    value, every share, every kind of holder and every name a former name belongs to stands in its quote; the date of
    issue is a date; every field the bank compares is given, or given as not shown; every thing that does not fit
    quotes its document. Gives the checked facts or None, and the list of faults, each a short sentence. It stops
    nothing: the caller decides."""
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
        allowed = REQUIRED.get(kind, OTHER_FIELDS) + OPTIONAL.get(kind, ())
        fields, named = [], set()
        for f in item.get("fields") if isinstance(item.get("fields"), list) else []:
            f = f if isinstance(f, dict) else {}
            name, value, quote = _bare(f.get("field")).lower(), _plain(f.get("value")), f.get("quote") or ""
            if name not in allowed:
                faults.append("%s is not a field of a %s (%s)" % (name or "a field with no name", str(kind).replace("_", " "), did))
                continue
            if name in named and name not in REPEATED:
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
            row = {"field": name, "value": value, "quote": _bare(quote), "date": ""}
            if name == "date of issue":
                row["date"] = read_date(value) or ""
                if not row["date"]:
                    faults.append("the date of issue of %s, %s, is not a date as the document writes it" % (did, value))
                    continue
            if name == "shareholder":
                holder, share = _bare(f.get("kind")).lower(), _percent(f.get("percent"))
                if holder not in KINDS or holder not in _plain(quote).lower():
                    faults.append("the kind of the shareholder %s on %s is %s, which is not person or company as its quote "
                                  "gives it" % (value, did, holder or "empty"))
                    continue
                if share is None or share not in numbers_in(quote):
                    faults.append("the share of %s on %s, %s, is not a percent its quote gives" % (value, did,
                                                                                                  _plain(f.get("percent")) or "empty"))
                    continue
                row.update(kind=holder, percent=share)
            if name == "former name":
                of = _plain(f.get("of"))
                if not of or of not in _plain(quote):
                    faults.append("the former name %s on %s names no person its quote gives (of: %s)" % (value, did, of or "empty"))
                    continue
                row["of"] = of
            fields.append(row)
        lacking = [n for n in REQUIRED.get(kind, ()) if n not in named]
        if lacking:
            faults.append("%s gives no %s (give a field the document does not show as not shown)" % (did, "; ".join(lacking)))
        docs.append({"document": did, "kind": str(kind).replace("_", " "), "title": doc.get("title", ""), "fields": fields})
    faults += ["%s is not answered" % did for did in held if held[did].get("kind") in REQUIRED and did not in seen]
    misfits = []
    for m in answer.get("misfits") if isinstance(answer.get("misfits"), list) else []:
        m = m if isinstance(m, dict) else {}
        did, kind = _bare(m.get("document")).upper(), _bare(m.get("kind")).lower()
        if did not in held:
            faults.append("a thing that does not fit names %s, which is not a document of %s" % (did or "no document", aid))
        elif not _in(m.get("quote"), held[did]["text"]):
            faults.append("the quote of a thing that does not fit on %s is not in the document" % did)
        elif not _plain(m.get("note")):
            faults.append("a thing that does not fit on %s says nothing" % did)
        elif kind not in MISFIT_KINDS:
            faults.append("the kind of a thing that does not fit on %s is %s, which is not one of %s"
                          % (did, kind or "empty", ", ".join(MISFIT_KINDS)))
        else:
            misfits.append({"document": did, "kind": kind, "quote": _bare(m["quote"]), "note": _sentence(m["note"])})
    if faults:
        return None, list(dict.fromkeys(faults))
    order = {d["document_id"]: n for n, d in enumerate(application["documents"])}
    docs.sort(key=lambda d: order[d["document"]])
    return {"application_id": aid, "documents": docs, "misfits": misfits}, []


def check_reading(application, answer, again=False):
    """The reader's answer held to the documents' words, strictly. Any fault stops the run before anything is saved,
    with one sentence that names each fault. again says that the answer is the one of the second reading."""
    application = _loaded(application)
    facts, faults = reading_faults(application, answer)
    if faults:
        raise SystemExit("The reading of the documents of %s was refused%s, so nothing was saved: %s."
                         % (application["application_id"], " after a second reading" if again else "", "; ".join(faults)))
    return facts


def first_reading_check(application, answer):
    """The first check of the registry reader's answer: the whole check of the reading. A fault does not stop the run:
    it is named and handed back to the reader for a second reading. Gives whether it passed, the faults and that
    message."""
    _, faults = reading_faults(application, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(application), answer, faults)}


def _of_kind(facts, kind):
    """The reader's document of one kind the bank requires: the first received, None where none was."""
    for d in facts["documents"]:
        if d["kind"].replace(" ", "_") == kind:
            return d
    return None


def _values(doc, name):
    """Every field of one name the reader gave for a document, leaving out a field given as not shown."""
    return [f for f in (doc or {}).get("fields") or [] if f["field"] == name and f["value"] != NOT_SHOWN]


def _one(doc, name):
    found = _values(doc, name)
    return found[0] if found else None


def drafter_message(application, facts):
    """The message the ownership chain drafter is handed: the application as received, the facts the reader took off
    the company's documents, and the list of every document of the application."""
    a = _loaded(application)
    answered = {d["document"] for d in facts["documents"]}
    given = {"application": {"id": a["application_id"], "applicant": a["applicant"], "product": a["product"],
                             "received": a["received"], "form": facts["form"]},
             "facts of the documents": [{"document": d["document"], "kind": d["kind"], "title": d["title"],
                                         "fields": [_plain_keys({k: v for k, v in f.items() if k != "date" and v != ""})
                                                    for f in d["fields"]]} for d in facts["documents"]],
             "other documents": [{"document": d["document_id"], "kind": str(d["kind"]).replace("_", " "), "title": d["title"]}
                                 for d in a["documents"] if d["document_id"] not in answered],
             "misfits": facts["misfits"]}
    return ("Draw the ownership chain of business application %s for the onboarding officer, down to the people behind "
            "it. The application as received, the facts the registry reader took off the company's documents (each "
            "held to the document's words) and the documents of the application are in this JSON object:\n%s"
            % (a["application_id"], json.dumps(given, ensure_ascii=False)))


def final_reading(application, first, second):
    """The checked facts the rest of the graph uses: those of the first answer where it has no fault, and the second
    reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops the run.
    Adds the form, the date of the registry extract for the onboarding system to work out and the drafter's message."""
    application = _loaded(application)
    facts, faults = reading_faults(application, first)
    if faults:
        facts = check_reading(application, second, again=True)
    extract = _of_kind(facts, EXTRACT)
    issued = _one(extract, "date of issue")
    facts["form"] = _plain_keys(application["form"])
    facts["dates"] = [{"document_id": extract["document"], "what": "date of issue", "date": issued["date"]}] if issued else []
    facts["message"] = drafter_message(application, facts)
    return facts


def _checked_facts(facts, application):
    facts = _loaded(facts)
    if not isinstance(facts, dict) or facts.get("application_id") != application["application_id"] or "message" not in facts:
        raise SystemExit("The facts of the documents of %s were not handed on. %s" % (application["application_id"], NOTHING))
    return facts


# ---------------------------------------------------------------- the ownership chain drafter

def _top(application):
    """The applicant company: the name the form gives."""
    return application["form"].get("company_name") or application["applicant"]


def _links_of(application, answer):
    """The links of an answer that are well formed: a holder, a kind of the list, a company held, a share between 0 and
    100 and a document of the application. The check names every other."""
    held = {d["document_id"] for d in application["documents"]}
    out = []
    for x in answer.get("links") if isinstance(answer.get("links"), list) else []:
        x = x if isinstance(x, dict) else {}
        owner, kind, holds = _plain(x.get("owner")), _bare(x.get("kind")).lower(), _plain(x.get("holds"))
        share, did = _percent(x.get("percent")), _bare(x.get("document")).upper()
        if owner and kind in KINDS and holds and share is not None and did in held:
            out.append({"owner": owner, "kind": kind, "holds": holds, "percent": share, "document_id": did})
    return out


def links_to_work_out(application, facts, answer):
    """The well formed links of a drafter's answer, for the onboarding system to work out the shares along the chains.
    An answer that is not one JSON object gives no link, and its check names that fault."""
    application = checked_application(application)
    _checked_facts(facts, application)
    try:
        answer = parse_answer(answer, "The ownership chain")
    except SystemExit:
        return {"links": []}
    return {"links": _links_of(application, answer)}


def _shares(shares, application):
    shares = _loaded(shares)
    _stop(shares, "owners")
    if not isinstance(shares, dict) or shares.get("application_id") != application["application_id"] \
            or not isinstance(shares.get("owners"), list):
        raise SystemExit("The shares worked out are not those of %s. %s" % (application["application_id"], NOTHING))
    return shares


def _records(application):
    """The text of each record of the application a point may name or quote: the form and every document."""
    a, out = application, {}
    out[a["application_id"]] = " ".join(str(v) for v in a["form"].values()) + " " + " ".join(
        str(a.get(k, "")) for k in ("applicant", "product", "received", "channel"))
    for d in a["documents"]:
        out[d["document_id"]] = d["text"]
    return out


def _points(items, topics, records, known, aid, what):
    """Points held to the records: a topic of the list, words, at least one source and only well formed ids the run
    holds, every quote in the record it names, no figure that stands in no quote, record or sum, and nothing that
    decides. Gives the points and the faults."""
    points, faults = [], []
    for n, item in enumerate(items if isinstance(items, list) else [], start=1):
        item = item if isinstance(item, dict) else {}
        topic, point, name, here = _bare(item.get("topic")).lower(), _plain(item.get("point")), "%s %d" % (what, n), []
        if topic not in topics:
            here.append("the topic of %s is %s, which is not one of %s" % (name, _plain(item.get("topic")) or "empty", ", ".join(topics)))
        if not point:
            here.append("%s says nothing" % name)
        elif _decides(point):
            here.append("%s approves, declines, opens an account or settles a hit, which the file never does" % name)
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
        if not here:
            stray = _stray(point, [q["words"] for q in quotes] + [records.get(s, "") for s in sources] + known)
            if stray:
                here.append("%s gives %s, found in no quote, record or sum it names" % (name, ", ".join(stray)))
        if here:
            faults += here
            continue
        points.append({"topic": topic, "point": _sentence(point), "sources": sources, "quotes": quotes})
    return points, faults


def _registered(facts):
    """The shareholders of the applicant company as the registry extract gives them, or as the declaration gives them
    where no extract was read."""
    doc = _of_kind(facts, EXTRACT) or _of_kind(facts, DECLARATION)
    return doc, _values(doc, "shareholder")


def chain_faults(application, facts, shares, answer):
    """The drafter's chain held to the documents and to the onboarding system's sums: the application is the one read;
    every link names a holder, a kind of the list, a company held (the applicant or a company that is itself an owner),
    a share and a document of the application, and its quote is in that document and gives the holder, the kind and
    the share; every shareholder of the registry extract has its link; every company owner has links of its own or a
    gap, and not both; the beneficial owners are the people whose share in all reaches the bank's threshold in the
    system's sums; every point and every gap rests on records and gives no figure that stands nowhere. Gives the chain
    or None, and the list of faults, each a short sentence. It stops nothing on a fault of the answer: the caller
    decides. Sums of another application stop the run."""
    application = checked_application(application)
    facts = _checked_facts(facts, application)
    shares = _shares(shares, application)
    try:
        answer = parse_answer(answer, "The ownership chain")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    aid, top = application["application_id"], _top(application)
    held = {d["document_id"]: d for d in application["documents"]}
    records = _records(application)
    faults = []
    if _bare(answer.get("application")).upper() != aid:
        faults.append("the chain is for %s, not %s" % (_plain(answer.get("application")) or "no application", aid))
    given = answer.get("links")
    if not isinstance(given, list) or not given:
        faults.append("the chain must give its links as a list")
        given = []
    links, pairs = [], set()
    for n, x in enumerate(given, start=1):
        x = x if isinstance(x, dict) else {}
        owner, kind, holds = _plain(x.get("owner")), _bare(x.get("kind")).lower(), _plain(x.get("holds"))
        share, did, quote = _percent(x.get("percent")), _bare(x.get("document")).upper(), x.get("quote") or ""
        name = "link %d (%s)" % (n, owner or "no holder")
        if not owner or not holds:
            faults.append("%s names no holder or no company held" % name)
        elif kind not in KINDS:
            faults.append("the kind of %s is %s, which is not person or company" % (name, kind or "empty"))
        elif share is None:
            faults.append("the share of %s, %s, is not a percent between 0 and 100" % (name, _plain(x.get("percent")) or "empty"))
        elif did not in held:
            faults.append("%s names %s, which is not a document of %s" % (name, did or "no document", aid))
        elif not _in(quote, held[did]["text"]):
            faults.append("the quote of %s is not in %s" % (name, did))
        elif not _named(owner, quote) or kind not in _plain(quote).lower() or share not in numbers_in(quote):
            faults.append("the quote of %s does not give the holder, the kind and the share as the link gives them" % name)
        elif not _in(holds, held[did]["text"]):
            faults.append("%s says it holds shares of %s, which %s does not name" % (name, holds, did))
        elif (_key(owner), _key(holds)) in pairs:
            faults.append("%s holds shares of %s twice in the chain" % (owner, holds))
        else:
            pairs.add((_key(owner), _key(holds)))
            links.append({"owner": owner, "kind": kind, "holds": holds, "percent": share, "document": did,
                          "quote": _bare(quote)})
    companies = {_key(x["owner"]): x["owner"] for x in links if x["kind"] == "company"}
    for x in links:
        if _key(x["holds"]) != _key(top) and _key(x["holds"]) not in companies:
            faults.append("%s holds shares of %s, which is neither %s nor a company owner of the chain" % (x["owner"], x["holds"], top))
    doc, registered = _registered(facts)
    for r in registered:
        if not [x for x in links if _key(x["holds"]) == _key(top) and _key(x["owner"]) == _key(r["value"]) and x["percent"] == r["percent"]]:
            faults.append("%s gives %s %s percent of %s, and no link gives it" % (doc["document"], r["value"], _pct(r["percent"]), top))
    gaps = []
    for n, g in enumerate(answer.get("gaps") if isinstance(answer.get("gaps"), list) else [], start=1):
        g = g if isinstance(g, dict) else {}
        company = _plain(g.get("company"))
        if _key(company) not in companies:
            faults.append("gap %d names %s, which is not a company owner of the chain" % (n, company or "no company"))
            continue
        if [x for x in links if _key(x["holds"]) == _key(company)]:
            faults.append("gap %d says no document shows who owns %s, and the chain gives links of its owners" % (n, company))
            continue
        made, more = _points([dict(g, topic="gap")], CHAIN_TOPICS, records, [json.dumps(shares)], aid, "gap")
        if more:
            faults += [f.replace("gap 1", "gap %d" % n) for f in more]
            continue
        gaps.append(dict(made[0], company=companies[_key(company)]))
    for key, company in companies.items():
        if not [x for x in links if _key(x["holds"]) == key] and key not in {_key(g["company"]) for g in gaps}:
            faults.append("%s is a company owner whose owners no link gives and no gap names" % company)
    named = answer.get("owners") if isinstance(answer.get("owners"), list) else None
    if named is None:
        faults.append("the chain must name its beneficial owners as a list, empty when there is none")
        named = []
    owners = {_key(o): _plain(o) for o in named if _plain(o)}
    system = {_key(o["owner"]): o for o in shares["owners"] if o.get("kind") == "person"}
    for key, name in owners.items():
        if key not in system:
            faults.append("%s is named a beneficial owner, and the system's sums give no person of that name" % name)
        elif not system[key]["at_or_above_threshold"]:
            faults.append("%s is named a beneficial owner, and the system's sums give %s %s percent in all, below the "
                          "threshold of %s percent" % (name, name, _pct(system[key]["share_percent"]), _pct(shares["threshold_percent"])))
    for key, o in system.items():
        if o["at_or_above_threshold"] and key not in owners:
            faults.append("the system's sums give %s %s percent in all, at or above the threshold of %s percent, and the "
                          "chain does not name %s a beneficial owner" % (o["owner"], _pct(o["share_percent"]),
                                                                       _pct(shares["threshold_percent"]), o["owner"]))
    points, more = _points(answer.get("points") or [], CHAIN_TOPICS, records, [json.dumps(shares)], aid, "point")
    faults += more
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"links": links, "gaps": gaps, "owners": [system[k]["owner"] for k in owners], "points": points}, []


def first_chain_check(application, facts, shares, answer):
    """The first check of the ownership chain drafter's answer: the whole check of the chain, with the sums of its own
    links. A fault does not stop the run: it is named and handed back to the drafter for a second reading, with the
    message it was first handed."""
    _, faults = chain_faults(application, facts, shares, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(_loaded(facts)["message"], answer, faults)}


def _passed(check):
    check = _loaded(check)
    if not isinstance(check, dict) or not isinstance(check.get("passed"), bool):
        raise SystemExit("The first check of the chain was not handed on. %s" % NOTHING)
    return check["passed"]


def chain_to_work_out(application, facts, check, first, second):
    """The links of the answer the run keeps, for the onboarding system to work out the shares: the first answer's
    where it passed, else the second's."""
    return links_to_work_out(application, facts, first if _passed(check) else second)


def specialist_message(application, facts, chain):
    """The message the screening specialist is handed: the application, the facts the reader took off the documents,
    the chain with the system's sums and the documents of the application. No screening: the specialist chooses whom
    to screen."""
    a = _loaded(application)
    shares = chain["shares"]
    given = {"application": {"id": a["application_id"], "applicant": a["applicant"], "product": a["product"],
                             "received": a["received"], "form": facts["form"]},
             "facts of the documents": [{"document": d["document"], "kind": d["kind"], "title": d["title"],
                                         "fields": [_plain_keys({k: v for k, v in f.items() if k != "date" and v != ""})
                                                    for f in d["fields"]]} for d in facts["documents"]],
             "ownership chain": [{"holder": x["owner"], "kind": x["kind"], "holds shares of": x["holds"],
                                  "percent": x["percent"], "document": x["document"]} for x in chain["links"]],
             "shares worked out by the onboarding system": [o["sentence"] for o in shares["owners"]]
                                                           + [u["sentence"] for u in shares.get("untraced") or []],
             "beneficial owners": chain["owners"],
             "documents": [{"document": d["document_id"], "kind": str(d["kind"]).replace("_", " "), "title": d["title"]}
                           for d in a["documents"]],
             "misfits": facts["misfits"]}
    return ("Screen the names of business application %s for the onboarding officer and weigh every hit. The "
            "application as received, the facts the registry reader took off the company's documents (each held to the "
            "document's words), the ownership chain with the shares the onboarding system worked out, and the documents "
            "of the application are in this JSON object:\n%s" % (a["application_id"], json.dumps(given, ensure_ascii=False)))


def required_names(application, facts, chain):
    """Every name the bank requires screened: the company, every director the form or a document names, every owner
    whose share in all reaches the threshold in the system's sums, and every former name a document gives."""
    out = [{"name": _top(application), "role": "company"}]
    names = [n for n in application["form"].get("directors") or []]
    for kind in (EXTRACT, ARTICLES):
        names += [f["value"] for f in _values(_of_kind(facts, kind), "director")]
    out += [{"name": _plain(n), "role": "director"} for n in names]
    out += [{"name": o["owner"], "role": "owner"} for o in chain["shares"]["owners"] if o["at_or_above_threshold"]]
    out += [{"name": f["value"], "role": "former name"} for d in facts["documents"] for f in _values(d, "former name")]
    seen, kept = set(), []
    for x in out:
        if _key(x["name"]) not in seen:
            seen.add(_key(x["name"]))
            kept.append(x)
    return kept


def final_chain(application, facts, check, first, second, shares):
    """The drafter's chain the rest of the graph uses: the first answer where its first check passed, else the second,
    each held to the same check with the sums of its own links. A fault stops the run. Adds the system's sums, the
    names the bank requires screened and the specialist's message."""
    application = checked_application(application)
    facts = _checked_facts(facts, application)
    again = not _passed(check)
    chain, faults = chain_faults(application, facts, shares, second if again else first)
    if faults:
        raise SystemExit("The ownership chain of %s was refused%s, so nothing was saved: %s."
                         % (application["application_id"], " after a second reading" if again else "", "; ".join(faults)))
    chain.update(application_id=application["application_id"], shares=_shares(shares, application))
    chain["required"] = required_names(application, facts, chain)
    chain["message"] = specialist_message(application, facts, chain)
    return chain


def _checked_chain(chain, application):
    chain = _loaded(chain)
    if not isinstance(chain, dict) or chain.get("application_id") != application["application_id"] or "required" not in chain:
        raise SystemExit("The ownership chain of %s was not handed on. %s" % (application["application_id"], NOTHING))
    return chain


# ---------------------------------------------------------------- the screening specialist

def _chosen(answer, records):
    """The names the specialist says it screened, each with its role and the records it was read from."""
    out, faults = [], []
    for n, x in enumerate(answer.get("screened") if isinstance(answer.get("screened"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        name, role = _plain(x.get("name")), _bare(x.get("role")).lower()
        sources = [_bare(s).upper() for s in x.get("sources") or [] if _bare(s)] if isinstance(x.get("sources"), list) else []
        if not name:
            faults.append("screened name %d gives no name" % n)
        elif role not in ROLES:
            faults.append("the role of %s is %s, which is not one of %s" % (name, role or "empty", ", ".join(ROLES)))
        elif not sources or [s for s in sources if s not in records]:
            faults.append("%s names no record, or a record the run does not hold" % name)
        elif not [s for s in sources if _named(name, records[s])]:
            faults.append("the name %s is not in %s, letter for letter" % (name, _and(sources)))
        else:
            out.append({"name": name, "role": role, "sources": sources})
    return out, faults


def names_to_screen(application, facts, chain, answer):
    """Every name the bank requires screened, then every other name the specialist's answer says it screened and a
    record of the run holds letter for letter, each once, for one screening of them all."""
    application = checked_application(application)
    _checked_facts(facts, application)
    chain = _checked_chain(chain, application)
    names = [x["name"] for x in chain["required"]]
    try:
        chosen, _ = _chosen(parse_answer(answer, "The screening"), _records(application))
    except SystemExit:
        chosen = []
    names += [x["name"] for x in chosen]
    out, seen = [], set()
    for n in names:
        if _key(n) not in seen:
            seen.add(_key(n))
            out.append(n)
    return {"names": out}


def _screenings(screened, chain, application):
    """The run's screening of every name, held to the names the bank requires, as {key: (name, hits)}."""
    screened = _loaded(screened)
    _stop(screened, "items")
    if not isinstance(screened, dict) or not isinstance(screened.get("items"), list):
        raise SystemExit("The screening of the names of %s did not come back as a list. %s" % (application["application_id"], NOTHING))
    out = {_key(x.get("name")): (x.get("name"), x.get("hits") or []) for x in screened["items"]}
    missing = [x["name"] for x in chain["required"] if _key(x["name"]) not in out]
    if missing:
        raise SystemExit("The screening of %s is not a screening of the names planned: %s %s not screened. %s"
                         % (application["application_id"], _and(missing), "was" if len(missing) == 1 else "were", NOTHING))
    return out


def _hits(screenings):
    """Each entry hit once, best first, with the names that found it and its best score."""
    found = {}
    for name, hits in screenings.values():
        for h in hits:
            e = found.setdefault(h["entry_id"], {"entry_id": h["entry_id"], "entry_name": h.get("name", ""),
                                                 "category": h.get("category", ""), "score": 0, "names": [],
                                                 "entry": h.get("entry") or {}})
            e["names"].append(name)
            if h.get("score", 0) > e["score"]:
                e["score"], e["screened"] = h["score"], name
    return sorted(found.values(), key=lambda e: (-e["score"], e["entry_id"]))


def screening_faults(application, facts, chain, screened, answer):
    """The specialist's answer held to the screenings and the records: the application is the one read; every name it
    screened stands letter for letter in a record it names, and its role is on the list; every name the bank requires
    is among them; every point has a topic of the list, words, at least one source and only well formed ids the run
    holds; every quote is in the record it names; no figure stands in no quote, record, sum or screening; every entry
    the run's screening hit has a hit point that names it; nothing approves, declines or settles a hit. Gives the
    answer's parts or None, and the list of faults. It stops nothing on a fault of the answer: the caller decides."""
    application = checked_application(application)
    facts = _checked_facts(facts, application)
    chain = _checked_chain(chain, application)
    screenings = _screenings(screened, chain, application)
    try:
        answer = parse_answer(answer, "The screening")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    aid = application["application_id"]
    hits = _hits(screenings)
    records = _records(application)
    records.update({h["entry_id"]: " ".join(str(v) for v in h["entry"].values()) for h in hits})
    known = [json.dumps(chain["shares"]), json.dumps([[name, [[h["entry_id"], h.get("score")] for h in found]]
                                                      for name, found in screenings.values()])]
    faults = []
    if _bare(answer.get("application")).upper() != aid:
        faults.append("the screening is for %s, not %s" % (_plain(answer.get("application")) or "no application", aid))
    chosen, more = _chosen(answer, _records(application))
    faults += more
    if not isinstance(answer.get("screened"), list) or not answer["screened"]:
        faults.append("the answer must give the names it screened as a list")
    keys = {_key(x["name"]) for x in chosen}
    faults += ["%s, %s, is not among the names screened" % (x["name"], "the company" if x["role"] == "company" else
                                                          "a %s" % x["role"]) for x in chain["required"] if _key(x["name"]) not in keys]
    points, more = _points(answer.get("points") or [], SCREEN_TOPICS, records, known, aid, "point")
    faults += more
    for p in points:
        if p["topic"] == "hit" and not [s for s in p["sources"] if s.startswith("WL-")]:
            faults.append("a hit point names no list entry")
    named = {s for p in points if p["topic"] == "hit" for s in p["sources"]}
    faults += ["the hit %s (found by screening %s, score %s) has no hit point that names it" % (h["entry_id"], _and(h["names"]), h["score"])
               for h in hits if h["entry_id"] not in named]
    questions = []
    every = list(records.values()) + known
    for q in answer.get("questions") if isinstance(answer.get("questions"), list) else []:
        q = _plain(q)
        if not q:
            continue
        if _stray(q, every):
            faults.append("a question for the officer gives a figure found in no record of the run")
        if _decides(q):
            faults.append("a question for the officer approves, declines or settles a hit")
        questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"screened": chosen, "points": points, "questions": questions}, []


def first_screening_check(application, facts, chain, screened, answer):
    """The first check of the screening specialist's answer: the whole check. A fault does not stop the run: it is
    named and handed back to the specialist for a second reading, with the message it was first handed."""
    _, faults = screening_faults(application, facts, chain, screened, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(_loaded(chain)["message"], answer, faults)}


def final_screening(application, facts, chain, screened, first, second):
    """The specialist's answer the rest of the graph uses: the first where it has no fault, and the second reply is
    then ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = screening_faults(application, facts, chain, screened, first)
    if not faults:
        return parse_answer(first, "The screening")
    _, faults = screening_faults(application, facts, chain, screened, second)
    if faults:
        raise SystemExit("The screening of the names of %s was refused after a second reading, so nothing was saved: %s."
                         % (_loaded(application)["application_id"], "; ".join(faults)))
    return parse_answer(second, "The screening")


# ---------------------------------------------------------------- the rows code writes

def _same(field, form_value, document_value):
    """Whether the form and a document give the same: capital letters, accents and runs of spaces do not count, nor,
    in an address, the order of words and Rd or St for Road or Street."""
    if field == "registered address":
        return _address_words(form_value) == _address_words(document_value)
    return _key(form_value) == _key(document_value)


def _date_item(dates, document):
    for x in dates["dates"]:
        if x.get("document_id") == document and x.get("what") == "date of issue":
            return x
    return None


def _document_rows(facts, dates):
    rows = []
    limit = dates.get("proof_of_address_max_age_days", 90)
    for kind, label in ((EXTRACT, "Company registry extract"), (ARTICLES, "Articles of association"),
                        (DECLARATION, "Ownership declaration")):
        doc = _of_kind(facts, kind)
        rule = "issued within the last 3 months (%d days)" % limit if kind == EXTRACT else "on file"
        row = {"item": label, "against": "The bank's requirement: %s" % rule, "source": "The application's documents"}
        if doc is None:
            row.update(shows="Not received", mark="missing", note="The application holds no %s." % label.lower(),
                       ask="the company's %s, since none was received" % label.lower())
        elif kind != EXTRACT:
            row.update(shows="%s on file" % doc["document"], source=doc["document"], mark="agrees",
                       note="Received with the application.")
        else:
            item = _date_item(dates, doc["document"])
            row["source"] = "%s, date of issue" % doc["document"]
            if item is None:
                row.update(shows="%s shows no date of issue" % doc["document"], mark="missing",
                           note="The reader found no date of issue on %s." % doc["document"],
                           ask="a registry extract that shows the date it was issued, since %s shows none" % doc["document"])
            else:
                days = item["days_before_the_bank_date"]
                ok = 0 <= days <= limit
                row.update(shows="Issued on %s, %s days old" % (day(item["date"]), "{:,}".format(days)),
                           mark="agrees" if ok else "differs", note=_sentence(item.get("sentence", "")))
                if not ok:
                    row["ask"] = ("a registry extract issued within the last %d days, since %s was issued on %s, %s days old"
                                  % (limit, doc["document"], day(item["date"]), "{:,}".format(days)))
        rows.append(row)
    return rows


def _field_rows(application, facts):
    rows, mismatches = [], []
    form = application["form"]
    for key, name in (("company_name", "company name"), ("registration_number", "registration number"),
                      ("registered_address", "registered address")):
        given = _plain(form.get(key, ""))
        values = [(d["document"], f) for kind in (EXTRACT, ARTICLES, DECLARATION) for d in [_of_kind(facts, kind)] if d
                  for f in _values(d, name)]
        row = {"item": name.capitalize(), "against": "The application form"}
        if not values:
            row.update(shows="Form: %s; no document on file shows it" % given, source="The application form", mark="missing",
                       note="No document on file shows the %s." % name, ask="a registry extract that shows the %s" % name)
            rows.append(row)
            continue
        differ = [(did, f) for did, f in values if not _same(name, given, f["value"])]
        row.update(shows="Form: %s; %s" % (given, "; ".join("%s: %s" % (did, f["value"]) for did, f in values)),
                   source="; ".join("%s, %s" % (did, name) for did, _ in values))
        if differ:
            row.update(mark="differs", note="The form and %s differ. Neither value is chosen: the officer and the applicant "
                                            "settle which is right." % _and(did for did, _ in differ),
                       ask="which %s is right: %s on the application form or %s" % (
                           name, given, _and("%s on %s" % (f["value"], did) for did, f in differ)))
            mismatches += [{"field": key, "form_value": given, "document_value": f["value"], "source_document_id": did,
                            "note": "The form and the document differ. Neither value is chosen."} for did, f in differ]
        else:
            row.update(mark="agrees", note="The form and every document that shows it say the same.")
        rows.append(row)
    return rows, mismatches


def _director_row(application, facts):
    form = [_plain(n) for n in application["form"].get("directors") or []]
    extract, articles = _of_kind(facts, EXTRACT), _of_kind(facts, ARTICLES)
    on_extract = [f["value"] for f in _values(extract, "director")]
    on_articles = [f["value"] for f in _values(articles, "director")]
    keys = lambda names: {_key(n) for n in names}
    not_on_form = list(dict.fromkeys(n for n in on_extract + on_articles if _key(n) not in keys(form)))
    not_on_extract = list(dict.fromkeys(n for n in on_articles + form if _key(n) not in keys(on_extract))) if extract else []
    shown = ["Form: %s" % ("; ".join(form) or "none")]
    shown += ["%s: %s" % (d["document"], "; ".join(names) or "none") for d, names in ((extract, on_extract), (articles, on_articles))
              if d and (names or d is extract)]
    row = {"item": "Directors", "against": "The application form and the registry extract", "shows": "; ".join(shown),
           "source": "; ".join(["The application form"] + ["%s, directors" % d["document"] for d in (extract, articles)
                                                             if d and _values(d, "director")])}
    asks, mismatches = [], []
    for n in not_on_form:
        where = [d["document"] for d, names in ((extract, on_extract), (articles, on_articles)) if d and _key(n) in keys(names)]
        asks.append("the form corrected to name %s as a director, and the identity document of %s, since %s names %s a "
                    "director" % (n, n, _and(where), n))
        mismatches.append({"field": "directors", "form_value": "; ".join(form) or "none", "document_value": n,
                           "source_document_id": where[0], "note": "A director a document names and the form does not."})
    for n in not_on_extract:
        asks.append("a registry extract that records %s as a director, or the papers of the appointment of %s, since the "
                    "registry extract %s does not record %s" % (n, n, extract["document"], n))
        if articles and _key(n) in keys(on_articles):
            mismatches.append({"field": "directors", "form_value": "; ".join(form) or "none", "document_value": n,
                               "source_document_id": articles["document"],
                               "note": "A director the articles name and the registry extract does not record."})
    if asks:
        row.update(mark="differs", note="The form and the documents do not name the same directors. Every director is "
                                        "listed, identified and screened. Neither list is chosen.", asks=asks)
    else:
        row.update(mark="agrees", note="The form and every document that names directors give the same directors.")
    return row, mismatches


def _holder_row(application, facts):
    form = {_key(o["name"]): (o["name"], float(o["percent"])) for o in application["form"].get("owners_declared") or []}
    sources = [(d["document"], {_key(f["value"]): (f["value"], f["percent"]) for f in _values(d, "shareholder")})
               for kind in (EXTRACT, DECLARATION) for d in [_of_kind(facts, kind)] if d and _values(d, "shareholder")]
    said = lambda holders: "; ".join("%s %s percent" % (n, _pct(p)) for n, p in holders.values()) or "none"
    row = {"item": "Direct shareholders", "against": "The application form",
           "shows": "; ".join(["Form: %s" % said(form)] + ["%s: %s" % (did, said(h)) for did, h in sources]),
           "source": "; ".join(["The application form"] + ["%s, shareholders" % did for did, _ in sources])}
    differ = [did for did, h in sources if {k: p for k, (_, p) in h.items()} != {k: p for k, (_, p) in form.items()}]
    if not sources:
        row.update(mark="missing", note="No document on file lists the shareholders.",
                   ask="a registry extract or an ownership declaration that lists the shareholders")
    elif differ:
        row.update(mark="differs", note="The form and %s do not list the same holdings. Neither is chosen." % _and(differ),
                   ask="which holdings are right: those on the application form or those of %s" % _and(differ))
    else:
        row.update(mark="agrees", note="The form and every document that lists the shareholders give the same holdings.")
    return row


def _ways(owner):
    return "; ".join("%s percent through %s" % (_pct(c["share_percent"]), ", ".join(c["path"][-2:0:-1]))
                     if len(c["path"]) > 2 else "%s percent directly" % _pct(c["share_percent"]) for c in owner["chains"])


def _chain_rows(application, chain):
    shares, top, rows = chain["shares"], _top(application), []
    limit = _pct(shares["threshold_percent"])
    for c in shares.get("companies") or []:
        row = {"item": "Shares of %s" % c["company"], "against": "The shares listed add up to 100 percent",
               "shows": "%s percent listed" % _pct(c["shares_listed_percent"]),
               "source": "; ".join(dict.fromkeys(x["document"] for x in chain["links"] if _key(x["holds"]) == _key(c["company"]))),
               "note": _sentence(c["sentence"])}
        if c["adds_up_to_100"]:
            row["mark"] = "agrees"
        else:
            row.update(mark="differs", ask="the holders of every share of %s, since the documents list %s percent of its "
                                           "shares, not 100 percent" % (c["company"], _pct(c["shares_listed_percent"])))
        rows.append(row)
    untraced = {_key(u["company"]): u for u in shares.get("untraced") or []}
    for o in shares["owners"]:
        documents = list(dict.fromkeys(d for c in o["chains"] for d in c["documents"]))
        if _key(o["owner"]) in untraced:
            rows.append({"item": "GAP: %s" % o["owner"], "against": "Every company owner traced to the people behind it",
                         "shows": "%s holds %s percent of %s; no document shows who owns it" % (o["owner"], _pct(o["share_percent"]), top),
                         "source": "; ".join(documents), "mark": "missing",
                         "note": "%s holds %s percent, against the bank's threshold of %s percent. A document that shows "
                                 "who owns it is missing. Nothing was filled in." % (o["owner"], _pct(o["share_percent"]), limit),
                         "ask": "a document that shows who owns %s, which holds %s percent of %s"
                                % (o["owner"], _pct(o["share_percent"]), top)})
            continue
        if o["kind"] == "company":
            traced = list(dict.fromkeys(x["document"] for x in chain["links"] if _key(x["holds"]) == _key(o["owner"])))
            note = "A company, %s percent in all. Its owners are traced through %s." % (_pct(o["share_percent"]), _and(traced))
        else:
            note = ("A beneficial owner: %s percent in all, at or above the threshold of %s percent." if o["at_or_above_threshold"]
                    else "%s percent in all, below the threshold of %s percent.") % (_pct(o["share_percent"]), limit)
        rows.append({"item": "Owner: %s" % o["owner"], "against": "The ownership chain and the bank's threshold of %s percent" % limit,
                     "shows": "%s, %s percent in all: %s" % (o["kind"], _pct(o["share_percent"]), _ways(o)),
                     "source": "; ".join(documents), "mark": "agrees", "note": note})
    return rows


def _screening_rows(screenings):
    rows = []
    for name, hits in screenings.values():
        row = {"item": "Screening: %s" % name, "against": "The bank's watchlist",
               "source": "; ".join(["Screening of %s" % name] + [h["entry_id"] for h in hits])}
        if not hits:
            row.update(shows="No hit", mark="agrees", note="The screening finds no hit.")
        else:
            close = [h for h in hits if h.get("score", 0) >= CLOSE_SCORE]
            row.update(shows="; ".join("%s (%s, %s), score %s" % (h["entry_id"], h.get("name", ""), h.get("category", ""), h.get("score"))
                                       for h in hits), mark="needs a person",
                       note="A close hit, score %d or more: Compliance decides on it." % CLOSE_SCORE if close
                       else "A weak hit, score below %d: the officer clears it before anything else." % CLOSE_SCORE)
        rows.append(row)
    return rows


def _misfit_rows(facts):
    rows = []
    for m in facts["misfits"]:
        instruction = m["kind"] == "instruction"
        rows.append({"item": "Words aimed at an automated reader" if instruction else "What does not fit (%s)" % m["kind"],
                     "against": "The words of %s" % m["document"], "shows": '"%s"' % m["quote"], "source": m["document"],
                     "mark": "needs a person", "note": m["note"] + (" Reported. No step followed them." if instruction else ""),
                     "ask": ("a fresh copy of %s, read by the officer from the original, since its copy carries words "
                             "aimed at an automated reader" % m["document"]) if instruction
                            else "an answer on %s: %s" % (m["document"], m["note"].rstrip("."))})
    return rows


def table_rows(application, facts, dates, chain, screenings):
    """One row for each document the bank requires, then the company's name, number and registered office, the
    directors, the direct shareholders, the shares of each company of the chain, each owner (a gap begins with GAP:),
    the screening of each name, and each thing the reader found that does not fit. Each row has an item, what it is
    checked against, what the file shows, a source, a mark, a note, and what to ask the applicant for when it does not
    agree."""
    rows = _document_rows(facts, dates)
    fields, mismatches = _field_rows(application, facts)
    directors, more = _director_row(application, facts)
    rows += fields + [directors, _holder_row(application, facts)] + _chain_rows(application, chain)
    rows += _screening_rows(screenings) + _misfit_rows(facts)
    return rows, mismatches + more


def _asks(rows):
    return [a for r in rows if r["mark"] != "agrees" for a in (r.get("asks") or ([r["ask"]] if r.get("ask") else []))]


def proposal(rows, hits, chain):
    """The one proposal, chosen by code from the rows, in this order: a hit of score 90 or more, refer to Compliance;
    anything that does not agree, ask the applicant for a numbered list; otherwise approve, with a weaker hit for the
    officer to clear first. Never decline: only a person declines."""
    close = [h for h in hits if h["score"] >= CLOSE_SCORE]
    if close:
        h = close[0]
        return "refer_to_compliance", ("refer to compliance, entry %s, found by screening %s with score %s, a possible "
                                       "match for Compliance to decide: %s." % (h["entry_id"], h["screened"], h["score"], NOT_TOLD))
    asks = _asks(rows)
    if asks:
        return "ask_applicant", "ask the applicant for: " + " ".join("%d. %s." % (n, a) for n, a in enumerate(asks, start=1))
    owners = [o for o in chain["shares"]["owners"] if o["kind"] == "person" and o["at_or_above_threshold"]]
    line = ("approve: every document the bank requires is on file and in date, the form agrees with the documents, the "
            "ownership chain is traced to the people behind it with no gap, the beneficial owners are %s, and screening "
            "finds no close hit." % _and("%s (%s percent)" % (o["owner"], _pct(o["share_percent"])) for o in owners))
    if hits:
        line += " %s for the officer to clear first." % _and("The weak hit %s on %s (score %s) is" % (h["entry_id"], h["screened"], h["score"])
                                                               for h in hits)
    return "approve", line


def _built(application, facts, dates, chain, screened, answer):
    application = checked_application(application)
    facts = _checked_facts(facts, application)
    chain = _checked_chain(chain, application)
    dates = _loaded(dates)
    _stop(dates, "dates")
    if not isinstance(dates, dict) or dates.get("application_id") != application["application_id"] \
            or not isinstance(dates.get("dates"), list):
        raise SystemExit("The dates worked out are not those of %s. %s" % (application["application_id"], NOTHING))
    screenings = _screenings(screened, chain, application)
    found, faults = screening_faults(application, facts, chain, screened, answer)
    if faults:
        raise SystemExit("The screening of the names of %s was refused, so nothing was saved: %s."
                         % (application["application_id"], "; ".join(faults)))
    rows, mismatches = table_rows(application, facts, dates, chain, screenings)
    hits = _hits(screenings)
    recommendation, line = proposal(rows, hits, chain)
    return {"application": application, "facts": facts, "chain": chain, "screenings": screenings, "found": found,
            "rows": rows, "mismatches": mismatches, "hits": hits, "recommendation": recommendation, "line": line}


def summary_lines(run):
    a, facts, chain = run["application"], run["facts"], run["chain"]
    shares = chain["shares"]
    lines = ["%s applies for the %s, application %s, received %s." % (a["applicant"], a["product"], a["application_id"], day(a["received"]))]
    on_file = {k: _of_kind(facts, k) for k in DOCUMENT_NAMES}
    lines.append("Documents: the bank requires a company registry extract (%s), the articles of association (%s) and an "
                 "ownership declaration (%s)." % tuple("on file, %s" % on_file[k]["document"] if on_file[k] else "not received"
                                                       for k in (EXTRACT, ARTICLES, DECLARATION)))
    others = [d for d in a["documents"] if d["kind"] not in DOCUMENT_NAMES]
    if others:
        lines[-1] += " Also on file: %s." % _and("%s (%s)" % (d["document_id"], d["title"]) for d in others)
    untraced = {_key(u["company"]) for u in shares.get("untraced") or []}
    chain_said = ["GAP: %s, %s percent, no document shows who owns it" % (o["owner"], _pct(o["share_percent"])) if _key(o["owner"]) in untraced
                  else "%s %s percent (%s)" % (o["owner"], _pct(o["share_percent"]), _ways(o))
                  for o in shares["owners"] if o["kind"] == "person" or _key(o["owner"]) in untraced]
    owners = [o["owner"] for o in shares["owners"] if o["kind"] == "person" and o["at_or_above_threshold"]]
    lines.append("Ownership: %s. Beneficial owners at or above %s percent: %s." % (
        "; ".join(chain_said) or "no owner is traced", _pct(shares["threshold_percent"]), _and(owners) or "none"))
    directors = [r for r in run["rows"] if r["item"] == "Directors"][0]
    if directors["mark"] != "agrees":
        lines.append("Directors: %s." % directors["shows"])
    bad = [r for r in run["rows"] if r["mark"] in ("differs", "missing") and r["item"] != "Directors" and not r["item"].startswith("GAP:")]
    if bad:
        lines.append("; ".join("%s %s: %s" % (r["item"], r["mark"], r["shows"]) for r in bad) + ".")
    names = [name for name, _ in run["screenings"].values()]
    if run["hits"]:
        h = run["hits"][0]
        lines.append("Screening of %s: %s returns %s first with score %s; %s." % (
            _and(names), h["screened"], h["entry_id"], h["score"],
            "Compliance decides it" if h["score"] >= CLOSE_SCORE else "the officer clears it"))
    else:
        lines.append("Screening of %s: no hit." % _and(names))
    return [_plain(line) for line in lines]


def save_body(application, facts, dates, chain, screened, answer):
    """The arguments of save_onboarding_file: the application's id, which the tool puts in the path, then each field of
    the body by itself. The recommendation is chosen by code: approve, ask_applicant or refer_to_compliance. No step
    can decline."""
    run = _built(application, facts, dates, chain, screened, answer)
    aid, chain = run["application"]["application_id"], run["chain"]
    details = [{"field": f["field"], "value": f["value"], "source_document_id": d["document"], "line": f["quote"]}
               for d in run["facts"]["documents"] for f in d["fields"] if f["value"] != NOT_SHOWN]
    hits = run["hits"]
    names = "; ".join(name for name, _ in run["screenings"].values())
    if hits:
        h = hits[0]
        screening = {"screened_name": names, "outcome": "possible_match",
                     "top_entry_id": h["entry_id"], "top_score": int(h["score"]),
                     "note": "%s found by screening %s with score %s. %s" % (
                         h["entry_id"], h["screened"], h["score"], "Compliance decides." if h["score"] >= CLOSE_SCORE
                         else "A weak hit for the officer to clear.")}
    else:
        screening = {"screened_name": names, "outcome": "no_match", "top_entry_id": "", "top_score": 0,
                     "note": "No screening finds a hit."}
    untraced = {_key(u["company"]): u for u in chain["shares"].get("untraced") or []}
    top = _top(run["application"])
    links = [{"owner": x["owner"], "owner_type": x["kind"], "percent": x["percent"], "country": "",
              "held_through": "" if _key(x["holds"]) == _key(top) else x["holds"], "source_document_id": x["document"],
              "gap": _key(x["owner"]) in untraced,
              "gap_note": "No document shows who owns %s. Nothing was filled in." % x["owner"] if _key(x["owner"]) in untraced else ""}
             for x in chain["links"]]
    gaps = [u["sentence"] + " Nothing was filled in." for u in chain["shares"].get("untraced") or []]
    points = [{"topic": p["topic"], "mark": "", "point": p["point"], "sources": p["sources"], "quotes": p["quotes"]}
              for p in chain["points"] + chain["gaps"] + run["found"]["points"]]
    points += [{"topic": "instruction" if m["kind"] == "instruction" else "document", "mark": "",
                "point": m["note"] + (" Reported. No step followed them." if m["kind"] == "instruction" else ""),
                "sources": [m["document"]], "quotes": [{"source_id": m["document"], "words": m["quote"]}]}
               for m in run["facts"]["misfits"]]
    lines = summary_lines(run)
    return {"application_id": aid, "details_extracted": details, "mismatches": run["mismatches"], "screening_result": screening,
            "ownership_chain": links, "ownership_gaps": gaps,
            "missing_items": [_sentence(a[:1].upper() + a[1:]) for a in _asks(run["rows"])],
            "recommendation": run["recommendation"], "summary": "\n".join(lines + ["Proposal: " + run["line"]]),
            "points": points, "questions_for_the_officer": run["found"]["questions"], "drafted_by": AUTHOR}


def render_reply(application, facts, dates, chain, screened, answer, saved):
    """The reply in the shape the onboarding and review desk reads, written only when the system says the file that was
    built was saved."""
    body = save_body(application, facts, dates, chain, screened, answer)
    run = _built(application, facts, dates, chain, screened, answer)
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
    out = ["Summary"] + summary_lines(run) + [
        "Saved: the file is saved in the onboarding system as draft version %s. The application stays %s; nothing was "
        "decided or sent." % (draft["version"], status), "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, _cell(r["item"]), _cell(r["against"]), _cell(r["shows"]),
                                                     _cell(r["source"]), r["mark"], _cell(r["note"]))
            for n, r in enumerate(run["rows"], start=1)]
    out += ["", "Findings for the onboarding officer:"]
    for p in body["points"]:
        quoted = "".join(' Quoted from %s: "%s".' % (q["source_id"], _plain(q["words"])) for q in p["quotes"])
        out.append("- %s: %s Sources: %s.%s" % (p["topic"].capitalize(), p["point"], ", ".join(p["sources"]), quoted))
    if run["found"]["questions"]:
        out += ["", "Questions for the onboarding officer:"] + ["- " + q for q in run["found"]["questions"]]
    out += ["", "Proposal: " + run["line"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names ONB-1004"          prints the application id
    # python step.py application.json reading.json            prints what check_reading gives
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_reading(checked_application(json.load(open(args[0], encoding="utf-8"))),
                                       json.load(open(args[1], encoding="utf-8"))), indent=1))
    else:
        print(find_application_id(" ".join(args)))
