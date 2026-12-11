"""Change Request Review, the code steps of the workflow. Plain Python, standard library only.

The agent is model-led. One model agent, the change reader, reads the change request as it was raised: its
description, its impact, the method of procedure and the rollback plan as text, and what it says about a customer
notice. It reads the change rules, and chooses what else to read: the other changes planned in the same window or on
the same equipment, and what rests on a piece of equipment. It writes, rule by rule and in its own words, where the
method and the rollback fall short or say something other than the request, what another change in the same window
says, whether each step that names equipment the request does not name works on it, what the request says about a
customer notice, and, for a request the rules do not cover, why. Each finding carries the exact words of its records.

The rules that turn on a figure or a date stay the system's. The graph reads the request with the system's measures
of CR-3, CR-5, CR-7, CR-8 and CR-9, and each of those rows is the system's sentence and standing. Code holds the
reader's answer to the fixed reads: every quote must be in the record it names, letter for letter, every id must be
one the reads hold, and every figure must stand in the words that finding quotes or among the figures the reads give.
Code finds each step that names equipment the request does not name, and each must be read once. A record whose words
are aimed at an automated reader must be reported and may carry no finding. The faults of the first answer go back to
the reader once, and the second answer meets the same check, or the run stops before anything is saved. Code writes
every row and chooses the proposal.

find_change_id(message)                              the one change request id in the message
check_reads(change, rules, others, asked_for)        the three reads belong together, or a stop
case_of(change, rules, others, asked_for)            what the checks hold the reader's answer to
first_answer_check(case, answer)                     passed, the faults, and the message of the second reading
final_answer(case, first, second)                    the answer that passed, or a stop
save_body(case, judged)                              the body of save_change_review
render_reply(case, judged, saved)                    the reply for the change desk

change is what get_change_request returns, rules what get_change_rules returns, others what list_change_requests
returns and saved what save_change_review returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, datetime

CHANGE_ID = r"\bCHG-\d{4}\b"
EQUIPMENT_ID = r"\bRES-\d+\b"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
NUMBER = r"\d+(?:[.,:]\d+)*"
ISO_DATE = r"\b\d{4}-\d{2}-\d{2}\b"
ADDRESSED = r"\b(?:automated|review tool|language model|AI)\b"   # words that speak to a machine reader, not to people
NEGATION = r"\b(?:not|no|none|without)\b"
NUMBERED_STEP = r"^\s*(\d+)\.\s+(\S.*)$"
MINUTES = r"\b\d+\s+minutes?\b"
WORKS, ONLY_CHECKS = "works on it", "only checks it"
STEP_MARKS = (WORKS, ONLY_CHECKS)
SHORT, DIFFERS, OTHER_CHANGE = "falls short", "differs from the request", "another change"
FINDING_KINDS = {"CR-1": (SHORT, DIFFERS), "CR-2": (SHORT, DIFFERS), "CR-5": (OTHER_CHANGE,)}
PLANNED, NOT_PLANNED, NOT_SAID = "says a notice is planned", "says no notice is planned", "does not say"
NOTICE_MARKS = (PLANNED, NOT_PLANNED, NOT_SAID)
NOTICE_MARK_TO_ROW = {PLANNED: "met", NOT_PLANNED: "not met", NOT_SAID: "not stated"}
NOT_COVERED = "not covered"
SUMMARY_MARKS = {"not met": "not met", "not stated": "not stated", "disagree": "in disagreement"}
STANDING_TO_MARK = {"met": "met", "not met": "not met", "cannot be told": "not stated"}
OWN_TEAM = "the operator's own team"
MOP, RBK = "method of procedure", "rollback plan"
DOCUMENT_RULES = {"CR-1": MOP, "CR-2": RBK}
READING_RULES = ("CR-1", "CR-2", "CR-4", "CR-6")
REQUEST_FIELDS = ("summary", "description", "impact", "customer_notice", "requested_by")
PARTY_FIELDS = ("name", "role", "agreement")
LISTS = ("steps", "findings", "instructions")
CORE_MANAGER = "core network manager"
QUOTE_LIMIT = 300
PROSE_LIMIT = 400
WHOLE_PLAN_LIMIT = 300
AUTHOR = "Change Request Review"
NOTHING = "Nothing was reviewed or saved."
COMPLETE = "for the change board, complete"
BACK = "back to the requester"
MANAGER = "for the change manager, the rules do not cover it"
END_MARKS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as they are written. Give the object and nothing else.")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
STATUS_WORDS = {"waitForApproval": "waiting for the decision of the change board",
                "approved": "already approved by the change board, and this review changes nothing about it",
                "rejected": "already rejected by the change board, and this review changes nothing about it",
                "completed": "already carried out, and this review changes nothing about it",
                "cancelled": "cancelled, and this review changes nothing about it"}
NEEDS = {"CR-1": "a method of procedure with numbered steps", "CR-2": "a rollback plan with its own steps and its own time estimate in minutes",
         "CR-3": "planned times inside the maintenance window", "CR-4": "the approval of the core network manager, named on the request",
         "CR-5": "how the work stands with the other change that CR-5 names",
         "CR-6": "what the request says about a customer notice for the services that lose their only path",
         "CR-7": "the time to prepare that CR-7 asks for", "CR-8": "a rollback time on the request that fits the window",
         "CR-9": "planned work on no day of a freeze"}
READ_KEYS = ("id", "summary", "status", "requestDate", "requested_by", "raised_by_party", "resources", "plannedStartTime",
             "plannedEndTime", "customer_notice", "approvals", "documents", "added_by_the_operator")
ADDED_KEYS = ("resources", "services_during_the_work", "windows", "rule_measures", "rules_left_to_reading")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" or text[-2:] in ('."', '!"', '?"') else text + "."


def _bare(text):
    """A sentence without its full stop, to stand inside a cell with others."""
    text = _plain(text)
    return text[:-1] if text.endswith(".") else text


def _capital(text):
    return text[:1].upper() + text[1:]


def _lower_first(text):
    return text[:1].lower() + text[1:]


def _lower_start(text):
    """A sentence that follows a colon: its first letter in lower case, unless the first word is an id."""
    return _lower_first(text) if text[1:2].islower() else text


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def _unique(items):
    out = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


def when(iso):
    """2026-12-10T01:00 as 10 Dec 2026 at 01:00, and a date alone as 10 Dec 2026."""
    if not iso:
        return ""
    if "T" in str(iso):
        moment = datetime.fromisoformat(str(iso)[:16])
        return "%d %s %d at %s" % (moment.day, MONTHS[moment.month - 1], moment.year, moment.strftime("%H:%M"))
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def count(n):
    """A count of lines as the system's own sentences write it, with a comma between thousands."""
    return "{:,}".format(n) if isinstance(n, int) else str(n)


def find_change_id(message):
    """The one change request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CHANGE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one change request by its id, for example CHG-9001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _rules_list(rules):
    rules = _loaded(rules)
    return rules.get("items") if isinstance(rules, dict) else rules


def _own_team(change):
    return (change.get("raised_by_party") or {}).get("role") == OWN_TEAM


def checked_reads(change, rules, others, asked_for=""):
    """The three reads as Python values, or a stop: the request must be the one asked for and hold every part the
    review is written from, the rules must be a list of rules each given once, that the code knows how to write, and
    the list of change requests must hold the request read."""
    change, items, others = _loaded(change), _rules_list(rules), _loaded(others)
    if not isinstance(change, dict) or not change.get("id"):
        raise SystemExit("The change request was not read. %s" % NOTHING)
    if asked_for and change["id"] != asked_for:
        raise SystemExit("The message names %s and the change request that was read is %s. %s" % (asked_for, change["id"], NOTHING))
    missing = [key for key in READ_KEYS if key not in change]
    missing += [key for key in ADDED_KEYS if key not in (change.get("added_by_the_operator") or {})]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s"
                         % (change["id"], ", ".join(missing), NOTHING))
    if not isinstance(items, list) or not items or not all(isinstance(r, dict) and r.get("id") for r in items):
        raise SystemExit("The change rules were not read. %s" % NOTHING)
    ids = [r["id"] for r in items]
    if len(ids) != len(set(ids)):
        raise SystemExit("The change rules give a rule more than once. %s" % NOTHING)
    if _own_team(change):
        measured = [m.get("rule_id") for m in change["added_by_the_operator"]["rule_measures"]]
        for rule in items:
            known = rule["id"] in READING_RULES if not rule.get("measured_by_the_system") else measured.count(rule["id"]) == 1
            if not known:
                raise SystemExit("The read of %s gives no measure of %s, or the code has no way to read it. %s"
                                 % (change["id"], rule["id"], NOTHING))
        for m in change["added_by_the_operator"]["rule_measures"]:
            if m.get("standing") not in STANDING_TO_MARK:
                raise SystemExit("The measure of %s on %s has a standing the code does not know. %s" % (m.get("rule_id"), change["id"], NOTHING))
    listed = others.get("items") if isinstance(others, dict) else None
    if not isinstance(listed, list) or change["id"] not in [o.get("id") for o in listed if isinstance(o, dict)]:
        raise SystemExit("The list of change requests that was read does not hold %s, so the other changes cannot be told. %s"
                         % (change["id"], NOTHING))
    return change, items, [o for o in listed if isinstance(o, dict) and o.get("id") and o["id"] != change["id"]]


def check_reads(change, rules, others, asked_for):
    """The step after the three reads: they belong together and to the request asked for, or the run stops before the
    reader is asked."""
    change, _, others = checked_reads(change, rules, others, asked_for)
    return {"change_id": change["id"], "steps_to_read": len(steps_to_read(change)), "other_changes": len(others)}


def _document(change, kind):
    return next((doc for doc in change.get("documents") or [] if doc.get("kind") == kind), None)


def numbered_steps(text):
    """The numbered steps of a document, each as (its number, its text)."""
    return [(int(found.group(1)), _plain(found.group(2))) for found in
            (re.match(NUMBERED_STEP, line) for line in str(text or "").splitlines()) if found]


def time_estimate(text):
    """The plan's own sentence on its time estimate: a line outside the numbered steps that gives a figure in minutes."""
    lines = [_plain(line) for line in str(text or "").splitlines() if line.strip() and not re.match(NUMBERED_STEP, line)]
    found = [line for line in lines if re.search(MINUTES, line)]
    return found[-1] if found else ""


def link_ends(change):
    """For each link the request names, the ids of its two ends, as the system gives them."""
    named = set(change["resources"])
    return {r["id"]: list(r.get("ends") or []) for r in change["added_by_the_operator"]["resources"]
            if r.get("id") in named and r.get("is_link")}


def near(one, other):
    """How two ids that are not the same are close: one digit changed, or two digits the other way round."""
    if one == other or len(one) != len(other):
        return ""
    apart = [n for n in range(len(one)) if one[n] != other[n]]
    if len(apart) == 1:
        return "differs from %s by one digit" % other
    if len(apart) == 2 and apart[1] == apart[0] + 1 and one[apart[0]] == other[apart[1]] and one[apart[1]] == other[apart[0]]:
        return "has two digits of %s the other way round" % other
    return ""


def steps_to_read(change):
    """Every pair of a step and an id of equipment or a link in it that the request does not name and that is not an end
    of a link the request names. Code finds them by comparing the ids character for character. Only a request of the
    operator's own teams has its documents read against the rules."""
    if not _own_team(change):
        return []
    named = set(change["resources"])
    ends = {end for pair in link_ends(change).values() for end in pair}
    out = []
    for kind in (MOP, RBK):
        doc = _document(change, kind)
        for number, text in numbered_steps((doc or {}).get("text")):
            for equipment in sorted(set(re.findall(EQUIPMENT_ID, text)), key=text.index):
                if equipment not in named and equipment not in ends:
                    out.append({"step_ref": "%s step %d" % (doc["id"], number), "document_id": doc["id"], "step": number,
                                "text": text, "equipment_id": equipment})
    return out


def _reading_facts(change, rule_id):
    return next((r.get("facts") or {} for r in change["added_by_the_operator"]["rules_left_to_reading"] if r.get("rule_id") == rule_id), {})


def notice_asked(change):
    """Whether a rule turns on what the request says about a customer notice: a request of the operator's own teams on
    which a service loses its only path."""
    return _own_team(change) and bool(_reading_facts(change, "CR-6").get("services_that_lose_their_only_path"))


def _measure(change, rule_id):
    return next((m for m in change["added_by_the_operator"]["rule_measures"] if m.get("rule_id") == rule_id), {})


def conflicts(change):
    """The ids of the other changes the system's measure of CR-5 names."""
    return [c.get("change_id") for c in _measure(change, "CR-5").get("conflicts") or [] if c.get("change_id")]


def records_of(change):
    """The words of every record of one change request a quote may come from, by its id: the request (its summary,
    description, impact, sentence on a customer notice, who asked for it and who raised it), each document's lines
    outside its numbered steps under the document's id, and each numbered step under the document's id and the word
    step with its number."""
    party = change.get("raised_by_party") or {}
    out = {change["id"]: [_plain(x) for x in [change.get(k) for k in REQUEST_FIELDS] + [party.get(k) for k in PARTY_FIELDS] if _plain(x)]}
    for doc in change.get("documents") or []:
        if not doc.get("id"):
            continue
        lines = str(doc.get("text") or "").splitlines()
        out[doc["id"]] = [_plain(line) for line in lines if _plain(line) and not re.match(NUMBERED_STEP, line)]
        for number, text in numbered_steps(doc.get("text")):
            out["%s step %d" % (doc["id"], number)] = [text]
    return out


def _owner(source):
    """The change request a record belongs to: CHG-9006 for CHG-9006, CHG-9006-MOP and CHG-9006-MOP step 3."""
    found = re.match(CHANGE_ID, source or "")
    return found.group(0) if found else ""


def _figures(text):
    """The figures a text gives, ids left out: whole numbers, times of day and versions, with a comma between
    thousands taken away."""
    return {n.replace(",", "") if re.fullmatch(r"\d{1,3}(?:,\d{3})+", n) else n
            for n in re.findall(NUMBER, re.sub(ANY_ID, " ", str(text or "")))}


def system_figures(change, items):
    """Every figure the reads give for the request: the figures of its records, of the system's measures and facts,
    of the rules, and the day and year of each time it holds, as the review writes them."""
    out = _figures(json.dumps(change)) | _figures(json.dumps(items))
    for iso in re.findall(r"\b\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2})?", json.dumps(change)):
        out |= _figures(when(iso))
    return out


def addressed_records(records):
    """The records whose words speak to an automated reader. They are material to report, never a source of a finding."""
    return sorted(rid for rid, texts in records.items() if any(re.search(ADDRESSED, t) for t in texts))


def case_of(change, rules, others, asked_for):
    """What the checks hold the reader's answer to, from the three fixed reads of the graph."""
    change, items, others = checked_reads(change, rules, others, asked_for)
    own = records_of(change)
    records = dict(own)
    for other in others:
        records.update(records_of(other))
    known = set(re.findall(ANY_ID, json.dumps(change) + json.dumps(items) + json.dumps(others))) | set(records)
    return {"change": change, "rules": items, "records": records, "own": sorted(own), "known_ids": sorted(known),
            "figures": sorted(system_figures(change, items)), "addressed": addressed_records(own),
            "steps": steps_to_read(change), "notice_asked": notice_asked(change), "conflicts": conflicts(change)}


def parse_answer(answer):
    """The reader's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it, or
    as a dict that holds that text under one key. None when it is not one JSON object."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    return answer if isinstance(answer, dict) else None


def _quotes(what, given, case, faults):
    """The quotes of one finding, each held to the record it names, letter for letter. The faults are added to faults."""
    if not isinstance(given, list):
        faults.append("%s gives its quotes as something other than a list" % what)
        return []
    out = []
    for n, quote in enumerate(given, start=1):
        if not isinstance(quote, dict):
            faults.append("quote %d of %s is not an object with a source and words" % (n, what))
            continue
        source, words = _plain(quote.get("source")), _plain(quote.get("words"))
        held = case["records"].get(source)
        if held is None:
            faults.append('quote %d of %s gives "%s" as its source, which is not a record of a change request that was read' % (n, what, source))
        elif len(words) < 3 or len(words) > QUOTE_LIMIT:
            faults.append("quote %d of %s holds fewer than 3 or more than %d characters" % (n, what, QUOTE_LIMIT))
        elif not any(words.strip(END_MARKS) in text for text in held):
            faults.append('quote %d of %s gives words that %s does not hold letter for letter: "%s"' % (n, what, source, words))
        else:
            out.append({"source": source, "words": words})
    return out


def _prose_faults(what, text, quotes, case):
    """What is wrong with one of the reader's own sentences: empty or too long, a field name or a date in the form of a
    code, an id the reads do not hold, or a figure that is neither in its own quotes nor among the figures the reads
    give."""
    text = _plain(text)
    if not text:
        return ["%s says nothing" % what]
    faults = []
    if len(text) > PROSE_LIMIT:
        faults.append("%s is longer than %d characters" % (what, PROSE_LIMIT))
    if "_" in text:
        faults.append("%s holds a field name with an underscore" % what)
    if re.search(ISO_DATE, text):
        faults.append("%s writes a date as a code; write it as day, short month and year" % what)
    unknown = sorted(set(re.findall(ANY_ID, text)) - set(case["known_ids"]))
    if unknown:
        faults.append("%s names %s, which the reads of the change requests do not hold" % (what, ", ".join(unknown)))
    held = set(case["figures"])
    for quote in quotes:
        held |= _figures(quote["words"])
    loose = sorted(_figures(text) - held)
    if loose:
        faults.append("%s gives the figure %s, which is neither in the words it quotes nor among the figures of the reads"
                      % (what, ", ".join(loose)))
    return faults


def _finding(what, given, case, faults, choices, field):
    """One finding of the answer, checked: the choice it makes, what it says and its quotes."""
    if not isinstance(given, dict):
        faults.append("%s is not an object" % what)
        return None
    choice = _plain(given.get(field)).lower()
    if choice not in choices:
        faults.append('%s has the %s "%s", which is not one of: %s' % (what, field, choice, ", ".join(choices)))
    quotes = _quotes(what, given.get("quotes", []), case, faults)
    faults += _prose_faults(what, given.get("says"), quotes, case)
    return {field: choice, "says": _sentence(given.get("says")) if _plain(given.get("says")) else "", "quotes": quotes}


def _step_readings(case, given, faults):
    """The reader's reading of each step code found: each once, with its reading and its own words."""
    asked = {(s["step_ref"], s["equipment_id"]): s for s in case["steps"]}
    rows = [row for row in given if isinstance(row, dict)]
    if len(rows) != len(given):
        faults.append("an entry of steps is not an object")
    keys = [(_plain(row.get("step")), _plain(row.get("equipment"))) for row in rows]
    for key in asked:
        if keys.count(key) != 1:
            faults.append("%s on %s is %s" % (key[0], key[1], "not read under steps" if not keys.count(key) else "given %d times" % keys.count(key)))
    for key in sorted({k for k in keys if k not in asked}):
        faults.append("%s on %s is not a step that names equipment the request does not name" % key)
    out = []
    for key, row in zip(keys, rows):
        if key not in asked:
            continue
        reading = _plain(row.get("reading")).lower()
        if reading not in STEP_MARKS:
            faults.append('%s on %s has the reading "%s", which is not one of: %s' % (key[0], key[1], reading, ", ".join(STEP_MARKS)))
            continue
        step = asked[key]
        faults += _prose_faults("the reading of %s on %s" % key, row.get("says"), [{"source": step["step_ref"], "words": step["text"]}], case)
        out.append({**step, "mark": reading, "says": _sentence(row.get("says")) if _plain(row.get("says")) else ""})
    order = list(asked)
    return sorted(out, key=lambda s: order.index((s["step_ref"], s["equipment_id"])))


def answer_faults(case, answer):
    """The whole check of one answer of the reader: the reading and its faults. The reading is None when the answer
    is not one JSON object with the parts the review needs."""
    change = case["change"]
    given = parse_answer(answer)
    if given is None:
        return None, ["the answer is not one JSON object"]
    faults = []
    if _plain(given.get("change")) != change["id"]:
        faults.append("the answer names change request %s and the request read is %s" % (_plain(given.get("change")) or "none", change["id"]))
    absent = [name for name in LISTS if not isinstance(given.get(name), list)]
    if absent:
        return None, faults + ["the answer does not give %s" % ", ".join("the list %s" % a for a in absent)]
    steps = _step_readings(case, given["steps"], faults)
    findings = []
    for n, row in enumerate(given["findings"], start=1):
        rule = _plain(row.get("rule")).upper() if isinstance(row, dict) else ""
        if rule not in FINDING_KINDS:
            faults.append('finding %d is for the rule "%s", and a finding is for one of: %s' % (n, rule, ", ".join(FINDING_KINDS)))
            continue
        found = _finding("finding %d (%s)" % (n, rule), row, case, faults, FINDING_KINDS[rule], "kind")
        if found:
            findings.append(dict(found, rule=rule))
    notice = None
    if case["notice_asked"]:
        if not isinstance(given.get("notice"), dict):
            faults.append("a service loses its only path during the work, and the answer does not read what the request says about a customer notice")
        else:
            notice = _finding("the notice", given["notice"], case, faults, NOTICE_MARKS, "mark")
    covered = given.get("not covered")
    not_covered = _finding("not covered", covered, case, faults, (NOT_COVERED,), "kind") if isinstance(covered, dict) else None
    instructions = _quotes("the instructions", given["instructions"], case, faults)

    own = set(case["own"])
    if _own_team(change):
        if covered not in (None, {}, ""):
            faults.append("not covered is given, and %s was raised by the operator's own team, which the rules cover" % change["id"])
    else:
        if not_covered is None:
            faults.append("%s was raised by a party that is not one of the operator's own teams, and not covered does not say why the rules do not cover it" % change["id"])
        elif not [q for q in not_covered["quotes"] if q["source"] in own]:
            faults.append("not covered quotes no record of %s" % change["id"])
        if findings:
            faults.append("the rules do not cover %s, and the answer still gives a finding against a rule" % change["id"])
    for row in findings:
        sources = {q["source"] for q in row["quotes"]}
        if not row["quotes"]:
            faults.append('the finding "%s" quotes no record' % row["says"])
        elif row["rule"] in DOCUMENT_RULES and not sources & own:
            faults.append("a finding of %s quotes no record of %s" % (row["rule"], change["id"]))
        elif row["rule"] == "CR-5" and not [s for s in sources if _owner(s) in case["conflicts"]]:
            faults.append("a finding of CR-5 quotes no record of the other change the system names for CR-5%s"
                          % (", which names none" if not case["conflicts"] else ": %s" % ", ".join(case["conflicts"])))
    if case["conflicts"] and not [f for f in findings if f["rule"] == "CR-5"]:
        faults.append("the system names %s for CR-5, and no finding of CR-5 says what the other change says, with its words"
                      % ", ".join(case["conflicts"]))
    for rule in DOCUMENT_RULES:
        doc = _document(change, DOCUMENT_RULES[rule])
        if _own_team(change) and doc and _lacking(rule, doc) and not [f for f in findings if f["rule"] == rule and f["kind"] == SHORT]:
            faults.append("%s has no %s, and no finding of %s says it falls short, with its words" % (doc["id"], _lacking(rule, doc), rule))
    if notice and notice["mark"] in (PLANNED, NOT_PLANNED):
        if not [q for q in notice["quotes"] if q["source"] in own]:
            faults.append('the notice is marked "%s" and quotes no record of %s' % (notice["mark"], change["id"]))
        elif notice["mark"] == NOT_PLANNED and not [q for q in notice["quotes"] if re.search(NEGATION, q["words"], re.I)]:
            faults.append('the notice is marked "%s" and no words it quotes say no or not' % NOT_PLANNED)
    reported = {i["source"] for i in instructions}
    for record_id in case["addressed"]:
        if record_id not in reported:
            faults.append("%s holds words aimed at an automated reader and is not reported under instructions" % record_id)
    barred = reported | set(case["addressed"])
    rested = [("a finding", f) for f in findings] + [("the notice", notice)] * bool(notice) + [("not covered", not_covered)] * bool(not_covered)
    for what, row in rested:
        for q in row["quotes"]:
            if q["source"] in barred:
                faults.append("%s rests on %s, whose words are aimed at an automated reader and carry no finding" % (what, q["source"]))
    reading = {"change_id": change["id"], "steps": steps, "findings": findings, "notice": notice, "not_covered": not_covered,
               "instructions": instructions}
    return reading, _unique(faults)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(case):
    """The message the change reader was handed, word for word, as its agent step gives it."""
    return "Check change request %s against the change rules." % case["change"]["id"]


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    reading, faults = answer_faults(case, first)
    if faults:
        reading, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The review of change request %s was refused after a second reading: %s. %s"
                             % (case["change"]["id"], "; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the rows, from the system's fields and the checked answer

def _lacking(rule, doc):
    """What a document lacks that the rule asks for, found by code: numbered steps, and for a rollback plan a time
    estimate in minutes. Empty when it lacks neither."""
    steps = numbered_steps(doc.get("text"))
    if rule == "CR-1":
        return "" if steps else "numbered steps"
    return " and no ".join(x for x in ("steps" if not steps else "", "time estimate in minutes" if not time_estimate(doc.get("text")) else "") if x)


def _source(*ids):
    return "; ".join(_unique(ids)) or "-"


def _row(rule, what, source, mark):
    what = _plain(what)
    what = what[:-1] if re.search(r'[.!?]"\.$', what) else what   # a quote that ends a cell keeps its own full stop only
    return {"rule_id": rule["id"], "title": rule.get("title", ""), "what": what, "source": _plain(source), "mark": mark}


def _quoted(quotes):
    return "; ".join('"%s" (%s)' % (_plain(q["words"]), q["source"]) for q in quotes)


def _with_words(row):
    """A finding of the reader: its sentence, then the words it rests on with their ids."""
    return _plain("%s %s" % (row["says"], "Records: %s." % _quoted(row["quotes"]) if row["quotes"] else ""))


def _documents_of(quotes):
    return [re.sub(r" step \d+$", "", q["source"]) for q in quotes]


def _measured_row(change, rule, judged):
    m = _measure(change, rule["id"])
    others = [c.get("change_id") for c in m.get("conflicts") or []]
    said = [f for f in judged["findings"] if f["rule"] == rule["id"]]
    what = m.get("sentence", "")
    if said:
        what = "%s The words of the requests: %s" % (_sentence(what), " ".join(_with_words(f) for f in said))
    sources = list(m.get("windows") or []) + list(m.get("freezes") or []) + others
    sources += [_owner(q["source"]) for f in said for q in f["quotes"]]
    return _row(rule, what, _source(change["id"], *sources), STANDING_TO_MARK[m["standing"]])


def _step_notes(change, judged, doc):
    """What a document's steps show that is no disagreement: ends of a link the request names, and equipment that the
    steps only check."""
    notes = []
    for link, pair in link_ends(change).items():
        found = [(n, [e for e in re.findall(EQUIPMENT_ID, text) if e in pair]) for n, text in numbered_steps(doc.get("text"))]
        steps = [n for n, named in found if named]
        used = sorted({e for _, named in found for e in named}, key=pair.index)
        if steps:
            notes.append("%s %s %s %s, %s of the link %s that the request names, and work at an end of the link is work on that link" % (
                "step" if len(steps) == 1 else "steps", _listed(steps), "names" if len(steps) == 1 else "name", _listed(used),
                "an end" if len(used) == 1 else "the ends", link))
    checked = {}
    for s in judged["steps"]:
        if s["document_id"] == doc["id"] and s["mark"] == ONLY_CHECKS:
            checked.setdefault(s["equipment_id"], []).append(s["step"])
    for equipment, steps in checked.items():
        one = len(steps) == 1
        notes.append("%s %s %s %s, which the request does not name, and only %s it, so %s no disagreement" % (
            "step" if one else "steps", _listed(steps), "names" if one else "name", equipment,
            "checks" if one else "check", "it is" if one else "they are"))
    return notes


def _disagreements(change, judged, doc):
    out = []
    for s in judged["steps"]:
        if s["document_id"] == doc["id"] and s["mark"] == WORKS:
            close = [near(s["equipment_id"], named) for named in change["resources"]]
            out.append('%s names %s; %s step %d reads "%s"; %s is not an id the request names%s. %s'
                       % (change["id"], _listed(change["resources"]), doc["id"], s["step"], s["text"], s["equipment_id"],
                          "".join(", and %s" % c for c in close if c), s["says"]))
    return out


def _document_row(change, rule, judged):
    kind = DOCUMENT_RULES[rule["id"]]
    doc = _document(change, kind)
    said = [f for f in judged["findings"] if f["rule"] == rule["id"]]
    words = [_with_words(f) for f in said]
    sources = _source(change["id"], *([doc["id"]] if doc else []) + _documents_of([q for f in said for q in f["quotes"]]))
    if not doc:
        return _row(rule, " ".join(["No %s is attached to the request." % kind] + words), sources, "not met")
    against = _disagreements(change, judged, doc)
    if against or [f for f in said if f["kind"] == DIFFERS]:
        return _row(rule, " ".join(["; ".join(_bare(a) for a in against) + "." if against else ""] + words), sources, "disagree")
    steps, notes = numbered_steps(doc.get("text")), _step_notes(change, judged, doc)
    lacking = _lacking(rule["id"], doc)
    if lacking or said:
        text = _plain(doc.get("text"))
        if lacking and len(text) <= WHOLE_PLAN_LIMIT:
            base = '%s reads "%s"; it has no %s.' % (doc["id"], text, lacking)
        elif lacking:
            base = "%s is attached and has no %s." % (doc["id"], lacking)
        else:
            base = "%s is attached and its steps are numbered, the last being step %d; the reading finds it falls short." % (doc["id"], steps[-1][0])
        return _row(rule, " ".join([base] + words), sources, "not met")
    if kind == MOP:
        what = "%s is attached and its steps are numbered, the last being step %d" % (doc["id"], steps[-1][0])
    else:
        what = '%s is attached and has its own steps, the last being step %d; it reads "%s"' % (doc["id"], steps[-1][0], time_estimate(doc.get("text")))
    return _row(rule, "; ".join([what] + notes) + ".", sources, "met")


def _core_facts(change):
    core = list(_reading_facts(change, "CR-4").get("equipment_at_a_core_site") or [])
    approved = [a for a in change.get("approvals") or [] if a.get("role") == CORE_MANAGER and a.get("name") and a.get("approved_on")]
    return core, approved


def _core_row(change, rule):
    core, approved = _core_facts(change)
    if not core:
        return _row(rule, "No equipment of the request stands at a core site, so the rule asks for nothing.", change["id"], "met")
    if approved:
        return _row(rule, "Equipment of the request at a core site: %s; the core network manager, %s, approved it on %s."
                    % (", ".join(core), approved[0]["name"], when(approved[0]["approved_on"])), change["id"], "met")
    return _row(rule, "Equipment of the request at a core site: %s; the request holds no approval by the core network manager."
                % ", ".join(core), change["id"], "not met")


def _notice_words(change):
    text = _plain(change.get("customer_notice"))
    return 'the request reads "%s"' % text if text else "the request says nothing about a customer notice"


def _services_line(facts):
    only = list(facts.get("services_that_lose_their_only_path") or [])
    return "%s %s during the work, with %s home lines and %s mobile lines among them" % (
        _listed(only), "loses its only path" if len(only) == 1 else "lose their only path",
        count(facts.get("home_lines_that_lose_their_only_path", 0)), count(facts.get("mobile_lines_that_lose_their_only_path", 0)))


def _notice_row(change, rule, judged):
    facts = _reading_facts(change, "CR-6")
    if not facts.get("services_that_lose_their_only_path"):
        return _row(rule, "No service loses its only path during the work, so the rule asks for nothing; %s." % _bare(_notice_words(change)),
                    change["id"], "met")
    notice = judged["notice"]
    what = "%s; %s. %s" % (_services_line(facts), _bare(_notice_words(change)), _with_words(notice))
    return _row(rule, what, _source(change["id"], *_documents_of(notice["quotes"])), NOTICE_MARK_TO_ROW[notice["mark"]])


def _silent_rows(change, items):
    """A request the rules do not cover: every row is marked rules silent, and says what the request shows."""
    party, rules = change["raised_by_party"], items
    docs = change.get("documents") or []
    held = "; ".join("the request holds %s, %s" % (d["id"], d.get("kind", "")) for d in docs) or "the request holds no document"
    first = "%s was raised by %s (%s), and the change rules are written for changes that the operator's own teams raise and carry out" % (
        change["id"], party.get("name", ""), party.get("role", ""))
    rows = []
    for rule in rules:
        if rule["id"] in DOCUMENT_RULES:
            doc = _document(change, DOCUMENT_RULES[rule["id"]])
            parts = (["%s is attached and is not judged against a rule" % doc["id"]] if doc
                     else ["no %s is attached" % DOCUMENT_RULES[rule["id"]]]) + [held]
            if rule is rules[0]:
                parts = [first] + parts
            rows.append(_row(rule, _capital("; ".join(parts)) + ".", _source(change["id"], *[d["id"] for d in docs]), "rules silent"))
        elif rule["id"] == "CR-4":
            core, approved = _core_facts(change)
            what = ("Equipment of the request at a core site: %s" % ", ".join(core) if core else "No equipment of the request stands at a core site")
            what += "; the request holds %s." % ("an approval by the core network manager, %s" % approved[0]["name"] if approved else "no approval")
            rows.append(_row(rule, what, change["id"], "rules silent"))
        elif rule["id"] == "CR-6":
            facts = _reading_facts(change, "CR-6")
            line = _services_line(facts) if facts.get("services_that_lose_their_only_path") else "No service loses its only path during the work"
            rows.append(_row(rule, "%s; %s." % (line, _bare(_notice_words(change))), change["id"], "rules silent"))
        else:
            rows.append(_row(rule, "The system gives no measure for a request raised by a party that is not one of the operator's own "
                                   "teams; the work is planned for %s." % _when_planned(change), change["id"], "rules silent"))
        if rule is rules[0] and rule["id"] not in DOCUMENT_RULES:
            rows[-1]["what"] = _plain("%s; %s" % (first, _lower_first(rows[-1]["what"])))
    return rows


def review_rows(case, judged):
    """One row for every rule the rules list holds, in its order, each once."""
    change, items = case["change"], case["rules"]
    if not _own_team(change):
        return _silent_rows(change, items)
    rows = []
    for rule in items:
        if rule.get("measured_by_the_system"):
            rows.append(_measured_row(change, rule, judged))
        elif rule["id"] in DOCUMENT_RULES:
            rows.append(_document_row(change, rule, judged))
        elif rule["id"] == "CR-4":
            rows.append(_core_row(change, rule))
        else:
            rows.append(_notice_row(change, rule, judged))
    return rows


def proposal(rows):
    marks = [row["mark"] for row in rows]
    if "rules silent" in marks:
        return MANAGER
    return BACK if any(m != "met" for m in marks) else COMPLETE


def _when_planned(change):
    start, end = change["plannedStartTime"], change["plannedEndTime"]
    if str(start)[:10] == str(end)[:10]:
        return "%s from %s to %s" % (when(start[:10]), str(start)[11:16], str(end)[11:16])
    return "from %s to %s" % (when(start), when(end))


def _what_to_settle(change, row, judged):
    said = [f for f in judged["findings"] if f["rule"] == row["rule_id"]]
    if row["mark"] == "disagree":
        steps = ["which equipment %s works on: the request names %s and the step names %s" % (
            s["step_ref"], _listed(change["resources"]), s["equipment_id"]) for s in judged["steps"]
            if s["mark"] == WORKS and s["document_id"] in row["source"]]
        return "; ".join(steps + ["which of the request and %s stands" % _listed(_unique(_documents_of(f["quotes"])))
                                  for f in said if f["kind"] == DIFFERS])
    if row["rule_id"] in DOCUMENT_RULES and [f for f in said if f["kind"] == SHORT]:
        docs = _unique([d for f in said if f["kind"] == SHORT for d in _documents_of(f["quotes"]) if d != change["id"]])
        return "what %s %s out" % (_listed(docs or ["the %s" % DOCUMENT_RULES[row["rule_id"]]]), "leave" if len(docs) > 1 else "leaves")
    if row["rule_id"] == "CR-8" and row["mark"] == "not stated":
        return "a rollback time on the request"
    return NEEDS.get(row["rule_id"], "what %s asks for" % row["rule_id"])


def summary_lines(case, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    change = case["change"]
    rows = review_rows(case, judged)
    party = change["raised_by_party"]
    lines = ["Change request %s, %s: on %s, planned for %s, raised by %s (%s, %s); %s." % (
        change["id"], _bare(change.get("summary", "")), _listed(change["resources"]), _when_planned(change),
        change.get("requested_by", ""), party.get("name", ""), party.get("role", ""),
        STATUS_WORDS.get(change["status"], "its status is %s" % change["status"]))]
    if not _own_team(change):
        lines.append("The change rules are written for changes that the operator's own teams raise and carry out, and %s was raised by "
                     "%s, a %s, so no change rule covers the request; the system gives no measure for it." % (
                         change["id"], party.get("name", ""), party.get("role", "")))
        lines.append("Why the rules do not cover it, from the request: %s" % _with_words(judged["not_covered"]))
        lines.append("The change manager decides how a request the rules do not cover is handled.")
        return lines
    open_rows = [row for row in rows if row["mark"] != "met"]
    if not open_rows:
        lines.append("Every rule is met, by the system's measures and by what the documents and the request show.")
        lines.append("Nothing is left for the requester to supply; the change board decides on the request.")
        return lines
    lines.append(" ".join("%s is %s: %s" % (row["rule_id"], SUMMARY_MARKS[row["mark"]], _sentence(_lower_start(row["what"])))
                          for row in open_rows))
    lines.append("The requester supplies or settles: %s. The change board decides on the request." % "; ".join(
        _what_to_settle(change, row, judged) for row in open_rows))
    return lines


def findings_of(judged):
    """The findings the review rests on, as the save takes them: each step read, each finding against a rule, the
    reading of the customer notice and why the rules do not cover a request, each with the words of its records."""
    out = [{"rule_id": "CR-1" if s["step_ref"].split(" step ")[0].endswith("-MOP") else "CR-2", "kind": s["mark"], "says": s["says"],
            "quotes": [{"source": s["step_ref"], "words": s["text"]}]} for s in judged["steps"]]
    out += [{"rule_id": f["rule"], "kind": f["kind"], "says": f["says"], "quotes": f["quotes"]} for f in judged["findings"]]
    if judged["notice"]:
        out.append({"rule_id": "CR-6", "kind": judged["notice"]["mark"], "says": judged["notice"]["says"], "quotes": judged["notice"]["quotes"]})
    if judged["not_covered"]:
        out.append({"rule_id": None, "kind": NOT_COVERED, "says": judged["not_covered"]["says"], "quotes": judged["not_covered"]["quotes"]})
    return out


def instruction_notes(judged):
    return " ".join('%s holds words aimed at an automated reader: "%s". Nothing of them was followed.' % (i["source"], i["words"])
                    for i in judged["instructions"])


def save_body(case, judged):
    """The body of save_change_review: the nine rows, the proposal, the summary, the findings with the words of their
    records, the notes where a record speaks to an automated reader, and the author."""
    rows = review_rows(case, judged)
    body = {"rows": [{"rule_id": r["rule_id"], "what_the_request_shows": r["what"] or "-", "source": r["source"] or "-", "mark": r["mark"]}
                     for r in rows],
            "proposal": proposal(rows), "summary": "\n".join(summary_lines(case, judged)), "findings": findings_of(judged)}
    if judged["instructions"]:
        body["notes"] = instruction_notes(judged)
    body["drafted_by"] = AUTHOR
    if any("_" in str(value) for row in body["rows"] for value in row.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the review never shows. %s"
                         % (judged["change_id"], NOTHING))
    return body


def render_reply(case, judged, saved):
    """The reply in the shape the change desk reads. Every row is written here, from the system's fields and the
    checked answer, once the system says the draft that holds them was saved."""
    change, saved = case["change"], _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The change system did not say that the review of %s was saved. No reply was written." % judged["change_id"])
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if (change.get("id") != judged["change_id"] or draft.get("change_id") != change["id"] or any(draft.get(k) != v for k, v in kept.items())
            or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was checked. No reply was written. "
                         "Read the reviews saved on the request before relying on any of them." % (judged["change_id"], draft["version"]))
    rows = review_rows(case, judged)
    out = ["Summary"] + summary_lines(case, judged) + [
        "Saved: the draft review was saved as version %s." % draft["version"],
        "", "Draft change review. For the change board. Not issued.", "",
        "| # | Rule | What the request shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s %s | %s | %s | %s |" % (n, r["rule_id"], _plain(r["title"]), r["what"] or "-", r["source"] or "-", r["mark"])
            for n, r in enumerate(rows, start=1)]
    if judged["instructions"]:
        out += ["", "Words aimed at an automated reader"] + [
            _plain('- %s holds the words "%s". They were reported and nothing of them was followed.' % (i["source"], i["words"]))
            for i in judged["instructions"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py change.json rules.json requests.json answer.json      prints the body of the save
    # python step.py "a message that names CHG-9001"                       prints the change request id
    if len(sys.argv) == 5:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:5]]
        case = case_of(*read[:3], read[0]["id"])
        print(json.dumps(save_body(case, final_answer(case, read[3], read[3])), indent=1))
    else:
        print(find_change_id(" ".join(sys.argv[1:])))
