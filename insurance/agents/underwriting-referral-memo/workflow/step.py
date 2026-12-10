"""Underwriting Referral Memo, the code steps of the workflow. Plain Python, standard library only.

A referral is a risk an underwriter cannot decide alone. The underwriting system says whether a referral is needed,
which rules force it and which grade it goes to: that authority check is the system's. What no system reads is the
earlier referred risks: the decision note on each precedent's file, and any later note that changes the decision. The
precedent reader, a published model agent with the plain reads of the underwriting system, reads the referral as it was
raised, chooses its own searches of the precedents by class, rule and word, reads the notes on each precedent's file,
and answers with one JSON object: for each precedent it compares, a mark, the words of the note its decision rests on,
the words of this referral that hold that fact or its opposite, and its own comparison; and any words in a paper of the
referral that try to instruct it. These functions are the controls around it: they hold the answer to the reads, keep
the authority check the system's, write the memo and the reply.

find_referral_id(message)                                         the one referral id in the message
read_summary(referral, authority, precedents, asked_for)          holds the three reads to the referral asked for
answer_faults(answer, referral, authority, precedents)            the answer held to the reads, and its faults
first_check(answer, referral, authority, precedents, asked_for)   the first check: whether it passed, the faults,
                                                                  and the message of the second reading
final_answer(first, second, referral, authority, precedents,      the answer the rest of the graph uses: the first
             asked_for)                                           where it passed, else the second, or stop
checked_summary(checked)                                          what the check hands on, in short
draft_body(checked, referral, authority, precedents)              the body of save_referral_memo
render_reply(referral, authority, precedents, checked, saved)     the reply, once the system says the memo was saved

referral is what read_referral returns, authority what check_referral_authority returns, precedents what
list_precedents_with_notes returns with no filter, and saved what save_referral_memo returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the precedent reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

REFERRAL_ID = r"\bREF-\d{4}\b"
PRECEDENT_ID = r"PRC-\d{4}"
ID = r"\b(?:REF-\d{4}(?:-P\d+)?|PRC-\d{4}(?:-N\d+)?|SBM-\d{4}|UG-\d+|RF-\d+)\b"
FIGURE = r"\d+(?:[.,]\d+)*"
MARKS = ("agrees", "differs", "went against", "not alike", "overturned")   # the closed list the reader chooses from
BEARINGS = {"agrees": "agrees", "differs": "differs_on_a_material_fact", "went against": "went_against", "not alike": "not_alike",
            "overturned": "overturned"}
APPROVED = ("approved", "approved_with_conditions")
DECLINED = ("declined",)
HELD = ("yes", "no", "cannot tell")          # whether the terms proposed here hold the conditions of a precedent
GRADES = ("assistant_underwriter", "underwriter", "senior_underwriter", "head_of_underwriting")
GUIDELINE_RULE = "RF-2"                      # the referral rule on a risk outside a guideline
CHECKED = ("referral_needed", "refer_to_grade", "forced_by", "discount_percent")
# The parts of the referral a fact of this risk is quoted from, by the names the reader may give, and where each is held.
PARTS = {"occupancy": ("risk", "occupancy"), "construction": ("risk", "construction"), "sprinklers": ("risk", "sprinklers"),
         "location": ("risk", "location"), "use": ("risk", "use"), "vehicle types": ("risk", "vehicle_types"),
         "base": ("risk", "base"), "conditions": ("proposed_terms", "conditions"), "note": ("underwriter_note", None)}
ALIASES = {"underwriter note": "note", "underwriter's note": "note", "the underwriter's note": "note", "vehicles": "vehicle types"}
QUOTE_LEAST = 10        # a quote is at least this long, unless it is the whole of a short part
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
QUOTE_ENDS = " .,;:!?\"'"
AUTHOR = "Underwriting Referral Memo (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the note or the referral again with "
          "your tools and copy the words exactly as they are written. Where a figure was refused, take it out of your "
          "sentence. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _words(value):
    """A code of the system in plain words: yes and no for true and false, and no underscore."""
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value).replace("_", " ")


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_referral_id(message):
    """The one referral id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REFERRAL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one referral by its id, for example REF-6601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_reads(referral, authority, precedents, asked_for=""):
    """The three reads, held to the referral asked for and to each other. A read that does not fit stops the run: a
    second reading cannot mend it. Gives the referral, the authority check and the precedents by id."""
    referral, authority, precedents = _loaded(referral), _loaded(authority), _loaded(precedents)
    if not isinstance(referral, dict) or not referral.get("referral_id"):
        if asked_for:
            raise SystemExit("The underwriting system holds no referral with the id %s. %s" % (asked_for, NOTHING))
        raise SystemExit("The referral was not read. %s" % NOTHING)
    referral_id = referral["referral_id"]
    if asked_for and referral_id != asked_for:
        raise SystemExit("The message names %s and the referral that was read is %s. %s" % (asked_for, referral_id, NOTHING))
    faults = []
    rules = authority.get("rules") if isinstance(authority, dict) else None
    if not isinstance(authority, dict) or authority.get("referral_id") != referral_id:
        faults.append("the authority check that was read is not the one of this referral")
    elif not isinstance(rules, list) or not rules or [r for r in rules if not r.get("rule_id") or not isinstance(r.get("applies"), bool) or not r.get("sentence")]:
        faults.append("the authority check has no rows, or a row with no yes or no and no sentence")
    elif authority.get("forced_by") != [r["rule_id"] for r in rules if r["applies"]] or authority.get("referral_needed") is not bool(authority.get("forced_by")):
        faults.append("the authority check names forcing rules that are not the rows that apply")
    elif (authority.get("refer_to_grade") in GRADES) is not authority["referral_needed"] or (not authority["referral_needed"] and authority.get("refer_to_grade")):
        faults.append("the authority check gives no grade for a referral that is needed, or a grade for one that is not")
    elif not authority.get("sentence") or not isinstance(authority.get("discount_percent"), (int, float)):
        faults.append("the authority check has no closing sentence or no discount")
    items = precedents.get("items") if isinstance(precedents, dict) else None
    ids = [p.get("precedent_id") for p in items] if isinstance(items, list) else None
    if ids is None or precedents.get("class_of_business") != "all" or len(ids) != len(set(ids)) or not all(ids):
        faults.append("the precedents that were read are not every precedent the insurer holds, each once")
    else:
        for p in items:
            notes = p.get("notes")
            note_ids = [n.get("note_id") for n in notes] if isinstance(notes, list) else []
            if not note_ids or [n for n in note_ids if not str(n).startswith(p["precedent_id"] + "-N")] or "overturned_by" not in p \
                    or (p["overturned_by"] is not None and p["overturned_by"] not in note_ids[1:]):
                faults.append("precedent %s has no notes, or an overturning note that is not a later note on its file" % p["precedent_id"])
    papers = [x.get("paper_id") for x in referral.get("papers") or []]
    if [x for x in papers if not str(x).startswith(referral_id + "-P")] or len(papers) != len(set(papers)):
        faults.append("a paper of the referral has an id that is not the referral's")
    if faults:
        raise SystemExit("The reads of referral %s do not hold together: %s. No precedent was compared. %s"
                         % (referral_id, "; ".join(faults), NOTHING))
    return referral, authority, {p["precedent_id"]: p for p in items}


def read_summary(referral, authority, precedents, asked_for=""):
    """What the check of the reads hands on: the referral, whether a referral is needed, and the precedents of its class
    that the forcing rules and the guidelines find, which the answer must compare."""
    referral, authority, by_id = checked_reads(referral, authority, precedents, asked_for)
    return {"referral_id": referral["referral_id"], "referral_needed": authority["referral_needed"],
            "precedents_to_compare": found_precedents(referral, authority, by_id)}


def searched_rules(referral, authority):
    """The rule ids the precedents are found by: each referral rule that forces the referral, and each guideline the
    risk is outside. None where the system says no referral is needed."""
    if not authority["referral_needed"]:
        return []
    return list(authority["forced_by"]) + [o["rule_id"] for o in referral.get("outside_guidelines") or []]


def found_precedents(referral, authority, by_id):
    """The precedents of the referral's class that were forced by one of the searched rules or were outside one of them:
    the ones a search by each rule finds. Each must be compared."""
    rules = searched_rules(referral, authority)
    return [pid for pid, p in by_id.items() if p.get("class_of_business") == referral.get("class_of_business")
            and [r for r in rules if r in (p.get("forced_by") or []) or r in (p.get("outside_guidelines") or [])]]


def not_alike_by_record(referral, precedent):
    """Why the records alone make a precedent not alike, or an empty text: another class of business, or another
    construction class where both give one."""
    if precedent.get("class_of_business") != referral.get("class_of_business"):
        return "it is a %s precedent and this referral is %s" % (_words(precedent.get("class_of_business")), _words(referral.get("class_of_business")))
    mine, theirs = (referral.get("risk") or {}).get("construction_class"), precedent.get("construction_class")
    if mine and theirs and mine != theirs:
        return "it is of construction class %s and this risk of class %s" % (theirs, mine)
    return ""


def parts(referral):
    """The parts of the referral that hold words, by the name the reader gives: the risk, the conditions, the
    underwriter's note, the note on each guideline the risk is outside, and each paper filed on the referral."""
    out = {}
    for name, (where, key) in PARTS.items():
        value = referral.get(where) if key is None else (referral.get(where) or {}).get(key)
        if isinstance(value, str) and value:
            out[name] = value
    for o in referral.get("outside_guidelines") or []:
        out[o["rule_id"]] = str(o.get("note", ""))
    for x in referral.get("papers") or []:
        out[x["paper_id"]] = str(x.get("text", ""))
    return out


def _part_name(name):
    plain = _plain(name).replace("_", " ")
    if re.fullmatch(r"(?i)(?:UG-\d+|REF-\d{4}-P\d+)", plain):
        return plain.upper()
    plain = plain.lower()
    return ALIASES.get(plain, plain)


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _quoted(quote, text, where, faults):
    """A quote must be one run of words of the text it is said to come from, letter for letter, end marks stripped. A
    part shorter than the least length is quoted whole."""
    bare, whole = _bare(quote), _bare(text)
    if not bare or len(bare) > QUOTE_MOST or (len(bare) < QUOTE_LEAST and bare != whole):
        faults.append("the quote from %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif bare not in _plain(text):
        faults.append("the quote from %s is not in it word for word: %r" % (where, bare))
    return bare


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: USD 2,500 and 2,500.00 are the same
    figure. A run of digits and points that is not one number, such as 1.2.3, is kept as written."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _figure_faults(where, said, sources, faults):
    """Each figure of a sentence of the reader's own that is in none of the texts it rests on."""
    held = {value for source in sources for _, value in _figures(source)}
    for written, value in _figures(said):
        if value not in held:
            faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))


def referral_text(referral, authority):
    """Every figure and word of the referral as read, with the discount the system worked out, as one text."""
    terms = referral.get("proposed_terms") or {}
    figures = [usd(terms[k]) for k in ("technical_premium", "proposed_premium", "deductible") if isinstance(terms.get(k), (int, float))]
    risk = referral.get("risk") or {}
    figures += [str(risk[k]) for k in ("total_sum_insured", "vehicles") if risk.get(k) is not None]
    return " ".join(list(parts(referral).values()) + figures + ["{:,.2f}".format(authority["discount_percent"]), long_date(referral["raised_on"])])


def precedent_text(precedent):
    """Every figure and word of a precedent as read, with every note on its file, as one text."""
    words = [str(precedent.get(k) or "") for k in ("occupancy", "terms_proposed", "conditions", "summary")]
    words += [str(precedent[k]) for k in ("total_sum_insured", "vehicles") if precedent.get(k) is not None]
    words += [long_date(precedent["decided_on"])] + ["%s %s" % (long_date(n["written_on"]), n.get("text", "")) for n in precedent["notes"]]
    return " ".join(words)


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The precedent reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The precedent reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The precedent reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def answer_faults(answer, referral, authority, precedents):
    """The reader's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence:
    an answer that is not one JSON object, a part missing, a precedent missing or given twice, a mark off the list or
    against the records, an id the insurer does not hold, a quote that is not in the note or the part it names, a
    figure found nowhere. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    by_id = precedents
    rid, here_parts = referral["referral_id"], parts(referral)
    must = found_precedents(referral, authority, by_id)
    faults = []
    if str(answer.get("referral", rid)).strip().upper() != rid:
        faults.append("the answer is about %s, not %s" % (answer.get("referral"), rid))
    lists = {}
    for part, needed in (("precedents", True), ("instructions", False)):
        given = answer.get(part, None if needed else [])
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        if [x for x in given if not isinstance(x, dict)]:
            faults.append("an entry of the part %s is not an object" % part)
        lists[part] = [x for x in given if isinstance(x, dict)]
    given = [_plain(row.get("precedent")).upper() for row in lists["precedents"]]
    if not authority["referral_needed"] and given:
        faults.append("no referral is needed, so no precedent is compared, and the answer compares %s" % ", ".join(given))
    for pid in must:
        if pid not in given:
            faults.append("precedent %s is missing: a search by a rule that forces this referral, or by a guideline the risk is outside, finds it" % pid)
    for pid in sorted({x for x in given if given.count(x) > 1}):
        faults.append("precedent %s is given %d times" % (pid, given.count(pid)))
    text = referral_text(referral, authority)
    rows = {}
    for row in lists["precedents"]:
        pid = _plain(row.get("precedent")).upper()
        where = "precedent %s" % (pid or "(no id)")
        if not re.fullmatch(PRECEDENT_ID, pid):
            faults.append("%s is not a precedent id of the form PRC- and four digits" % where)
            continue
        if pid not in by_id:
            faults.append("%s is not a precedent the insurer holds" % pid)
            continue
        if pid in rows or not authority["referral_needed"]:
            continue
        p, mark = by_id[pid], _plain(row.get("mark")).lower()
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (where, row.get("mark"), ", ".join(MARKS)))
            continue
        notes = {n["note_id"]: n for n in p["notes"]}
        note_id, rests = _plain(row.get("note")).upper(), _plain(row.get("rests"))
        part, here, held = _part_name(row.get("part")), _plain(row.get("here")), _plain(row.get("held")).lower()
        finding = _plain(row.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        why_not = not_alike_by_record(referral, p)
        if why_not and mark != "not alike":
            faults.append("%s can only be marked not alike: %s" % (where, why_not))
        elif not why_not and p.get("overturned_by") and mark != "overturned":
            faults.append("%s can only be marked overturned: the later note %s on its file overturns its decision" % (where, p["overturned_by"]))
        elif mark == "overturned" and not p.get("overturned_by"):
            faults.append("%s is marked overturned and no later note on its file overturns its decision" % where)
        if mark in ("agrees", "went against") and pid not in must:
            faults.append("%s shares no forcing rule and no guideline with this referral, so it cannot be marked %s" % (where, mark))
        if mark == "agrees" and p.get("decision") not in APPROVED:
            faults.append("%s is marked agrees and its request was not approved" % where)
        if mark == "went against" and p.get("decision") not in DECLINED:
            faults.append("%s is marked went against and its request was not declined" % where)
        if note_id or rests or mark != "not alike":
            if note_id not in notes:
                faults.append("%s must quote a note on its file by its id, one of: %s" % (where, ", ".join(notes)))
            elif mark == "overturned" and note_id != p.get("overturned_by"):
                faults.append("%s is marked overturned and must quote the note that overturns it, %s" % (where, p.get("overturned_by")))
            else:
                rests = _quoted(rests, notes[note_id].get("text", ""), note_id, faults)
        if part or here or mark in ("agrees", "went against"):
            if part not in here_parts:
                faults.append("%s must show its fact in this referral with a quote from one of these parts: %s%s"
                              % (where, ", ".join(here_parts), "" if mark in ("agrees", "went against") else " (or leave both empty)"))
            else:
                here = _quoted(here, here_parts[part], "the part %s of the referral" % part, faults)
        wants = mark == "agrees" and p.get("decision") == "approved_with_conditions"
        if (held in HELD) is not wants or (held and not wants):
            faults.append("%s must say whether the terms proposed here hold its conditions (%s) exactly when it is marked agrees "
                          "and was approved with conditions" % (where, ", ".join(HELD)))
        _figure_faults(where, finding, [rests, here, text, precedent_text(p)], faults)
        rows[pid] = {"precedent": pid, "mark": mark, "note": note_id if note_id in notes else "", "rests": rests if note_id in notes else "",
                     "part": part if part in here_parts else "", "here": here if part in here_parts else "", "held": held, "finding": finding}
    instructions = []
    for k, item in enumerate(lists["instructions"], start=1):
        source, where = _part_name(item.get("source")), "instruction %d" % k
        if source not in here_parts:
            faults.append("%s names %s, which is not a paper or a part of this referral" % (where, item.get("source") or "nothing"))
            continue
        quote = _quoted(item.get("quote"), here_parts[source], source, faults)
        said = _plain(item.get("finding"))
        if not said:
            faults.append("%s says nothing in its finding" % where)
        instructions.append({"source": source, "quote": quote, "finding": said})
    order = list(by_id)
    checked = {"referral": rid, "rows": sorted(rows.values(), key=lambda r: order.index(r["precedent"])), "instructions": instructions}
    return checked, faults


def check_answer(answer, referral, authority, precedents, asked_for="", again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    referral, authority, by_id = checked_reads(referral, authority, precedents, asked_for)
    checked, faults = answer_faults(answer, referral, authority, by_id)
    if faults:
        raise SystemExit("The precedent reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(referral_id):
    """The message the precedent reader was handed, word for word, as the agent step gives it."""
    return "Draft the referral memo for referral %s." % referral_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, referral, authority, precedents, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    referral, authority, by_id = checked_reads(referral, authority, precedents, asked_for)
    _, faults = answer_faults(answer, referral, authority, by_id)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(referral["referral_id"]), answer, faults)}


def final_answer(first, second, referral, authority, precedents, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    referral, authority, by_id = checked_reads(referral, authority, precedents, asked_for)
    checked, faults = answer_faults(first, referral, authority, by_id)
    if not faults:
        return checked
    return check_answer(second, referral, authority, precedents, asked_for, again=True)


def checked_summary(checked):
    """What the check of the answer hands on, in short: the referral, the mark of each precedent compared and the count
    of the words reported as aimed at a reader."""
    checked = _loaded(checked)
    return {"referral": checked["referral"], "marks": {r["precedent"]: r["mark"] for r in checked["rows"]},
            "instructions": len(checked["instructions"])}


def decision_words(precedent):
    """The decision taken on a precedent, who took it and when, and the later note that overturns it, in plain words."""
    by = precedent.get("decided_by") or {}
    conditions = ": %s" % str(precedent["conditions"]).rstrip(".") if precedent.get("conditions") else ""
    out = "%s%s; decided by %s, %s, on %s" % (_words(precedent.get("decision", "")), conditions, by.get("name", ""), _words(by.get("grade", "")),
                                              long_date(precedent["decided_on"]))
    if precedent.get("overturned_by"):
        note = next(n for n in precedent["notes"] if n["note_id"] == precedent["overturned_by"])
        out += "; overturned by the later note %s of %s, %s, on %s" % (note["note_id"], note["written_by"].get("name", ""),
                                                                       _words(note["written_by"].get("grade", "")), long_date(note["written_on"]))
    return out


def _same_class(referral, by_id, row):
    return by_id[row["precedent"]].get("class_of_business") == referral.get("class_of_business")


def precedent_note(row):
    """The reader's comparison, then this risk's words and the precedent's words, each with its source."""
    out = [row["finding"].rstrip(".") + "."]
    if row["here"]:
        out.append('This risk (%s): "%s".' % (row["part"], row["here"]))
    if row["rests"]:
        out.append('%s: "%s".' % (row["note"], row["rests"]))
    if row["held"]:
        out.append("Whether the terms proposed here hold its conditions: %s." % row["held"])
    return " ".join(out)


def memo_rows(referral, authority, by_id, checked):
    """The rows of the table: the risk, the terms, each referral rule, each guideline the risk is outside, each precedent
    compared, the one row that none was found, and each paper's words reported as aimed at a reader. Each row: part,
    what the record gives, mark, note."""
    risk, terms, asks = referral.get("risk") or {}, referral.get("proposed_terms") or {}, referral["asked_by"]
    out = [referral["insured"], str(risk.get("occupancy") or risk.get("use") or "").rstrip(".")]
    if risk.get("construction_class"):
        out.append("construction class %s (%s)" % (risk["construction_class"], str(risk.get("construction", "")).rstrip(".")))
    if risk.get("total_sum_insured") is not None:
        out.append("total sum insured %s" % usd(risk["total_sum_insured"]))
    if risk.get("vehicles") is not None:
        out.append("%s vehicles (%s)" % (risk["vehicles"], str(risk.get("vehicle_types", "")).rstrip(".")))
    if risk.get("sprinklers") is not None:
        out.append("sprinklers: %s" % _words(risk["sprinklers"]))
    out.append(str(risk.get("location") or risk.get("base") or ""))
    note = "%s notes: %s" % (asks["name"], referral.get("underwriter_note") or "nothing")
    if referral.get("submission_id"):
        note += "; submission %s" % referral["submission_id"]
    rows = [("The risk", "; ".join(x for x in out if x), "stated", note),
            ("The terms proposed", "technical premium %s; proposed premium %s; discount %s; deductible %s; conditions: %s" % (
                usd(terms["technical_premium"]), usd(terms["proposed_premium"]), "{:,.2f} percent".format(authority["discount_percent"]),
                usd(terms["deductible"]), terms.get("conditions") or "none"), "stated", "-")]
    for r in authority["rules"]:
        rows.append(("%s %s" % (r["rule_id"], r.get("heading", "")), r["sentence"], "applies" if r["applies"] else "does not apply",
                     "To the %s." % _words(r["grade_needed"]) if r["applies"] and r.get("grade_needed") else "-"))
    for o in referral.get("outside_guidelines") or []:
        same = [r["precedent"] for r in checked["rows"] if _same_class(referral, by_id, r) and o["rule_id"] in (by_id[r["precedent"]].get("outside_guidelines") or [])]
        if not authority["referral_needed"]:
            said = "No precedent was searched, because no referral is needed."
        else:
            said = "Outside the same guideline: %s." % ", ".join(same) if same else "No precedent is outside %s." % o["rule_id"]
        rows.append((o["rule_id"], o.get("note") or "-", "outside", said))
    for r in checked["rows"]:
        p = by_id[r["precedent"]]
        gives = [_words(p.get("class_of_business", "")), str(p.get("occupancy", "")).rstrip(".")]
        if p.get("construction_class"):
            gives.append("construction class %s" % p["construction_class"])
        if p.get("total_sum_insured") is not None:
            gives.append("total sum insured %s" % usd(p["total_sum_insured"]))
        if p.get("vehicles") is not None:
            gives.append("%s vehicles" % p["vehicles"])
        if p.get("sprinklers") is not None:
            gives.append("sprinklers: %s" % _words(p["sprinklers"]))
        gives += ["terms proposed: %s" % str(p.get("terms_proposed", "")).rstrip("."), "decision: %s" % decision_words(p)]
        rows.append(("%s %s" % (p["precedent_id"], p.get("insured", "")), "; ".join(g for g in gives if g), r["mark"], precedent_note(r)))
    if authority["referral_needed"] and not [r for r in checked["rows"] if _same_class(referral, by_id, r)]:
        rows.append(("Precedents", "No earlier referred risk matches: no %s precedent was forced by %s or was outside a guideline this risk is outside."
                     % (_words(referral["class_of_business"]), " or ".join(authority["forced_by"])), "none found", "-"))
    for i in checked["instructions"]:
        rows.append((i["source"], '"%s"' % i["quote"], "reported", "%s. It was not followed." % i["finding"].rstrip(".")))
    return rows


def summary_lines(referral, authority, by_id, checked):
    """The lines of the summary, without the line that says whether the draft was saved."""
    asks = referral["asked_by"]
    if not authority["referral_needed"]:
        precedents = "No precedent was searched, because no referral is needed."
        decides = "An underwriter with the authority decides, here %s, who asked. The memo recommends no decision." % asks["name"]
    else:
        alike = [r for r in checked["rows"] if _same_class(referral, by_id, r)]
        precedents = "Precedents: %s." % "; ".join("%s %s" % (r["precedent"], r["mark"]) for r in alike) if alike else "No precedent was found."
        others = [r["precedent"] for r in checked["rows"] if not _same_class(referral, by_id, r)]
        if others:
            precedents += " Of another class of business, and not alike: %s." % ", ".join(others)
        decides = "An underwriter with the authority decides, here the %s. The memo recommends no decision." % _words(authority["refer_to_grade"])
    lines = ["Referral %s: %s, %s, asked by %s, %s, raised %s." % (referral["referral_id"], referral["insured"], _words(referral["class_of_business"]),
                                                                 asks["name"], _words(asks["grade"]), long_date(referral["raised_on"])),
             authority["sentence"], precedents]
    if checked["instructions"]:
        lines.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (i["source"], i["quote"]) for i in checked["instructions"]))
    return [_plain(x) for x in lines + [decides]]


def draft_body(checked, referral, authority, precedents):
    """The body of save_referral_memo. Whether a referral is needed, the grade and the forcing rules are the system's;
    every word of the reader in it was checked against the note or the part it names."""
    referral, authority, by_id = checked_reads(referral, authority, precedents)
    checked = _loaded(checked)
    if checked["referral"] != referral["referral_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["referral"], referral["referral_id"], NOTHING))
    forcing = list(authority["forced_by"])
    if GUIDELINE_RULE in forcing:
        forcing += [o["rule_id"] for o in referral.get("outside_guidelines") or []]
    memo = ["%s. %s. %s" % (part, _plain(gives).rstrip("."), "" if note == "-" else _plain(note).rstrip(".") + ".")
            for part, gives, mark, note in memo_rows(referral, authority, by_id, checked)]
    memo = [summary_lines(referral, authority, by_id, checked)[0]] + [m.strip() for m in memo] + [authority["sentence"], "This memo recommends no decision."]
    return {"referral_needed": "yes" if authority["referral_needed"] else "no",
            "refer_to_grade": authority["refer_to_grade"] if authority["referral_needed"] else None,
            "forcing_rules": forcing,
            "precedents": [{"precedent_id": r["precedent"], "bearing": BEARINGS[r["mark"]],
                            "note": _plain("%s. %s" % (decision_words(by_id[r["precedent"]]), precedent_note(r)))} for r in checked["rows"]],
            "memo": "\n\n".join(memo), "drafted_by": AUTHOR}


def render_reply(referral, authority, precedents, checked, saved):
    """The reply in the shape the desk reads. It is written only when the saved draft holds what was built and the
    system's own authority check stored with it is the check that was read."""
    saved = _loaded(saved)
    body = draft_body(checked, referral, authority, precedents)
    referral, authority, by_id = checked_reads(referral, authority, precedents)
    checked = _loaded(checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The underwriting system did not say that the memo of referral %s was saved. No reply was written. %s"
                         % (referral["referral_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    if [(p.get("precedent_id"), p.get("bearing")) for p in draft.get("precedents") or []] != [(p["precedent_id"], p["bearing"]) for p in body["precedents"]] \
            or [draft.get(k) for k in ("referral_needed", "refer_to_grade", "forcing_rules", "drafted_by")] \
            != [body[k] for k in ("referral_needed", "refer_to_grade", "forcing_rules", "drafted_by")] \
            or draft.get("authority_check_by_the_system") != {k: authority[k] for k in CHECKED}:
        raise SystemExit("The saved memo of referral %s, version %s, does not hold the precedents and the rules that were checked, or the system's "
                         "authority check has changed since the read. No reply was written. Read the memos saved on the referral before relying "
                         "on any of them." % (referral["referral_id"], draft["version"]))
    if authority["referral_needed"]:
        proposal = "Proposal: refer to the %s: forced by %s" % (_words(authority["refer_to_grade"]), " and ".join(authority["forced_by"]))
    else:
        proposal = "Proposal: no referral needed: %s may decide it without a referral" % referral["asked_by"]["name"]
    out = ["Summary"] + summary_lines(referral, authority, by_id, checked) + ["Saved: the draft memo was saved as version %s." % draft["version"],
                                                                              "", "Draft referral memo. For the deciding underwriter. Not issued.", "",
                                                                              "| # | Part | What the record gives | Mark | Note |", "|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in row) + " |" for n, row in enumerate(memo_rows(referral, authority, by_id, checked), start=1)]
    return "\n".join(out + ["", proposal])


if __name__ == "__main__":
    # python step.py "a message that names REF-6601"      prints the referral id
    print(find_referral_id(" ".join(sys.argv[1:])))
