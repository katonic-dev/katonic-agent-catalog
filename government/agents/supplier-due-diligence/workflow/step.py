"""Supplier Due Diligence, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the judgment. The paper reader reads every paper of the supplier and gives the facts
of each, with the words they come from. The records and rules checker is given those facts, pulls the records each rule
needs and writes, for each due diligence rule SD-1 to SD-7, its finding in words, the mark, the records it rests on and
the words it quotes. Code holds both answers to what was read, and the procurement system works out every date, sum, day,
count and look-up.

find_case(message)                                 the one supplier and the one tender the message names, as JSON text
checked_file(file, asked_for)                      holds the read of the check to the one asked for, or stops
parse_answer(answer, what)                         a model agent's answer as a dict
facts_faults(file, answer)                         the reader's facts held to the papers' words, and the faults
check_facts(file, answer)                          holds the reader's facts to the papers' words; the checker's message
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
save_body(file, checked, answer, figures)          the arguments of save_due_diligence
render_reply(file, checked, answer, figures, saved)  the reply

file is what get_supplier_check_file returns with the words of every paper, checked what check_facts gives, figures what
work_out_due_diligence_figures returns and saved what save_due_diligence returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

SUPPLIER_ID = r"\bBUS-\d{4}\b"
TENDER_ID = r"\bTND-\d{4}\b"
RECORD_ID = re.compile(r"^(?:BUS-\d{4}|TND-\d{4}|BID-\d{4}|SDP-\d{4}-\d{1,2}|DEB-\d{2}|CON-\d{4}|OWE-\d{4}|RES-\d{4}"
                       r"|DEC-\d{3}|STF-\d{3}|SD-[1-7])$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Supplier Due Diligence (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft supplier check. For the procurement officer. Not issued."
NOTHING_FOUND = "for the procurement officer, nothing found"
WEIGH = "for the procurement officer, a finding to weigh"
DEBARRED = "for the procurement manager, an active debarment entry"
INTEREST = "for the procurement officer, a declared interest to manage"
DISAGREE = "for the procurement officer, the records disagree"
SILENT = "for the procurement manager, the rules do not cover it"
RULE_TITLES = {"SD-1": "Debarment", "SD-2": "Tax clearance", "SD-3": "Insurance", "SD-4": "Money owed",
               "SD-5": "Terminations", "SD-6": "Late milestones", "SD-7": "Declared interests"}
MARKS = ("met", "not met", "disagree", "rules silent")
DEBARMENT_MARKS = ("met", "not met", "recorded", "not a match", "disagree", "rules silent")
DECLARED_MARKS = ("met", "declared interest", "not a match")
NAME_ALONE = "same name, different identifier: not a match"
DIFFER = "The reading and the sum differ."
TAX_PAPER = "tax clearance certificate"
INSURANCE_PAPER = "insurance certificate"
DECLARATION_PAPER = "supplier declaration"
TERMINATION_PAPER = "termination letter"
CLOSE_OUT_PAPER = "close-out report"
FACTS = {  # (the facts every paper of the kind gives, the facts it may give besides)
    TAX_PAPER: (("issuer", "number", "holder", "issued", "valid until"), ()),
    "tax residence letter": (("issuer", "holder", "issued"), ()),
    INSURANCE_PAPER: (("insurer", "number", "insured", "from", "until", "cover"), ("exclusion",)),
    DECLARATION_PAPER: (("legal name", "registered number", "owner"), ("trading name", "former name")),
    "covering letter": (("sender", "date"), ()),
    TERMINATION_PAPER: (("contract", "ended", "basis"), ()),
    "late milestone notice": (("contract", "milestone", "due", "delivered"), ()),
    "completion certificate": (("contract", "completed"), ()),
    CLOSE_OUT_PAPER: (("contract", "dated", "late"), ()),
}
REPEATED = ("cover", "exclusion", "owner", "former name")
DATE_FACTS = ("issued", "valid until", "from", "until", "date", "ended", "due", "delivered", "completed", "dated")
NUMBER_FACTS = ("cover", "late")
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
FILE_KEYS = ("supplier_id", "supplier_name", "tender_id", "tender_title", "award_planned_on", "award_planned_written_out",
             "bids_on_the_tender", "papers")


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


def _one(pattern, text, what, example):
    found = sorted({x.upper() for x in re.findall(pattern, text, re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one %s by its id, for example %s. It names %s. %s"
                         % (what, example, ", ".join(found) if found else "none", NOTHING))
    return found[0]


def find_case(message):
    """The one supplier and the one tender the message names, each by one pattern from anywhere in it: a typed sentence,
    the bare ids, the builder's test lines of the form, or the published form as JSON. No id, or two different ids of
    either kind, stops the run. Printed as JSON text, so the next steps read each id as a field."""
    text = str(message or "")
    return {"supplier_id": _one(SUPPLIER_ID, text, "supplier", "BUS-2108"), "tender_id": _one(TENDER_ID, text, "tender", "TND-9101")}


def checked_file(file, asked_for=None):
    """The read of the check with the words of the supplier's papers, held to the supplier and the tender asked for."""
    file, asked_for = _loaded(file), _loaded(asked_for) or {}
    if not isinstance(file, dict) or not file.get("supplier_id") or not file.get("tender_id"):
        raise SystemExit("The read of the check did not come back as one supplier checked for one tender. %s" % NOTHING)
    for key, word in (("supplier_id", "supplier"), ("tender_id", "tender")):
        if asked_for.get(key) and asked_for[key] != file[key]:
            raise SystemExit("The message names %s %s and the %s that was read is %s. %s"
                             % (word, asked_for[key], word, file[key], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s"
                         % (file["supplier_id"], ", ".join(missing), NOTHING))
    if not file["papers"] or any(not p.get("text") for p in file["papers"]):
        raise SystemExit("The read of %s does not give the words of every paper: read it with the words. %s"
                         % (file["supplier_id"], NOTHING))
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
        return float(str(value).replace(",", "").replace("USD", "").replace("%", "").strip())
    except ValueError:
        return None


def _the_check(file):
    """The check as asked for, as the records and rules checker is given it."""
    return {"supplier": "%s %s" % (file["supplier_id"], file["supplier_name"] or ""),
            "tender": "%s %s" % (file["tender_id"], file["tender_title"] or ""),
            "award planned": file["award_planned_written_out"] or "no award day is planned",
            "bids": list(file["bids_on_the_tender"])}


def _owner_faults(value, quote, pid):
    """An owner fact's value: the owner's name, the share and the identifier, each as the quote gives it."""
    if not isinstance(value, dict) or not _plain(value.get("name")):
        return None, ["the owner given for %s is not a name, a share and an identifier" % pid]
    name, ident, share = _plain(value.get("name")), _plain(value.get("identifier")), value.get("share")
    faults = []
    if name.lower() not in _plain(quote).lower():
        faults.append("the owner's name given for %s is not in its quote" % pid)
    if ident and ident not in _plain(quote):
        faults.append("the owner's identifier given for %s is not in its quote" % pid)
    number = None if share in (None, "") else _number(share)
    if share not in (None, "") and (number is None or number not in figures_in(quote)[1]):
        faults.append("the owner's share given for %s is not a figure its quote gives" % pid)
    return {"name": name, "identifier": ident, "share": number}, faults


def facts_faults(file, answer):
    """The reader's answer held to the papers' words: the supplier is the one read; every paper is answered once with the
    facts of its kind; every quote is in its paper; every value stands in its quote; a date is a date and a sum a number;
    a letter on a contract names the contract it is about; every note quotes its paper. Gives the facts, the notes, the
    question for the system's figures and the message for the records and rules checker, or None, and the list of
    faults, each a short sentence. It stops nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The reading of the papers")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held = {p["paper_id"]: p for p in file["papers"]}
    faults, papers, seen = [], [], set()
    if _bare(answer.get("supplier")).upper() != file["supplier_id"]:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("supplier")) or "no supplier", file["supplier_id"]))
    given = answer.get("papers")
    if not isinstance(given, list):
        faults.append("the reading must give the papers as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        pid = _bare(item.get("paper")).upper()
        if pid not in held:
            faults.append("%s is not a paper of %s" % (pid or "a paper with no id", file["supplier_id"]))
            continue
        if pid in seen:
            faults.append("%s is answered twice" % pid)
            continue
        seen.add(pid)
        kind, text = held[pid]["paper"], held[pid]["text"]
        need, may = FACTS.get(kind, ((), ()))
        facts, named = [], []
        for fact in item.get("facts") if isinstance(item.get("facts"), list) else []:
            fact = fact if isinstance(fact, dict) else {}
            name, value, quote = _bare(fact.get("fact")).lower(), fact.get("value"), fact.get("quote") or ""
            if name not in need + may:
                faults.append("%s is not a fact of a %s (%s)" % (name or "a fact with no name", kind, pid))
                continue
            if name not in REPEATED and name in named:
                faults.append("%s gives %s twice" % (pid, name))
                continue
            named.append(name)
            if value is None or (not isinstance(value, dict) and _plain(value) == ""):
                if _bare(quote):
                    faults.append("%s gives no %s but quotes words for it" % (pid, name))
                facts.append({"fact": name, "value": None, "quote": ""})
                continue
            if not _in(quote, text):
                faults.append("the quote given for %s of %s is not in the paper" % (name, pid))
                continue
            if name == "owner":
                value, wrong = _owner_faults(value, quote, pid)
                if wrong:
                    faults += wrong
                    continue
            elif name in DATE_FACTS:
                iso = read_date(value)
                if iso is None:
                    faults.append("%s of %s is not a date: %s" % (name, pid, _plain(value)))
                    continue
                if iso not in figures_in(quote)[0]:
                    faults.append("the %s given for %s is not the date its quote gives" % (name, pid))
                    continue
                value = iso
            elif name in NUMBER_FACTS:
                number = _number(value)
                if number is None or number not in figures_in(quote)[1]:
                    faults.append("the %s given for %s is not a figure its quote gives" % (name, pid))
                    continue
                value = number
            elif _bare(value).lower() not in _plain(quote).lower():
                faults.append("the %s given for %s is not in its quote" % (name, pid))
                continue
            if name == "contract" and held[pid].get("contract_id") and _bare(value).upper() != held[pid]["contract_id"]:
                faults.append("the contract given for %s is %s, and the paper is about %s"
                              % (pid, _plain(value), held[pid]["contract_id"]))
                continue
            facts.append({"fact": name, "value": value if not isinstance(value, str) else _plain(value),
                          "quote": _bare(quote)})
        lacking = [n for n in need if n not in named]
        if lacking:
            faults.append("%s gives no %s" % (pid, ", ".join(lacking)))
        papers.append({"paper": pid, "kind": kind, "facts": facts})
    faults += ["%s is not answered" % pid for pid in held if pid not in seen]
    notes = []
    for note in answer.get("notes") if isinstance(answer.get("notes"), list) else []:
        note = note if isinstance(note, dict) else {}
        pid = _bare(note.get("paper")).upper()
        if pid not in held:
            faults.append("a note names %s, which is not a paper of %s" % (pid or "no paper", file["supplier_id"]))
        elif not _in(note.get("quote"), held[pid]["text"]):
            faults.append("the quote of a note on %s is not in the paper" % pid)
        elif not _plain(note.get("note")):
            faults.append("a note on %s says nothing" % pid)
        else:
            notes.append({"paper": pid, "quote": _bare(note["quote"]), "note": _sentence(note["note"])})
    if faults:
        return None, faults
    order = {p["paper_id"]: n for n, p in enumerate(file["papers"])}
    papers.sort(key=lambda p: order[p["paper"]])

    def values(p, name):
        return [f for f in p["facts"] if f["fact"] == name and f["value"] is not None]

    def of(kind):
        return [p for p in papers if p["kind"] == kind]

    expiry = [{"paper_id": p["paper"], "date": f["value"]} for p in of(TAX_PAPER) for f in values(p, "valid until")]
    expiry += [{"paper_id": p["paper"], "date": f["value"]} for p in of(INSURANCE_PAPER) for f in values(p, "until")]
    covers = [{"paper_id": p["paper"], "cover": _bare(f["quote"].split(":")[0]), "sum_usd": f["value"]}
              for p in of(INSURANCE_PAPER) for f in values(p, "cover")]
    owners = [{"paper_id": p["paper"], "name": f["value"]["name"], "identifier": f["value"]["identifier"],
               "share_percent": f["value"]["share"]} for p in of(DECLARATION_PAPER) for f in values(p, "owner")]
    names = [{"paper_id": p["paper"], "name": f["value"]} for p in of(DECLARATION_PAPER)
             for n in ("legal name", "trading name", "former name") for f in values(p, n)]
    numbers = [{"paper_id": p["paper"], "registered_number": f["value"]} for p in of(DECLARATION_PAPER)
               for f in values(p, "registered number")]
    late = [{"paper_id": p["paper"], "contract_id": values(p, "contract")[0]["value"].upper(), "late": int(f["value"])}
            for p in of(CLOSE_OUT_PAPER) if values(p, "contract") for f in values(p, "late")]
    given_to_checker = {"check": _the_check(file), "papers": papers, "notes": notes}
    message = ("Check supplier %s for tender %s against the due diligence rules SD-1 to SD-7. The check as asked for and "
               "the facts read off the supplier's papers, each held to the paper's words, are in this JSON object:\n%s"
               % (file["supplier_id"], file["tender_id"], json.dumps(given_to_checker, ensure_ascii=False)))
    return {"supplier_id": file["supplier_id"], "tender_id": file["tender_id"], "papers": papers, "notes": notes,
            "ask_expiry_dates": expiry, "ask_covers": covers, "ask_owners": owners, "ask_names": names,
            "ask_registered_numbers": numbers, "ask_late_counts": late, "message": message}, []


def check_facts(file, answer, again=False):
    """The reader's answer held to the papers' words, strictly. Any fault stops the run before anything is saved, with
    one sentence that names each fault. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = facts_faults(file, answer)
    if faults:
        raise SystemExit("The reading of the papers of %s was refused%s, so nothing was saved: %s."
                         % (file["supplier_id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def checker_message(checked):
    """The message the records and rules checker is handed: the check as asked for and the facts that were held."""
    checked = _loaded(checked)
    if not isinstance(checked, dict) or not checked.get("message"):
        raise SystemExit("The facts of the papers were not handed on. %s" % NOTHING)
    return checked["message"]


def _declarations(figures):
    """Each declaration the figures found for an owner, by its id: the declaration, and the mark its row must have."""
    out = {}
    for o in figures.get("owners") or []:
        for x in o.get("same_identifier") or []:
            out[x["declaration_id"]] = (x, "declared interest")
        for x in o.get("name_alike_not_a_match") or []:
            out.setdefault(x["declaration_id"], (x, "not a match"))
    return out


def _held_ids(file, figures):
    seen = figures.get("records_read") or {}
    ids = {file["supplier_id"], file["tender_id"]} | set(file["bids_on_the_tender"]) | set(RULE_TITLES)
    ids |= {p["paper_id"] for p in file["papers"]} | {p.get("contract_id") for p in file["papers"]}
    ids |= {seen.get("owner_resident_id")} | set(seen.get("bids") or [])
    for key in ("beneficial_owner_ids", "contracts", "money_owed", "debarment_entries"):
        ids |= set(seen.get(key) or [])
    ids |= {m.get("staff_id") for m in seen.get("evaluation_committee") or []}
    for x, _ in _declarations(figures).values():
        ids |= {x.get("declaration_id"), x.get("staff_id")}
    for d in figures.get("debarment") or []:
        ids |= {e["id"] for e in d.get("entries") or []}
    return {x for x in ids if x}


def _records(file, checked, figures):
    """The text of each record the check may name, by id, so that a figure in a finding can be held to it."""
    out = {}

    def add(ident, value):
        if ident:
            out.setdefault(ident, []).append(json.dumps(value, ensure_ascii=False))

    seen = figures.get("records_read") or {}
    add(file["supplier_id"], {k: v for k, v in file.items() if k != "papers"})
    add(file["supplier_id"], seen)
    add(file["tender_id"], [file["award_planned_written_out"], seen.get("minimum_cover_usd"),
                            seen.get("evaluation_committee")])
    about = {p["paper_id"]: p.get("contract_id") for p in file["papers"]}
    for p in checked["papers"]:
        add(p["paper"], p["facts"])
        add(about.get(p["paper"]), p["facts"])
    for part in ("expiry_dates", "covers", "owners"):
        for x in figures.get(part) or []:
            add(x.get("paper_id"), x)
    for d in figures.get("debarment") or []:
        add(d.get("paper_id"), d)
        for e in d.get("entries") or []:
            add(e["id"], e)
    for o in figures.get("money_owed") or []:
        add(o["id"], o)
    for t in figures.get("terminations") or []:
        add(t["contract_id"], t)
    for c in seen.get("contracts_held") or []:
        add(c["id"], c)
    milestones = figures.get("milestones") or {}
    for m in milestones.get("late") or []:
        add(m["contract_id"], m)
    for x in milestones.get("by_other_papers") or []:
        add(x["paper_id"], x)
        add(x["contract_id"], x)
    for o in seen.get("beneficial_owners") or []:
        add(o.get("resident_id"), o)
    for m in seen.get("evaluation_committee") or []:
        add(m.get("staff_id"), m)
    for x, _ in _declarations(figures).values():
        add(x.get("declaration_id"), x)
        add(x.get("staff_id"), x)
    return out


def _rule_figures(rule, figures):
    """The figures a rule turns on as a whole: the debarment list, the dates, the covers, the debts, the terminations,
    the milestones, the owners."""
    seen = figures.get("records_read") or {}
    dates = figures.get("expiry_dates") or []
    part = {"SD-1": figures.get("debarment"), "SD-2": dates,
            "SD-3": [dates, figures.get("covers"), seen.get("minimum_cover_usd")],
            "SD-4": figures.get("money_owed"), "SD-5": [figures.get("terminations"), seen.get("contracts_held")],
            "SD-6": [figures.get("milestones"), seen.get("contracts_held")],
            "SD-7": [figures.get("owners"), seen.get("beneficial_owners"), seen.get("evaluation_committee")]}.get(rule)
    return [json.dumps([figures.get("day_of_the_check"), figures.get("day_of_the_check_iso"),
                        figures.get("award_planned_written_out"), figures.get("thirty_six_months_from_written_out"),
                        "the 36 months", part], ensure_ascii=False)]


def _kind_of(file, pid):
    return next((p["paper"] for p in file["papers"] if p["paper_id"] == pid), None)


def system_marks(file, figures):
    """What the system's figures say of the rules that turn on a date, a sum, a day, a count or a look-up, with the
    system's sentences. A rule whose standing is not settled by a figure alone is left out."""
    out = {}
    entries = [e for d in figures.get("debarment") or [] for e in d.get("entries") or []]
    strong = [e for e in entries if "the same name" in e["found_by"] or "the same registered number" in e["found_by"]]
    said = " ".join(dict.fromkeys(e["sentence"] for e in entries))
    if [e for e in strong if e["state_on_the_day_of_the_check"] == "active"]:
        out["SD-1"] = ("not met", said)
    elif strong:
        out["SD-1"] = ("recorded", said)
    elif entries:
        out["SD-1"] = ("not a match", said)
    else:
        out["SD-1"] = ("met", "The names and numbers on the papers find no entry on the debarment list.")
    dates = figures.get("expiry_dates") or []
    tax = [x for x in dates if _kind_of(file, x["paper_id"]) == TAX_PAPER]
    if tax:
        out["SD-2"] = ("met" if all(x["in_date_on_the_day_of_the_check"] for x in tax) else "not met",
                       " ".join(x["sentence"] for x in tax))
    cover = [x for x in dates if _kind_of(file, x["paper_id"]) == INSURANCE_PAPER]
    public = [c for c in figures.get("covers") or [] if "public liability" in c["cover"].lower()]
    if cover or public:
        kept = bool(cover) and all(x["in_date_on_the_day_of_the_check"] for x in cover) and bool(public) and all(
            c["at_least_the_minimum"] for c in public)
        out["SD-3"] = ("met" if kept else "not met", " ".join([x["sentence"] for x in cover] + [c["sentence"] for c in public])
                       or "No public liability cover is read off the papers.")
    past = [o for o in figures.get("money_owed") or [] if o.get("past_due")]
    out["SD-4"] = (("not met", " ".join(o["sentence"] for o in past)) if past else
                   ("met", "No money owed by %s or its owner is past its due date." % file["supplier_id"]))
    ended = [t for t in figures.get("terminations") or [] if t["inside_the_36_months"]
             and t["for_supplier_default_by_the_record"]]
    out["SD-5"] = (("not met", " ".join(t["sentence"] for t in ended)) if ended else
                   ("met", "No contract of %s was terminated for its default in the 36 months, by the record."
                    % file["supplier_id"]))
    m = figures.get("milestones") or {}
    if m:
        others = [x for x in m.get("by_other_papers") or [] if x["under_the_limit"] != m["under_the_limit"]]
        out["SD-6"] = ("disagree" if others else "met" if m["under_the_limit"] else "not met", m.get("sentence", ""))
    return out


def _quoted(quotes, file, kind):
    return any(_kind_of(file, q["source"]) == kind for q in quotes)


def _stands(rule, mark, quotes, file):
    """A mark the figures alone cannot see: the words of a paper the row quotes."""
    if rule == "SD-3" and mark == "not met":
        return _quoted(quotes, file, INSURANCE_PAPER)
    if rule == "SD-5" and mark == "disagree":
        return _quoted(quotes, file, TERMINATION_PAPER)
    return False


def finding_faults(file, checked, answer, figures):
    """The checker's answer held to the records: the supplier and the tender are the ones read; every rule SD-1 to SD-6 is
    answered once and SD-7 once for each declaration the figures find for an owner (once, marked met, where there is
    none); every mark is one on the rule's list; every source is a well formed id the system returned in this run; every
    quote is in its paper; every figure and date in a finding stands in its quotes, in a record it names or in the
    system's figures for the rule, and every figure in a question in the run's reads. A mark on a date, a sum, a day, a
    count or a look-up that the system's figures contradict is not a fault: the row is marked disagree and says that the
    reading and the sum differ, for the procurement officer. Insurance marked not met where the figures meet it stands
    when the row quotes the certificate of insurance, and terminations marked disagree stand when the row quotes a
    termination letter. Gives the rows in order and the questions, or None, and the list of faults, each a short
    sentence. It stops nothing on a fault of the answer: the caller decides. Figures for another supplier or tender stop
    the run: a second reading cannot mend them."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("supplier_id") != file["supplier_id"] \
            or figures.get("tender_id") != file["tender_id"]:
        raise SystemExit("The system's figures are not for %s and %s. %s" % (file["supplier_id"], file["tender_id"], NOTHING))
    try:
        answer = parse_answer(answer, "The check")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held, texts = _held_ids(file, figures), {p["paper_id"]: p["text"] for p in file["papers"]}
    records, sums, declared = _records(file, checked, figures), system_marks(file, figures), _declarations(figures)
    faults, rows, seven = [], {}, []
    if _bare(answer.get("supplier")).upper() != file["supplier_id"]:
        faults.append("the check is for %s, not %s" % (_plain(answer.get("supplier")) or "no supplier", file["supplier_id"]))
    if _bare(answer.get("tender")).upper() != file["tender_id"]:
        faults.append("the check is for tender %s, not %s" % (_plain(answer.get("tender")) or "none", file["tender_id"]))
    given = answer.get("rules")
    if not isinstance(given, list):
        faults.append("the check must give the rules as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        rule = _bare(item.get("rule")).upper()
        if rule not in RULE_TITLES:
            faults.append("%s is not a due diligence rule" % (rule or "a row with no rule"))
            continue
        if rule != "SD-7" and rule in rows:
            faults.append("%s is answered twice" % rule)
            continue
        mark = _bare(item.get("mark")).lower().replace("_", " ")
        finding = _plain(item.get("finding"))
        here = []
        allowed = DECLARED_MARKS if rule == "SD-7" else DEBARMENT_MARKS if rule == "SD-1" else MARKS
        if mark not in allowed:
            here.append("the mark of %s is %s, which is not one of %s" % (rule, _plain(item.get("mark")) or "empty",
                                                                          ", ".join(allowed)))
        if not finding:
            here.append("%s has no finding" % rule)
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("%s names no source" % rule)
        for s in sources:
            if not RECORD_ID.match(s):
                here.append("%s names %s, which is not a well formed id" % (rule, s))
            elif s not in held:
                here.append("%s names %s, which the system does not hold for this check" % (rule, s))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            pid = _bare(q.get("paper")).upper()
            if pid not in texts:
                here.append("%s quotes %s, which is not a paper of %s" % (rule, pid or "no paper", file["supplier_id"]))
            elif not _in(q.get("words"), texts[pid]):
                here.append("a quote of %s is not in %s" % (rule, pid))
            else:
                quotes.append({"source": pid, "words": _bare(q["words"])})
        if not here:
            known = [q["words"] for q in quotes] + _rule_figures(rule, figures)
            for s in sources:
                known += records.get(s, [])
            dates, numbers = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(finding)
            stray = sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)
            if stray:
                here.append("the finding of %s gives %s, found in no quote, record or figure of the row"
                            % (rule, ", ".join(stray)))
        if here:
            faults += here
            if rule != "SD-7":
                rows[rule] = None
            continue
        row = {"check": "%s %s" % (rule, RULE_TITLES[rule]), "finding": _sentence(finding), "sources": sources,
               "quotes": quotes, "mark": mark}
        if rule == "SD-7":
            seven.append(row)
            continue
        if rule in sums and sums[rule][0] != mark and not _stands(rule, mark, quotes, file):
            row["finding"] = "%s The reading marks %s %s: %s The system's figures give %s: %s" % (
                DIFFER, rule, mark, _sentence(finding), sums[rule][0], _sentence(sums[rule][1]))
            row["mark"], row["differs"] = "disagree", True
        rows[rule] = row
    faults += ["%s is missing" % r for r in RULE_TITLES if r != "SD-7" and r not in rows]
    # SD-7: one row for each declaration found for an owner, or one row marked met where there is none
    if not declared:
        if len(seven) != 1 or seven[0]["mark"] != "met":
            faults.append("SD-7 must be one row marked met: no interest declaration holds the identifier or the name of an "
                          "owner of %s" % file["supplier_id"])
    else:
        for did, (x, want) in declared.items():
            mine = [r for r in seven if did in r["sources"]]
            if len(mine) != 1:
                faults.append("%s must have one SD-7 row of its own, and has %d" % (did, len(mine)))
            elif mine[0]["mark"] != want:
                faults.append("the SD-7 row of %s is marked %s, and %s, so it is %s" % (
                    did, mine[0]["mark"], "its identifier is the owner's" if want == "declared interest" else
                    "it matches an owner by name alone", want))
        if [r for r in seven if not set(r["sources"]) & set(declared)]:
            faults.append("an SD-7 row names no declaration found for an owner")
    questions = []
    if isinstance(answer.get("questions"), list):
        everything = figures_in(" ".join(sum(records.values(), [])) + json.dumps(figures) + " ".join(texts.values()))
        for q in answer["questions"]:
            q = _plain(q)
            if not q:
                continue
            d, n = figures_in(q)
            if d - everything[0] or n - everything[1]:
                faults.append("a question for the supplier gives a figure found in no record of the run")
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    if declared:
        seven.sort(key=lambda r: list(declared).index(next(s for s in r["sources"] if s in declared)))
        for r in seven:
            x, want = declared[next(s for s in r["sources"] if s in declared)]
            if want == "declared interest":
                sits = "%s %s on the evaluation committee of %s." % (
                    x["staff_id"], "sits" if x.get("sits_on_the_evaluation_committee") else "does not sit", file["tender_id"])
                if sits not in r["finding"]:
                    r["finding"] = "%s %s" % (r["finding"], sits)
            elif NAME_ALONE not in r["finding"].lower():
                r["finding"] = "%s %s matches an owner by name alone: %s." % (r["finding"], x["declaration_id"], NAME_ALONE)
    return {"rows": [rows[r] for r in RULE_TITLES if r != "SD-7"] + seven, "questions": questions}, []


def check_finding(file, checked, answer, figures, again=False):
    """The checker's answer held to the records, the quotes and the figures, strictly. Any fault stops the run before
    anything is saved, with one sentence that names each fault. again says that the answer is the one of the second
    reading."""
    file = _loaded(file)
    found, faults = finding_faults(file, checked, answer, figures)
    if faults:
        raise SystemExit("The check of %s for %s was refused%s, so nothing was saved: %s."
                         % (file["supplier_id"], file["tender_id"], " after a second reading" if again else "",
                            "; ".join(faults)))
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
    """The message the paper reader was handed, word for word, as its agent step gives it."""
    file = _loaded(file)
    return "Read the papers of supplier %s for tender %s." % (file["supplier_id"], file["tender_id"])


def first_facts_check(file, answer):
    """The first check of the paper reader's answer: the whole check of the facts. A fault does not stop the run: it is
    named and handed back to the paper reader for a second reading. Gives whether it passed, the faults and that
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
        return parse_answer(first, "The check")
    check_finding(file, checked, second, figures, again=True)
    return parse_answer(second, "The check")


def proposal(rows):
    """The first of the six proposals that holds. A rule marked recorded or not a match changes none."""
    marks = {}
    for r in rows:
        marks.setdefault(r["check"].split()[0], []).append(r["mark"])
    every = [m for ms in marks.values() for m in ms]
    if "rules silent" in every:
        return SILENT
    if "disagree" in every:
        return DISAGREE
    if "not met" in marks.get("SD-1", []):
        return DEBARRED
    if "declared interest" in marks.get("SD-7", []):
        return INTEREST
    return WEIGH if "not met" in every else NOTHING_FOUND


def summary_lines(file, checked, found, figures):
    """The lines of the summary; the Saved line is written after them once the system has said the draft was saved."""
    figures, rows = _loaded(figures), found["rows"]
    bids = file["bids_on_the_tender"]
    lines = ["%s %s, checked for %s %s. Bids on the tender: %s." % (
        file["supplier_id"], file["supplier_name"] or "", file["tender_id"], _plain(file["tender_title"]),
        ", ".join(bids) if bids else "none"),
        "Checked on %s; the award is planned on %s; the 36 months run from %s." % (
            figures.get("day_of_the_check"), file["award_planned_written_out"] or "no day",
            figures.get("thirty_six_months_from_written_out"))]
    open_rows = ["%s %s" % (r["check"].split()[0], r["mark"]) for r in rows if r["mark"] != "met"]
    lines.append("Rules: " + "; ".join(open_rows) + "; every other rule met." if open_rows else
                 "SD-1 to SD-7 are all met by the reading and the system's figures.")
    differ = [r["check"].split()[0] for r in rows if r.get("differs")]
    if differ:
        lines.append("The reading and the sum differ on %s: the procurement officer sees both." % ", ".join(differ))
    if checked["notes"]:
        lines.append("Noted in the papers: " + " ".join('%s: "%s" %s' % (n["paper"], n["quote"], n["note"])
                                                         for n in checked["notes"]))
    declared = _declarations(figures)
    if declared:
        lines.append("Declarations: %s." % "; ".join(
            "%s, %s %s, %s" % (did, x["staff_id"], x["staff_name"],
                               ("matched by identifier, %s on the evaluation committee of %s"
                                % ("who sits" if x.get("sits_on_the_evaluation_committee") else "who does not sit",
                                   file["tender_id"])) if want == "declared interest" else "by name alone, not a match")
            for did, (x, want) in declared.items()))
    decides = {NOTHING_FOUND: "The procurement officer decides on the supplier before the award.",
               WEIGH: "The procurement officer weighs the findings before the award.",
               DEBARRED: "The procurement manager decides on the supplier with the active debarment entry.",
               INTEREST: "The procurement officer manages the declared interest before the award.",
               DISAGREE: "The procurement officer settles which record is right; neither is chosen.",
               SILENT: "The procurement manager decides how a point the rules do not cover is handled."}
    lines.append(decides[proposal(rows)])
    return [_plain(line) for line in lines]


def save_body(file, checked, answer, figures):
    """The arguments of save_due_diligence: the supplier's id, which the tool puts in the path, then each field of the
    body by itself, the tender's id among them. A row's quotes are sent only where there are any. The questions are
    always sent, and the system keeps them only where there are any."""
    file, checked = _loaded(file), _loaded(checked)
    found = check_finding(file, checked, answer, figures)
    rows = []
    for r in found["rows"]:
        row = {"check": r["check"], "what_the_records_show": _cell(r["finding"]), "source": "; ".join(r["sources"]),
               "mark": r["mark"]}
        if r["quotes"]:
            row["quotes"] = r["quotes"]
        rows.append(row)
    return {"supplier_id": file["supplier_id"], "tender_id": file["tender_id"], "rows": rows,
            "proposal": proposal(found["rows"]), "summary": "\n".join(summary_lines(file, checked, found, figures)),
            "drafted_by": AUTHOR, "questions_for_the_supplier": found["questions"]}


def render_reply(file, checked, answer, figures, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, checked, saved = _loaded(file), _loaded(checked), _loaded(saved)
    body = save_body(file, checked, answer, figures)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the supplier check of %s was saved. No reply was "
                         "written. %s" % (file["supplier_id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("supplier_id", "drafted_by")}
    if any(draft.get(k, [] if k == "questions_for_the_supplier" else None) != v for k, v in kept.items()) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved supplier check of %s, version %s, does not hold the supplier check that was built. No "
                         "reply was written. Read the checks on the supplier before relying on any of them."
                         % (file["supplier_id"], draft["version"]))
    out = ["Summary"] + summary_lines(file, checked, check_finding(file, checked, answer, figures), figures) + [
        "Saved: version %s of the supplier check is saved as a draft. The supplier is unchanged and no supplier was "
        "excluded or cleared." % draft["version"], "", HEADING, "", "| # | Check | What the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_records_show"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                     for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["check"], _cell(shown), _cell(r["source"]), r["mark"]))
    if body.get("questions_for_the_supplier"):
        out += ["", "Questions for the supplier:"] + ["- " + q for q in body["questions_for_the_supplier"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names BUS-2108 and TND-9101"          prints the two ids
    # py step.py file.json reading.json                                 prints what check_facts gives
    # py step.py file.json checked.json check.json figures.json         prints the arguments of the save
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_facts(checked_file(json.load(open(args[0], encoding="utf-8"))),
                                     json.load(open(args[1], encoding="utf-8"))), indent=1))
    elif len(args) == 4 and args[0].endswith(".json"):
        loaded = [json.load(open(a, encoding="utf-8")) for a in args]
        print(json.dumps(save_body(checked_file(loaded[0]), *loaded[1:]), indent=1))
    else:
        print(json.dumps(find_case(" ".join(args))))
