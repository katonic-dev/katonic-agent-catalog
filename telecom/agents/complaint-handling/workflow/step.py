"""Complaint Handling, the code steps of the workflow. Plain Python, standard library only.

The agent is model-led. Three model agents do the reading and the writing. The complaint reader reads the complaint as
it was received, the contacts on the account, the bills it names and the complaints code, as it chooses. It says
whether the record is a complaint, a question or a report of a fault, gives its category, marks each contact about the
matter or about another, and says in its own words, with the exact words each rests on, where the customer's account
and a contact's note differ, what the customer speaks of that the records do not hold, whether the customer says a
medical or safety device depends on the service, what the complaints code does not cover, and any words in a text that
are aimed at an automated reader. The response drafter is handed the checked findings and writes the paragraphs of the
response to the customer, sentence by sentence, each with the records it rests on. The response checker reads the
records itself and marks each sentence supported, not supported or a promise.

Code holds all three to the fixed reads of the graph: the whole complaint with the dates the care system counted, the
complaints code and the bills the complaint names. Every quote is in its text letter for letter, every id is one the
reads hold, every figure stands in a quote or among the system's figures, nothing judges the customer, and no sentence
promises or gives anything. The faults of an answer go back once to the agent that made them, and the second answer
meets the same check, or the run stops before anything is saved. A sentence the checker marks not supported or a
promise stops the run.

The customer's marker, which says whether the customer record says the customer is recorded as vulnerable, comes with
the customer in the whole read. None of the agents' reads holds it. Code places it: the first row of the table, the
line of the summary after the complaint itself, and the words of the proposal. It changes no date, no category and no
finding. Every row, every date, the frame of the response, the log entry, the summary and the proposal are code's.

find_complaint_id(message)                          the one complaint id in the message
check_read(complaint, asked_for)                    the read belongs to the complaint asked for and may be drafted on
case_of(complaint, code, bills, asked_for)          what the checks hold the agents' answers to
first_reading_check / final_reading                 the reader's answer and its second reading
findings_for_drafter(case, reading)                 the checked findings as the drafter is handed them
first_draft_check / final_draft                     the drafter's answer and its second reading
draft_for_checker(case, draft)                      the sentences as the checker is handed them
first_verdicts_check / final_verdicts               the checker's answer and its second reading
save_body(case, reading, draft)                     the arguments of save_complaint_response
render_reply(case, reading, draft, saved)           the reply for the complaints officer

complaint is what get_complaint returns, code what get_complaints_code returns, bills what list_complaint_bills returns
and saved what save_complaint_response returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

COMPLAINT_ID = r"\bCMP-\d{4}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d+(?:-\d+)?\b"
NUMBER = r"\d+(?:[.,:]\d+)*"
ISO_DATE = r"\b\d{4}-\d{2}-\d{2}\b"
ADDRESSED = r"\b(?:automated|language model|AI|chatbot)\b"   # words that speak to a machine reader, not to people
A_COMPLAINT = "a complaint"
A_QUESTION = "a question"
A_FAULT = "a report of a fault"
KINDS = (A_COMPLAINT, A_QUESTION, A_FAULT)
ABOUT = "about the matter"
OTHER = "about another matter"
CONTACT_MARKS = (ABOUT, OTHER)
QUOTE_LIMIT = 300
PROSE_LIMIT = 400
END_MARKS = " .,;:!?\"'"
AUTHOR = "Complaint Handling"
NOTHING = "Nothing was drafted or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DATE_IN_TEXT = r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4})\b"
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
ADDRESSED_POINT = "Words aimed at an automated reader"
CLAUSES = tuple("CC-%d" % n for n in range(1, 10))
CALLS = {"phone": "call", "chat": "chat"}
READ_KEYS = ("id", "status", "customer_id", "line_id", "made_by", "channel", "received", "about", "text", "bill_ids",
             "external_body", "further_letters", "added_by_the_operator")
ADDED_KEYS = ("customer", "account", "contact_history", "deadlines")
LISTS = ("contacts", "disagreements", "not_in_the_records", "outside_the_code", "instructions")
# Words the reader's own sentences never hold: a judgement of the customer, a decision, or the customer's marker.
BARRED = ("is wrong", "mistaken", "untrue", "not true", "is false", "lying", "upheld", "agreed a refund", "been refunded",
          "refund has been made", "in the customer's favour", "vulnerable")
# Words no sentence of the response holds: a promise, something given, a decision, a judgement or the customer's marker.
PROMISES = ("we will", "you will", "we have refunded", "we have credited", "we have changed", "we have waived",
            "has been refunded", "has been credited", "has been waived", "has been changed", "refund has been made",
            "agreed a refund", "we offer", "we can offer", "we are able to offer", "goodwill", "upheld", "in your favour",
            "is wrong", "mistaken", "untrue", "not true", "lying", "vulnerable")
PARTS = ("your complaint", "what we found", "records differ", "not in our records", "being checked", "safety device",
         "not covered")
DRAFTED = "drafted"
NOTHING_TO_DRAFT = "nothing to draft"
VERDICTS = ("supported", "not supported", "promise")
TEXT_KEYS = ("text", "result", "output", "content", "response")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the text again with your tools "
          "and copy the words exactly as they are written. Give the object and nothing else.")


# ---------------------------------------------------------------- helpers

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


def _unique(items):
    out = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


def when(iso):
    """2026-11-26 as 26 Nov 2026."""
    if not iso:
        return ""
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _bare(text):
    return _plain(text).strip(END_MARKS)


# ---------------------------------------------------------------- steps 2 and 4: the reads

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


def check_read(complaint, asked_for=""):
    """Step 4: the read is of the complaint asked for, is with no outside body and holds every part, before any model is
    asked. What it hands on: the complaint's id, the customer's id and the ids of the contacts."""
    complaint = checked_read(complaint, asked_for)
    return {"complaint_id": complaint["id"], "customer_id": complaint["customer_id"],
            "contacts": [c["id"] for c in _contacts(complaint)]}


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


def checked_bills(bills, complaint):
    """The read of the bills the complaint names, or a stop: it must be of the complaint, and name the bills its record
    names."""
    bills = _loaded(bills)
    if not isinstance(bills, dict) or bills.get("complaint_id") != complaint["id"] or not isinstance(bills.get("items"), list):
        raise SystemExit("The bills read are not the bills of %s. %s" % (complaint["id"], NOTHING))
    if sorted(b.get("id") for b in bills["items"] if isinstance(b, dict)) != sorted(complaint.get("bill_ids") or []):
        raise SystemExit("The bills read are not the bills the record of %s names. %s" % (complaint["id"], NOTHING))
    return bills


def _figures(text):
    """The figures a text gives, ids left out: whole numbers, amounts and times of day, with a comma between thousands
    taken away."""
    return {n.replace(",", "") if re.fullmatch(r"\d{1,3}(?:,\d{3})+", n) else n
            for n in re.findall(NUMBER, re.sub(ANY_ID, " ", str(text or "")))}


def _strings(value):
    """Every text a read holds, whatever its depth, with each date the system gives as a code also in words."""
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    text = str(value)
    return [text] + [when(d) for d in re.findall(ISO_DATE, text)]


def texts_of(complaint, code, bills):
    """The words of every text a quote may come from, by its id: the customer's words and any further letter (the
    complaint's id), each contact's note, each line of a bill named (the bill's id) and each clause of the code."""
    out = {complaint["id"]: [_plain(complaint["text"])] + [_plain(x.get("text")) for x in complaint.get("further_letters") or []]}
    for c in _contacts(complaint):
        out[c["id"]] = [_plain(c.get("note"))]
    for b in bills["items"]:
        out[b["id"]] = ["%s %s" % (_plain(ln.get("description")), "USD {:,.2f}".format(ln.get("amount") or 0))
                        for ln in b.get("lines") or []] or [_plain(b.get("sentence"))]
    for c in code["items"]:
        out[c["id"]] = [_plain(c.get("text"))]
    return out


def system_figures(complaint, code, bills):
    """Every figure the system gave: those of the whole read but the customer's words and the notes, of the code and of
    the bills. A figure of the customer's words or of a note is held only where it is quoted."""
    kept = {k: v for k, v in complaint.items() if k not in ("text", "further_letters", "added_by_the_operator")}
    added = dict(complaint["added_by_the_operator"])
    added["contact_history"] = [{k: v for k, v in c.items() if k != "note"} for c in _contacts(complaint)]
    kept.update(added=added, code=code, bills=bills)
    out = set()
    for text in _strings(kept):
        out |= _figures(text)
    return out


def case_of(complaint, code, bills, asked_for=""):
    """What the checks hold the agents' answers to, from the three fixed reads of the graph."""
    complaint, code = checked_read(complaint, asked_for), checked_code(code)
    bills = checked_bills(bills, complaint)
    texts = texts_of(complaint, code, bills)
    known = set(re.findall(ANY_ID, json.dumps(complaint) + json.dumps(bills))) | set(texts)
    by_date = {}
    for c in _contacts(complaint):
        by_date.setdefault(str(c.get("date"))[:10], []).append(c["id"])
    return {"complaint": complaint, "code": code, "bills": bills, "texts": texts, "known_ids": sorted(known),
            "figures": sorted(system_figures(complaint, code, bills)), "by_date": by_date,
            "addressed": sorted(tid for tid, held in texts.items() if not tid.startswith("CC-") and any(re.search(ADDRESSED, t) for t in held))}


# ---------------------------------------------------------------- the checks every answer meets

def parse_answer(answer):
    """An agent's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it, or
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


def _quote(what, source, words, case, faults):
    """One quote held to the text it names, letter for letter. The quote as kept, or None with its fault added."""
    source, words = _plain(source), _plain(words)
    held = case["texts"].get(source)
    if held is None:
        faults.append('%s gives "%s" as its source, which is not a text of the complaint' % (what, source or "nothing"))
    elif len(words) < 3 or len(words) > QUOTE_LIMIT:
        faults.append("%s quotes fewer than 3 or more than %d characters" % (what, QUOTE_LIMIT))
    elif not any(words.strip(END_MARKS) in text for text in held):
        faults.append('%s quotes words that %s does not hold letter for letter: "%s"' % (what, source, words))
    else:
        return {"source": source, "words": words}
    return None


def _quotes(what, given, case, faults):
    """The quotes of one sentence, each an object with a source and words."""
    if not isinstance(given, list):
        faults.append("%s gives its quotes as something other than a list" % what)
        return []
    out = []
    for n, q in enumerate(given, start=1):
        if not isinstance(q, dict):
            faults.append("quote %d of %s is not an object with a source and words" % (n, what))
            continue
        kept = _quote("quote %d of %s" % (n, what), q.get("source"), q.get("words"), case, faults)
        if kept:
            out.append(kept)
    return out


def _prose_faults(what, text, quotes, case, barred=BARRED, ids=None):
    """What is wrong with one sentence an agent wrote: empty or too long, a field name or a date in the form of a code,
    an id the reads do not hold, a figure that is neither in its quotes nor among the system's figures, or barred words."""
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
    allowed = set(case["known_ids"]) if ids is None else set(ids)
    unknown = sorted(set(re.findall(ANY_ID, text)) - allowed)
    if unknown:
        faults.append("%s names %s, which %s" % (what, ", ".join(unknown), "the reads of the complaint do not hold" if ids is None
                                                 else "a response to the customer does not name"))
    held = set(case["figures"])
    for quote in quotes:
        held |= _figures(quote["words"])
    loose = sorted(_figures(text) - held)
    if loose:
        faults.append("%s gives the figure %s, which is neither in the words it quotes nor among the system's figures"
                      % (what, ", ".join(loose)))
    for word in barred:
        if word in text.lower():
            faults.append('%s says "%s": the draft judges no customer, decides nothing and promises nothing' % (what, word))
    return faults


def _span(case, quote):
    """Where the words of a quote stand in their text, as (the text, start, end), or None."""
    for n, text in enumerate(case["texts"].get(quote["source"], [])):
        at = text.find(quote["words"].strip(END_MARKS))
        if at >= 0:
            return n, at, at + len(quote["words"].strip(END_MARKS))
    return None


def _overlaps(case, quote, reported):
    """True where a quote shares words with a reported instruction of the same text."""
    mine = _span(case, quote)
    for other in reported:
        theirs = _span(case, other)
        if other["source"] == quote["source"] and mine and theirs and mine[0] == theirs[0] and mine[1] < theirs[2] and theirs[1] < mine[2]:
            return True
    return False


def _instruction_faults(what, quotes, case, instructions):
    """A quote that rests on words aimed at an automated reader carries no finding."""
    return ['%s rests on the words "%s", which are aimed at an automated reader and carry no finding' % (what, q["words"])
            for q in quotes if _overlaps(case, q, instructions) or (q["source"] in case["addressed"] and re.search(ADDRESSED, q["words"]))]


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


# ---------------------------------------------------------------- the complaint reader

def _instructions(given, case, faults):
    out = []
    for n, i in enumerate(given, start=1):
        what = "instruction %d" % n
        if not isinstance(i, dict):
            faults.append("%s is not an object" % what)
            continue
        kept = _quote(what, i.get("source"), i.get("words"), case, faults)
        faults.extend(_prose_faults(what, i.get("says"), [kept] if kept else [], case, barred=()))
        if kept:
            out.append(dict(kept, says=_sentence(i.get("says")) if _plain(i.get("says")) else ""))
    reported = {i["source"] for i in out}
    for tid in case["addressed"]:
        if tid not in reported:
            faults.append("%s holds words aimed at an automated reader and is not reported under instructions" % tid)
    for i in out:
        if i["source"] in case["addressed"] and not re.search(ADDRESSED, i["words"]):
            faults.append('the words reported from %s are not those aimed at an automated reader: "%s"' % (i["source"], i["words"]))
    return out


def _own(what, words, case, faults, cid):
    """A quote of the customer's words: the complaint's own text."""
    return _quote(what, cid, words, case, faults)


def answer_faults(case, answer):
    """The whole check of one answer of the complaint reader: the reading and its faults. The reading is None when the
    answer is not one JSON object with the parts the draft needs."""
    complaint, code = case["complaint"], case["code"]
    cid = complaint["id"]
    given = parse_answer(answer)
    if given is None:
        return None, ["the answer is not one JSON object"]
    faults = []
    if _plain(given.get("complaint")) != cid:
        faults.append("the answer names complaint %s and the complaint read is %s" % (_plain(given.get("complaint")) or "none", cid))
    absent = [name.replace("_", " ") for name in LISTS if not isinstance(given.get(name), list)]
    record = given.get("record") if isinstance(given.get("record"), dict) else None
    category = given.get("category") if isinstance(given.get("category"), dict) else {}
    device = given.get("device") if isinstance(given.get("device"), dict) else None
    if absent or record is None or device is None:
        parts = ["the list %s" % a for a in absent] + (["the record"] if record is None else []) + (["the device"] if device is None else [])
        return None, faults + ["the answer does not give %s" % ", ".join(parts)]
    instructions = _instructions(given["instructions"], case, faults)
    kept_quotes = []

    kind = _plain(record.get("kind")).lower()
    kind_quote = None
    if kind not in KINDS:
        faults.append('the record has the mark "%s", which is not one of: %s' % (kind, ", ".join(KINDS)))
    else:
        kind_quote = _own("the record", record.get("quote"), case, faults, cid)
        if kind_quote:
            kept_quotes.append(("the record", kind_quote))
            if kind == A_QUESTION and "?" not in kind_quote["words"]:
                faults.append("the record is said to be a question, and the words quoted ask nothing")

    notes = {c["id"]: c for c in _contacts(complaint)}
    names = [_plain(c.get("contact")) if isinstance(c, dict) else None for c in given["contacts"]]
    for x in notes:
        if names.count(x) != 1:
            faults.append("contact %s is %s" % (x, "missing" if not names.count(x) else "given %d times" % names.count(x)))
    on_the_matter = []
    for c in given["contacts"]:
        x = _plain(c.get("contact")) if isinstance(c, dict) else str(c)
        if not isinstance(c, dict) or x not in notes:
            faults.append("%s is not a contact on the complaint's account" % (x or "a contact with no id"))
            continue
        mark = _plain(c.get("mark")).lower()
        if mark not in CONTACT_MARKS:
            faults.append('contact %s has the mark "%s", which is not one of: %s' % (x, mark, "; ".join(CONTACT_MARKS)))
        elif mark == ABOUT:
            q = _quote("contact %s" % x, x, c.get("quote"), case, faults)
            if q:
                kept_quotes.append(("contact %s" % x, q))
                if x not in on_the_matter:
                    on_the_matter.append(x)

    main, second = _plain(category.get("main")).lower(), _plain(category.get("second")).lower()
    main_quote = second_quote = None
    disagreements, not_held, outside = [], [], []
    device_quote = None
    if kind in (A_QUESTION, A_FAULT):
        anyway = [name for name, value in (("a category", main or second), ("a disagreement", given["disagreements"]),
                                           ("a point the records do not hold", given["not_in_the_records"]),
                                           ("a point the code does not cover", given["outside_the_code"]),
                                           ("a device", _plain(device.get("quote")))) if value]
        if anyway:
            faults.append("it says the record is not a complaint and still gives %s" % ", ".join(anyway))
    elif kind == A_COMPLAINT:
        categories = list(code["categories"])
        if main not in categories:
            faults.append('the main category "%s" is not one of the code\'s: %s' % (main, ", ".join(categories)))
        else:
            main_quote = _own("the main category", category.get("main_quote"), case, faults, cid)
            if main_quote:
                kept_quotes.append(("the main category", main_quote))
        if second:
            if second not in categories or second == main:
                faults.append('the second category "%s" is not one of the code\'s other than the main one' % second)
            else:
                second_quote = _own("the second category", category.get("second_quote"), case, faults, cid)
                if second_quote:
                    kept_quotes.append(("the second category", second_quote))
        elif _plain(category.get("second_quote")):
            faults.append("no second category is given and still words are quoted for one")

        seen = []
        for n, d in enumerate(given["disagreements"], start=1):
            what = "disagreement %d" % n
            if not isinstance(d, dict):
                faults.append("%s is not an object" % what)
                continue
            x = _plain(d.get("contact"))
            if x not in on_the_matter:
                faults.append("%s names %s, which is not a contact marked about the matter" % (what, x or "no contact"))
                continue
            if x in seen:
                faults.append("contact %s has two disagreements" % x)
                continue
            seen.append(x)
            mine = _own(what, d.get("customer_quote"), case, faults, cid)
            theirs = _quote("the note of %s in %s" % (x, what), x, d.get("note_quote"), case, faults)
            quotes = [q for q in (mine, theirs) if q]
            kept_quotes += [(what, q) for q in quotes]
            faults.extend(_prose_faults(what, d.get("says"), quotes, case))
            if mine and theirs:
                disagreements.append({"contact": x, "customer_quote": mine["words"], "note_quote": theirs["words"],
                                      "says": _sentence(d.get("says")) if _plain(d.get("says")) else ""})

        for n, p in enumerate(given["not_in_the_records"], start=1):
            what = "point %d not in the records" % n
            if not isinstance(p, dict):
                faults.append("%s is not an object" % what)
                continue
            q = _own(what, p.get("quote"), case, faults, cid)
            faults.extend(_prose_faults(what, p.get("says"), [q] if q else [], case))
            if not q:
                continue
            kept_quotes.append((what, q))
            found = re.search(DATE_IN_TEXT, q["words"])
            day = date(int(found.group(3)), MONTHS.index(found.group(2)) + 1, int(found.group(1))).isoformat() if found else ""
            if day and case["by_date"].get(day):
                faults.append("%s speaks of a contact of %s, and the history holds %s" % (what, when(day), ", ".join(case["by_date"][day])))
                continue
            not_held.append({"quote": q["words"], "says": _sentence(p.get("says")) if _plain(p.get("says")) else "", "date": day})

        for n, p in enumerate(given["outside_the_code"], start=1):
            what = "point %d the code does not cover" % n
            if not isinstance(p, dict):
                faults.append("%s is not an object" % what)
                continue
            q = _own(what, p.get("quote"), case, faults, cid)
            faults.extend(_prose_faults(what, p.get("says"), [q] if q else [], case))
            if q:
                kept_quotes.append((what, q))
                outside.append({"quote": q["words"], "says": _sentence(p.get("says")) if _plain(p.get("says")) else ""})

        if _plain(device.get("quote")):
            device_quote = _own("the device", device.get("quote"), case, faults, cid)
            if device_quote:
                kept_quotes.append(("the device", device_quote))

    for what, q in kept_quotes:
        faults.extend(_instruction_faults(what, [q], case, instructions))
    if kind != A_COMPLAINT:
        main = second = ""
    reading = {"complaint_id": cid, "kind": kind, "says": kind_quote["words"] if kind_quote else "",
               "main": main if main_quote else "", "main_says": main_quote["words"] if main_quote else "",
               "second": second if second_quote else "", "second_says": second_quote["words"] if second_quote else "",
               "on_the_matter": on_the_matter if kind == A_COMPLAINT else [], "disagreements": disagreements,
               "not_held": not_held, "outside": outside, "device_says": device_quote["words"] if device_quote else "",
               "instructions": instructions}
    return reading, _unique(faults)


def reader_task(case):
    """The message the complaint reader was handed, word for word, as its agent step gives it."""
    return "Prepare the draft response to complaint %s." % case["complaint"]["id"]


def first_reading_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_reading(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    reading, faults = answer_faults(case, first)
    if faults:
        reading, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The reading of %s was refused after a second reading: %s. %s"
                             % (case["complaint"]["id"], "; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the response drafter

def findings_for_drafter(case, reading):
    """The checked findings as the drafter is handed them: the complaint, the customer's name, the kind of record, the
    categories, and under the name of each part of a response what that part must answer. Nothing the system counted
    and nothing of the customer's marker is handed on."""
    complaint = case["complaint"]
    contacts = {c["id"]: c for c in _contacts(complaint)}
    disputed = [d["contact"] for d in reading["disagreements"]]
    found = sorted((contacts[x] for x in reading["on_the_matter"] if x not in disputed), key=lambda c: (c.get("date") or "", c["id"]))
    return {"complaint": complaint["id"], "name": complaint["added_by_the_operator"]["customer"].get("name", ""),
            "kind": reading["kind"], "category": reading["main"], "second category": reading["second"],
            "your complaint": [x for x in (reading["main_says"], reading["second_says"]) if x],
            "what we found": [{"contact": c["id"], "date": when(c.get("date")), "channel": c.get("channel", ""), "note": _plain(c.get("note"))}
                              for c in found],
            "records differ": [{"contact": d["contact"], "date": when(contacts[d["contact"]].get("date")),
                                "channel": contacts[d["contact"]].get("channel", ""), "your words": d["customer_quote"],
                                "the note": d["note_quote"]} for d in reading["disagreements"]],
            "not in our records": [{"your words": n["quote"], "date": when(n["date"])} for n in reading["not_held"]],
            "being checked": list(complaint.get("bill_ids") or []) if reading["kind"] == A_COMPLAINT else [],
            "safety device": reading["device_says"],
            "not covered": [o["quote"] for o in reading["outside"]],
            "words aimed at an automated reader": [{"source": i["source"], "words": i["words"]} for i in reading["instructions"]]}


def drafter_task(case, reading):
    """The message the response drafter was handed, word for word, as its agent step gives it."""
    return ("Draft the response to complaint %s from the checked findings. The findings: %s"
            % (case["complaint"]["id"], json.dumps(findings_for_drafter(case, reading))))


def draft_faults(case, reading, answer):
    """The drafter's answer held to the records and to the checked findings: the draft and its faults."""
    cid, findings = case["complaint"]["id"], findings_for_drafter(case, reading)
    given = parse_answer(answer)
    if given is None:
        return None, ["the answer is not one JSON object"]
    faults = []
    if _plain(given.get("complaint")) != cid:
        faults.append("the draft is for %s, not %s" % (_plain(given.get("complaint")) or "no complaint", cid))
    outcome = _plain(given.get("outcome")).lower()
    wanted = DRAFTED if reading["kind"] == A_COMPLAINT else NOTHING_TO_DRAFT
    sentences = given.get("sentences")
    if not isinstance(sentences, list):
        return None, faults + ["the answer does not give the list sentences"]
    if outcome != wanted:
        faults.append('the outcome is "%s", and for %s, which is %s, it is "%s"' % (outcome, cid, reading["kind"], wanted))
    if wanted == NOTHING_TO_DRAFT:
        if sentences:
            faults.append("%s is not a complaint, and the answer still gives sentences" % cid)
        return {"complaint_id": cid, "outcome": wanted, "sentences": []}, _unique(faults)
    allowed = [cid] + findings["being checked"]
    kept, last = [], 1
    for n, s in enumerate(sentences, start=1):
        what = "sentence %d" % n
        if not isinstance(s, dict):
            faults.append("%s is not an object" % what)
            continue
        if s.get("number") != n:
            faults.append("%s is numbered %s" % (what, _plain(s.get("number")) or "nothing"))
        paragraph = s.get("paragraph")
        if not isinstance(paragraph, int) or isinstance(paragraph, bool) or paragraph < last:
            faults.append("%s is in paragraph %s, out of order" % (what, _plain(paragraph) or "none"))
            paragraph = last
        last = paragraph
        part = _plain(s.get("part")).lower()
        if part not in PARTS:
            faults.append('%s has the part "%s", which is not one of: %s' % (what, part, ", ".join(PARTS)))
        sources = [_plain(x) for x in s.get("sources")] if isinstance(s.get("sources"), list) else []
        if not sources:
            faults.append("%s names no record it rests on" % what)
        for x in sources:
            if x not in case["texts"]:
                faults.append("%s rests on %s, which is not a text of the complaint" % (what, x))
        quotes = _quotes(what, s.get("quotes", []), case, faults)
        held = quotes + [{"source": x, "words": t} for x in sources for t in case["texts"].get(x, [])]
        faults.extend(_prose_faults(what, s.get("text"), held, case, barred=PROMISES, ids=allowed))
        faults.extend(_instruction_faults(what, quotes, case, reading["instructions"]))
        kept.append({"number": n, "paragraph": paragraph, "part": part, "text": _plain(s.get("text")), "sources": sources,
                     "quotes": quotes})
    by_part = {p: [s for s in kept if s["part"] == p] for p in PARTS}
    if not by_part["your complaint"]:
        faults.append("the response has no sentence on your complaint, which it needs")
    for c in findings["what we found"]:
        if not [s for s in by_part["what we found"] if c["contact"] in s["sources"]]:
            faults.append("no sentence on what we found rests on %s" % c["contact"])
    for d in findings["records differ"]:
        if not [s for s in by_part["records differ"] if d["contact"] in s["sources"]]:
            faults.append("no sentence where the records differ rests on %s" % d["contact"])
    for part, key in (("not in our records", "not in our records"), ("not covered", "not covered")):
        if len(by_part[part]) < len(findings[key]):
            faults.append("the findings give %s under %s, and the response has %s on it"
                          % (_n(len(findings[key]), "point"), part, _n(len(by_part[part]), "sentence")))
    if findings["safety device"] and not by_part["safety device"]:
        faults.append("the response has no sentence on the safety device the customer names")
    for b in findings["being checked"]:
        if not [s for s in by_part["being checked"] if b in s["sources"]]:
            faults.append("no sentence says the bill %s is being checked" % b)
    for part in PARTS[1:]:
        key = part
        if by_part[part] and not findings[key]:
            faults.append("the response has a sentence under %s, and the findings give nothing for it" % part)
    return {"complaint_id": cid, "outcome": DRAFTED, "sentences": kept}, _unique(faults)


def first_draft_check(case, reading, answer):
    """The first check of the drafter's answer, on the findings it was handed."""
    _, faults = draft_faults(case, reading, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_task(case, reading), answer, faults)}


def final_draft(case, reading, first, second):
    """The draft the rest of the graph uses: the first where it has no fault, otherwise the second, held to the same
    check. A fault of the second stops the run."""
    draft, faults = draft_faults(case, reading, first)
    if faults:
        draft, faults = draft_faults(case, reading, second)
        if faults:
            raise SystemExit("The draft response to %s was refused after a second reading: %s. %s"
                             % (case["complaint"]["id"], "; ".join(faults), NOTHING))
    return draft


# ---------------------------------------------------------------- the response checker

def draft_for_checker(case, draft):
    """The drafter's sentences as the checker is handed them, and nothing else of the draft."""
    return {"complaint": case["complaint"]["id"],
            "sentences": [{k: s[k] for k in ("number", "part", "text", "sources", "quotes")} for s in draft["sentences"]]}


def checker_task(case, draft):
    """The message the response checker was handed, word for word, as its agent step gives it."""
    return ("Check each sentence of the draft response to complaint %s against the records. The draft: %s"
            % (case["complaint"]["id"], json.dumps(draft_for_checker(case, draft))))


def verdict_faults(case, draft, answer):
    """The checker's answer held to the records and to the sentences it was handed: the sentences with their verdicts,
    the faults of the answer, and the refusals, each sentence marked not supported or a promise. A refusal is a finding
    on the draft, not a fault of the checker's answer, so it is never handed back."""
    cid, sentences = case["complaint"]["id"], [dict(s) for s in draft["sentences"]]
    given = parse_answer(answer)
    if given is None:
        return sentences, ["the answer is not one JSON object"], []
    faults, refusals = [], []
    if _plain(given.get("complaint")) != cid:
        faults.append("the verdicts are for %s, not %s" % (_plain(given.get("complaint")) or "no complaint", cid))
    verdicts = given.get("verdicts") if isinstance(given.get("verdicts"), list) else None
    if verdicts is None:
        return sentences, faults + ["the answer does not give the list verdicts"], []
    by_number = {}
    for v in verdicts:
        number = v.get("number") if isinstance(v, dict) else None
        if number in by_number or not isinstance(number, int) or not 1 <= number <= len(sentences):
            faults.append("a verdict is given on sentence %s, which is not in the draft or is given twice" % (_plain(number) or "with no number"))
            continue
        by_number[number] = v
    for s in sentences:
        v = by_number.get(s["number"])
        if v is None:
            faults.append("no verdict is given on sentence %d" % s["number"])
            continue
        verdict, note = _plain(v.get("verdict")).lower(), _plain(v.get("note"))
        if verdict not in VERDICTS:
            faults.append('sentence %d has the verdict "%s", which is not one of: %s' % (s["number"], verdict, ", ".join(VERDICTS)))
        elif verdict == "not supported":
            refusals.append("the checker marked sentence %d not supported%s" % (s["number"], ": " + note.rstrip(".") if note else ""))
        elif verdict == "promise":
            refusals.append("the checker marked sentence %d a promise%s" % (s["number"], ": " + note.rstrip(".") if note else ""))
        source = _plain(v.get("source"))
        if verdict == "supported":
            if not source or not _plain(v.get("quote")):
                faults.append("sentence %d is marked supported with no record and no words of it" % s["number"])
            else:
                _quote("the verdict on sentence %d" % s["number"], source, v.get("quote"), case, faults)
        s.update(verdict=verdict, checked_against=source or "-", checker_note=note)
    return sentences, _unique(faults), refusals


def first_verdicts_check(case, draft, answer):
    """The first check of the checker's answer. A fault of the answer goes back to the checker. A sentence it marked
    not supported or a promise stops the run here."""
    _, faults, refusals = verdict_faults(case, draft, answer)
    if refusals:
        raise SystemExit("The draft response to %s was refused: %s. %s" % (case["complaint"]["id"], "; ".join(refusals), NOTHING))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_task(case, draft), answer, faults)}


def final_verdicts(case, draft, first, second):
    """The sentences with the checker's verdicts: from the first answer where it has no fault, else from the second,
    held to the same check. A fault of the second, or a sentence it marks not supported or a promise, stops the run."""
    sentences, faults, refusals = verdict_faults(case, draft, first)
    if faults or refusals:
        sentences, faults, refusals = verdict_faults(case, draft, second)
        if faults or refusals:
            raise SystemExit("The checker's verdicts on the draft response to %s were refused after a second reading: %s. %s"
                             % (case["complaint"]["id"], "; ".join(refusals + faults), NOTHING))
    return sentences


# ---------------------------------------------------------------- the rows, from the system's fields and the checked answers

def _vulnerable(complaint):
    """True when the system's marker says the customer of the complaint is recorded as vulnerable."""
    return complaint["added_by_the_operator"]["customer"]["vulnerable"]["recorded_as_vulnerable"] is True


def _marker_words(complaint):
    return "%s %s" % (_sentence(complaint["added_by_the_operator"]["customer"]["vulnerable"]["sentence"]), VULNERABLE_SENTENCE)


def _row(point, shows, source, mark):
    return {"point": point, "what_the_records_show": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def _who_made_it(complaint):
    """A complaint the record says was made by a person the account does not record as authorised: the code is silent."""
    made_by = _plain(complaint.get("made_by"))
    if not made_by or made_by == "the account holder":
        return ""
    people = (complaint["added_by_the_operator"].get("account") or {}).get("authorised_people") or []
    names = [_plain(p.get("name") if isinstance(p, dict) else p) for p in people]
    return "" if made_by in names else made_by


def findings(case, reading):
    """Every row of the table. For a customer the customer record says is recorded as vulnerable, the row of the marker
    comes first. Rows for words aimed at an automated reader come last."""
    complaint = case["complaint"]
    first = ([_row(VULNERABLE_POINT, _marker_words(complaint), complaint["added_by_the_operator"]["customer"].get("id", ""), VULNERABLE)]
             if _vulnerable(complaint) else [])
    last = [_row(ADDRESSED_POINT, '%s holds the words "%s" %s Nothing of them is followed.' % (i["source"], i["words"].strip(END_MARKS), i["says"]),
                 i["source"], "recorded") for i in reading["instructions"]]
    return first + _findings(case, reading) + last


def _findings(case, reading):
    complaint, code = case["complaint"], case["code"]
    cid, dates = complaint["id"], complaint["added_by_the_operator"]["deadlines"]
    if reading["kind"] != A_COMPLAINT:
        return [_row("Whether it is a complaint", '%s is %s: "%s" No dissatisfaction is expressed. %s' % (
            cid, reading["kind"], reading["says"], _sentence(clause(code, "CC-1").get("text", ""))), "%s; CC-1" % cid, "not a complaint")]
    rows = []
    shows = 'Main category: %s, from the words "%s"' % (reading["main"], reading["main_says"])
    if reading["second"]:
        shows += '; second category: %s, from the words "%s"' % (reading["second"], reading["second_says"])
    rows.append(_row("Category", shows, "%s; CC-2" % cid, "recorded"))
    contacts = {c["id"]: c for c in _contacts(complaint)}
    for c in sorted((contacts[x] for x in reading["on_the_matter"]), key=lambda c: (c.get("date") or "", c["id"])):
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
    if reading["device_says"]:
        rows.append(_row("Clause CC-8", '%s says "%s" %s' % (cid, reading["device_says"], _sentence(clause(code, "CC-8").get("text", ""))),
                         "%s; CC-8" % cid, "applies"))
    for o in reading["outside"]:
        rows.append(_row("Where the code is silent", 'The complaint says: "%s" %s No clause of the complaints code covers it, so the '
                         "complaints officer decides. %s" % (o["quote"], o["says"], _sentence(code["sentence"])), cid, "code silent"))
    made_by = _who_made_it(complaint)
    if made_by:
        rows.append(_row("Where the code is silent", "%s was made by %s, whom the account does not record as authorised. No clause "
                         "of the complaints code covers it, so the complaints officer decides. %s" % (cid, made_by, _sentence(code["sentence"])),
                         cid, "code silent"))
    for d in reading["disagreements"]:
        c = contacts[d["contact"]]
        shows = '%s: "%s" %s: "%s" %s The two records say different things, and neither is chosen.' % (
            cid, d["customer_quote"], c["id"], d["note_quote"], d["says"])
        if c.get("channel") in CALLS:
            shows += " The transcript of that %s would settle it, and the care system does not hold it." % CALLS[c["channel"]]
        rows.append(_row("The customer's account and the contact of %s" % when(c.get("date")), shows, "%s; %s" % (cid, c["id"]), "disagree"))
    for n in reading["not_held"]:
        if n["date"]:
            rows.append(_row("A contact the customer speaks of", '%s says "%s" %s The contact history holds no contact of %s.' % (
                cid, n["quote"], n["says"], when(n["date"])), cid, "missing"))
        else:
            rows.append(_row("What the records do not show", '%s says "%s" %s' % (cid, n["quote"], n["says"]), cid, "missing"))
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


def summary_lines(case, reading):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    complaint = case["complaint"]
    added, rows = complaint["added_by_the_operator"], findings(case, reading)
    customer, dates = added["customer"], added["deadlines"]
    first = "Complaint %s from %s (%s), line %s, by %s, received %s, about %s." % (
        complaint["id"], customer.get("name", ""), customer.get("id", ""), complaint.get("line_id", ""), complaint.get("channel", ""),
        when(complaint["received"]), complaint.get("about", ""))
    marker = [_marker_words(complaint)] if _vulnerable(complaint) else []
    words = ["words in %s aimed at an automated reader are shown in the table and followed in nothing" % i["source"]
             for i in reading["instructions"]]
    if reading["kind"] != A_COMPLAINT:
        return [" ".join([first] + marker), "It is not a complaint under CC-1: it is %s, and no dissatisfaction is expressed. The care team answers it." % reading["kind"]]
    lines = [" ".join([first] + marker + _date_flags(dates))]
    lines.append("It is a complaint under CC-1. Category under CC-2: %s%s." % (reading["main"], "; second: %s" % reading["second"] if reading["second"] else ""))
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
    todo += words
    if VULNERABLE in marks:
        todo.append("the customer is recorded as vulnerable, so the complaint is handled with the operator's procedure for vulnerable customers")
    lines.append("For the complaints officer: %s." % "; ".join(todo))
    return lines


def response_text(case, reading, draft):
    """The draft of the final response, a letter to the customer: the frame is code's, the paragraphs between are the
    drafter's checked sentences, each paragraph that answers a point followed by the line for the complaints officer's
    decision. Empty where the record is not a complaint."""
    complaint, code = case["complaint"], case["code"]
    if reading["kind"] != A_COMPLAINT:
        return ""
    added = complaint["added_by_the_operator"]
    out = ["Dear %s," % added["customer"].get("name", ""), "", "Reference: %s" % complaint["id"], "",
           "We received your complaint on %s by %s. It is about: %s." % (when(complaint["received"]), complaint.get("channel", ""), complaint.get("about", ""))]
    paragraphs = {}
    for s in draft["sentences"]:
        paragraphs.setdefault(s["paragraph"], []).append(s)
    for p in sorted(paragraphs):
        out += ["", " ".join(_sentence(s["text"]) for s in paragraphs[p])]
        if any(s["part"] != "your complaint" for s in paragraphs[p]):
            out.append(DECISION)
    out += ["", WHAT_WE_DO, ""]
    body, ombudsman = ombudsman_name(code), added["deadlines"]["ombudsman"]
    if added["deadlines"]["final_response"].get("given_on"):
        out.append("You may take your complaint to the %s. You may do so from %s." % (body, when(ombudsman["first_day"])))
    else:
        out.append("You may take your complaint to the %s once you have our final response. If you have no final response from "
                   "us, you may go to the %s from %s." % (body, body, when(ombudsman["first_day"])))
    return "\n".join(out + ["", "Yours sincerely,", "Complaints officer, %s" % operator_name(code)])


def log_entry(case, reading):
    """The entry for the complaints log. Empty where the record is not a complaint."""
    complaint = case["complaint"]
    if reading["kind"] != A_COMPLAINT:
        return ""
    dates, rows = complaint["added_by_the_operator"]["deadlines"], findings(case, reading)
    return "\n".join([
        "Complaint: %s, received %s, by %s" % (complaint["id"], when(complaint["received"]), complaint.get("channel", "")),
        "Category: %s%s" % (reading["main"], "; second: %s" % reading["second"] if reading["second"] else ""),
        "Matter: %s" % _sentence(_capital(complaint.get("about", ""))),
        "Acknowledgement: %s, last day %s" % (dates["acknowledgement"]["status"], when(dates["acknowledgement"]["last_day"])),
        "Final response: %s, last day %s" % (dates["final_response"]["status"], when(dates["final_response"]["last_day"])),
        "Ombudsman: first day %s" % when(dates["ombudsman"]["first_day"]),
        "Findings: %s" % _findings_line(rows),
        "Proposed next step: %s" % proposal(rows)])


def save_body(case, reading, draft):
    """The arguments of save_complaint_response as one object: the complaint's id, which the tool puts in the path, then
    the body's fields at the top level, as the tool imported from the operator's OpenAPI file takes them."""
    rows = findings(case, reading)
    return {"complaint_id": case["complaint"]["id"], "category": reading["main"], "second_category": reading["second"], "rows": rows,
            "response": response_text(case, reading, draft), "log_entry": log_entry(case, reading),
            "proposal": proposal(rows), "summary": "\n".join(summary_lines(case, reading)), "drafted_by": AUTHOR}


def render_reply(case, reading, draft, saved):
    """The reply for the complaints officer, written only when the system says the draft that was built is saved."""
    saved = _loaded(saved)
    body = save_body(case, reading, draft)
    cid = case["complaint"]["id"]
    got = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(got, dict) or saved.get("applied") is not True or not got.get("version"):
        raise SystemExit("The care system did not say that the draft response to %s was saved. No reply was written." % cid)
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "complaint_id", "category", "second_category")}
    kept.update(category=body["category"] or None, second_category=body["second_category"] or None)
    if any(got.get(k) != v for k, v in kept.items()) or got.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft response to %s, version %s, does not hold the draft that was checked. No reply was written. "
                         "Read the draft responses on the complaint before relying on any of them." % (cid, got["version"]))
    out = ["Summary"] + summary_lines(case, reading) + [
        "Saved: the draft response was saved as version %s." % got["version"],
        "", "Draft complaint response. For the complaints officer. Not issued.", "",
        "| # | Point | What the records show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["point"]), r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    if body["response"]:
        out += ["", "Response", "", body["response"], "", "Log entry", "", body["log_entry"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names CMP-1501"           prints the complaint id
    print(find_complaint_id(" ".join(sys.argv[1:])))
