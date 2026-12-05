"""Complaint Handling, the code steps of the workflow. Plain Python, standard library only.

The operator's care system already does most of this job. One read of the complaint gives the complaint as held, the
customer, the account and the line, every contact on the account in the 180 days up to the operator date, the bills it
concerns by id, the outside body where it has one, and every date of the complaints code counted by the system, each
with a status and a sentence. The read of the code gives the nine clauses, the five categories and the code's sentence
on a matter that no clause speaks of. So code writes every row, the response, the log entry and the summary from those
fields, and no model writes any of it.

What only a reader can give is what the customer's words say: whether the record is a complaint or a question or a
report of a fault, its category, which contacts are about its matter, where the customer's account and a contact's
note say different things, whether the customer says a medical or safety device depends on the service, and what the
customer asks for that no clause speaks of. The model step answers each by choosing a mark from a closed list and
quoting the words, letter for letter. Code holds every quote to the text it is said to come from.

The customer's marker, which says whether the customer record says the customer is recorded as vulnerable, comes with
the customer in the same read. It is the operator's own record and carries no reason. Code places it: the first row of
the table, the line of the summary after the complaint itself, and the words of the proposal. It is never sent to the
model, so no answer of the model can add it or take it away. It changes no date, no category and no finding.

find_complaint_id(message)                   the one complaint id in the message
prepare(complaint, asked_for)                checks the read and builds the question the model answers
check_answer(complaint, code, answer)        holds the model's answer to what was read, or stops
save_body(complaint, code, judged)           the arguments of save_complaint_response
render_reply(complaint, code, judged, saved) the reply, in the shape the agent's instructions set

complaint is what get_complaint returns, code what get_complaints_code returns and saved what save_complaint_response
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

COMPLAINT_ID = r"\bCMP-\d{4}\b"
A_COMPLAINT, A_QUESTION, A_FAULT = "a complaint", "a question", "a report of a fault"
KINDS = (A_COMPLAINT, A_QUESTION, A_FAULT)
ABOUT, OTHER = "about the matter", "about another matter"
CONTACT_MARKS = (ABOUT, OTHER)
DEVICE, NO_DEVICE = "names a device that depends on the service", "names no such device"
DEVICE_MARKS = (DEVICE, NO_DEVICE)
QUOTE_LIMIT = 300
AUTHOR = "Complaint Handling (workflow form)"
NOTHING = "Nothing was drafted or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DATE_IN_TEXT = r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4})\b"
TEXT_KEYS = ("text", "result", "output", "content", "response")
DATE_MARKS = {"acknowledged in time": "in time", "given in time": "in time", "acknowledged late": "late", "given late": "late",
              "not yet due": "not yet due", "due today": "due today", "late": "late"}
CHECK = "for the complaints officer to check and send"
SENIOR = "for the senior complaints officer"
SILENT = "for the complaints officer, with a point the code does not cover"
CARE = "not a complaint, for the care team"
VULNERABLE = "recorded as vulnerable"
VULNERABLE_POINT = "Customer record: recorded as vulnerable"
WITH_PROCEDURE = ", with the operator's procedure for vulnerable customers"
VULNERABLE_SENTENCE = "The complaint is handled with the operator's procedure for vulnerable customers."
MARKER_KEYS = ("recorded_as_vulnerable", "sentence")
DECISION = "Decision on this point: for the complaints officer to complete."
WHAT_WE_DO = "What we will do: for the complaints officer to complete."
CLAUSES = tuple("CC-%d" % n for n in range(1, 10))
CALLS = {"phone": "call", "chat": "chat"}
READ_KEYS = ("id", "status", "customer_id", "line_id", "made_by", "channel", "received", "about", "text", "bill_ids",
             "external_body", "further_letters", "added_by_the_operator")
ADDED_KEYS = ("customer", "account", "contact_history", "deadlines")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _capital(text):
    return text[:1].upper() + text[1:]


def _lower_first(text):
    return text[:1].lower() + text[1:]


def _n(count, one, many=None):
    """A count with its word, in the singular for one, as the system's own sentences write it."""
    return "{:,} {}".format(count, one if count == 1 else (many or one + "s"))


def when(iso):
    """2026-11-26 as 26 Nov 2026."""
    if not iso:
        return ""
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_complaint_id(message):
    """The one complaint id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(COMPLAINT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one complaint by its id, for example CMP-1501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(complaint, asked_for=""):
    """The read of the complaint as a Python value, or a stop: it must be the complaint asked for, be with no outside
    body, and hold every part the draft is written from."""
    complaint = _loaded(complaint)
    if not isinstance(complaint, dict) or not complaint.get("id"):
        raise SystemExit("The complaint was not read. %s" % NOTHING)
    if asked_for and complaint["id"] != asked_for:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s" % (asked_for, complaint["id"], NOTHING))
    outside = complaint.get("external_body")
    if outside:
        raise SystemExit("%s is with the %s since %s, and under the complaints code the regulatory affairs team handles it "
                         "from that day. %s" % (complaint["id"], outside.get("body", ""), when(outside.get("date")), NOTHING))
    missing = [key for key in READ_KEYS if key not in complaint]
    added = complaint.get("added_by_the_operator") or {}
    missing += [key for key in ADDED_KEYS if not added.get(key)]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the draft cannot be written from it. %s"
                         % (complaint["id"], ", ".join(missing), NOTHING))
    marker = (added["customer"] or {}).get("vulnerable")
    if not isinstance(marker, dict) or any(k not in marker for k in MARKER_KEYS) \
            or marker["recorded_as_vulnerable"] not in (True, False) or not _plain(marker["sentence"]):
        raise SystemExit("The customer record of %s does not say whether the customer is recorded as vulnerable. %s"
                         % (complaint["id"], NOTHING))
    ids = [contact.get("id") for contact in added["contact_history"].get("items") or []]
    if len(ids) != len(set(ids)) or not all(ids):
        raise SystemExit("The contacts of %s cannot be told apart by their ids. %s" % (complaint["id"], NOTHING))
    dates = added["deadlines"]
    for part in ("acknowledgement", "final_response", "ombudsman"):
        if not (dates.get(part) or {}).get("sentence"):
            raise SystemExit("The read of %s gives no %s with its sentence. %s" % (complaint["id"], part.replace("_", " "), NOTHING))
    for part in ("acknowledgement", "final_response"):
        if dates[part].get("status") not in DATE_MARKS:
            raise SystemExit("The read of %s gives the %s a status that is not one of: %s. %s"
                             % (complaint["id"], part.replace("_", " "), ", ".join(DATE_MARKS), NOTHING))
    return complaint


def _contacts(complaint):
    return complaint["added_by_the_operator"]["contact_history"].get("items") or []


def prepare(complaint, asked_for=""):
    """Check the read, then build what the model is given: the customer's own text, the matter in the words of the log,
    and every contact of the history with its note. It is given nothing else: no date the system counted and no id but
    the complaint's and the contacts'."""
    complaint = checked_read(complaint, asked_for)
    return {"complaint_id": complaint["id"], "matter_in_the_log": complaint.get("about", ""), "text": complaint.get("text", ""),
            "contacts": [{"contact_id": c["id"], "date": when(c.get("date")), "channel": c.get("channel", ""),
                          "author_role": c.get("author_role", ""), "about": c.get("about", ""), "note": c.get("note", "")}
                         for c in _contacts(complaint)]}


def checked_code(code):
    """The read of the complaints code as a Python value, or a stop: it must hold the nine clauses once each, the
    categories, the code's sentence, the name of the ombudsman and the name of the operator."""
    code = _loaded(code)
    if not isinstance(code, dict) or not isinstance(code.get("items"), list):
        raise SystemExit("The complaints code was not read. %s" % NOTHING)
    ids = [clause.get("id") for clause in code["items"] if isinstance(clause, dict)]
    faults = ["%s %s" % (cid, "is missing" if not ids.count(cid) else "is given %d times" % ids.count(cid))
              for cid in CLAUSES if ids.count(cid) != 1]
    if not code.get("categories"):
        faults.append("no category is given")
    if not code.get("sentence"):
        faults.append("the sentence on a matter no clause speaks of is missing")
    if faults:
        raise SystemExit("The read of the complaints code cannot be written from: %s. %s" % ("; ".join(faults), NOTHING))
    if not ombudsman_name(code) or not operator_name(code):
        raise SystemExit("The read of the complaints code does not name the ombudsman in CC-6 or the operator it is "
                         "written for. %s" % NOTHING)
    return code


def clause(code, cid):
    return next(c for c in code["items"] if isinstance(c, dict) and c.get("id") == cid)


def ombudsman_name(code):
    """The name of the ombudsman, as the text of CC-6 gives it."""
    found = re.search(r"go to the (.+?) once", clause(code, "CC-6").get("text", ""))
    return found.group(1) if found else ""


def operator_name(code):
    """The operator's name, as the code says whom it is written for."""
    found = re.search(r"made to (.+?) by ", code.get("written_for") or "")
    return found.group(1) if found else ""


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "contacts" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("contacts"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list contacts. %s" % NOTHING)
    return answer


def _quote_fault(where, says, held, holder="the customer's text"):
    """None when the words are a quote of the text held, letter for letter, else the fault in a few words."""
    if len(says) < 3 or len(says) > QUOTE_LIMIT:
        return "%s quotes fewer than 3 or more than %d characters" % (where, QUOTE_LIMIT)
    if says not in held:
        return "%s quotes words that %s does not hold word for word" % (where, holder)
    return None


def _part(answer, key, kind):
    value = answer.get(key)
    return value if isinstance(value, kind) else None


def check_answer(complaint, code, answer):
    """Hold the model's answer to what was read: every mark is one of its list, every contact is judged once, a category
    is one of the code's, and every quote is in the text it is said to come from, letter for letter. Any fault stops the
    run."""
    complaint, code = checked_read(complaint), checked_code(code)
    answer = parse_answer(answer)
    text = _plain(complaint.get("text"))
    notes = {c["id"]: _plain(c.get("note")) for c in _contacts(complaint)}
    by_date = {}
    for c in _contacts(complaint):
        by_date.setdefault(c.get("date"), []).append(c["id"])
    categories = list(code["categories"])
    faults = []
    if answer.get("complaint_id") != complaint["id"]:
        faults.append("it names complaint %s and the complaint read is %s" % (answer.get("complaint_id"), complaint["id"]))

    record = _part(answer, "record", dict) or {}
    kind, kind_says = record.get("kind"), _plain(record.get("says"))
    if kind not in KINDS:
        faults.append('the record has the mark "%s", which is not one of: %s' % (kind, ", ".join(KINDS)))
    else:
        fault = _quote_fault("the record", kind_says, text)
        if fault:
            faults.append(fault)
        elif kind == A_QUESTION and "?" not in kind_says:
            faults.append("the record is said to be a question, and the words quoted ask nothing")

    category = _part(answer, "category", dict) or {}
    main, second = _plain(category.get("main")), _plain(category.get("second"))
    main_says, second_says = _plain(category.get("main_says")), _plain(category.get("second_says"))
    rows = [row for row in answer["contacts"] if isinstance(row, dict)]
    if len(rows) != len(answer["contacts"]):
        faults.append("an entry of contacts is not an object")
    given = [row.get("contact_id") for row in rows]
    for cid in notes:
        if given.count(cid) != 1:
            faults.append("contact %s is %s" % (cid, "missing" if not given.count(cid) else "given %d times" % given.count(cid)))
    for cid in sorted({str(x) for x in given if x not in notes}):
        faults.append("%s is not a contact of the complaint's account" % cid)
    for row in rows:
        if row.get("contact_id") in notes and row.get("mark") not in CONTACT_MARKS:
            faults.append('contact %s has the mark "%s", which is not one of: %s' % (row.get("contact_id"), row.get("mark"), ", ".join(CONTACT_MARKS)))
    on_the_matter = [row["contact_id"] for row in rows if row.get("contact_id") in notes and row.get("mark") == ABOUT]

    lists = {}
    for key in ("disagreements", "contacts_not_held", "outside_the_code"):
        value = answer.get(key, [])
        if not isinstance(value, list) or not all(isinstance(x, dict) for x in value):
            faults.append("%s is not a list of objects" % key.replace("_", " "))
            value = []
        lists[key] = value
    device = _part(answer, "device", dict) or {}
    device_mark, device_says = device.get("mark"), _plain(device.get("says"))
    if device_mark not in DEVICE_MARKS:
        faults.append('the device has the mark "%s", which is not one of: %s' % (device_mark, ", ".join(DEVICE_MARKS)))

    if kind in (A_QUESTION, A_FAULT):
        given_anyway = [name for name, value in (("a category", main or second), ("a disagreement", lists["disagreements"]),
                                                 ("a contact not held", lists["contacts_not_held"]),
                                                 ("a request the code does not cover", lists["outside_the_code"]),
                                                 ("a device", device_mark == DEVICE)) if value]
        if given_anyway:
            faults.append("it says the record is not a complaint and still gives %s" % ", ".join(given_anyway))
    elif kind == A_COMPLAINT:
        if main not in categories:
            faults.append('the main category "%s" is not one of the code\'s: %s' % (main, ", ".join(categories)))
        else:
            fault = _quote_fault("the main category", main_says, text)
            if fault:
                faults.append(fault)
        if second:
            if second not in categories or second == main:
                faults.append('the second category "%s" is not one of the code\'s other than the main one' % second)
            else:
                fault = _quote_fault("the second category", second_says, text)
                if fault:
                    faults.append(fault)
        elif second_says:
            faults.append("no second category is given and still words are quoted for one")

    disagreements, seen = [], []
    for row in lists["disagreements"]:
        cid, customer_says, note_says = row.get("contact_id"), _plain(row.get("customer_says")), _plain(row.get("note_says"))
        if cid not in on_the_matter:
            faults.append("a disagreement names %s, which is not a contact marked about the matter" % cid)
            continue
        if cid in seen:
            faults.append("contact %s has two disagreements" % cid)
            continue
        seen.append(cid)
        bad = [f for f in (_quote_fault("a disagreement on %s" % cid, customer_says, text),
                           _quote_fault("the note of contact %s" % cid, note_says, notes[cid], "the note")) if f]
        faults += bad
        if not bad:
            disagreements.append({"contact_id": cid, "customer_says": customer_says, "note_says": note_says})

    not_held = []
    for row in lists["contacts_not_held"]:
        says = _plain(row.get("says"))
        fault = _quote_fault("a contact not held", says, text)
        found = re.search(DATE_IN_TEXT, says)
        if fault:
            faults.append(fault)
        elif not found:
            faults.append('a contact not held is quoted as "%s", which names no date' % says)
        else:
            day = date(int(found.group(3)), MONTHS.index(found.group(2)) + 1, int(found.group(1))).isoformat()
            if by_date.get(day):
                faults.append("a contact of %s is said not to be held, and the history holds %s" % (when(day), ", ".join(by_date[day])))
            else:
                not_held.append({"says": says, "date": day})

    outside = []
    for row in lists["outside_the_code"]:
        says = _plain(row.get("says"))
        fault = _quote_fault("a request the code does not cover", says, text)
        if fault:
            faults.append(fault)
        else:
            outside.append(says)

    if device_mark == DEVICE:
        fault = _quote_fault("the device", device_says, text)
        if fault:
            faults.append(fault)
    elif device_mark == NO_DEVICE and device_says not in ("", "none"):
        faults.append("the text is said to name no device and still words are quoted for one")
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    if kind != A_COMPLAINT:
        return {"complaint_id": complaint["id"], "kind": kind, "says": kind_says, "main": "", "main_says": "", "second": "",
                "second_says": "", "on_the_matter": [], "disagreements": [], "not_held": [], "device_says": "", "outside": []}
    return {"complaint_id": complaint["id"], "kind": kind, "says": kind_says, "main": main, "main_says": main_says,
            "second": second, "second_says": second_says, "on_the_matter": on_the_matter, "disagreements": disagreements,
            "not_held": not_held, "device_says": device_says if device_mark == DEVICE else "", "outside": outside}


# ---------------------------------------------------------------- the rows, from the system's fields and the checked quotes

def _vulnerable(complaint):
    """True when the system's marker says the customer of the complaint is recorded as vulnerable."""
    return complaint["added_by_the_operator"]["customer"]["vulnerable"]["recorded_as_vulnerable"] is True


def _marker_words(complaint):
    return "%s %s" % (_sentence(complaint["added_by_the_operator"]["customer"]["vulnerable"]["sentence"]), VULNERABLE_SENTENCE)


def _row(point, shows, source, mark):
    return {"point": point, "what_the_records_show": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def _who_made_it(complaint):
    """A complaint made by a person the account does not record as authorised: the code is silent on it."""
    made_by = _plain(complaint.get("made_by"))
    if not made_by or made_by == "the account holder":
        return ""
    people = (complaint["added_by_the_operator"].get("account") or {}).get("authorised_people") or []
    names = [_plain(p.get("name") if isinstance(p, dict) else p) for p in people]
    return "" if made_by in names else made_by


def findings(complaint, code, judged):
    """Every row of the table, in the order of the instructions' steps. For a customer the customer record says is
    recorded as vulnerable, the row of the marker comes first."""
    complaint, code = _loaded(complaint), _loaded(code)
    first = ([_row(VULNERABLE_POINT, _marker_words(complaint), complaint["added_by_the_operator"]["customer"].get("id", ""), VULNERABLE)]
             if _vulnerable(complaint) else [])
    return first + _findings(complaint, code, judged)


def _findings(complaint, code, judged):
    cid, dates = complaint["id"], complaint["added_by_the_operator"]["deadlines"]
    if judged["kind"] != A_COMPLAINT:
        return [_row("Whether it is a complaint", '%s is %s: "%s" No dissatisfaction is expressed. %s' % (
            cid, judged["kind"], judged["says"], _sentence(clause(code, "CC-1").get("text", ""))), "%s; CC-1" % cid, "not a complaint")]
    rows = []
    shows = 'Main category: %s, from the words "%s"' % (judged["main"], judged["main_says"])
    if judged["second"]:
        shows += '; second category: %s, from the words "%s"' % (judged["second"], judged["second_says"])
    rows.append(_row("Category", shows, "%s; CC-2" % cid, "recorded"))
    contacts = {c["id"]: c for c in _contacts(complaint)}
    for c in sorted((contacts[x] for x in judged["on_the_matter"]), key=lambda c: (c.get("date") or "", c["id"])):
        rows.append(_row("Timeline, %s" % when(c.get("date")), '%s, %s: "%s"' % (_capital(c.get("channel", "")), c.get("author_role", ""),
                                                                             _plain(c.get("note"))), c["id"], "recorded"))
    bills = list(complaint.get("bill_ids") or [])
    shows = 'Complaint received by %s from %s: "%s"' % (complaint.get("channel", ""), complaint.get("made_by", ""), _plain(complaint.get("text")))
    if bills:
        shows += " It concerns the bill %s." % ", ".join(bills)
    rows.append(_row("Timeline, %s" % when(complaint["received"]), shows, "; ".join([cid] + bills), "recorded"))
    for letter in complaint.get("further_letters") or []:
        rows.append(_row("Timeline, %s" % when(letter.get("date")), 'Further letter by %s: "%s"' % (letter.get("channel", ""), _plain(letter.get("text"))),
                         cid, "recorded"))
    for point, part in (("Acknowledgement", "acknowledgement"), ("Final response", "final_response")):
        rows.append(_row(point, dates[part]["sentence"], "%s; %s" % (cid, dates[part].get("clause", "")), DATE_MARKS[dates[part]["status"]]))
    rows.append(_row("Ombudsman", dates["ombudsman"]["sentence"], "%s; %s" % (cid, dates["ombudsman"].get("clause", "")), "recorded"))
    if judged["device_says"]:
        rows.append(_row("Clause CC-8", '%s says "%s" %s' % (cid, judged["device_says"], _sentence(clause(code, "CC-8").get("text", ""))),
                         "%s; CC-8" % cid, "applies"))
    for says in judged["outside"]:
        rows.append(_row("Where the code is silent", 'The customer asks: "%s" No clause of the complaints code covers it, so the '
                         "complaints officer decides. %s" % (says, _sentence(code["sentence"])), cid, "code silent"))
    made_by = _who_made_it(complaint)
    if made_by:
        rows.append(_row("Where the code is silent", "%s was made by %s, whom the account does not record as authorised. No clause "
                         "of the complaints code covers it, so the complaints officer decides. %s" % (cid, made_by, _sentence(code["sentence"])),
                         cid, "code silent"))
    for d in judged["disagreements"]:
        c = contacts[d["contact_id"]]
        shows = '%s: "%s" %s: "%s" The two records say different things, and neither is chosen.' % (cid, d["customer_says"], c["id"], d["note_says"])
        if c.get("channel") in CALLS:
            shows += " The transcript of that %s would settle it, and the care system does not hold it." % CALLS[c["channel"]]
        rows.append(_row("The customer's account and the contact of %s" % when(c.get("date")), shows, "%s; %s" % (cid, c["id"]), "disagree"))
    for n in judged["not_held"]:
        rows.append(_row("A contact the customer speaks of", '%s says "%s" The contact history holds no contact of %s.' % (
            cid, n["says"], when(n["date"])), cid, "missing"))
    return rows


def proposal(rows):
    """The first of the four that holds, followed by the words on the operator's procedure for vulnerable customers where
    the table holds the row of the marker."""
    marks = [row["mark"] for row in rows]
    then = WITH_PROCEDURE if VULNERABLE in marks else ""
    if "not a complaint" in marks:
        return CARE + then
    if "applies" in marks:
        return SENIOR + then
    if "code silent" in marks:
        return SILENT + then
    return CHECK + then


def _findings_line(rows):
    named = ["%s: %s (%s)" % (row["mark"], _lower_first(row["point"]), row["source"]) for row in rows
             if row["mark"] in ("applies", "disagree", "missing", "code silent")]
    return "; ".join(named) if named else "none"


def _date_flags(dates):
    """The words of the first line of the summary on a date that is due today or late, with the system's figures."""
    ack, final, out = dates["acknowledgement"], dates["final_response"], []
    if ack["status"] == "due today":
        out.append("The acknowledgement is due today, %s: %s elapsed and 0 are left." % (
            when(ack["last_day"]), _n(ack.get("working_days_elapsed") or 0, "working day") + (" has" if ack.get("working_days_elapsed") == 1 else " have")))
    elif ack["status"] in ("late", "acknowledged late"):
        out.append("The acknowledgement is late by %s: the last day was %s." % (_n(ack.get("working_days_over") or 0, "working day"), when(ack["last_day"])))
    if final["status"] == "due today":
        out.append("The final response is due today, %s: %s elapsed and 0 are left." % (
            when(final["last_day"]), _n(final.get("days_elapsed") or 0, "day") + (" has" if final.get("days_elapsed") == 1 else " have")))
    elif final["status"] in ("late", "given late"):
        out.append("The final response is late by %s: the last day was %s." % (_n(final.get("days_over") or 0, "day"), when(final["last_day"])))
    return out


def summary_lines(complaint, code, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    complaint, code = _loaded(complaint), _loaded(code)
    added, rows = complaint["added_by_the_operator"], findings(complaint, code, judged)
    customer, dates = added["customer"], added["deadlines"]
    first = "Complaint %s from %s (%s), line %s, by %s, received %s, about %s." % (
        complaint["id"], customer.get("name", ""), customer.get("id", ""), complaint.get("line_id", ""), complaint.get("channel", ""),
        when(complaint["received"]), complaint.get("about", ""))
    marker = [_marker_words(complaint)] if _vulnerable(complaint) else []
    if judged["kind"] != A_COMPLAINT:
        return [" ".join([first] + marker), "It is not a complaint under CC-1: it is %s, and no dissatisfaction is expressed. The care team answers it." % judged["kind"]]
    lines = [" ".join([first] + marker + _date_flags(dates))]
    lines.append("It is a complaint under CC-1. Category under CC-2: %s%s." % (judged["main"], "; second: %s" % judged["second"] if judged["second"] else ""))
    lines.append("Acknowledgement: %s, last day %s. Final response: %s, last day %s. Ombudsman: first day %s." % (
        dates["acknowledgement"]["status"], when(dates["acknowledgement"]["last_day"]), dates["final_response"]["status"],
        when(dates["final_response"]["last_day"]), when(dates["ombudsman"]["first_day"])))
    lines.append("Findings: %s." % _findings_line(rows))
    todo = ["the decision on each point and what will be done, in the response, before it is checked and sent"]
    marks = [row["mark"] for row in rows]
    if "applies" in marks:
        todo.append("the senior complaints officer takes the complaint under CC-8")
    if "code silent" in marks:
        todo.append("what the code does not cover is for the complaints officer to decide")
    if "disagree" in marks or "missing" in marks:
        todo.append("where two records disagree or a record is not held, the complaints officer settles it")
    if VULNERABLE in marks:
        todo.append("the customer is recorded as vulnerable, so the complaint is handled with the operator's procedure for vulnerable customers")
    lines.append("For the complaints officer: %s." % "; ".join(todo))
    return lines


def response_text(complaint, code, judged):
    """The draft of the final response, a letter to the customer. Empty where the record is not a complaint."""
    complaint, code = _loaded(complaint), _loaded(code)
    if judged["kind"] != A_COMPLAINT:
        return ""
    added = complaint["added_by_the_operator"]
    contacts = {c["id"]: c for c in _contacts(complaint)}
    disputed = [d["contact_id"] for d in judged["disagreements"]]
    out = ["Dear %s," % added["customer"].get("name", ""), "", "Reference: %s" % complaint["id"], "",
           "We received your complaint on %s by %s. It is about: %s." % (when(complaint["received"]), complaint.get("channel", ""), complaint.get("about", ""))]
    point = ['You tell us: "%s"' % judged["main_says"]]
    held = [contacts[x] for x in judged["on_the_matter"] if x not in disputed]
    for c in sorted(held, key=lambda c: (c.get("date") or "", c["id"])):
        point.append('Our record of your contact on %s by %s says: "%s"' % (when(c.get("date")), c.get("channel", ""), _plain(c.get("note"))))
    if not judged["on_the_matter"]:
        point.append("Our records hold no earlier contact with you on this matter.")
    if complaint.get("bill_ids"):
        point.append("The bill your complaint concerns is being checked.")
    out += ["", " ".join(point), DECISION]
    if judged["second"]:
        out += ["", 'You also tell us: "%s"' % judged["second_says"], DECISION]
    for d in judged["disagreements"]:
        c = contacts[d["contact_id"]]
        out += ["", 'You tell us that: "%s" Our record of that contact, on %s, says: "%s"' % (d["customer_says"], when(c.get("date")), d["note_says"]),
                DECISION]
    for n in judged["not_held"]:
        out += ["", 'You tell us: "%s" Our records hold no contact with you on %s.' % (n["says"], when(n["date"])), DECISION]
    if judged["device_says"]:
        out += ["", 'You tell us: "%s" Under our complaints code, a complaint in which a customer says that a medical or safety '
                "device depends on the service goes to the senior complaints officer." % judged["device_says"], DECISION]
    for says in judged["outside"]:
        out += ["", 'You ask: "%s" Our complaints code does not cover this, so the complaints officer decides it.' % says, DECISION]
    out += ["", WHAT_WE_DO, ""]
    body, ombudsman = ombudsman_name(code), added["deadlines"]["ombudsman"]
    if added["deadlines"]["final_response"].get("given_on"):
        out.append("You may take your complaint to the %s. You may do so from %s." % (body, when(ombudsman["first_day"])))
    else:
        out.append("You may take your complaint to the %s once you have our final response. If you have no final response from "
                   "us, you may go to the %s from %s." % (body, body, when(ombudsman["first_day"])))
    return "\n".join(out + ["", "Yours sincerely,", "Complaints officer, %s" % operator_name(code)])


def log_entry(complaint, code, judged):
    """The entry for the complaints log. Empty where the record is not a complaint."""
    complaint, code = _loaded(complaint), _loaded(code)
    if judged["kind"] != A_COMPLAINT:
        return ""
    dates, rows = complaint["added_by_the_operator"]["deadlines"], findings(complaint, code, judged)
    return "\n".join([
        "Complaint: %s, received %s, by %s" % (complaint["id"], when(complaint["received"]), complaint.get("channel", "")),
        "Category: %s%s" % (judged["main"], "; second: %s" % judged["second"] if judged["second"] else ""),
        "Matter: %s" % _sentence(_capital(complaint.get("about", ""))),
        "Acknowledgement: %s, last day %s" % (dates["acknowledgement"]["status"], when(dates["acknowledgement"]["last_day"])),
        "Final response: %s, last day %s" % (dates["final_response"]["status"], when(dates["final_response"]["last_day"])),
        "Ombudsman: first day %s" % when(dates["ombudsman"]["first_day"]),
        "Findings: %s" % _findings_line(rows),
        "Proposed next step: %s" % proposal(rows)])


def save_body(complaint, code, judged):
    """The arguments of save_complaint_response as one object: the complaint's id, which the tool puts in the path, then
    the body's fields at the top level, as the tool imported from the operator's OpenAPI file takes them."""
    complaint, code = _loaded(complaint), _loaded(code)
    rows = findings(complaint, code, judged)
    return {"complaint_id": complaint["id"], "category": judged["main"], "second_category": judged["second"], "rows": rows,
            "response": response_text(complaint, code, judged), "log_entry": log_entry(complaint, code, judged),
            "proposal": proposal(rows), "summary": "\n".join(summary_lines(complaint, code, judged)), "drafted_by": AUTHOR}


def render_reply(complaint, code, judged, saved):
    """The reply in the shape the instructions set. Every row is written here, from the system's fields and the checked answer."""
    complaint, code, saved = _loaded(complaint), _loaded(code), _loaded(saved)
    body = save_body(complaint, code, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The care system did not say that the draft response to %s was saved. No reply was written." % judged["complaint_id"])
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "complaint_id", "category", "second_category")}
    kept.update(category=body["category"] or None, second_category=body["second_category"] or None)
    if complaint.get("id") != judged["complaint_id"] or any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft response to %s, version %s, does not hold the draft that was checked. No reply was written. "
                         "Read the draft responses on the complaint before relying on any of them." % (judged["complaint_id"], draft["version"]))
    out = ["Summary"] + summary_lines(complaint, code, judged) + [
        "Saved: the draft response was saved as version %s." % draft["version"],
        "", "Draft complaint response. For the complaints officer. Not issued.", "",
        "| # | Point | What the records show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["point"]), r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    if body["response"]:
        out += ["", "Response", "", body["response"], "", "Log entry", "", body["log_entry"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py complaint.json code.json answer.json      prints the body of the save
    # python step.py "a message that names CMP-1501"           prints the complaint id
    if len(sys.argv) == 4:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        print(json.dumps(save_body(read[0], read[1], check_answer(*read)), indent=1))
    else:
        print(find_complaint_id(" ".join(sys.argv[1:])))
