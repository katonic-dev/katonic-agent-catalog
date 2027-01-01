"""Public Contract Notice Draft, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the drafting. The paper reader reads every paper of the award and gives each fact a
field of the notice needs, with the paper and the words it comes from, or that no paper gives it; where papers differ,
each. The notice drafter is given those facts and the system's figures, and writes the notice field by field, CN-1 to
CN-9, each field resting on the facts it names, with what it proposes to withhold on the rule's words and questions for
the procurement officer. Code holds both answers to what was read, and the procurement system works out every sum and
date. Nothing here publishes a notice or decides what is withheld.

find_id(message)                                  the one contract award id in the message
checked_award(award, asked_for)                   holds the read of the award to the one asked for, or stops
parse_answer(answer, what)                        a model agent's answer as a dict
facts_faults(award, answer)                       the reader's facts held to the papers' words, and the faults
check_facts(award, answer)                        holds the reader's facts to the papers' words; the figures question
first_facts_check(award, answer)                  the first check of the reader's answer, and the message of its second
                                                  reading
final_facts(award, first, second)                 the checked facts of the first answer where it passed, else the second's
drafter_message(checked, figures)                 the message the notice drafter is handed
notice_faults(award, checked, answer, figures)    the drafter's notice held to the facts, the rules and the figures, and
                                                  the faults
check_notice(award, checked, answer, figures)     holds the drafter's notice to the facts, the rules and the figures
first_notice_check(award, checked, answer, figures)  the first check of the drafter's answer, and the message of its
                                                  second reading
final_notice(award, checked, first, second, figures)  the drafter's answer: the first where it passed, else the second
proposal(rows)                                    the one proposal, by the first rule that holds
save_body(award, checked, answer, figures)        the arguments of save_contract_notice_draft
render_reply(award, checked, answer, figures, saved)  the reply

award is what get_contract_award_papers returns with the words of every paper, checked what check_facts gives, figures
what work_out_contract_notice_figures returns and saved what save_contract_notice_draft returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

ID = r"\bAWD-\d{4}\b"
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Public Contract Notice Draft (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft contract details notice. For the procurement officer. Not published."
PART_HEADER = "Notice field"
FIELDS = {"CN-1": "Title", "CN-2": "Buyer and procedure", "CN-3": "Supplier", "CN-4": "Small or medium business",
          "CN-5": "Value", "CN-6": "Contract period", "CN-7": "Award and signature", "CN-8": "Bids received",
          "CN-9": "Publication"}
FACTS = {"title": "CN-1", "buyer": "CN-2", "procedure": "CN-2", "tender": "CN-2", "supplier": "CN-3",
         "small or medium": "CN-4", "value": "CN-5", "option": "CN-5", "start": "CN-6", "end": "CN-6", "awarded": "CN-7",
         "signed": "CN-7", "bids": "CN-8"}
MAY_LACK = ("option",)
DATE_FACTS = ("start", "end", "awarded", "signed")
NUMBER_FACTS = ("value", "option", "bids")
FIGURE_PARTS = {"CN-5": "value", "CN-6": "period", "CN-7": "award_and_signature", "CN-9": "publication"}
FIGURES = "figures"
STANDINGS = ("given", "missing", "records disagree")
DUE_STANDINGS = ("due", "overdue")
SETTLE = {"records disagree": "the records disagree", "missing": "fields missing", "overdue": "the notice overdue"}
PROPOSALS = ((("records disagree",), "for the procurement officer, the records disagree: settle the value before the notice is published"), (("missing",), "for the procurement officer, fields the notice needs are missing: complete them before the notice is published"), (("overdue",), "for the procurement officer, the notice is past the day it was due: check it and publish it first"))
DEFAULT = "for the procurement officer, the notice is ready to check before it is published"
DECIDES = {"for the procurement officer, the records disagree: settle the value before the notice is published": "The procurement officer settles the value with the contract file and publishes the notice.", "for the procurement officer, fields the notice needs are missing: complete them before the notice is published": "The procurement officer completes each missing field from the tender file and publishes the notice.", "for the procurement officer, the notice is past the day it was due: check it and publish it first": "The procurement officer checks the notice and publishes it first.", "for the procurement officer, the notice is ready to check before it is published": "The procurement officer checks the notice and publishes it."}
ALL_CLEAR = "Nothing to settle before the notice is published."
SAVED = "Saved: version %s of the notice draft is saved as a draft. Nothing is published and neither the award nor the contract changes."
DIFFER = "The reading and the sum differ."
SENSITIVE = "commercially sensitive"
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
AWARD_KEYS = ("id", "tender_id", "title", "buyer", "supplier_id", "papers")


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
    """24 November 2026, 24 Nov 2026 or 2026-11-24 as 2026-11-24; None when it is not a date."""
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
    """The dates (as 2026-11-24) and the other figures a text holds. Ids are not figures."""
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


def _number(value):
    try:
        return float(str(value).replace(",", "").replace("USD", "").strip())
    except ValueError:
        return None


def find_id(message):
    """The one contract award id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one contract award by its id, for example AWD-9401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_award(award, asked_for=""):
    """The read of the award with the words of its papers, held to the award asked for."""
    award = _loaded(award)
    if not isinstance(award, dict) or not award.get("id"):
        raise SystemExit("The read of the contract award did not come back as one contract award. %s" % NOTHING)
    if asked_for and award["id"] != asked_for:
        raise SystemExit("The message names %s and the contract award that was read is %s. %s" % (asked_for, award["id"], NOTHING))
    missing = [k for k in AWARD_KEYS if k not in award]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the notice is written from. %s" % (award["id"], ", ".join(missing), NOTHING))
    if not award["papers"] or any(not p.get("text") for p in award["papers"]):
        raise SystemExit("The read of %s does not give the words of every paper: read it with the words. %s"
                         % (award["id"], NOTHING))
    return award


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


def facts_faults(award, answer):
    """The reader's answer held to the papers' words: the award is the one read; every fact a field needs is given at
    least once, with a value or as given by no paper; every quote is in its paper; every value stands in its quote; a
    date is a date and a figure a number; every note quotes its paper. Gives the facts, each with an id (F1, F2, ...),
    the facts no paper gives, the notes and the question for the system's figures, or None, and the list of faults, each
    a short sentence. It stops nothing: the caller decides."""
    award = _loaded(award)
    try:
        answer = parse_answer(answer, "The reading of the papers")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    texts = {p["paper_id"]: p["text"] for p in award["papers"]}
    faults, facts, named, seen = [], [], set(), set()
    if _bare(answer.get("award")).upper() != award["id"]:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("award")) or "no award", award["id"]))
    given = answer.get("facts")
    if not isinstance(given, list):
        faults.append("the reading must give the facts as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        name = _bare(item.get("fact")).lower()
        value, quote = item.get("value"), item.get("quote") or ""
        paper = _bare(item.get("paper")).upper()
        if name not in FACTS:
            faults.append("%s is not a fact a field of the notice needs" % (name or "a fact with no name"))
            continue
        named.add(name)
        if value is None or _plain(value) == "":
            if _bare(quote):
                faults.append("the %s is given with no value but with words quoted" % name)
            continue
        if paper not in texts:
            faults.append("the %s is given from %s, which is not a paper of %s" % (name, paper or "no paper", award["id"]))
            continue
        if (name, paper) in seen:
            faults.append("%s gives the %s twice" % (paper, name))
            continue
        seen.add((name, paper))
        if not _in(quote, texts[paper]):
            faults.append("the quote given for the %s of %s is not in the paper" % (name, paper))
            continue
        if name in DATE_FACTS:
            iso = read_date(value)
            if iso is None:
                faults.append("the %s of %s is not a date: %s" % (name, paper, _plain(value)))
                continue
            if iso not in figures_in(quote)[0]:
                faults.append("the %s given for %s is not the date its quote gives" % (name, paper))
                continue
            value = iso
        elif name in NUMBER_FACTS:
            number = _number(value)
            if number is None or number not in figures_in(quote)[1]:
                faults.append("the %s given for %s is not a figure its quote gives" % (name, paper))
                continue
            value = number
        elif _bare(value).lower() not in _plain(quote).lower():
            faults.append("the %s given for %s is not in its quote" % (name, paper))
            continue
        facts.append({"field": FACTS[name], "fact": name, "value": value if not isinstance(value, str) else _plain(value),
                      "paper": paper, "quote": _bare(quote)})
    faults += ["the reading gives no %s: give it, or give it with the value null where no paper gives it" % n
               for n in FACTS if n not in named and n not in MAY_LACK]
    notes = []
    for note in answer.get("notes") if isinstance(answer.get("notes"), list) else []:
        note = note if isinstance(note, dict) else {}
        paper = _bare(note.get("paper")).upper()
        if paper not in texts:
            faults.append("a note names %s, which is not a paper of %s" % (paper or "no paper", award["id"]))
        elif not _in(note.get("quote"), texts[paper]):
            faults.append("the quote of a note on %s is not in the paper" % paper)
        elif not _plain(note.get("note")):
            faults.append("a note on %s says nothing" % paper)
        else:
            notes.append({"paper": paper, "quote": _bare(note["quote"]), "note": _sentence(note["note"])})
    if faults:
        return None, list(dict.fromkeys(faults))
    order = {p["paper_id"]: n for n, p in enumerate(award["papers"])}
    fields = list(FIELDS)
    facts.sort(key=lambda f: (fields.index(f["field"]), list(FACTS).index(f["fact"]), order[f["paper"]]))
    for n, f in enumerate(facts, start=1):
        f["id"] = "F%d" % n
    absent = [{"field": FACTS[n], "fact": n} for n in FACTS if n not in MAY_LACK and not any(f["fact"] == n for f in facts)]
    return {"award_id": award["id"], "tender_id": award["tender_id"], "supplier_id": award["supplier_id"],
            "title": award["title"], "facts": facts, "absent": absent, "notes": notes,
            "papers": [{"paper": p["paper_id"], "kind": p["paper"], "marking": p.get("marking") or ""} for p in award["papers"]],
            "ask_values": [{"paper_id": f["paper"], "value_usd": f["value"]} for f in facts if f["fact"] == "value"],
            "ask_options": [{"paper_id": f["paper"], "value_usd": f["value"]} for f in facts if f["fact"] == "option"],
            "ask_dates": [{"paper_id": f["paper"], "fact": f["fact"], "date": f["value"]} for f in facts
                          if f["fact"] in DATE_FACTS]}, []


def check_facts(award, answer, again=False):
    """The reader's answer held to the papers' words, strictly. Any fault stops the run before anything is saved, with
    one sentence that names each fault. again says that the answer is the one of the second reading."""
    award = _loaded(award)
    checked, faults = facts_faults(award, answer)
    if faults:
        raise SystemExit("The reading of the papers of %s was refused%s, so nothing was saved: %s."
                         % (award["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def _supplier(figures):
    return (figures.get("records_read") or {}).get("supplier") or {}


def _rules(figures):
    return {r["section"]: "%s %s. %s" % (r["section"], r["title"], r["text"])
            for r in (figures.get("records_read") or {}).get("notice_rules") or []}


def drafter_message(checked, figures):
    """The message the notice drafter is handed: the award, the facts that were held, the facts no paper gives, the
    notes, and the system's figures as its sentences."""
    checked, figures = _loaded(checked), _loaded(figures)
    if not isinstance(checked, dict) or not checked.get("facts") or not isinstance(figures, dict):
        raise SystemExit("The facts of the papers or the system's figures were not handed on. %s" % NOTHING)
    if figures.get("award_id") != checked["award_id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (checked["award_id"], NOTHING))
    given = {"award": {"id": checked["award_id"], "tender": checked["tender_id"], "supplier": checked["supplier_id"],
                       "title": checked["title"], "papers": checked["papers"]},
             "facts": [{k: f[k] for k in ("id", "field", "fact", "value", "paper", "quote")} for f in checked["facts"]],
             "absent": checked["absent"], "notes": checked["notes"],
             "figures": {"day": figures.get("day_of_the_figures"), "value": figures["value"]["sentence"],
                         "period": figures["period"]["sentence"], "signature": figures["award_and_signature"]["sentence"],
                         "publication": figures["publication"]["sentence"], "supplier": _supplier(figures).get("sentence")}}
    return ("Draft the contract details notice of %s under the notice rules CN-1 to CN-9. The award, the facts read off "
            "its papers, each held to the paper's words, and the system's figures are in this JSON object:\n%s"
            % (checked["award_id"], json.dumps(given, ensure_ascii=False)))


def system_marks(figures):
    """What the system's figures say of the fields that turn on a sum or a date: CN-5 records disagree where the papers
    give different values, and CN-9 overdue where the day the notice is due has passed."""
    out = {}
    value = figures.get("value") or {}
    if value.get("readings"):
        out["CN-5"] = ("given" if value.get("agree") else "records disagree", value.get("sentence", ""))
    publication = figures.get("publication") or {}
    if publication.get("passed") is not None:
        out["CN-9"] = ("overdue" if publication["passed"] else "due", publication.get("sentence", ""))
    return out


def notice_faults(award, checked, answer, figures):
    """The drafter's answer held to the facts, the rules and the figures: the award is the one read; every field CN-1 to
    CN-9 is answered once with a standing on its list; every fact a field names is one that was held, the supplier as
    registered or the system's figures; a field given or whose records disagree rests on a fact of its own, a missing
    field on none, and a field marked missing has no fact read for it; every quote is in its paper or its section of the
    rules; every figure and date in a field stands in the facts it names, its part of the system's figures or its
    section of the rules, and every figure in a question in the run's reads; what is proposed to be withheld names a
    section that names the field, with its words. A standing on a sum or a date that the system's figures contradict is
    not a fault: the row is marked records disagree and says that the reading and the sum differ. Gives the rows in order,
    what is proposed to be withheld and the questions, or None, and the list of faults, each a short sentence. Figures
    for another award stop the run: a second reading cannot mend them."""
    award, checked, figures = _loaded(award), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("award_id") != award["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (award["id"], NOTHING))
    try:
        answer = parse_answer(answer, "The notice draft")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    texts = {p["paper_id"]: p["text"] for p in award["papers"]}
    rules = _rules(figures)
    facts = {f["id"]: f for f in checked["facts"]}
    supplier = _supplier(figures)
    sums = system_marks(figures)
    faults, rows = [], {}
    if _bare(answer.get("award")).upper() != award["id"]:
        faults.append("the notice is for %s, not %s" % (_plain(answer.get("award")) or "no award", award["id"]))
    given = answer.get("fields")
    if not isinstance(given, list):
        faults.append("the notice must give the fields as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        field = _bare(item.get("field")).upper()
        if field not in FIELDS:
            faults.append("%s is not a field of the notice rules" % (field or "a row with no field"))
            continue
        if field in rows:
            faults.append("%s is answered twice" % field)
            continue
        standing = _bare(item.get("standing")).lower().replace("_", " ")
        text = _plain(item.get("text"))
        here = []
        allowed = DUE_STANDINGS if field == "CN-9" else STANDINGS
        if standing not in allowed:
            here.append("the standing of %s is %s, which is not one of %s" % (field, _plain(item.get("standing")) or "empty",
                                                                              ", ".join(allowed)))
        if not text:
            here.append("%s has no text" % field)
        named = [_bare(x).upper() if _bare(x).lower() != FIGURES else FIGURES
                 for x in (item.get("facts") if isinstance(item.get("facts"), list) else []) if _bare(x)]
        for x in named:
            if x not in facts and x != supplier.get("id") and x != FIGURES:
                here.append("%s names %s, which is not a fact read, the supplier as registered or the system's figures"
                            % (field, x))
        own = [facts[x] for x in named if x in facts and facts[x]["field"] == field]
        read_for_it = [f["id"] for f in checked["facts"] if f["field"] == field]
        if field == "CN-9":
            if FIGURES not in named:
                here.append("CN-9 rests on the system's figures and does not name them")
        elif standing in ("given", "records disagree"):
            if not own and not (field == "CN-3" and supplier.get("id") in named):
                here.append("%s is marked %s and names no fact read for it: a field states only what a fact supports"
                            % (field, standing))
            if standing == "records disagree" and field != "CN-5" and not any(
                    len({json.dumps(f["value"]) for f in own if f["fact"] == name}) > 1 for name in {f["fact"] for f in own}):
                here.append("%s is marked records disagree, and the facts it names do not differ" % field)
        elif standing == "missing" and read_for_it:
            here.append("%s is marked missing, and %s gives it" % (field, ", ".join(read_for_it)))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            source = _bare(q.get("source")).upper()
            where = texts.get(source) or rules.get(source)
            if where is None:
                here.append("%s quotes %s, which is not a paper of %s or a section of the rules" % (field, source or "nothing", award["id"]))
            elif not _in(q.get("words"), where):
                here.append("a quote of %s is not in %s" % (field, source))
            else:
                quotes.append({"source": source, "words": _bare(q["words"])})
        if not here:
            known = [q["words"] for q in quotes] + [rules.get(field, "")]
            for f in [facts[x] for x in named if x in facts]:
                known += [f["quote"], json.dumps(f["value"])]
            if supplier.get("id") in named:
                known.append(json.dumps(supplier))
            if field in FIGURE_PARTS:
                known.append(json.dumps([figures.get("day_of_the_figures"), figures.get(FIGURE_PARTS[field])]))
            dates, numbers = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(text)
            stray = sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)
            if stray:
                here.append("%s gives %s, found in no fact, figure or rule it rests on" % (field, ", ".join(stray)))
        if here:
            faults += here
            rows[field] = None
            continue
        sources = list(dict.fromkeys([facts[x]["paper"] for x in named if x in facts]
                                     + ([supplier["id"]] if supplier.get("id") in named else [])
                                     + ([award["id"]] if FIGURES in named else [])))
        held = list({(q["source"], q["words"]): q for q in
                     [{"source": facts[x]["paper"], "words": facts[x]["quote"]} for x in named if x in facts] + quotes}.values())
        row = {"field": field, "part": "%s %s" % (field, FIELDS[field]), "text": _sentence(text), "sources": sources,
               "quotes": held, "standing": standing}
        if field in sums and sums[field][0] != standing:
            row["text"] = "%s The reading marks %s %s: %s The system's figures give %s: %s" % (
                DIFFER, field, standing, _sentence(text), sums[field][0], _sentence(sums[field][1]))
            row["standing"], row["differs"] = "records disagree", True
        rows[field] = row
    faults += ["%s is missing" % f for f in FIELDS if f not in rows]
    everything = figures_in(" ".join(texts.values()) + json.dumps(figures) + json.dumps(checked))
    withheld = []
    sensitive = any(p.get("marking") == SENSITIVE for p in award["papers"])
    for w in answer.get("withhold") if isinstance(answer.get("withhold"), list) else []:
        w = w if isinstance(w, dict) else {}
        field, ground = _bare(w.get("field")).upper(), _bare(w.get("ground")).upper()
        what = _plain(w.get("what"))
        if field not in FIELDS:
            faults.append("what is proposed to be withheld names %s, which is not a field of the notice rules" % (field or "no field"))
        elif not ground.startswith("CW-") or ground not in rules:
            faults.append("what is proposed to be withheld from %s names %s, which is not a section of the rules on what "
                          "may be withheld" % (field, ground or "no section"))
        elif field not in rules[ground]:
            faults.append("%s does not name %s, so it gives no ground to withhold from it" % (ground, field))
        elif not _in(w.get("words"), rules[ground]):
            faults.append("the words given for %s are not in it" % ground)
        elif SENSITIVE in rules[ground] and not sensitive:
            faults.append("%s needs a paper marked commercially sensitive, and no paper of %s is" % (ground, award["id"]))
        elif not what:
            faults.append("what is proposed to be withheld from %s is not said" % field)
        elif figures_in(what)[0] - everything[0] or figures_in(what)[1] - everything[1]:
            faults.append("what is proposed to be withheld from %s gives a figure found in no record of the run" % field)
        else:
            withheld.append({"field": field, "what": _sentence(what), "ground": ground, "words": _bare(w["words"])})
    questions = []
    if isinstance(answer.get("questions"), list):
        for q in answer["questions"]:
            q = _plain(q)
            if not q:
                continue
            d, n = figures_in(q)
            if d - everything[0] or n - everything[1]:
                faults.append("a question for the procurement officer gives a figure found in no record of the run")
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"rows": [rows[f] for f in FIELDS], "withhold": withheld, "questions": questions}, []


def check_notice(award, checked, answer, figures, again=False):
    """The drafter's answer held to the facts, the rules and the figures, strictly. Any fault stops the run before
    anything is saved, with one sentence that names each fault. again says that the answer is the one of the second
    reading."""
    award = _loaded(award)
    found, faults = notice_faults(award, checked, answer, figures)
    if faults:
        raise SystemExit("The notice draft of %s was refused%s, so nothing was saved: %s."
                         % (award["id"], " after a second reading" if again else "", "; ".join(faults)))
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


def reader_task(award):
    """The message the paper reader was handed, word for word, as its agent step gives it."""
    return "Read the papers of contract award %s." % _loaded(award)["id"]


def first_facts_check(award, answer):
    """The first check of the paper reader's answer: the whole check of the facts. A fault does not stop the run: it is
    named and handed back to the paper reader for a second reading. Gives whether it passed, the faults and that
    message."""
    _, faults = facts_faults(award, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(award), answer, faults)}


def final_facts(award, first, second):
    """The checked facts the rest of the graph uses: those of the first answer where it has no fault, and the second
    reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops the run."""
    checked, faults = facts_faults(award, first)
    if not faults:
        return checked
    return check_facts(award, second, again=True)


def first_notice_check(award, checked, answer, figures):
    """The first check of the notice drafter's answer: the whole check of the notice. A fault does not stop the run: it
    is named and handed back to the drafter for a second reading, with the message it was first handed."""
    _, faults = notice_faults(award, checked, answer, figures)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_message(checked, figures), answer, faults)}


def final_notice(award, checked, first, second, figures):
    """The drafter's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = notice_faults(award, checked, first, figures)
    if not faults:
        return parse_answer(first, "The notice draft")
    check_notice(award, checked, second, figures, again=True)
    return parse_answer(second, "The notice draft")


# ---------------------------------------------------------------- the draft and the reply

def proposal(rows):
    """The first proposal whose standings any row has; otherwise the default."""
    standings = {r["standing"] for r in rows}
    for wanted, words in PROPOSALS:
        if standings & set(wanted):
            return words
    return DEFAULT


def summary_lines(award, checked, found, figures):
    """The lines of the summary; the Saved line is written after them once the system has said the draft was saved."""
    rows = found["rows"]
    supplier = _supplier(_loaded(figures))
    settle = [r for r in rows if r["standing"] in SETTLE]
    lines = ["%s, %s, awarded to %s %s from tender %s." % (award["id"], _plain(award["title"]), award["supplier_id"],
                                                          supplier.get("name") or "", award["tender_id"]),
             ("%d fields, %d to settle first." % (len(rows), len(settle))) if settle else "%d fields, nothing to settle." % len(rows),
             "To settle first: %s." % "; ".join("%s, %s" % (r["part"], SETTLE[r["standing"]]) for r in settle)
             if settle else ALL_CLEAR]
    differ = [r["field"] for r in rows if r.get("differs")]
    if differ:
        lines.append("The reading and the sum differ on %s: the procurement officer sees both." % ", ".join(differ))
    if checked["notes"]:
        lines.append("Noted in the papers: " + " ".join('%s: "%s" %s' % (n["paper"], n["quote"], n["note"])
                                                         for n in checked["notes"]))
    if found["withhold"]:
        lines.append("Proposed to withhold, for the procurement officer to decide: " + "; ".join(
            "%s, %s (%s)" % (w["field"], w["what"].rstrip("."), w["ground"]) for w in found["withhold"]) + ".")
    lines.append(DECIDES[proposal(rows)])
    return [_plain(line) for line in lines]


def save_body(award, checked, answer, figures):
    """The arguments of save_contract_notice_draft: the award's id, which the tool puts in the path, then each field of
    the body by itself. A row's quotes are sent only where there are any. The questions and what is proposed to be
    withheld are always sent, and the system keeps them only where there are any."""
    award, checked = _loaded(award), _loaded(checked)
    found = check_notice(award, checked, answer, figures)
    rows = []
    for r in found["rows"]:
        row = {"part": r["part"], "what_the_records_show": _cell(r["text"]), "source": _cell("; ".join(r["sources"])),
               "standing": r["standing"]}
        if r["quotes"]:
            row["quotes"] = r["quotes"]
        rows.append(row)
    return {"award_id": award["id"], "rows": rows, "proposal": proposal(found["rows"]),
            "summary": "\n".join(summary_lines(award, checked, found, figures)), "drafted_by": AUTHOR,
            "questions_for_the_procurement_officer": found["questions"], "proposed_to_withhold": found["withhold"]}


def render_reply(award, checked, answer, figures, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    award, checked, saved = _loaded(award), _loaded(checked), _loaded(saved)
    body = save_body(award, checked, answer, figures)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the notice draft of %s was saved. No reply was written. %s"
                         % (award["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("award_id", "drafted_by")}
    lists = ("questions_for_the_procurement_officer", "proposed_to_withhold")
    if any(draft.get(k, [] if k in lists else None) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved notice draft of %s, version %s, does not hold the notice draft that was built. No reply "
                         "was written. Read the drafts on the contract award before relying on any of them."
                         % (award["id"], draft["version"]))
    found = check_notice(award, checked, answer, figures)
    out = ["Summary"] + summary_lines(award, checked, found, figures) + [SAVED % draft["version"], "", HEADING, "",
                                                                         "| # | %s | What the records show | Source | Standing |" % PART_HEADER,
                                                                         "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_records_show"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                     for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["part"], _cell(shown), r["source"], r["standing"]))
    if body["proposed_to_withhold"]:
        out += ["", "Proposed to withhold, for the procurement officer to decide:"] + [
            '- %s: %s Ground: %s, "%s".' % (w["field"], w["what"], w["ground"], w["words"]) for w in body["proposed_to_withhold"]]
    if body["questions_for_the_procurement_officer"]:
        out += ["", "Questions for the procurement officer:"] + [
            "%d. %s" % (n, q) for n, q in enumerate(body["questions_for_the_procurement_officer"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names AWD-9401"                     prints the contract award's id
    # py step.py award.json reading.json                              prints what check_facts gives
    # py step.py award.json checked.json notice.json figures.json     prints the arguments of the save
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_facts(checked_award(json.load(open(args[0], encoding="utf-8"))),
                                     json.load(open(args[1], encoding="utf-8"))), indent=1))
    elif len(args) == 4 and args[0].endswith(".json"):
        loaded = [json.load(open(a, encoding="utf-8")) for a in args]
        print(json.dumps(save_body(checked_award(loaded[0]), *loaded[1:]), indent=1))
    else:
        print(find_id(" ".join(args)))
