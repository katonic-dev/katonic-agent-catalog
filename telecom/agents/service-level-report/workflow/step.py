"""Service Level Report, the code steps of the workflow. Plain Python, standard library only.

The operator's business system already does most of this job. One read gives the contract with its terms SL-1 to SL-6,
and one read gives the month: the tickets of the service with their notes and the minutes to each first response, the
outages in order with their minutes and, for planned work, the days between the notice and the start, and the system's
first measure of SL-1 to SL-4. The system applies no exclusion. Given the outages to leave out, a second read measures
SL-1 and SL-2 again. So code writes every row of the report from those fields, and no model writes any of it.

Planned work is settled by the dates: the system says whether the notice came at least 10 days before the start, and code
leaves the outage out under SL-5 only when it did. What only a reader can give is what the notes of an unplanned outage
record as its cause: the operator's own fault, the customer's own equipment or power, a third party, two notes at odds,
or nothing. The model step answers that for each unplanned outage, by choosing from a closed list and naming the notes it
rests on by their ids. Code holds every answer to the notes of that outage and quotes each note whole from the record.

find_contract_id(message)                          the one contract id in the message
find_month(message)                                the one month in the message, as the system takes it
prepare(contract, month, asked_for)                checks the reads and builds the question the model answers
exclusions(contract, month, answer)                the outages to leave out, for the second measure
save_body(contract, month, answer, measured)       the body of save_service_level_report
render_reply(contract, month, answer, measured, saved)   the reply, in the shape the agent's instructions set

contract is what get_contract_service_levels returns, month what get_service_level_month returns, measured what
measure_service_levels_with_exclusions returns and saved what save_service_level_report returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
from datetime import datetime

CONTRACT_ID = r"\bCTR-\d{4}\b"
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
               "December")
LATEST = "the last complete month"
OWN, CUSTOMER, THIRD, TWO, NONE = ("a fault of the operator's own", "the customer's own equipment or power", "a third party",
                                   "two notes give different causes", "no cause recorded")
READINGS = (OWN, CUSTOMER, THIRD, TWO, NONE)
NOTES_NEEDED = {OWN: 1, CUSTOMER: 1, THIRD: 1, TWO: 2, NONE: 0}
MARK_OF_READING = {OWN: "counts", NONE: "counts", CUSTOMER: "excluded", THIRD: "terms silent", TWO: "disagree"}
TARGETS = ("SL-1", "SL-2", "SL-3", "SL-4")
CHECK_AND_SEND = "for the service manager to check and send"
MISSED = "for the service manager, a target was missed"
NOT_SETTLED = "for the service manager, with an outage the terms do not settle"
AUTHOR = "Service Level Report (workflow form)"
NOTHING = "Nothing was saved or sent."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
MONTH_KEYS = ("contract_id", "month", "month_written_out", "month_complete", "tickets", "outages", "measures", "sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(text):
    text = _plain(text)
    return text[:-1] if text.endswith(".") else text


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def when(iso):
    """2026-10-07T09:10 as 7 Oct 2026 at 09:10."""
    moment = datetime.fromisoformat(str(iso)[:16])
    return "%d %s %d at %s" % (moment.day, MONTHS[moment.month - 1], moment.year, moment.strftime("%H:%M"))


def find_contract_id(message):
    """The one contract id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CONTRACT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one contract by its id, for example CTR-4801. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def find_month(message):
    """The one month the message names, as the system takes it: 2026-10, or the words the last complete month."""
    text = message or ""
    if LATEST in text.lower():
        return LATEST
    found = set("%s-%s" % (y, m) for y, m in re.findall(r"\b(20\d\d)-(0[1-9]|1[0-2])\b", text))
    for name, year in re.findall(r"\b(" + "|".join(MONTH_NAMES) + r")\s+(20\d\d)\b", text):
        found.add("%s-%02d" % (year, MONTH_NAMES.index(name) + 1))
    if len(found) != 1:
        raise SystemExit("The message must name one month, for example October 2026, or the words the last complete month. It names "
                         "%s. %s" % (", ".join(sorted(found)) if found else "none", NOTHING))
    return found.pop()


def checked_reads(contract, month, asked_for=""):
    """The two reads as Python values, or a stop: the contract must be the one asked for, the month must be of that
    contract and complete, and every part the report is written from must be there."""
    contract, month = _loaded(contract), _loaded(month)
    if not isinstance(contract, dict) or not contract.get("id"):
        raise SystemExit("The contract was not read. %s" % NOTHING)
    if asked_for and contract["id"] != asked_for:
        raise SystemExit("The message names %s and the contract that was read is %s. %s" % (asked_for, contract["id"], NOTHING))
    if not isinstance(month, dict) or month.get("contract_id") != contract["id"]:
        raise SystemExit("The month that was read is not of %s. %s" % (contract["id"], NOTHING))
    if month.get("month_complete") is False:
        raise SystemExit("%s %s" % (_plain(month.get("sentence")), NOTHING))
    missing = [k for k in MONTH_KEYS if k not in month]
    if missing:
        raise SystemExit("The read of %s for %s lacks what the report is written from: %s. %s" % (
            contract["id"], month.get("month"), ", ".join(missing), NOTHING))
    terms = {t.get("id") for t in contract.get("service_levels") or []}
    measured = [m.get("term_id") for m in month["measures"]]
    if not set(TARGETS + ("SL-5", "SL-6")) <= terms or measured != list(TARGETS):
        raise SystemExit("The read of %s does not give the terms SL-1 to SL-6 and the measure of SL-1 to SL-4 in order. %s"
                         % (contract["id"], NOTHING))
    return contract, month


def _notes_of(month, outage):
    tickets = {t["id"]: t for t in month["tickets"]}
    out = []
    for tid in outage.get("ticket_ids") or []:
        for n in tickets.get(tid, {}).get("notes") or []:
            out.append({"note_id": n["id"], "ticket_id": tid, "author": n["author"], "time": str(n["date"])[11:16],
                        "date": n["date"], "text": n["text"]})
    return out


def unplanned(month):
    return [o for o in month["outages"] if not o["planned"]]


def prepare(contract, month, asked_for=""):
    """The question for the model: each unplanned outage with the notes of its tickets, and the two exclusions. Planned
    outages are not put to the model: the system's count of the notice's days settles them."""
    contract, month = checked_reads(contract, month, asked_for)
    terms = {t["id"]: t["text"] for t in contract["service_levels"]}
    return {"contract_id": contract["id"], "month": month["month_written_out"],
            "exclusions": {"SL-5": terms["SL-5"], "SL-6": terms["SL-6"]},
            "outages": [{"outage_id": o["outage_id"], "number_in_the_month": o["number_in_the_month"], "start": when(o["start"]),
                         "minutes": o["minutes_in_the_month"], "description": o["description"],
                         "notes": [{k: n[k] for k in ("note_id", "author", "time", "text")} for n in _notes_of(month, o)]}
                        for o in unplanned(month)]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "outages" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("outages"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list outages. %s" % NOTHING)
    return answer


def check_answer(contract, month, answer):
    """The model's answer, held to the question: one reading for each unplanned outage and no other, from the list, naming
    only notes of that outage's tickets, as many as the reading needs. Any fault stops the run before the measure."""
    contract, month = checked_reads(contract, month)
    answer = parse_answer(answer)
    faults = []
    if answer.get("contract_id") != contract["id"]:
        faults.append("it names contract %s and the contract read is %s" % (answer.get("contract_id"), contract["id"]))
    asked = {o["outage_id"]: o for o in unplanned(month)}
    given = {}
    for entry in answer["outages"]:
        if not isinstance(entry, dict):
            faults.append("an entry is not an object")
            continue
        oid = entry.get("outage_id")
        if oid not in asked:
            faults.append("it reads %s, which is not an unplanned outage of %s in %s" % (oid, contract["id"], month["month_written_out"]))
            continue
        if oid in given:
            faults.append("%s is read more than once" % oid)
            continue
        reading, ids = entry.get("reading"), entry.get("note_ids") or []
        if reading not in READINGS:
            faults.append('%s has the reading "%s", which is not one of: %s' % (oid, reading, "; ".join(READINGS)))
            continue
        notes = {n["note_id"]: n for n in _notes_of(month, asked[oid])}
        if not isinstance(ids, list) or any(x not in notes for x in ids):
            faults.append("%s names %s, which is not a note of its tickets" % (oid, _listed([x for x in ids if x not in notes])
                                                                              if isinstance(ids, list) else ids))
            continue
        if len(set(ids)) != NOTES_NEEDED[reading]:
            faults.append("%s is read as %s and names %d note(s); that reading names %d" % (oid, reading, len(set(ids)), NOTES_NEEDED[reading]))
            continue
        given[oid] = {"outage_id": oid, "reading": reading, "notes": [notes[x] for x in sorted(set(ids), key=ids.index)]}
    missing = [oid for oid in asked if oid not in given]
    if missing:
        faults.append("%s %s not read" % (_listed(missing), "is" if len(missing) == 1 else "are"))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"contract_id": contract["id"], "outages": [given[oid] for oid in asked]}


def outage_marks(contract, month, judged):
    """How each outage of the month is read, in order: planned work by the system's count of the notice's days, unplanned
    outages by the checked reading of their notes."""
    read = {o["outage_id"]: o for o in judged["outages"]}
    out = []
    for o in month["outages"]:
        if o["planned"]:
            notice = o.get("notice") or {}
            if notice.get("at_least_the_10_days_of_sl5"):
                out.append({"outage": o, "mark": "excluded", "term_id": "SL-5", "reading": None, "notes": []})
            else:
                out.append({"outage": o, "mark": "counts", "term_id": None, "reading": None, "notes": []})
        else:
            r = read[o["outage_id"]]
            mark = MARK_OF_READING[r["reading"]]
            out.append({"outage": o, "mark": mark, "term_id": "SL-6" if mark == "excluded" else None, "reading": r["reading"],
                        "notes": r["notes"]})
    return out


def exclusions(contract, month, answer):
    """The outages to leave out, each with its term, for the measure with exclusions. An empty list leaves the measure as it was."""
    contract, month = checked_reads(contract, month)
    judged = check_answer(contract, month, answer)
    return [{"outage_id": x["outage"]["outage_id"], "term_id": x["term_id"]} for x in outage_marks(contract, month, judged)
            if x["mark"] == "excluded"]


def _checked_measure(contract, month, measured, excluded):
    measured = _loaded(measured)
    if not isinstance(measured, dict) or measured.get("contract_id") != contract["id"] or measured.get("month") != month["month"]:
        raise SystemExit("The second measure that was read is not of %s for %s. %s" % (contract["id"], month["month_written_out"], NOTHING))
    sent = sorted((x["outage_id"], x["term_id"]) for x in measured.get("exclusions") or [])
    if sent != sorted((x["outage_id"], x["term_id"]) for x in excluded):
        raise SystemExit("The second measure left out %s, and the report leaves out %s. %s" % (
            _listed(["%s under %s" % x for x in sent]) or "nothing",
            _listed(["%s under %s" % (x["outage_id"], x["term_id"]) for x in excluded]) or "nothing", NOTHING))
    return measured["measure_with_exclusions"]


def _note_words(n):
    return '%s (%s, %s): "%s"' % (n["note_id"], n["author"], when(n["date"]), _bare(n["text"]))


def report_rows(contract, month, answer, measured):
    """Every row of the report: SL-1 to SL-4 in order, then each outage of the month in order."""
    contract, month = checked_reads(contract, month)
    judged = check_answer(contract, month, answer)
    marks = outage_marks(contract, month, judged)
    excluded = [{"outage_id": x["outage"]["outage_id"], "term_id": x["term_id"]} for x in marks if x["mark"] == "excluded"]
    again = _checked_measure(contract, month, measured, excluded)
    first = {m["term_id"]: m for m in month["measures"]}
    terms = {t["id"]: t for t in contract["service_levels"]}
    minutes = {o["outage_id"]: o["minutes_in_the_month"] for o in month["outages"]}
    rows = []
    sl1, sl1_again = first["SL-1"], again["SL-1"]
    measured_cell = "%s: %s, every outage counted" % (sl1["value_text"], sl1["working"].split(" = ")[0])
    if excluded:
        measured_cell += "; %s: %s, with %s" % (sl1_again["value_text"], sl1_again["working"].split(" = ")[0],
                                                _listed(["%s excluded under %s" % (x["outage_id"], x["term_id"]) for x in excluded]))
    evidence = "; ".join("%s, %d minutes%s" % (oid, minutes[oid], next((", excluded under %s" % x["term_id"] for x in excluded
                                                                        if x["outage_id"] == oid), ""))
                         for oid in [o["outage_id"] for o in month["outages"]]) or "no outage in the month"
    rows.append({"term_id": "SL-1", "item": "SL-1 %s" % terms["SL-1"]["title"], "target": "at least 99.900 percent in the calendar month",
                 "measured": measured_cell, "evidence": evidence, "mark": sl1_again["standing"]})
    sl2 = again["SL-2"]
    counted = sl2["outages_counted"]
    rows.append({"term_id": "SL-2", "item": "SL-2 %s" % terms["SL-2"]["title"], "target": "every outage that counts restored within 240 minutes",
                 "measured": ("longest outage that counts: %d minutes" % sl2["longest"]) if counted else "no outage counts",
                 "evidence": "; ".join("%s, %d minutes" % (oid, minutes[oid]) for oid in counted) or "-", "mark": sl2["standing"]})
    sl3 = first["SL-3"]
    tickets = {t["id"]: t for t in month["tickets"]}
    rows.append({"term_id": "SL-3", "item": "SL-3 %s" % terms["SL-3"]["title"],
                 "target": "a first response within 30 minutes to every ticket the customer raises",
                 "measured": "; ".join("%s, %s" % (t["ticket_id"], "cannot be told" if t["minutes"] is None else "%d minutes" % t["minutes"])
                                       for t in sl3["tickets"]) or "no ticket raised by the customer",
                 "evidence": "; ".join("%s raised %s, first response at %s by %s" % (
                     t["ticket_id"], when(tickets[t["ticket_id"]]["creationDate"]),
                     str((tickets[t["ticket_id"]].get("first_response") or {}).get("time", ""))[11:16] or "no time recorded",
                     (tickets[t["ticket_id"]].get("first_response") or {}).get("by", "nobody recorded")) for t in sl3["tickets"]) or "-",
                 "mark": sl3["standing"]})
    sl4 = first["SL-4"]
    rows.append({"term_id": "SL-4", "item": "SL-4 %s" % terms["SL-4"]["title"], "target": "the report reaches the customer %s" % sl4["target"],
                 "measured": _bare(sl4["sentence"]), "evidence": "-", "mark": sl4["standing"]})
    for x in marks:
        o = x["outage"]
        span = "%s to %s" % (when(o["start"]), str(o["end"])[11:16])
        item = "Outage %s, %s, %s" % (o["number_in_the_month"], o["outage_id"], span)
        kind = "planned work" if o["planned"] else "unplanned"
        if o["planned"]:
            term = "SL-5"
            ev = _bare((o.get("notice") or {}).get("sentence") or "no notice to the customer is recorded")
        elif x["mark"] == "terms silent":
            term = "SL-5 and SL-6: neither covers a third party"
            ev = "; ".join(_note_words(n) for n in x["notes"]) + "; the service manager decides how it is treated"
        elif x["mark"] == "disagree":
            term = "SL-6"
            ev = "; ".join(_note_words(n) for n in x["notes"]) + "; neither is chosen and the outage is not excluded"
        else:
            term = "SL-6"
            ev = "; ".join(_note_words(n) for n in x["notes"]) or "the notes record no cause"
        rows.append({"outage_id": o["outage_id"], "item": item, "target": term, "measured": "%d minutes, %s" % (o["minutes_in_the_month"], kind),
                     "evidence": ev, "mark": x["mark"], "term_id": x["term_id"]})
    return [{k: (_plain(v) if isinstance(v, str) else v) for k, v in r.items()} for r in rows]


def proposal(rows):
    if any(r["mark"] in ("terms silent", "disagree") for r in rows if "outage_id" in r):
        return NOT_SETTLED
    if any(r["mark"] == "missed" for r in rows if "term_id" in r and "outage_id" not in r):
        return MISSED
    return CHECK_AND_SEND


def summary_lines(contract, month, answer, measured):
    """The summary, before the line that says what was saved. At most five lines."""
    contract, month = checked_reads(contract, month)
    rows = report_rows(contract, month, answer, measured)
    targets = [r for r in rows if "outage_id" not in r]
    outages = [r for r in rows if "outage_id" in r]
    first = {m["term_id"]: m for m in month["measures"]}
    lines = ["%s, %s (%s), service %s, %s: %d outage%s and %d ticket%s; %s service level bought; service manager %s." % (
        contract["id"], contract["customer_name"], contract["customer_id"], contract["service_id"], month["month_written_out"],
        len(month["outages"]), "" if len(month["outages"]) == 1 else "s", len(month["tickets"]), "" if len(month["tickets"]) == 1 else "s",
        contract.get("service_level", "the"), contract.get("service_manager", "not named"))]
    line = "First measure, every outage counted: SL-1 %s (%s), SL-2 %s, SL-3 %s, SL-4 %s." % (
        first["SL-1"]["value_text"], first["SL-1"]["standing"], first["SL-2"]["standing"], first["SL-3"]["standing"], first["SL-4"]["standing"])
    excluded = [r for r in outages if r["mark"] == "excluded"]
    if excluded:
        line += " Measured again with %s: SL-1 %s (%s), SL-2 %s." % (
            _listed(["%s excluded under %s" % (r["outage_id"], r["term_id"]) for r in excluded]),
            targets[0]["measured"].split("; ")[-1].split(":")[0], targets[0]["mark"], targets[1]["mark"])
    lines.append(line)
    missed = [r["term_id"] for r in targets if r["mark"] == "missed"]
    lines.append(("Missed: %s. " % _listed(missed) if missed else "No target is missed. ")
                 + "Marks: " + "; ".join("%s %s" % (r["term_id"], r["mark"]) for r in targets) + ".")
    unsettled = [r for r in outages if r["mark"] in ("terms silent", "disagree")]
    if unsettled:
        lines.append("Not settled by the terms: %s; the service manager decides how %s treated." % (
            "; ".join("%s, %s" % (r["outage_id"], r["mark"]) for r in unsettled), "it is" if len(unsettled) == 1 else "they are"))
    lines.append("The service manager checks and sends the report and decides any service credit; no credit is worked out and nothing is sent.")
    return lines


def save_body(contract, month, answer, measured):
    """The body of save_service_level_report: the targets, the outages, the proposal, the summary and the author."""
    contract, month = checked_reads(contract, month)
    rows = report_rows(contract, month, answer, measured)
    body = {"targets": [{"term_id": r["term_id"], "measured": r["measured"], "evidence": r["evidence"], "mark": r["mark"]}
                        for r in rows if "outage_id" not in r],
            "outages": [{"outage_id": r["outage_id"], "mark": r["mark"], "term_id": r["term_id"], "evidence": r["evidence"]}
                        for r in rows if "outage_id" in r],
            "proposal": proposal(rows), "summary": "\n".join(summary_lines(contract, month, answer, measured)), "drafted_by": AUTHOR}
    if any("_" in str(r[k]) for r in rows for k in ("item", "target", "measured", "evidence")) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the report never shows. %s"
                         % (contract["id"], NOTHING))
    return body


def render_reply(contract, month, answer, measured, saved):
    """The reply in the shape the instructions set. Every row is written here, from the system's fields and the checked answer."""
    contract, month = checked_reads(contract, month)
    saved = _loaded(saved)
    body = save_body(contract, month, answer, measured)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The business system did not say that the report of %s was saved. No reply was written." % contract["id"])
    if (draft.get("contract_id") != contract["id"] or draft.get("month") != month["month"] or draft.get("targets") != body["targets"]
            or draft.get("outages") != body["outages"] or draft.get("proposal") != body["proposal"]
            or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved report of %s for %s, version %s, does not hold the report that was checked. No reply was written. "
                         "Read the drafts saved on the contract before relying on any of them." % (
                             contract["id"], month["month_written_out"], draft["version"]))
    rows = report_rows(contract, month, answer, measured)
    out = ["Summary"] + summary_lines(contract, month, answer, measured) + [
        "Saved: the report was saved as version %s. Nothing was sent." % draft["version"],
        "", "Draft service level report. For the service manager. Not issued.", "",
        "| # | Item | Target or term | Measured | Evidence | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["item"], r["target"], r["measured"], r["evidence"] or "-", r["mark"])
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
