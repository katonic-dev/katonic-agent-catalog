"""Social Housing Application Check, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the judgment. The evidence reader reads the application form and every document of
the application and gives the facts of each, with the words they come from, the household as the documents show it and
the needs for priority they show. The records and rules checker is given those facts, pulls the records each rule needs
and writes, for each rule HR-1 to HR-6, its finding in words, the mark, the records it rests on and the words it quotes.
Code holds both answers to what was read, and the housing system works out every age, bedroom count, sum, month, day and
band.

find_application_id(message)                       the one housing application id in the message
checked_file(file, asked_for)                      holds the read of the application to the one asked for, or stops
parse_answer(answer, what)                         a model agent's answer as a dict
facts_faults(file, answer)                         the reader's facts held to the documents' words, and the faults
check_facts(file, answer)                          holds the reader's facts to the documents' words; the checker's message
                                                   and the question for the figures
first_facts_check(file, answer)                    the first check of the reader's answer, and the message of its second
                                                   reading
final_facts(file, first, second)                   the checked facts of the first answer where it passed, else the second's
checker_message(checked)                           the message the records and rules checker is handed
finding_faults(file, checked, answer, figures)     the checker's finding held to the records, and the faults
check_finding(file, checked, answer, figures)      holds the checker's finding to the records, the quotes and the figures
first_finding_check(file, checked, answer, figures)  the first check of the checker's answer, and the message of its
                                                   second reading
final_finding(file, checked, first, second, figures)  the checker's answer: the first where it passed, else the second
proposal(rows)                                     the one proposal, by the first rule that holds
save_body(file, checked, answer, figures)          the arguments of save_housing_application_check
render_reply(file, checked, answer, figures, saved)  the reply

file is what get_housing_application_file returns with the words of every document, checked what check_facts gives,
figures what work_out_housing_figures returns and saved what save_housing_application_check returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

APPLICATION_ID = r"\bHRA-\d{4}\b"
RECORD_ID = re.compile(r"^(?:HRA-\d{4}|HRD-\d{4}-\d{1,2}|RES-\d{4}|PRM-\d{4}|HR-[1-6])$")
PREMISES_ID = r"\bPRM-\d+\b"
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Social Housing Application Check (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft housing register check. For the housing officer. Not decided."
MET = "for the housing officer, the rules are met"
PROOF = "back to the applicant for proof"
NOT_MET = "for the housing officer, a rule is not met"
RECORDS = "for the housing officer, the records cannot settle a rule"
MARKS = ("met", "not met", "missing", "cannot tell", "disagree", "does not apply")
DIFFER = "The reading and the sum differ."
RULE_TITLES = {"HR-1": "Local connection", "HR-2": "Household income", "HR-3": "Savings", "HR-4": "Proof of identity",
               "HR-5": "Proof of current address", "HR-6": "Proof of the priority claimed"}
FORM = "application form"
IDENTITY = "identity document"
TENANCY = "tenancy agreement"
UTILITY = "utility bill"
PAYSLIPS = "payslips"
BENEFIT = "benefit letter"
NOTICE = "notice to quit"
MEDICAL = "medical letter"
EMPLOYER = "employer's letter"
LANDLORD = "landlord's letter"
FACTS = {  # (the facts every document of the form gives, the facts it may give besides)
    FORM: (("income", "savings", "bedrooms", "priority", "since", "connection", "leave by"), ()),
    IDENTITY: (("name", "born", "expiry"), ()),
    TENANCY: (("landlord", "tenant", "home", "starts", "rent"), ("bedrooms",)),
    UTILITY: (("holder", "address", "dated"), ()),
    PAYSLIPS: (("employer", "employee", "frequency", "paid", "net"), ()),
    BENEFIT: (("payer", "recipient", "amount", "frequency", "dated"), ()),
    NOTICE: (("landlord", "tenant", "home", "dated", "ends"), ()),
    MEDICAL: (("patient", "author", "dated"), ()),
    EMPLOYER: (("employer", "address", "employee", "workplace", "since", "dated"), ()),
    LANDLORD: (("landlord", "tenant", "home", "since", "dated"), ()),
}
REPEATED = ("tenant", "paid", "net")
DATE_FACTS = ("since", "leave by", "born", "expiry", "starts", "dated", "paid", "ends")
NUMBER_FACTS = ("income", "savings", "bedrooms", "rent", "net", "amount")
NEEDS = ("homelessness", "overcrowding", "a medical need")
IDENTITY_KIND = "proof of identity"
ADDRESS_KIND = "proof of current address"
NOTICE_KIND = "a notice to quit"
MEDICAL_KIND = "a medical evidence form"
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
FILE_KEYS = ("id", "status", "applied_written_out", "applicant_resident_id", "household", "income_per_month_usd",
             "savings_usd", "bedrooms_now", "priority_claimed", "documents")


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


def read_date(text):
    """12 November 2026, 12 Nov 2026 or 2026-11-12 as 2026-11-12; None when it is not a date."""
    text = _plain(text)
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    if found:
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def _written(iso):
    """2026-11-12 as 12 Nov 2026, and a month alone, 2025-01, as Jan 2025."""
    parts = iso.split("-")
    if len(parts) == 2:
        return "%s %s" % (SHORT_MONTHS[int(parts[1]) - 1], parts[0])
    return "%d %s %s" % (int(parts[2]), SHORT_MONTHS[int(parts[1]) - 1], parts[0])


def figures_in(text):
    """The dates (as 2026-11-12, or 2025-01 for a month written with its year alone) and the other figures a text
    holds. Ids are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    dates = set()

    def keep(found):
        iso = read_date(found.group(0))
        if iso:
            dates.add(iso)
            return " "
        return found.group(0)

    def keep_month(found):
        word = found.group(1).lower()
        for month, name in enumerate(FULL_MONTHS, start=1):
            if word in (name, name[:3]):
                dates.add("%s-%02d" % (found.group(2), month))
                return " "
        return found.group(0)

    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", keep, text)
    text = re.sub(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", keep, text)
    text = re.sub(r"\b([A-Za-z]{3,9}) (\d{4})\b", keep_month, text)
    numbers = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    return dates, numbers


def _stray_dates(said, known):
    """The dates said that no known date holds. A month alone is held by any date of that month."""
    return {x for x in said if x not in known and not (len(x) == 7 and any(k.startswith(x) for k in known))}


def per_of(text):
    """month, week, 2 weeks, 4 weeks or year from the words a document uses for how often it pays; None for none."""
    t = " ".join(str(text or "").lower().replace("-", " ").split())
    if any(w in t for w in ("two weeks", "2 weeks", "fortnight")):
        return "2 weeks"
    if any(w in t for w in ("four weeks", "4 weeks")):
        return "4 weeks"
    for word, per in (("week", "week"), ("month", "month"), ("year", "year"), ("annual", "year")):
        if word in t:
            return per
    return None


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one housing application by its id, for example HRA-4301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the application with the words of its documents, held to the application asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the housing application did not come back as one application. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s"
                         % (file["id"], ", ".join(missing), NOTHING))
    if any(not d.get("text") for d in file["documents"]):
        raise SystemExit("The read of %s does not give the words of every document: read it with the words. %s"
                         % (file["id"], NOTHING))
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


def _number(value):
    try:
        return float(str(value).replace(",", "").replace("USD", "").strip())
    except ValueError:
        return None


def _form(file):
    """The application form as the records and rules checker is given it. The applicant is named by the resident id."""
    members = (file["household"] or {}).get("members") or []
    listed = []
    for n, m in enumerate(members):
        who = "the applicant %s" % file["applicant_resident_id"] if n == 0 else "%s, %s" % (m.get("name"), m.get("relationship"))
        listed.append("%s, born %s" % (who, _written(m["born"]) if m.get("born") else "no date given"))
    return {"id": file["id"], "status": file["status"], "applied": file["applied_written_out"],
            "applicant": file["applicant_resident_id"],
            "household": "a household of %s as the form lists it: %s" % (len(members), "; ".join(listed)),
            "income": "USD {:,.2f} a month".format(file["income_per_month_usd"]),
            "savings": "USD {:,.2f}".format(file["savings_usd"]), "bedrooms": file["bedrooms_now"],
            "priority": file["priority_claimed"]}


def _values(doc, name):
    return [f["value"] for f in doc["facts"] if f["fact"] == name and f["value"] is not None]


def facts_faults(file, answer):
    """The reader's answer held to the documents' words: the application is the one read; every document is answered
    once with the facts of its form; every quote is in its document; every value stands in its quote; a date is a date
    and an amount a number; each person of the household and each need is quoted from a document of the application;
    every note quotes its document. Gives the facts, the household, the needs, the notes, the question for the system's
    figures and the message for the records and rules checker, or None, and the list of faults, each a short sentence.
    It stops nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The reading of the documents")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held = {d["document_id"]: d for d in file["documents"]}
    faults, docs, seen = [], [], set()
    if _bare(answer.get("application")).upper() != file["id"]:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("application")) or "no application", file["id"]))
    given = answer.get("documents")
    if not isinstance(given, list):
        faults.append("the reading must give the documents as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        did = _bare(item.get("document")).upper()
        if did not in held:
            faults.append("%s is not a document of %s" % (did or "a document with no id", file["id"]))
            continue
        if did in seen:
            faults.append("%s is answered twice" % did)
            continue
        seen.add(did)
        form, text = held[did]["form"], held[did]["text"]
        need, may = FACTS.get(form, ((), ()))
        facts, named = [], []
        for fact in item.get("facts") if isinstance(item.get("facts"), list) else []:
            fact = fact if isinstance(fact, dict) else {}
            name, value, quote = _bare(fact.get("fact")).lower(), fact.get("value"), fact.get("quote") or ""
            if name not in need + may:
                faults.append("%s is not a fact of a %s (%s)" % (name or "a fact with no name", form, did))
                continue
            if name not in REPEATED and name in named:
                faults.append("%s gives %s twice" % (did, name))
                continue
            named.append(name)
            if value is None or _plain(value) == "":
                if _bare(quote):
                    faults.append("%s gives no %s but quotes words for it" % (did, name))
                facts.append({"fact": name, "value": None, "quote": ""})
                continue
            if not _in(quote, text):
                faults.append("the quote given for %s of %s is not in the document" % (name, did))
                continue
            if name in DATE_FACTS:
                iso = read_date(value)
                if iso is None:
                    faults.append("%s of %s is not a date: %s" % (name, did, _plain(value)))
                    continue
                if iso not in figures_in(quote)[0]:
                    faults.append("the %s given for %s is not the date its quote gives" % (name, did))
                    continue
                value = iso
            elif name in NUMBER_FACTS:
                number = _number(value)
                if number is None or number not in figures_in(quote)[1]:
                    faults.append("the %s given for %s is not a figure its quote gives" % (name, did))
                    continue
                value = number
            elif _bare(value).lower() not in _plain(quote).lower():
                faults.append("the %s given for %s is not in its quote" % (name, did))
                continue
            elif name == "frequency" and per_of(value) is None:
                faults.append("the frequency given for %s is not one the figures know: weekly, every two weeks, every "
                              "four weeks, monthly or yearly" % did)
                continue
            facts.append({"fact": name, "value": value if not isinstance(value, str) else _plain(value),
                          "quote": _bare(quote)})
        lacking = [n for n in need if n not in named]
        if lacking:
            faults.append("%s gives no %s" % (did, ", ".join(lacking)))
        docs.append({"document": did, "title": held[did]["title"], "kind": held[did]["kind"], "form": form,
                     "facts": facts})
    faults += ["%s is not answered" % did for did in held if did not in seen]
    household = []
    people = answer.get("household")
    if not isinstance(people, list) or not people:
        faults.append("the reading gives no household: give every person who will live in the new home, the applicant first")
        people = []
    for n, p in enumerate(people):
        p = p if isinstance(p, dict) else {}
        name, did, quote = _plain(p.get("name")), _bare(p.get("document")).upper(), p.get("quote") or ""
        if not name:
            faults.append("a person of the household has no name")
        elif did not in held:
            faults.append("the household names %s from %s, which is not a document of %s" % (name, did or "no document", file["id"]))
        elif not _in(quote, held[did]["text"]):
            faults.append("the quote given for %s of the household is not in %s" % (name, did))
        elif name.lower() not in _plain(quote).lower():
            faults.append("the quote given for %s of the household does not hold the name" % name)
        else:
            born = p.get("born")
            iso = read_date(born) if born not in (None, "") else None
            if born not in (None, "") and (iso is None or iso not in figures_in(quote)[0]):
                faults.append("the date of birth given for %s is not the date its quote gives" % name)
                continue
            relationship = _plain(p.get("relationship")) or "member"
            if n == 0 and relationship.lower() != "applicant":
                faults.append("the household must begin with the applicant")
                continue
            household.append({"name": name, "relationship": relationship, "born": iso, "listed": p.get("listed") is True,
                              "document": did, "quote": _bare(quote)})
    needs = []
    for item in answer.get("needs") if isinstance(answer.get("needs"), list) else []:
        item = item if isinstance(item, dict) else {}
        need, did = " ".join(_plain(item.get("need")).lower().split()), _bare(item.get("document")).upper()
        if need not in NEEDS:
            faults.append("%s is not a need of the band table: homelessness, overcrowding or a medical need"
                          % (_plain(item.get("need")) or "a need with no name"))
        elif did not in held:
            faults.append("the need %s names %s, which is not a document of %s" % (need, did or "no document", file["id"]))
        elif not _in(item.get("quote"), held[did]["text"]):
            faults.append("the quote given for the need %s is not in %s" % (need, did))
        else:
            needs.append({"need": need, "document": did, "quote": _bare(item["quote"])})
    notes = []
    for note in answer.get("notes") if isinstance(answer.get("notes"), list) else []:
        note = note if isinstance(note, dict) else {}
        did = _bare(note.get("document")).upper()
        if did not in held:
            faults.append("a note names %s, which is not a document of %s" % (did or "no document", file["id"]))
        elif not _in(note.get("quote"), held[did]["text"]):
            faults.append("the quote of a note on %s is not in the document" % did)
        elif not _plain(note.get("note")):
            faults.append("a note on %s says nothing" % did)
        else:
            notes.append({"document": did, "quote": _bare(note["quote"]), "note": _sentence(note["note"])})
    if faults:
        return None, list(dict.fromkeys(faults))
    order = {d["document_id"]: n for n, d in enumerate(file["documents"])}
    docs.sort(key=lambda d: order[d["document"]])

    members = [{"name": p["name"], "relationship": p["relationship"], "born": p["born"],
                "by": "%s of %s" % ("the household list" if p["listed"] else "the words", p["document"])}
               for p in household]
    incomes, residence, notices = [], [], []
    for d in docs:
        form, did = d["form"], d["document"]
        if form == PAYSLIPS:
            per = per_of((_values(d, "frequency") or [""])[0])
            incomes += [{"by": "the net pay on %s" % did, "amount_usd": x, "per": per} for x in _values(d, "net")]
        if form == BENEFIT:
            per = per_of((_values(d, "frequency") or [""])[0])
            incomes += [{"by": "the amount on %s" % did, "amount_usd": x, "per": per} for x in _values(d, "amount")]
        if form == FORM:
            residence += [{"by": "the form %s" % did, "since": x, "of": "residence"} for x in _values(d, "since")]
            notices += [{"by": "the form %s" % did, "ends": x} for x in _values(d, "leave by")]
        if form == EMPLOYER:
            residence += [{"by": "the employer's letter %s" % did, "since": x, "of": "work"} for x in _values(d, "since")]
        if form == NOTICE:
            notices += [{"by": "the notice to quit %s" % did, "ends": x} for x in _values(d, "ends")]
    found = [{"need": n["need"], "by": n["document"]} for n in needs]
    given_to_checker = {"application": _form(file), "documents": docs, "household": household, "needs": needs,
                        "notes": notes}
    message = ("Check housing application %s against the allocation rules HR-1 to HR-6. The application form and the "
               "facts read off its documents, each held to the document's words, are in this JSON object:\n%s"
               % (file["id"], json.dumps(given_to_checker, ensure_ascii=False)))
    return {"application_id": file["id"], "documents": docs, "household": household, "needs": needs, "notes": notes,
            "ask_members": members, "ask_incomes": incomes, "ask_residence": residence, "ask_notices": notices,
            "ask_needs": found, "message": message}, []


def check_facts(file, answer, again=False):
    """The reader's answer held to the documents' words, strictly. Any fault stops the run before anything is saved,
    with one sentence that names each fault. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = facts_faults(file, answer)
    if faults:
        raise SystemExit("The reading of the documents of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def checker_message(checked):
    """The message the records and rules checker is handed: the application form and the facts that were held."""
    checked = _loaded(checked)
    if not isinstance(checked, dict) or not checked.get("message"):
        raise SystemExit("The facts of the documents were not handed on. %s" % NOTHING)
    return checked["message"]


def _read(figures):
    return figures.get("records_read") or {}


def _held_ids(file, figures):
    seen = _read(figures)
    ids = {file["id"], file["applicant_resident_id"]} | {d["document_id"] for d in file["documents"]} | set(RULE_TITLES)
    ids |= {(seen.get("applicant") or {}).get("premises_id"), (seen.get("premises") or {}).get("id")}
    ids |= {e.get("id") for e in seen.get("earlier_applications") or [] if isinstance(e, dict)}
    return {x for x in ids if x}


def _records(file, checked, figures):
    """The text of each record the check may name, by id, so that a figure in a finding can be held to it."""
    out = {}

    def add(ident, value):
        if ident:
            out.setdefault(ident, []).append(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))

    seen = _read(figures)
    form = {k: v for k, v in file.items() if k != "documents"}
    add(file["id"], form)
    household = figures.get("household") or {}
    add(file["id"], household.get("listed"))
    add(file["id"], (figures.get("savings") or {}).get("readings"))
    add(file["id"], figures.get("band"))
    for r in (figures.get("income") or {}).get("readings") or []:
        if r.get("of", "").startswith("application"):
            add(file["id"], r)
    texts = {d["document_id"]: d["text"] for d in file["documents"]}
    for d in checked["documents"]:
        add(d["document"], d["facts"])
        add(d["document"], texts.get(d["document"], ""))
    for part, key in (("income", "readings"), ("connection", "readings"), ("notices", "readings"), ("band", "needs")):
        for r in (figures.get(part) or {}).get(key) or []:
            for ident in re.findall(r"HRD-\d{4}-\d{1,2}", json.dumps(r)):
                add(ident, r)
    for m in (household.get("as_read") or {}).get("members") or []:
        for ident in re.findall(r"HRD-\d{4}-\d{1,2}", m.get("by") or ""):
            add(ident, household.get("as_read"))
    for r in (figures.get("connection") or {}).get("readings") or []:
        if r.get("of") == "registry":
            add(file["applicant_resident_id"], r)
    add(file["applicant_resident_id"], seen.get("applicant"))
    premises = seen.get("premises") or {}
    add(premises.get("id"), premises)
    add((seen.get("applicant") or {}).get("premises_id"), seen.get("applicant"))
    for e in seen.get("earlier_applications") or []:
        if isinstance(e, dict):
            add(e.get("id"), e)
    return out


def _rule_figures(rule, figures):
    """The figures a rule turns on as a whole: the household, the months, the income, the savings, the notices, the band."""
    household = figures.get("household")
    part = {"HR-1": [figures.get("connection")], "HR-2": [figures.get("income"), household],
            "HR-3": [figures.get("savings")], "HR-4": [_read(figures).get("documents")],
            "HR-5": [_read(figures).get("documents")],
            "HR-6": [household, figures.get("notices"), figures.get("band")]}.get(rule)
    return [json.dumps([figures.get("day_of_the_check"), figures.get("day_of_the_check_iso"),
                        figures.get("application_date"), figures.get("application_date_written_out"), part],
                       ensure_ascii=False)]


def _kinds(file):
    return {d.get("kind") for d in file["documents"]}


def system_marks(file, figures):
    """For each rule, the marks the system's figures leave open, with the system's sentences. A mark outside them is a
    reading the sums contradict."""
    readings = (figures.get("connection") or {}).get("readings") or []
    registry = next((r for r in readings if r.get("of") == "registry"), {})
    others = [r for r in readings if r.get("of") != "registry"]
    said = " ".join(r["sentence"] for r in readings)
    if registry.get("whole_months") is None:
        hr1 = {"cannot tell", "disagree"}
    elif registry.get("at_least_24"):
        hr1 = {"met", "disagree"}
    elif any(r.get("at_least_24") for r in others):
        hr1 = {"not met", "met", "disagree"}
    else:
        hr1 = {"not met", "disagree"}
    income = ((figures.get("income") or {}).get("readings") or [{}])[0]
    savings = ((figures.get("savings") or {}).get("readings") or [{}])[0]
    out = {
        "HR-1": (hr1, said),
        "HR-2": ({"met", "disagree"} if income.get("at_or_below_the_limit") else {"not met", "disagree"},
                 income.get("sentence", "")),
        "HR-3": ({"met", "disagree"} if savings.get("below_the_cap") else {"not met", "disagree"},
                 savings.get("sentence", "")),
    }
    if IDENTITY_KIND not in _kinds(file):
        out["HR-4"] = ({"missing"}, "No proof of identity is held.")
    if ADDRESS_KIND not in _kinds(file):
        out["HR-5"] = ({"missing"}, "No proof of current address is held.")
    claimed = file["priority_claimed"]
    listed = (figures.get("household") or {}).get("listed") or {}
    ends = (figures.get("notices") or {}).get("readings") or []
    if claimed == "none":
        out["HR-6"] = ({"does not apply", "disagree"}, "No priority is claimed.")
    elif claimed == "overcrowding":
        out["HR-6"] = ({"met", "disagree"} if (listed.get("bedrooms_short") or 0) >= 1 else {"not met", "disagree"},
                       listed.get("sentence", ""))
    elif claimed == "homelessness" and NOTICE_KIND not in _kinds(file):
        out["HR-6"] = ({"missing"}, "Homelessness is claimed, and no notice to quit is held.")
    elif claimed == "homelessness" and ends:
        within = {bool(e.get("within_56_days")) for e in ends}
        marks = {"met", "disagree"} if within == {True} else {"not met", "disagree"} if within == {False} else {"disagree"}
        out["HR-6"] = (marks, " ".join(e["sentence"] for e in ends))
    elif claimed == "a medical need" and MEDICAL_KIND not in _kinds(file):
        out["HR-6"] = ({"missing"}, "A medical need is claimed, and no medical evidence is held.")
    return out


def finding_faults(file, checked, answer, figures):
    """The checker's answer held to the records: the application is the one read; every rule HR-1 to HR-6 is answered
    once; every mark is one of the six; every source is a well formed id the system returned in this run; every quote
    is in its document; every figure and date in a finding stands in its quotes, in a record it names or in the
    system's figures for the rule, and every figure in a question in the run's reads; the applicant's name is nowhere
    and a question names no premises by its id. A mark the system's figures contradict is not a fault: the row is
    marked disagree and says that the reading and the sum differ, for the officer. Gives the rows in order and the
    questions, or None, and the list of faults, each a short sentence. It stops nothing on a fault of the answer: the
    caller decides. Figures for another application stop the run: a second reading cannot mend them."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("application_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    try:
        answer = parse_answer(answer, "The check of the rules")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held, texts = _held_ids(file, figures), {d["document_id"]: d["text"] for d in file["documents"]}
    records, sums = _records(file, checked, figures), system_marks(file, figures)
    name = _plain((_read(figures).get("applicant") or {}).get("name")).lower()
    faults, rows = [], {}
    if _bare(answer.get("application")).upper() != file["id"]:
        faults.append("the check is for %s, not %s" % (_plain(answer.get("application")) or "no application", file["id"]))
    given = answer.get("rules")
    if not isinstance(given, list):
        faults.append("the check must give the rules as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        rule = _bare(item.get("rule")).upper()
        if rule not in RULE_TITLES:
            faults.append("%s is not a housing register rule" % (rule or "a row with no rule"))
            continue
        if rule in rows:
            faults.append("%s is answered twice" % rule)
            continue
        mark = _bare(item.get("mark")).lower().replace("_", " ")
        finding = _plain(item.get("finding"))
        here = []
        if mark not in MARKS:
            here.append("the mark of %s is %s, which is not one of the six" % (rule, _plain(item.get("mark")) or "empty"))
        if not finding:
            here.append("%s has no finding" % rule)
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("%s names no source" % rule)
        for s in sources:
            if not RECORD_ID.match(s):
                here.append("%s names %s, which is not a well formed id" % (rule, s))
            elif s not in held:
                here.append("%s names %s, which the system does not hold for this application" % (rule, s))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            did = _bare(q.get("document")).upper()
            if did not in texts:
                here.append("%s quotes %s, which is not a document of %s" % (rule, did or "no document", file["id"]))
            elif not _in(q.get("words"), texts[did]):
                here.append("a quote of %s is not in %s" % (rule, did))
            else:
                quotes.append({"source": did, "words": _bare(q["words"])})
        if name and (name in finding.lower() or any(name in q["words"].lower() for q in quotes)):
            here.append("%s names the applicant by name: name the applicant by the resident id only" % rule)
        if not here:
            known = [q["words"] for q in quotes] + _rule_figures(rule, figures)
            for s in sources:
                known += records.get(s, [])
            dates, numbers = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(finding)
            stray = sorted(_written(x) for x in _stray_dates(said_dates, dates)) + sorted("%g" % x for x in said_numbers - numbers)
            if stray:
                here.append("the finding of %s gives %s, found in no quote, record or figure of the row" % (rule, ", ".join(stray)))
        if here:
            faults += here
            rows[rule] = None
            continue
        row = {"rule": "%s %s" % (rule, RULE_TITLES[rule]), "finding": _sentence(finding), "sources": sources,
               "quotes": quotes, "mark": mark}
        if rule in sums and mark not in sums[rule][0]:
            row["finding"] = "%s The reading marks %s %s: %s The system's figures give %s: %s" % (
                DIFFER, rule, mark, _sentence(finding), " or ".join(m for m in MARKS if m in sums[rule][0]),
                _sentence(sums[rule][1]))
            row["mark"], row["differs"] = "disagree", True
        rows[rule] = row
    faults += ["%s is missing" % r for r in RULE_TITLES if r not in rows]
    questions = []
    if isinstance(answer.get("questions"), list):
        everything = figures_in(" ".join(sum(records.values(), [])) + json.dumps(figures) + " ".join(texts.values()))
        for q in answer["questions"]:
            q = re.sub(r"^\d+[.)]\s*", "", _plain(q))
            if not q:
                continue
            d, n = figures_in(q)
            if _stray_dates(d, everything[0]) or n - everything[1]:
                faults.append("a question for the applicant gives a figure found in no record of the run")
            if re.search(PREMISES_ID, q):
                faults.append("a question for the applicant names a premises by its id: give the address in words")
            if name and name in q.lower():
                faults.append("a question for the applicant names the applicant by name")
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"rows": [rows[r] for r in RULE_TITLES],
            "questions": ["%d. %s" % (n, q) for n, q in enumerate(questions, start=1)]}, []


def check_finding(file, checked, answer, figures, again=False):
    """The checker's answer held to the records, the quotes and the figures, strictly. Any fault stops the run before
    anything is saved, with one sentence that names each fault. again says that the answer is the one of the second
    reading."""
    file = _loaded(file)
    found, faults = finding_faults(file, checked, answer, figures)
    if faults:
        raise SystemExit("The check of the rules of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return found


# ---------------------------------------------------------------- the second reading

def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def reader_task(file):
    """The message the evidence reader was handed, word for word, as its agent step gives it."""
    return "Read the documents of housing application %s." % _loaded(file)["id"]


def first_facts_check(file, answer):
    """The first check of the evidence reader's answer: the whole check of the facts. A fault does not stop the run: it
    is named and handed back to the evidence reader for a second reading. Gives whether it passed, the faults and that
    message."""
    _, faults = facts_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(file), answer, faults)}


def final_facts(file, first, second):
    """The checked facts the rest of the graph uses: those of the first answer where it has no fault, and the second
    reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops the run."""
    checked, faults = facts_faults(file, first)
    if not faults:
        return checked
    return check_facts(file, second, again=True)


def first_finding_check(file, checked, answer, figures):
    """The first check of the records and rules checker's answer: the whole check of the finding. A fault does not stop
    the run: it is named and handed back to the checker for a second reading, with the message it was first handed."""
    _, faults = finding_faults(file, checked, answer, figures)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_message(checked), answer, faults)}


def final_finding(file, checked, first, second, figures):
    """The checker's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = finding_faults(file, checked, first, figures)
    if not faults:
        return parse_answer(first, "The check of the rules")
    check_finding(file, checked, second, figures, again=True)
    return parse_answer(second, "The check of the rules")


def proposal(rows):
    """The first of the four proposals that holds. A row marked does not apply or recorded changes none."""
    marks = {r["mark"] for r in rows}
    for mark, said in (("cannot tell", RECORDS), ("disagree", RECORDS), ("not met", NOT_MET), ("missing", PROOF)):
        if mark in marks:
            return said
    return MET


def _flag(figures):
    """The registry's vulnerability flag of the applicant, as the system's figures read it, or None."""
    applicant = _read(figures).get("applicant") or {}
    return applicant if applicant.get("vulnerability_flag") and applicant.get("resident_id") else None


def _band_line(file, figures):
    """The band row: the priority claimed, the bedrooms of the household by the system's figures and the band the rules'
    table gives for the needs the reader found. The housing officer decides the band."""
    household = figures.get("household") or {}
    told = [(household.get("listed") or {}).get("sentence")]
    as_read = household.get("as_read") or {}
    if as_read and as_read.get("size") != (household.get("listed") or {}).get("size"):
        told.append(as_read.get("sentence"))
    if file["priority_claimed"] != "overcrowding" and not any(n.get("need") == "overcrowding"
                                                               for n in (figures.get("band") or {}).get("needs") or []):
        told = []
    return _plain(" ".join(["Priority claimed: %s." % file["priority_claimed"]] + [_sentence(t) for t in told if t]
                           + [(figures.get("band") or {}).get("sentence", ""), "The housing officer decides the band."]))


def summary_lines(file, found, figures):
    """At most six lines; the Saved line is written after them once the system has said the draft was saved. The
    applicant is named by the resident's id only."""
    rows = found["rows"]
    size = len((file["household"] or {}).get("members") or [])
    lines = ["%s from %s: a household of %s, applied %s, priority claimed %s; %s." % (
        file["id"], file["applicant_resident_id"], size, file["applied_written_out"], file["priority_claimed"],
        file["status"]),
        "%s The housing officer decides the band." % (figures.get("band") or {}).get("sentence", "")]
    open_rules = ["%s %s" % (r["rule"].split()[0], r["mark"]) for r in rows if r["mark"] not in ("met", "does not apply")]
    lines.append("Rules: " + "; ".join(open_rules) + "; every other rule met or does not apply." if open_rules else
                 "Every rule is met or does not apply, by the reading and the system's figures.")
    differ = [r["rule"].split()[0] for r in rows if r.get("differs")]
    if differ:
        lines.append("The reading and the sum differ on %s: the housing officer sees both." % ", ".join(differ))
    flag = _flag(figures)
    if flag:
        lines.append(_sentence(flag["sentence"]))
    decides = {MET: "The housing officer decides whether the household joins the register and in which band.",
               PROOF: "The applicant is asked for the proof; the housing officer decides once it is in.",
               NOT_MET: "The housing officer decides the application with the rule that is not met.",
               RECORDS: "The housing officer settles what the records cannot; neither record is chosen."}
    lines.append(decides[proposal(rows)])
    return [_plain(line) for line in lines]


def save_body(file, checked, answer, figures):
    """The arguments of save_housing_application_check: the application's id, which the tool puts in the path, then
    each field of the body by itself. The rows are the priority claimed and the band, a row of its own where the
    registry flags the applicant as vulnerable, then the rules HR-1 to HR-6. A row's quotes are sent only where there
    are any."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    found = check_finding(file, checked, answer, figures)
    rows = [{"rule": "Priority claimed and band", "what_the_application_shows": _cell(_band_line(file, figures)),
             "source": file["id"], "mark": "recorded"}]
    flag = _flag(figures)
    if flag:
        rows.append({"rule": "Vulnerable applicant", "what_the_application_shows": _cell(_sentence(flag["sentence"])),
                     "source": flag["resident_id"], "mark": "recorded"})
    for r in found["rows"]:
        row = {"rule": r["rule"], "what_the_application_shows": _cell(r["finding"]), "source": "; ".join(r["sources"]),
               "mark": r["mark"]}
        if r["quotes"]:
            row["quotes"] = r["quotes"]
        rows.append(row)
    return {"application_id": file["id"], "rows": rows, "questions_for_the_applicant": found["questions"],
            "proposal": proposal(found["rows"]), "summary": "\n".join(summary_lines(file, found, figures)),
            "drafted_by": AUTHOR}


def render_reply(file, checked, answer, figures, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, checked, figures, saved = _loaded(file), _loaded(checked), _loaded(figures), _loaded(saved)
    body = save_body(file, checked, answer, figures)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The housing system did not say that the check of %s was saved. No reply was written. %s"
                         % (file["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was "
                         "written. Read the checks on the application before relying on any of them."
                         % (file["id"], draft["version"]))
    found = check_finding(file, checked, answer, figures)
    out = ["Summary"] + summary_lines(file, found, figures) + [
        "Saved: version %s of the check is saved as a draft. The application is unchanged and no one was accepted or "
        "refused." % draft["version"], "", HEADING, "", "| # | Rule | What the application shows | Source | Mark |",
        "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_application_shows"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                          for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["rule"], _cell(shown), _cell(r["source"]), r["mark"]))
    if body["questions_for_the_applicant"]:
        out += ["", "Proof to ask the applicant for"] + body["questions_for_the_applicant"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names HRA-4301"                     prints the application id
    # py step.py file.json reading.json                               prints what check_facts gives
    # py step.py file.json checked.json check.json figures.json       prints the arguments of the save
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_facts(checked_file(json.load(open(args[0], encoding="utf-8"))),
                                     json.load(open(args[1], encoding="utf-8"))), indent=1))
    elif len(args) == 4 and args[0].endswith(".json"):
        loaded = [json.load(open(a, encoding="utf-8")) for a in args]
        print(json.dumps(save_body(checked_file(loaded[0]), *loaded[1:]), indent=1))
    else:
        print(find_application_id(" ".join(args)))
