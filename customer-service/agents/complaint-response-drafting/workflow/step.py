"""Complaint Response Drafting, the code steps of the workflow. Plain Python, standard library only.

Three model agents do the reading, the writing and the checking. The complaint reader reads the customer's letter, quotes
each point it raises, looks up the records for each point with tools it chooses, and marks each point found or nothing
found. The response drafter writes the final response sentence by sentence, each sentence with the records it rests on
and the words it quotes. The response checker reads the letter and the records itself and marks each sentence
supported, not supported, or a promise no record makes. Code holds all three to the fixed read of the complaint made
earlier in the graph: every quote is in the letter or the record it names, letter for letter; every record named is one
the read holds, or is marked as not held; every date and figure stands in a source; the remedy is the one the register
logs; each point raised has a sentence; no sentence names a member of staff, gives blame or a remedy, or is marked not
supported or a promise. Any fault stops the run before the save. Code then writes the frame of the response (the
complaint and the date received, the remedy at the logged amount, the referral wording of KB-31 word for word and the
sign-off), the rows (the support system's own, with one row for each point), the summary and the proposal the system's
rules give. After the save it writes the reply the approver reads, and lets only a response ready to approve go on.

find_complaint_id(message)               the one complaint id in the message
checked_case(case, asked_for)            holds the read to the complaint asked for and to the parts the checks use
parse_answer(answer, who)                a model agent's answer as a dict
check_reading(case, reading)             holds the reader's points and remedy to the letter and the records, or stops
draft_for_checker(case, draft)           the drafter's sentences as the checker is handed them, or stops
check_draft(case, reading, draft, v)     holds the drafter's sentences and the checker's verdicts, or stops
save_body(case, reading, checked)        the arguments of save_complaint_response
render_reply(case, body, saved)          what the approver reads at the approval step
approval_body(case, body, saved)         the approver and the version, for the send after an approval, or a stop

case is what get_complaint_response returns; reading, draft and v what the three agent steps give (their .text); body
what save_body gives and saved what save_complaint_response returns. A function that cannot go on stops with plain
sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

COMPLAINT_ID = r"\bCMP-\d{4}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
RECORD_ID = r"^[A-Z]{2,4}-\d+$"
AUTHOR = "Complaint Response Drafting"
NOTHING = "Nothing was drafted or saved."
MARKS = ("met", "not met", "listed", "found", "nothing found", "within", "above the limit", "does not apply",
         "control point", "disagree", "rules silent")
POINT_MARKS = ("found", "nothing found")
READY = "for the complaints handler: response ready to approve"
OVERDUE = "for the complaints handler: overdue, response ready to approve"
ABOVE = "for the customer service lead: the remedy is above the handler's limit"
ORDER = ((("rules silent",), "for the complaints handler, the rules do not cover it"),
         (("disagree",), "for the complaints handler, the records disagree"),
         (("control point",), "for the complaints handler, a control point first"),
         (("above the limit",), ABOVE))
TO_APPROVE = (READY, OVERDUE, ABOVE)   # the three proposals a final response is approved under
LEAD = "EMP-3043"   # the customer service lead, who approves a remedy above the handler's limit
SETTLE = ("control point", "disagree", "rules silent")   # marks a person settles before the response is approved
HEADING = "Draft complaint response. For the complaints handler. Not sent."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
SENTENCE_COLUMNS = "| # | Sentence of the final response | Answers | Rests on | Words quoted | Checker |"
SENTENCE_RULE_LINE = "|---|---|---|---|---|---|"
RESPONSE_HEADING = "Final response"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."
PARTS = ("point", "apology", "closing")
VERDICTS = ("supported", "not supported", "promise")
SENTENCE_LIMIT = 400
NOT_IN_A_RESPONSE = (r"\b(?:fault\w*|blam\w*|negligen\w*|liab\w*|legal\w*|solicitor\w*|lawyer\w*|court\w*|tribunal\w*|"
                     r"compensat\w*|refund\w*|credit\w*|goodwill|reimburs\w*|disciplin\w*|dismiss\w*|rude\w*|careless\w*|"
                     r"lazy|incompeten\w*|dishonest\w*|lied|lying|liar|uphold\w*|upheld|reject\w*)\b")
SIGN_OFF = "Customer service, Tarnwell Group."
END_MARKS = " .,;:!?\"'“”‘’"
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
TIME = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
RECORD_LISTS = ("orders", "tickets", "calls", "chats", "emails", "refund_requests")
READ_KEYS = ("id", "ticket_id", "customer_id", "received_at", "handler_id", "letter_id", "remedy", "letter", "ticket",
             "customer_records", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "proposal_the_rules_give", "referral_wording", "final_response_due", "dates", "approver",
               "standings_sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. On a cluster an MCP tool's output
    comes as {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _norm(text):
    """Text as compared: one line, with curly quotes made straight."""
    return _plain(text).replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def _bare(text):
    return _norm(text).strip(END_MARKS)


def long_date(iso):
    """A date the system stores (2026-11-24 or 2026-11-24T10:00) as the system's own sentences write it: 24 Nov 2026."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), SHORT_MONTHS[int(month) - 1], year)


def money(amount):
    return "USD {:,.2f}".format(amount)


def find_complaint_id(message):
    """The one complaint id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(COMPLAINT_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one complaint by its id, for example CMP-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the rules give for these rows: the first group in ORDER among the marks, then overdue where the final
    response due date has passed, and otherwise ready to approve."""
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    due = [r for r in rows if isinstance(r, dict) and r.get("item") == "Final response due"]
    return OVERDUE if due and due[0].get("standing") == "not met" else READY


def approver_of(case, proposal):
    """Who approves the final response: the customer service lead where the remedy is above the handler's limit, and
    otherwise the complaints handler named on the complaint."""
    return LEAD if proposal == ABOVE else case["handler_id"]


def checked_case(case, asked_for=""):
    """The read of the complaint, held to the complaint asked for and to the parts the checks use. The system's rows, its
    proposal, its dates and the approver it names must hang together; code works out no date and no limit itself."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The complaint was not read. %s" % NOTHING)
    cid = case["id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s" % (asked_for, cid, NOTHING))
    worked = case.get("added_by_the_company") if isinstance(case.get("added_by_the_company"), dict) else {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the checks use. %s" % (cid, ", ".join(missing), NOTHING))
    faults = []
    rows = worked["rule_measures"]
    if not isinstance(rows, list) or not rows:
        faults.append("the system gave no rows")
        rows = []
    for row in rows:
        row = row if isinstance(row, dict) else {}
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    if worked["proposal_the_rules_give"] != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (worked["proposal_the_rules_give"],
                                                                                 proposal_of(rows)))
    if worked["proposal_the_rules_give"] in TO_APPROVE and worked["approver"] != approver_of(case, worked["proposal_the_rules_give"]):
        faults.append("the system names %s to approve, and the proposal is for %s" % (
            worked["approver"], approver_of(case, worked["proposal_the_rules_give"])))
    if (worked["dates"] or {}).get("final_response_due") != worked["final_response_due"]:
        faults.append("the final response due of the dates is not the one of the complaint")
    if "Meridia Trade Disputes Service" not in str(worked["referral_wording"]):
        faults.append("the system gave no referral wording")
    letter = case["letter"] if isinstance(case["letter"], dict) else {}
    if letter.get("id") != case["letter_id"] or not _plain(letter.get("text")):
        faults.append("the letter %s is not in the read" % case["letter_id"])
    if faults:
        raise SystemExit("The system's read of %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return case


def parse_answer(answer, who="the reader"):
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


# ---------------------------------------------------------------- the records of the read, by id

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
    """The text of every record the read holds, by id: the complaint as logged, its letter, its ticket, and each of the
    customer's records (orders, the delivery note of each order, tickets, calls, chats, emails, refund requests)."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    add(case["id"], {k: v for k, v in case.items() if k in ("id", "ticket_id", "received_at", "channel", "remedy")})
    add(case["letter"]["id"], case["letter"])
    if isinstance(case.get("ticket"), dict):
        add(case["ticket"]["id"], case["ticket"])
    for kind in RECORD_LISTS:
        for record in (case["customer_records"] or {}).get(kind) or []:
            if record.get("id") not in index:
                add(record["id"], record)
            note = record.get("delivery_note") if kind == "orders" else None
            if isinstance(note, dict) and note.get("id"):
                add(note["id"], [note, record["id"], record.get("proof_of_delivery")])
    return index


def _quoted(quote, texts):
    bare = _bare(quote)
    return bool(bare) and any(bare in t for t in texts)


def _figures(text):
    """The dates (day, month, year or None), times (HH:MM) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _norm(text))
    dates, times = set(), set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    for found in ISO_DATE.finditer(text):
        dates.add((int(found.group(3)), int(found.group(2)), int(found.group(1))))
    text = ISO_DATE.sub(" ", text)
    for found in TIME.finditer(text):
        times.add("%02d:%s" % (int(found.group(1)), found.group(2)))
    text = TIME.sub(" ", text)
    numbers = {float(n.replace(",", "")) for n in NUMBER.findall(text)}
    return dates, times, numbers


def _unfound(text, texts):
    """The dates, times and figures of a text that none of the texts holds, as written in the text."""
    dates, times, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held)) if held else set()
    held_times = set().union(*(h[1] for h in held)) if held else set()
    held_numbers = set().union(*(h[2] for h in held)) if held else set()
    out = []
    for day, month, year in sorted(dates, key=str):
        if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates):
            out.append("%d %s%s" % (day, SHORT_MONTHS[month - 1], " %d" % year if year else ""))
    out += sorted(t for t in times if t not in held_times)
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


def _ids(value):
    return [_plain(x).upper() for x in (value if isinstance(value, list) else [value] if value else [])]


# ---------------------------------------------------------------- the reader's points

def check_reading(case, reading):
    """The complaint reader's answer held to the letter and the records. Each point quotes the letter word for word;
    each record it rests on is one the read holds, and each id it names that the system does not hold is one the read
    does not hold; the words it gives from a record are in that record; a point found rests on a record and quotes it;
    a point that names a record not held is nothing found (CM-4); the remedy is the one the register logs. Gives the
    points as checked and the remedy, or stops before anything is written."""
    case = _loaded(case)
    answer, cid, index = parse_answer(reading, "the reader"), case["id"], sources_of(case)
    letter = [_norm(case["letter"]["text"])]
    if _plain(answer.get("outcome")).lower() != "read":
        raise SystemExit("The reader did not read the letter of %s: %s %s"
                         % (cid, _sentence(answer.get("note") or "it gave no reason"), NOTHING))
    faults = []
    if _bare(answer.get("complaint")).upper() != cid:
        faults.append("the reading is of %s, not %s" % (_plain(answer.get("complaint")) or "no complaint", cid))
    points = answer.get("points")
    if not isinstance(points, list) or not points:
        raise SystemExit("The reader found no point in the letter of %s. %s" % (cid, NOTHING))
    kept = []
    for n, p in enumerate(points, start=1):
        p = p if isinstance(p, dict) else {}
        label = "point %d" % n
        if p.get("number") != n:
            faults.append("%s is numbered %s" % (label, _plain(p.get("number")) or "nothing"))
        quote = _bare(p.get("quote"))
        if not quote:
            faults.append("%s quotes nothing from the letter" % label)
        elif not _quoted(quote, letter):
            faults.append('the words "%s" of %s are not in the letter %s' % (quote, label, case["letter_id"]))
        records, not_held = _ids(p.get("records")), _ids(p.get("missing"))
        for rid in records:
            if not re.match(RECORD_ID, rid):
                faults.append("%s names %s, which is not a record id" % (label, rid or "an empty record"))
            elif rid not in index:
                faults.append("%s rests on %s, which is not a record the read holds" % (label, rid))
        for rid in not_held:
            if rid in index:
                faults.append("%s gives %s as not held, and the read holds it" % (label, rid))
            elif rid not in re.findall(ANY_ID, letter[0]):
                faults.append("%s gives %s as not held, and the letter does not name it" % (label, rid))
        words = []
        for item in p.get("evidence") or []:
            item = item if isinstance(item, dict) else {}
            rid, said = _plain(item.get("record")).upper(), _bare(item.get("words"))
            if rid not in records:
                faults.append("%s gives words from %s, which is not one of the records it rests on" % (label, rid or "no record"))
            elif not _quoted(said, index[rid]):
                faults.append('the words "%s" that %s gives from %s are not in %s' % (said, label, rid, rid))
            else:
                words.append({"record": rid, "words": said})
        mark = _plain(p.get("mark")).lower()
        if mark not in POINT_MARKS:
            faults.append('%s has the mark "%s", which is not found or nothing found' % (label, _plain(p.get("mark"))))
        elif mark == "found" and not words:
            faults.append("%s is marked found and gives no words from a record that holds it" % label)
        elif mark == "found" and not_held:
            faults.append("%s names %s, which the system does not hold, and is marked found" % (label, ", ".join(not_held)))
        summary = _plain(p.get("summary"))
        for figure in _unfound(summary, letter + [t for rid in records if rid in index for t in index[rid]]):
            faults.append('%s gives "%s" in its summary, which neither the letter nor its records hold' % (label, figure))
        kept.append({"number": n, "quote": quote, "summary": summary, "records": records, "missing": not_held,
                     "evidence": words, "mark": mark})
    remedy = answer.get("remedy") if isinstance(answer.get("remedy"), dict) else {}
    logged = case["remedy"] or {}
    amount = remedy.get("amount")
    if logged.get("kind") == "goodwill credit":
        if not isinstance(amount, (int, float)) or isinstance(amount, bool) or round(float(amount), 2) != round(float(logged["amount"]), 2):
            faults.append("the reader gives the remedy as %s, and the register logs a goodwill credit of %s"
                          % (_plain(amount) or "nothing", money(logged["amount"])))
        if not _quoted(remedy.get("quote"), letter):
            faults.append("the words of the remedy are not in the letter %s" % case["letter_id"])
        elif float(logged["amount"]) not in _figures(remedy.get("quote"))[2]:
            faults.append("the words of the remedy do not give %s" % money(logged["amount"]))
    elif amount not in (None, 0, 0.0, ""):
        faults.append("the reader gives a remedy of %s, and the register logs none" % _plain(amount))
    if faults:
        raise SystemExit("The reading of the letter of %s was refused: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return {"complaint": cid, "letter": case["letter_id"], "points": kept,
            "remedy": {"kind": logged.get("kind") or "none", "amount": logged.get("amount"),
                       "quote": _bare(remedy.get("quote")) if logged.get("kind") == "goodwill credit" else ""}}


# ---------------------------------------------------------------- the drafter's sentences and the checker's verdicts

def draft_for_checker(case, draft):
    """The drafter's sentences as the checker is handed them: the complaint's id and each sentence with its number, the
    point it answers, its part, text, sources and quotes, and nothing else of the drafter's answer. It stops when the
    answer is not one JSON object, drafts nothing, is for another complaint or holds no sentence, so the checker is not
    called."""
    case = _loaded(case)
    answer, cid = parse_answer(draft, "the drafter"), case["id"]
    if _plain(answer.get("outcome")).lower() != "drafted":
        raise SystemExit("The drafter drafted no response to %s: %s %s"
                         % (cid, _sentence(answer.get("note") or "it gave no reason"), NOTHING))
    if _bare(answer.get("complaint")).upper() != cid:
        raise SystemExit("The draft is for %s, not %s. %s" % (_plain(answer.get("complaint")) or "no complaint", cid, NOTHING))
    sentences = answer.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        raise SystemExit("The draft of %s holds no sentence. %s" % (cid, NOTHING))
    keys = ("number", "point", "part", "text", "sources", "quotes")
    return {"complaint": cid, "sentences": [{k: s.get(k) for k in keys} if isinstance(s, dict) else {} for s in sentences]}


def staff_names(case):
    """The names of members of staff the read gives: the complaints handler and the approver."""
    worked = case["added_by_the_company"]
    return sorted({_plain(n) for n in (worked.get("handler_name"), worked.get("approver_name")) if _plain(n)})


def check_draft(case, reading, draft, verdicts):
    """The drafter's sentences and the checker's verdicts, held to the read and to the checked reading. Each sentence
    rests on records the read holds, quotes them word for word and gives no date or figure they do not hold; it names no
    record the reading found not held, no member of staff and no employee id, and holds no word of blame, law or remedy;
    each point of the reading has a sentence; each sentence has the checker's verdict supported. Any fault stops the run
    before the save, with one sentence that names each fault."""
    case = _loaded(case)
    answer, verdicts = parse_answer(draft, "the drafter"), parse_answer(verdicts, "the checker")
    cid, index = case["id"], sources_of(case)
    if _plain(answer.get("outcome")).lower() != "drafted":
        raise SystemExit("The drafter drafted no response to %s: %s %s"
                         % (cid, _sentence(answer.get("note") or "it gave no reason"), NOTHING))
    faults = []
    if _bare(answer.get("complaint")).upper() != cid:
        faults.append("the draft is for %s, not %s" % (_plain(answer.get("complaint")) or "no complaint", cid))
    sentences = answer.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        raise SystemExit("The draft of %s holds no sentence. %s" % (cid, NOTHING))
    numbers = [p["number"] for p in reading["points"]]
    not_held = {rid for p in reading["points"] for rid in p["missing"]}
    names = staff_names(case)
    kept = []
    for n, s in enumerate(sentences, start=1):
        s = s if isinstance(s, dict) else {}
        label = "sentence %d" % n
        if s.get("number") != n:
            faults.append("%s is numbered %s" % (label, _plain(s.get("number")) or "nothing"))
        part = _plain(s.get("part")).lower()
        point = s.get("point")
        if part not in PARTS:
            faults.append('%s has the part "%s", which is not on the list' % (label, _plain(s.get("part"))))
        elif part == "point" and point not in numbers:
            faults.append("%s answers point %s, which the reading does not hold" % (label, _plain(point) or "none"))
        text = _plain(s.get("text"))
        if not text:
            faults.append("%s is empty" % label)
        if "\n" in str(s.get("text") or "").strip() or len(text) > SENTENCE_LIMIT:
            faults.append("%s is not one line of at most %d characters" % (label, SENTENCE_LIMIT))
        sources = _ids(s.get("sources"))
        texts = []
        for sid in sources:
            if not re.match(RECORD_ID, sid):
                faults.append("%s names %s, which is not a record id" % (label, sid or "an empty source"))
            elif sid not in index:
                faults.append("%s rests on %s, which is not a record the read holds" % (label, sid))
            else:
                texts += index[sid]
        if part == "point" and not sources:
            faults.append("%s names no record it rests on" % label)
        for quote in s.get("quotes") or []:
            if _bare(quote) and not _quoted(quote, texts):
                faults.append('the words "%s" of %s are not in %s' % (_bare(quote), label, ", ".join(sources) or "any source"))
        for figure in _unfound(text, texts):
            faults.append('%s gives "%s", which none of its sources holds' % (label, figure))
        named = set(re.findall(ANY_ID, text))
        for rid in sorted(named):
            if rid in not_held:
                faults.append("%s names %s, which the support system does not hold" % (label, rid))
            elif rid.startswith("EMP-"):
                faults.append("%s names the employee %s" % (label, rid))
            elif rid != cid and not any(rid in t for t in texts):
                faults.append("%s names %s, which none of its sources holds" % (label, rid))
        said = sorted({m.lower() for m in re.findall(NOT_IN_A_RESPONSE, text, re.I)})
        if said:
            faults.append("%s holds words a final response may not hold (%s)" % (label, ", ".join(said)))
        if [x for x in names if x.lower() in text.lower()]:
            faults.append("%s names a member of staff" % label)
        kept.append({"number": n, "point": point if part == "point" else None, "part": part, "text": text,
                     "sources": sources, "quotes": [_bare(q) for q in (s.get("quotes") or []) if _bare(q)]})
    answered = {s["point"] for s in kept if s["part"] == "point"}
    for number in numbers:
        if number not in answered:
            faults.append("the response has no sentence on point %d of the letter" % number)
    if _bare(verdicts.get("complaint")).upper() != cid:
        faults.append("the checker's verdicts are for %s, not %s" % (_plain(verdicts.get("complaint")) or "no complaint", cid))
    given = verdicts.get("verdicts") if isinstance(verdicts.get("verdicts"), list) else []
    by_number = {}
    for v in given:
        v = v if isinstance(v, dict) else {}
        number = v.get("number")
        if number in by_number or not isinstance(number, int) or not 1 <= number <= len(kept):
            faults.append("the checker gives a verdict on sentence %s, which is not in the draft or is given twice"
                          % (_plain(number) or "with no number"))
            continue
        by_number[number] = v
    for s in kept:
        v = by_number.get(s["number"])
        if v is None:
            faults.append("the checker gives no verdict on sentence %d" % s["number"])
            continue
        verdict, note = _plain(v.get("verdict")).lower(), _plain(v.get("note"))
        if verdict not in VERDICTS:
            faults.append('the checker gives sentence %d the verdict "%s", which is not on the list' % (s["number"], verdict))
        elif verdict == "not supported":
            faults.append("the checker marked sentence %d not supported%s" % (s["number"], ": " + note.rstrip(".") if note else ""))
        elif verdict == "promise":
            faults.append("the checker marked sentence %d a promise no record makes%s"
                          % (s["number"], ": " + note.rstrip(".") if note else ""))
        source = _plain(v.get("source")).upper()
        if source and source not in index:
            faults.append("the checker names %s for sentence %d, which is not a record the read holds" % (source, s["number"]))
        elif source and _bare(v.get("quote")) and not _quoted(v.get("quote"), index[source]):
            faults.append('the checker\'s words "%s" for sentence %d are not in %s' % (_bare(v.get("quote")), s["number"], source))
        s.update({"verdict": verdict, "checked_against": source or "-", "checker_note": note})
    if faults:
        raise SystemExit("The draft response to %s was refused: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return {"complaint": cid, "sentences": kept}


# ---------------------------------------------------------------- the draft and what the approver reads

def point_rows(reading):
    """One row for each point the reader found, in the order of the letter: the words of the letter, the records
    looked up, held or not held, and the words of the record that hold it; the mark is the reader's, as checked."""
    rows = []
    for p in reading["points"]:
        looked = ["%s held" % r for r in p["records"]] + ["%s not held" % r for r in p["missing"]]
        shown = ['"%s"' % p["quote"]]
        shown.append("Records: %s." % ", ".join(looked) if looked else "No record the support system holds bears on it.")
        shown += ['%s: "%s"' % (w["record"], w["words"]) for w in p["evidence"]]
        rows.append({"check": "Point %d" % p["number"], "what_the_records_show": _plain(" ".join(shown)), "rule": "CM-4",
                     "mark": p["mark"]})
    return rows


def all_rows(case, reading):
    """The support system's rows, each as given, with the point rows after the timeline, as CM-9 orders them."""
    out = []
    for r in case["added_by_the_company"]["rule_measures"]:
        out.append({"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                    "mark": r["standing"]})
        if r["item"] == "Timeline":
            out += point_rows(reading)
    return out


def remedy_sentence(reading):
    remedy = reading["remedy"]
    if remedy["kind"] == "goodwill credit":
        return "A goodwill credit of %s, as you asked, is offered with this response." % money(remedy["amount"])
    if remedy["kind"] not in (None, "none"):
        return "Your request for a %s is checked under our refund rules, and we will write to you about it separately." % _plain(remedy["kind"])
    return ""


def response_text(case, reading, checked):
    """The final response as the customer reads it: the frame line, the drafter's sentences in paragraphs (the sentences
    on one point, or of one other part, together), the remedy at the logged amount, the referral wording of KB-31 word
    for word and the sign-off, with a blank line between paragraphs."""
    paragraphs, last = [], None
    for s in checked["sentences"]:
        key = (s["part"], s["point"])
        if key == last:
            paragraphs[-1].append(s["text"])
        else:
            paragraphs.append([s["text"]])
        last = key
    out = ["Final response to your complaint %s, received on %s." % (case["id"], long_date(case["received_at"]))]
    out += [" ".join(_sentence(t) for t in p) for p in paragraphs]
    out += [x for x in (remedy_sentence(reading), _plain(case["added_by_the_company"]["referral_wording"]), SIGN_OFF) if x]
    return "\n\n".join(out)


def summary_lines(case, reading, checked):
    """The complaint and its letter, the points found and not found, any record named and not held, the remedy, the rows
    by mark, a control point, the check of the sentences and who approves."""
    worked, proposal = case["added_by_the_company"], case["added_by_the_company"]["proposal_the_rules_give"]
    points = reading["points"]
    found = [p["number"] for p in points if p["mark"] == "found"]
    out = ["Complaint %s on %s; customer %s %s; letter %s received %s; handler %s."
           % (case["id"], case["ticket_id"], case["customer_id"], _plain(case.get("customer_name")), case["letter_id"],
              long_date(case["received_at"]), case["handler_id"]),
           "The letter raises %d point%s: %d found in the records, %d nothing found." % (
               len(points), "" if len(points) == 1 else "s", len(found), len(points) - len(found))]
    not_held = sorted({r for p in points for r in p["missing"]})
    if not_held:
        out.append("The letter names %s, which the support system does not hold; the response does not name it." % ", ".join(not_held))
    remedy = reading["remedy"]
    out.append("Remedy asked: a goodwill credit of %s, as the letter says and the register logs." % money(remedy["amount"])
               if remedy["kind"] == "goodwill credit" else "No remedy is asked for in money.")
    out.append("The rows by mark: %s" % _plain(worked["standings_sentence"]))
    control = [r["item"] for r in worked["rule_measures"] if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    out.append("The final response has %d sentences of the drafter; the checker found each one supported by the letter "
               "and the records." % len(checked["sentences"]))
    if proposal in TO_APPROVE:
        who = approver_of(case, proposal)
        name = _plain(worked.get("approver_name")) if worked.get("approver") == who else ""
        out.append("The final response is drafted for %s%s to approve; it is recorded as sent only after approval, in the "
                   "approver's name." % (who, " " + name if name else ""))
    else:
        out.append("The final response is drafted and is not for approval until settled: %s."
                   % "; ".join(r["item"] for r in worked["rule_measures"] if r["standing"] in SETTLE))
    return [_plain(line) for line in out]


def save_body(case, reading, checked):
    """The arguments of save_complaint_response: the complaint's id, which the tool puts in the path, then each field of
    the body by itself. The proposal is the system's, which points never change."""
    case = _loaded(case)
    statements = [{k: s[k] for k in ("number", "point", "part", "text", "sources", "quotes", "verdict", "checked_against",
                                     "checker_note")} for s in checked["sentences"]]
    return {"complaint_id": case["id"], "rows": all_rows(case, reading),
            "proposal": case["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(case, reading, checked)), "response": response_text(case, reading, checked),
            "points": reading["points"], "statements": statements, "drafted_by": AUTHOR}


def saved_draft(case, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    cid = case["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        keys = ("rows", "proposal", "response", "points", "statements")
        if [draft.get(k) for k in keys] != [body[k] for k in keys] or draft.get("drafted_by") != AUTHOR:
            raise SystemExit("The saved draft for complaint %s, version %s, does not hold the rows, the proposal, the points "
                             "and the final response that were checked. No reply was written. Read the complaint responses "
                             "saved on the complaint before relying on any of them." % (cid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The support system did not say that the response to complaint %s was saved. No reply was written. %s"
                     % (cid, (saved or {}).get("message", "") if isinstance(saved, dict) else ""))


def render_reply(case, body, saved):
    """What the approver reads at the approval step, written only when the system says the draft that was built was
    saved: the summary, the rows, each sentence with what it rests on and the checker's verdict, the final response whole
    and the proposal."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    draft = saved_draft(case, saved, body)
    line = WAITS if draft is None else ("Saved: version %s of the complaint response is saved as a draft, with the final "
                                        "response. Nothing was sent." % draft["version"])
    out = ["Summary"] + body["summary"].split("\n") + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", SENTENCE_COLUMNS, SENTENCE_RULE_LINE]
    for s in body["statements"]:
        answers = "point %d" % s["point"] if s["part"] == "point" else s["part"]
        quoted = "; ".join('"%s"' % q for q in s["quotes"]) or "-"
        checker = s["verdict"] + ("" if s["checked_against"] == "-" else ", " + s["checked_against"])
        out.append("| %d | %s | %s | %s | %s | %s |" % (s["number"], _plain(s["text"]), answers,
                                                        ", ".join(s["sources"]) or "-", _plain(quoted), _plain(checker)))
    out += ["", RESPONSE_HEADING, "", body["response"], "", "Proposal: " + body["proposal"]]
    return "\n".join(out)


def approval_body(case, body, saved):
    """The approver and the version, for the send after the approval. Only a saved draft whose proposal is one of the
    three ready to approve goes on to the Approve step. Any other run stops here, and its stop text is the reply itself,
    so the caller reads the same reply either way. The approver is the complaints handler named on the complaint, or the
    customer service lead where the remedy is above the handler's limit: the one person the system records the response
    as sent for."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    draft = saved_draft(case, saved, body)
    if draft is None or body["proposal"] not in TO_APPROVE or not body["response"]:
        raise SystemExit(render_reply(case, body, saved))
    return {"sent_by": approver_of(case, body["proposal"]), "version": draft["version"]}


if __name__ == "__main__":
    # py step.py case.json reading.json draft.json verdicts.json     prints the arguments of the save
    # py step.py case.json reading.json                               prints the reading as checked
    # py step.py "a message that names CMP-4701"                      prints the complaint id
    if len(sys.argv) >= 3 and sys.argv[1].endswith(".json"):
        case = checked_case(json.load(open(sys.argv[1], encoding="utf-8")))
        given = [json.load(open(p, encoding="utf-8")) for p in sys.argv[2:]]
        reading = check_reading(case, given[0])
        if len(given) == 3:
            print(json.dumps(save_body(case, reading, check_draft(case, reading, given[1], given[2])), indent=1))
        else:
            print(json.dumps(reading, indent=1))
    else:
        print(find_complaint_id(" ".join(sys.argv[1:])))
