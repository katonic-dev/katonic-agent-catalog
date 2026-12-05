"""SIM Swap Check, the code steps of the workflow. Plain Python, standard library only.

The operator's fraud system already does most of this job. One read of a SIM swap request gives the request as it was
received, its documents as text, the account, the people recorded as authorised with a sentence on the requester's name,
the exact comparison of the name, the date of birth and the identity document number, and every change on the account
with its count of days and whether that is inside the days of ID-6. A second read gives the identity procedure, ID-1 to
ID-7. The network's look-up of the last SIM change counts the hours and says whether the change is within the hours of
ID-5. So code writes every row of the check from those fields, and no model writes any of it.

What only a reader can give is two things. For each document presented, whether it is a photo identity document, a paper
that appoints the requester to act for the account holder, or another document, with the words that show it and, for a
photo identity document, the name, the date of birth and the number it shows. And whether the reason the request gives is
a lost or stolen SIM. The model step answers both by choosing from closed lists and copying words. Code holds every
answer to the question it was asked and every quote to the record, and makes every comparison itself.

find_request_id(message)                                   the one SIM swap request id in the message
prepare(request, procedure, asked_for)                     checks the reads, gives the look-up's arguments and the question
check_answer(request, procedure, answer)                   holds the model's answer to what was read, or stops
save_body(request, procedure, lookup, judged)              the arguments of save_sim_swap_check
render_reply(request, procedure, lookup, judged, saved)    the reply, in the shape the agent's instructions set

request is what get_sim_swap_request returns, procedure what get_identity_procedure returns, lookup what
check_recent_sim_change returns and saved what save_sim_swap_check returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, datetime

REQUEST_ID = r"\bSWP-\d{4}\b"
STEP_IDS = ("ID-1", "ID-2", "ID-3", "ID-4", "ID-5", "ID-6", "ID-7")
PHOTO, APPOINTS, OTHER = "a photo identity document", "appoints the requester to act for the account holder", "another document"
DOCUMENT_MARKS = (PHOTO, APPOINTS, OTHER)
LOST, NOT_LOST = "a lost or stolen SIM", "another reason"
REASON_MARKS = (LOST, NOT_LOST)
SHOWN = ("name", "date_of_birth", "number")
SHOWN_WORDS = {"name": "the name", "date_of_birth": "the date of birth", "number": "the identity document number"}
QUOTE_LIMIT = 300
SHOWN_LIMIT = 100
AUTHOR = "SIM Swap Check (workflow form)"
NOTHING = "Nothing was checked or saved."
EVERY_STEP = "every step present"
SETTLE = "a point to settle"
FRAUD_DESK = "the fraud desk first"
SILENT = "the procedure silent"
FOR_THE_DESK = "pass %s to the fraud desk to decide, no step of the identity procedure covers it"
SIM_CHANGED = "pass %s to the fraud desk before any approval, the SIM of %s changed %s before the request"
SIM_NOT_READ = "pass %s to the fraud desk before any approval, the last SIM change of %s could not be read"
ACCOUNT_CHANGED = "pass %s to the fraud desk before any approval, ID-6 finds a change on %s inside its days"
DECISION_RECORDED = "pass %s to the fraud desk before any approval, a decision is already recorded on the request"
SETTLE_ONE = "settle %s before %s is decided, it is marked %s"
SETTLE_MANY = "settle %s before %s is decided, each is marked missing or disagree"
LOOK_AT_ONE = "look at %s before deciding %s, the check read the document from its text only"
LOOK_AT_MANY = "look at %s before deciding %s, the check read the documents from their text only"
FURTHER = "-"
COULD_NOT_READ = "The network's record of the last SIM change could not be read, so the hours before the request were not counted."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
STATUS_WORDS = {"received": "waiting for a member of staff to decide",
                "approved": "already approved by a member of staff, and this check changes nothing about it",
                "refused": "already refused by a member of staff, and this check changes nothing about it"}
NEEDS = {("ID-1", "missing"): "who the requester is: the account holder or a person the account records as authorised",
         ("ID-2", "missing"): "a photo identity document and its number",
         ("ID-2", "disagree"): "which identity document number holds, the request's or the account's",
         ("ID-3", "missing"): "the name and the date of birth",
         ("ID-3", "disagree"): "which name and date of birth hold, the request's or the account's",
         ("ID-4", "missing"): "how the identity was checked",
         ("ID-5", "missing"): "the hours since the last SIM change of the line",
         ("ID-7", "missing"): "the reference of the loss report",
         (FURTHER, "disagree"): "which value holds, the document's or the request's"}
READ_KEYS = ("id", "status", "received", "channel", "shop", "line_id", "phone_number", "account_id", "requester", "reason",
             "loss_report_reference", "identity_check", "documents", "fraud_desk_decision", "decision", "added_by_the_operator")
ADDED_KEYS = ("received_written_out", "line", "account", "matches", "authorised_sentence", "requester_is_recorded_as_authorised",
              "account_changes", "account_changes_sentence", "contacts_of_the_last_30_days", "last_sim_change")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _bare(text):
    """A sentence without its full stop, to stand inside a cell with others."""
    text = _plain(text)
    return text[:-1] if text.endswith(".") else text


def _lower_first(text):
    return text[:1].lower() + text[1:]


def _lower_start(text):
    """A sentence that follows a colon: its first letter in lower case, unless the first word is an id."""
    return _lower_first(text) if text[1:2].islower() else text


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def when(iso):
    """2026-11-27T10:15 as 27 Nov 2026 at 10:15, and a date alone as 27 Nov 2026."""
    if not iso:
        return ""
    if "T" in str(iso):
        moment = datetime.fromisoformat(str(iso)[:16])
        return "%d %s %d at %s" % (moment.day, MONTHS[moment.month - 1], moment.year, moment.strftime("%H:%M"))
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_request_id(message):
    """The one SIM swap request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one SIM swap request by its id, for example SWP-1701. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _steps(procedure):
    procedure = _loaded(procedure)
    return procedure.get("items") if isinstance(procedure, dict) else procedure


def checked_reads(request, procedure, asked_for=""):
    """The two reads as Python values, or a stop: the request must be the one asked for and hold every part the check is
    written from, and the procedure must be the seven steps the code knows how to write, each given once, with the hours
    of ID-5 as a figure."""
    request, steps = _loaded(request), _steps(procedure)
    if not isinstance(request, dict) or not request.get("id"):
        raise SystemExit("The SIM swap request was not read. %s" % NOTHING)
    if asked_for and request["id"] != asked_for:
        raise SystemExit("The message names %s and the SIM swap request that was read is %s. %s" % (asked_for, request["id"], NOTHING))
    missing = [key for key in READ_KEYS if key not in request]
    missing += [key for key in ADDED_KEYS if key not in (request.get("added_by_the_operator") or {})]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the check cannot be written from it. %s"
                         % (request["id"], ", ".join(missing), NOTHING))
    added = request["added_by_the_operator"]
    if not isinstance(added["account"], dict) or not isinstance(added["line"], dict):
        raise SystemExit("The read of %s gives no account or no line, so the check cannot be written from it. %s" % (request["id"], NOTHING))
    ids = [d.get("id") for d in request["documents"] or []]
    if len(ids) != len(set(ids)) or not all(ids):
        raise SystemExit("The documents of %s cannot be told apart by their ids. %s" % (request["id"], NOTHING))
    if not isinstance(steps, list) or not all(isinstance(s, dict) and s.get("id") for s in steps):
        raise SystemExit("The identity procedure was not read. %s" % NOTHING)
    given = [s["id"] for s in steps]
    if len(given) != len(set(given)):
        raise SystemExit("The identity procedure gives a step more than once. %s" % NOTHING)
    if set(given) != set(STEP_IDS):
        raise SystemExit("The identity procedure has the steps %s, and the code writes the steps %s only. %s"
                         % (", ".join(given), ", ".join(STEP_IDS), NOTHING))
    limit = next(s for s in steps if s["id"] == "ID-5").get("limit") or {}
    if limit.get("unit") != "hours" or not isinstance(limit.get("value"), int):
        raise SystemExit("The identity procedure gives no limit in hours for ID-5. %s" % NOTHING)
    return request, steps


def limit_hours(steps):
    return next(s for s in steps if s["id"] == "ID-5")["limit"]["value"]


def prepare(request, procedure, asked_for=""):
    """Check the reads, then build what the next steps are given: the three arguments of the network's look-up, and what
    the model reads, which is the requester's name, the account holder's name, the reason and each document with its kind
    and its text. Nothing else: every row is written by code from the system's fields."""
    request, steps = checked_reads(request, procedure, asked_for)
    added = request["added_by_the_operator"]
    return {"request_id": request["id"], "phoneNumber": request["phone_number"], "maxAge": limit_hours(steps),
            "requester_name": (request["requester"] or {}).get("name") or "",
            "account_holder_name": (added.get("customer") or {}).get("name") or "",
            "reason": request["reason"] or "",
            "documents": [{"document_id": d["id"], "kind": d.get("kind") or "", "shows": d.get("shows") or ""}
                          for d in request["documents"] or []]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "documents" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("documents"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list documents. %s" % NOTHING)
    return answer


def _check_document(doc, row, faults):
    """One document's mark, its words and what it shows, held to the document's own kind and text."""
    mark, says = row.get("mark"), _plain(row.get("says"))
    kind, shows = _plain(doc.get("kind")), _plain(doc.get("shows"))
    out = {"document_id": doc["id"], "kind": kind, "mark": mark, "says": says}
    shown = {key: _plain(row.get(key)) for key in SHOWN}
    if mark not in DOCUMENT_MARKS:
        faults.append('%s has the mark "%s", which is not one of: %s' % (doc["id"], mark, ", ".join(DOCUMENT_MARKS)))
        return None
    if mark == OTHER:
        if says or any(shown.values()):
            faults.append("%s is said to be another document and still quotes words" % doc["id"])
            return None
        return out
    if len(says) < 3 or len(says) > QUOTE_LIMIT:
        faults.append("%s quotes fewer than 3 or more than %d characters" % (doc["id"], QUOTE_LIMIT))
    elif says not in kind and says not in shows:
        faults.append("%s quotes words that its kind and its text do not hold word for word" % doc["id"])
    elif mark == PHOTO and not re.search(r"photo", says, re.I):
        faults.append("the words quoted for %s say nothing of a photograph" % doc["id"])
    elif mark == APPOINTS and not re.search(r"appoint|act for|attorney", says, re.I):
        faults.append("the words quoted for %s say nothing of an appointment" % doc["id"])
    elif mark == APPOINTS and any(shown.values()):
        faults.append("%s is not said to be a photo identity document and still gives a name, a date of birth or a number" % doc["id"])
    else:
        for key, value in shown.items():
            if value and (len(value) > SHOWN_LIMIT or value not in shows):
                faults.append("%s given for %s is not in the document's text word for word" % (SHOWN_WORDS[key], doc["id"]))
        # A value copied with the full stop or comma that ends its sentence is the same value: the mark is dropped
        # before code compares it with the request.
        shown = {key: value.strip(" .,;:") for key, value in shown.items()}
        if mark == APPOINTS and says in shows:
            # The whole sentence that appoints is given, so the row reads the same whichever part of it was quoted.
            out["says"] = _whole_sentence(shows, says)
        return {**out, **(shown if mark == PHOTO else {})}
    return None


def _whole_sentence(text, quote):
    """The whole sentence, or sentences, of text that hold quote: the same words whichever part of them was quoted."""
    at = text.find(quote)
    if at < 0:
        return quote
    start = max(text.rfind(mark, 0, at) for mark in (". ", "! ", "? "))
    start = start + 2 if start >= 0 else 0
    ends = [i for i in (text.find(mark, at + len(quote) - 1) for mark in (". ", "! ", "? ")) if i >= 0]
    end = min(ends) + 1 if ends else len(text)
    return text[start:end].strip()


def _check_reason(reason, given, faults):
    if not isinstance(given, dict):
        faults.append("it gives no judgement of the reason")
        return None
    mark, says = given.get("mark"), _plain(given.get("says"))
    if mark not in REASON_MARKS:
        faults.append('the reason has the mark "%s", which is not one of: %s' % (mark, ", ".join(REASON_MARKS)))
    elif mark == NOT_LOST:
        named = re.search(r"\b(lost|stolen|theft)\b", _plain(reason), re.I)
        if says:
            faults.append("the reason is said to be another reason and still quotes words")
        elif named:
            # The reason's own words name a loss or a theft. Code takes the stricter reading, which asks for the loss
            # report, whatever the model answered.
            return {"mark": LOST, "says": named.group(0)}
        else:
            return {"mark": mark, "says": ""}
    elif not says or says not in _plain(reason):
        faults.append("the reason quotes words that the request does not hold word for word")
    elif not re.search(r"\b(lost|stolen|theft)\b", says, re.I):
        faults.append("the words quoted for the reason say nothing of a lost or stolen SIM")
    else:
        return {"mark": mark, "says": says}
    return None


def check_answer(request, procedure, answer):
    """Hold the model's answer to what was read: every document is judged once, every mark is one of its list, and every
    word quoted is in the document or the request, letter for letter. Any fault stops."""
    request, _ = checked_reads(request, procedure)
    answer = parse_answer(answer)
    docs = {d["id"]: d for d in request["documents"] or []}
    faults = []
    if answer.get("request_id") != request["id"]:
        faults.append("it names SIM swap request %s and the request read is %s" % (answer.get("request_id"), request["id"]))
    rows = [row for row in answer["documents"] if isinstance(row, dict)]
    if len(rows) != len(answer["documents"]):
        faults.append("an entry of documents is not an object")
    given = [row.get("document_id") for row in rows]
    for doc_id in docs:
        if given.count(doc_id) != 1:
            faults.append("%s is %s" % (doc_id, "missing" if not given.count(doc_id) else "given %d times" % given.count(doc_id)))
    for doc_id in sorted({str(x) for x in given if x not in docs}):
        faults.append("%s is not a document of the request" % doc_id)
    judged = []
    for row in rows:
        if row.get("document_id") in docs and given.count(row.get("document_id")) == 1:
            found = _check_document(docs[row["document_id"]], row, faults)
            if found:
                judged.append(found)
    reason = _check_reason(request["reason"], answer.get("reason"), faults)
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    order = list(docs)
    judged.sort(key=lambda d: order.index(d["document_id"]))
    return {"request_id": request["id"], "documents": judged, "reason": reason}


def checked_lookup(request, steps, lookup):
    """The network's look-up as a Python value, or None where it gave no answer. A look-up for another request, or with
    other hours than those of ID-5, stops."""
    try:
        lookup = _loaded(lookup)
    except ValueError:
        return None
    if not isinstance(lookup, dict) or not lookup.get("sentence"):
        return None
    asked = (lookup.get("added_by_the_operator") or {}).get("request_id")
    if asked != request["id"]:
        raise SystemExit("The look-up of the last SIM change was made for %s and the request read is %s. %s"
                         % (asked or "no request", request["id"], NOTHING))
    if lookup.get("maxAge") != limit_hours(steps):
        raise SystemExit("The look-up of the last SIM change asked about %s hours and ID-5 gives %s. %s"
                         % (lookup.get("maxAge"), limit_hours(steps), NOTHING))
    return lookup


# ---------------------------------------------------------------- the rows, from the system's fields

def _source(*ids):
    seen = []
    for x in ids:
        if x and x not in seen:
            seen.append(x)
    return "; ".join(seen) or "-"


def _row(step, what, source, mark):
    return {"step": step["id"] if isinstance(step, dict) else step, "title": step.get("title", "") if isinstance(step, dict) else "",
            "what": _plain(what), "source": _plain(source), "mark": mark}


def _named(judged, mark):
    return [d for d in judged["documents"] if d["mark"] == mark]


def _document_words(doc):
    return "%s (%s)" % (doc["document_id"], doc["kind"])


def _who_row(request, step, judged):
    added = request["added_by_the_operator"]
    sentence, ids = _sentence(added["authorised_sentence"]), (request["id"], request["account_id"])
    said = "The request says the requester is %s." % _bare((request["requester"] or {}).get("says_they_are") or "not said")
    if added["matches"]["name"]["result"] == "same" or added["requester_is_recorded_as_authorised"] is True:
        return _row(step, "%s %s" % (sentence, said), _source(*ids), "present")
    appointed = _named(judged, APPOINTS)
    if appointed:
        doc = appointed[0]
        return _row(step, '%s %s %s reads "%s". The procedure does not speak of a person who acts for the account holder under such '
                          "a document and is not recorded on the account." % (sentence, said, _document_words(doc), doc["says"]),
                    _source(*ids, doc["document_id"]), "procedure silent")
    return _row(step, "%s %s No document shows that the requester acts for the account holder." % (sentence, said), _source(*ids), "missing")


def _document_row(request, step, judged):
    added = request["added_by_the_operator"]
    number, account = added["matches"]["document_number"], added["account"]["id"]
    photos = _named(judged, PHOTO)
    docs = ["%s is a photo identity document." % _document_words(d) for d in photos]
    sources = _source(request["id"], account, *[d["id"] for d in request["documents"] or []])
    if number["result"] == "different":
        return _row(step, " ".join(["%s gives the identity document number %s and %s holds %s; they are different." % (
            request["id"], number["on_the_request"], account, number["on_the_account"])] + docs), sources, "disagree")
    if not photos or number["result"] in ("not given", "not held"):
        presented = [_document_words(d) for d in judged["documents"]]
        parts = docs if photos else ["No photo identity document was presented: %s." % (
            "the documents presented are " + _listed(presented) if len(presented) > 1 else
            "the one document presented is " + presented[0] if presented else "no document was presented")]
        return _row(step, " ".join(parts + [_sentence(number["sentence"])]), sources, "missing")
    return _row(step, " ".join(docs + [_sentence(number["sentence"])]), sources, "present")


def _value(key, value):
    return when(value) if key == "date_of_birth" else value


def _name_row(request, step):
    added = request["added_by_the_operator"]
    matches, account = added["matches"], added["account"]["id"]
    pair = (("name", "the name"), ("date_of_birth", "the date of birth"))
    results = [matches[key]["result"] for key, _ in pair]
    parts = []
    for key, words in pair:
        m = matches[key]
        if m["result"] == "different":
            parts.append("%s gives %s %s and %s holds %s; they are different." % (
                request["id"], words, _value(key, m["on_the_request"]), account, _value(key, m["on_the_account"])))
        else:
            parts.append(_sentence(m["sentence"]))
    mark = "disagree" if "different" in results else "missing" if {"not given", "not held"} & set(results) else "present"
    return _row(step, " ".join(parts), _source(request["id"], account), mark)


def _yes(value):
    return value is True or str(value).strip().lower() == "yes"


def _check_row(request, step):
    check, channel = request["identity_check"] or {}, request["channel"]
    if channel == "shop":
        start = "Made in the %s" % (request["shop"] or "shop")
        lacking = [x for x, ok in (("the request does not record the document as seen in person", _yes(check.get("document_seen_in_person"))),
                                   ("no staff member's id is on the request", bool(check.get("staff_id")))) if not ok]
        if not lacking:
            return _row(step, "%s; the document was seen in person and the staff member's id %s is on the request." % (
                start, check["staff_id"]), request["id"], "present")
        return _row(step, "%s; %s." % (start, "; ".join(lacking)), request["id"], "missing")
    if channel in ("phone", "online"):
        start = "Made by phone" if channel == "phone" else "Made online"
        if _yes(check.get("security_answer_checked")):
            return _row(step, "%s; the request records the security answer as checked." % start, request["id"], "present")
        return _row(step, "%s; the request does not record the security answer as checked." % start, request["id"], "missing")
    return _row(step, "The request gives the channel as %s, which the procedure does not speak of; how the identity was checked is "
                      "not on the request." % _plain(channel or "not given"), request["id"], "missing")


def _sim_row(request, step, lookup):
    line = request["added_by_the_operator"]["line"]["id"]
    if lookup is None:
        record = _sentence(request["added_by_the_operator"]["last_sim_change"].get("sentence", "")).split(". ")[0]
        return _row(step, "%s %s" % (COULD_NOT_READ, _sentence(record)), _source(request["id"], line), "missing")
    mark = {True: "inside the limit", False: "present"}.get(lookup.get("swapped"), "missing")
    return _row(step, _sentence(lookup["sentence"]), _source(request["id"], line), mark)


def _recorded_by(request, change):
    contacts = request["added_by_the_operator"]["contacts_of_the_last_30_days"] or []
    return [c["id"] for c in contacts if str(c.get("time", ""))[:10] == str(change.get("date", ""))[:10]
            and str(change.get("what", "")).lower() in str(c.get("summary", "")).lower()]


def _change_rows(request, step):
    added = request["added_by_the_operator"]
    account, changes = added["account"]["id"], added["account_changes"] or []
    inside = [c for c in changes if c.get("inside_the_14_days") is True]
    if inside:
        return [_row(step, _sentence(c["sentence"]), _source(account, *_recorded_by(request, c)), "worth a look") for c in inside]
    return [_row(step, " ".join([_sentence(added["account_changes_sentence"])] + [_sentence(c["sentence"]) for c in changes]),
                 account, "present")]


def _reason_row(request, step, judged):
    reason, reference = _plain(request["reason"]), request["loss_report_reference"]
    if judged["reason"]["mark"] == NOT_LOST:
        return _row(step, 'The reason given is "%s", which is not a lost or stolen SIM, so the step asks for nothing.' % reason,
                    request["id"], "does not apply")
    if reference:
        return _row(step, 'The reason given is "%s"; the reference of the loss report, %s, is on the request.' % (reason, reference),
                    request["id"], "present")
    return _row(step, 'The reason given is "%s"; no reference of a loss report is on the request.' % reason, request["id"], "missing")


def _further_rows(request, judged):
    """A photo identity document that shows a name, a date of birth or a number other than the request's, and a decision
    already recorded on the request."""
    asked, rows = request["requester"] or {}, []
    for doc in _named(judged, PHOTO):
        for key in SHOWN:
            shown, given = doc.get(key), asked.get("document_number" if key == "number" else key)
            if not shown or not given or shown in (given, _value(key, given)):
                continue
            rows.append(_row(FURTHER, "%s shows %s %s and %s gives %s; they are different." % (
                doc["document_id"], SHOWN_WORDS[key], shown, request["id"], _value(key, given)),
                _source(doc["document_id"], request["id"]), "disagree"))
    for key, who in (("fraud_desk_decision", "the fraud desk"), ("decision", "a member of staff")):
        made = request.get(key)
        if isinstance(made, dict) and made.get("decision"):
            rows.append(_row(FURTHER, "A decision of %s is already recorded on the request: %s, by %s." % (
                who, _plain(made["decision"]), _plain(made.get("decided_by") or "a name not given")), request["id"], "worth a look"))
    return rows


def check_rows(request, procedure, lookup, judged):
    """One row for every step the procedure holds, in its order, two or more for ID-6 where more than one change is inside
    its days, then the further findings."""
    request, steps = checked_reads(request, procedure)
    lookup = checked_lookup(request, steps, lookup)
    rows = []
    for step in steps:
        sid = step["id"]
        if sid == "ID-1":
            rows.append(_who_row(request, step, judged))
        elif sid == "ID-2":
            rows.append(_document_row(request, step, judged))
        elif sid == "ID-3":
            rows.append(_name_row(request, step))
        elif sid == "ID-4":
            rows.append(_check_row(request, step))
        elif sid == "ID-5":
            rows.append(_sim_row(request, step, lookup))
        elif sid == "ID-6":
            rows.extend(_change_rows(request, step))
        else:
            rows.append(_reason_row(request, step, judged))
    return rows + _further_rows(request, judged)


def route(rows):
    """Who looks first: the fraud desk's two routes come before the member of staff's two."""
    marks = [row["mark"] for row in rows]
    if "procedure silent" in marks:
        return SILENT
    if "inside the limit" in marks or "worth a look" in marks or any(r["step"] == "ID-5" and r["mark"] == "missing" for r in rows):
        return FRAUD_DESK
    if "missing" in marks or "disagree" in marks:
        return SETTLE
    return EVERY_STEP


def _hours(count):
    return "less than 1 hour" if not count else "1 hour" if count == 1 else "{:,} hours".format(count)


def proposal(request, lookup, rows):
    """The next step, the first of seven that fits, from the rows and the reads. Each names a step for the fraud desk or the
    member of staff and approves nothing: where every step is present, it names the documents that were judged from their
    text only, for the member of staff to look at. Every id and figure is the read's."""
    kind, rid = route(rows), request["id"]
    if kind == SILENT:
        return FOR_THE_DESK % rid
    if kind == FRAUD_DESK:
        if any(r["mark"] == "inside the limit" for r in rows) and lookup:
            return SIM_CHANGED % (rid, request["line_id"], _hours(lookup.get("hours_before_request")))
        if any(r["step"] == "ID-5" and r["mark"] == "missing" for r in rows):
            return SIM_NOT_READ % (rid, request["line_id"])
        if any(r["step"] == "ID-6" and r["mark"] == "worth a look" for r in rows):
            return ACCOUNT_CHANGED % (rid, request["account_id"])
        return DECISION_RECORDED % rid
    if kind == SETTLE:
        steps, marks = [], []
        for r in rows:
            name = "the further finding" if r["step"] == FURTHER else r["step"]
            if r["mark"] in ("missing", "disagree") and name not in steps:
                steps.append(name)
                marks.append(r["mark"])
        if len(steps) == 1:
            return SETTLE_ONE % (steps[0], rid, marks[0])
        return SETTLE_MANY % (_listed(steps), rid)
    documents = [d["id"] for d in request.get("documents") or [] if d.get("id")]
    return (LOOK_AT_ONE if len(documents) == 1 else LOOK_AT_MANY) % (_listed(documents) or rid, rid)


def _how_made(request):
    return {"shop": "in the %s" % (request["shop"] or "shop"), "phone": "by phone", "online": "online"}.get(
        request["channel"], "by %s" % _plain(request["channel"]))


def summary_lines(request, procedure, lookup, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    request, steps = checked_reads(request, procedure)
    rows, added = check_rows(request, steps, lookup, judged), request["added_by_the_operator"]
    asked = request["requester"] or {}
    lines = ['SIM swap request %s, for the line %s (%s) of the account %s: made by %s as %s, %s, received on %s; the reason given is "%s"; '
             "%s." % (request["id"], added["line"]["id"], request["phone_number"], added["account"]["id"], asked.get("name", ""),
                      _bare(asked.get("says_they_are") or "a requester who does not say"), _how_made(request),
                      when(request["received"]), _plain(request["reason"]),
                      STATUS_WORDS.get(request["status"], "its status is %s" % request["status"]))]
    open_rows = [row for row in rows if row["mark"] not in ("present", "does not apply")]
    if not open_rows:
        lines.append("What every step of the identity procedure asks for is present, by the system's comparisons and counts and by "
                     "what the request and its documents show.")
    else:
        lines.append(" ".join("%s is marked %s: %s" % ("A further finding" if row["step"] == FURTHER else row["step"], row["mark"],
                                                       _sentence(_lower_start(row["what"]))) for row in open_rows))
    chosen = route(rows)
    needs = []
    for row in open_rows:
        need = NEEDS.get((row["step"], row["mark"]))
        if need and need not in needs:
            needs.append(need)
    last = []
    if chosen == SILENT:
        last.append("The identity procedure does not cover the request, and the fraud desk decides it.")
    elif chosen == FRAUD_DESK:
        last.append("The fraud desk looks at the request before any approval.")
    if needs:
        last.append("To settle first: %s." % "; ".join(needs))
    if chosen == EVERY_STEP:
        last.append("Nothing is left to supply.")
    last.append("A member of staff decides the swap.")
    lines.append(" ".join(last))
    return lines


def save_body(request, procedure, lookup, judged):
    """The arguments of save_sim_swap_check as one object: the request's id, which the tool puts in the path, then the
    body's fields at the top level, as the tool imported from the operator's OpenAPI file takes them: the rows, the
    proposal, the summary and the author."""
    rows = check_rows(request, procedure, lookup, judged)
    read, steps = checked_reads(request, procedure)
    body = {"request_id": judged["request_id"],
            "rows": [{"step": r["step"], "what_the_request_and_the_account_show": r["what"] or "-", "source": r["source"] or "-",
                      "mark": r["mark"]} for r in rows],
            "proposal": proposal(read, checked_lookup(read, steps, lookup), rows),
            "summary": "\n".join(summary_lines(request, procedure, lookup, judged)), "drafted_by": AUTHOR}
    if any("_" in str(value) for row in body["rows"] for value in row.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the check never shows. %s"
                         % (judged["request_id"], NOTHING))
    return body


def render_reply(request, procedure, lookup, judged, saved):
    """The reply in the shape the instructions set. Every row is written here, from the system's fields and the checked answer."""
    request, steps = checked_reads(request, procedure)
    saved = _loaded(saved)
    body = save_body(request, steps, lookup, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The fraud system did not say that the check of %s was saved. No reply was written." % judged["request_id"])
    if (request["id"] != judged["request_id"] or draft.get("request_id") != request["id"] or draft.get("rows") != body["rows"]
            or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was written. No reply was written. "
                         "Read the checks saved on the request before relying on any of them." % (judged["request_id"], draft["version"]))
    rows = check_rows(request, steps, lookup, judged)
    out = ["Summary"] + summary_lines(request, steps, lookup, judged) + [
        "Saved: the draft check was saved as version %s." % draft["version"],
        "", "Draft SIM swap check. For the member of staff who decides the swap. Not issued.", "",
        "| # | Step | What the request and the account show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, "further finding" if r["step"] == FURTHER else "%s %s" % (r["step"], _plain(r["title"])),
                                          r["what"] or "-", r["source"] or "-", r["mark"]) for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py request.json procedure.json lookup.json answer.json      prints the arguments of the save
    # python step.py "a message that names SWP-1701"                          prints the SIM swap request id
    if len(sys.argv) == 5:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:5]]
        print(json.dumps(save_body(read[0], read[1], read[2], check_answer(read[0], read[1], read[3])), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
