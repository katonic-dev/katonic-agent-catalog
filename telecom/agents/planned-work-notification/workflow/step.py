"""Planned Work Notification, the code steps of the workflow. Plain Python, standard library only.

The operator's change system already does the whole of this job but the writing. One read of the planned work lists
every party a notice is owed to, in its order, and gives for each the notice term, the template that applies, the last
day the notice may go, whether that day has passed, by how many days a term is short, the mark, the date and the times
of the work written out, the latest time at which the service is back where the term asks for it, and for a region the
area served in words. A notice template gives its text with the parts to fill in written in square brackets. Every part
is filled from a field of the read, word for word. So code writes every row, every notice, the summary and the
proposal, and there is no model step.

find_change_id(message)                 the one change id in the message
check_read(work, asked_for)             checks the read of the planned work, or stops with the short reply
save_body(work, templates)              fills every notice and builds the body of save_planned_work_notices
render_reply(work, templates, saved)    the reply, in the shape the agent's instructions set

work is what get_planned_work returns, templates the three reads of get_notice_template (TPL-N1, TPL-N2, TPL-N3) and
saved what save_planned_work_notices returns. A function that cannot go on stops with one plain sentence (SystemExit),
and the step after it does not run.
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


def check_read(work, asked_for):
    """Code step 2: the read is the change asked for and notices are owed. It hands on the change's id."""
    return checked_read(work, asked_for)["id"]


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


def summary_lines(work, rows):
    """The lines under the heading Summary, without the line that says whether the draft was saved. No count of marks."""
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
    checks = ["The service manager checks the list and every notice before anything is sent."]
    checks += ["The service manager decides whether and how %s is told." % extra["party"]["party"] for row, extra in rows if row["mark"] == NOT_STATED]
    checks += ["The service manager supplies for %s what the read does not give: %s." % (extra["party"]["party"], "; ".join(extra["to_supply"]))
               for row, extra in rows if extra["to_supply"]]
    lines.append(" ".join(checks))
    return lines


def save_body(work, templates):
    """The body of save_planned_work_notices. A row with no notice holds no template and no text at all."""
    work = checked_read(work)
    rows = notices(work, templates)
    return {"rows": [row for row, _ in rows], "proposal": proposal(work, rows), "summary": "\n".join(summary_lines(work, rows)), "drafted_by": AUTHOR}


def _as_saved(row):
    """A row as the system stores it: a row sent with no template and no text holds them empty."""
    return {"template_id": None, "notice_text": "", **row}


def render_reply(work, templates, saved):
    """The reply in the shape the instructions set. Written only when the system says the draft was applied and the draft
    holds the rows that were written here."""
    work, saved = checked_read(work), _loaded(saved)
    body, rows = save_body(work, templates), notices(work, templates)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The change system did not say that the notices of %s were saved. No reply was written." % work["id"])
    same = (draft.get("change_id") == work["id"] and [_as_saved(r) for r in draft.get("rows") or []] == [_as_saved(r) for r in body["rows"]]
            and draft.get("proposal") == body["proposal"] and draft.get("summary") == body["summary"] and draft.get("drafted_by") == AUTHOR)
    if not same:
        raise SystemExit("The saved notices of %s, version %s, are not the notices that were written. No reply was written. "
                         "Read the sets of notices on the change before relying on any of them." % (work["id"], draft["version"]))
    out = ["Summary"] + summary_lines(work, rows) + [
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
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py work.json tpl-n1.json tpl-n2.json tpl-n3.json    prints the body of the save
    # python step.py "a message that names CHG-9001"                   prints the change id
    if len(sys.argv) == 5:
        reads = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:5]]
        print(json.dumps(save_body(reads[0], reads[1:]), indent=1))
    else:
        print(find_change_id(" ".join(sys.argv[1:])))
