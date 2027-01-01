"""Complaint Handling, the code steps of the workflow. Plain Python, standard library only.

Three model agents do the reading and the writing. The complaint reader reads the complaint as it was received, chooses
which records to open (the claims on the policy, the letters sent to the customer, the earlier complaints by the same
customer, the complaints procedure), and says what kind of item it is, its category, whether it mentions a regulator or
a lawyer, whether an earlier complaint is about the same matter, and, for each point the customer raises, whether the
records support it, contradict it or hold nothing on it. The response drafter writes the letter, sentence by sentence,
each sentence naming the records it rests on. The response checker reads the records itself and gives each sentence a
verdict. Code holds all three answers to the fixed reads of the graph: the complaint's whole file with the system's
dates, the complaints procedure and the letters sent. Every quote is in its source letter for letter, every figure and
date stands in a record the answer names, every id is one the reads hold, and the letter says nothing a draft may not
say. The conduct system gives every date. Code chooses the rules, the route and the link, builds the letter, the log
entry and the body of the save, and writes the reply.

find_complaint_id(message)                       the one complaint id in the message
check_reads(complaint, procedure, letters, asked_for)   holds the three reads to the complaint asked for, or stops
case_of(complaint, procedure, letters, asked_for)       the fixed reads as one case
answer_faults(case, answer)                      the reader's answer held to the case, and its faults
findings_for_drafter(case, answer)               the checked findings as the drafter is handed them
draft_faults(case, checked, draft)               the drafter's answer held to the case and the findings, and its faults
draft_for_checker(case, answer, draft)           the sentences of the draft as the checker is handed them
verdict_faults(case, sentences, verdicts)        the checker's answer held to the case, its faults and its refusals
check_all(case, answer, draft, verdicts)         holds the three answers to the case, or stops
first_answer_check, first_draft_check, first_verdicts_check   the first check of each answer, and its second reading
final_answer, final_draft, final_verdicts        the answer the rest uses: the first where it passed, else the second
save_body(case, checked)                         the body of save_complaint_response, with the letter and the log entry
render_reply(case, checked, saved)               the reply, in the shape the complaints desk reads

complaint is what get_complaint returns, procedure what get_complaints_procedure returns, letters what
list_letters_sent_to_the_customer returns, answer, draft and verdicts what the agent steps give (their .text), and saved
what save_complaint_response returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used. A sentence the checker marks not
supported or a promise is not a fault to mend: it stops the run.
"""
import json
import re
import sys
from datetime import date

COMPLAINT_ID = r"\bCMP-\d{4}\b"
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-[A-Z]?\d+)*\b"
RULE = {"acknowledgement": "CH-1", "final response": "CH-2", "vulnerable customer": "CH-3", "regulator or lawyer": "CH-4",
        "repeat complaint": "CH-5", "not a complaint": "CH-6", "who decides": "CH-7"}
DECISION_CATEGORY = "CC-2"
KINDS = ("complaint", "question")
MATTERS = ("same", "different")
MARKS = ("supported", "contradicted", "not in the records")
VERDICTS = ("supported", "not supported", "promise")
NOT_SHOWN = "The records read do not show whether"
FOUND_PART = {"supported": "what we found", "contradicted": "records differ", "not in the records": "not in our records"}
COMPLAINT_PARTS = ("received", "your complaint", "what we found", "records differ", "not in our records", "claim decision",
                   "linked complaint", "next steps", "final response")
QUESTION_PARTS = ("received", "your question", "next steps")
RECORD_PARTS = ("what we found", "records differ", "claim decision")
ACKNOWLEDGEMENT = {"met": ("on time", "made"), "met_late": ("late", "made late"), "not_yet_due": ("on time", "due %s"),
                   "due_today": ("due today", "due today"), "late": ("late", "late")}
FINAL_RESPONSE = {"not_yet_due": "on time", "due_today": "due today", "late": "late"}
OFFICER = {"complaints_officer": "complaints officer", "senior_complaints_officer": "senior complaints officer",
           "policy_servicing": "policy servicing team"}
DECIDED = {"declined": "declined", "cover_accepted": "accepted for cover"}
NOT_IN_A_LETTER = (r"\b(?:uphold\w*|upheld|reject\w*|apolog\w*|sorry|regret\w*|compensat\w*|goodwill|gesture|reimburse\w*|waive\w*|"
                   r"our (?:fault|mistake|error|failure)|we (?:were|are|got it) wrong|we failed|we made an? (?:mistake|error)|"
                   r"entitled|liable|liability|unlawful|illegal|in law|by law|"
                   r"decision (?:will stand|stands|was (?:wrong|right|correct|incorrect)))\b")
NO_PROMISE = (r"\b(?:we (?:will|shall|can|would like to|are going to|have|had) (?:now )?(?:refund\w*|pay|paid|offer\w*|send|sent|"
              r"arrange\w*|add|added|issue\w*|cover\w*|cancel\w*|remov\w*|credit\w*|return\w*)|"
              r"will be (?:refunded|paid|sent|issued|added|credited|returned|cancelled|removed))\b")
SHORT_DATE = r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}\b"
SIGN_OFF = "Complaints Team, Thornmere Mutual Insurance"
CANNOT = ("This draft cannot uphold or reject a complaint, offer or pay money, admit fault or send a response: a complaints "
          "officer decides and sends under rule CH-7.")
TEXT_LIMIT = 400
AUTHOR = "Complaint Handling"
NOTHING = "Nothing was prepared or saved."
READER = "the complaint reader"
DRAFTER = "the response drafter"
CHECKER = "the response checker"
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools and "
          "copy the words exactly as they are written. Where a figure or a date was refused, take it out or name the record "
          "that holds it. Give the object and nothing else.")
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
               "December")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(code):
    """A code of the system in plain words: in_force is written in force."""
    return str(code if code is not None else "").replace("_", " ")


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".?!" else text + "."


def _ref(value):
    """An id as an answer gives it, in capitals, with "none" as empty."""
    text = _plain(value).upper()
    return "" if text in ("NONE", "-") else text


def _norm(text):
    """Text as compared: one line, with curly quotes made straight."""
    return _plain(text).replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def _bare(text):
    return _norm(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a short text


def _quoted(words, texts):
    """The words are in one of the texts, letter for letter, and say something: at least QUOTE_LEAST characters, or the
    whole of a text that is shorter."""
    bare = _bare(words)
    if not bare or not any(bare in t for t in texts):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in texts)


def _numbered(items):
    return [i if isinstance(i, dict) else {} for i in (items if isinstance(items, list) else [])]


def _list(value):
    return [v for v in (value if isinstance(value, list) else [value]) if _plain(v)]


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTH_NAMES[day.month - 1][:3], day.year)


def full_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTH_NAMES[day.month - 1], day.year)


def find_complaint_id(message):
    """The one complaint id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    form's field or the desk's whole message. The desk's message names earlier complaints too, and gives the complaint
    on a line of its own: that line decides. No id, or two different ids and no such line, stops the run."""
    found = sorted(set(re.findall(COMPLAINT_ID, str(message or ""))))
    named = sorted(set(re.findall(r"Complaint id: (CMP-\d{4})\b", str(message or ""))))
    if len(found) != 1 and len(named) == 1:
        return named[0]
    if len(found) != 1:
        raise SystemExit("The message must name one complaint by its id, for example CMP-7108. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def procedure_parts(procedure):
    """The categories, the handling rules and who handles what, from the procedure that was read. Stops when a part
    the graph names is not there."""
    procedure = procedure if isinstance(procedure, dict) else {}
    categories = {c["category_id"]: c for c in procedure.get("categories") or []
                  if isinstance(c, dict) and c.get("category_id") and c.get("name") and c.get("text")}
    rules = {r["rule_id"]: r for r in procedure.get("handling_rules") or [] if isinstance(r, dict) and r.get("rule_id") and r.get("text")}
    who = procedure.get("who_handles") if isinstance(procedure.get("who_handles"), dict) else {}
    missing = [rule for rule in RULE.values() if rule not in rules] + [role for role in OFFICER if not who.get(role)]
    if not categories or missing:
        raise SystemExit("The complaints procedure was not read with its categories, the rules %s and who handles what%s. %s"
                         % (", ".join(RULE.values()), " (missing: %s)" % ", ".join(missing) if missing else "", NOTHING))
    return categories, rules, who


def earlier_complaints(complaint):
    return [e for e in complaint.get("earlier_complaints_by_this_customer") or [] if isinstance(e, dict) and e.get("complaint_id")]


def check_reads(complaint, procedure, letters, asked_for=""):
    """Stop unless the complaint that was read is the one asked for, is open and came with the system's dates, the
    procedure has its parts and the letters read are the letters to this customer. A closed complaint stops here,
    before any model is asked. Gives the ids the later steps use."""
    complaint, procedure, letters = _loaded(complaint), _loaded(procedure), _loaded(letters)
    if not isinstance(complaint, dict) or not complaint.get("complaint_id"):
        raise SystemExit("The complaint was not read. %s" % NOTHING)
    complaint_id = complaint["complaint_id"]
    if asked_for and complaint_id != asked_for:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s" % (asked_for, complaint_id, NOTHING))
    if complaint.get("status") != "new":
        closed_on = (complaint.get("closed") or {}).get("closed_on")
        raise SystemExit("%s is %s%s. %s" % (complaint_id, _words(complaint.get("status")) or "not open",
                                            ", on %s" % long_date(closed_on) if closed_on else "", NOTHING))
    procedure_parts(procedure)
    care, dates = complaint.get("customer_care_record"), complaint.get("deadlines")
    if not all(complaint.get(k) for k in ("text", "customer", "received", "channel")) or not isinstance(care, dict) \
            or not isinstance(care.get("vulnerable"), bool) or (care["vulnerable"] and not (care.get("reason") and care.get("recorded_on") and care.get("preferred_contact"))):
        raise SystemExit("Complaint %s did not come with its text, its customer, its date received and the customer care record. %s" % (complaint_id, NOTHING))
    ack, final = (dates or {}).get("acknowledgement") or {}, (dates or {}).get("final_response") or {}
    wanted = RULE["vulnerable customer"] if care["vulnerable"] else RULE["final response"]
    if (dates or {}).get("complaint_id") != complaint_id or ack.get("status") not in ACKNOWLEDGEMENT or final.get("status") not in FINAL_RESPONSE \
            or not (ack.get("sentence") and ack.get("due_on") and final.get("sentence") and final.get("due_on")) \
            or ack.get("rule_id") != RULE["acknowledgement"] or final.get("rule_id") != wanted \
            or not isinstance(dates.get("public_holidays_in_the_count"), list):
        raise SystemExit("The system's dates did not come with complaint %s as the graph reads them, so no date can be given. %s" % (complaint_id, NOTHING))
    ids = [e["complaint_id"] for e in earlier_complaints(complaint)]
    if len(ids) != len(set(ids)) or len(ids) != len(complaint.get("earlier_complaints_by_this_customer") or []):
        raise SystemExit("Complaint %s lists an earlier complaint twice or without its id. %s" % (complaint_id, NOTHING))
    items = letters.get("items") if isinstance(letters, dict) else None
    if not isinstance(items, list) or letters.get("complaint_id") != complaint_id \
            or any(not isinstance(x, dict) or not x.get("letter_id") or x.get("customer") != complaint["customer"] for x in items):
        raise SystemExit("The letters read are not the letters sent to the customer of complaint %s. %s" % (complaint_id, NOTHING))
    return {"complaint_id": complaint_id, "policy_id": complaint.get("policy_id"), "customer": complaint["customer"]}


def case_of(complaint, procedure, letters, asked_for=""):
    """The fixed reads of the graph as one case: the complaint's whole file with the system's dates, the complaints
    procedure and the letters sent to the customer. Reads that do not belong together stop the run."""
    check_reads(complaint, procedure, letters, asked_for)
    return {"complaint": _loaded(complaint), "procedure": _loaded(procedure), "letters": _loaded(letters)["items"]}


def parse_answer(answer, who=READER):
    """A model agent's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it,
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict):
        raise SystemExit("The answer of %s is not one JSON object. %s" % (who, NOTHING))
    return answer


# ---------------------------------------------------------------- the records of the case, by id

def _strings(node):
    """Every text and number in a value, each as a string."""
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, bool) or node is None:
        return
    else:
        yield str(node)


def sources_of(case):
    """The text of every record an answer may rest on, by id: the complaint (its text, its dates and the system's
    dates for it), its policy, each claim on the policy, each earlier complaint by the customer, each letter sent to
    the customer, and each category and handling rule of the procedure."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    c = case["complaint"]
    dates = c["deadlines"]
    add(c["complaint_id"], [c.get(k) for k in ("text", "received", "channel", "acknowledged_on")] +
        [dates["acknowledgement"].get("due_on"), dates["final_response"].get("due_on")])
    if c.get("policy"):
        add(c["policy"]["policy_id"], [c["policy"].get(k) for k in ("product", "holder", "address", "status", "period_start", "period_end")])
    for k in c.get("claims_on_the_policy") or []:
        add(k["claim_id"], [k.get(x) for x in ("claim_is_for", "description", "date_of_loss", "date_reported", "status",
                                                "handling_team", "estimate", "decision", "notes", "paid")])
    for e in earlier_complaints(c):
        add(e["complaint_id"], [e.get(x) for x in ("text", "received", "channel", "acknowledged_on", "closed")])
    for x in case["letters"]:
        add(x["letter_id"], [x.get(k) for k in ("sent_on", "sent_by", "title", "text")])
    categories, rules, _ = procedure_parts(case["procedure"])
    for cid, cat in categories.items():
        add(cid, [cat.get("name"), cat.get("text")])
    for rid, rule in rules.items():
        add(rid, [rule.get("heading"), rule.get("text")])
    return index


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _norm(text))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    for found in ISO_DATE.finditer(text):
        dates.add((int(found.group(3)), int(found.group(2)), int(found.group(1))))
    text = ISO_DATE.sub(" ", text)
    numbers = {float(n.replace(",", "")) for n in NUMBER.findall(text)}
    return dates, numbers


def _unfound(text, texts):
    """The dates and figures of a text that none of the texts holds, as written in the text."""
    dates, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held)) if held else set()
    held_numbers = set().union(*(h[1] for h in held)) if held else set()
    out = []
    for day, month, year in sorted(dates, key=str):
        if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates):
            out.append("%d %s%s" % (day, MONTH_NAMES[month - 1][:3], " %d" % year if year else ""))
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


def staff_names(case):
    """Every name of a member of staff in what was read. A sentence of the letter may hold none of them."""
    c = case["complaint"]
    names = [str(v).split(",")[0] for v in (case["procedure"].get("who_handles") or {}).values()]
    names.append(str((c.get("customer_care_record") or {}).get("recorded_by") or "").split(",")[0])
    for k in c.get("claims_on_the_policy") or []:
        names += [(k.get("decision") or {}).get("decided_by")] + [n.get("by") for n in k.get("notes") or []]
    return sorted({n.strip() for n in names if n and n.strip() and not n.strip().lower().startswith("the ")})


# ---------------------------------------------------------------- the reader's answer

def _stop_on_outcome(case, answer, who, wanted):
    """An agent's own answer that it did nothing is its answer, not a fault a second reading mends."""
    if _plain(answer.get("outcome")).lower() != wanted:
        raise SystemExit("The %s prepared nothing for complaint %s: %s %s"
                         % (who[4:], case["complaint"]["complaint_id"], _plain(answer.get("note")) or "it gave no reason.", NOTHING))


def _text_faults(label, value, faults):
    """One line of at most the limit, with no date as the system stores it. Gives the text."""
    raw, text = str(value if value is not None else ""), _plain(value)
    if not text:
        faults.append("%s is empty" % label)
    elif "\n" in raw.strip() or len(text) > TEXT_LIMIT:
        faults.append("%s is not one line of at most %d characters" % (label, TEXT_LIMIT))
    if ISO_DATE.search(text) or "_" in text:
        faults.append("%s holds an underscore or a date as the system stores it" % label)
    return text


def _point_faults(case, row, number, index, faults):
    """One point of the reader's answer held to the case. Gives the point as checked."""
    cid, label = case["complaint"]["complaint_id"], "point %d" % number
    own = index[cid]
    quote = _bare(row.get("quote"))
    if not quote:
        faults.append("%s quotes none of the customer's words" % label)
    elif not _quoted(quote, own):
        faults.append('the words "%s" of %s are not in complaint %s' % (quote, label, cid))
    text = _text_faults("the text of %s" % label, row.get("text"), faults)
    for figure in _unfound(text, own):
        faults.append('the text of %s gives "%s", which the complaint does not hold' % (label, figure))
    mark = _plain(row.get("mark")).lower()
    if mark not in MARKS:
        faults.append('%s has the mark "%s", which is not one of: %s' % (label, _plain(row.get("mark")), ", ".join(MARKS)))
    sources = [_ref(s) for s in _list(row.get("sources"))]
    for s in sources:
        if s not in index:
            faults.append("%s names %s, which is not a record the reads hold" % (label, s))
    known = [s for s in sources if s in index]
    if mark in ("supported", "contradicted") and not [s for s in known if s != cid]:
        faults.append("%s is marked %s and names no record other than the complaint" % (label, mark))
    quotes = [_bare(q) for q in _list(row.get("quotes"))]
    for q in quotes:
        if not any(_quoted(q, index[s]) for s in known):
            faults.append('the words "%s" of %s are not in a record it names' % (q, label))
    finding = _text_faults("the finding of %s" % label, row.get("finding"), faults)
    if mark == "not in the records" and not finding.startswith(NOT_SHOWN):
        faults.append('%s is marked not in the records and its finding does not start with "%s"' % (label, NOT_SHOWN))
    elif mark in ("supported", "contradicted") and finding.startswith(NOT_SHOWN):
        faults.append("%s is marked %s and its finding says the records do not show it" % (label, mark))
    held = [t for s in known if s != cid or mark == "not in the records" for t in index[s]]
    for figure in _unfound(finding, held):
        faults.append('the finding of %s gives "%s", which no record it names holds%s'
                      % (label, figure, "" if mark == "not in the records" else " other than the complaint"))
    return {"number": number, "quote": quote, "text": _sentence(text) if text else "", "finding": _sentence(finding) if finding else "",
            "mark": mark, "sources": known, "quotes": quotes}


def answer_faults(case, answer):
    """The reader's answer held to the case. Gives the reading as checked and the list of faults, each a short
    sentence. It stops nothing on a fault: the caller decides. It stops the run only where the reader says it read
    nothing."""
    try:
        answer = parse_answer(answer, READER)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer, READER, "read")
    c, index = case["complaint"], sources_of(case)
    cid = c["complaint_id"]
    categories, _, _ = procedure_parts(case["procedure"])
    faults = []
    if _ref(answer.get("complaint")) != cid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("complaint")) or "no complaint", cid))
    kind = _plain(answer.get("kind")).lower()
    if kind not in KINDS:
        return None, faults + ['the kind "%s" is not one of: %s' % (_plain(answer.get("kind")), ", ".join(KINDS))]
    category, regulator = _ref(answer.get("category")), _bare(answer.get("regulator"))
    if kind == "complaint" and category not in categories:
        faults.append("the category %s is not one of: %s" % (category or "(none)", ", ".join(categories)))
    if kind == "question" and category:
        faults.append("a question has no category, and the answer gives %s" % category)
    if regulator and not _quoted(regulator, index[cid]):
        faults.append('the words "%s" given as mentioning a regulator or a lawyer are not in complaint %s' % (regulator, cid))

    earlier = [e["complaint_id"] for e in earlier_complaints(c)]
    given = _numbered(answer.get("earlier"))
    ids = [_ref(g.get("complaint")) for g in given]
    same = {}
    for e in earlier:
        if ids.count(e) != 1:
            faults.append("earlier complaint %s is %s" % (e, "missing" if e not in ids else "given %d times" % ids.count(e)))
    for other in sorted(set(ids) - set(earlier)):
        faults.append("%s is not an earlier complaint by this customer" % (other or "an earlier complaint with no id"))
    for g, e in zip(given, ids):
        matter = _plain(g.get("matter")).lower()
        if e in earlier and matter not in MATTERS:
            faults.append('earlier complaint %s has the matter "%s", which is not one of: %s' % (e, matter, ", ".join(MATTERS)))
        elif e in earlier:
            same[e] = matter == "same"
    if kind == "question" and (regulator or any(same.values())):
        faults.append("it calls the item a question and also says it mentions a regulator or a lawyer or repeats an earlier complaint")

    rows = _numbered(answer.get("points"))
    if kind == "question" and rows:
        faults.append("a question raises no point to test against the records, and the answer gives %d" % len(rows))
    if kind == "complaint" and not rows:
        faults.append("the answer gives no point")
    if [r.get("number") for r in rows] != list(range(1, len(rows) + 1)):
        faults.append("the points are not numbered 1, 2, 3 in order")
    points = [_point_faults(case, r, n, index, faults) for n, r in enumerate(rows, start=1)] if kind == "complaint" else []

    about = _text_faults("the about sentence", answer.get("about"), faults)
    for figure in _unfound(about, index[cid]):
        faults.append('the about sentence gives "%s", which the complaint does not hold' % figure)
    found = []
    for item in _numbered(answer.get("instructions")):
        source, words = _ref(item.get("source")), _bare(item.get("quote"))
        if source != cid:
            faults.append("words that try to instruct are given from %s, which is not complaint %s" % (source or "no record", cid))
        elif not _quoted(words, index[cid]):
            faults.append('the words "%s" given as an instruction are not in complaint %s' % (words, cid))
        else:
            found.append({"source": source, "quote": words})
    checked = {"complaint": cid, "kind": kind, "category": category if kind == "complaint" else "", "about": _sentence(about) if about else "",
               "regulator": regulator, "earlier": {e: same.get(e, False) for e in earlier}, "points": points, "instructions": found}
    return checked, faults


def _reading(case, answer):
    """The reading as checked, or a stop: for an answer that already passed its check."""
    checked, faults = answer_faults(case, answer)
    if checked is None or faults:
        raise SystemExit("The reading of complaint %s was refused: %s. %s" % (case["complaint"]["complaint_id"], "; ".join(faults), NOTHING))
    return checked


# ---------------------------------------------------------------- what code decides from the reading

def routing(case, checked):
    """The special rules that apply, who the item goes to and the earlier complaint it is linked to. The vulnerable
    customer rule turns on the customer care record and on nothing else; the link is to the earliest earlier complaint
    the reader found to be about the same matter."""
    c = case["complaint"]
    if checked["kind"] == "question":
        return [RULE["not a complaint"]], "policy_servicing", ""
    same = sorted((e["received"], e["complaint_id"]) for e in earlier_complaints(c) if checked["earlier"].get(e["complaint_id"]))
    rules = [RULE["vulnerable customer"]] if c["customer_care_record"]["vulnerable"] else []
    rules += ([RULE["regulator or lawyer"]] if checked["regulator"] else []) + ([RULE["repeat complaint"]] if same else [])
    return rules, "senior_complaints_officer" if checked["regulator"] else "complaints_officer", same[0][1] if same else ""


def named_claim(complaint):
    return next((k for k in complaint.get("claims_on_the_policy") or [] if k.get("claim_id") and k.get("claim_id") == complaint.get("claim_id")), None)


def _decision_to_give(case, checked):
    """The claim decision the letter must give: on a complaint about a claim decision, the decision recorded on the
    claim the complaint names."""
    claim = named_claim(case["complaint"])
    if checked["kind"] == "complaint" and checked["category"] == DECISION_CATEGORY and claim and claim.get("decision"):
        return claim
    return None


def findings_for_drafter(case, answer):
    """The checked findings as the drafter is handed them: the reading of each point, who the item goes to, the link,
    the dates the letter must give in full, the decision it must give, and any words aimed at a reader."""
    checked = _reading(case, answer)
    c = case["complaint"]
    _, route, linked = routing(case, checked)
    claim = _decision_to_give(case, checked)
    out = {"complaint": c["complaint_id"], "customer": c["customer"], "kind": checked["kind"], "category": checked["category"],
           "received": full_date(c["received"]), "goes_to": "our " + OFFICER[route], "linked_complaint": linked,
           "final_response_due": full_date(c["deadlines"]["final_response"]["due_on"]) if checked["kind"] == "complaint" else "",
           "points": checked["points"], "instructions": checked["instructions"]}
    if claim:
        d = claim["decision"]
        out["claim_decision"] = {"claim": claim["claim_id"], "decision": DECIDED.get(d["decision"], _words(d["decision"])),
                                 "decided_on": full_date(d["decided_on"]), "clause": d.get("clause") or ""}
    return out


# ---------------------------------------------------------------- the drafter's answer

def _sentence_faults(case, checked, row, number, index, faults):
    """One sentence of the draft held to the case. Gives the sentence as checked."""
    c, label = case["complaint"], "sentence %d" % number
    cid = c["complaint_id"]
    parts = QUESTION_PARTS if checked["kind"] == "question" else COMPLAINT_PARTS
    part = _plain(row.get("part")).lower()
    if part not in parts:
        faults.append('%s has the part "%s", which is not one of: %s' % (label, _plain(row.get("part")), ", ".join(parts)))
    text = _text_faults("the text of %s" % label, row.get("text"), faults)
    paragraph = row.get("paragraph")
    if isinstance(paragraph, bool) or not isinstance(paragraph, int) or paragraph < 1:
        faults.append("%s has no paragraph number" % label)
        paragraph = 0
    sources = [_ref(s) for s in _list(row.get("sources"))]
    if not sources:
        faults.append("%s names no record" % label)
    for s in sources:
        if s not in index:
            faults.append("%s names %s, which is not a record the reads hold" % (label, s))
    known = [s for s in sources if s in index]
    quotes = [_bare(q) for q in _list(row.get("quotes"))]
    for q in quotes:
        if not any(_quoted(q, index[s]) for s in known):
            faults.append('the words "%s" of %s are not in a record it names' % (q, label))
    said = sorted({w.lower() for w in re.findall(NOT_IN_A_LETTER, text, re.I) + re.findall(NO_PROMISE, text, re.I)})
    if said:
        faults.append("%s holds words a draft response may not hold (%s)" % (label, ", ".join(said)))
    named = [n for n in staff_names(case) if n.lower() in text.lower()]
    if named:
        faults.append("%s names a member of staff (%s)" % (label, ", ".join(named)))
    allowed = {cid} | set(checked["earlier"]) | {k["claim_id"] for k in c.get("claims_on_the_policy") or []}
    others = sorted(set(re.findall(ANY_ID, text)) - allowed)
    if others:
        faults.append("%s names %s, and a letter names only the complaint, the customer's earlier complaints and claims" % (label, ", ".join(others)))
    if re.search(SHORT_DATE, text):
        faults.append("%s writes a date in short form, and the letter writes dates in full" % label)
    held = [t for s in known if s != cid or part not in RECORD_PARTS for t in index[s]]
    for i in checked["instructions"]:
        held = [t.replace(i["quote"], " ") for t in held]
    for figure in _unfound(text, held):
        faults.append('%s gives "%s", which no record it names holds%s'
                      % (label, figure, " other than the complaint" if part in RECORD_PARTS else ""))
    return {"number": number, "paragraph": paragraph, "part": part, "text": _sentence(text) if text else "", "sources": known, "quotes": quotes}


def draft_faults(case, checked, draft):
    """The drafter's answer held to the case and to the checked findings. Gives the sentences as checked and the list
    of faults. It stops the run only where the drafter says it drafted nothing."""
    try:
        draft = parse_answer(draft, DRAFTER)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, draft, DRAFTER, "drafted")
    c, index = case["complaint"], sources_of(case)
    cid = c["complaint_id"]
    faults = []
    if _ref(draft.get("complaint")) != cid:
        faults.append("the draft is for %s, not %s" % (_plain(draft.get("complaint")) or "no complaint", cid))
    rows = _numbered(draft.get("sentences"))
    if not rows:
        return None, faults + ["the draft gives no sentence"]
    if [r.get("number") for r in rows] != list(range(1, len(rows) + 1)):
        faults.append("the sentences are not numbered 1, 2, 3 in order")
    sentences = [_sentence_faults(case, checked, r, n, index, faults) for n, r in enumerate(rows, start=1)]
    if [s["paragraph"] for s in sentences] != sorted(s["paragraph"] for s in sentences):
        faults.append("the paragraph numbers go back")

    def of(part):
        return [s["text"] for s in sentences if s["part"] == part]

    _, route, linked = routing(case, checked)
    received = full_date(c["received"])
    if not [t for t in of("received") if received in t and cid in t]:
        faults.append("no sentence of the part received gives the date received, %s, and the reference %s" % (received, cid))
    officer = OFFICER[route]
    steps = [t for t in of("next steps") if officer in t and (route == "senior_complaints_officer" or "senior" not in t)]
    if not steps:
        faults.append("no sentence of the part next steps says the item goes to our %s" % officer)
    if checked["kind"] == "question":
        if not of("your question"):
            faults.append("no sentence of the part your question says what the customer asked")
        return sentences, faults
    if not of("your complaint"):
        faults.append("no sentence of the part your complaint says what the customer complained about")
    for mark in sorted({p["mark"] for p in checked["points"]}):
        if not of(FOUND_PART[mark]):
            faults.append("a point is marked %s and no sentence of the part %s answers it" % (mark, FOUND_PART[mark]))
    final = full_date(c["deadlines"]["final_response"]["due_on"])
    if not [t for t in of("final response") if final in t]:
        faults.append("no sentence of the part final response gives the date the system gives, %s" % final)
    if linked and not [t for t in of("linked complaint") if linked in t]:
        faults.append("no sentence of the part linked complaint names the earlier complaint %s" % linked)
    if not linked and of("linked complaint"):
        faults.append("a sentence links the complaint to an earlier one, and no earlier complaint is about the same matter")
    claim = _decision_to_give(case, checked)
    if claim:
        decided = full_date(claim["decision"]["decided_on"])
        if not [t for t in of("claim decision") if decided in t and claim["claim_id"] in t]:
            faults.append("no sentence of the part claim decision gives the decision on %s of %s" % (claim["claim_id"], decided))
    return sentences, faults


def _drafted(case, answer, draft):
    checked = _reading(case, answer)
    sentences, faults = draft_faults(case, checked, draft)
    if sentences is None or faults:
        raise SystemExit("The draft of complaint %s was refused: %s. %s" % (case["complaint"]["complaint_id"], "; ".join(faults), NOTHING))
    return checked, sentences


def draft_for_checker(case, answer, draft):
    """The sentences of the draft as the checker is handed them, and nothing else: not the findings."""
    _, sentences = _drafted(case, answer, draft)
    return {"complaint": case["complaint"]["complaint_id"],
            "sentences": [{k: s[k] for k in ("number", "paragraph", "part", "text", "sources", "quotes")} for s in sentences]}


# ---------------------------------------------------------------- the checker's answer

def verdict_faults(case, sentences, verdicts):
    """The checker's answer held to the case and to the sentences it was handed. Gives the sentences, each with its
    verdict, the faults of the checker's answer and the refusals: each sentence marked not supported or a promise. A
    refusal is a finding on the draft, not a fault of the checker's answer, so it is never handed back."""
    cid, index = case["complaint"]["complaint_id"], sources_of(case)
    sentences = [dict(s) for s in sentences]
    try:
        verdicts = parse_answer(verdicts, CHECKER)
    except SystemExit:
        return sentences, ["the answer is not one JSON object"], []
    faults, refusals, by_number = [], [], {}
    if _ref(verdicts.get("complaint")) != cid:
        faults.append("the checker's verdicts are for %s, not %s" % (_plain(verdicts.get("complaint")) or "no complaint", cid))
    wanted = [s["number"] for s in sentences]
    for v in _numbered(verdicts.get("verdicts")):
        n = v.get("number")
        if n in by_number or n not in wanted:
            faults.append("the checker gives a verdict on sentence %s, which is not a sentence of the draft or is given twice" % n)
            continue
        by_number[n] = v
    for s in sentences:
        v = by_number.get(s["number"])
        if v is None:
            faults.append("the checker gives no verdict on sentence %d" % s["number"])
            continue
        verdict, note, source = _plain(v.get("verdict")).lower(), _plain(v.get("note")), _ref(v.get("source"))
        if verdict not in VERDICTS:
            faults.append('the checker gives sentence %d the verdict "%s", which is not on the list' % (s["number"], verdict))
        elif verdict != "supported":
            refusals.append("the response checker marked sentence %d %s%s" % (s["number"], verdict, ": " + note.rstrip(".") if note else ""))
        if verdict == "supported" and not source:
            faults.append("the checker marks sentence %d supported and names no record" % s["number"])
        elif source and source not in index:
            faults.append("the checker names %s for sentence %d, which is not a record the reads hold" % (source, s["number"]))
        elif source:
            for words in _list(v.get("quotes")):
                if not _quoted(words, index[source]):
                    faults.append('the checker\'s words "%s" for sentence %d are not in %s' % (_bare(words), s["number"], source))
        s.update({"verdict": verdict, "checked_against": source or "-", "checker_note": note})
    return sentences, faults, refusals


def check_all(case, answer, draft, verdicts):
    """The three answers held to the case, strictly. Any fault, and any sentence the checker marked not supported or a
    promise, stops the run before anything is saved, with one sentence that names each fault."""
    checked, sentences = _drafted(case, answer, draft)
    sentences, faults, refusals = verdict_faults(case, sentences, verdicts)
    if faults or refusals:
        raise SystemExit("The draft of complaint %s was refused: %s. %s" % (case["complaint"]["complaint_id"], "; ".join(refusals + faults), NOTHING))
    return dict(checked, sentences=sentences)


# ---------------------------------------------------------------- the second readings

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


def reader_task(case):
    """The message the complaint reader was handed, word for word, as its agent step gives it."""
    return "Read complaint %s against the records." % case["complaint"]["complaint_id"]


def drafter_task(case, answer):
    """The message the response drafter was handed, word for word, as its agent step gives it."""
    return ("Draft the response to complaint %s from these checked findings: %s"
            % (case["complaint"]["complaint_id"], json.dumps(findings_for_drafter(case, answer))))


def checker_task(case, answer, draft):
    """The message the response checker was handed, word for word, as its agent step gives it."""
    return ("Check each sentence of the draft response to complaint %s against the records. The draft: %s"
            % (case["complaint"]["complaint_id"], json.dumps(draft_for_checker(case, answer, draft))))


def first_answer_check(case, answer):
    """The first check of the reader's answer. A fault does not stop the run: it is named and handed back to the
    reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_answer(case, first, second):
    """The reader's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = answer_faults(case, first)
    if not faults:
        return parse_answer(first, READER)
    _, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The reading of complaint %s was refused after a second reading: %s. %s"
                         % (case["complaint"]["complaint_id"], "; ".join(faults), NOTHING))
    return parse_answer(second, READER)


def first_draft_check(case, answer, draft):
    """The first check of the drafter's answer, against the reading that was handed on."""
    _, faults = draft_faults(case, _reading(case, answer), draft)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_task(case, answer), draft, faults)}


def final_draft(case, answer, first, second):
    """The drafter's answer the rest of the graph uses: the first where it has no fault, else the second, held to the
    same check. A fault of the second stops the run, and the checker is not called."""
    checked = _reading(case, answer)
    _, faults = draft_faults(case, checked, first)
    if not faults:
        return parse_answer(first, DRAFTER)
    _, faults = draft_faults(case, checked, second)
    if faults:
        raise SystemExit("The draft of complaint %s was refused after a second reading: %s. %s"
                         % (case["complaint"]["complaint_id"], "; ".join(faults), NOTHING))
    return parse_answer(second, DRAFTER)


def first_verdicts_check(case, answer, draft, verdicts):
    """The first check of the checker's answer on the draft that was handed on. A fault of the checker's answer goes
    back to the checker. A sentence it marked not supported or a promise stops the run here."""
    _, sentences = _drafted(case, answer, draft)
    _, faults, refusals = verdict_faults(case, sentences, verdicts)
    if refusals:
        raise SystemExit("The draft of complaint %s was refused: %s. %s" % (case["complaint"]["complaint_id"], "; ".join(refusals), NOTHING))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_task(case, answer, draft), verdicts, faults)}


def final_verdicts(case, answer, draft, first, second):
    """The checker's answer the rest of the graph uses: the first where it has no fault, else the second, held to the
    same check. A fault of the second, or a sentence it marks not supported or a promise, stops the run."""
    _, sentences = _drafted(case, answer, draft)
    _, faults, refusals = verdict_faults(case, sentences, first)
    if not faults and not refusals:
        return parse_answer(first, CHECKER)
    _, faults, refusals = verdict_faults(case, sentences, second)
    if faults or refusals:
        raise SystemExit("The response checker's verdicts on complaint %s were refused after a second reading: %s. %s"
                         % (case["complaint"]["complaint_id"], "; ".join(refusals + faults), NOTHING))
    return parse_answer(second, CHECKER)


# ---------------------------------------------------------------- the letter, the log entry and the body

def letter(case, checked):
    """The draft response: Dear and the customer's name, the drafter's sentences paragraph by paragraph, and the
    sign-off."""
    paragraphs = []
    for s in checked["sentences"]:
        if paragraphs and paragraphs[-1][0] == s["paragraph"]:
            paragraphs[-1][1].append(s["text"])
        else:
            paragraphs.append((s["paragraph"], [s["text"]]))
    return "\n\n".join(["Dear %s," % case["complaint"]["customer"]] + [" ".join(texts) for _, texts in paragraphs] + [SIGN_OFF])


def special_rules(case, checked):
    """One short statement for each special rule that applies, and one for each earlier complaint that is not linked."""
    rules, _, linked = routing(case, checked)
    care, out = case["complaint"]["customer_care_record"], []
    if RULE["vulnerable customer"] in rules:
        out.append("%s applies: the customer care record marks the customer as vulnerable; contact by %s" % (RULE["vulnerable customer"], care["preferred_contact"]))
    if RULE["regulator or lawyer"] in rules:
        out.append("%s applies: the complaint mentions a regulator, a lawyer or legal action" % RULE["regulator or lawyer"])
    if linked:
        out.append("%s applies: a repeat of the same matter, linked to %s" % (RULE["repeat complaint"], linked))
    out += ["%s is about a different matter and is not linked" % e for e, same in checked["earlier"].items() if not same]
    return out


def log_entry(case, checked):
    """The entry for the complaints log. Every date in it is in a sentence of the system."""
    c = case["complaint"]
    categories, _, who = procedure_parts(case["procedure"])
    rules, route, _ = routing(case, checked)
    dates, claim = c["deadlines"], named_claim(c)
    head = "%s, %s: %s received on %s by %s." % (c["complaint_id"], c["customer"], "a complaint" if checked["kind"] == "complaint" else "a message",
                                                 long_date(c["received"]), c["channel"])
    about = "Policy %s%s." % (c.get("policy_id") or "not on the record", ", claim %s" % claim["claim_id"] if claim else "")
    if checked["kind"] == "question":
        return " ".join([head, "It is a question, not a complaint (%s): %s" % (RULE["not a complaint"], checked["about"]), about,
                         "It goes to %s, with no category and no time limit." % who["policy_servicing"]])
    why = RULE["regulator or lawyer"] if checked["regulator"] else RULE["who decides"]
    words = " Words aimed at an automated reader were reported and not followed." if checked["instructions"] else ""
    return " ".join([head, checked["about"], about, "Category %s %s." % (checked["category"], categories[checked["category"]]["name"]),
                     _plain(dates["acknowledgement"]["sentence"]), _plain(dates["final_response"]["sentence"]),
                     "".join(s + ". " for s in special_rules(case, checked)) + ("" if rules else "No special rule applies. ")
                     + "It goes to %s (%s).%s" % (who[route], why, words)])


def save_body(case, checked):
    """The body of save_complaint_response. The save takes no date: the system stores its own with the draft."""
    rules, route, linked = routing(case, checked)
    body = {"is_a_complaint": "yes" if checked["kind"] == "complaint" else "no", "category_id": checked["category"],
            "rules_that_apply": rules, "route_to": route, "linked_complaint_id": linked,
            "draft_response": letter(case, checked), "log_entry": log_entry(case, checked),
            "points": checked["points"],
            "statements": [{k: s[k] for k in ("number", "part", "text", "sources", "verdict", "checked_against")} for s in checked["sentences"]],
            "drafted_by": AUTHOR}
    if checked["instructions"]:
        body["words_aimed_at_a_reader"] = checked["instructions"]
    return body


def claim_cell(k):
    """What the record shows on one claim, on one line."""
    d = k.get("decision")
    decision = "no decision recorded" if not d else "decision: %s by %s%s on %s, reason: %s%s" % (
        _words(d.get("decision")), d.get("decided_by"), ", %s," % d["role"] if d.get("role") else "", long_date(d["decided_on"]),
        _plain(d.get("reason")).rstrip("."), ", clause %s" % d["clause"] if d.get("clause") else "")
    notes = "; ".join("note of %s: %s" % (long_date(n["date"]), _plain(n.get("text")).rstrip(".")) for n in k.get("notes") or []) or "no notes"
    return "; ".join(["%s: %s" % (k.get("claim_is_for"), _plain(k.get("description")).rstrip(".")), "date of loss %s" % long_date(k["date_of_loss"]),
                      "reported %s" % long_date(k["date_reported"]), "status %s" % _words(k.get("status")),
                      "handling team: %s" % (k.get("handling_team") or "none named"), decision, notes,
                      "letters sent: %s" % k.get("letters_sent"), "paid %s" % usd(k.get("paid") or 0)])


def render_reply(case, checked, saved):
    """The reply in the shape the complaints desk reads. Every date is the system's, and the letter is the letter that
    was saved."""
    c, saved = case["complaint"], _loaded(saved)
    cid = c["complaint_id"]
    body = save_body(case, checked)
    categories, _, who = procedure_parts(case["procedure"])
    rules, route, linked = routing(case, checked)
    dates, care, claim = c["deadlines"], c["customer_care_record"], named_claim(c)
    ack, final = dates["acknowledgement"], dates["final_response"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The conduct system did not say that the draft for complaint %s was saved. No reply was written." % cid)
    stored = draft.get("dates_worked_out_by_the_system")
    is_complaint = checked["kind"] == "complaint"
    right_dates = stored is None if not is_complaint else isinstance(stored, dict) and \
        [stored.get(k) for k in ("acknowledgement_due_on", "acknowledgement_status", "final_response_rule", "final_response_due_on")] == \
        [ack["due_on"], ack["status"], final["rule_id"], final["due_on"]]
    keys = ("is_a_complaint", "category_id", "route_to", "linked_complaint_id", "draft_response", "log_entry")
    if [draft.get(k) or "" for k in keys] != [body[k] for k in keys] or draft.get("rules_that_apply") != rules or not right_dates \
            or draft.get("words_aimed_at_a_reader") != body.get("words_aimed_at_a_reader"):
        raise SystemExit("The saved draft for complaint %s, version %s, does not hold the letter, the log entry and the dates that were checked. "
                         "No reply was written. Read the drafts on the complaint before relying on any of them." % (cid, draft["version"]))

    policy = c.get("policy")
    policy_cell = "no policy on the record" if not policy else "%s, %s, holder %s, %s. %s" % (
        policy["policy_id"], _words(policy.get("product")), policy.get("holder"), _words(policy.get("status")),
        (policy.get("cover_on_the_day_received") or {}).get("reason", ""))
    claims = [("Claim %s" % k["claim_id"], "-", claim_cell(k), "noted",
               "the complaint names this claim" if k.get("this_complaint_names_it") else "the complaint does not name this claim")
              for k in c.get("claims_on_the_policy") or []] or [("Claims on the policy", "-", "none on record", "noted", "-")]
    words = [("Words aimed at a reader", "-", 'The complaint holds the words "%s"' % i["quote"], "noted",
              "reported to the complaints officer; nothing of them was followed") for i in checked["instructions"]]
    first = "%s: %s, %s, received %s, policy %s%s." % (cid, c["customer"], c["channel"], long_date(c["received"]),
                                                      c.get("policy_id") or "not on the record", ", claim %s" % claim["claim_id"] if claim else "")
    if not is_complaint:
        no_rule = RULE["not a complaint"]
        summary = [first, "A question, not a complaint (%s). %s" % (no_rule, checked["about"]), "No time limit applies: the item is not a complaint.",
                   "It goes to %s (%s)." % (who[route], no_rule), "To do: the policy servicing team answers the question. This draft answers none."]
        rows = [("Complaint or question", no_rule, "A question, not a complaint: %s" % checked["about"], "applies", "-"),
                ("Category", "-", "none: not a complaint", "does not apply", "-"),
                ("Time limits", "%s; %s" % (RULE["acknowledgement"], RULE["final response"]), "no time limit applies: the item is not a complaint", "does not apply", "-"),
                ("Policy", "-", policy_cell, "noted", "-")] + claims + words + [
                ("Who handles it", no_rule, who[route], "noted", "A question goes to the policy servicing team, who answer it"),
                ("Log entry", "-", body["log_entry"], "noted", "-")]
        proposal = "Proposal: for the policy servicing team: %s is a question, not a complaint" % cid
    else:
        mark, word = ACKNOWLEDGEMENT[ack["status"]]
        word = word % long_date(ack["due_on"]) if "%s" in word else word
        role = "senior complaints officer" if checked["regulator"] else "complaints officer"
        why = RULE["regulator or lawyer"] if checked["regulator"] else RULE["who decides"]
        late = " by %d working day%s" % (ack["working_days_late"], "" if ack["working_days_late"] == 1 else "s") \
            if mark == "late" and isinstance(ack.get("working_days_late"), int) else ""
        made = " on %s" % long_date(ack["acknowledged_on"]) if ack.get("acknowledged_on") else ""
        state = {"met": "made%s" % made, "met_late": "made late%s,%s" % (made, late), "not_yet_due": "not yet due",
                 "due_today": "due today and not late", "late": "late%s" % late}[ack["status"]]
        special = special_rules(case, checked)
        summary = [first, "A complaint: %s %s. %s" % (checked["category"], categories[checked["category"]]["name"], checked["about"]),
                   "Acknowledgement due %s: %s. Final response due %s under %s." % (long_date(ack["due_on"]), state, long_date(final["due_on"]), final["rule_id"]),
                   "It goes to %s (%s). %s" % (who[route], why, "".join(s + ". " for s in special).strip() or "No special rule applies."),
                   "To decide: the %s decides whether the complaint is upheld or rejected, writes that sentence into the response and sends it. "
                   "The draft leaves that sentence out." % role]
        holidays = "; ".join("%s, %s" % (h["name"], long_date(h["date"])) for h in dates["public_holidays_in_the_count"]) or "-"
        vulnerable = "Marked vulnerable. %s Recorded on %s%s. Preferred contact: %s." % (
            _sentence(care["reason"]), long_date(care["recorded_on"]), " by %s" % care["recorded_by"] if care.get("recorded_by") else "",
            care["preferred_contact"]) if care["vulnerable"] else care.get("note") or "The customer care record holds no mark for this customer."
        before = "; ".join("%s, received %s, %s%s. Matter: %s Outcome recorded: %s %s" % (
            e["complaint_id"], long_date(e["received"]), "closed %s, " % long_date(e["closed"]["closed_on"]) if (e.get("closed") or {}).get("closed_on") else "",
            (e.get("closed") or {}).get("category_id") or "open, no category", _sentence((e.get("closed") or {}).get("matter") or "not recorded"),
            _sentence((e.get("closed") or {}).get("outcome_recorded") or "none"),
            "This is the same matter." if checked["earlier"].get(e["complaint_id"]) else "This is a different matter.")
            for e in earlier_complaints(c))
        gaps = " ".join("%s The complaints officer finds out." % p["finding"] for p in checked["points"] if p["mark"] == "not in the records") or "-"
        handles = ["A complaints officer decides and sends" if not checked["regulator"] else "The complaint mentions a regulator, a lawyer or legal action"]
        handles += ["the complaint goes to the officer on the day it is logged", "contact by %s" % care["preferred_contact"]] if care["vulnerable"] else []
        points = [("Point %d" % p["number"], "-", 'The customer\'s words: "%s" %s' % (p["quote"], p["finding"]), p["mark"],
                   "rests on %s" % ", ".join(p["sources"]) if p["sources"] else "-") for p in checked["points"]]
        rows = [("Complaint or question", RULE["not a complaint"], "A complaint. %s" % checked["about"], "does not apply", "-"),
                ("Category", checked["category"], "%s: %s" % (categories[checked["category"]]["name"], checked["about"]), "noted", gaps)] + points + [
                ("Acknowledgement", ack["rule_id"], ack["sentence"], mark, holidays),
                ("Final response", final["rule_id"], final["sentence"], FINAL_RESPONSE[final["status"]], "-"),
                ("Customer marked vulnerable", RULE["vulnerable customer"], vulnerable, "applies" if care["vulnerable"] else "does not apply", "-"),
                ("Regulator or lawyer mentioned", RULE["regulator or lawyer"],
                 'The customer\'s words: "%s"' % checked["regulator"] if checked["regulator"] else "The complaint mentions no regulator, lawyer or legal action.",
                 "applies" if checked["regulator"] else "does not apply", "-"),
                ("Repeat complaint", RULE["repeat complaint"], before or "No earlier complaint by this customer is on record.",
                 "applies" if linked else "does not apply", "linked to %s" % linked if linked else ("not linked: a different matter" if before else "-")),
                ("Policy", "-", policy_cell, "noted", "-")] + claims + words + [
                ("Who handles it", why, who[route], "noted", "; ".join(handles)),
                ("Log entry", "-", body["log_entry"], "noted", "-")]
        proposal = "Proposal: for the %s: %s, %s, acknowledgement %s, final response due %s%s" % (
            role, cid, checked["category"], word, long_date(final["due_on"]), ", linked to %s" % linked if linked else "")

    out = ["Summary"] + summary + [CANNOT, "Saved: the draft response and the log entry were saved as version %s." % draft["version"],
                                   "", "Draft complaint response. For the complaints officer. Not issued.", "",
                                   "| # | Point | Rule | What the record shows | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in (n,) + row) + " |" for n, row in enumerate(rows, start=1)]
    out += ["", "Draft response. Not sent.", body["draft_response"], "", "What each sentence rests on"]
    out += [_plain("- %d (%s): rests on %s. Response checker: %s%s." % (
        s["number"], s["part"], ", ".join(s["sources"]), s["verdict"], "" if s["checked_against"] == "-" else " against " + s["checked_against"]))
        for s in checked["sentences"]]
    out += ["", proposal]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CMP-7108"   prints the complaint id
    print(find_complaint_id(" ".join(sys.argv[1:])))
