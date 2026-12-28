"""Business Licence Application Check, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the judgment. The document reader reads every document of the application and gives
the facts of each, with the words they come from. The records and rules checker is given those facts, pulls the records
each rule needs and writes, for each rule LR-1 to LR-9, its finding in words, the mark, the records it rests on and the
words it quotes. Code holds both answers to what was read, and the licensing system works out every date, day and fee.

find_application_id(message)                       the one licence application id in the message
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
save_body(file, checked, answer, figures)          the arguments of save_licence_application_check
render_reply(file, checked, answer, figures, saved)  the reply

file is what get_licence_application_file returns with the words of every document, checked what check_facts gives,
figures what work_out_licence_figures returns and saved what save_licence_application_check returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

APPLICATION_ID = r"\bLAP-\d{4}\b"
RECORD_ID = re.compile(r"^(?:LAP-\d{4}|LAD-\d{4}-\d{1,2}|BUS-\d{4}|RES-\d{4}|PRM-\d{4}|OWE-\d{4}|LIC-\d{4}|INR-\d{4}"
                       r"|HC-\d{4}-[A-Z]|LR-[1-9])$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Business Licence Application Check (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft licence application check. For the licensing officer. Not issued."
ALL_MET = "for the licensing officer to decide, every rule met"
NOT_MET = "for the licensing officer to decide, a rule not met"
DOCUMENTS = "back to the applicant for documents"
DISAGREE = "for the licensing officer, the records disagree"
SILENT = "for the licensing manager, the rules do not cover it"
MARKS = ("met", "not met", "disagree", "rules silent")
DIFFER = "The reading and the sum differ."
RULE_TITLES = {"LR-1": "Documents held and in date", "LR-2": "The zone allows the activity", "LR-3": "Heritage consent",
               "LR-4": "The applicant is the owner", "LR-5": "No money owed past due",
               "LR-6": "No revocation in 24 months", "LR-7": "A passed inspection in 12 months", "LR-8": "The fee",
               "LR-9": "The premises"}
FOOD = "food business licence"
KINDS = (FOOD, "general trading licence", "light industrial licence")
ID_DOC = "proof of identity of the owner"
LEASE = "lease or title"
INSURANCE = "public liability insurance"
HYGIENE = "food hygiene certificate of the person in charge"
PLAN = "floor plan"
WASTE = "waste disposal contract"
FACTS = {  # (the facts every document of the kind gives, the facts it may give besides)
    ID_DOC: (("name", "number", "expiry"), ()),
    LEASE: (("landlord", "tenant", "premises", "use", "area", "expiry"), ("starts",)),
    INSURANCE: (("insured", "policy", "premises", "expiry"), ("starts",)),
    HYGIENE: (("name", "premises", "issued", "expiry"), ()),
    PLAN: (("premises", "room", "total"), ()),
    WASTE: (("customer", "premises", "expiry"), ("starts",)),
}
DATE_FACTS = ("expiry", "starts", "issued")
NUMBER_FACTS = ("area", "room", "total")
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
FILE_KEYS = ("id", "status", "submitted_written_out", "business_id", "business_name", "applicant_resident_id",
             "applicant_name", "licence_kind", "activity", "premises_id", "premises_address", "premises_described",
             "floor_area_sqm", "fee_paid_usd", "documents")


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
    year, month, day = iso.split("-")
    return "%d %s %s" % (int(day), SHORT_MONTHS[int(month) - 1], year)


def figures_in(text):
    """The dates (as 2026-11-12) and the other figures a text holds. Ids are not figures."""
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
    numbers = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    return dates, numbers


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one licence application by its id, for example LAP-5101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the application with the words of its documents, held to the application asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the licence application did not come back as one application. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (file["id"], ", ".join(missing), NOTHING))
    if not file["documents"] or any(not d.get("text") for d in file["documents"]):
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
        return float(str(value).replace(",", ""))
    except ValueError:
        return None


def _form(file):
    """The application form as the records and rules checker is given it."""
    premises = ("%s, %s" % (file["premises_id"], file["premises_address"]) if file["premises_id"] else
                "none named; the applicant means to trade at %s" % (file["premises_described"] or "no place given"))
    return {"id": file["id"], "status": file["status"], "submitted": file["submitted_written_out"],
            "business": "%s %s" % (file["business_id"], file["business_name"] or ""),
            "applicant": "%s %s" % (file["applicant_resident_id"], file["applicant_name"] or ""),
            "kind": file["licence_kind"], "activity": file["activity"], "premises": premises,
            "area": file["floor_area_sqm"], "fee": file["fee_paid_usd"], "says": file.get("applicant_says", "")}


def facts_faults(file, answer):
    """The reader's answer held to the documents' words: the application is the one read; every document is answered
    once with the facts of its kind; every quote is in its document; every value stands in its quote; a date is a date
    and an area a number; every note quotes its document. Gives the facts, the notes, the question for the system's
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
        kind, text = held[did]["document"], held[did]["text"]
        need, may = FACTS.get(kind, ((), ()))
        facts, named = [], []
        for fact in item.get("facts") if isinstance(item.get("facts"), list) else []:
            fact = fact if isinstance(fact, dict) else {}
            name, value, quote = _bare(fact.get("fact")).lower(), fact.get("value"), fact.get("quote") or ""
            if name not in need + may:
                faults.append("%s is not a fact of a %s (%s)" % (name or "a fact with no name", kind, did))
                continue
            if name != "room" and name in named:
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
            facts.append({"fact": name, "value": value if not isinstance(value, str) else _plain(value),
                          "quote": _bare(quote)})
        lacking = [n for n in need if n not in named]
        if lacking:
            faults.append("%s gives no %s" % (did, ", ".join(lacking)))
        docs.append({"document": did, "kind": kind, "facts": facts})
    faults += ["%s is not answered" % did for did in held if did not in seen]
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
        return None, faults
    order = {d["document_id"]: n for n, d in enumerate(file["documents"])}
    docs.sort(key=lambda d: order[d["document"]])
    ends = [{"document_id": d["document"], "expires_on": f["value"]} for d in docs for f in d["facts"]
            if f["fact"] == "expiry" and f["value"]]
    areas = ([{"by": "the application form", "floor_area_sqm": file["floor_area_sqm"]}]
             if file["floor_area_sqm"] is not None else [])
    areas += [{"by": "the stated total of %s" % d["document"], "floor_area_sqm": f["value"]} for d in docs
              for f in d["facts"] if f["fact"] == "total" and f["value"] is not None]
    rooms = [{"document_id": d["document"], "room": _bare(f["quote"].split(":")[0]), "area_sqm": f["value"]}
             for d in docs for f in d["facts"] if f["fact"] == "room" and f["value"] is not None]
    given_to_checker = {"application": _form(file), "documents": docs, "notes": notes}
    message = ("Check licence application %s against the licence rules LR-1 to LR-9. The application form and the facts "
               "read off its documents, each held to the document's words, are in this JSON object:\n%s"
               % (file["id"], json.dumps(given_to_checker, ensure_ascii=False)))
    return {"application_id": file["id"], "documents": docs, "notes": notes, "ask_documents": ends,
            "ask_floor_areas": areas, "ask_rooms": rooms, "message": message}, []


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


def _held_ids(file, figures):
    seen = figures.get("records_read") or {}
    ids = {file["id"], file["business_id"], file["applicant_resident_id"], file["premises_id"]}
    ids |= {d["document_id"] for d in file["documents"]} | set(RULE_TITLES)
    for key in ("business_id", "owner_resident_id", "business_premises_id", "premises_named"):
        ids.add(seen.get(key))
    for key in ("licences", "inspections", "money_owed"):
        ids |= set(seen.get(key) or [])
    ids |= {c.get("reference") for c in seen.get("heritage_consents") or [] if isinstance(c, dict)}
    return {x for x in ids if x}


def _records(file, checked, figures):
    """The text of each record the check may name, by id, so that a figure in a finding can be held to it."""
    out = {}

    def add(ident, value):
        out.setdefault(ident, []).append(json.dumps(value, ensure_ascii=False))

    form = {k: v for k, v in file.items() if k != "documents"}
    add(file["id"], form)
    add(file["id"], figures.get("fees"))
    add(file["id"], figures.get("rooms"))
    for d in checked["documents"]:
        add(d["document"], d["facts"])
    for d in figures.get("documents") or []:
        add(d["document_id"], d)
    for r in figures.get("rooms") or []:
        add(r["document_id"], r)
    for r in (figures.get("fees") or {}).get("readings") or []:
        for ident in re.findall(r"LAD-\d{4}-\d{1,2}", r.get("by", "")):
            add(ident, r)
    for o in figures.get("money_owed") or []:
        add(o["id"], o)
    for c in (figures.get("records_read") or {}).get("heritage_consents") or []:
        if isinstance(c, dict) and c.get("reference"):
            add(c["reference"], c)
    for part in ("revocations", "inspections"):
        for x in (figures.get(part) or {}).get("items") or []:
            add(x["id"], x)
    return out


def _rule_figures(rule, figures):
    """The figures a rule turns on as a whole: the windows, the debts, the documents' dates, the fee table."""
    part = {"LR-1": figures.get("documents"), "LR-5": figures.get("money_owed"), "LR-6": figures.get("revocations"),
            "LR-7": figures.get("inspections"), "LR-8": figures.get("fees")}.get(rule)
    return [json.dumps([figures.get("day_of_the_check"), figures.get("day_of_the_check_iso"), part], ensure_ascii=False)]


def system_marks(file, figures):
    """What the system's figures say of the rules that turn on a date or a fee, with the system's sentences. A rule whose
    standing is not settled by a figure alone is left out."""
    kind = file["licence_kind"]
    out = {}
    late = [d for d in figures.get("documents") or [] if d.get("in_date") is False]
    if kind in KINDS and late:
        out["LR-1"] = ("not met", " ".join(d["sentence"] for d in late))
    past = [o for o in figures.get("money_owed") or [] if o.get("past_due")]
    out["LR-5"] = (("not met", " ".join(o["sentence"] for o in past)) if past else
                   ("met", "No money owed by the business or its owner is past its due date."))
    inside = [x for x in (figures.get("revocations") or {}).get("items") or [] if x.get("inside_the_window")]
    out["LR-6"] = (("not met", " ".join(x["sentence"] for x in inside)) if inside else
                   ("met", "No licence of the owner was revoked inside the window of 24 months."))
    if kind == FOOD and file["premises_id"]:
        passed = [x for x in (figures.get("inspections") or {}).get("items") or []
                  if x.get("inside_the_window") and x.get("outcome") == "passed"]
        out["LR-7"] = (("met", passed[0]["sentence"]) if passed else
                       ("not met", "No passed inspection of %s falls inside the window of 12 months." % file["premises_id"]))
    elif kind in KINDS and kind != FOOD:
        out["LR-7"] = ("met", "LR-7 asks for an inspection only for a food business licence.")
    elif kind not in KINDS:
        out["LR-7"] = ("rules silent", "The rules name no licence kind called %s." % kind)
    fees = figures.get("fees") or {}
    readings = fees.get("readings") or []
    if not fees.get("in_the_fee_table"):
        out["LR-8"] = ("rules silent", fees.get("sentence") or "The fee table names no such licence kind.")
    elif readings:
        said = " ".join(r["sentence"] for r in readings)
        if len({r["fee_usd"] for r in readings}) > 1:
            out["LR-8"] = ("disagree", said)
        else:
            out["LR-8"] = ("met" if readings[0]["fee_usd"] == fees.get("fee_paid_usd") else "not met", said)
    return out


def finding_faults(file, checked, answer, figures):
    """The checker's answer held to the records: the application is the one read; every rule LR-1 to LR-9 is answered
    once; every mark is one of the four; every source is a well formed id the system returned in this run; every quote
    is in its document; every figure and date in a finding stands in its quotes, in a record it names or in the
    system's figures for the rule, and every figure in a question in the run's reads. A mark on a date or fee rule that
    the system's figures contradict is not a fault: the row is marked disagree and says that the reading and the sum
    differ, for the officer. Gives the rows in order and the questions, or None, and the list of faults, each a short
    sentence. It stops nothing on a fault of the answer: the caller decides. Figures for another application stop the
    run: a second reading cannot mend them."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("application_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    try:
        answer = parse_answer(answer, "The check of the rules")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held, texts = _held_ids(file, figures), {d["document_id"]: d["text"] for d in file["documents"]}
    records, sums = _records(file, checked, figures), system_marks(file, figures)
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
            faults.append("%s is not a licence rule" % (rule or "a row with no rule"))
            continue
        if rule in rows:
            faults.append("%s is answered twice" % rule)
            continue
        mark = _bare(item.get("mark")).lower().replace("_", " ")
        finding = _plain(item.get("finding"))
        here = []
        if mark not in MARKS:
            here.append("the mark of %s is %s, which is not one of the four" % (rule, _plain(item.get("mark")) or "empty"))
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
        if not here:
            known = [q["words"] for q in quotes] + _rule_figures(rule, figures)
            for s in sources:
                known += records.get(s, [])
            dates, numbers = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(finding)
            stray = sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)
            if stray:
                here.append("the finding of %s gives %s, found in no quote, record or figure of the row" % (rule, ", ".join(stray)))
        if here:
            faults += here
            rows[rule] = None
            continue
        row = {"rule": "%s %s" % (rule, RULE_TITLES[rule]), "finding": _sentence(finding), "sources": sources,
               "quotes": quotes, "mark": mark}
        if rule in sums and sums[rule][0] != mark:
            row["finding"] = "%s The reading marks %s %s: %s The system's figures give %s: %s" % (
                DIFFER, rule, mark, _sentence(finding), sums[rule][0], _sentence(sums[rule][1]))
            row["mark"], row["differs"] = "disagree", True
        rows[rule] = row
    faults += ["%s is missing" % r for r in RULE_TITLES if r not in rows]
    questions = []
    if isinstance(answer.get("questions"), list):
        everything = figures_in(" ".join(sum(records.values(), [])) + json.dumps(figures) + " ".join(texts.values()))
        for q in answer["questions"]:
            q = _plain(q)
            if not q:
                continue
            d, n = figures_in(q)
            if d - everything[0] or n - everything[1]:
                faults.append("a question for the applicant gives a figure found in no record of the run")
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"rows": [rows[r] for r in RULE_TITLES], "questions": questions}, []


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
    """The message the document reader was handed, word for word, as its agent step gives it."""
    return "Read the documents of licence application %s." % _loaded(file)["id"]


def first_facts_check(file, answer):
    """The first check of the document reader's answer: the whole check of the facts. A fault does not stop the run: it
    is named and handed back to the document reader for a second reading. Gives whether it passed, the faults and that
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
    """The first of the five proposals that holds."""
    marks = [r["mark"] for r in rows]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    not_met = [r["rule"].split()[0] for r in rows if r["mark"] == "not met"]
    if not_met == ["LR-1"]:
        return DOCUMENTS
    return NOT_MET if not_met else ALL_MET


def summary_lines(file, checked, found):
    """At most six lines; the Saved line is written after them once the system has said the draft was saved."""
    rows = found["rows"]
    lines = ["%s: %s %s, applicant %s %s, a %s for the activity: %s; submitted %s; %s." % (
        file["id"], file["business_id"], file["business_name"] or "", file["applicant_resident_id"],
        file["applicant_name"] or "", file["licence_kind"], file["activity"], file["submitted_written_out"], file["status"])]
    where = ("Premises named: %s, %s." % (file["premises_id"], file["premises_address"]) if file["premises_id"] else
             "No premises named; the applicant means to trade at %s." % (file["premises_described"] or "no place given"))
    area = ("the application form gives %s square metres" % file["floor_area_sqm"] if file["floor_area_sqm"] is not None
            else "the application form gives no floor area")
    lines.append("%s %s; the fee paid is USD %s." % (where, area[0].upper() + area[1:], "{:,}".format(file["fee_paid_usd"])))
    open_rules = ["%s %s" % (r["rule"].split()[0], r["mark"]) for r in rows if r["mark"] != "met"]
    lines.append("Rules: " + "; ".join(open_rules) + "; every other rule met." if open_rules else
                 "Every rule is met by the reading and the system's figures.")
    differ = [r["rule"].split()[0] for r in rows if r.get("differs")]
    if differ:
        lines.append("The reading and the sum differ on %s: the licensing officer sees both." % ", ".join(differ))
    if checked["notes"]:
        lines.append("Noted in the documents: " + " ".join('%s: "%s" %s' % (n["document"], n["quote"], n["note"])
                                                             for n in checked["notes"]))
    decides = {ALL_MET: "The licensing officer decides on the application.",
               NOT_MET: "The licensing officer decides on the application with the rules that are not met.",
               DOCUMENTS: "The applicant is asked for the documents; the licensing officer decides once they are in.",
               DISAGREE: "The licensing officer settles which record is right; neither is chosen.",
               SILENT: "The licensing manager decides how an application the rules do not cover is handled."}
    lines.append(decides[proposal(rows)])
    return [_plain(line) for line in lines]


def save_body(file, checked, answer, figures):
    """The arguments of save_licence_application_check: the application's id, which the tool puts in the path, then each
    field of the body by itself. A row's quotes are sent only where there are any. The questions are always
    sent, and the system keeps them only where there are any."""
    file, checked = _loaded(file), _loaded(checked)
    found = check_finding(file, checked, answer, figures)
    rows = []
    for r in found["rows"]:
        row = {"rule": r["rule"], "what_the_application_shows": _cell(r["finding"]), "source": "; ".join(r["sources"]),
               "mark": r["mark"]}
        if r["quotes"]:
            row["quotes"] = r["quotes"]
        rows.append(row)
    body = {"application_id": file["id"], "rows": rows, "proposal": proposal(found["rows"]),
            "summary": "\n".join(summary_lines(file, checked, found)), "drafted_by": AUTHOR,
            "questions_for_the_applicant": found["questions"]}
    return body


def render_reply(file, checked, answer, figures, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, checked, saved = _loaded(file), _loaded(checked), _loaded(saved)
    body = save_body(file, checked, answer, figures)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the check of %s was saved. No reply was written. %s"
                         % (file["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k, [] if k == "questions_for_the_applicant" else None) != v for k, v in kept.items()) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks on the application before relying on any of them." % (file["id"], draft["version"]))
    found = check_finding(file, checked, answer, figures)
    out = ["Summary"] + summary_lines(file, checked, found) + [
        "Saved: version %s of the check is saved as a draft. The application is unchanged." % draft["version"],
        "", HEADING, "", "| # | Rule | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_application_shows"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                          for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["rule"], _cell(shown), _cell(r["source"]), r["mark"]))
    if body.get("questions_for_the_applicant"):
        out += ["", "Questions for the applicant:"] + ["- " + q for q in body["questions_for_the_applicant"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names LAP-5101"                     prints the application id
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
