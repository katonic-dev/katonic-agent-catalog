"""Trouble Ticket Enrichment, the code steps of the workflow. Plain Python, standard library only.

The operator's assurance system already does nearly all of this job. One read of the ticket places every alarm of the
window in one of five places, says whether each was raised during planned work, checks the site the ticket names
against the sites of the alarms, lists the changes carried out and the changes approved and not carried out, gives
each service that rests on the equipment its standing with its proof, and matches the similar past tickets. Each of
these comes with the system's own sentence. So code writes every row of the reply and every line of the summary from
those fields, and no model writes any of it.

What only a reader can give is one thing: whether a note on the ticket says that a test has not been run, which the
row for a ticket with no alarm on its equipment must say. The model step answers that, note by note, by choosing a
mark from a closed list and quoting the note's own words. Code holds every quote to the note it is said to come from.

find_ticket_id(message)          the one ticket id in the message
prepare(ticket, asked_for)       checks the read and builds the question the model answers
check_answer(ticket, answer)     holds the model's answer to what was read, or stops
save_body(ticket, judged)        the body of save_ticket_enrichment
render_reply(ticket, judged, saved)   the reply, in the shape the agent's instructions set

ticket is what get_trouble_ticket returns and saved what save_ticket_enrichment returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, datetime

TICKET_ID = r"\bTT-\d{4}\b"
NOT_RUN, SILENT = "says a test has not been run", "says nothing on a test"
NOTE_MARKS = (NOT_RUN, SILENT)
QUOTE_LIMIT = 200
AUTHOR = "Trouble Ticket Enrichment (workflow form)"
NOTHING = "Nothing was prepared or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
PLACES = {"on_this_resource": "on the ticket's equipment", "at_an_end_of_this_link": "at an end of the link",
          "downstream": "downstream of the ticket's equipment", "at_same_site": "at the same site", "elsewhere": "elsewhere"}
RELATED_PLACES = ("on_this_resource", "at_an_end_of_this_link", "downstream")
STATUS_WORDS = {"inProgress": "in progress", "acknowledged": "acknowledged", "pending": "pending", "held": "held",
                "resolved": "resolved", "closed": "closed", "cancelled": "cancelled", "rejected": "rejected"}
GROUPS = (("affected", "affected"), ("checked, nothing found", "checked_nothing_found"),
          ("changed in the window for another reason", "changed_for_another_reason"), ("not checked", "not_checked"))
SETTLE_SITE = "settle the site first, the ticket names %s and the alarms are at %s"
DECIDE_TEST = "decide whether to run a test of the service, the records hold no alarm on the ticket's equipment"
CHECK_CHANGE = "check change %s first, it ended %s before the first alarm"
READ_PAST = "read past ticket %s first, the system matched it on the same model and probable cause"
FIRST_ALARM = "start from the first alarm on the ticket's equipment, %s, raised %s"
ONLY_PROOF = "The only proof is the report this ticket was opened on"
READ_KEYS = ("id", "name", "status", "creationDate", "note", "relatedEntity", "alarms_in_window", "alarm_figures_worked_out",
             "site_check_worked_out", "changes_carried_out_in_the_seven_days_before", "changes_approved_and_not_carried_out",
             "services_depending_worked_out", "other_open_tickets", "similar_past_tickets", "window")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _joined(parts):
    """Several statements in one cell, separated by semicolons, with one full stop at the end."""
    kept = [_plain(part) for part in parts if _plain(part)]
    return "; ".join(part[:-1] if part.endswith(".") else part for part in kept) + "." if kept else ""


def _capital(text):
    return text[:1].upper() + text[1:]


def when(iso):
    """2026-11-28T07:42 as 28 Nov 2026 at 07:42, and a date alone as 28 Nov 2026."""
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


def find_ticket_id(message):
    """The one ticket id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(TICKET_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one trouble ticket by its id, for example TT-6001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(ticket, asked_for=""):
    """The read of the ticket as a Python value, or a stop: it must be the ticket asked for and hold every part the
    reply is written from."""
    ticket = _loaded(ticket)
    if not isinstance(ticket, dict) or not ticket.get("id"):
        raise SystemExit("The trouble ticket was not read. %s" % NOTHING)
    if asked_for and ticket["id"] != asked_for:
        raise SystemExit("The message names %s and the ticket that was read is %s. %s" % (asked_for, ticket["id"], NOTHING))
    missing = [key for key in READ_KEYS if key not in ticket]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the summary cannot be written from it. %s"
                         % (ticket["id"], ", ".join(missing), NOTHING))
    ids = [note.get("id") for note in ticket.get("note") or []]
    if len(ids) != len(set(ids)) or not all(ids):
        raise SystemExit("The notes of %s cannot be told apart by their ids. %s" % (ticket["id"], NOTHING))
    return ticket


def prepare(ticket, asked_for=""):
    """Check the read, then build what the model is given: the ticket's notes, each with its id, its author and its text.
    It is given nothing else: every other row is written by code from the system's fields."""
    ticket = checked_read(ticket, asked_for)
    return {"ticket_id": ticket["id"],
            "notes": [{"note_id": note["id"], "author": note.get("author", ""), "text": note.get("text", "")} for note in ticket["note"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "notes" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("notes"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list notes. %s" % NOTHING)
    return answer


def check_answer(ticket, answer):
    """Hold the model's answer to what was read: every note is judged once, every mark is one of its list, and the words
    quoted for a note that says a test has not been run are in that note, letter for letter. Any fault stops the run."""
    ticket = checked_read(ticket)
    answer = parse_answer(answer)
    notes = {note["id"]: _plain(note.get("text")) for note in ticket["note"]}
    faults = []
    if answer.get("ticket_id") != ticket["id"]:
        faults.append("it names ticket %s and the ticket read is %s" % (answer.get("ticket_id"), ticket["id"]))
    rows = [row for row in answer["notes"] if isinstance(row, dict)]
    if len(rows) != len(answer["notes"]):
        faults.append("an entry of notes is not an object")
    given = [row.get("note_id") for row in rows]
    for note_id in notes:
        if given.count(note_id) != 1:
            faults.append("note %s is %s" % (note_id, "missing" if not given.count(note_id) else "given %d times" % given.count(note_id)))
    for note_id in sorted({str(x) for x in given if x not in notes}):
        faults.append("%s is not a note of the ticket" % note_id)
    not_run = []
    for row in rows:
        note_id, mark, says = row.get("note_id"), row.get("mark"), _plain(row.get("says"))
        if note_id not in notes:
            continue
        if mark not in NOTE_MARKS:
            faults.append('note %s has the mark "%s", which is not one of: %s' % (note_id, mark, ", ".join(NOTE_MARKS)))
        elif mark == SILENT:
            if says not in ("", "none"):
                faults.append("note %s says nothing on a test and still quotes words" % note_id)
        elif len(says) < 3 or len(says) > QUOTE_LIMIT:
            faults.append("note %s quotes fewer than 3 or more than %d characters" % (note_id, QUOTE_LIMIT))
        elif says not in notes[note_id]:
            faults.append("note %s quotes words that the note does not hold word for word" % note_id)
        elif "test" not in says.lower():
            faults.append("note %s is said to say a test has not been run, and the words quoted say nothing of a test" % note_id)
        else:
            not_run.append({"note_id": note_id, "says": says})
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"ticket_id": ticket["id"], "no_test_notes": not_run}


# ---------------------------------------------------------------- the rows, from the system's fields

def _alarm_times(alarm):
    cleared = alarm.get("alarmClearedTime")
    return "raised %s, %s" % (when(alarm["alarmRaisedTime"]), "cleared %s" % when(cleared) if cleared else "not cleared")


def _marking(alarm):
    return (alarm.get("marked_by_the_operator") or {}).get("marking")


def _added(alarm):
    return alarm.get("added_by_the_operator") or {}


def _in_planned_work(alarm):
    return bool(_added(alarm).get("in_planned_work"))


def _related_row(alarm):
    added = _added(alarm)
    parts = ["%s (%s)" % (alarm["alarmedObject"]["id"], added.get("alarmed_object_name", "")),
             "severity %s" % alarm.get("perceivedSeverity", ""), _alarm_times(alarm)]
    services = [s.get("id") for s in alarm.get("affectedService") or [] if s.get("id")]
    if services:
        parts.append("names %s" % ", ".join(services))
    if (alarm.get("repeat_count") or 1) > 1:
        parts.append("%s First %s, last %s" % (_sentence(added.get("repeat_sentence", "")), when(alarm.get("first_raised")), when(alarm.get("last_raised"))))
    if added.get("in_the_alarm_reference"):
        reference = ["layer %s" % added["layer"]] if added.get("layer") else []
        reference += ["runbook %s" % added["runbook_id"]] if added.get("runbook_id") else []
        parts.append("the alarm reference gives %s" % (" and ".join(reference) or "the problem with no layer and no runbook"))
    else:
        parts.append("not in the alarm reference")
    return {"what": "%s, %s" % (_capital(alarm.get("specificProblem", "")), PLACES[_marking(alarm)]),
            "record_shows": _joined(parts), "source": alarm["id"], "mark": "related"}


def _site_row(alarm):
    return {"what": "At the same site, another kind",
            "record_shows": "%s on %s; %s; %s" % (_capital(alarm.get("specificProblem", "")), alarm["alarmedObject"]["id"], _alarm_times(alarm),
                                               _sentence((alarm.get("marked_by_the_operator") or {}).get("sentence", ""))),
            "source": alarm["id"], "mark": "at the same site"}


def _planned_row(alarm):
    added = _added(alarm)
    return {"what": "Raised during planned work",
            "record_shows": "%s on %s; %s; %s" % (_capital(alarm.get("specificProblem", "")), alarm["alarmedObject"]["id"], _alarm_times(alarm),
                                               _sentence(added.get("planned_work_sentence", ""))),
            "source": ", ".join(x for x in (alarm["id"], added.get("planned_work_change_id")) if x),
            "mark": "at the same site" if _marking(alarm) == "at_same_site" else "worth a look"}


def _second_paths(ticket):
    """For each service, the link of its second path, where the read of the equipment gives one."""
    paths = {}
    for resource in ticket.get("resources_named") or []:
        for service in ((resource.get("depends_on_it_worked_out") or {}).get("services_depending") or []):
            if service.get("second_path_through"):
                paths[service["service_id"]] = service["second_path_through"]
    return paths


def _who(service):
    if service.get("customer_id"):
        return "%s (%s)" % (service.get("customer_name", ""), service["customer_id"])
    lines = [("%s home lines" % count(service["home_lines"])) if service.get("home_lines") else "",
             ("%s mobile lines" % count(service["mobile_lines"])) if service.get("mobile_lines") else ""]
    return " and ".join(x for x in lines if x) or "no customer named"


def service_groups(ticket):
    """The four groups as the system gives them, each a list of service ids."""
    groups = ticket["services_depending_worked_out"].get("groups") or {}
    return {key: list(groups.get(name) or []) for name, key in GROUPS}


def dependency_rows(ticket):
    services = {s["service_id"]: s for s in ticket["services_depending_worked_out"].get("items") or []}
    groups, paths = service_groups(ticket), _second_paths(ticket)
    rows = []
    for sid in groups["affected"]:
        s = services[sid]
        proof = list(s.get("alarms_of_its_own") or []) + list(s.get("outages_of_its_own") or []) + list(s.get("open_tickets_of_its_own") or [])
        rows.append({"what": "Depends on the equipment: affected, with proof",
                     "record_shows": "%s %s, %s: %s" % (sid, s.get("name", ""), _who(s), _sentence(s.get("sentence", ""))),
                     "source": ", ".join([sid] + proof), "mark": "related"})
    checked = groups["checked_nothing_found"]
    if checked:
        named = ["%s %s%s" % (sid, services[sid].get("name", ""), ", with a second path through %s" % paths[sid] if sid in paths else "") for sid in checked]
        rows.append({"what": "Depends on the equipment: checked, nothing found",
                     "record_shows": "%s. The system's reason: %s" % ("; ".join(named), _sentence(services[checked[0]].get("sentence", ""))),
                     "source": ", ".join(checked), "mark": "checked, nothing found"})
    changed = groups["changed_for_another_reason"]
    if changed:
        named = ["%s %s, under planned work %s" % (sid, services[sid].get("name", ""), ", ".join(
            list(services[sid].get("planned_work_change_ids") or []) + list(services[sid].get("planned_outage_ids") or []))) for sid in changed]
        rows.append({"what": "Depends on the equipment: changed in the window for another reason", "record_shows": "; ".join(named),
                     "source": ", ".join(changed + [x for sid in changed for x in list(services[sid].get("planned_work_change_ids") or [])
                                                     + list(services[sid].get("planned_outage_ids") or [])]),
                     "mark": "worth a look"})
    unchecked = groups["not_checked"]
    if unchecked:
        named = ["%s %s, %s home lines" % (sid, services[sid].get("name", ""), count(services[sid].get("home_lines", 0))) for sid in unchecked]
        reason = _plain(services[unchecked[0]].get("sentence", "")).split(". No open ticket")[0]
        rows.append({"what": "Depends on the equipment: not checked",
                     "record_shows": "%s. The system's reason: %s" % ("; ".join(named), _sentence(reason)),
                     "source": ", ".join(unchecked), "mark": "not checked"})
    return rows


def findings(ticket, judged):
    """Every row of the table, in the order of the instructions' steps."""
    ticket = _loaded(ticket)
    alarms = sorted((a for a in ticket["alarms_in_window"] if _marking(a) != "elsewhere"), key=lambda a: a["alarmRaisedTime"])
    rows = [_related_row(a) for a in alarms if _marking(a) in RELATED_PLACES and not _in_planned_work(a)]
    rows += [_site_row(a) for a in alarms if _marking(a) == "at_same_site" and not _in_planned_work(a)]
    rows += [_planned_row(a) for a in alarms if _in_planned_work(a)]
    site = ticket["site_check_worked_out"]
    if site.get("records_agree") is False:
        rows.append({"what": "Site on the ticket and site of the alarms", "record_shows": _sentence(site.get("sentence", "")),
                     "source": ", ".join([ticket["id"], site.get("site_named_on_the_ticket") or ""] + list(site.get("sites_of_the_alarms_on_the_ticket_equipment") or [])
                                         + [a["id"] for a in alarms if _marking(a) in RELATED_PLACES]).replace(", ,", ","),
                     "mark": "disagree"})
    figures = ticket["alarm_figures_worked_out"]
    if not figures.get("first_alarm_on_the_ticket_equipment"):
        notes = ['%s says "%s"' % (n["note_id"], n["says"]) for n in judged["no_test_notes"]]
        rows.append({"what": "No alarm on the ticket's equipment",
                     "record_shows": _joined([figures.get("sentence", "")] + notes + [
                         "a test of the service would settle whether the service is degraded, and an engineer decides whether to run one"]),
                     "source": ", ".join([ticket["id"]] + [n["note_id"] for n in judged["no_test_notes"]]), "mark": "missing"})
    carried = ticket["changes_carried_out_in_the_seven_days_before"].get("items") or []
    rows += [{"what": "Change carried out in the seven days before", "record_shows": _sentence(c.get("sentence", "")),
              "source": c["id"], "mark": "worth a look"} for c in carried]
    past = ticket["similar_past_tickets"].get("items") or []
    rows += [{"what": "Similar past ticket",
              "record_shows": _joined(["%s on %s" % (p["id"], p.get("resource_id", "")),
                                       "matched on model %s with probable cause %s" % (p.get("resource_model_code", ""), p.get("probableCause", "")),
                                       "the cause that past ticket recorded: %s" % p.get("recorded_cause", ""),
                                       "the fix it recorded: %s" % p.get("recorded_fix", ""),
                                       "this is the cause the past ticket recorded and not the cause of this ticket"]),
              "source": p["id"], "mark": "worth a look"} for p in past]
    others = ticket["other_open_tickets"].get("items") or []
    if others:
        rows.append({"what": "Other open tickets", "record_shows": _joined(["%s %s, %s, names %s" % (
            o["id"], o.get("name", ""), STATUS_WORDS.get(o.get("status"), o.get("status", "")), ", ".join(o.get("names") or [])) for o in others]),
            "source": ", ".join(o["id"] for o in others), "mark": "worth a look"})
    approved = ticket["changes_approved_and_not_carried_out"].get("items") or []
    if approved:
        rows.append({"what": "Approved change, not carried out", "record_shows": " ".join(_sentence(c.get("sentence", "")) for c in approved),
                     "source": ", ".join(c["id"] for c in approved), "mark": "worth a look"})
    found_nothing = [ticket[k]["sentence"] for k in ("changes_carried_out_in_the_seven_days_before", "changes_approved_and_not_carried_out",
                                                    "other_open_tickets", "similar_past_tickets") if not ticket[k].get("items")]
    if found_nothing:
        rows.append({"what": "Looked for, nothing found", "record_shows": _joined(found_nothing),
                     "source": ticket["id"], "mark": "checked, nothing found"})
    rows += dependency_rows(ticket)
    for row in rows:
        row["record_shows"], row["source"] = _plain(row["record_shows"]), _plain(row["source"]) or "-"
    return rows


def _hours(n):
    return "less than 1 hour" if n < 1 else "1 hour" if n == 1 else "%d hours" % n


def proposal(ticket):
    """The next step for the engineer, the first of five that fits, each filled from the system's fields. It names a step
    and decides nothing: never a cause, never a fix."""
    ticket = _loaded(ticket)
    site = ticket["site_check_worked_out"]
    if site.get("records_agree") is False:
        return SETTLE_SITE % (site.get("site_named_on_the_ticket"), " and ".join(site.get("sites_of_the_alarms_on_the_ticket_equipment") or []))
    first = ticket["alarm_figures_worked_out"].get("first_alarm_on_the_ticket_equipment")
    if not first:
        return DECIDE_TEST
    carried = ticket["changes_carried_out_in_the_seven_days_before"].get("items") or []
    if carried:
        last = min(carried, key=lambda c: c.get("hours_before_first_alarm", 0))
        return CHECK_CHANGE % (last["id"], _hours(last.get("hours_before_first_alarm", 0)))
    past = ticket["similar_past_tickets"].get("items") or []
    if past:
        return READ_PAST % past[0]["id"]
    return FIRST_ALARM % (first["id"], when(first["alarmRaisedTime"]))


def summary_lines(ticket, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    ticket = _loaded(ticket)
    rows, figures = findings(ticket, judged), ticket["alarm_figures_worked_out"]
    reporter = next((p.get("name") for p in ticket.get("relatedParty") or [] if p.get("role") == "reporter"), "") or "not recorded"
    named = ", ".join(e["id"] for e in ticket["relatedEntity"] if e.get("id"))
    lines = ["Ticket %s, %s: %s, created %s, reported by %s, names %s." % (
        ticket["id"], ticket.get("name", ""), STATUS_WORDS.get(ticket["status"], ticket["status"]), when(ticket["creationDate"]), reporter, named)]
    shows = [_sentence(c.get("sentence", "")) for c in ticket["changes_carried_out_in_the_seven_days_before"].get("items") or []]
    first = figures.get("first_alarm_on_the_ticket_equipment")
    if first:
        shows.append("The first alarm on the ticket's equipment is %s, raised on %s." % (first["id"], when(first["alarmRaisedTime"])))
        on_equipment = sum(len(figures["by_marking"].get(k) or []) for k in ("on_this_resource", "at_an_end_of_this_link"))
        minutes = figures.get("minutes_from_first_to_last_on_the_equipment_and_its_ends")
        if on_equipment > 1 and isinstance(minutes, int):
            shows.append("From the first to the last alarm on the equipment and its ends: %d minutes." % minutes)
    else:
        shows.append(_sentence(figures.get("sentence", "")))
    shows += ["Similar past ticket %s recorded its cause as: %s That is the past ticket's cause." % (p["id"], _sentence(p.get("recorded_cause", "")))
              for p in ticket["similar_past_tickets"].get("items") or []]
    lines.append(" ".join(shows))
    groups, services = service_groups(ticket), {s["service_id"]: s for s in ticket["services_depending_worked_out"].get("items") or []}
    counts = []
    for resource in ticket.get("resources_named") or []:
        depends = resource.get("depends_on_it_worked_out") or {}
        people = depends.get("customers_depending") or {}
        counts.append("%s: %d services, %s business customers, %s home lines, %s mobile lines" % (
            resource["id"], len(depends.get("services_depending") or []), count(people.get("business_customer_count", 0)),
            count(people.get("home_lines", 0)), count(people.get("mobile_lines", 0))))
    if not counts:
        counts = ["%s%s, %s home lines, %s mobile lines" % (s["id"], " (%s, %s)" % (s["customer_name"], s["customer_id"]) if s.get("customer_id") else "",
                                                          count(s.get("home_lines", 0)), count(s.get("mobile_lines", 0)))
                  for s in ticket.get("services_named") or []]

    def proof(sid):
        s = services[sid]
        ids = list(s.get("alarms_of_its_own") or []) + list(s.get("outages_of_its_own") or []) + list(s.get("open_tickets_of_its_own") or [])
        extra = "; %s" % _lower_first(ONLY_PROOF) if ONLY_PROOF in s.get("sentence", "") else ""
        return "%s (%s%s)" % (sid, ", ".join(ids), extra)

    parts = ["%s: %s" % (name, ", ".join(proof(x) for x in groups[key]) if key == "affected" and groups[key] else ", ".join(groups[key]) or "none")
             for name, key in GROUPS]
    lines.append("Depends on the equipment: %s. %s." % ("; ".join(counts), _capital("; ".join(parts))))
    settle = [row["what"] for row in rows if row["mark"] in ("disagree", "missing")]
    lines.append("The engineer who owns the ticket decides the cause and the fix.%s" % (
        " To settle first: %s." % "; ".join(_lower_first(s) for s in settle) if settle else ""))
    return lines


def _lower_first(text):
    return text[:1].lower() + text[1:]


def save_body(ticket, judged):
    """The arguments of save_ticket_enrichment as one object: the ticket's id, which the tool puts in the path, then the
    body's fields at the top level, as the tool imported from the operator's OpenAPI file takes them: the summary, the
    findings, the four groups and the proposal."""
    ticket = _loaded(ticket)
    rows, groups = findings(ticket, judged), service_groups(ticket)
    return {"ticket_id": ticket["id"], "summary": "\n".join(summary_lines(ticket, judged)), "findings": rows, **groups,
            "proposal": proposal(ticket), "drafted_by": AUTHOR}


def render_reply(ticket, judged, saved):
    """The reply in the shape the instructions set. Every row is written here, from the system's fields and the checked answer."""
    ticket, saved = _loaded(ticket), _loaded(saved)
    body = save_body(ticket, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assurance system did not say that the draft for %s was saved. No reply was written." % judged["ticket_id"])
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "ticket_id")}
    if ticket.get("id") != judged["ticket_id"] or any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft for %s, version %s, does not hold the summary that was checked. No reply was written. "
                         "Read the drafts on the ticket before relying on any of them." % (judged["ticket_id"], draft["version"]))
    out = ["Summary"] + summary_lines(ticket, judged) + [
        "Saved: the draft summary was saved as version %s." % draft["version"],
        "", "Draft ticket summary. For the engineer who owns the ticket. Not issued.", "",
        "| # | Finding | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["what"]), _plain(r["record_shows"]) or "-", r["source"], r["mark"])
            for n, r in enumerate(body["findings"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py ticket.json answer.json      prints the body of the save
    # python step.py "a message that names TT-6001"   prints the ticket id
    if len(sys.argv) == 3:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
    else:
        print(find_ticket_id(" ".join(sys.argv[1:])))
