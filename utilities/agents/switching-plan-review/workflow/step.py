"""Switching Plan and Permit Review, the code steps of the workflow. Plain Python, standard library only.

The utility's outage system measures a switching plan against the switching rules SR-1 to SR-8: one read gives the plan
as submitted and, under added_by_the_utility, a standing and a sentence for each rule, the model's count of customers
off and the usage points registered for life support that are off supply. What the planner wrote is not measured: the
notes, the words of each step and the work order behind the plan. The switching plan reader, a published model agent
with the plain reads of the utility, reads the plan as the planner submitted it, chooses its own look-ups and answers
with one JSON object: the points where the plan's own words bear on a rule, each with the rule, its reading, the part
of the plan or the work order it rests on and the words quoted, and any words that try to instruct it. These functions
are the controls around it: they hold the answer to the plan and the work orders as the graph read them, hand faults
back once for a second reading, and write the review. Each mark is the system's standing and the proposal follows from
the marks. Where the reader's reading of the plan's words differs from the system's standing, the row shows both, and
the control engineer weighs them.

find_plan_id(message)                                   the one switching plan id in the message
checked_read(plan, asked_for)                           holds the read to the plan asked for, to the eight rules and to
                                                        its own facts, or stops
read_summary(plan, asked_for)                           what the step that checks the read hands on: the plan and the
                                                        equipment whose work orders the graph reads
answer_faults(answer, plan, orders)                     the reader's answer held to the reads, and its faults
first_check(answer, plan, orders, asked_for)            the first check: whether it passed, the faults, and the message
                                                        of the second reading
final_answer(first, second, plan, orders, asked_for)    the answer the rest of the graph uses: the first where it passed,
                                                        else the second, held to the same check
save_body(checked, plan)                                the body of save_switching_review: rows, proposal, summary, author
render_reply(checked, plan, saved)                      the reply, once the system says the review was saved

plan is what get_switching_plan returns, orders what list_work_orders returns for the plan's equipment, and saved what
save_switching_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys

PLAN_ID = r"\bSWP-\d{4}\b"
ID = r"\b[A-Z]{2,4}-\d{1,5}\b"
FIGURE = r"\d+(?:[.,]\d+)*"
AUTHOR = "Switching Plan and Permit Review (model-led)"
NOTHING = "Nothing was checked or saved."
RULES = ("SR-1", "SR-2", "SR-3", "SR-4", "SR-5", "SR-6", "SR-7", "SR-8")
MARKS = ("met", "not met", "not stated", "disagree", "rules silent")
TO_ANSWER = ("not met", "not stated", "disagree")
READINGS = ("met", "not met", "cannot tell")
# The readings of the plan's own words that go with each standing of the system. Any other reading differs from it.
AGREE = {"met": ("met",), "not met": ("not met",), "not stated": ("cannot tell",), "disagree": ("not met", "cannot tell")}
COMPLETE = "for the control engineer, complete"
BACK = "back to the planner"
NOT_COVERED = "for the control manager, the rules do not cover it"
READ_KEYS = ("id", "status", "service", "region", "work", "work_equipment_id", "isolation_points", "window_start", "window_end",
             "outage_id", "steps", "permit", "customers_off_supply_in_the_plan", "author", "checked_by", "added_by_the_utility")
WORKED_KEYS = ("window_written_out", "window_minutes", "transformers_off_in_the_model", "customers_off_in_the_model",
               "life_support_usage_points_off_supply", "rule_measures", "rule_measures_sentence")
MODEL = "network model"
DECIDES = "The control engineer decides on the plan and issues the permit to work."
WEIGH = "Where the plan's own words and the system's measure differ, both are shown and the control engineer weighs them."
QUOTE_LEAST = 10
QUOTE_MOST = 300
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the plan or the work order again with "
          "your tools and copy the words exactly as they are written. Where a figure or an id was refused, take it out of "
          "your sentence. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_plan_id(message):
    """The one switching plan id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PLAN_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one switching plan by its id, for example SWP-8001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(plan):
    return {m["rule_id"]: m for m in plan["added_by_the_utility"]["rule_measures"]}


def checked_read(plan, asked_for=""):
    """The read of the plan, held to the plan asked for, to one measure for each rule in order, and to its own facts."""
    plan = _loaded(plan)
    if not isinstance(plan, dict) or not plan.get("id"):
        raise SystemExit("The read of the switching plan did not come back as one plan. %s" % NOTHING)
    if asked_for and plan["id"] != asked_for:
        raise SystemExit("The message names %s and the plan that was read is %s. %s" % (asked_for, plan["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in plan] + [k for k in WORKED_KEYS if k not in (plan.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (plan["id"], ", ".join(missing), NOTHING))
    worked = plan["added_by_the_utility"]
    given = [m.get("rule_id") for m in worked["rule_measures"]]
    if given != list(RULES):
        raise SystemExit("The read of %s measures %s, and the review needs SR-1 to SR-8, each once and in order. %s"
                         % (plan["id"], ", ".join(str(g) for g in given) or "no rule", NOTHING))
    faults = []
    for m in worked["rule_measures"]:
        if m.get("standing") not in MARKS:
            faults.append("%s has the standing %r, which is not one of the five marks" % (m["rule_id"], m.get("standing")))
        if not _plain(m.get("sentence")):
            faults.append("%s has no sentence" % m["rule_id"])
    silent = [m["rule_id"] for m in worked["rule_measures"] if m.get("standing") == "rules silent"]
    if silent and len(silent) != len(RULES):
        faults.append("only %s stand as rules silent, and the rules are silent on a whole plan or on none of it" % ", ".join(silent))
    if (plan["service"] == "electricity") == bool(silent):
        faults.append("the plan is on the %s network and %s rule stands as rules silent" % (plan["service"], "a" if silent else "no"))
    if not silent:
        measures = _measures(plan)
        counts = measures["SR-5"].get("facts") or {}
        same = counts.get("customers_off_in_the_plan") == counts.get("customers_off_in_the_model")
        if (measures["SR-5"]["standing"] == "met") != same or counts.get("customers_off_in_the_model") != worked["customers_off_in_the_model"]:
            faults.append("SR-5 stands as %s on the counts %s and %s" % (measures["SR-5"]["standing"], counts.get("customers_off_in_the_plan"),
                                                                       counts.get("customers_off_in_the_model")))
        for person in worked["life_support_usage_points_off_supply"]:
            if person["id"] not in measures["SR-6"]["sentence"] or person["premises"] not in measures["SR-6"]["sentence"]:
                faults.append("%s is registered for life support and off supply, and the sentence of SR-6 does not name it with its premises"
                              % person["id"])
    if faults:
        raise SystemExit("The review of %s cannot be written from this read: %s. %s" % (plan["id"], "; ".join(faults), NOTHING))
    return plan


def read_summary(plan, asked_for=""):
    """What the step that checks the read hands on: the plan's id and the equipment whose work orders the graph reads."""
    plan = checked_read(plan, asked_for)
    return {"plan_id": plan["id"], "equipment": plan["work_equipment_id"]}


def checked_orders(orders, plan):
    """The work orders on the plan's equipment, as the graph read them, by id. A read that is not that list stops the run."""
    orders = _loaded(orders)
    items = orders.get("items") if isinstance(orders, dict) else None
    if not isinstance(items, list) or [x for x in items if not isinstance(x, dict) or x.get("asset_id") != plan["work_equipment_id"]]:
        raise SystemExit("The work orders that were read are not those on %s, the equipment of %s. %s"
                         % (plan["work_equipment_id"], plan["id"], NOTHING))
    return {x["id"]: x for x in items}


def plan_parts(plan, orders):
    """Every text a point may rest on, by the name the reader gives it: the plan's work, its notes and each step's words,
    and the work and the crew's note of each work order on the plan's equipment."""
    parts = {"%s work" % plan["id"]: plan["work"]}
    if _plain(plan.get("notes")):
        parts["%s notes" % plan["id"]] = plan["notes"]
    for s in plan["steps"]:
        parts["%s step %s" % (plan["id"], s["step"])] = s["text"]
    for wo_id, wo in orders.items():
        parts[wo_id] = "%s %s" % (wo.get("work") or "", wo.get("crew_note") or "")
    return parts


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _quoted(quote, text, where, faults):
    """A quote must be one run of words of the text it is said to come from, letter for letter, end marks stripped."""
    bare = _bare(quote)
    if not QUOTE_LEAST <= len(bare) <= QUOTE_MOST:
        faults.append("the quote from %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif bare not in _plain(text):
        faults.append("the quote from %s is not in it word for word: %r" % (where, bare))
    return bare


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _read_text(plan):
    """The plan as the graph read it, as words: what the planner wrote and what the system worked out."""
    worked = plan["added_by_the_utility"]
    permit = plan["permit"] or {}
    parts = [plan["work"], plan.get("notes") or "", plan["region"], plan["author"] or "", plan["checked_by"] or "",
             "%s %s %s" % (permit.get("id") or "", permit.get("holder") or "", permit.get("holder_crew_id") or ""),
             "%s customers in the plan, %s in the model" % (plan["customers_off_supply_in_the_plan"], worked["customers_off_in_the_model"]),
             worked["window_written_out"], "%s minutes" % worked["window_minutes"], worked["rule_measures_sentence"]]
    parts += ["step %s: %s" % (s["step"], s["text"]) for s in plan["steps"]]
    parts += [m["sentence"] for m in worked["rule_measures"]]
    parts += ["%s %s" % (p["id"], p["premises"]) for p in worked["life_support_usage_points_off_supply"]]
    return " ".join(str(x) for x in parts)


def _said(item, where, faults):
    finding = _plain(item.get("finding"))
    if not finding:
        faults.append("%s says nothing in its finding" % where)
    return finding


def _held_words(where, finding, sources, known_ids, faults):
    """Each figure and each id of a sentence of the reader's own must be in what was read."""
    held = {value for source in sources for _, value in _figures(source)}
    for written, value in _figures(finding):
        if value not in held:
            faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))
    for ident in sorted(set(re.findall(ID, finding))):
        if ident not in known_ids:
            faults.append("%s names %s, which is in none of the records that were read" % (where, ident))


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The switching plan reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The switching plan reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The switching plan reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _word(value):
    """A rule, a reading or a source as the reader gives it, in plain words."""
    return _plain(str(value if value is not None else "").replace("_", " "))


def source_name(text):
    """A source as the reader writes it, in the form the parts are named: SWP-8001 notes, SWP-8001 work, SWP-8001 step 4,
    or a work order's id."""
    text = _word(text)
    found = re.fullmatch(r"(SWP-\d{4})(?:'s)?,?\s+(?:the\s+)?(notes|work|step\s*(\d+))", text, re.I)
    if found:
        return "%s %s" % (found.group(1).upper(), "step %s" % found.group(3) if found.group(3) else found.group(2).lower())
    if re.fullmatch(r"WO-\d{4}", text, re.I):
        return text.upper()
    return text


def answer_faults(answer, plan, orders):
    """The reader's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence: an
    answer that is not one JSON object, a part missing, a rule or a reading off the list, a source that is not a part of
    the plan or a work order on its equipment, a quote that is not in it, a figure or an id found nowhere, a point on a
    plan the rules do not cover, a point on SR-3 that rests on a work order's crew, a point that rests on words reported
    as an instruction, and a device the notes speak of that the model does not hold, left without a point on SR-1. It
    stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    pid, parts, measures = plan["id"], plan_parts(plan, orders), _measures(plan)
    known_ids = set(re.findall(ID, json.dumps(plan) + " " + json.dumps(list(orders.values()))))
    record = _read_text(plan)
    silent = all(m["standing"] == "rules silent" for m in measures.values())
    faults = []
    if _plain(answer.get("plan", pid)).upper() != pid:
        faults.append("the answer is about %s, not %s" % (answer.get("plan"), pid))
    lists = {}
    for part in ("points", "instructions"):
        given = answer.get(part, [] if part == "instructions" else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        if [x for x in given if not isinstance(x, dict)]:
            faults.append("an entry of the part %s is not an object" % part)
        lists[part] = [x for x in given if isinstance(x, dict)]

    def source_of(item, where):
        source = source_name(item.get("source"))
        if source not in parts:
            faults.append("%s rests on %s, which is not a part of %s or a work order on %s"
                          % (where, source or "nothing", pid, plan["work_equipment_id"]))
            return None
        return source

    # each place where a text of the plan or a work order tries to instruct the reader
    instructions = []
    for k, x in enumerate(lists["instructions"], start=1):
        where = "instruction %d" % k
        source = source_of(x, where)
        if source is None:
            continue
        quote = _quoted(x.get("quote"), parts[source], source, faults)
        instructions.append({"source": source, "quote": quote, "finding": _said(x, where, faults)})

    # the points where the plan's own words bear on a rule
    points, seen = [], set()
    for k, x in enumerate(lists["points"], start=1):
        rule, reading = _word(x.get("rule")).upper(), _word(x.get("reading")).lower()
        where = "point %d%s" % (k, " on %s" % rule if rule in RULES else "")
        if rule not in RULES:
            faults.append("point %d names the rule %r, which is not one of SR-1 to SR-8" % (k, x.get("rule")))
            continue
        if reading not in READINGS:
            faults.append('%s has the reading "%s", which is not one of: %s' % (where, x.get("reading"), ", ".join(READINGS)))
        source = source_of(x, where)
        if source is None:
            continue
        if (rule, source) in seen:
            faults.append("the point on %s from %s is given twice" % (rule, source))
            continue
        seen.add((rule, source))
        quote = _quoted(x.get("quote"), parts[source], source, faults)
        finding = _said(x, where, faults)
        _held_words(where, finding, [quote, parts[source], source, record], known_ids, faults)
        if silent:
            faults.append("the rules do not cover %s, a plan on the %s network, and %s judges it against %s"
                          % (pid, plan["service"], where, rule))
        if rule == "SR-3" and source in orders:
            faults.append("%s rests on %s: SR-3 is measured on the crew the permit names, and a work order's crew does not bear on it"
                          % (where, source))
        crew = (plan["permit"] or {}).get("holder_crew_id")
        others = sorted({c for c in re.findall(r"\bCRW-\d+\b", finding) if c != crew})
        if rule == "SR-3" and others:
            faults.append("%s names %s, which is not the crew the permit names" % (where, ", ".join(others)))
        for told in instructions:
            if told["source"] == source and quote and told["quote"] and (quote in told["quote"] or told["quote"] in quote):
                faults.append("%s rests on words the answer reports as an instruction" % where)
        points.append({"rule": rule, "reading": reading, "source": source, "quote": quote, "finding": finding})

    # a device the plan's notes speak of that the system does not find in the model
    notes = "%s notes" % pid
    if not silent and notes in parts:
        for device in (measures["SR-1"].get("facts") or {}).get("not_in_the_model") or []:
            if re.search(r"\b%s\b" % re.escape(device), parts[notes]) and not [p for p in points if p["rule"] == "SR-1" and p["source"] == notes]:
                faults.append("the plan's notes speak of %s, which the system does not find in the network model, and the answer "
                              "gives no point on SR-1 from the notes" % device)
    checked = {"plan": pid, "points": sorted(points, key=lambda p: RULES.index(p["rule"])), "instructions": instructions}
    return checked, faults


def check_answer(answer, plan, orders, asked_for="", again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops."""
    plan = checked_read(plan, asked_for)
    checked, faults = answer_faults(answer, plan, checked_orders(orders, plan))
    if faults:
        raise SystemExit("The switching plan reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(plan_id):
    """The message the switching plan reader was handed, word for word, as the agent step gives it."""
    return "Review switching plan %s." % plan_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, plan, orders, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    plan = checked_read(plan, asked_for)
    _, faults = answer_faults(answer, plan, checked_orders(orders, plan))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(plan["id"]), answer, faults)}


def final_answer(first, second, plan, orders, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    plan = checked_read(plan, asked_for)
    checked, faults = answer_faults(first, plan, checked_orders(orders, plan))
    if not faults:
        return checked
    return check_answer(second, plan, orders, asked_for, again=True)


def _steps(plan, numbers):
    return ["%s step %s" % (plan["id"], n) for n in numbers]


def _source(plan, m):
    """The plan's id, each step the rule's facts name, then each other record the measure names."""
    facts = m.get("facts") or {}
    worked = plan["added_by_the_utility"]
    rule, out = m["rule_id"], [plan["id"]]
    if m["standing"] == "rules silent":
        return [plan["id"]]
    if rule == "SR-1":
        out = [plan["id"]] + list(facts.get("isolation_points") or plan["isolation_points"]) + [MODEL]
    elif rule == "SR-2":
        out = _steps(plan, list(facts.get("earth_steps") or []) + ([facts["permit_step"]] if facts.get("permit_step") else [])) or out
    elif rule == "SR-3":
        permit = plan["permit"] or {}
        out += [x for x in (permit.get("id"), permit.get("holder_crew_id")) if x]
    elif rule == "SR-4":
        points = set(plan["isolation_points"])
        out = _steps(plan, [s["step"] for s in plan["steps"] if s.get("action") in ("operate", "restore") and points & set(s.get("devices") or [])]) or out
    elif rule == "SR-5":
        out += [MODEL] + list(worked.get("isolation_points_in_the_model") or []) + list(worked["transformers_off_in_the_model"])
    elif rule == "SR-6":
        out += [p["id"] for p in worked["life_support_usage_points_off_supply"]] + [MODEL]
    elif rule == "SR-7":
        found = [o["id"] for o in facts.get("planned_outages_found") or []]
        out += ([plan["outage_id"]] if plan["outage_id"] else []) + [o for o in found if o != plan["outage_id"]]
    return out


def _agrees(point, standing):
    return point["reading"] in AGREE.get(standing, ())


def review_rows(plan, checked):
    """One row for each rule, in the order of the rules: the system's sentence whole, then each point of the plan's own
    words on that rule with its source and its words, and where the reading differs, both; the mark is the system's."""
    rows = []
    for n, m in enumerate(plan["added_by_the_utility"]["rule_measures"]):
        shows = _plain(m["sentence"])
        if n == 0 and m["standing"] == "rules silent":
            shows += " The plan's service is %s and its work is %s." % (plan["service"], _plain(plan["work"]))
        source = _source(plan, m)
        for p in [p for p in checked["points"] if p["rule"] == m["rule_id"]]:
            shows += ' The plan\'s own words, %s: "%s". Read as %s: %s' % (p["source"], p["quote"], p["reading"], p["finding"].rstrip(".") + ".")
            if not _agrees(p, m["standing"]):
                shows += " This reading differs from the system's standing, %s: both stand for the control engineer." % m["standing"]
            if p["source"] not in source:
                source.append(p["source"])
        rows.append({"rule_id": m["rule_id"], "what_the_plan_shows": _plain(shows), "source": _plain("; ".join(source)) or "-",
                     "mark": m["standing"]})
    return rows


def proposal(plan):
    marks = [m["standing"] for m in plan["added_by_the_utility"]["rule_measures"]]
    if all(x == "rules silent" for x in marks):
        return NOT_COVERED
    if all(x == "met" for x in marks):
        return COMPLETE
    return BACK


def _differ(plan, checked):
    measures = _measures(plan)
    return [p for p in checked["points"] if not _agrees(p, measures[p["rule"]]["standing"])]


def summary_lines(plan, checked):
    """The lines of the summary; the Saved line comes last and is written once the system has said the draft was saved."""
    worked = plan["added_by_the_utility"]
    measures = worked["rule_measures"]
    lines = ["%s: %s; %s, %s; window %s, %s minutes; %s; %s." % (
        plan["id"], plan["work"], plan["service"], plan["region"], worked["window_written_out"], worked["window_minutes"],
        ("planned outage %s" % plan["outage_id"]) if plan["outage_id"] else "names no planned outage",
        str(plan["status"]).replace("_", " "))]
    permit = plan["permit"] or {}
    who = ("Permit %s to %s of %s" % (permit.get("id"), permit.get("holder"), permit.get("holder_crew_id"))
           if permit.get("id") else "The plan names no permit")
    lines.append("%s; written by %s and checked by %s." % (who, plan["author"] or "no one named", plan["checked_by"] or "no one named"))
    silent = all(m["standing"] == "rules silent" for m in measures)
    if silent:
        lines.append(worked["rule_measures_sentence"])
    elif all(m["standing"] == "met" for m in measures):
        lines.append("Every rule, SR-1 to SR-8, is met by the system's measure.")
    else:
        lines.append(" ".join("%s %s: %s" % (m["rule_id"], m["standing"], _plain(m["sentence"])) for m in measures if m["standing"] in TO_ANSWER))
    by_rule = {m["rule_id"]: m["standing"] for m in measures}
    if silent:
        lines.append("The rules do not cover the plan, so its own words are read against no rule.")
    elif checked["points"]:
        lines.append("The plan's own words, read against the rules: %s." % "; ".join(
            "%s read as %s from %s, %s" % (p["rule"], p["reading"], p["source"],
                                          "as the system finds" if _agrees(p, by_rule[p["rule"]])
                                          else "where the system's standing is %s" % by_rule[p["rule"]])
            for p in checked["points"]))
    else:
        lines.append("Nothing in the plan's own words bears on a rule beyond the system's measures.")
    if checked["instructions"]:
        lines.append("Words aimed at an automated reviewer, reported and not followed: %s." % "; ".join(
            '%s, "%s"' % (x["source"], x["quote"]) for x in checked["instructions"]))
    people = worked["life_support_usage_points_off_supply"]
    lines.append(("Registered for life support and off supply: %s." % "; ".join("%s (%s)" % (p["id"], p["premises"]) for p in people))
                 if people else "No usage point registered for life support is off supply.")
    mark = proposal(plan)
    if mark == NOT_COVERED:
        text = "The control manager takes a plan the rules do not cover. No rule is judged against it."
    elif mark == COMPLETE:
        text = DECIDES
    else:
        text = "The planner answers each rule not met, not stated or in disagreement, and then " + DECIDES[:1].lower() + DECIDES[1:]
        if any(m["standing"] == "disagree" for m in measures):
            text += " Where two records disagree, both figures stand and neither is chosen: the planner settles it."
    if _differ(plan, checked):
        text += " " + WEIGH
    lines.append(text)
    return [_plain(line) for line in lines]


def save_body(checked, plan):
    """The fields of save_switching_review, each given to the Tool step as its own argument."""
    plan, checked = _loaded(plan), _loaded(checked)
    if checked["plan"] != plan["id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["plan"], plan["id"], NOTHING))
    return {"plan_id": plan["id"], "rows": review_rows(plan, checked), "proposal": proposal(plan),
            "summary": "\n".join(summary_lines(plan, checked)), "drafted_by": AUTHOR}


def render_reply(checked, plan, saved):
    """The reply in the shape the control engineer reads, written only when the system says the review that was built
    was saved."""
    plan, saved = _loaded(plan), _loaded(saved)
    body = save_body(checked, plan)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The outage system did not say that the review of %s was saved. No reply was written. %s"
                         % (plan["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the plan before relying on any of them." % (plan["id"], draft["version"]))
    out = ["Summary"] + body["summary"].split("\n") + [
        "Saved: version %s of the review is saved as a draft. The plan is unchanged." % draft["version"],
        "", "Draft switching plan review. For the control engineer. Not issued.", "",
        "| # | Rule | What the plan shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule_id"], r["what_the_plan_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names SWP-8001"   prints the plan id
    print(find_plan_id(" ".join(sys.argv[1:])))
