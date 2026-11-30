"""Change Request Review, the code steps of the workflow. Plain Python, standard library only.

The operator's change system already does most of this job. One read of the change request gives the request as it was
received, its documents as text, how each service stands during the work, the windows and the freezes, and its own
measure of the five rules that turn on a figure or a date (CR-3, CR-5, CR-7, CR-8 and CR-9), each with a standing and
a sentence. A second read gives the nine rules in order. So code writes every row of the review from those fields, and
no model writes any of it.

Code also does the reading that a model got wrong on a cluster. It takes each numbered step of the method of procedure
and of the rollback plan and compares every id of equipment or a link in it with the ids the request names, character
for character: RES-2041 and RES-2014 are two ids. It counts the numbered steps, finds the rollback plan's time estimate
in minutes, and quotes a plan that is no plan whole, from the record.

What only a reader can give is two things. For each step that names equipment the request does not name, whether the
step does work on it or only confirms, checks or watches it. And, where a service loses its only path, whether the
request's own sentence on a customer notice says a notice is planned. The model step answers both by choosing from
closed lists. Code holds every answer to the question it was asked and every quote to the record.

find_change_id(message)                   the one change request id in the message
prepare(change, rules, asked_for)         checks the reads and builds the question the model answers
check_answer(change, rules, answer)       holds the model's answer to what was read, or stops
save_body(change, rules, judged)          the body of save_change_review
render_reply(change, rules, judged, saved)   the reply, in the shape the agent's instructions set

change is what get_change_request returns, rules what get_change_rules returns and saved what save_change_review
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, datetime

CHANGE_ID = r"\bCHG-\d{4}\b"
EQUIPMENT_ID = r"\bRES-\d+\b"
NUMBERED_STEP = r"^\s*(\d+)\.\s+(\S.*)$"
MINUTES = r"\b\d+\s+minutes?\b"
WORKS, ONLY_CHECKS = "works on it", "only confirms, checks or watches it"
STEP_MARKS = (WORKS, ONLY_CHECKS)
PLANNED, NOT_PLANNED, NOT_SAID = "says a notice is planned", "says no notice is planned", "does not say"
NOTICE_MARKS = (PLANNED, NOT_PLANNED, NOT_SAID)
NOTICE_MARK_TO_ROW = {PLANNED: "met", NOT_PLANNED: "not met", NOT_SAID: "not stated"}
SUMMARY_MARKS = {"not met": "not met", "not stated": "not stated", "disagree": "in disagreement"}
STANDING_TO_MARK = {"met": "met", "not met": "not met", "cannot be told": "not stated"}
OWN_TEAM = "the operator's own team"
MOP, RBK = "method of procedure", "rollback plan"
DOCUMENT_RULES = {"CR-1": MOP, "CR-2": RBK}
READING_RULES = ("CR-1", "CR-2", "CR-4", "CR-6")
CORE_MANAGER = "core network manager"
QUOTE_LIMIT = 300
WHOLE_PLAN_LIMIT = 300
AUTHOR = "Change Request Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
COMPLETE = "for the change board, complete"
BACK = "back to the requester"
MANAGER = "for the change manager, the rules do not cover it"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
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


def checked_reads(change, rules, asked_for=""):
    """The two reads as Python values, or a stop: the request must be the one asked for and hold every part the review
    is written from, and the rules must be a list of rules each given once, that the code knows how to write."""
    change, items = _loaded(change), _rules_list(rules)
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
    return change, items


def _own_team(change):
    return (change.get("raised_by_party") or {}).get("role") == OWN_TEAM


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


def notice_to_read(change):
    """The request's sentence on a customer notice, where a rule turns on it: a request of the operator's own teams on
    which a service loses its only path. Otherwise None."""
    facts = _reading_facts(change, "CR-6")
    only = list(facts.get("services_that_lose_their_only_path") or [])
    if not _own_team(change) or not only:
        return None
    return {"services_that_lose_their_only_path": only, "text": _plain(change.get("customer_notice"))}


def _reading_facts(change, rule_id):
    return next((r.get("facts") or {} for r in change["added_by_the_operator"]["rules_left_to_reading"] if r.get("rule_id") == rule_id), {})


def prepare(change, rules, asked_for=""):
    """Check the reads, then build what the model is given: the ids the request names, each step code found that names
    other equipment, and the request's sentence on a customer notice where a rule turns on it. Nothing else: every row
    is written by code from the system's fields."""
    change, _ = checked_reads(change, rules, asked_for)
    return {"change_id": change["id"], "the_request_names": list(change["resources"]),
            "ends_of_its_links": link_ends(change),
            "steps": [{k: s[k] for k in ("step_ref", "text", "equipment_id")} for s in steps_to_read(change)],
            "customer_notice": notice_to_read(change)}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "steps" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("steps"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list steps. %s" % NOTHING)
    return answer


def _check_notice(asked, given, faults):
    if asked is None:
        if given not in (None, {}, ""):
            faults.append("it judges a customer notice that was not asked about")
        return None
    if not isinstance(given, dict):
        faults.append("it gives no judgement of the customer notice")
        return None
    mark, says = given.get("mark"), _plain(given.get("says"))
    if mark not in NOTICE_MARKS:
        faults.append('the customer notice has the mark "%s", which is not one of: %s' % (mark, ", ".join(NOTICE_MARKS)))
    elif mark == NOT_SAID:
        if not says:
            return {"mark": mark, "says": ""}
        faults.append("the customer notice is said to say nothing and still quotes words")
    elif not asked["text"]:
        faults.append("the request gives no sentence on a customer notice, and the answer says it does")
    elif len(says) < 3 or len(says) > QUOTE_LIMIT:
        faults.append("the customer notice quotes fewer than 3 or more than %d characters" % QUOTE_LIMIT)
    elif says not in asked["text"]:
        faults.append("the customer notice quotes words that the request does not hold word for word")
    elif "plan" not in says.lower():
        faults.append("the words quoted for the customer notice say nothing of a plan")
    elif (mark == NOT_PLANNED) != bool(re.search(r"\b(not|no|none)\b", says, re.I)):
        faults.append('the words quoted for the customer notice do not say what the mark "%s" says' % mark)
    else:
        return {"mark": mark, "says": says}
    return None


def check_answer(change, rules, answer):
    """Hold the model's answer to what was read: every step it was asked about is judged once, every mark is one of
    its list, and the words quoted for the customer notice are in the request, letter for letter. Any fault stops."""
    change, _ = checked_reads(change, rules)
    answer = parse_answer(answer)
    asked = {(s["step_ref"], s["equipment_id"]): s for s in steps_to_read(change)}
    faults = []
    if answer.get("change_id") != change["id"]:
        faults.append("it names change request %s and the request read is %s" % (answer.get("change_id"), change["id"]))
    rows = [row for row in answer["steps"] if isinstance(row, dict)]
    if len(rows) != len(answer["steps"]):
        faults.append("an entry of steps is not an object")
    given = [(row.get("step_ref"), row.get("equipment_id")) for row in rows]
    for key in asked:
        if given.count(key) != 1:
            faults.append("%s on %s is %s" % (key[0], key[1], "missing" if not given.count(key) else "given %d times" % given.count(key)))
    for key in sorted({(str(a), str(b)) for a, b in given if (a, b) not in asked}):
        faults.append("%s on %s is not a step the question asked about" % key)
    judged = []
    for row in rows:
        key, mark = (row.get("step_ref"), row.get("equipment_id")), row.get("mark")
        if key not in asked:
            continue
        if mark not in STEP_MARKS:
            faults.append('%s on %s has the mark "%s", which is not one of: %s' % (key[0], key[1], mark, ", ".join(STEP_MARKS)))
        else:
            judged.append({**asked[key], "mark": mark})
    notice = _check_notice(notice_to_read(change), answer.get("customer_notice"), faults)
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    order = list(asked)
    judged.sort(key=lambda s: order.index((s["step_ref"], s["equipment_id"])))
    return {"change_id": change["id"], "steps": judged, "notice": notice}


# ---------------------------------------------------------------- the rows, from the system's fields

def _source(*ids):
    seen = []
    for x in ids:
        if x and x not in seen:
            seen.append(x)
    return "; ".join(seen) or "-"


def _row(rule, what, source, mark):
    what = _plain(what)
    what = what[:-1] if re.search(r'[.!?]"\.$', what) else what   # a quote that ends a cell keeps its own full stop only
    return {"rule_id": rule["id"], "title": rule.get("title", ""), "what": what, "source": _plain(source), "mark": mark}


def _measured_row(change, rule):
    m = next(x for x in change["added_by_the_operator"]["rule_measures"] if x.get("rule_id") == rule["id"])
    others = [c.get("change_id") for c in m.get("conflicts") or []]
    return _row(rule, m.get("sentence", ""), _source(change["id"], *(list(m.get("windows") or []) + list(m.get("freezes") or []) + others)),
                STANDING_TO_MARK[m["standing"]])


def _step_notes(change, judged, doc):
    """What a document's steps show that is no disagreement: ends of a link the request names, and equipment that the
    steps only confirm, check or watch."""
    notes = []
    ends = link_ends(change)
    for link, pair in ends.items():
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
            "confirms, checks or watches" if one else "confirm, check or watch", "it is" if one else "they are"))
    return notes


def _disagreements(change, judged, doc):
    out = []
    for s in judged["steps"]:
        if s["document_id"] == doc["id"] and s["mark"] == WORKS:
            close = [near(s["equipment_id"], named) for named in change["resources"]]
            out.append('%s names %s; %s step %d reads "%s"; %s is not an id the request names%s'
                       % (change["id"], _listed(change["resources"]), doc["id"], s["step"], s["text"], s["equipment_id"],
                          "".join(", and %s" % c for c in close if c)))
    return out


def _document_row(change, rule, judged):
    kind = DOCUMENT_RULES[rule["id"]]
    doc = _document(change, kind)
    if not doc:
        return _row(rule, "No %s is attached to the request." % kind, change["id"], "not met")
    against = _disagreements(change, judged, doc)
    if against:
        return _row(rule, "; ".join(against) + ".", _source(change["id"], doc["id"]), "disagree")
    steps, notes = numbered_steps(doc.get("text")), _step_notes(change, judged, doc)
    if kind == MOP:
        if not steps:
            return _row(rule, "%s is attached and has no numbered steps." % doc["id"], _source(change["id"], doc["id"]), "not met")
        what = "%s is attached and its steps are numbered, the last being step %d" % (doc["id"], steps[-1][0])
        return _row(rule, "; ".join([what] + notes) + ".", _source(change["id"], doc["id"]), "met")
    estimate = time_estimate(doc.get("text"))
    if steps and estimate:
        what = '%s is attached and has its own steps, the last being step %d; it reads "%s"' % (doc["id"], steps[-1][0], estimate)
        return _row(rule, "; ".join([what] + notes) + ".", _source(change["id"], doc["id"]), "met")
    lacking = " and no ".join(x for x in ("steps" if not steps else "", "time estimate in minutes" if not estimate else "") if x)
    text = _plain(doc.get("text"))
    if len(text) <= WHOLE_PLAN_LIMIT:
        what = '%s reads "%s"; it has no %s.' % (doc["id"], text, lacking)
    else:
        what = "%s is attached and has no %s." % (doc["id"], lacking)
    return _row(rule, what, _source(change["id"], doc["id"]), "not met")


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
    return _row(rule, "%s; %s." % (_services_line(facts), _bare(_notice_words(change))), change["id"],
                NOTICE_MARK_TO_ROW[judged["notice"]["mark"]])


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


def review_rows(change, rules, judged):
    """One row for every rule the rules list holds, in its order, each once."""
    change, items = checked_reads(change, rules)
    if not _own_team(change):
        return _silent_rows(change, items)
    rows = []
    for rule in items:
        if rule.get("measured_by_the_system"):
            rows.append(_measured_row(change, rule))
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
    if row["mark"] == "disagree":
        return "; ".join("which equipment %s works on: the request names %s and the step names %s" % (
            s["step_ref"], _listed(change["resources"]), s["equipment_id"]) for s in judged["steps"]
            if s["mark"] == WORKS and s["document_id"] in row["source"])
    if row["rule_id"] == "CR-8" and row["mark"] == "not stated":
        return "a rollback time on the request"
    return NEEDS.get(row["rule_id"], "what %s asks for" % row["rule_id"])


def summary_lines(change, rules, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    change, items = checked_reads(change, rules)
    rows = review_rows(change, items, judged)
    party = change["raised_by_party"]
    lines = ["Change request %s, %s: on %s, planned for %s, raised by %s (%s, %s); %s." % (
        change["id"], _bare(change.get("summary", "")), _listed(change["resources"]), _when_planned(change),
        change.get("requested_by", ""), party.get("name", ""), party.get("role", ""),
        STATUS_WORDS.get(change["status"], "its status is %s" % change["status"]))]
    if not _own_team(change):
        lines.append("The change rules are written for changes that the operator's own teams raise and carry out, and %s was raised by "
                     "%s, a %s, so no change rule covers the request; the system gives no measure for it." % (
                         change["id"], party.get("name", ""), party.get("role", "")))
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


def save_body(change, rules, judged):
    """The body of save_change_review: the nine rows, the proposal, the summary and the author."""
    rows = review_rows(change, rules, judged)
    body = {"rows": [{"rule_id": r["rule_id"], "what_the_request_shows": r["what"] or "-", "source": r["source"] or "-", "mark": r["mark"]}
                     for r in rows],
            "proposal": proposal(rows), "summary": "\n".join(summary_lines(change, rules, judged)), "drafted_by": AUTHOR}
    if any("_" in str(value) for row in body["rows"] for value in row.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the review never shows. %s"
                         % (judged["change_id"], NOTHING))
    return body


def render_reply(change, rules, judged, saved):
    """The reply in the shape the instructions set. Every row is written here, from the system's fields and the checked answer."""
    change, items = checked_reads(change, rules)
    saved = _loaded(saved)
    body = save_body(change, items, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The change system did not say that the review of %s was saved. No reply was written." % judged["change_id"])
    if (change.get("id") != judged["change_id"] or draft.get("change_id") != change["id"] or draft.get("rows") != body["rows"]
            or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was checked. No reply was written. "
                         "Read the reviews saved on the request before relying on any of them." % (judged["change_id"], draft["version"]))
    rows = review_rows(change, items, judged)
    out = ["Summary"] + summary_lines(change, items, judged) + [
        "Saved: the draft review was saved as version %s." % draft["version"],
        "", "Draft change review. For the change board. Not issued.", "",
        "| # | Rule | What the request shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s %s | %s | %s | %s |" % (n, r["rule_id"], _plain(r["title"]), r["what"] or "-", r["source"] or "-", r["mark"])
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py change.json rules.json answer.json      prints the body of the save
    # python step.py "a message that names CHG-9001"          prints the change request id
    if len(sys.argv) == 4:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        print(json.dumps(save_body(read[0], read[1], check_answer(*read)), indent=1))
    else:
        print(find_change_id(" ".join(sys.argv[1:])))
