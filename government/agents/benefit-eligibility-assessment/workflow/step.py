"""Benefit Eligibility Assessment, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the judgment. The evidence reader reads every piece of evidence of the application
and gives the facts of each, with the words they come from. The records and rules checker is given those facts, pulls
the records each rule needs and writes, for each rule EL-1 to EL-9, its finding in words, the mark, the records it rests
on and the words it quotes. Code holds both answers to what was read, and the benefits system works out every month,
sum, age and date.

find_application_id(message)                       the one assistance application id in the message
checked_file(file, asked_for)                      holds the read of the application to the one asked for, or stops
parse_answer(answer, what)                         a model agent's answer as a dict
facts_faults(file, answer)                         the reader's facts held to the documents' words, and the faults
check_facts(file, answer)                          holds the reader's facts to the documents' words; the checker's message
                                                   and the question for the figures
first_facts_check(file, answer)                    the first check of the reader's answer, and the message of its second
                                                   reading
final_facts(file, first, second)                   the checked facts of the first answer where it passed, else the second's
checker_message(checked, figures)                  the message the records and rules checker is handed
finding_faults(file, checked, answer, figures, first)  the checker's finding held to the records, and the faults
check_finding(file, checked, answer, figures)      holds the checker's finding to the records, the quotes and the figures
first_finding_check(file, checked, answer, figures)  the first check of the checker's answer, and the message of its
                                                   second reading
final_finding(file, checked, first, second, figures)  the checker's answer: the first where it passed, else the second
proposal(rows)                                     the one proposal, by the first rule that holds
save_body(file, checked, answer, figures)          the arguments of save_eligibility_assessment
render_reply(file, checked, answer, figures, saved)  the reply

file is what get_assistance_application_file returns with the words of every document, checked what check_facts gives,
figures what work_out_assistance_figures returns and saved what save_eligibility_assessment returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

APPLICATION_ID = r"\bHAA-\d{4}\b"
RECORD_ID = re.compile(r"^(?:HAA-\d{4}|HAE-\d{4}-\d{1,2}|RES-\d{4}|PRM-\d{4}|PAY-\d{4}|EL-[1-9])$")
PREMISES_ID = r"\bPRM-\d+\b"
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Benefit Eligibility Assessment (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft eligibility assessment. For the benefits officer. Not issued."
MET = "for the benefits officer, the rules are met"
EVIDENCE = "back to the applicant for evidence"
NOT_MET = "for the benefits officer, a rule is not met"
DISAGREE = "for the benefits officer, the records disagree"
SILENT = "for the team leader, the rules do not cover it"
MARKS = ("met", "not met", "missing", "disagree", "rules silent", "does not apply")
DIFFER = "The reading and the sum differ."
RULE_TITLES = {"EL-1": "Residence", "EL-2": "Household income", "EL-3": "Savings",
               "EL-4": "No assistance of the same kind in 12 months", "EL-5": "The cap for the kind",
               "EL-6": "Income evidence in date", "EL-7": "Tenancy or ownership", "EL-8": "An applicant under 18",
               "EL-9": "The decision date"}
PAYSLIP = "payslip"
BANK = "bank statement"
TENANCY = "tenancy agreement"
IDENTITY = "identity card"
SCHOOL = "school enrolment letter"
GUARDIAN_LETTER = "letter of the guardian"
FORMS = {"payslip": PAYSLIP, "payslip of the guardian": PAYSLIP, "bank statement": BANK, "tenancy agreement": TENANCY,
         "identity card": IDENTITY, "school enrolment letter": SCHOOL, "letter of the guardian": GUARDIAN_LETTER}
FACTS = {  # (the facts every document of the form gives, the facts it may give besides)
    PAYSLIP: (("employer", "employee", "paid", "net"), ("gross", "period")),
    BANK: (("holder", "ends", "balance"), ("account", "credit")),
    TENANCY: (("landlord", "tenant", "home", "starts", "rent"), ()),
    IDENTITY: (("name", "number", "born", "expiry"), ()),
    SCHOOL: (("pupil", "address", "dated"), ()),
    GUARDIAN_LETTER: (("guardian", "child", "dated", "signed"), ()),
}
REPEATED = ("tenant", "account", "credit")
DATE_FACTS = ("paid", "ends", "starts", "born", "expiry", "dated")
NUMBER_FACTS = ("gross", "net", "balance", "account", "credit", "rent")
DATED_BY = {PAYSLIP: "paid", BANK: "ends", TENANCY: "starts", SCHOOL: "dated", GUARDIAN_LETTER: "dated"}
TENANCY_KIND = "tenancy or ownership evidence"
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
             "savings_usd", "kind_in_words", "reason", "amount_applied_for", "amount_awarded", "guardian",
             "residence_claimed_written_out", "applicant_says", "documents")


FIGURES_HANDED = ("The system's figures for these facts are in this JSON object. They are the system's figures: use "
                  "them as they stand and ask the system for no other figures.")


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


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one assistance application by its id, for example HAA-7101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the application with the words of its evidence, held to the application asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the assistance application did not come back as one application. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the assessment is written from. %s"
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
    household = file["household"] or {}
    members = ["%s, %s" % (m.get("resident_id") or m.get("described") or "a member", m.get("relationship") or "member")
               for m in household.get("members") or []]
    guardian = file["guardian"] or {}
    return {"id": file["id"], "status": file["status"], "applied": file["applied_written_out"],
            "applicant": file["applicant_resident_id"], "household": "a household of %s: %s" % (
                household.get("size") or len(members), "; ".join(members) or "no member named"),
            "income": "USD {:,.2f} a month".format(file["income_per_month_usd"]),
            "savings": "USD {:,.2f}".format(file["savings_usd"]), "kind": file["kind_in_words"], "reason": file["reason"],
            "amount": file["amount_applied_for"], "awarded": file["amount_awarded"],
            "guardian": ("%s, %s" % (guardian["resident_id"], "signed the application" if guardian.get("signed") else
                                     "has not signed the application") if guardian.get("resident_id") else "none named"),
            "residence": ("since %s, as the applicant gives it" % file["residence_claimed_written_out"]
                          if file["residence_claimed_written_out"] else "no date given"),
            "says": file["applicant_says"] or ""}


def facts_faults(file, answer):
    """The reader's answer held to the documents' words: the application is the one read; every document is answered
    once with the facts of its form; every quote is in its document; every value stands in its quote; a date is a date
    and an amount a number; every note quotes its document. Gives the facts, the notes, the question for the system's
    figures and the message for the records and rules checker, or None, and the list of faults, each a short sentence.
    It stops nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The reading of the evidence")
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
        form, text = FORMS.get(held[did]["document"], held[did]["document"]), held[did]["text"]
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
            facts.append({"fact": name, "value": value if not isinstance(value, str) else _plain(value),
                          "quote": _bare(quote)})
        lacking = [n for n in need if n not in named]
        if lacking:
            faults.append("%s gives no %s" % (did, ", ".join(lacking)))
        docs.append({"document": did, "title": held[did]["document"], "kind": held[did]["kind"], "facts": facts})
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

    def values(doc, name):
        return [f["value"] for f in doc["facts"] if f["fact"] == name and f["value"] is not None]

    evidence, residence, incomes, savings = [], [], [], []
    for d in docs:
        form = FORMS.get(d["title"], d["title"])
        dated = values(d, DATED_BY.get(form, ""))
        if dated:
            evidence.append({"document_id": d["document"], "dated": dated[0]})
        if form == TENANCY and dated:
            residence.append({"by": "the start of the tenancy %s" % d["document"], "since": dated[0]})
        if form == PAYSLIP:
            incomes += [{"by": "the net pay on %s" % d["document"], "income_per_month_usd": x} for x in values(d, "net")]
        if form == BANK:
            credits = values(d, "credit")
            if credits:
                incomes.append({"by": "the payments in on %s, over its statement period" % d["document"],
                                "income_per_month_usd": round(sum(credits), 2)})
            for balance in values(d, "balance"):
                savings.append({"by": "the closing balance on %s" % d["document"], "savings_usd": balance})
                if values(d, "account"):
                    savings.append({"by": "the closing balance and the other accounts on %s" % d["document"],
                                    "savings_usd": round(balance + sum(values(d, "account")), 2)})
    given_to_checker = {"application": _form(file), "documents": docs, "notes": notes}
    message = ("Assess assistance application %s against the eligibility rules EL-1 to EL-9. The application form and "
               "the facts read off its evidence, each held to the document's words, are in this JSON object:\n%s"
               % (file["id"], json.dumps(given_to_checker, ensure_ascii=False)))
    return {"application_id": file["id"], "documents": docs, "notes": notes, "ask_evidence": evidence,
            "ask_residence": residence, "ask_incomes": incomes, "ask_savings": savings, "message": message}, []


def check_facts(file, answer, again=False):
    """The reader's answer held to the documents' words, strictly. Any fault stops the run before anything is saved,
    with one sentence that names each fault. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = facts_faults(file, answer)
    if faults:
        raise SystemExit("The reading of the evidence of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def checker_message(checked, figures=None):
    """The message the records and rules checker is handed: the application form and the facts that were held, then the system's
    figures for those facts, as the system gave them, so that the checker works from the same figures as the check."""
    checked, figures = _loaded(checked), _loaded(figures) if figures else None
    if not isinstance(checked, dict) or not checked.get("message"):
        raise SystemExit("The facts of the evidence were not handed on. %s" % NOTHING)
    if not isinstance(figures, dict):
        return checked["message"]
    return "%s\n\n%s\n%s" % (checked["message"], FIGURES_HANDED, json.dumps(figures))


def _household(figures):
    return [m for m in (figures.get("records_read") or {}).get("household") or [] if isinstance(m, dict)]


def _held_ids(file, figures):
    seen = figures.get("records_read") or {}
    ids = {file["id"], file["applicant_resident_id"], (file["guardian"] or {}).get("resident_id"), seen.get("guardian_resident_id")}
    ids |= {d["document_id"] for d in file["documents"]} | set(RULE_TITLES)
    ids |= {m.get("resident_id") for m in _household(figures)} | {m.get("premises_id") for m in _household(figures)}
    ids |= set(seen.get("payments") or []) | {p.get("id") for p in (figures.get("payments") or {}).get("items") or []}
    ids |= {(seen.get("applicant") or {}).get("premises_id"), (seen.get("premises") or {}).get("id")}
    return {x for x in ids if x}


def _records(file, checked, figures):
    """The text of each record the assessment may name, by id, so that a figure in a finding can be held to it."""
    out = {}

    def add(ident, value):
        if ident:
            out.setdefault(ident, []).append(json.dumps(value, ensure_ascii=False))

    seen = figures.get("records_read") or {}
    form = {k: v for k, v in file.items() if k != "documents"}
    add(file["id"], form)
    for part in ("cap", "decision"):
        add(file["id"], figures.get(part))
    for part in ("residence", "income", "savings"):
        for r in (figures.get(part) or {}).get("readings") or []:
            if r.get("of") != "registry":
                add(file["id"], r)
            for ident in re.findall(r"HAE-\d{4}-\d{1,2}", r.get("by", "")):
                add(ident, r)
            if r.get("of") == "registry":
                add(file["applicant_resident_id"], r)
    for d in checked["documents"]:
        add(d["document"], d["facts"])
    for e in (figures.get("evidence") or {}).get("items") or []:
        add(e["document_id"], e)
    add(file["applicant_resident_id"], seen.get("applicant"))
    add(file["applicant_resident_id"], figures.get("applicant"))
    for m in _household(figures):
        add(m.get("resident_id"), m)
        add(m.get("premises_id"), m)
    premises = seen.get("premises") or {}
    add(premises.get("id"), premises)
    for p in (figures.get("payments") or {}).get("items") or []:
        add(p["id"], p)
    return out


def _rule_figures(rule, figures):
    """The figures a rule turns on as a whole: the readings, the payments, the cap, the evidence, the age, the date."""
    part = {"EL-1": figures.get("residence"), "EL-2": figures.get("income"), "EL-3": figures.get("savings"),
            "EL-4": figures.get("payments"), "EL-5": figures.get("cap"), "EL-6": figures.get("evidence"),
            "EL-7": figures.get("evidence"), "EL-8": figures.get("applicant"), "EL-9": figures.get("decision")}.get(rule)
    return [json.dumps([figures.get("day_of_the_check"), figures.get("day_of_the_check_iso"),
                        figures.get("application_date"), figures.get("application_date_written_out"), part],
                       ensure_ascii=False)]


def system_marks(file, figures):
    """For each rule, the marks the system's figures leave open, with the system's sentences. A mark outside them is a
    reading the sums contradict."""
    readings = (figures.get("residence") or {}).get("readings") or []
    registry = next((r for r in readings if r.get("of") == "registry"), {})
    claim = next((r for r in readings if r.get("of") == "application"), {})
    said = " ".join(r["sentence"] for r in readings if r.get("of") in ("registry", "application"))
    if registry.get("whole_months") is None:
        el1 = ({"missing"}, said)
    elif registry.get("at_least_6"):
        el1 = ({"met", "disagree"}, said)
    elif claim.get("at_least_6"):
        el1 = ({"disagree"}, said)
    else:
        el1 = ({"not met", "disagree"}, said)
    income = ((figures.get("income") or {}).get("readings") or [{}])[0]
    savings = ((figures.get("savings") or {}).get("readings") or [{}])[0]
    pays = (figures.get("payments") or {}).get("items") or []
    same = [p for p in pays if p.get("same_kind") and p.get("inside_the_12_months")]
    cap = figures.get("cap") or {}
    items = (figures.get("evidence") or {}).get("items") or []
    in_date = [e for e in items if e.get("income_evidence") and e.get("on_or_after_the_earliest_date")]
    applicant = figures.get("applicant") or {}
    out = {
        "EL-1": el1,
        "EL-2": ({"met", "disagree"} if income.get("at_or_below_the_threshold") else {"not met", "disagree"},
                 income.get("sentence", "")),
        "EL-3": ({"met", "disagree"} if savings.get("below_the_limit") else {"not met", "disagree"},
                 savings.get("sentence", "")),
        "EL-4": (({"not met"}, " ".join(p["sentence"] for p in same)) if same else
                 ({"met"}, "No payment of the same kind to the household falls inside the 12 months.")),
        "EL-5": ({"rules silent"} if cap.get("cap_usd") is None else {"met"} if cap.get("within_the_cap") else {"not met"},
                 cap.get("sentence", "")),
        "EL-6": (({"met", "missing"}, " ".join(e["sentence"] for e in in_date)) if in_date else
                 ({"missing"}, "No income evidence is dated on or after %s, the earliest date income evidence may carry."
                  % (figures.get("evidence") or {}).get("earliest_income_date_written_out", ""))),
        "EL-8": ((set(MARKS) - {"does not apply"}, applicant.get("sentence", "")) if applicant.get("under_18") else
                 ({"does not apply"}, applicant.get("sentence", ""))),
        "EL-9": ({"met"}, (figures.get("decision") or {}).get("sentence", "")),
    }
    if not any(d.get("kind") == TENANCY_KIND for d in file["documents"]):
        out["EL-7"] = ({"missing"}, "No tenancy or ownership evidence is held.")
    return out


def finding_faults(file, checked, answer, figures, first=False):
    """The checker's answer held to the records: the application is the one read; every rule EL-1 to EL-9 is answered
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
        answer = parse_answer(answer, "The assessment of the rules")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held, texts = _held_ids(file, figures), {d["document_id"]: d["text"] for d in file["documents"]}
    records, sums = _records(file, checked, figures), system_marks(file, figures)
    name = _plain(((figures.get("records_read") or {}).get("applicant") or {}).get("name")).lower()
    faults, rows = [], {}
    if _bare(answer.get("application")).upper() != file["id"]:
        faults.append("the assessment is for %s, not %s" % (_plain(answer.get("application")) or "no application", file["id"]))
    given = answer.get("rules")
    if not isinstance(given, list):
        faults.append("the assessment must give the rules as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        rule = _bare(item.get("rule")).upper()
        if rule not in RULE_TITLES:
            faults.append("%s is not an eligibility rule" % (rule or "a row with no rule"))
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
            elif not (name and name in _bare(q["words"]).lower()):
                # a quote that holds the applicant's name is checked like any other and then left out of the row
                quotes.append({"source": did, "words": _bare(q["words"])})
        if name and name in finding.lower():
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
        in_date = {str(e.get("document_id")) for e in (figures.get("evidence") or {}).get("items") or []
                   if e.get("income_evidence") and e.get("on_or_after_the_earliest_date")}
        unsupported = (rule == "EL-6" and mark == "missing" and "met" in sums.get(rule, ({},))[0]
                       and not any(q["source"] in in_date for q in quotes))
        if not here and unsupported and first:
            here.append("EL-6 is marked missing, but the system's figures hold income evidence in date: %s Mark EL-6 met, with that document as "
                        "its source and no quote, unless that document names a person other than the applicant as the one paid: then quote those words of it" % _sentence(sums[rule][1]))
        if here:
            faults += here
            rows[rule] = None
            continue
        row = {"rule": "%s %s" % (rule, RULE_TITLES[rule]), "finding": _sentence(finding), "sources": sources,
               "quotes": quotes, "mark": mark}
        if rule in sums and (mark not in sums[rule][0] or unsupported):
            row["finding"] = "%s The reading marks %s %s: %s The system's figures give %s: %s" % (
                DIFFER, rule, mark, _sentence(finding),
                "met" if unsupported else " or ".join(m for m in MARKS if m in sums[rule][0]),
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
        raise SystemExit("The assessment of the rules of %s was refused%s, so nothing was saved: %s."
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
    return "Read the evidence of assistance application %s." % _loaded(file)["id"]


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
    _, faults = finding_faults(file, checked, answer, figures, first=True)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_message(checked, figures), answer, faults)}


def final_finding(file, checked, first, second, figures):
    """The checker's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = finding_faults(file, checked, first, figures, first=True)
    if not faults:
        return parse_answer(first, "The assessment of the rules")
    check_finding(file, checked, second, figures, again=True)
    return parse_answer(second, "The assessment of the rules")


def proposal(rows):
    """The first of the five proposals that holds. A row marked does not apply or recorded changes none."""
    marks = {r["mark"] for r in rows}
    for mark, said in (("rules silent", SILENT), ("disagree", DISAGREE), ("missing", EVIDENCE), ("not met", NOT_MET)):
        if mark in marks:
            return said
    return MET


def _flagged(figures):
    """Each household member the registry flags as vulnerable, as the system's figures read them."""
    return [m for m in _household(figures) if m.get("vulnerability_flag") and m.get("resident_id")]


def summary_lines(file, found, figures):
    """At most six lines; the Saved line is written after them once the system has said the draft was saved. The
    applicant is named by the resident's id only."""
    rows = found["rows"]
    household = file["household"] or {}
    size = household.get("size") or len(household.get("members") or [])
    lines = ["%s from %s: %s, %s, applied %s, a household of %s; %s." % (
        file["id"], file["applicant_resident_id"], file["kind_in_words"], file["reason"], file["applied_written_out"],
        size, file["status"]),
        "Amount applied for: %s. Amount awarded: %s." % (file["amount_applied_for"], file["amount_awarded"])]
    open_rules = ["%s %s" % (r["rule"].split()[0], r["mark"]) for r in rows if r["mark"] not in ("met", "does not apply")]
    due = "The decision is due by %s." % (figures.get("decision") or {}).get("due_written_out", "")
    lines.append(("Rules: " + "; ".join(open_rules) + "; every other rule met or does not apply. " if open_rules else
                  "Every rule is met or does not apply, by the reading and the system's figures. ") + due)
    differ = [r["rule"].split()[0] for r in rows if r.get("differs")]
    if differ:
        lines.append("The reading and the sum differ on %s: the benefits officer sees both." % ", ".join(differ))
    flagged = _flagged(figures)
    if flagged:
        lines.append(" ".join(_sentence(m["sentence"]) for m in flagged))
    decides = {MET: "The benefits officer decides the application and any amount.",
               EVIDENCE: "The applicant is asked for the evidence; the benefits officer decides once it is in.",
               NOT_MET: "The benefits officer decides the application with the rule that is not met.",
               DISAGREE: "The benefits officer settles which record is right; neither is chosen.",
               SILENT: "The team leader decides how a case the rules do not cover is handled."}
    lines.append(decides[proposal(rows)])
    return [_plain(line) for line in lines]


def save_body(file, checked, answer, figures):
    """The arguments of save_eligibility_assessment: the application's id, which the tool puts in the path, then each
    field of the body by itself. The rows are the amount applied for, a row of its own for each household member with
    the registry's vulnerability flag, then the rules EL-1 to EL-9. A row's quotes are sent only where there are any."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    found = check_finding(file, checked, answer, figures)
    rows = [{"rule": "Amount applied for", "what_the_application_shows": _cell("%s, %s, %s. Amount awarded: %s." % (
        file["amount_applied_for"], file["kind_in_words"], file["reason"], file["amount_awarded"])),
        "source": file["id"], "mark": "recorded"}]
    for m in _flagged(figures):
        rows.append({"rule": "Vulnerable household member", "what_the_application_shows": _cell(_sentence(m["sentence"])),
                     "source": m["resident_id"], "mark": "recorded"})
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
        raise SystemExit("The benefits system did not say that the assessment of %s was saved. No reply was written. %s"
                         % (file["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved assessment of %s, version %s, does not hold the assessment that was built. No reply "
                         "was written. Read the assessments on the application before relying on any of them."
                         % (file["id"], draft["version"]))
    found = check_finding(file, checked, answer, figures)
    out = ["Summary"] + summary_lines(file, found, figures) + [
        "Saved: version %s of the assessment is saved as a draft. The application is unchanged and nothing was awarded."
        % draft["version"], "", HEADING, "", "| # | Rule | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_application_shows"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                          for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["rule"], _cell(shown), _cell(r["source"]), r["mark"]))
    if body["questions_for_the_applicant"]:
        out += ["", "Questions for the applicant"] + body["questions_for_the_applicant"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names HAA-7101"                     prints the application id
    # py step.py file.json reading.json                               prints what check_facts gives
    # py step.py file.json checked.json assessment.json figures.json  prints the arguments of the save
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_facts(checked_file(json.load(open(args[0], encoding="utf-8"))),
                                     json.load(open(args[1], encoding="utf-8"))), indent=1))
    elif len(args) == 4 and args[0].endswith(".json"):
        loaded = [json.load(open(a, encoding="utf-8")) for a in args]
        print(json.dumps(save_body(checked_file(loaded[0]), *loaded[1:]), indent=1))
    else:
        print(find_application_id(" ".join(args)))
