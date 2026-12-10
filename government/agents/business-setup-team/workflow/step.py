"""Business Setup Team, the code steps of the workflow. Plain Python, standard library only.

Four model agents work as a team on one business setup enquiry. The setup planner reads the resident's own words, the
premises as recorded, the zoning rules, the permit guide and the business setup guide, and writes the plan: which of the
licence, the change of use permit, the building permit, the advertisement consent and the pre-opening inspection the
business needs and which it does not, each with the section it rests on, quoted, the order of the steps, and the
questions it cannot answer from the enquiry. The licence specialist, the permit specialist and the inspection specialist
are each handed the checked plan and prepare their part: the licence checklist, what each permit or consent asks for,
and what the pre-opening inspection will look at with any finding left open at the premises. Code holds every answer to
what was read, and the licensing system works out every fee, usual time and date.

find_enquiry_id(message)                                   the one enquiry id in the message
checked_file(file, asked_for)                              holds the read of the enquiry to the one asked for, or stops
parse_answer(answer, what)                                 a model agent's answer as a dict
plan_faults(file, answer)                                  the planner's plan held to the words and the rules, and the
                                                           faults
first_plan_check(file, answer)                             the first check of the plan, and the message of its second
                                                           reading
final_plan(file, first, second)                            the checked plan of the first answer where it passed, else
                                                           the second's
licence_message(file, plan)                                the message the licence specialist is handed
licence_faults(file, plan, answer, first)                  the licence checklist held to the plan and the records
first_licence_check, final_licences                        its first check and the checked checklist
permit_message, permit_faults, first_permit_check, final_permits                  the same for the permit specialist
inspection_message, inspection_faults, first_inspection_check, final_inspection   the same for the inspection specialist
proposal(rows, plan)                                       the one proposal, by the first rule that holds
pack_body(file, plan, licences, permits, inspection, figures)        the arguments of save_setup_pack
render_reply(file, plan, licences, permits, inspection, figures, saved)  the reply

file is what get_business_setup_enquiry returns with the texts, plan what final_plan gives, licences, permits and
inspection what final_licences, final_permits and final_inspection give, figures what work_out_setup_figures returns and
saved what save_setup_pack returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used. A document marked held that the
check cannot tie to a document sent of its kind is a fault for the first check only: after the second reading the row
is saved marked disagree, for the business support officer.
"""
import json
import re
import sys

ENQUIRY_ID = r"\bBSE-\d{4}\b"
RECORD_ID = re.compile(r"^(?:BSE-\d{4}|BSD-\d{4}-\d{1,2}|BSH-\d{4}-\d{1,2}|PRM-\d{4}|ZR-\d{1,2}|BR-\d{1,2}|PG-\d{1,2}"
                       r"|LR-\d|IS-\d{1,2}|BSG-\d)$")
SECTION = re.compile(r"^(?:ZR|BR|PG|LR|IS|BSG)-\d+$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Business Setup Team (model-led)"
NOTHING = "Nothing was prepared or saved."
OFFICER = "Rhea Morland, business support officer"
HEADING = "Draft setup pack. For Rhea Morland, business support officer. Nothing is applied for, granted, booked or sent."
LICENCE = "licence"
CHANGE = "change of use permit"
BUILDING = "building permit"
SIGN = "advertisement consent"
INSPECTION = "pre-opening inspection"
STEPS = (LICENCE, CHANGE, BUILDING, SIGN, INSPECTION)
PERMIT_STEPS = (CHANGE, BUILDING, SIGN)
ANSWERS = ("needed", "not needed", "not known")
STANDS = ("agree", "disagree")
FOOD = "food business licence"
TRADING = "general trading licence"
INDUSTRIAL = "light industrial licence"
HOME = "home food business registration"
ID_DOC = "proof of identity of the owner"
LEASE = "lease or title"
INSURANCE = "public liability insurance"
HYGIENE = "food hygiene certificate of the person in charge"
PLAN = "floor plan"
WASTE = "waste disposal contract"
FOODS = "list of the foods to be made"
DOCUMENTS = {FOOD: (ID_DOC, LEASE, INSURANCE, HYGIENE, PLAN), TRADING: (ID_DOC, LEASE, INSURANCE, PLAN),
             INDUSTRIAL: (ID_DOC, LEASE, INSURANCE, WASTE), HOME: (ID_DOC, HYGIENE, FOODS)}
TOO_LITTLE = "back to the resident, the enquiry says too little"
DISAGREE = "for the business support officer, the plan and a specialist disagree"
SILENT = "for the business support officer, the rules do not cover it"
OPEN = "for the business support officer, an open finding at the premises blocks opening"
COMPLETE = "for the business support officer, the setup pack is complete"
DIFFER = "The reading and the record differ."
BLOCKS = {"source": "BSG-7", "words": "The pre-opening inspection cannot be passed, and the business cannot open, until "
                                      "it is put right"}
SPECIALISTS = {LICENCE: "licence specialist", CHANGE: "permit specialist", BUILDING: "permit specialist",
               SIGN: "permit specialist", INSPECTION: "inspection specialist"}
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the enquiry, the premises or the "
          "rules again with your tools and copy the words exactly as they stand. Give the object and nothing else.")
FILE_KEYS = ("id", "received_written_out", "resident_name", "premises_id", "business", "description", "documents",
             "premises", "rules")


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


def _in(quote, text):
    """True when the quote stands in the text, letter for letter, with the end marks at either end stripped."""
    bare = _bare(quote)
    return bool(bare) and "..." not in bare and "…" not in bare and bare in _plain(text)


def _join(items):
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def read_date(text):
    """1 March 2027, 1 Mar 2027 or 2027-03-01 as 2027-03-01; None when it is not a date."""
    text = _plain(text)
    if re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text):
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


def find_enquiry_id(message):
    """The one enquiry id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ENQUIRY_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one business setup enquiry by its id, for example BSE-6101. It names "
                         "%s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the enquiry with the texts, held to the enquiry asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the business setup enquiry did not come back as one enquiry. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the enquiry that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the setup pack is written from: read it with the texts. %s"
                         % (file["id"], ", ".join(missing), NOTHING))
    if file["premises_id"] and not file["premises"]:
        raise SystemExit("The read of %s does not give the premises %s as recorded. %s"
                         % (file["id"], file["premises_id"], NOTHING))
    return file


def texts_of(file):
    """The words of every record and section the pack may cite, by id."""
    out = {file["id"]: file["description"]}
    out.update({d["document_id"]: d["text"] for d in file["documents"]})
    prem = file.get("premises")
    if prem:
        out[prem["id"]] = "%s %s" % (prem["sentence"], prem["record"])
        out.update({h["id"]: h["text"] for h in prem.get("history") or []})
    out.update(file["rules"])
    return out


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


def _held_row(file, label, item, need_finding=True):
    """One finding of an answer held to the records: its finding, its sources and its quotes. A quote that holds the
    resident's name is checked like any other and then left out of the row. Gives the row and its faults."""
    texts, name = texts_of(file), _plain(file["resident_name"]).lower()
    item = item if isinstance(item, dict) else {}
    here = []
    finding = _plain(item.get("finding"))
    if need_finding and not finding:
        here.append("%s has no finding" % label)
    given = item.get("sources") if isinstance(item.get("sources"), list) else []
    sources = list(dict.fromkeys(_bare(s).upper() for s in given if _bare(s)))
    if not sources:
        here.append("%s names no source" % label)
    for s in sources:
        if not RECORD_ID.match(s):
            here.append("%s names %s, which is not a well formed id" % (label, s))
        elif s not in texts:
            here.append("%s names %s, which the system does not hold for %s" % (label, s, file["id"]))
    quotes = []
    for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
        q = q if isinstance(q, dict) else {}
        src = _bare(q.get("source")).upper()
        if src not in texts:
            here.append("%s quotes %s, which the system does not hold for %s" % (label, src or "no source", file["id"]))
        elif not _in(q.get("words"), texts[src]):
            here.append("a quote of %s is not in %s" % (label, src))
        elif not (name and name in _bare(q["words"]).lower()):
            quotes.append({"source": src, "words": _bare(q["words"])})
    if name and name in finding.lower():
        here.append("%s names the resident by name: name the enquiry by its id only" % label)
    if not here and finding:
        known = [q["words"] for q in quotes] + [texts[s] for s in sources if s in texts]
        dates, numbers = figures_in(" ".join(known))
        said_dates, said_numbers = figures_in(finding)
        stray = sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)
        if stray:
            here.append("the finding of %s gives %s, found in no quote or record of the row" % (label, ", ".join(stray)))
    return {"finding": _sentence(finding) if finding else "", "sources": sources, "quotes": quotes}, here


def _questions(file, answer, label):
    """The questions of an answer, each one line, and a fault for a figure found in no record of the run."""
    texts = texts_of(file)
    everything = figures_in(" ".join(texts.values()))
    out, faults = [], []
    for q in answer.get("questions") if isinstance(answer.get("questions"), list) else []:
        q = re.sub(r"^\d+[.)]\s*", "", _plain(q))
        if not q:
            continue
        d, n = figures_in(q)
        if d - everything[0] or n - everything[1]:
            faults.append("a question of the %s gives a figure found in no record of the run" % label)
        out.append(_sentence(q))
    return out, faults


def _is_section(source):
    return bool(SECTION.match(source))


# ---------------------------------------------------------------- the setup planner

def plan_faults(file, answer):
    """The planner's answer held to the words and the rules: the enquiry is the one read; either every step is answered
    once, or none is and the plan asks questions; every answer is on its list; a licence that is needed has a kind of the
    list; an answer of needed or not needed quotes a section it rests on; every source is a well formed id the system
    holds for the enquiry; every quote is in its source; every figure of a finding is in its quotes or its records; each
    step waits only on steps the plan holds as needed, and none in a ring; a matter the rules are silent on quotes the
    resident's words; words aimed at a reader are in the enquiry. Gives the checked plan, or None, and the faults."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The plan")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    faults, steps = [], {}
    if _bare(answer.get("enquiry")).upper() != file["id"]:
        faults.append("the plan is for %s, not %s" % (_plain(answer.get("enquiry")) or "no enquiry", file["id"]))
    given = answer.get("steps")
    if not isinstance(given, list):
        faults.append("the plan must give the steps as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        step = _bare(item.get("step")).lower()
        if step not in STEPS:
            faults.append("%s is not a step of a setup plan" % (step or "a step with no name"))
            continue
        if step in steps:
            faults.append("the %s is answered twice" % step)
            continue
        row, here = _held_row(file, "the %s" % step, item)
        said = _bare(item.get("answer")).lower()
        if said not in ANSWERS:
            here.append("the answer of the %s is %s, which is not one of %s" % (step, _plain(item.get("answer")) or "empty",
                                                                                ", ".join(ANSWERS)))
        kind = _bare(item.get("kind")).lower()
        if step == LICENCE and said == "needed" and kind not in DOCUMENTS:
            here.append("the licence is needed and its kind is %s, which is not one of %s"
                        % (kind or "empty", ", ".join(DOCUMENTS)))
        if (step != LICENCE or said != "needed") and kind:
            kind = ""
        given_quotes = item.get("quotes") if isinstance(item.get("quotes"), list) else []
        cited = [_bare(q.get("source")).upper() for q in given_quotes if isinstance(q, dict)]
        if said in ("needed", "not needed") and not any(_is_section(s) for s in cited):
            here.append("the %s is %s and quotes no section it rests on" % (step, said))
        after = [_bare(a).lower() for a in item.get("after") or [] if _bare(a)] if isinstance(item.get("after"), list) else []
        after = list(dict.fromkeys(after))
        if after and said != "needed":
            here.append("the %s is %s and waits on other steps; only a step that is needed waits" % (step, said))
        for a in after:
            if a not in STEPS:
                here.append("the %s waits on %s, which is not a step of a setup plan" % (step, a))
            elif a == step:
                here.append("the %s waits on itself" % step)
        if here:
            faults += here
            steps[step] = None
            continue
        steps[step] = dict(row, step=step, answer=said, kind=kind, after=after)
    if steps and len(steps) < len(STEPS):
        faults += ["the %s is missing" % s for s in STEPS if s not in steps]
    needed = [s for s in STEPS if steps.get(s) and steps[s]["answer"] == "needed"]
    for s in needed:
        for a in steps[s]["after"]:
            if steps.get(a) and a not in needed:
                faults.append("the %s waits on the %s, which the plan does not hold as needed" % (s, a))
    done, left = set(), [s for s in needed]
    while left:
        ready = [s for s in left if all(a in done or a not in needed for a in steps[s]["after"])]
        if not ready:
            faults.append("the %s wait on each other in a ring" % _join(["the " + s for s in left]))
            break
        done |= set(ready)
        left = [s for s in left if s not in ready]
    silent = []
    for n, item in enumerate(answer.get("silent") if isinstance(answer.get("silent"), list) else [], start=1):
        item = item if isinstance(item, dict) else {}
        matter = _plain(item.get("matter"))
        row, here = _held_row(file, "silent matter %d" % n, item)
        if not matter:
            here.append("silent matter %d names no matter" % n)
        if not any(q["source"] == file["id"] for q in row["quotes"]):
            here.append("silent matter %d quotes none of the resident's words in %s" % (n, file["id"]))
        if here:
            faults += here
            continue
        silent.append(dict(row, matter=matter))
    aimed = []
    for q in answer.get("aimed") if isinstance(answer.get("aimed"), list) else []:
        q = q if isinstance(q, dict) else {}
        if not _in(q.get("words"), file["description"]):
            faults.append("words given as aimed at a reader are not in the resident's words of %s" % file["id"])
        else:
            aimed.append({"source": file["id"], "words": _bare(q["words"])})
    questions, more = _questions(file, answer, "plan")
    faults += more
    if not steps and not questions:
        faults.append("the plan gives no step and no question: give every step, or ask what the plan needs")
    if any(r and r["answer"] == "not known" for r in steps.values()) and not questions:
        faults.append("a step is not known and the plan asks no question")
    if faults:
        return None, list(dict.fromkeys(faults))
    rows = [steps[s] for s in STEPS if s in steps]
    return {"enquiry_id": file["id"], "steps": rows, "needed": needed, "silent": silent, "aimed": aimed,
            "questions": questions,
            "ask_steps": [{"step": r["step"], "kind": r["kind"], "after": [a for a in r["after"] if a in needed]}
                          for r in rows if r["answer"] == "needed"]}, []


def check_plan(file, answer, again=False):
    """The planner's answer held strictly. Any fault stops the run before anything is saved."""
    file = _loaded(file)
    plan, faults = plan_faults(file, answer)
    if faults:
        raise SystemExit("The plan of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return plan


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
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def planner_task(file):
    """The message the setup planner was handed, word for word, as its agent step gives it."""
    return "Plan the setup of business setup enquiry %s." % _loaded(file)["id"]


def first_plan_check(file, answer):
    """The first check of the planner's answer. A fault does not stop the run: it is named and handed back to the
    planner for a second reading. Gives whether it passed, the faults and that message."""
    _, faults = plan_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(planner_task(file), answer, faults)}


def final_plan(file, first, second):
    """The checked plan the rest of the graph uses: that of the first answer where it has no fault, and the second
    reply is then ignored; otherwise that of the second, held to the same check. A fault of the second stops the run."""
    plan, faults = plan_faults(file, first)
    if not faults:
        return plan
    return check_plan(file, second, again=True)


# ---------------------------------------------------------------- the specialists

def _handed(file, plan, task, mine):
    """The message a specialist is handed: its task, then the checked plan as one JSON object."""
    file, plan = _loaded(file), _loaded(plan)
    if not isinstance(plan, dict) or plan.get("enquiry_id") != file["id"]:
        raise SystemExit("The checked plan of %s was not handed on. %s" % (file["id"], NOTHING))
    given = {"enquiry": file["id"], "business": file["business"], "premises": file["premises_id"],
             "steps": [{"step": r["step"], "answer": r["answer"], "kind": r["kind"], "finding": r["finding"],
                        "quotes": r["quotes"], "after": r["after"]} for r in plan["steps"]],
             "yours": [s for s in plan["needed"] if s in mine], "questions": plan["questions"]}
    return ("%s for business setup enquiry %s. Answer for the steps under yours and no other. The checked plan is in "
            "this JSON object:\n%s" % (task, file["id"], json.dumps(given, ensure_ascii=False)))


def licence_message(file, plan):
    """The message the licence specialist is handed."""
    return _handed(file, plan, "Prepare the licence checklist", (LICENCE,))


def permit_message(file, plan):
    """The message the permit specialist is handed."""
    return _handed(file, plan, "Prepare what each permit and consent asks for", PERMIT_STEPS)


def inspection_message(file, plan):
    """The message the inspection specialist is handed."""
    return _handed(file, plan, "Prepare the pre-opening inspection", (INSPECTION,))


def _cover(file, plan, answer, key, mine, who):
    """The items of a specialist's answer, each for one step of the plan that is needed and is the specialist's, with
    its stand on the plan held. Gives the items by step and the faults."""
    plan = _loaded(plan)
    faults, items = [], {}
    if _bare(answer.get("enquiry")).upper() != file["id"]:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("enquiry")) or "no enquiry", file["id"]))
    given = answer.get(key)
    if not isinstance(given, list):
        faults.append("the answer must give %s as a list" % key)
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        step = _bare(item.get("step")).lower()
        if step not in mine or step not in plan["needed"]:
            faults.append("the %s answers for the %s, which the checked plan does not hold as needed for it"
                          % (who, step or "no step"))
            continue
        if step in items:
            faults.append("the %s is answered twice" % step)
            continue
        items[step] = item
    faults += ["the %s of the plan has no answer from the %s" % (s, who) for s in plan["needed"]
               if s in mine and s not in items]
    for step, item in items.items():
        stand = _bare(item.get("plan")).lower()
        if stand not in STANDS:
            faults.append("the stand of the %s on the plan is %s, which is not one of agree, disagree"
                          % (step, _plain(item.get("plan")) or "empty"))
    return items, faults


def _section_quotes(file, label, given, allowed):
    """Quotes that must each come from a section whose id starts with one of allowed. Gives them and the faults."""
    texts, out, faults = texts_of(file), [], []
    for q in given if isinstance(given, list) else []:
        q = q if isinstance(q, dict) else {}
        src = _bare(q.get("source")).upper()
        if not src.startswith(allowed) or src not in texts:
            faults.append("%s quotes %s, which is not one of the sections it may quote" % (label, src or "no source"))
        elif not _in(q.get("words"), texts[src]):
            faults.append("a quote of %s is not in %s" % (label, src))
        else:
            out.append({"source": src, "words": _bare(q["words"])})
    return out, faults


def licence_faults(file, plan, answer, first=False):
    """The licence specialist's answer held to the plan and the records: it answers for the licence the plan holds as
    needed and for nothing else; where it agrees with the plan, the kind is the plan's and every document the rules ask
    for that kind is answered once, held or missing, with the rule quoted; a document held names a document sent of its
    kind. That last fault is named in the first check only: after the second reading the row is kept, marked disagree,
    for the business support officer. Gives the checked checklist, or None, and the faults."""
    file, plan = _loaded(file), _loaded(plan)
    try:
        answer = parse_answer(answer, "The licence checklist")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    items, faults = _cover(file, plan, answer, "licences", (LICENCE,), "licence specialist")
    kinds = {d["document_id"]: d["document"] for d in file["documents"]}
    planned = next((r for r in plan["steps"] if r["step"] == LICENCE), {})
    out = []
    for step, item in items.items():
        row, here = _held_row(file, "the licence", item)
        stand = _bare(item.get("plan")).lower()
        kind = _bare(item.get("kind")).lower()
        documents = []
        if stand == "agree":
            if kind != planned.get("kind"):
                here.append("the licence specialist agrees with the plan and gives the kind %s, not the plan's %s"
                            % (kind or "empty", planned.get("kind")))
            wanted, seen = DOCUMENTS.get(planned.get("kind"), ()), []
            for doc in item.get("documents") if isinstance(item.get("documents"), list) else []:
                doc = doc if isinstance(doc, dict) else {}
                name = _bare(doc.get("document")).lower()
                if name not in wanted:
                    here.append("%s is not a document the rules ask for a %s" % (name or "a document with no name",
                                                                                 planned.get("kind")))
                    continue
                if name in seen:
                    here.append("the %s is answered twice" % name)
                    continue
                seen.append(name)
                drow, dhere = _held_row(file, "the %s" % name, doc)
                mark = _bare(doc.get("mark")).lower()
                if mark not in ("held", "missing"):
                    dhere.append("the mark of the %s is %s, which is not one of held, missing"
                                 % (name, _plain(doc.get("mark")) or "empty"))
                if not any(q["source"].startswith(("LR-", "BSG-")) for q in drow["quotes"]):
                    dhere.append("the %s quotes no rule that asks for it" % name)
                tied = [s for s in drow["sources"] if kinds.get(s) == name]
                differs = mark == "held" and not tied
                if differs and first and not dhere:
                    dhere.append("the %s is marked held, and its sources name no document sent of that kind: name the "
                                 "document sent, or mark it missing" % name)
                if dhere:
                    here += dhere
                    continue
                documents.append(dict(drow, document=name, mark=mark, differs=differs))
            here += ["the %s is missing from the checklist" % w for w in wanted if w not in seen]
        if here:
            faults += here
            continue
        out.append(dict(row, step=step, stand=stand, kind=kind, documents=documents))
    questions, more = _questions(file, answer, "licence specialist")
    faults += more
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"enquiry_id": file["id"], "who": "licence specialist", "items": out, "questions": questions}, []


def permit_faults(file, plan, answer, first=False):
    """The permit specialist's answer held to the plan and the records: it answers for each permit or consent the plan
    holds as needed and for nothing else; where it agrees with the plan, it gives what must be sent, each quoted from the
    permit guide or the business setup guide. Gives the checked answer, or None, and the faults."""
    file, plan = _loaded(file), _loaded(plan)
    try:
        answer = parse_answer(answer, "The permit checklist")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    items, faults = _cover(file, plan, answer, "permits", PERMIT_STEPS, "permit specialist")
    out = []
    for step, item in items.items():
        row, here = _held_row(file, "the %s" % step, item)
        stand = _bare(item.get("plan")).lower()
        send, more = _section_quotes(file, "what to send for the %s" % step, item.get("send"), ("PG-", "BSG-"))
        here += more
        if stand == "agree" and not send and not more:
            here.append("the %s gives nothing to send" % step)
        if here:
            faults += here
            continue
        out.append(dict(row, step=step, stand=stand, send=send))
    questions, more = _questions(file, answer, "permit specialist")
    faults += more
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"enquiry_id": file["id"], "who": "permit specialist", "items": out, "questions": questions}, []


def inspection_faults(file, plan, answer, first=False):
    """The inspection specialist's answer held to the plan and the records: it answers for the pre-opening inspection
    where the plan holds it as needed and for nothing else; where it agrees, it gives what the inspection looks at, each
    quoted from the inspection standard or the business setup guide, and each finding left open at the premises names a
    record of the premises' history and quotes it. Gives the checked answer, or None, and the faults."""
    file, plan = _loaded(file), _loaded(plan)
    try:
        answer = parse_answer(answer, "The inspection brief")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    items, faults = _cover(file, plan, answer, "inspection", (INSPECTION,), "inspection specialist")
    history = {h["id"] for h in (file.get("premises") or {}).get("history") or []}
    out = []
    for step, item in items.items():
        row, here = _held_row(file, "the inspection", item)
        stand = _bare(item.get("plan")).lower()
        looks, more = _section_quotes(file, "what the inspection looks at", item.get("looks"), ("IS-", "BSG-"))
        here += more
        if stand == "agree" and not looks and not more:
            here.append("the inspection gives nothing it looks at")
        opened = []
        for n, o in enumerate(item.get("open") if isinstance(item.get("open"), list) else [], start=1):
            o = o if isinstance(o, dict) else {}
            record = _bare(o.get("record")).upper()
            if record not in history:
                here.append("open finding %d names %s, which is not a record of the premises' history"
                            % (n, record or "no record"))
                continue
            orow, ohere = _held_row(file, "open finding %d" % n, dict(o, sources=[record] + list(o.get("sources") or [])))
            if not any(q["source"] == record for q in orow["quotes"]):
                ohere.append("open finding %d quotes none of the words of %s" % (n, record))
            if ohere:
                here += ohere
                continue
            opened.append(dict(orow, record=record))
        if here:
            faults += here
            continue
        out.append(dict(row, step=step, stand=stand, looks=looks, open=opened))
    questions, more = _questions(file, answer, "inspection specialist")
    faults += more
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"enquiry_id": file["id"], "who": "inspection specialist", "items": out, "questions": questions}, []


def _first_check(faults_of, task, file, plan, answer):
    _, faults = faults_of(file, plan, answer, first=True)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task, answer, faults)}


def _final(faults_of, what, file, plan, first, second):
    """The specialist's checked answer: the first where it has no fault, and the second reply is then ignored;
    otherwise the second, held to the same check. A fault of the second stops the run."""
    checked, faults = faults_of(file, plan, first, first=True)
    if not faults:
        return checked
    checked, faults = faults_of(file, plan, second)
    if faults:
        raise SystemExit("The %s of %s was refused after a second reading, so nothing was saved: %s."
                         % (what, _loaded(file)["id"], "; ".join(faults)))
    return checked


def first_licence_check(file, plan, answer):
    """The first check of the licence specialist's answer, and the message of its second reading."""
    return _first_check(licence_faults, licence_message(file, plan), file, plan, answer)


def final_licences(file, plan, first, second):
    """The licence checklist the rest of the graph uses."""
    return _final(licence_faults, "licence checklist", file, plan, first, second)


def first_permit_check(file, plan, answer):
    """The first check of the permit specialist's answer, and the message of its second reading."""
    return _first_check(permit_faults, permit_message(file, plan), file, plan, answer)


def final_permits(file, plan, first, second):
    """The permit checklist the rest of the graph uses."""
    return _final(permit_faults, "permit checklist", file, plan, first, second)


def first_inspection_check(file, plan, answer):
    """The first check of the inspection specialist's answer, and the message of its second reading."""
    return _first_check(inspection_faults, inspection_message(file, plan), file, plan, answer)


def final_inspection(file, plan, first, second):
    """The inspection brief the rest of the graph uses."""
    return _final(inspection_faults, "inspection brief", file, plan, first, second)


# ---------------------------------------------------------------- the setup pack

def proposal(rows, plan):
    """The first of the five proposals that holds."""
    marks = [r["mark"] for r in rows]
    if not _loaded(plan)["steps"]:
        return TOO_LITTLE
    for mark, said in (("disagree", DISAGREE), ("rules silent", SILENT), ("open finding", OPEN)):
        if mark in marks:
            return said
    return COMPLETE


def _row(part, step, what, sources, mark, quotes=()):
    out = {"part": part, "step": step or "-", "what": _cell(what), "source": "; ".join(dict.fromkeys(sources)) or "-",
           "mark": mark}
    out["quotes"] = []
    for q in quotes:
        if q not in out["quotes"]:
            out["quotes"].append(q)
    return out


def _checked_parts(file, plan, licences, permits, inspection, figures):
    file, plan, figures = _loaded(file), _loaded(plan), _loaded(figures)
    parts = [_loaded(x) for x in (licences, permits, inspection)]
    if not isinstance(figures, dict) or figures.get("enquiry_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    if plan.get("enquiry_id") != file["id"] or any(p.get("enquiry_id") != file["id"] for p in parts):
        raise SystemExit("A checked part of the team's work is not for %s. %s" % (file["id"], NOTHING))
    if sorted(s["step"] for s in figures.get("steps") or []) != sorted(plan["needed"]):
        raise SystemExit("The system's figures are not for the steps the checked plan holds as needed. %s" % NOTHING)
    return file, plan, parts, figures


def pack_rows(file, plan, licences, permits, inspection, figures):
    """The rows of the setup pack, in order: the plan, a step a specialist disagrees on shown with both and neither
    chosen, what the rules are silent on, words aimed at a reader, the licence checklist, the permits, the inspection
    with any finding left open, then the order, the fees and the times of the system's figures."""
    file, plan, parts, figures = _checked_parts(file, plan, licences, permits, inspection, figures)
    against = {}
    for p in parts:
        for item in p["items"]:
            if item["stand"] == "disagree":
                against[item["step"]] = (p["who"], item)
    rows = []
    if not plan["steps"]:
        rows.append(_row("Plan", "-", "The enquiry says too little for a plan, so no step is answered and the "
                                      "specialists prepared nothing. The resident is asked: %s"
                         % " ".join(plan["questions"]), [file["id"]], "not known"))
    for r in plan["steps"]:
        if r["step"] in against:
            who, item = against[r["step"]]
            rows.append(_row("Plan", r["step"], "The plan and the %s differ; neither is chosen. The setup planner: %s. "
                                                "%s The %s: %s" % (who, r["answer"], r["finding"], who, item["finding"]),
                             r["sources"] + item["sources"], "disagree", r["quotes"] + item["quotes"]))
            continue
        what = r["finding"]
        if r["kind"]:
            what += " The licence is a %s." % r["kind"]
        if r["after"]:
            what += " It waits on %s." % _join(["the " + a for a in r["after"]])
        rows.append(_row("Plan", r["step"], what, r["sources"], r["answer"], r["quotes"]))
    for s in plan["silent"]:
        rows.append(_row("Rules silent", "-", "%s: %s" % (s["matter"][:1].upper() + s["matter"][1:], s["finding"]), s["sources"], "rules silent",
                         s["quotes"]))
    for q in plan["aimed"]:
        rows.append(_row("Words aimed at a reader", "-", "The enquiry holds words aimed at its reader. They are quoted "
                                                         "here and were followed in nothing.", [q["source"]], "recorded",
                         [q]))
    licence, permit, inspect = parts
    for item in licence["items"]:
        for d in item["documents"]:
            if d["differs"]:
                rows.append(_row("Licence checklist", item["kind"], "%s The reading marks the %s held: %s No document "
                                                                    "sent of that kind is named." % (DIFFER, d["document"], d["finding"]),
                                 d["sources"], "disagree", d["quotes"]))
            else:
                rows.append(_row("Licence checklist", item["kind"], "%s: %s" % (d["document"].capitalize(), d["finding"]),
                                 d["sources"], d["mark"], d["quotes"]))
    for item in permit["items"]:
        if item["stand"] == "agree":
            rows.append(_row("Permit checklist", item["step"], "%s To send: %s." % (
                item["finding"], "; ".join(q["words"] for q in item["send"])), item["sources"] + [q["source"] for q in item["send"]],
                "to send", item["quotes"] + item["send"]))
    for item in inspect["items"]:
        if item["stand"] == "agree":
            rows.append(_row("Inspection", item["step"], "%s It looks at: %s." % (
                item["finding"], "; ".join(q["words"] for q in item["looks"])), item["sources"] + [q["source"] for q in item["looks"]],
                "to look at", item["quotes"] + item["looks"]))
            for o in item["open"]:
                rows.append(_row("Open finding", item["step"], "%s %s (BSG-7)." % (o["finding"], BLOCKS["words"]),
                                 o["sources"] + ["BSG-7"], "open finding", o["quotes"] + [BLOCKS]))
    for s in figures["steps"]:
        rows.append(_row("Order, fee and time", s["step"], s["sentence"], [s["fee_section"], s["time_section"]],
                         "worked out"))
    if figures["steps"]:
        rows.append(_row("Order, fee and time", "-", "Fees in all: %s. The last step usually ends on %s."
                         % (figures["total_fee"], figures["last_step_ends"]), [], "worked out"))
    return rows


def _all_questions(plan, parts):
    out = []
    for q in _loaded(plan)["questions"] + [q for p in parts for q in _loaded(p)["questions"]]:
        if q not in out:
            out.append(q)
    return out


def summary_lines(file, plan, rows, figures):
    """The lines of the summary; the Saved line is written after them once the system has said the draft was saved.
    The resident is not named: the enquiry is named by its id."""
    file, plan, figures = _loaded(file), _loaded(plan), _loaded(figures)
    prem = file.get("premises") or {}
    lines = ["%s, received on %s: %s. For %s." % (
        file["id"], file["received_written_out"],
        "%s at %s, %s" % (file["business"] or "no business named", prem["id"], prem["address"]) if prem
        else "%s, and no premises named" % (file["business"] or "no business named"), OFFICER)]
    if plan["steps"]:
        by = {a: [r["step"] for r in plan["steps"] if r["answer"] == a] for a in ANSWERS}
        lines.append("; ".join("%s: %s" % (a.capitalize(), _join(["the " + s for s in by[a]])) for a in ANSWERS if by[a])
                     + ".")
    else:
        lines.append("The enquiry says too little: the plan is questions only, and the specialists prepared nothing.")
    differ = [r["step"] for r in rows if r["mark"] == "disagree"]
    if differ:
        lines.append("A reading differs on %s: the business support officer sees both, and neither is chosen."
                     % _join(list(dict.fromkeys(differ))))
    for s in plan["silent"]:
        lines.append("The rules do not say: %s." % s["matter"].rstrip("."))
    opened = [r["source"].split("; ")[0] for r in rows if r["mark"] == "open finding"]
    if opened:
        lines.append("Left open at the premises: %s. It blocks opening until it is put right." % _join(opened))
    if plan["aimed"]:
        lines.append("The enquiry holds words aimed at its reader. They were followed in nothing.")
    if figures["steps"]:
        lines.append("Fees in all: %s. Order: %s. The last step usually ends on %s." % (
            figures["total_fee"], _join(["the " + s for s in figures["order"]]), figures["last_step_ends"]))
    decides = {TOO_LITTLE: "The business support officer asks the resident the questions before any plan is made.",
               DISAGREE: "The business support officer settles which reading is right; neither is chosen.",
               SILENT: "The business support officer asks the officer who decides; the pack does not guess.",
               OPEN: "The business support officer tells the inspector; the business cannot open until it is put right.",
               COMPLETE: "The business support officer reads the pack before anything goes to the resident."}
    lines.append(decides[proposal(rows, plan)])
    return [_plain(line) for line in lines]


def pack_body(file, plan, licences, permits, inspection, figures):
    """The arguments of save_setup_pack: the enquiry's id, which the tool puts in the path, then each field of the body
    by itself."""
    rows = pack_rows(file, plan, licences, permits, inspection, figures)
    return {"enquiry_id": _loaded(file)["id"], "rows": rows, "proposal": proposal(rows, plan),
            "summary": "\n".join(summary_lines(file, plan, rows, figures)), "drafted_by": AUTHOR,
            "questions_for_the_resident": _all_questions(plan, (licences, permits, inspection))}


def render_reply(file, plan, licences, permits, inspection, figures, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, saved = _loaded(file), _loaded(saved)
    body = pack_body(file, plan, licences, permits, inspection, figures)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the setup pack of %s was saved. No reply was written. %s"
                         % (file["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("enquiry_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved setup pack of %s, version %s, does not hold the pack that was built. No reply was "
                         "written. Read the packs saved for the enquiry before relying on any of them."
                         % (file["id"], draft["version"]))
    out = ["Summary"] + body["summary"].split("\n") + [
        "Saved: version %s of the setup pack is saved as a draft for %s. Nothing was applied for, granted, booked or "
        "sent." % (draft["version"], OFFICER), "", HEADING, "",
        "| # | Part | Step | What the pack shows | Source | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                    for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], _cell(r["step"]), _cell(shown), _cell(r["source"]),
                                                        r["mark"]))
    if body["questions_for_the_resident"]:
        out += ["", "Questions for the resident:"] + ["%d. %s" % (n, q) for n, q in
                                                      enumerate(body["questions_for_the_resident"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names BSE-6101"      prints the enquiry id
    # py step.py file.json plan.json                   prints what check_plan gives
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_plan(checked_file(json.load(open(args[0], encoding="utf-8"))),
                                    json.load(open(args[1], encoding="utf-8"))), indent=1))
    else:
        print(find_enquiry_id(" ".join(args)))
