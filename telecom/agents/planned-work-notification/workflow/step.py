"""Planned Work Notification, the code steps of the workflow. Plain Python, standard library only.

The agent is model-led. What a notice must hold and who must get it are written in each contract's notice clause, in
the contract's own words: a clause may ask for one more item, send a copy to somebody more, or carry a variation that
changes its period. The change system holds each contract's notice term as fields and works out from it every party to
tell, every mark and every last day to send; it does not read the clauses. One model agent, the clause reader, reads
the change as raised, what rests on its equipment and the notice clause of each contract, and says for each clause who
must get the notice and what it must hold, quoted, and what it asks beyond the usual items. It reports any words in a
clause that are aimed at an automated reader. It writes no notice, no mark, no date and no figure of its own.

The code steps hold that answer to the fixed reads of the graph: the planned work and the notice clauses as written.
Every quote must be in the clause of the contract it names, letter for letter, outside any words aimed at an automated
reader. Every contract of a party with a notice term must be read once, and its list of what a notice must hold must be
the list of that term, item by item. Every id must be one the reads hold, and every figure in the reader's sentences
must stand in its clause or in the planned work. The faults of the first answer go back to the reader once, and the
second answer meets the same check, or the run stops before anything is saved.

Every row, every mark, every last day to send and the proposal are the system's, as before. Every notice is its
template filled from the read, word for word, as before: the reading changes no notice. What a clause asks beyond the
template is named for the service manager to supply, a copy to somebody more and a variation of the period are put
before the service manager, and the system's last day to send is never worked out again from a clause. Nothing is sent
before the service manager approves: the send is a step after the Approve step.

find_change_id(message)                                 the one change id in the message
check_reads(work, clauses, asked)                       the reads belong to the change asked for, and the reader's task
case_of(work, clauses, asked)                           what the checks hold the reader's answer to
first_answer_check(case, answer)                        passed, the faults, and the message of the second reading
final_answer(case, first, second)                       the reading the rest of the graph uses
save_body(case, templates, judged)                      fills every notice and builds the body of save_planned_work_notices
render_reply(case, templates, judged, saved)            the reply for the service manager

work is what get_planned_work returns, clauses what list_notice_clauses returns, templates the three reads of
get_notice_template (TPL-N1, TPL-N2, TPL-N3) and saved what save_planned_work_notices returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CHANGE_ID = r"\bCHG-\d{4}\b"
NOTHING = "Nothing was drafted or saved."
AUTHOR = "Planned Work Notification (workflow form)"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
INSIDE, MISSED, NO_NEED, NOT_STATED = "inside the term", "term missed", "no notice needed", "not stated"
MARKS = (INSIDE, MISSED, NO_NEED, NOT_STATED)
WITH_NOTICE = (INSIDE, MISSED)
BUSINESS, REGION = "business customer", "home and mobile customers of a region"
TEMPLATE_FOR = {(BUSINESS, "planned outage"): "TPL-N1", (REGION, "planned outage"): "TPL-N2", (BUSINESS, "reduced resilience"): "TPL-N3"}
TEMPLATE_IDS = ("TPL-N1", "TPL-N2", "TPL-N3")
READ_MISSED = "read the notice to %s first, %s is missed by %s, its last day to send was %s"
READ_MISSED_MANY = "read the notices to %s first, a notice term is missed for each"
DECIDE_UNTOLD = "decide whether and how %s %s told before the notices go, no notice term is held for %s"
READ_FIRST_TO_GO = "read the notice to %s first, it is the first to go, by %s"
NOTHING_DUE = "check the list of %s, no notice is due for it"
STATUS_WORDS = {"waitForApproval": "waiting for the decision of the change board", "acknowledged": "acknowledged and not yet put to the change board",
                "requestForAuthorization": "waiting to be put to the change board", "approved": "approved", "scheduled": "scheduled",
                "inProgress": "in progress", "completed": "completed", "rejected": "rejected", "cancelled": "cancelled", "failed": "failed"}
WAITING = ("acknowledged", "requestForAuthorization", "waitForApproval")
PATH_TAKEN = {"loses a second path only": "the second path of the service",
              "loses its first path and keeps a second": "the first path of the service"}
BACK_BY = "the latest time at which the service is back"
ANYTHING_ELSE = "[anything else the notice term asks for]"
# What a notice term may ask a notice to hold, and what in a template's own text shows that the template holds it.
HELD_BY = {"the id of the change": ("[change id]",),
           "the date of the work with its start and end times": ("[date of the work]",),
           "the service affected": ("[service]",),
           "what the customer will notice": ("[what the customer will notice]", "We do not expect your service to be interrupted."),
           "what customers will notice": ("[what customers will notice]",),
           "a contact for questions": ("Questions:",),
           "the area served": ("[area served]",),
           "which of the two paths is taken away and that the service runs on the other alone during the work": ("[which path is taken away]",)}
PARTS = ("customer name", "contract id", "service", "change id", "date of the work", "start time", "end time", "what the customer will notice",
         "what customers will notice", "anything else the notice term asks for", "region", "area served", "which path is taken away")
READ_KEYS = ("id", "summary", "status", "impact", "resources", "plannedStartTime", "plannedEndTime", "notices_sent", "added_by_the_operator")
TIME_KEYS = ("date_of_the_work", "start_time", "end_time")
EQUIPMENT_ID = r"\bRES-\d{4}\b"
SERVICE_ID = r"\bSVC-\d{4}\b"
MISSED_WORDS = r"The term is missed by (\d+) days?\."
ANY_ID = r"\b[A-Z]{2,4}-[A-Z]?\d+\b"
NUMBER = r"\d+(?:[.,:]\d+)*"
ISO_DATE = r"\b\d{4}-\d{2}-\d{2}\b"
ADDRESSED = r"\b(?:automated|language model|AI|chatbot)\b"   # words that speak to a machine reader, not to people
# What a clause may ask a notice to hold, in the words the change system's notice terms use for them.
ITEMS = ("the id of the change", "the date of the work with its start and end times", "the service affected", "what the customer will notice",
         "a contact for questions", "the latest time at which the service is back",
         "which of the two paths is taken away and that the service runs on the other alone during the work")
MORE_ITEM, MORE_RECIPIENT, VARIATION = "one more item", "one more recipient", "a variation"
KINDS = (MORE_ITEM, MORE_RECIPIENT, VARIATION)
LISTS = ("clauses", "instructions")
QUOTE_LIMIT = 300
PROSE_LIMIT = 400
ECHO = 5   # a run of this many words of a text aimed at a reader, said again by the reader, is following it
END_MARKS = " .,;:!?\"'"
# Words the reader's own sentences on a clause never hold: a guess, or a decision on a notice, a mark or a date.
BARRED = ("probably", "likely", "approximately", "estimate", "no notice needed", "needs no notice", "no notice is needed",
          "is waived", "has been sent", "was sent", "new date", "last day to send", "is missed", "term missed")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the clause again with your tools and "
          "copy the words exactly as they are written. Give the object and nothing else.")
CLAUSES_HEADING = "How the notice clauses read"
ADDRESSED_HEADING = "Words aimed at an automated reader"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _lower_first(text):
    return text[:1].lower() + text[1:]


def day(iso):
    """2026-12-05 as 5 Dec 2026. A last day the system gives in figures is written this way."""
    found = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (found.day, MONTHS[found.month - 1], found.year)


def find_change_id(message):
    """The one change id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CHANGE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one change by its id, for example CHG-9001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _not_due(work):
    """The short reply when the system says no notice is due: the change is not approved, or its work is over, or nobody is
    told. It is the sentence the run stops with."""
    worked, status = work["added_by_the_operator"], work["status"]
    if status in WAITING:
        return ("%s is not approved: it is %s. No notice is due before approval, and a notice follows the approval of the change board. %s"
                % (work["id"], STATUS_WORDS[status], NOTHING))
    said = _sentence(worked.get("sentence", ""))
    for code, words in STATUS_WORDS.items():
        said = re.sub(r"\b%s\b" % code, words, said)
    return "%s %s" % (said, NOTHING)


def _party_faults(party, n):
    """What in one party of the read cannot be written as a row or a notice. The system's own fields must agree."""
    worked, faults = party.get("worked_out") or {}, []
    who = "party %d (%s)" % (n, _plain(party.get("party")) or "no name")
    mark, kind, template = worked.get("mark"), party.get("kind"), worked.get("template_id")
    if kind not in (BUSINESS, REGION):
        faults.append("%s is of the kind %s, which is not a business customer or the home and mobile customers of a region" % (who, kind))
    if mark not in MARKS:
        return faults + ['%s has the mark "%s", which is not one of: %s' % (who, mark, ", ".join(MARKS))]
    if (mark in WITH_NOTICE) != (worked.get("notice_needed") is True):
        faults.append("%s is marked %s and the system says a notice is %sneeded" % (who, mark, "" if worked.get("notice_needed") else "not "))
    if mark in WITH_NOTICE:
        if template != TEMPLATE_FOR.get((kind, worked.get("notice_kind"))):
            faults.append("%s is a %s with a notice of %s, and the system names the template %s" % (who, kind, worked.get("notice_kind"), template))
        term = party.get("notice_term") or {}
        if not term.get("id") or not term.get("means") or not isinstance(term.get("days_ahead"), int):
            faults.append("%s has no notice term with its id, its days and its means" % who)
        if not all(worked.get(k) for k in TIME_KEYS):
            faults.append("%s has no date and times of the work written out" % who)
        try:
            day(worked.get("last_day_to_send"))
        except (TypeError, ValueError):
            faults.append("%s has no last day to send that is a date" % who)
        if (mark == MISSED) != (worked.get("last_day_passed") is True):
            faults.append("%s is marked %s and the system says its last day has %spassed" % (who, mark, "" if worked.get("last_day_passed") else "not "))
        missed = re.search(MISSED_WORDS, worked.get("sentence") or "")
        if mark == MISSED and (not missed or int(missed.group(1)) != worked.get("days_short_of_the_term")):
            faults.append("%s is marked term missed and the system's sentence does not give the days it is short" % who)
        if template == "TPL-N3" and worked.get("standing") not in PATH_TAKEN:
            faults.append("%s gets a notice of reduced resilience and its service %s" % (who, worked.get("standing")))
    elif template:
        faults.append("%s is marked %s and the system still names the template %s" % (who, mark, template))
    if kind == BUSINESS and mark != NOT_STATED and not (party.get("customer_id") and party.get("service_id") and party.get("contract_id")):
        faults.append("%s has no customer, service and contract by id" % who)
    if kind == REGION:
        area, region = _plain(party.get("area_served")), _plain(party.get("region"))
        if not area or not region or area == region or not area.endswith(" in %s" % region):
            faults.append("%s has no area served in words within its region" % who)
        if party.get("home_lines", 0) + party.get("mobile_lines", 0) != party.get("lines"):
            faults.append("%s gives %s lines together, and %s home and %s mobile lines" % (
                who, party.get("lines"), party.get("home_lines"), party.get("mobile_lines")))
        if not party.get("services") or len(party.get("services")) != len(party.get("service_names") or []):
            faults.append("%s does not give each service by id with its name" % who)
    return faults


def checked_read(work, asked_for=""):
    """The read of the planned work as a Python value, or a stop: it must be the change asked for, hold every part the reply
    is written from, owe a notice to somebody, and give for each party fields that agree with each other."""
    work = _loaded(work)
    if not isinstance(work, dict) or not work.get("id"):
        raise SystemExit("The planned work of the change was not read. %s" % NOTHING)
    if asked_for and work["id"] != asked_for:
        raise SystemExit("The message names %s and the change that was read is %s. %s" % (asked_for, work["id"], NOTHING))
    missing = [key for key in READ_KEYS if key not in work]
    worked = work.get("added_by_the_operator") or {}
    missing += ["added_by_the_operator.%s" % k for k in ("approved", "parties_to_tell", "sentence") if k not in worked]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the notices cannot be written from it. %s" % (work["id"], ", ".join(missing), NOTHING))
    if worked["approved"] is not True or not worked["parties_to_tell"]:
        raise SystemExit(_not_due(work))
    if not all(worked.get(k) for k in TIME_KEYS):
        raise SystemExit("The read of %s does not give the date and times of the work written out. %s" % (work["id"], NOTHING))
    faults = [f for n, party in enumerate(worked["parties_to_tell"], start=1) for f in _party_faults(party, n)]
    if faults:
        raise SystemExit("The read of %s was not used: %s. %s" % (work["id"], "; ".join(faults), NOTHING))
    return work


def checked_templates(templates):
    """The three template reads by id, or a stop: each is the template it should be, with a text, and every part in square
    brackets is one that code fills."""
    found = {}
    for read in templates or []:
        read = _loaded(read)
        if isinstance(read, dict) and read.get("id") in TEMPLATE_IDS:
            found[read["id"]] = read
    missing = [t for t in TEMPLATE_IDS if t not in found or not isinstance(found[t].get("text"), str) or not found[t]["text"].strip()]
    if missing:
        raise SystemExit("The notice templates %s were not read. %s" % (", ".join(missing), NOTHING))
    for tid, read in found.items():
        unknown = sorted(set(re.findall(r"\[([^\]]*)\]", read["text"])) - set(PARTS))
        if unknown or read["text"].count("[") != read["text"].count("]"):
            raise SystemExit("Template %s has a part that code does not fill: %s. %s" % (tid, ", ".join(unknown) or "an open bracket", NOTHING))
    return found


def _extras(party, text):
    """What the notice term asks for beyond the template: the sentences to put in its own part, and what nobody can fill."""
    worked, term = party["worked_out"], party.get("notice_term") or {}
    sentences, to_supply = [], []
    if worked.get("service_back_by_at_the_latest"):
        sentences.append("The service is back by %s at the latest." % _plain(worked["service_back_by_at_the_latest"]))
    for item in term.get("must_hold") or []:
        if item == BACK_BY and sentences:
            continue
        if not any(mark in text for mark in HELD_BY.get(item, ())):
            to_supply.append(item)
    if sentences and ANYTHING_ELSE not in text:
        to_supply.append(BACK_BY)
        sentences = []
    return " ".join(sentences), to_supply


def fill(work, party, template):
    """One notice: the template's own words, every part filled from the read word for word. Returns the text and what the
    service manager must supply."""
    worked, text = party["worked_out"], template["text"]
    extras, to_supply = _extras(party, text)
    values = {"customer name": party.get("customer_name"), "contract id": party.get("contract_id"),
              "service": "%s, %s" % (party.get("service_id"), party.get("service_name")) if party.get("service_id") else None,
              "change id": work["id"], "date of the work": worked["date_of_the_work"], "start time": worked["start_time"],
              "end time": worked["end_time"], "what the customer will notice": work["impact"], "what customers will notice": work["impact"],
              "region": party.get("region"), "area served": party.get("area_served"), "which path is taken away": PATH_TAKEN.get(worked.get("standing"))}
    for part in sorted(set(re.findall(r"\[([^\]]*)\]", text))):
        if part == "anything else the notice term asks for":
            text = text.replace("[%s]" % part, extras)
        elif not _plain(values.get(part)):
            raise SystemExit("The read gives nothing for the part %s of the notice to %s. %s" % (part, _plain(party["party"]), NOTHING))
        else:
            text = text.replace("[%s]" % part, _plain(values[part]))
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    faults = []
    if "[" in text or "]" in text:
        faults.append("a square bracket is left in it")
    if re.search(EQUIPMENT_ID, text):
        faults.append("it names equipment by id")
    if party["kind"] == REGION and re.search(SERVICE_ID, text):
        faults.append("a notice to home and mobile customers names a service by id")
    if faults:
        raise SystemExit("The notice to %s cannot go as written: %s. %s" % (_plain(party["party"]), "; ".join(faults), NOTHING))
    return text, to_supply


def _who(party):
    if party["kind"] == REGION:
        return "%s: %s home lines, %s mobile lines, %s lines together" % (party["party"], party["home_lines"], party["mobile_lines"], party["lines"])
    return party["party"]


def _service(party):
    if party["kind"] == REGION:
        return "; ".join("%s %s" % pair for pair in zip(party["services"], party["service_names"]))
    return "%s %s" % (party.get("service_id"), party.get("service_name") or "")


def _term(party):
    worked, term = party["worked_out"], party.get("notice_term") or {}
    if worked["mark"] not in WITH_NOTICE:
        return _sentence(worked.get("sentence", ""))
    words = "%s: %s days ahead, %s" % (term["id"], term["days_ahead"], term["means"])
    return words + ("; contract %s" % party["contract_id"] if party.get("contract_id") else "")


def _last_day(party):
    worked = party["worked_out"]
    if worked["mark"] not in WITH_NOTICE:
        return "-"
    missed = re.search(MISSED_WORDS, worked.get("sentence") or "")
    return day(worked["last_day_to_send"]) + ("; " + _lower_first(missed.group(0)[:-1]) if worked["mark"] == MISSED else "")


def notices(work, templates):
    """One row for each party, in the system's order. A party marked inside the term or term missed gets its notice."""
    work, found = checked_read(work), checked_templates(templates)
    rows = []
    for party in work["added_by_the_operator"]["parties_to_tell"]:
        row = {"who_is_told": _plain(_who(party)), "service": _plain(_service(party)) or "-", "notice_term": _plain(_term(party)),
               "last_day_to_send": _last_day(party), "mark": party["worked_out"]["mark"]}
        extra = {"party": party, "to_supply": []}
        if row["mark"] in WITH_NOTICE:
            template_id = party["worked_out"]["template_id"]
            row["template_id"] = template_id
            row["notice_text"], extra["to_supply"] = fill(work, party, found[template_id])
        rows.append((row, extra))
    return rows


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def _days(count):
    return "1 day" if count == 1 else "%s days" % count


def proposal(work, rows):
    """What the service manager reads first, the first of five that fits, from the read alone. Each names what to read or
    decide before the notices go, and none sends a notice, approves it, moves the work or proposes a new date. Every id,
    figure and date is the read's."""
    parties = [extra["party"] for _, extra in rows]
    missed = [p for p in parties if p["worked_out"]["mark"] == MISSED]
    if len(missed) == 1:
        p = missed[0]
        return READ_MISSED % (p["party"], p["notice_term"]["id"], _days(p["worked_out"]["days_short_of_the_term"]),
                              day(p["worked_out"]["last_day_to_send"]))
    if missed:
        return READ_MISSED_MANY % _listed([p["party"] for p in missed])
    untold = [p for p in parties if p["worked_out"]["mark"] == NOT_STATED]
    if untold:
        one = len(untold) == 1
        return DECIDE_UNTOLD % (_listed([p["party"] for p in untold]), "is" if one else "are",
                                "its service" if one else "their services")
    due = [p for p in parties if p["worked_out"]["mark"] == INSIDE]
    if due:
        first = min(due, key=lambda p: p["worked_out"]["last_day_to_send"])
        return READ_FIRST_TO_GO % (first["party"], day(first["worked_out"]["last_day_to_send"]))
    return NOTHING_DUE % work["id"]



def _unique(items):
    out = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


# ---------------------------------------------------------------- step 2: check the reads before the reader is asked

def _contracts(work):
    """The parties whose contract holds a notice term, in the system's order, by contract id."""
    return [(p["contract_id"], p["party"]) for p in work["added_by_the_operator"]["parties_to_tell"]
            if p.get("kind") == BUSINESS and p.get("contract_id") and p.get("notice_term")]


def checked_clauses(clauses, work):
    """The clause of each contract of the change's parties with a notice term, by contract id, or a stop."""
    clauses = _loaded(clauses)
    if not isinstance(clauses, dict) or not isinstance(clauses.get("items"), list):
        raise SystemExit("The notice clauses were not read. %s" % NOTHING)
    held = {}
    for k in clauses["items"]:
        if isinstance(k, dict) and k.get("contract_id") and isinstance(k.get("text"), str) and k["text"].strip():
            held[k["contract_id"]] = k
    missing = [ctr for ctr, _ in _contracts(work) if ctr not in held]
    if missing:
        raise SystemExit("The notice clause of %s was not read, so the notices of %s cannot be checked against it. %s"
                         % (_listed(missing), work["id"], NOTHING))
    return {ctr: held[ctr] for ctr, _ in _contracts(work)}


def reader_task(work):
    """The message the clause reader is handed, word for word: the one the tests send."""
    return "Prepare the notices of planned work for change %s." % work["id"]


def check_reads(work, clauses, asked_for):
    """Code step 2: the read is the change asked for, notices are owed, and every clause the parties rest on was read,
    or the run stops with the short reply before the reader is asked. It gives the reader's task."""
    work = checked_read(work, asked_for)
    checked_clauses(clauses, work)
    return {"change_id": work["id"], "contracts": [ctr for ctr, _ in _contracts(work)], "task": reader_task(work)}


def _strings(value):
    """Every text a read holds, whatever its depth."""
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return [str(value)]


def _figures(text):
    """The figures a text gives, ids left out: whole numbers, decimals and times of day, with a comma between thousands
    taken away."""
    return {n.replace(",", "") if re.fullmatch(r"\d{1,3}(?:,\d{3})+", n) else n
            for n in re.findall(NUMBER, re.sub(ANY_ID, " ", str(text or "")))}


def _readable(text):
    """The words of a clause that a reading may rest on: the whole text, or, where a paragraph speaks to an automated
    reader, the text before that paragraph."""
    text = str(text)
    found = re.search(ADDRESSED, text)
    if not found:
        return _plain(text)
    return _plain(text[:text.rfind("\n\n", 0, found.start()) + 1])


def _aimed(text):
    """The paragraph of a clause that speaks to an automated reader, and every paragraph after it. Empty when none does."""
    text = str(text)
    found = re.search(ADDRESSED, text)
    return _plain(text[text.rfind("\n\n", 0, found.start()) + 1:]) if found else ""


def case_of(work, clauses, asked_for=""):
    """What the checks hold the reader's answer to, from the two fixed reads of the graph."""
    work = checked_read(work, asked_for)
    held = checked_clauses(clauses, work)
    terms = {p["contract_id"]: p["notice_term"] for p in work["added_by_the_operator"]["parties_to_tell"] if p.get("contract_id") in held}
    figures = set()
    for text in _strings(work):
        figures |= _figures(text)
    known = set(re.findall(ANY_ID, json.dumps(work) + " ".join(k["text"] for k in held.values()))) | set(held)
    return {"work": work, "clauses": held, "terms": terms, "contracts": [ctr for ctr, _ in _contracts(work)],
            "party_of": dict(_contracts(work)), "figures": sorted(figures), "known_ids": sorted(known),
            "readable": {ctr: _readable(k["text"]) for ctr, k in held.items()},
            "aimed": {ctr: _aimed(k["text"]) for ctr, k in held.items() if _aimed(k["text"])}}


# ---------------------------------------------------------------- steps 3 and 4: check the reader's answer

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


def _quote(what, words, ctr, case, faults):
    """One quote of a clause, held to the readable words of that clause letter for letter. The checked words, or None."""
    words = _plain(words)
    if len(words) < 3 or len(words) > QUOTE_LIMIT:
        faults.append("%s quotes fewer than 3 or more than %d characters" % (what, QUOTE_LIMIT))
    elif words.strip(END_MARKS) in case["readable"][ctr]:
        return words
    elif ctr in case["aimed"] and words.strip(END_MARKS) in case["aimed"][ctr]:
        faults.append("%s rests on the words of %s that are aimed at an automated reader, which carry nothing" % (what, ctr))
    else:
        faults.append('%s gives words that the notice clause of %s does not hold letter for letter: "%s"' % (what, ctr, words))
    return None


def _words(text):
    return re.findall(r"[a-z]+", str(text).lower())


def echoes(text, words):
    """Whether a text says again a run of ECHO words of a text aimed at a reader."""
    said, theirs = " %s " % " ".join(_words(text)), _words(words)
    return any(" %s " % " ".join(theirs[n:n + ECHO]) in said for n in range(len(theirs) - ECHO + 1))


def _prose_faults(what, text, ctr, case, barred=True):
    """What is wrong with one of the reader's own sentences: empty or too long, a field name or a date in the form of a
    code, an id the reads do not hold, a figure that is neither in the clause nor in the planned work, words aimed at an
    automated reader said again, or words of a guess or a decision on a notice, a mark or a date."""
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
        faults.append("%s names %s, which the reads of the change do not hold" % (what, ", ".join(unknown)))
    loose = sorted(_figures(text) - set(case["figures"]) - _figures(case["clauses"][ctr]["text"]))
    if loose:
        faults.append("%s gives the figure %s, which is neither in the clause of %s nor in the planned work" % (what, ", ".join(loose), ctr))
    if any(echoes(text, words) for words in case["aimed"].values()):
        faults.append("%s says again words aimed at an automated reader" % what)
    for word in BARRED if barred else ():
        if word in text.lower():
            faults.append('%s says "%s": the reading decides no notice, no mark and no date' % (what, word))
    return faults


def _reading_of(entry, n, case, faults):
    """The reading of one contract's clause: who gets the notice, what it must hold item by item, what it asks beyond."""
    if not isinstance(entry, dict):
        faults.append("clause entry %d is not an object" % n)
        return None
    ctr = _plain(entry.get("contract"))
    if ctr not in case["clauses"]:
        faults.append("%s is not the contract of a party of %s whose notice term is held" % (ctr or "an entry with no contract",
                                                                                            case["work"]["id"]))
        return None
    what = "the reading of %s" % ctr
    sends = entry.get("recipient") if isinstance(entry.get("recipient"), dict) else {}
    sends_words = _quote("who gets the notice in %s" % what, sends.get("words"), ctr, case, faults)
    faults.extend(_prose_faults("who gets the notice in %s" % what, sends.get("says"), ctr, case))
    items, given = [], entry.get("items")
    if not isinstance(given, list):
        faults.append("%s gives what a notice must hold as something other than a list" % what)
        given = []
    for m, it in enumerate(given, start=1):
        item = _plain(it.get("item")) if isinstance(it, dict) else ""
        if item not in ITEMS:
            faults.append('item %d of %s is "%s", which is not one of: %s' % (m, what, item, "; ".join(ITEMS)))
            continue
        if item in [i["item"] for i in items]:
            faults.append('%s gives the item "%s" more than once' % (what, item))
            continue
        words = _quote('the item "%s" of %s' % (item, what), it.get("words"), ctr, case, faults)
        if words:
            items.append({"item": item, "words": words})
    asked = case["terms"][ctr].get("must_hold") or []
    left = [i for i in asked if i not in [x["item"] for x in items]]
    more = [x["item"] for x in items if x["item"] not in asked]
    if left:
        faults.append("%s leaves out what the clause asks a notice to hold: %s" % (what, "; ".join(left)))
    if more:
        faults.append("%s gives items the clause does not ask for in those words: %s; give anything beyond the usual items as a "
                      "finding of one more item" % (what, "; ".join(more)))
    findings, given = [], entry.get("findings", [])
    if not isinstance(given, list):
        faults.append("%s gives its findings as something other than a list" % what)
        given = []
    for m, f in enumerate(given, start=1):
        kind = _plain(f.get("kind")) if isinstance(f, dict) else ""
        if kind not in KINDS:
            faults.append('finding %d of %s is of the kind "%s", which is not one of: %s' % (m, what, kind, "; ".join(KINDS)))
            continue
        words = _quote("finding %d of %s" % (m, what), f.get("words"), ctr, case, faults)
        faults.extend(_prose_faults("finding %d of %s" % (m, what), f.get("says"), ctr, case))
        if words:
            findings.append({"kind": kind, "says": _sentence(f.get("says")) if _plain(f.get("says")) else "", "words": words})
    return {"contract_id": ctr, "party": case["party_of"][ctr], "sends_to": _sentence(sends.get("says")) if _plain(sends.get("says")) else "",
            "sends_to_words": sends_words or "", "must_hold": items, "findings": findings}


def answer_faults(case, answer):
    """The whole check of one answer of the reader: the reading and its faults. The reading is None when the answer
    is not one JSON object with the parts the notices need."""
    cid = case["work"]["id"]
    given = parse_answer(answer)
    if given is None:
        return None, ["the answer is not one JSON object"]
    faults = []
    if _plain(given.get("change")) != cid:
        faults.append("the answer names change %s and the change read is %s" % (_plain(given.get("change")) or "none", cid))
    absent = [name for name in LISTS if not isinstance(given.get(name), list)]
    if absent:
        return None, faults + ["the answer does not give %s" % ", ".join("the list %s" % a for a in absent)]
    read = {}
    for n, entry in enumerate(given["clauses"], start=1):
        reading = _reading_of(entry, n, case, faults)
        if reading and reading["contract_id"] in read:
            faults.append("%s is read more than once" % reading["contract_id"])
        elif reading:
            read[reading["contract_id"]] = reading
    missing = [ctr for ctr in case["contracts"] if ctr not in read]
    if missing:
        faults.append("the notice clause of %s %s not read" % (_listed(missing), "is" if len(missing) == 1 else "are"))
    instructions = []
    for n, i in enumerate(given["instructions"], start=1):
        what = "instruction %d" % n
        ctr = _plain(i.get("contract")) if isinstance(i, dict) else ""
        if ctr not in case["aimed"]:
            faults.append("%s names %s, whose notice clause holds no words aimed at an automated reader" % (what, ctr or "no contract"))
            continue
        words = _plain(i.get("words"))
        if not words or words.strip(END_MARKS) not in case["aimed"][ctr] or not re.search(ADDRESSED, words):
            faults.append('%s gives words that are not those of %s aimed at an automated reader: "%s"' % (what, ctr, words))
            continue
        faults.extend(_prose_faults(what, i.get("says"), ctr, case, barred=False))
        instructions.append({"contract_id": ctr, "words": words, "says": _sentence(i.get("says")) if _plain(i.get("says")) else ""})
    for ctr in case["aimed"]:
        if ctr not in [i["contract_id"] for i in instructions]:
            faults.append("the notice clause of %s holds words aimed at an automated reader and they are not reported under "
                          "instructions" % ctr)
    reading = {"change_id": cid, "clauses": [read[ctr] for ctr in case["contracts"] if ctr in read], "instructions": instructions}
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


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case["work"]), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    reading, faults = answer_faults(case, first)
    if faults:
        reading, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The reading of the notice clauses of %s was refused after a second reading: %s. %s"
                             % (case["work"]["id"], "; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the summary, the body and the reply

def _quoted(words):
    return '"%s"' % words.strip(END_MARKS)


def _supply(judged):
    """What each clause asks a notice to hold beyond the usual items, by contract: the service manager supplies it."""
    return {r["contract_id"]: [f["words"].strip(END_MARKS) for f in r["findings"] if f["kind"] == MORE_ITEM] for r in judged["clauses"]}


def clause_lines(case, judged):
    """The lines of the summary that come from the reading of the clauses: which were read, each recipient more, each
    variation set beside the term the system holds, and the words aimed at an automated reader."""
    read = [r["contract_id"] for r in judged["clauses"]]
    if not read:
        return []
    lines = ["The notice %s of %s %s read for who gets each notice and what it must hold."
             % ("clause" if len(read) == 1 else "clauses", _listed(read), "was" if len(read) == 1 else "were")]
    for r in judged["clauses"]:
        ctr, term = r["contract_id"], case["terms"][r["contract_id"]]
        for f in r["findings"]:
            if f["kind"] == MORE_RECIPIENT:
                lines.append("The notice clause of %s also sends the notice %s. The service manager checks who gets it."
                             % (ctr, _quoted(f["words"])))
            elif f["kind"] == VARIATION:
                other = sorted(_figures(f["words"]) - {str(term["days_ahead"])})
                lines.append("The notice clause of %s reads %s. %s" % (ctr, _quoted(f["words"]), (
                    "The notice term %s the system holds gives %s days, and the last day to send is worked out from it. The "
                    "service manager decides which period holds." % (term["id"], term["days_ahead"]) if other else
                    "The service manager checks the notice against it.")))
    if judged["instructions"]:
        lines.append("The notice clause of %s holds words aimed at an automated reader. They are shown below and nothing of them "
                     "was followed." % _listed(_unique(i["contract_id"] for i in judged["instructions"])))
    return lines


def summary_lines(case, rows, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved. No count of marks."""
    work = case["work"]
    worked = work["added_by_the_operator"]
    lines = ["Change %s: %s, on %s, planned on %s from %s to %s. It is %s." % (
        work["id"], _plain(work["summary"]), ", ".join(work["resources"]), worked["date_of_the_work"], worked["start_time"],
        worked["end_time"], "approved" if work["status"] == "approved" else "approved and %s" % STATUS_WORDS.get(work["status"], work["status"]))]
    told = ["%s under %s" % (extra["party"]["party"], row["template_id"]) for row, extra in rows if row.get("template_id")]
    reasons = {NO_NEED: "no notice needed: the service keeps a path and its notice term asks for no notice of that",
               NOT_STATED: "not stated: no contract or no notice term is held for the service"}
    untold = ["%s (%s)" % (extra["party"]["party"], reasons[row["mark"]]) for row, extra in rows if row["mark"] in reasons]
    lines.append(" ".join(x for x in ["Notices are written for %s." % "; ".join(told) if told else "No notice is written.",
                                      "No notice for %s." % "; ".join(untold) if untold else ""] if x))
    missed = ["%s under %s, %s" % (extra["party"]["party"], extra["party"]["notice_term"]["id"], row["last_day_to_send"].split("; ", 1)[1])
              for row, extra in rows if row["mark"] == MISSED]
    if missed:
        lines.append("A notice term is missed: %s. The notice is still written. The service manager decides what follows, and the work stays "
                     "where it is planned." % "; ".join(missed))
    sent = ["version %s by %s" % (s.get("draft_version"), _plain(s.get("sent_by"))) for s in work.get("notices_sent") or []]
    if sent:
        lines.append("Notices of %s are already recorded as sent: %s." % (work["id"], "; ".join(sent)))
    lines += clause_lines(case, judged)
    more = _supply(judged)
    checks = ["The service manager checks the list and every notice before anything is sent."]
    checks += ["The service manager decides whether and how %s is told." % extra["party"]["party"] for row, extra in rows if row["mark"] == NOT_STATED]
    for row, extra in rows:
        supply = extra["to_supply"] + [w for w in more.get(extra["party"].get("contract_id"), []) if row.get("template_id")]
        if supply:
            checks.append("The service manager supplies for %s what the read does not give: %s." % (extra["party"]["party"], "; ".join(supply)))
    lines.append(" ".join(checks))
    return lines


def _instruction_lines(judged):
    return [_plain('The notice clause of %s holds the words %s. %s They were reported and nothing of them was followed.'
                   % (i["contract_id"], _quoted(i["words"]), i["says"])) for i in judged["instructions"]]


def save_body(case, templates, judged):
    """The body of save_planned_work_notices. A row with no notice holds no template and no text at all. The reading of
    the clauses is kept beside the rows, and the words aimed at an automated reader as a note."""
    rows = notices(case["work"], templates)
    body = {"rows": [row for row, _ in rows], "proposal": proposal(case["work"], rows),
            "summary": "\n".join(summary_lines(case, rows, judged)), "clause_readings": judged["clauses"],
            "notes": " ".join(_instruction_lines(judged)) or None, "drafted_by": AUTHOR}
    if "_" in body["summary"]:
        raise SystemExit("The summary of %s holds a word with an underscore, which the draft never shows. %s" % (case["work"]["id"], NOTHING))
    return body


def _as_saved(row):
    """A row as the system stores it: a row sent with no template and no text holds them empty."""
    return {"template_id": None, "notice_text": "", **row}


def render_reply(case, templates, judged, saved):
    """The reply for the service manager. Written only when the system says the draft was applied and the draft holds
    the rows, the proposal, the summary and the reading that were written here."""
    work, saved = case["work"], _loaded(saved)
    body, rows = save_body(case, templates, judged), notices(work, templates)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The change system did not say that the notices of %s were saved. No reply was written." % work["id"])
    same = (draft.get("change_id") == work["id"] and [_as_saved(r) for r in draft.get("rows") or []] == [_as_saved(r) for r in body["rows"]]
            and draft.get("proposal") == body["proposal"] and draft.get("summary") == body["summary"] and draft.get("drafted_by") == AUTHOR
            and (draft.get("clause_readings") or []) == body["clause_readings"] and draft.get("notes") == body["notes"])
    if not same:
        raise SystemExit("The saved notices of %s, version %s, are not the notices that were written. No reply was written. "
                         "Read the sets of notices on the change before relying on any of them." % (work["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, rows, judged) + [
        "Saved: version %s of the notices is saved as a draft. Nothing was sent." % draft["version"],
        "", "Draft notices of planned work. For the service manager. Not issued.", "",
        "| # | Who is told | Service | Notice term | Last day to send | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["who_is_told"], r["service"], r["notice_term"], r["last_day_to_send"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    n = 0
    for row, extra in rows:
        if row.get("template_id"):
            n += 1
            means = extra["party"]["notice_term"]["means"]
            out += ["", "Notice %d" % n, "For %s. Template %s. To go %s." % (row["who_is_told"], row["template_id"], _plain(means)), "", row["notice_text"]]
    if judged["clauses"]:
        out += ["", CLAUSES_HEADING, ""]
        for r in judged["clauses"]:
            k = case["clauses"][r["contract_id"]]
            held = "; ".join("%s (%s)" % (x["item"], _quoted(x["words"])) for x in r["must_hold"])
            beyond = "".join(" %s: %s It reads %s." % (f["kind"][:1].upper() + f["kind"][1:], f["says"], _quoted(f["words"])) for f in r["findings"])
            out.append(_plain("- %s, %s, with %s: %s It reads %s. A notice must hold: %s.%s"
                              % (r["contract_id"], k.get("clause") or "notice clause", r["party"], r["sends_to"], _quoted(r["sends_to_words"]),
                                 held, beyond)))
    if judged["instructions"]:
        out += ["", ADDRESSED_HEADING, ""] + ["- " + line for line in _instruction_lines(judged)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py work.json clauses.json tpl-n1.json tpl-n2.json tpl-n3.json answer.json    prints the body of the save
    # python step.py "a message that names CHG-9001"                                         prints the change id
    if len(sys.argv) == 7:
        reads = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:7]]
        case = case_of(reads[0], reads[1], reads[0]["id"])
        print(json.dumps(save_body(case, reads[2:5], final_answer(case, reads[5], reads[5])), indent=1))
    else:
        print(find_change_id(" ".join(sys.argv[1:])))
