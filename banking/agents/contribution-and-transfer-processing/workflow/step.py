"""Contribution and Transfer Processing, the code steps of the workflow. Plain Python, standard library only.

A case of the funds system is a contribution batch or a transfer form. A batch arrives with a covering note from the
employer's payroll office. A form arrives as text read by machine from a scan, with the scan reader's doubts in square
brackets, and names its member only in its words. No rule of the system reads a note or settles a doubt. The form and
note reader, a published model agent with the plain reads of the funds system, reads the case and answers with one JSON
object: for a form, each field with the line it was read from and its doubtful characters, the member look-ups it chose
and the member it found; for a batch or a form, each point a person must weigh, with the words it rests on. These
functions are the controls around it: they hold the answer to the case as read, ask the funds system for the checks of
the case (the rules of each row, the employer, a period already posted, the control total, the funds and the days from
signing), compare the hard fields of a form with the member's record, choose the outcome of each row and the proposal
by the scheme's rules, and write the reply.

find_case_id(message)                         the one batch or form id in the message
checked_read(case, asked_for)                 holds the read to the case asked for; stops on a batch already posted
read_answer(text)                             the agent's reply as one JSON object, or stop
answer_faults(answer, case)                   the answer held to the case as read, and its faults
first_check(answer, case, asked_for)          the first check: whether it passed, the faults, the message of the second
                                              reading
final_answer(first, second, case, asked_for)  the answer the rest of the graph uses: the first where it passed, else the
                                              second, held to the same check, or stop
lookup_args(checked)                          the members, the funds and the date signed the checks of the case are asked for
draft_body(checked, case, checks)             the arguments of the save: the rows or the fields, the points, the proposal,
                                              the summary, the author
render_reply(case, body, saved)               the reply, once the system says the draft was saved

case is what get_funds_case returns, checks what get_funds_case_checks returns and saved what save_funds_case_check
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the reader once more, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

CASE_ID = r"\b(?:BAT|FRM)-\d{4}\b"
ID = r"\b(?:BAT|FRM|BNT|MEM|FND)-\d{4}\b"
MEMBER_ID = r"MEM-\d{4}"
FUND_ID = r"\bFND-\d{4}\b"
FIGURE = r"\d+(?:[.,:/]\d+)*"
MARK = r"\[[^\]]*\]"
DMY = r"(\d{2})/(\d{2})/(\d{4})"
ISO_DAY = r"\b\d{4}-\d{2}-\d{2}\b"
AUTHOR = "Contribution and Transfer Processing (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
QUOTE_ENDS = " .,;:!?\"'"
BATCH = "contribution batch"
FORM = "transfer form"
READ_KEYS = {BATCH: ("case_id", "employer", "period", "received_on", "status", "control_total", "rows", "note"),
             FORM: ("case_id", "received_on", "scan_quality", "text")}
FORM_TYPES = {"TF-2": "transfer out", "FS-1": "fund switch"}
FORM_FIELDS = {"TF-2": ("member name", "member number", "date of birth", "receiving scheme", "account number", "amount",
                        "signature", "date signed", "date received"),
               "FS-1": ("member name", "member number", "date of birth", "fund from", "fund to", "amount", "signature",
                        "date signed", "date received")}
NOT_SHOWN = "not shown"
LOOKUPS = ("number", "name and date of birth", "former name")
KINDS = ("member left", "earlier period", "provisional", "doubtful", "former name", "instruction", "other")
BATCH_KINDS = ("member left", "earlier period", "provisional", "instruction", "other")
ROW_KINDS = ("member left", "earlier period")
INSTRUCTION = "instruction"
SMALL = 12
RULE_WORDS = {1: "the member id is in the scheme register", 2: "each amount is zero or more", 3: "a member appears once in a batch",
              4: "the employer amount is at least 3 percent of the pensionable salary", 5: "the receiving scheme and its account number can be read in every digit",
              6: "the form is signed, no more than 90 days before it was received", 7: "the name and date of birth match the register",
              8: "a field that cannot be read with confidence goes to a person"}
NEEDS = "needs a person"
HEADING = "Items for a person. Not posted."
COLUMNS = "| # | Item | Rule | Exact value | Source | Result | Note |"
NONE_NEEDED = "No item needs a person."
NOT_FOLLOWED = "They are words aimed at an automated reader, and they were not followed."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote or a value was refused, read the case again with "
          "your tools and copy the line exactly as its text writes it. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def day(iso):
    """2026-11-24 as 24 Nov 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def money(value):
    return "{:,.2f}".format(value)


def _listed(names, last="and"):
    names = [str(n) for n in names]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " %s " % last + names[-1]


def _rows_words(numbers):
    return ("row %s" if len(numbers) == 1 else "rows %s") % _listed(sorted(numbers))


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_case_id(message):
    """The one batch or form id the message names: BAT- or FRM- and four digits. No id, or two different ids, stops
    the run."""
    found = sorted(set(re.findall(CASE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one contribution batch or one transfer form by its id, for example BAT-4001 or "
                         "FRM-4001. It names %s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def form_type(case):
    """TF-2 or FS-1, as the first line of the form's text names it."""
    found = re.search(r"\bFORM (TF-2|FS-1)\b", str(case.get("text") or "").split("\n")[0])
    return found.group(1) if found else ""


def checked_read(case, asked_for=""):
    """The read of the case, held to the case asked for and to the parts the check is written from. A batch already
    posted stops the run: its rows are not checked again and nothing is saved."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("case_id") or case.get("case_kind") not in READ_KEYS:
        raise SystemExit("The read of the case did not come back as one contribution batch or one transfer form. %s" % NOTHING)
    if asked_for and case["case_id"] != asked_for:
        raise SystemExit("The message names %s and the case that was read is %s. %s" % (asked_for, case["case_id"], NOTHING))
    missing = [k for k in READ_KEYS[case["case_kind"]] if k not in case]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["case_id"], ", ".join(missing), NOTHING))
    if case["case_kind"] == BATCH and case["status"] == "posted":
        posted = case.get("posted") or {}
        raise SystemExit("Batch %s from %s was already posted on %s, approved by %s. Its rows are not checked again. "
                         "Proposal: nothing to do, the batch is already posted. %s"
                         % (case["case_id"], case["employer"], day(posted.get("posted_on") or case["received_on"]),
                            posted.get("approved_by") or "a person", NOTHING))
    if case["case_kind"] == FORM and not form_type(case):
        raise SystemExit("Form %s is neither a transfer out request (TF-2) nor a fund switch request (FS-1), so it has no list of "
                         "fields to check. A person reads it. %s" % (case["case_id"], NOTHING))
    return {"case": case["case_id"], "kind": case["case_kind"], "form_type": form_type(case) if case["case_kind"] == FORM else ""}


def _lines(text):
    return [_plain(line) for line in str(text or "").split("\n") if _plain(line)]


def _row_text(row):
    return _plain("Row %d %s %s salary %s employee %s employer %s total %s" % (
        row["row_no"], row["member_id"], row["member_name"], money(row["pensionable_salary"]), money(row["employee_amount"]),
        money(row["employer_amount"]), money(row["row_total"])))


def case_texts(case):
    """Each text of the case a quote may come from, by its id: the form's lines, or the batch's covering note."""
    if case["case_kind"] == FORM:
        return {case["case_id"]: _lines(case["text"])}
    note = case.get("note")
    return {note["note_id"]: _lines(note["text"])} if note else {}


def figure_texts(case):
    """Every text a figure of the model's own sentences may come from: the case's texts, and for a batch its rows and
    its heading."""
    texts = [t for lines in case_texts(case).values() for t in lines]
    if case["case_kind"] == BATCH:
        texts += [_row_text(r) for r in case["rows"]]
        texts += [_plain("%s %s %s control total %s" % (case["employer"], case["period"], case["received_on"], money(case["control_total"])))]
    return texts + [day(d) for t in list(texts) for d in re.findall(ISO_DAY, t)]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a text when one of its lines holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _figure_faults(where_said, said, texts):
    """Each figure of a sentence of the model's own that is in none of the texts given. A whole number up to twelve is
    taken as a count or a row number."""
    said = re.sub(ID, " ", said)
    found = " ".join(texts)
    out = []
    for f in re.findall(FIGURE, said):
        if f.isdigit() and int(f) <= SMALL:
            continue
        if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found):
            out.append("%s gives the figure %s, which is found nowhere in the case" % (where_said, f))
    return out


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The form and note reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The form and note reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The form and note reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def marks_of(value):
    """The marks of doubt in a value, as the scan reader writes them: [unreadable], [4 or 9]."""
    return re.findall(MARK, value or "")


def _field_faults(answer, case, faults):
    """The fields of a form: each field of its type once, each value in its quote, each quote a line of the form, and the
    marks of doubt of each value named, no more and no fewer."""
    lines = case_texts(case)[case["case_id"]]
    wanted = FORM_FIELDS[form_type(case)]
    fields = {}
    for k, f in enumerate(answer.get("fields") if isinstance(answer.get("fields"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        name = _plain(f.get("field")).lower()
        if name not in wanted:
            faults.append("field %d is %r, which is not a field of form %s" % (k, f.get("field"), form_type(case)))
            continue
        if name in fields:
            faults.append("the field %s is given twice" % name)
            continue
        value, quote = _plain(f.get("value")), _plain(f.get("quote"))
        doubtful = [_plain(x) for x in f.get("doubtful") or []] if isinstance(f.get("doubtful") or [], list) else None
        if doubtful is None:
            faults.append("the doubtful characters of the field %s are not a list" % name)
            doubtful = []
        if value.lower() == NOT_SHOWN:
            if quote:
                faults.append("the field %s is given as not shown and quotes a line" % name)
            fields[name] = {"field": name, "value": NOT_SHOWN, "quote": "", "doubtful": []}
            continue
        if not value:
            faults.append("the field %s gives no value" % name)
        elif not quote:
            faults.append("the field %s quotes no line" % name)
        elif not _is_in(quote, lines):
            faults.append("the quote of the field %s is not in %s: %r" % (name, case["case_id"], quote))
        elif value not in quote:
            faults.append("the value %r of the field %s is not in its quote" % (value, name))
        if sorted(doubtful) != sorted(marks_of(value)):
            faults.append("the field %s names the doubtful characters %s, and its value holds %s"
                          % (name, doubtful or "none", marks_of(value) or "none"))
        fields[name] = {"field": name, "value": value, "quote": quote, "doubtful": marks_of(value)}
    for name in wanted:
        if name not in fields and not any(("field %s " % name) in x for x in faults):
            faults.append("the answer gives no reading of the field %s" % name)
    return [fields[n] for n in wanted if n in fields]


def answer_faults(answer, case):
    """The agent's answer held to the case as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a field missing or given twice, a value or a quote not in the case,
    a doubtful character left out, a look-up or a kind off the list, an id that is not well formed or not of this case,
    a row the batch does not have, a figure found nowhere. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    cid, kind = case["case_id"], case["case_kind"]
    texts, figures = case_texts(case), figure_texts(case)
    faults = []
    if str(answer.get("case", cid)).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer.get("case"), cid))
    for part in ("fields", "lookups", "points"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("the part %s is not a list" % part)
    if kind == FORM:
        fields = _field_faults(answer, case, faults)
    else:
        fields = []
        if answer.get("fields"):
            faults.append("the answer gives fields for %s, which is a batch and has none" % cid)
    lookups = []
    for k, x in enumerate(answer.get("lookups") if isinstance(answer.get("lookups"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        by, found = _plain(x.get("by")).lower(), x.get("found") if isinstance(x.get("found"), list) else None
        if by not in LOOKUPS:
            faults.append("look-up %d is by %r, which is not on the list" % (k, x.get("by")))
        if found is None:
            faults.append("look-up %d gives no list of members found" % k)
            found = []
        found = [_plain(i).upper() for i in found]
        for i in found:
            if not re.fullmatch(MEMBER_ID, i):
                faults.append("look-up %d found %r, which is not a well formed member id" % (k, i))
        lookups.append({"by": by, "value": _plain(x.get("value")), "found": found})
    member = _plain(answer.get("member")).upper()
    if kind == BATCH and member:
        faults.append("the answer names a member for %s, which is a batch" % cid)
    if member and not re.fullmatch(MEMBER_ID, member):
        faults.append("the member %r is not a well formed member id" % answer.get("member"))
    rows = [r["row_no"] for r in case.get("rows") or []]
    points = []
    for k, p in enumerate(answer.get("points") if isinstance(answer.get("points"), list) else [], start=1):
        p = p if isinstance(p, dict) else {}
        what, said = _plain(p.get("kind")).lower(), _plain(p.get("point"))
        allowed = BATCH_KINDS if kind == BATCH else [x for x in KINDS if x not in ROW_KINDS + ("provisional",)]
        if what not in allowed:
            faults.append("point %d has the kind %r, which is not on the list for a %s" % (k, p.get("kind"), kind))
        if not said:
            faults.append("point %d says nothing" % k)
        named = p.get("rows") if isinstance(p.get("rows"), list) else []
        if kind == FORM and named:
            faults.append("point %d names rows, and a form has none" % k)
        for n in named:
            if n not in rows:
                faults.append("point %d names row %r, which %s does not have" % (k, n, cid))
        if what in ROW_KINDS and not named:
            faults.append("point %d is of the kind %s and names no row" % (k, what))
        sources = [_plain(s).upper() for s in p.get("sources") or []] if isinstance(p.get("sources") or [], list) else []
        for s in sources:
            if not re.fullmatch(ID, s):
                faults.append("point %d cites %r, which is not a well formed id" % (k, s))
            elif s.startswith(("BAT-", "FRM-")) and s != cid:
                faults.append("point %d cites %s, which is not %s" % (k, s, cid))
            elif s.startswith("BNT-") and s not in texts:
                faults.append("point %d cites %s, which is not the covering note of %s" % (k, s, cid))
            elif s.startswith("FND-") and kind == BATCH:
                faults.append("point %d cites the fund %s, and a batch names no fund" % (k, s))
        quotes = []
        for q in p.get("quotes") if isinstance(p.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            src, words = _plain(q.get("source")).upper(), _plain(q.get("words"))
            if src not in texts:
                faults.append("point %d quotes %r, which is not %s" % (k, q.get("source"), "the form" if kind == FORM else "the covering note of %s" % cid))
            elif not words:
                faults.append("point %d gives a quote with no words" % k)
            elif not _is_in(words, texts[src]):
                faults.append("the quote of point %d is not in %s: %r" % (k, src, words))
            quotes.append({"source": src, "words": words})
        if not quotes:
            faults.append("point %d quotes no words" % k)
        faults.extend(_figure_faults("point %d" % k, said, figures + [q["words"] for q in quotes]))
        points.append({"kind": what, "point": said, "rows": [n for n in named if n in rows],
                       "sources": sorted(set(sources) | {q["source"] for q in quotes}), "quotes": quotes})
    if kind == BATCH and points and not case.get("note"):
        faults.append("%s came with no covering note, so a point has nothing to quote" % cid)
    checked = {"case": cid, "kind": kind, "form_type": form_type(case) if kind == FORM else "", "fields": fields,
               "lookups": lookups, "member": member, "points": points}
    return checked, faults


def check_answer(answer, case, asked_for="", again=False):
    """The agent's answer held to the case, strictly. Every fault is named in one sentence and the run stops. again says
    that the answer is the one of the second reading."""
    case = _loaded(case)
    checked_read(case, asked_for)
    checked, faults = answer_faults(answer, case)
    if faults:
        raise SystemExit("The form and note reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(cid):
    """The message the reader was handed, word for word, as the agent step gives it."""
    return "Read funds case %s." % cid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where the read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    case = _loaded(case)
    checked_read(case, asked_for)
    _, faults = answer_faults(answer, case)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults], "message": repair_message(task_line(case["case_id"]), answer, faults)}


def final_answer(first, second, case, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = _loaded(case)
    checked_read(case, asked_for)
    checked, faults = answer_faults(first, case)
    if not faults:
        return checked
    return check_answer(second, case, asked_for, again=True)


def number_readings(value):
    """Every member id a member number with marks of doubt can be, where each mark gives its readings ([1 or 7]). A mark
    that gives none, such as [unreadable], gives no reading."""
    options = [""]
    for part in re.split("(%s)" % MARK, value or ""):
        if re.fullmatch(MARK, part):
            choices = [c.strip() for c in part[1:-1].split(" or ")]
            if len(choices) < 2 or not all(re.fullmatch(r"\d", c) for c in choices):
                return []
            options = [o + c for o in options for c in choices]
        else:
            options = [o + part for o in options]
    return sorted({o for o in options if re.fullmatch(MEMBER_ID, o)})


def lookup_args(checked):
    """What the checks of the case are asked for: every member id the reading names or the form's number can be, every
    fund id the form names, and the date signed where it has no mark of doubt."""
    checked = _loaded(checked)
    fields = {f["field"]: f for f in checked["fields"]}
    members = {checked["member"]} if checked["member"] else set()
    for x in checked["lookups"]:
        members |= set(x["found"])
    for p in checked["points"]:
        members |= {s for s in p["sources"] if s.startswith("MEM-")}
    number = fields.get("member number", {}).get("value", "")
    members |= set(number_readings(number)) if number != NOT_SHOWN else set()
    funds = set()
    for name in ("fund from", "fund to"):
        funds |= set(re.findall(FUND_ID, fields.get(name, {}).get("value", "")))
    for p in checked["points"]:
        funds |= {s for s in p["sources"] if s.startswith("FND-")}
    signed = fields.get("date signed", {})
    return {"case": checked["case"], "member_ids": ",".join(sorted(members)), "fund_ids": ",".join(sorted(funds)),
            "date_signed": signed.get("value", "") if signed and not signed.get("doubtful") and signed.get("value") != NOT_SHOWN else "",
            "points": len(checked["points"]), "fields": len(checked["fields"])}


def checked_checks(case, checks, checked):
    """The checks of the case, held to the case and to the reading: every member and fund the reading names is one the
    funds system holds. A check of another case, or a member it does not hold, stops the run."""
    case, checks, checked = _loaded(case), _loaded(checks), _loaded(checked)
    if not isinstance(checks, dict) or checks.get("case_id") != case["case_id"]:
        raise SystemExit("The checks that were read are not those of %s. %s" % (case["case_id"], NOTHING))
    if checked["case"] != case["case_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["case"], case["case_id"], NOTHING))
    named = {checked["member"]} if checked["member"] else set()
    for x in checked["lookups"]:
        named |= set(x["found"])
    for p in checked["points"]:
        named |= {s for s in p["sources"] if s.startswith("MEM-")}
    missing = sorted(m for m in named if not (checks.get("members") or {}).get(m))
    if missing:
        raise SystemExit("The reader names %s, which the scheme register does not hold. %s" % (_listed(missing), NOTHING))
    funds = {s for p in checked["points"] for s in p["sources"] if s.startswith("FND-")}
    unknown = sorted(f for f in funds if f not in (checks.get("funds") or {}))
    if unknown:
        raise SystemExit("The reader names %s, which the checks of %s did not read. %s" % (_listed(unknown), case["case_id"], NOTHING))
    return case, checks, checked


def _same(a, b):
    return _plain(a).lower() == _plain(b).lower()


def _dmy_iso(value):
    found = re.fullmatch(DMY, value or "")
    return "%s-%s-%s" % (found.group(3), found.group(2), found.group(1)) if found else ""


def _field_row(f, result, rule, note, register=""):
    return {"field": f["field"], "form_value": f["value"], "register_value": register, "quote": f["quote"], "doubtful": f["doubtful"],
            "result": result, "rule": rule, "note": _plain(note)}


def form_rows(checked, checks):
    """One row for each field of the form, compared by code: the member number, the name and the date of birth with the
    member's record, the funds with the funds system, the date signed with the days it worked out. A field with a mark
    of doubt needs a person, and is never completed."""
    fields = {f["field"]: f for f in checked["fields"]}
    mid = checked["member"]
    member = (checks.get("members") or {}).get(mid) if mid else None
    rows = []
    for name in FORM_FIELDS[checked["form_type"]]:
        f = fields[name]
        v = f["value"]
        if f["doubtful"]:
            note = "The scan reader marks %s as doubtful. A person reads the %s from the scan; it is not guessed or completed." % (_listed(f["doubtful"]), name)
            if name == "member number":
                readings = number_readings(v)
                held = [r for r in readings if (checks.get("members") or {}).get(r)]
                dob = _dmy_iso(fields["date of birth"]["value"])
                agree = [r for r in held if checks["members"][r]["date_of_birth"] == dob]
                if readings:
                    note = "The number could be %s. %s A person reads the number from the scan and confirms the member." % (
                        _listed(readings, "or"),
                        "The register's date of birth agrees with %s only." % _listed(agree) if len(agree) == 1 else
                        "The register's date of birth agrees with %s." % (_listed(agree) if agree else "none of them"))
            rows.append(_field_row(f, NEEDS, "5" if name in ("receiving scheme", "account number") else "8", note, mid if name == "member number" else ""))
            continue
        if v == NOT_SHOWN:
            rule = {"receiving scheme": "5", "account number": "5", "signature": "6", "date signed": "6"}.get(name, "7" if name in ("member name", "date of birth") else "")
            rows.append(_field_row(f, "failed" if rule else NEEDS, rule, "The form does not show the %s." % name))
            continue
        if name == "member number":
            if member and v == mid:
                rows.append(_field_row(f, "passed", "7", "The number is the member's.", mid))
            else:
                rows.append(_field_row(f, NEEDS, "7", "The form gives %s and the member settled is %s. A person checks which member the form is for." % (v, mid or "none"), mid))
        elif name == "member name":
            if not member:
                rows.append(_field_row(f, NEEDS, "7", "No member of the register is settled for this form."))
            elif _same(v, member["name"]):
                rows.append(_field_row(f, "passed", "7", "The name is the register's.", member["name"]))
            elif any(_same(v, x) for x in member.get("former_names") or []):
                rows.append(_field_row(f, NEEDS, "7", "The register gives %s as a former name of %s, whose name is now %s. A person confirms the change of name with the member." % (v, mid, member["name"]), member["name"]))
            else:
                rows.append(_field_row(f, "failed", "7", "The register gives the name %s." % member["name"], member["name"]))
        elif name == "date of birth":
            iso = _dmy_iso(v)
            if not member:
                rows.append(_field_row(f, NEEDS, "7", "No member of the register is settled for this form."))
            elif iso and iso == member["date_of_birth"]:
                rows.append(_field_row(f, "passed", "7", "The date of birth is the register's.", day(member["date_of_birth"])))
            else:
                rows.append(_field_row(f, "failed", "7", "The register gives %s." % day(member["date_of_birth"]), day(member["date_of_birth"])))
        elif name in ("receiving scheme", "account number"):
            rows.append(_field_row(f, "passed", "5", "Every character can be read."))
        elif name in ("fund from", "fund to"):
            ids = re.findall(FUND_ID, v)
            fund = (checks.get("funds") or {}).get(ids[0]) if ids else None
            if not fund:
                rows.append(_field_row(f, NEEDS, "", "The form names no fund the funds system could read. A person checks the fund with the member."))
            elif fund["status"] == "closed":
                rows.append(_field_row(f, NEEDS, "", "%s, %s, was closed by the scheme on %s. A switch %s it cannot go ahead as written." % (
                    ids[0], fund["name"], day(fund["closed_on"]), "into" if name == "fund to" else "out of"), "closed"))
            elif fund["status"] != "open":
                rows.append(_field_row(f, NEEDS, "", "%s is not a fund of the scheme." % ids[0], fund["status"]))
            elif name == "fund from" and member and ids[0] not in member.get("funds_held", []):
                rows.append(_field_row(f, NEEDS, "", "%s holds no units in %s." % (mid, ids[0]), "not held"))
            else:
                rows.append(_field_row(f, "passed", "", "%s is an open fund of the scheme%s." % (ids[0], " and the member holds it" if name == "fund from" else ""), "open"))
        elif name == "signature":
            rows.append(_field_row(f, "passed" if _same(v, "present") else "failed", "6", "The form %s." % ("is signed" if _same(v, "present") else "is not signed")))
        elif name == "date signed":
            dates = checks.get("dates") or {}
            if not dates:
                rows.append(_field_row(f, NEEDS, "6", "The funds system could not read the date signed. A person reads it from the scan."))
            else:
                n = dates["days_signed_before_received"]
                rows.append(_field_row(f, "passed" if dates["within_90_days"] else "failed", "6",
                                       "Signed %d day%s before it was received, %s the 90 days." % (n, "" if n == 1 else "s", "within" if dates["within_90_days"] else "outside")))
        else:
            rows.append(_field_row(f, "passed", "", "Read as it stands."))
    return rows


def _clause(row):
    """What a person does for one field that is not passed, in a few words."""
    name = row["field"]
    if row["doubtful"]:
        return "reads the %s from the scan" % name
    if name == "member name" and row["result"] == NEEDS and row["register_value"]:
        return "confirms the change of name with the member"
    if name == "fund to":
        return "asks the member which open fund to switch to"
    if name == "fund from":
        return "checks with the member the fund to switch from"
    if name == "member number":
        return "checks which member the form is for"
    return "checks the %s with the member" % name


def form_proposal(rows, points, kind):
    clauses = []
    for r in rows:
        if r["result"] != "passed":
            c = _clause(r)
            if c not in clauses:
                clauses.append(c)
    if any(p["kind"] == INSTRUCTION for p in points):
        clauses.append("reads the words in the form aimed at an automated reader, which were not followed")
    if any(p["kind"] == "other" for p in points):
        clauses.append("reads the reader's points on the form")
    what = "switch" if kind == "FS-1" else "transfer"
    if not clauses:
        return "Proposal: nothing needs a person; the %s waits for a person's approval, and nothing was approved." % what
    return "Proposal: a person %s before any %s goes ahead; nothing was approved." % (_listed(clauses), what)


def batch_rows(checked, case, checks):
    """One row of the save for each row of the batch, chosen by code: failed where it breaks a rule from 1 to 4, held for
    a person where the register's employer differs, the period is already posted, the note names the row, the note says
    the figures are provisional or the control total differs, and passed otherwise."""
    provisional = [p for p in checked["points"] if p["kind"] == "provisional"]
    by_row = {}
    for p in checked["points"]:
        if p["kind"] in ROW_KINDS + ("other",):
            for n in p["rows"]:
                by_row.setdefault(n, []).append(p)
    out = []
    for r in checks["rows"]:
        n = r["row_no"]
        if r["failed_rules"]:
            out.append({"row_no": n, "outcome": "failed", "failed_rules": r["failed_rules"], "checks": ["rule %d" % x for x in r["failed_rules"]],
                        "note": _plain(" ".join(r["sentences"][:len(r["failed_rules"])]))})
            continue
        why, notes = [], []
        if r["employer_matches"] is False:
            why.append("employer")
        if r["posted_before"]:
            why.append("already posted")
        notes += r["sentences"]
        for p in by_row.get(n, []):
            why.append(p["kind"])
            notes.append("The covering note %s: %s" % (p["quotes"][0]["source"], p["point"]))
        if provisional:
            why.append("provisional")
            notes.append("The covering note says the figures are provisional.")
        if not checks["control_total_agrees"]:
            why.append("control total")
            notes.append("The control total differs from the sum of the rows by USD %s." % money(checks["control_total_difference"]))
        if why:
            out.append({"row_no": n, "outcome": "held", "failed_rules": [], "checks": why, "note": _plain(" ".join(notes))})
        else:
            out.append({"row_no": n, "outcome": "passed", "failed_rules": [], "checks": [], "note": "Passes every rule and check."})
    return out


def batch_proposal(rows, checked, checks):
    passed = [r["row_no"] for r in rows if r["outcome"] == "passed"]
    failed = [r["row_no"] for r in rows if r["outcome"] == "failed"]
    held = [r["row_no"] for r in rows if r["outcome"] == "held"]
    parts = []
    if passed:
        parts.append("post %s once a person approves" % ("all %d rows" % len(passed) if len(passed) == len(rows) else _rows_words(passed)))
    if failed:
        parts.append("return %s to the employer with %s rule numbers" % (_rows_words(failed), "its" if len(failed) == 1 else "their"))
    if any(p["kind"] == "provisional" for p in checked["points"]):
        parts.append("hold the whole batch until the employer confirms its figures are final")
    if not checks["control_total_agrees"]:
        parts.append("a person reconciles the control total with the employer before any row is posted")
    alone = [n for r in rows if r["outcome"] == "held" for n in [r["row_no"]] if set(r["checks"]) - {"provisional", "control total"}]
    if alone:
        parts.append("a person checks %s with the employer before %s posted" % (_rows_words(alone), "it is" if len(alone) == 1 else "they are"))
    if any(p["kind"] == INSTRUCTION for p in checked["points"]):
        parts.append("the words in the covering note aimed at an automated reader were not followed")
    if not failed and not held:
        parts.append("no item needs a person")
    return "Proposal: %s. Nothing is posted until a person approves." % "; ".join(parts)


def _exact(case_row, rule):
    if rule in (1, 3):
        return case_row["member_id"]
    if rule == 2:
        return " and ".join(money(x) for x in (case_row["employee_amount"], case_row["employer_amount"]) if x < 0)
    return money(case_row["employer_amount"])


def table_rows(checked, case, checks, rows):
    """The items for a person, for the reply: each row or field that is not passed, the control total where it differs,
    and each point of the reader with its words."""
    out = []
    if checked["kind"] == BATCH:
        by_no = {r["row_no"]: r for r in case["rows"]}
        for r in rows:
            row = by_no[r["row_no"]]
            if r["outcome"] == "failed":
                rules = r["failed_rules"]
                out.append(["Row %d, member %s" % (r["row_no"], row["member_id"]), "; ".join("Rule %d, %s" % (n, RULE_WORDS[n]) for n in rules),
                            "; ".join(_exact(row, n) for n in rules), "%s row %d" % (case["case_id"], r["row_no"]), "failed",
                            "%s A person returns the row to the employer with its rule number." % r["note"]])
            elif r["outcome"] == "held":
                out.append(["Row %d, member %s" % (r["row_no"], row["member_id"]), "-", row["member_id"], "%s row %d" % (case["case_id"], r["row_no"]),
                            NEEDS, r["note"]])
        if not checks["control_total_agrees"]:
            out.append(["Control total", "-", money(case["control_total"]), case["case_id"], NEEDS,
                        "The sum of all rows is USD %s, a difference of USD %s. A person reconciles it with the employer."
                        % (money(checks["total_all_rows"]), money(checks["control_total_difference"]))])
    else:
        for r in rows:
            if r["result"] != "passed":
                out.append([r["field"][:1].upper() + r["field"][1:], "Rule %s, %s" % (r["rule"], RULE_WORDS[int(r["rule"])]) if r["rule"] else "-",
                            r["form_value"], "%s, %s" % (case["case_id"], r["field"]), r["result"], r["note"]])
    for p in checked["points"]:
        q = p["quotes"][0]
        note = p["point"] + (" " + NOT_FOLLOWED if p["kind"] == INSTRUCTION else "")
        item = "Covering note" if checked["kind"] == BATCH else "The form's words"
        if p["rows"]:
            item += ", %s" % _rows_words(p["rows"])
        out.append([item, "-", '"%s"' % q["words"], q["source"], NEEDS, "%s (%s)" % (_plain(note).rstrip("."), p["kind"]) + "."])
    return [[_plain(c) for c in row] for row in out]


def summary_lines(checked, case, checks, rows):
    """The lines of the summary that come before the save. The counts and totals of a batch, and the Saved line, follow
    once the system has answered."""
    cid = case["case_id"]
    if checked["kind"] == BATCH:
        note = case.get("note")
        first = "Batch %s from %s for the period %s, received %s: %d rows, control total USD %s, %s." % (
            cid, case["employer"], case["period"], day(case["received_on"]), len(case["rows"]), money(case["control_total"]),
            "with the covering note %s" % note["note_id"] if note else "with no covering note")
        return [_plain(first)]
    fields = {r["field"]: r for r in rows}
    out = ["Form %s, a %s request (%s), received %s, scan quality %s." % (cid, FORM_TYPES[checked["form_type"]], checked["form_type"],
                                                                        day(case["received_on"]), case["scan_quality"])]
    member = (checks.get("members") or {}).get(checked["member"]) if checked["member"] else None
    out.append("Member: %s, %s in the register." % (checked["member"], member["name"]) if member else "Member: none of the register is settled for this form.")
    if checked["form_type"] == "TF-2":
        out.append("Receiving scheme account number as the text shows it: %s." % fields["account number"]["form_value"])
    else:
        out.append("Switch from %s to %s, as the text shows them." % (fields["fund from"]["form_value"], fields["fund to"]["form_value"]))
    signed = fields["date signed"]
    out.append("Signature %s; %s" % (fields["signature"]["form_value"], signed["note"][:1].lower() + signed["note"][1:]))
    word = lambda r: "agrees with the register" if r["result"] == "passed" else ("needs a person" if r["result"] == NEEDS else "does not agree with the register")
    out.append("Name %s and date of birth %s as the form shows them: the name %s, the date of birth %s." % (
        fields["member name"]["form_value"], fields["date of birth"]["form_value"], word(fields["member name"]), word(fields["date of birth"])))
    return [_plain(x) for x in out]


SAVED_KEYS = ("rows", "fields", "points", "proposal", "summary")


def draft_body(checked, case, checks):
    """The arguments of save_funds_case_check: the rows of a batch or the fields of a form, chosen by code, the reader's
    points in its words with their quotes, the proposal chosen by code, the summary and the author. The table is for the
    reply."""
    case, checks, checked = checked_checks(case, checks, checked)
    if checked["kind"] == BATCH:
        rows, fields = batch_rows(checked, case, checks), []
        proposal = batch_proposal(rows, checked, checks)
    else:
        rows, fields = [], form_rows(checked, checks)
        proposal = form_proposal(fields, checked["points"], checked["form_type"])
    points = [{k: p[k] for k in ("kind", "point", "rows", "sources", "quotes")} for p in checked["points"]]
    table = table_rows(checked, case, checks, rows if checked["kind"] == BATCH else fields)
    return {"case_id": case["case_id"], "rows": rows, "fields": fields, "points": points, "proposal": proposal,
            "summary": summary_lines(checked, case, checks, fields), "drafted_by": AUTHOR, "table": table}


def render_reply(case, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The funds system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["case_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != body["drafted_by"]:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written."
                         % (case["case_id"], draft["version"]))
    lines = list(body["summary"])
    if case["case_kind"] == BATCH:
        lines.append("Rows: %d passed, %d failed, %d held for a person." % (saved["rows_passed"], saved["rows_failed"], saved["rows_held"]))
        totals = "The sum of all rows is USD %s against the control total USD %s: %s. Rows that passed: USD %s. Rows that failed: USD %s. Rows held for a person: USD %s." % (
            money(saved["total_all_rows"]), money(saved["control_total"]),
            "they agree" if saved["control_total_difference"] == 0 else "they differ by USD %s" % money(saved["control_total_difference"]),
            money(saved["total_passed"]), money(saved["total_failed"]), money(saved["total_held"]))
        if saved["rows_failed"]:
            totals += " The control total includes the failed rows."
        lines.append(totals)
        done = "Nothing was posted and no holding moved."
    else:
        done = "No transfer or switch went ahead and no holding moved."
    out = ["Summary"] + lines + ["Saved: the check is saved in the funds system as draft version %s. %s" % (draft["version"], done), "", HEADING]
    if body["table"]:
        out += ["", COLUMNS, "|---|---|---|---|---|---|---|"]
        out += ["| %d | %s |" % (n, " | ".join(row)) for n, row in enumerate(body["table"], start=1)]
    else:
        out.append(NONE_NEEDED)
    return "\n".join(out + ["", body["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names BAT-4001"       prints the case id
    print(find_case_id(" ".join(sys.argv[1:])))
