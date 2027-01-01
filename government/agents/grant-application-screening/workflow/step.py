"""Grant Application Screening, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the judgment. The document reader reads every document of the application and gives
the facts of each, with the words they come from. The criteria checker is given those facts, pulls the records each
criterion needs and writes, for each criterion GC-1 to GC-9, its finding in words, the mark, the records it rests on and
the words it quotes. Code holds both answers to what was read, and the grants system works out every sum, share, date
and day.

find_application_id(message)                       the one grant application id in the message
checked_file(file, asked_for)                      holds the read of the application to the one asked for, or stops
parse_answer(answer, what)                         a model agent's answer as a dict
facts_faults(file, answer)                         the reader's facts held to the documents' words, and the faults
check_facts(file, answer)                          holds the reader's facts to the documents' words; the checker's message
                                                   and the question for the figures
first_facts_check(file, answer)                    the first check of the reader's answer, and the message of its second
                                                   reading
final_facts(file, first, second)                   the checked facts of the first answer where it passed, else the second's
checker_message(checked, figures)                  the message the criteria checker is handed
finding_faults(file, checked, answer, figures)     the checker's finding held to the records, and the faults
check_finding(file, checked, answer, figures)      holds the checker's finding to the records, the quotes and the figures
first_finding_check(file, checked, answer, figures)  the first check of the checker's answer, and the message of its
                                                   second reading
final_finding(file, checked, first, second, figures)  the checker's answer: the first where it passed, else the second
proposal(rows)                                     the one proposal, by the first rule that holds
save_body(file, checked, answer, figures)          the arguments of save_grant_screening
render_reply(file, checked, answer, figures, saved)  the reply

file is what get_grant_application_file returns with the words of every document, checked what check_facts gives,
figures what work_out_grant_figures returns and saved what save_grant_screening returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

APPLICATION_ID = r"\bGAP-\d{4}\b"
RECORD_ID = re.compile(r"^(?:GAP-\d{4}|GAD-\d{4}-\d{1,2}|GRD-\d{2}|BUS-\d{4}|RES-\d{4}|PRM-\d{4}|OWE-\d{4}|GRP-\d{4}"
                       r"|DEC-\d{3}|STF-\d{3}|GC-[1-9])$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Grant Application Screening (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft grant screening. For the grants panel secretary. Not issued."
ALL_MET = "for the grants panel, every criterion met"
NOT_MET = "for the grants panel, a criterion not met"
BUDGET = "back to the applicant, the budget does not add up"
DISAGREE = "for the grants panel secretary, the records disagree"
SILENT = "for the grants manager, the criteria do not cover it"
NEVER_COUNTS = "This criterion never counts against the applicant: it changes who decides."
MARKS = ("met", "not met", "disagree", "rules silent")
DECLARED_MARKS = ("met", "keep off the panel", "recorded")
DIFFER = "The reading and the sum differ."
CRITERIA_TITLES = {"GC-1": "Legal form", "GC-2": "Project sites", "GC-3": "Amount and cap", "GC-4": "Match funding",
                   "GC-5": "Budget", "GC-6": "Planned dates", "GC-7": "Grant reports", "GC-8": "Money owed",
                   "GC-9": "Declared interests"}
PROPOSAL_DOC = "project proposal"
BUDGET_DOC = "budget"
MATCH_DOC = "match funding letter"
FACTS = {  # (the facts every document of the kind gives, the facts it may give besides)
    PROPOSAL_DOC: (("title", "applicant", "activity", "site", "start", "end"), ("for",)),
    BUDGET_DOC: (("line", "total"), ()),
    MATCH_DOC: (("funder", "applicant", "amount"), ("condition",)),
    "governing document": (("name", "form", "objects"), ()),
    "accounts summary": (("name", "ends", "income", "expenditure", "reserves"), ()),
}
REPEATED = ("site", "line")
DATE_FACTS = ("start", "end", "ends")
NUMBER_FACTS = ("line", "total", "amount", "income", "expenditure", "reserves")
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
FILE_KEYS = ("id", "round_id", "status", "applicant_id", "applicant_name", "title", "description", "project_sites",
             "planned_dates", "project_cost_usd", "amount_applied_for_usd", "match_funding", "budget_lines",
             "amount_awarded_usd", "submitted_written_out", "documents")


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


def _usd(amount):
    return "USD {:,.2f}".format(float(amount))


def read_date(text):
    """1 March 2027, 1 Mar 2027 or 2027-03-01 as 2027-03-01; None when it is not a date."""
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
    """The dates (as 2027-03-01) and the other figures a text holds. Ids are not figures."""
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
        raise SystemExit("The message must name one grant application by its id, for example GAP-8101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the application with the words of its documents, held to the application asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the grant application did not come back as one application. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the screening is written from. %s" % (file["id"], ", ".join(missing), NOTHING))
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
        return float(str(value).replace(",", "").replace("USD", "").strip())
    except ValueError:
        return None


def _form(file):
    """The application form as the criteria checker is given it."""
    return {"id": file["id"], "round": file["round_id"], "status": file["status"],
            "submitted": file["submitted_written_out"],
            "applicant": "%s %s" % (file["applicant_id"], file["applicant_name"] or ""), "title": file["title"],
            "description": file["description"],
            "sites": ["%s, %s, %s" % (s["premises_id"], s.get("address") or "not held by the registry",
                                      s.get("district") or "no district") for s in file["project_sites"]],
            "dates": "%s to %s" % (_written(file["planned_dates"]["start"]), _written(file["planned_dates"]["end"])),
            "cost": _usd(file["project_cost_usd"]), "applied": _usd(file["amount_applied_for_usd"]),
            "match": ["%s, %s" % (m["source"], _usd(m["amount_usd"])) for m in file["match_funding"]],
            "lines": ["%s, %s" % (x["line"], _usd(x["amount_usd"])) for x in file["budget_lines"]]}


def facts_faults(file, answer):
    """The reader's answer held to the documents' words: the application is the one read; every document is answered
    once with the facts of its kind; every quote is in its document; every value stands in its quote; a date is a date
    and an amount a number; every note quotes its document. Gives the facts, the notes, the question for the system's
    figures and the message for the criteria checker, or None, and the list of faults, each a short sentence. It stops
    nothing: the caller decides."""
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

    def values(d, name):
        return [f for f in d["facts"] if f["fact"] == name and f["value"] is not None]

    lines = [{"document_id": d["document"], "line": _bare(f["quote"].split(":")[0]), "amount_usd": f["value"]}
             for d in docs if d["kind"] == BUDGET_DOC for f in values(d, "line")]
    totals = [{"document_id": d["document"], "total_usd": f["value"]}
              for d in docs if d["kind"] == BUDGET_DOC for f in values(d, "total")]
    match = [{"document_id": d["document"], "amount_usd": f["value"]}
             for d in docs if d["kind"] == MATCH_DOC for f in values(d, "amount")]
    dates = [{"by": "the project proposal %s" % d["document"], "start": values(d, "start")[0]["value"],
              "end": values(d, "end")[0]["value"]}
             for d in docs if d["kind"] == PROPOSAL_DOC and values(d, "start") and values(d, "end")]
    given_to_checker = {"application": _form(file), "documents": docs, "notes": notes}
    message = ("Screen grant application %s against the fund criteria GC-1 to GC-9. The application form and the facts "
               "read off its documents, each held to the document's words, are in this JSON object:\n%s"
               % (file["id"], json.dumps(given_to_checker, ensure_ascii=False)))
    return {"application_id": file["id"], "documents": docs, "notes": notes, "ask_budget_lines": lines,
            "ask_stated_totals": totals, "ask_match": match, "ask_planned_dates": dates, "message": message}, []


def check_facts(file, answer, again=False):
    """The reader's answer held to the documents' words, strictly. Any fault stops the run before anything is saved,
    with one sentence that names each fault. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = facts_faults(file, answer)
    if faults:
        raise SystemExit("The reading of the documents of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def checker_message(checked, figures=None):
    """The message the criteria checker is handed: the application form and the facts that were held, then the system's
    figures for those facts, as the system gave them, so that the checker works from the same figures as the check."""
    checked, figures = _loaded(checked), _loaded(figures) if figures else None
    if not isinstance(checked, dict) or not checked.get("message"):
        raise SystemExit("The facts of the documents were not handed on. %s" % NOTHING)
    if not isinstance(figures, dict):
        return checked["message"]
    return "%s\n\n%s\n%s" % (checked["message"], FIGURES_HANDED, json.dumps(figures))


def _declarations(figures):
    return (figures.get("records_read") or {}).get("interest_declarations") or []


def _held_ids(file, figures):
    seen = figures.get("records_read") or {}
    ids = {file["id"], file["applicant_id"], file["round_id"], figures.get("round_id")}
    ids |= {d["document_id"] for d in file["documents"]} | set(CRITERIA_TITLES)
    ids |= {s["premises_id"] for s in file["project_sites"]} | {s.get("premises_id") for s in seen.get("project_sites") or []}
    ids |= {seen.get("applicant_id"), seen.get("owner_resident_id"), seen.get("secretary")}
    for key in ("beneficial_owner_ids", "earlier_grants", "reports", "money_owed", "panel"):
        ids |= set(seen.get(key) or [])
    for x in _declarations(figures):
        ids |= {x.get("declaration_id"), x.get("staff_id")}
    return {x for x in ids if x}


def _records(file, checked, figures):
    """The text of each record the screening may name, by id, so that a figure in a finding can be held to it."""
    out = {}

    def add(ident, value):
        if ident:
            out.setdefault(ident, []).append(json.dumps(value, ensure_ascii=False))

    seen = figures.get("records_read") or {}
    add(file["id"], {k: v for k, v in file.items() if k != "documents"})
    for part in ("amount", "match", "budget", "dates"):
        add(file["id"], figures.get(part))
        add(figures.get("round_id"), figures.get(part))
    add(file["round_id"], {k: seen.get(k) for k in ("panel", "secretary", "admitted_applicant_types",
                                                    "excluded_applicant_types")})
    add(file["applicant_id"], {k: seen.get(k) for k in ("applicant_id", "applicant_name", "legal_form")})
    for d in checked["documents"]:
        add(d["document"], d["facts"])
    for r in (figures.get("budget") or {}).get("readings") or []:
        add(r.get("by"), r)
    for a in (figures.get("dates") or {}).get("accounts") or []:
        for ident in re.findall(r"GAD-\d{4}-\d{1,2}", a.get("by", "")):
            add(ident, [a, figures.get("dates", {}).get("window_written_out")])
    for x in (figures.get("match") or {}).get("letters") or []:
        add(x["document_id"], figures.get("match"))
    for s in seen.get("project_sites") or []:
        add(s.get("premises_id"), s)
    for r in figures.get("reports") or []:
        add(r["id"], r)
        add(r.get("grant_application_id"), r)
    for o in figures.get("money_owed") or []:
        add(o["id"], o)
    for x in _declarations(figures):
        add(x.get("declaration_id"), x)
        add(x.get("staff_id"), x)
    return out


def _criterion_figures(criterion, figures):
    """The figures a criterion turns on as a whole: the cap, the share, the budget, the dates, the reports, the debts."""
    seen = figures.get("records_read") or {}
    part = {"GC-1": [seen.get("legal_form"), seen.get("admitted_applicant_types"), seen.get("excluded_applicant_types")],
            "GC-2": seen.get("project_sites"), "GC-3": figures.get("amount"), "GC-4": figures.get("match"),
            "GC-5": figures.get("budget"), "GC-6": figures.get("dates"), "GC-7": figures.get("reports"),
            "GC-8": figures.get("money_owed"), "GC-9": _declarations(figures)}.get(criterion)
    return [json.dumps([figures.get("day_of_the_screening"), figures.get("day_of_the_screening_iso"), part],
                       ensure_ascii=False)]


def system_marks(file, figures):
    """What the system's figures say of the criteria that turn on a sum, a share, a date or a day, with the system's
    sentences. A criterion whose standing is not settled by a figure alone is left out."""
    out = {}
    amount = figures.get("amount") or {}
    if amount:
        out["GC-3"] = ("met" if amount.get("within_the_cap") else "not met", amount.get("sentence", ""))
    match = figures.get("match") or {}
    if match:
        out["GC-4"] = ("met" if match.get("reaches_the_minimum") else "not met", match.get("sentence", ""))
    budget = figures.get("budget") or {}
    if budget.get("readings"):
        out["GC-5"] = ("met" if budget.get("adds_up") else "not met", " ".join(r["sentence"] for r in budget["readings"]))
    dates = figures.get("dates") or {}
    if dates.get("standing"):
        out["GC-6"] = ({"inside": "met", "outside": "not met"}.get(dates["standing"], "disagree"), dates.get("sentence", ""))
    overdue = [r for r in figures.get("reports") or [] if r.get("overdue")]
    out["GC-7"] = (("not met", " ".join(r["sentence"] for r in overdue)) if overdue else
                   ("met", "No grant report owed by %s is overdue." % file["applicant_id"]))
    past = [o for o in figures.get("money_owed") or [] if o.get("past_due")]
    out["GC-8"] = (("not met", " ".join(o["sentence"] for o in past)) if past else
                   ("met", "No money owed by %s or its owner is past its due date." % file["applicant_id"]))
    return out


def _letter_quoted(quotes, checked):
    letters = {d["document"] for d in checked["documents"] if d["kind"] == MATCH_DOC}
    return any(q["source"] in letters for q in quotes)


def finding_faults(file, checked, answer, figures):
    """The checker's answer held to the records: the application is the one read; every criterion GC-1 to GC-8 is
    answered once and GC-9 once for each declaration that names the applicant (once, marked met, where none does);
    every mark is one on the list; every source is a well formed id the system returned in this run; every quote is in
    its document; every figure and date in a finding stands in its quotes, in a record it names or in the system's
    figures for the criterion, and every figure in a question in the run's reads; no finding names an owner of the
    applicant. A mark on a sum, share, date or day that the system's figures contradict is not a fault: the row is
    marked disagree and says that the reading and the sum differ, for the grants panel secretary. Match funding marked
    not met where the share reaches the minimum stands when the row quotes the match funding letter. Gives the rows
    in order and the questions, or None, and the list of faults, each a short sentence. It stops nothing on a fault of
    the answer: the caller decides. Figures for another application stop the run: a second reading cannot mend them."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("application_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    try:
        answer = parse_answer(answer, "The screening")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held, texts = _held_ids(file, figures), {d["document_id"]: d["text"] for d in file["documents"]}
    records, sums = _records(file, checked, figures), system_marks(file, figures)
    owners = [n for n in (figures.get("records_read") or {}).get("owner_names") or [] if n]
    declared = {x["declaration_id"]: x for x in _declarations(figures)}
    faults, rows, nine = [], {}, []
    if _bare(answer.get("application")).upper() != file["id"]:
        faults.append("the screening is for %s, not %s" % (_plain(answer.get("application")) or "no application", file["id"]))
    given = answer.get("criteria")
    if not isinstance(given, list):
        faults.append("the screening must give the criteria as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        criterion = _bare(item.get("criterion")).upper()
        if criterion not in CRITERIA_TITLES:
            faults.append("%s is not a fund criterion" % (criterion or "a row with no criterion"))
            continue
        if criterion != "GC-9" and criterion in rows:
            faults.append("%s is answered twice" % criterion)
            continue
        mark = _bare(item.get("mark")).lower().replace("_", " ")
        finding = _plain(item.get("finding"))
        here = []
        allowed = DECLARED_MARKS if criterion == "GC-9" else MARKS
        if mark not in allowed:
            here.append("the mark of %s is %s, which is not one of %s" % (criterion, _plain(item.get("mark")) or "empty",
                                                                          ", ".join(allowed)))
        if not finding:
            here.append("%s has no finding" % criterion)
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("%s names no source" % criterion)
        for s in sources:
            if not RECORD_ID.match(s):
                here.append("%s names %s, which is not a well formed id" % (criterion, s))
            elif s not in held:
                here.append("%s names %s, which the system does not hold for this application" % (criterion, s))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            did = _bare(q.get("document")).upper()
            if did not in texts:
                here.append("%s quotes %s, which is not a document of %s" % (criterion, did or "no document", file["id"]))
            elif not _in(q.get("words"), texts[did]):
                here.append("a quote of %s is not in %s" % (criterion, did))
            else:
                quotes.append({"source": did, "words": _bare(q["words"])})
        named = [n for n in owners if n.lower() in finding.lower()]
        if named:
            here.append("the finding of %s names %s, an owner of the applicant" % (criterion, ", ".join(named)))
        if not here:
            known = [q["words"] for q in quotes] + _criterion_figures(criterion, figures)
            for s in sources:
                known += records.get(s, [])
            dates, numbers = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(finding)
            stray = sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)
            if stray:
                here.append("the finding of %s gives %s, found in no quote, record or figure of the row"
                            % (criterion, ", ".join(stray)))
        if here:
            faults += here
            if criterion != "GC-9":
                rows[criterion] = None
            continue
        row = {"criterion": "%s %s" % (criterion, CRITERIA_TITLES[criterion]), "finding": _sentence(finding),
               "sources": sources, "quotes": quotes, "mark": mark}
        if criterion == "GC-9":
            nine.append(row)
            continue
        if criterion in sums and sums[criterion][0] != mark and not (
                criterion == "GC-4" and mark == "not met" and _letter_quoted(quotes, checked)):
            row["finding"] = "%s The reading marks %s %s: %s The system's figures give %s: %s" % (
                DIFFER, criterion, mark, _sentence(finding), sums[criterion][0], _sentence(sums[criterion][1]))
            row["mark"], row["differs"] = "disagree", True
        rows[criterion] = row
    faults += ["%s is missing" % c for c in CRITERIA_TITLES if c != "GC-9" and c not in rows]
    # GC-9: one row for each declaration that names the applicant, or one row marked met where none does
    if not declared:
        if len(nine) != 1 or nine[0]["mark"] != "met":
            faults.append("GC-9 must be one row marked met: no interest declaration names %s, its owner or a beneficial "
                          "owner" % file["applicant_id"])
    else:
        for did, x in declared.items():
            mine = [r for r in nine if did in r["sources"]]
            want = "keep off the panel" if x.get("sits_on_the_round_panel") else "recorded"
            if len(mine) != 1:
                faults.append("%s must have one GC-9 row of its own, and has %d" % (did, len(mine)))
            elif mine[0]["mark"] != want:
                faults.append("the GC-9 row of %s is marked %s, and %s %s on the panel of %s, so it is %s"
                              % (did, mine[0]["mark"], x["staff_id"], "sits" if want != "recorded" else "does not sit",
                                 figures.get("round_id"), want))
        stray = [r for r in nine if not set(r["sources"]) & set(declared)]
        if stray:
            faults.append("a GC-9 row names no declaration of the applicant")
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
    if declared:
        nine.sort(key=lambda r: list(declared).index(next(s for s in r["sources"] if s in declared)))
    return {"rows": [rows[c] for c in CRITERIA_TITLES if c != "GC-9"] + nine, "questions": questions}, []


def check_finding(file, checked, answer, figures, again=False):
    """The checker's answer held to the records, the quotes and the figures, strictly. Any fault stops the run before
    anything is saved, with one sentence that names each fault. again says that the answer is the one of the second
    reading."""
    file = _loaded(file)
    found, faults = finding_faults(file, checked, answer, figures)
    if faults:
        raise SystemExit("The screening of %s was refused%s, so nothing was saved: %s."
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
    return "Read the documents of grant application %s." % _loaded(file)["id"]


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
    """The first check of the criteria checker's answer: the whole check of the finding. A fault does not stop the run:
    it is named and handed back to the checker for a second reading, with the message it was first handed."""
    _, faults = finding_faults(file, checked, answer, figures)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_message(checked, figures), answer, faults)}


def final_finding(file, checked, first, second, figures):
    """The checker's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = finding_faults(file, checked, first, figures)
    if not faults:
        return parse_answer(first, "The screening")
    check_finding(file, checked, second, figures, again=True)
    return parse_answer(second, "The screening")


def proposal(rows):
    """The first of the five proposals that holds. GC-9 and the two amount rows change none."""
    marks = [r["mark"] for r in rows if not r["criterion"].startswith("GC-9")]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    not_met = [r["criterion"].split()[0] for r in rows if r["mark"] == "not met"]
    if not_met == ["GC-5"]:
        return BUDGET
    return NOT_MET if not_met else ALL_MET


def _awarded(file):
    return _usd(file["amount_awarded_usd"]) if file["amount_awarded_usd"] is not None else "none; the grants panel decides"


def summary_lines(file, checked, found, figures):
    """The lines of the summary; the Saved line is written after them once the system has said the draft was saved. The
    applicant is named by its business id and trading name, and no owner of it by name."""
    rows = found["rows"]
    form = (_loaded(figures).get("records_read") or {}).get("legal_form") or "legal form not held"
    lines = ["%s from %s %s, %s: %s, round %s, submitted %s; %s." % (
        file["id"], file["applicant_id"], file["applicant_name"] or "", form, _plain(file["title"]), file["round_id"],
        file["submitted_written_out"], file["status"]),
        "Amount applied for: %s. Amount awarded: %s." % (_usd(file["amount_applied_for_usd"]), _awarded(file))]
    open_rows = ["%s %s" % (r["criterion"].split()[0], r["mark"]) for r in rows
                 if not r["criterion"].startswith("GC-9") and r["mark"] != "met"]
    lines.append("Criteria: " + "; ".join(open_rows) + "; every other criterion met." if open_rows else
                 "GC-1 to GC-8 are all met by the reading and the system's figures.")
    differ = [r["criterion"].split()[0] for r in rows if r.get("differs")]
    if differ:
        lines.append("The reading and the sum differ on %s: the grants panel secretary sees both." % ", ".join(differ))
    if checked["notes"]:
        lines.append("Noted in the documents: " + " ".join('%s: "%s" %s' % (n["document"], n["quote"], n["note"])
                                                             for n in checked["notes"]))
    declared = _declarations(_loaded(figures))
    if declared:
        lines.append("Declared interests: %s. GC-9 never counts against the applicant." % "; ".join(
            "%s %s, %s" % (x["staff_id"], x["staff_name"], "keep off the panel" if x.get("sits_on_the_round_panel")
                           else "recorded") for x in declared))
    decides = {ALL_MET: "The grants panel decides the application and any amount.",
               NOT_MET: "The grants panel decides the application with the criteria that are not met.",
               BUDGET: "The applicant is asked for a budget that adds up; the grants panel decides once it is in.",
               DISAGREE: "The grants panel secretary settles which record is right; neither is chosen.",
               SILENT: "The grants manager decides how an application the criteria do not cover is handled."}
    lines.append(decides[proposal(rows)])
    return [_plain(line) for line in lines]


def save_body(file, checked, answer, figures):
    """The arguments of save_grant_screening: the application's id, which the tool puts in the path, then each field of
    the body by itself. The two amount rows come first, from the application form. A row's quotes are sent only where
    there are any. The questions are always sent, and the system keeps them only where there are any."""
    file, checked = _loaded(file), _loaded(checked)
    found = check_finding(file, checked, answer, figures)
    rows = [{"criterion": "Amount applied for", "what_the_application_shows": _usd(file["amount_applied_for_usd"]),
             "source": file["id"], "mark": "recorded"},
            {"criterion": "Amount awarded", "what_the_application_shows": "Amount awarded: %s." % _awarded(file),
             "source": file["id"], "mark": "recorded"}]
    for r in found["rows"]:
        shows = r["finding"]
        if r["criterion"].startswith("GC-9") and r["mark"] != "met" and NEVER_COUNTS not in shows:
            shows = "%s %s" % (shows, NEVER_COUNTS)
        row = {"criterion": r["criterion"], "what_the_application_shows": _cell(shows), "source": "; ".join(r["sources"]),
               "mark": r["mark"]}
        if r["quotes"]:
            row["quotes"] = r["quotes"]
        rows.append(row)
    return {"application_id": file["id"], "rows": rows, "proposal": proposal(found["rows"]),
            "summary": "\n".join(summary_lines(file, checked, found, figures)), "drafted_by": AUTHOR,
            "questions_for_the_applicant": found["questions"]}


def render_reply(file, checked, answer, figures, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, checked, saved = _loaded(file), _loaded(checked), _loaded(saved)
    body = save_body(file, checked, answer, figures)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The grants system did not say that the screening of %s was saved. No reply was written. %s"
                         % (file["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k, [] if k == "questions_for_the_applicant" else None) != v for k, v in kept.items()) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved screening of %s, version %s, does not hold the screening that was built. No reply was "
                         "written. Read the screenings on the application before relying on any of them."
                         % (file["id"], draft["version"]))
    found = check_finding(file, checked, answer, figures)
    out = ["Summary"] + summary_lines(file, checked, found, figures) + [
        "Saved: version %s of the screening is saved as a draft. The application is unchanged and nothing was awarded."
        % draft["version"], "", HEADING, "", "| # | Criterion | What the application shows | Source | Mark |",
        "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_application_shows"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                          for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["criterion"], _cell(shown), _cell(r["source"]), r["mark"]))
    if body.get("questions_for_the_applicant"):
        out += ["", "Questions for the applicant:"] + ["- " + q for q in body["questions_for_the_applicant"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names GAP-8101"                     prints the application id
    # py step.py file.json reading.json                               prints what check_facts gives
    # py step.py file.json checked.json screening.json figures.json   prints the arguments of the save
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_facts(checked_file(json.load(open(args[0], encoding="utf-8"))),
                                     json.load(open(args[1], encoding="utf-8"))), indent=1))
    elif len(args) == 4 and args[0].endswith(".json"):
        loaded = [json.load(open(a, encoding="utf-8")) for a in args]
        print(json.dumps(save_body(checked_file(loaded[0]), *loaded[1:]), indent=1))
    else:
        print(find_application_id(" ".join(args)))
