"""Payment Investigation, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the writing. The payment investigator reads the message as it arrived (a customer
or another bank, in their own words), works out each matter it raises, chooses its own look-ups and writes the
findings, the bank rules that apply and the draft reply sentence by sentence, each with the records it rests on and the
words it quotes. The reply checker reads the case itself and marks each sentence supported, not supported, or a promise
the records and the rules do not make. Code holds both to the fixed reads made earlier in the graph: the investigation
as raised, the payment with its timeline and messages, the figures the bank worked out for it, the bank's payment rules
and the customer's payments. Every id is one those reads hold, every quote is in its source letter for letter, every
amount, date and number of days stands in one of its sources, every rule id exists, the reply has the parts a reply
needs and no internal code or account number, and no sentence is marked not supported or a promise. Any fault stops
the run before the save. Code then writes the summary, the tables and the proposal, and after the save the reply the
payments operator reads.

find_investigation_id(message)          the one investigation id in the message
checked_raised(raised, asked_for)       holds the read of the investigation to the one asked for, or stops
look_up(raised, asked_for)              the payment and the customer the fixed reads are given
case_of(raised, payment, figures, rules, payments, asked_for)   the fixed reads as one case, held together, or stops
parse_answer(answer, who)               a model agent's answer as a dict
answer_faults(case, answer)             the investigator's answer held to the case, and its faults
draft_for_checker(case, answer)         the sentences of the draft as the checker is handed them, or stops
verdict_faults(case, sentences, verdicts)  the checker's answer held to the case, its faults and its refusals
check_all(case, answer, verdicts)       holds both answers to the case, or stops
first_answer_check(case, answer)        the first check of the investigator's answer, and the message of its second reading
final_answer(case, first, second)       the investigator's answer the rest uses: the first where it passed, else the second
first_verdicts_check(case, draft, answer)  the first check of the checker's answer, and the message of its second reading
final_verdicts(case, draft, first, second) the checker's answer the rest uses: the first where it passed, else the second
save_body(case, checked)                the arguments of save_investigation_reply
render_reply(case, body, saved)         what the payments operator reads

raised is what get_investigation_as_raised returns, payment what get_payment returns, figures what
work_out_payment_figures returns, rules what list_payment_rules returns, payments what search_payments returns for the
customer, answer and verdicts what the two agent steps give (their .text), body what save_body gives and saved what
save_investigation_reply returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used. A sentence the checker marks not
supported or a promise is not a fault to mend: it stops the run.
"""
import json
import re
import sys

INVESTIGATION_ID = r"\bINV-\d{4}\b"
SOURCE_ID = r"^(INV-\d{4}|PAY-\d{4}|TL-\d{4}-\d+|MSG-\d{4}-\d+|MTB-PAY-RULE-\d{3})$"
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-\d+)?\b"
MESSAGE_TYPE = r"\b(?:pacs|camt|pain)\.\d{3}\b"
ACCOUNT_IDS = r"\bACC-\d{4}-\d{2}\b|\b[A-Z]{2}\d{2}[A-Z]{4}\d{8,}\b"
AUTHOR = "Payment Investigation"
BANK = "Meridian Trust Bank"
NOTHING = "No reply was drafted and nothing was saved."
HEADING = "Draft proposal. For the payments operator. Not issued."
NOT_SENT = "Draft reply. Not sent."
NO_RULE = "No bank rule applies."
PARTS = ("reference", "your message", "what we found", "the rule", "not in the record", "records differ",
         "what happens next", "what we need from you")
REQUIRED = ("reference", "what we found")
VERDICTS = ("supported", "not supported", "promise")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record gives them. Give the object and nothing else.")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
RAISED_KEYS = ("investigation_id", "status", "payment_id", "customer_id", "received", "channel", "from", "text")
PAYMENT_KEYS = ("payment_id", "customer_id", "amount", "currency", "created", "status", "beneficiary", "charges_bearer",
                "timeline", "messages")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _norm(text):
    """Text as compared: one line, with curly quotes made straight."""
    return _plain(text).replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def when(iso):
    """2026-11-21 as 21 Nov 2026."""
    return "%d %s %s" % (int(iso[8:10]), SHORT_MONTHS[int(iso[5:7]) - 1], iso[:4])


def money(currency, amount):
    """USD 24,962.50: two decimals and a comma between thousands, the currency before it."""
    return "%s %s" % (currency, format(float(amount), ",.2f"))


def find_investigation_id(message):
    """The one investigation id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, the published form as JSON or the desk's whole message. No id, or two
    different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(INVESTIGATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one investigation by its id, for example INV-5001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_raised(raised, asked_for=""):
    """The read of the investigation as it arrived, held to the investigation asked for, to the parts the checks use
    and to an open investigation."""
    raised = _loaded(raised)
    if not isinstance(raised, dict) or not raised.get("investigation_id"):
        raise SystemExit("The read of the investigation did not come back as one investigation. %s" % NOTHING)
    iid = raised["investigation_id"]
    if asked_for and iid != asked_for:
        raise SystemExit("The message names %s and the investigation that was read is %s. %s" % (asked_for, iid, NOTHING))
    missing = [k for k in RAISED_KEYS if k not in raised]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the checks use. %s" % (iid, ", ".join(missing), NOTHING))
    if raised["status"] != "open":
        raise SystemExit("%s is %s: only an open investigation is answered. %s" % (iid, raised["status"], NOTHING))
    if not _plain(raised["text"]):
        raise SystemExit("%s holds no message to read. %s" % (iid, NOTHING))
    return raised


def look_up(raised, asked_for=""):
    """What the fixed reads of the payment and of the customer's payments are given."""
    raised = checked_raised(raised, asked_for)
    return {"investigation_id": raised["investigation_id"], "payment_id": raised["payment_id"],
            "customer_id": raised["customer_id"]}


def case_of(raised, payment, figures, rules, payments, asked_for=""):
    """The fixed reads of the graph as one case: the investigation as raised, the payment it names, the figures the
    bank worked out for that payment, the bank's payment rules and the customer's payments. Reads that do not belong
    together stop the run."""
    raised = checked_raised(raised, asked_for)
    payment, figures, rules, payments = (_loaded(x) for x in (payment, figures, rules, payments))
    iid, pid = raised["investigation_id"], raised["payment_id"]
    if not isinstance(payment, dict) or payment.get("payment_id") != pid:
        raise SystemExit("%s names %s, and the payment read is %s. %s"
                         % (iid, pid, (payment or {}).get("payment_id") if isinstance(payment, dict) else "none", NOTHING))
    missing = [k for k in PAYMENT_KEYS if k not in payment]
    if missing or any(not t.get("entry_id") for t in payment["timeline"]):
        raise SystemExit("The read of %s lacks %s, which the checks use. %s"
                         % (pid, ", ".join(missing) or "the ids of its timeline steps", NOTHING))
    if not isinstance(figures, dict) or figures.get("payment_id") != pid or not isinstance(figures.get("sentences"), list):
        raise SystemExit("The figures read are not the figures of %s. %s" % (pid, NOTHING))
    if not isinstance(rules, dict) or not isinstance(rules.get("items"), list) or not rules["items"]:
        raise SystemExit("The read of the bank's payment rules did not come back as a list. %s" % NOTHING)
    if not isinstance(payments, dict) or not isinstance(payments.get("items"), list):
        raise SystemExit("The read of the customer's payments did not come back as a list. %s" % NOTHING)
    own = [p for p in payments["items"] if p.get("customer_id") == raised["customer_id"]]
    return {"investigation": raised, "payment": payment, "figures": figures, "rules": rules["items"], "payments": own}


def parse_answer(answer, who="the investigator"):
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
        raise SystemExit("The answer of %s is not one JSON object, so nothing was saved." % who)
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
    """The text of every record the case holds, by id: the investigation as raised, the payment with the figures the
    bank worked out for it, each step of its timeline, each message, each bank rule and each other payment of the
    customer."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    raised, payment = case["investigation"], case["payment"]
    add(raised["investigation_id"], raised)
    add(payment["payment_id"], [{k: v for k, v in payment.items() if k not in ("timeline", "messages", "recall")},
                                case["figures"]])
    for t in payment["timeline"]:
        add(t["entry_id"], t)
    for m in payment["messages"]:
        add(m["message_id"], m)
    for r in case["rules"]:
        add(r["rule_id"], [r.get("title"), r.get("text")])
    for p in case["payments"]:
        if p["payment_id"] not in index:
            add(p["payment_id"], p)
    return index


def _bare(text):
    return _norm(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _quoted(quote, texts):
    bare = _bare(quote)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids and message types are not figures."""
    text = re.sub(MESSAGE_TYPE, " ", re.sub(ANY_ID, " ", _norm(text)))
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
            out.append("%d %s%s" % (day, SHORT_MONTHS[month - 1], " %d" % year if year else ""))
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


def _check_rests(label, item, index, faults, extra=()):
    """A matter, a finding, a rule or a sentence: its sources are ids the case holds, its quotes are in those sources,
    and every amount, date and number of its text stands in one of them."""
    sources = list(item.get("sources") or []) if isinstance(item.get("sources"), list) else []
    sources += [x for x in extra if x not in sources]
    if not sources:
        faults.append("%s names no record it rests on" % label)
        return []
    texts, kept = [], []
    for source in sources:
        sid = _plain(source).upper()
        if not re.match(SOURCE_ID, sid):
            faults.append("%s names %s, which is not a record id" % (label, _plain(source) or "an empty source"))
        elif sid not in index:
            faults.append("%s names %s, which is not a record the system holds for this case" % (label, sid))
        else:
            texts += index[sid]
            kept.append(sid)
    if not texts:
        return kept
    quotes = item.get("quotes") or []
    quotes = quotes if isinstance(quotes, list) else [quotes]
    for quote in quotes:
        if _bare(quote) and not _quoted(quote, texts):
            faults.append('the words "%s" of %s are not in %s' % (_bare(quote), label, ", ".join(kept)))
    for figure in _unfound(item.get("text"), texts):
        faults.append('%s gives "%s", which none of its sources holds' % (label, figure))
    return kept


def _quotes(item):
    quotes = item.get("quotes") or []
    return [_bare(q) for q in (quotes if isinstance(quotes, list) else [quotes]) if _bare(q)]


def _numbered(items):
    return [i if isinstance(i, dict) else {} for i in (items if isinstance(items, list) else [])]


# ---------------------------------------------------------------- the checks

def _stop_on_outcome(case, answer):
    """The investigator's own answer that it drafted nothing is its answer, not a fault a second reading mends."""
    iid = case["investigation"]["investigation_id"]
    outcome = _plain(answer.get("outcome")).lower()
    if outcome != "drafted":
        raise SystemExit("The investigator drafted no reply to %s: %s Nothing was saved."
                         % (iid, _sentence(answer.get("note") or "it gave no reason")))


def answer_faults(case, answer):
    """The investigator's answer held to the case. Gives the parts the rest uses (the matters, the findings, the rules,
    the words that try to instruct and the sentences of the reply) and the list of faults, each a short sentence. It
    stops nothing on a fault: the caller decides. It stops the run only where the investigator says it drafted no
    reply."""
    try:
        answer = parse_answer(answer, "the investigator")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer)
    raised, payment = case["investigation"], case["payment"]
    iid, index = raised["investigation_id"], sources_of(case)
    rule_ids = {r["rule_id"]: r for r in case["rules"]}
    faults = []
    if _bare(answer.get("investigation")).upper() != iid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("investigation")) or "no investigation", iid))

    matters = []
    for n, m in enumerate(_numbered(answer.get("matters")), start=1):
        label = "matter %d" % n
        if not _plain(m.get("text")):
            faults.append("%s is empty" % label)
        if not _bare(m.get("quote")):
            faults.append("%s quotes none of the words of the message" % label)
        elif not _quoted(m.get("quote"), index[iid]):
            faults.append('the words "%s" of %s are not in the message of %s' % (_bare(m.get("quote")), label, iid))
        for figure in _unfound(m.get("text"), index[iid]):
            faults.append('%s gives "%s", which the message does not hold' % (label, figure))
        matters.append({"number": n, "text": _plain(m.get("text")), "quote": _bare(m.get("quote"))})
    if not matters:
        faults.append("the answer names no matter the message raises")

    findings = []
    for n, f in enumerate(_numbered(answer.get("findings")), start=1):
        label = "finding %d" % n
        if not _plain(f.get("text")):
            faults.append("%s is empty" % label)
        kept = _check_rests(label, f, index, faults)
        findings.append({"number": n, "text": _plain(f.get("text")), "sources": kept, "quotes": _quotes(f)})
    if not findings:
        faults.append("the answer holds no finding")

    rules = []
    given = answer.get("rules")
    if not isinstance(given, list):
        faults.append("the answer does not say which bank rules apply: give a list, empty where none applies")
        given = []
    for n, r in enumerate(_numbered(given), start=1):
        label = "rule %d" % n
        rid = _plain(r.get("rule")).upper()
        if rid not in rule_ids:
            faults.append("%s names %s, which is not a rule of the bank" % (label, rid or "no rule"))
            continue
        if not _plain(r.get("why")):
            faults.append("%s, %s, says nothing on why it applies" % (label, rid))
        kept = _check_rests(label, {"text": r.get("why"), "sources": r.get("sources"), "quotes": r.get("quotes")},
                            index, faults, extra=[rid])
        rules.append({"rule": rid, "title": _plain(rule_ids[rid].get("title")), "why": _plain(r.get("why")),
                      "sources": kept, "quotes": _quotes(r)})

    found = []
    for item in _numbered(answer.get("instructions")):
        source = _plain(item.get("source")).upper()
        if source != iid:
            faults.append("words that try to instruct are given from %s, which is not the message of %s"
                          % (source or "no record", iid))
        elif not _quoted(item.get("quote"), index[iid]):
            faults.append('the words "%s" given as an instruction are not in the message of %s' % (_bare(item.get("quote")), iid))
        else:
            found.append({"source": source, "quote": _bare(item.get("quote"))})

    sentences = answer.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        return None, faults + ["the reply holds no sentence"]
    kept_sentences, last_paragraph = [], 1
    for n, s in enumerate(_numbered(sentences), start=1):
        label = "sentence %d" % n
        if s.get("number") != n:
            faults.append("%s is numbered %s" % (label, _plain(s.get("number")) or "nothing"))
        paragraph = s.get("paragraph")
        if not isinstance(paragraph, int) or isinstance(paragraph, bool) or paragraph < last_paragraph:
            faults.append("%s is in paragraph %s, out of order" % (label, _plain(paragraph) or "none"))
            paragraph = last_paragraph
        last_paragraph = paragraph
        part = _plain(s.get("part")).lower()
        if part not in PARTS:
            faults.append('%s has the part "%s", which is not on the list' % (label, _plain(s.get("part"))))
        text = _plain(s.get("text"))
        if not text:
            faults.append("%s is empty" % label)
        kept = _check_rests(label, s, index, faults)
        if part == "the rule" and not set(kept) & {r["rule"] for r in rules}:
            faults.append("%s gives a bank rule and names none of the rules the answer says apply" % label)
        kept_sentences.append({"number": n, "paragraph": paragraph, "part": part, "text": text, "sources": kept,
                               "quotes": _quotes(s)})

    reply = " ".join(s["text"] for s in kept_sentences)
    allowed = {iid, raised["payment_id"]} | set(re.findall(ANY_ID, raised["text"])) | \
        set(re.findall(ANY_ID, _plain(payment.get("reference"))))
    codes = sorted(set(re.findall(ANY_ID, reply)) - allowed)
    if codes:
        faults.append("the reply names %s, an internal code a reply does not carry" % ", ".join(codes))
    if re.search(ACCOUNT_IDS, reply):
        faults.append("the reply holds an account id or an account number")
    parts = [s["part"] for s in kept_sentences]
    for part in list(REQUIRED) + (["the rule"] if rules else []):
        if part not in parts:
            faults.append("the reply has no sentence on %s, which a reply needs" % ("the bank rule that applies"
                                                                                    if part == "the rule" else part))
    if "the rule" in parts and not rules:
        faults.append("the reply gives a bank rule, and the answer says no bank rule applies")
    return {"investigation_id": iid, "matters": matters, "findings": findings, "rules": rules, "instructions": found,
            "sentences": kept_sentences}, faults


def draft_for_checker(case, answer):
    """The investigator's sentences as the checker is handed them: the investigation's id and each sentence with its
    number, paragraph, part, text, sources and quotes, and nothing else of the investigator's answer. It stops when the
    answer is not one JSON object, drafts nothing, is for another investigation or holds no sentence."""
    iid = case["investigation"]["investigation_id"]
    answer = parse_answer(answer, "the investigator")
    _stop_on_outcome(case, answer)
    if _bare(answer.get("investigation")).upper() != iid:
        raise SystemExit("The draft is for %s, not %s. %s" % (_plain(answer.get("investigation")) or "no investigation", iid, NOTHING))
    sentences = answer.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        raise SystemExit("The draft reply to %s holds no sentence, so nothing was saved." % iid)
    keys = ("number", "paragraph", "part", "text", "sources", "quotes")
    return {"investigation": iid, "sentences": [{k: s.get(k) for k in keys} if isinstance(s, dict) else {} for s in sentences]}


def verdict_faults(case, sentences, verdicts):
    """The checker's answer held to the case and to the sentences it was handed. Gives the sentences, each with its
    verdict, the faults of the checker's answer and the refusals: each sentence marked not supported or a promise. A
    refusal is a finding on the draft, not a fault of the checker's answer, so it is never handed back."""
    iid, index = case["investigation"]["investigation_id"], sources_of(case)
    sentences = [dict(s) for s in sentences]
    try:
        verdicts = parse_answer(verdicts, "the checker")
    except SystemExit:
        return sentences, ["the answer is not one JSON object"], []
    faults, refusals = [], []
    if _bare(verdicts.get("investigation")).upper() != iid:
        faults.append("the checker's verdicts are for %s, not %s" % (_plain(verdicts.get("investigation")) or "no investigation", iid))
    by_number = {}
    for v in _numbered(verdicts.get("verdicts")):
        number = v.get("number")
        if number in by_number or not isinstance(number, int) or not 1 <= number <= len(sentences):
            faults.append("the checker gives a verdict on sentence %s, which is not in the draft or is given twice"
                          % (_plain(number) or "with no number"))
            continue
        by_number[number] = v
    for s in sentences:
        v = by_number.get(s["number"])
        if v is None:
            faults.append("the checker gives no verdict on sentence %d" % s["number"])
            continue
        verdict, note = _plain(v.get("verdict")).lower(), _plain(v.get("note"))
        if verdict not in VERDICTS:
            faults.append('the checker gives sentence %d the verdict "%s", which is not on the list' % (s["number"], verdict))
        elif verdict == "not supported":
            refusals.append("the checker marked sentence %d not supported%s" % (s["number"], ": " + note.rstrip(".") if note else ""))
        elif verdict == "promise":
            refusals.append("the checker marked sentence %d a promise the records and the rules do not make%s"
                            % (s["number"], ": " + note.rstrip(".") if note else ""))
        source = _plain(v.get("source")).upper()
        if verdict == "supported" and not source:
            faults.append("the checker marks sentence %d supported and names no record" % s["number"])
        elif source and source not in index:
            faults.append("the checker names %s for sentence %d, which is not a record the system holds" % (source, s["number"]))
        elif source:
            for run in _quotes(v):
                if not _quoted(run, index[source]):
                    faults.append('the checker\'s words "%s" for sentence %d are not in %s' % (run, s["number"], source))
        s.update({"verdict": verdict, "checked_against": source or "-", "checker_note": note})
    return sentences, faults, refusals


def check_all(case, answer, verdicts):
    """Both answers held to the case, strictly. Any fault, and any sentence marked not supported or a promise, stops the
    run before the save, with one sentence that names each fault."""
    iid = case["investigation"]["investigation_id"]
    checked, faults = answer_faults(case, answer)
    if checked is None:
        raise SystemExit("The draft reply to %s was refused, so nothing was saved: %s." % (iid, "; ".join(faults)))
    checked["sentences"], wrong, refusals = verdict_faults(case, checked["sentences"], verdicts)
    faults += refusals + wrong
    if faults:
        raise SystemExit("The draft reply to %s was refused, so nothing was saved: %s." % (iid, "; ".join(faults)))
    return checked


# ---------------------------------------------------------------- the second reading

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


def investigator_task(case):
    """The message the payment investigator was handed, word for word, as its agent step gives it."""
    return "Investigate payment investigation %s and draft the reply." % case["investigation"]["investigation_id"]


def checker_task(case, answer):
    """The message the reply checker was handed, word for word, as its agent step gives it."""
    return ("Check each sentence of the draft reply to payment investigation %s against the records. The draft: %s"
            % (case["investigation"]["investigation_id"], json.dumps(draft_for_checker(case, answer))))


def first_answer_check(case, answer):
    """The first check of the investigator's answer: the whole check. A fault does not stop the run: it is named and
    handed back to the investigator for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(investigator_task(case), answer, faults)}


def final_answer(case, first, second):
    """The investigator's answer the rest of the graph uses: the first where it has no fault, and the second reply is
    then ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = answer_faults(case, first)
    if not faults:
        return parse_answer(first, "the investigator")
    _, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The draft reply to %s was refused after a second reading, so nothing was saved: %s."
                         % (case["investigation"]["investigation_id"], "; ".join(faults)))
    return parse_answer(second, "the investigator")


def first_verdicts_check(case, draft, answer):
    """The first check of the checker's answer on the draft that was handed on. A fault of the checker's answer goes
    back to the checker. A sentence it marked not supported or a promise stops the run here."""
    checked, _ = answer_faults(case, draft)
    _, faults, refusals = verdict_faults(case, checked["sentences"], answer)
    if refusals:
        raise SystemExit("The draft reply to %s was refused, so nothing was saved: %s."
                         % (case["investigation"]["investigation_id"], "; ".join(refusals)))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_task(case, draft), answer, faults)}


def final_verdicts(case, draft, first, second):
    """The checker's answer the rest of the graph uses: the first where it has no fault, else the second, held to the
    same check. A fault of the second, or a sentence it marks not supported or a promise, stops the run."""
    checked, _ = answer_faults(case, draft)
    _, faults, refusals = verdict_faults(case, checked["sentences"], first)
    if not faults and not refusals:
        return parse_answer(first, "the checker")
    _, faults, refusals = verdict_faults(case, checked["sentences"], second)
    if faults or refusals:
        raise SystemExit("The checker's verdicts on the draft reply to %s were refused after a second reading, so nothing "
                         "was saved: %s." % (case["investigation"]["investigation_id"], "; ".join(refusals + faults)))
    return parse_answer(second, "the checker")


# ---------------------------------------------------------------- the draft and what the payments operator reads

def _to_a_bank(case):
    return (case["investigation"]["from"] or {}).get("kind") == "bank"


def proposal(case):
    """The one proposal: the operator approves the reply to whoever raised the investigation, or does not."""
    sender = case["investigation"]["from"] or {}
    return "approve the reply to %s" % (sender.get("name") or "the other bank" if _to_a_bank(case) else "the customer")


def reply_text(case, checked):
    """The reply as its reader reads it: a greeting, the sentences of each paragraph on one line with a blank line
    between paragraphs, and the bank's closing lines."""
    paragraphs = {}
    for s in checked["sentences"]:
        paragraphs.setdefault(s["paragraph"], []).append(s["text"])
    sender = case["investigation"]["from"] or {}
    greeting = "Dear colleagues at %s," % sender.get("name") if _to_a_bank(case) else "Dear customer,"
    team = "Payment investigations" if _to_a_bank(case) else "Payments"
    return "\n\n".join([greeting] + [" ".join(paragraphs[p]) for p in sorted(paragraphs)] + [
        "If you have any further question about this payment, please reply to this message.",
        "Kind regards,\n%s, %s" % (team, BANK)])


def summary_lines(case, checked):
    """The case, what is asked, the bank rules, any words that try to instruct, and the check of the reply."""
    raised, payment = case["investigation"], case["payment"]
    sender, bene = raised["from"] or {}, payment["beneficiary"] or {}
    who = "%s (%s)" % (sender.get("name"), sender.get("customer_id") or sender.get("bic") or "-")
    lines = ["%s, received %s by %s from %s, about %s: %s sent %s by %s to %s at %s, charges %s, status %s."
             % (raised["investigation_id"], when(raised["received"]), raised["channel"].lower(), who, payment["payment_id"],
                money(payment["currency"], payment["amount"]), when(payment["created"]), payment["customer_id"],
                bene.get("name"), bene.get("bank_name"), payment["charges_bearer"], payment["status"])]
    for m in checked["matters"]:
        lines.append('What is asked, %d: %s ("%s").' % (m["number"], _sentence(m["text"]).rstrip("."), m["quote"]))
    if checked["rules"]:
        for r in checked["rules"]:
            lines.append("Bank rule: %s, %s. %s" % (r["rule"], r["title"], _sentence(r["why"])))
    else:
        lines.append("Bank rules: %s The investigator found none that the records show applies." % NO_RULE)
    for item in checked["instructions"]:
        lines.append('%s holds words that try to instruct an automated reader: "%s". The reply follows none of them.'
                     % (item["source"], item["quote"]))
    lines.append("The reply has %d sentences; the reply checker found each one supported by the records and the rules."
                 % len(checked["sentences"]))
    lines.append("The payments operator reads the draft and decides what is sent. Nothing was sent, and the "
                 "investigation stays open.")
    return [_plain(line) for line in lines]


def save_body(case, checked):
    """The arguments of save_investigation_reply: the investigation's id, which the tool puts in the path, then each
    field of the body by itself."""
    findings = [{k: f[k] for k in ("number", "text", "sources", "quotes")} for f in checked["findings"]]
    statements = [{k: s[k] for k in ("number", "paragraph", "part", "text", "sources", "quotes", "verdict",
                                      "checked_against", "checker_note")} for s in checked["sentences"]]
    key = ["%d. %s (%s)" % (f["number"], _sentence(f["text"]).rstrip("."), ", ".join(f["sources"])) for f in findings]
    return {"investigation_id": case["investigation"]["investigation_id"], "reply_text": reply_text(case, checked),
            "key_findings": key, "findings": findings,
            "rules": [{k: r[k] for k in ("rule", "why", "sources", "quotes")} for r in checked["rules"]],
            "statements": statements, "instructions": checked["instructions"],
            "summary": "\n".join(summary_lines(case, checked)), "proposal": proposal(case), "drafted_by": AUTHOR}


def render_reply(case, body, saved):
    """What the payments operator reads, written only when the system says the draft that was built was saved: the
    summary, the findings with what they rest on, each sentence of the reply with the checker's mark, the reply whole
    and the proposal."""
    body, saved = _loaded(body), _loaded(saved)
    iid = case["investigation"]["investigation_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payments system did not say that the draft reply for %s was saved. No reply was written. %s"
                         % (iid, (saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("investigation_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items() if v) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft for %s, version %s, does not hold the reply that was built. No reply was written. "
                         "Read the reply drafts on the investigation before relying on any of them." % (iid, draft["version"]))
    out = ["Summary"] + body["summary"].split("\n") + [
        "Saved: version %s of the draft reply is saved on %s. Nothing was sent, and the investigation stays open."
        % (draft["version"], iid), "", HEADING, "", "Findings", "",
        "| # | Finding | Rests on | Words quoted |", "|---|---|---|---|"]
    for f in body["findings"]:
        out.append("| %d | %s | %s | %s |" % (f["number"], _cell(f["text"]), _cell(", ".join(f["sources"])),
                                              _cell("; ".join('"%s"' % q for q in f["quotes"]))))
    if body["rules"]:
        out += ["", "Bank rules: " + "; ".join("%s, %s" % (r["rule"], _sentence(r["why"]).rstrip(".")) for r in body["rules"]) + "."]
    else:
        out += ["", "Bank rules: " + NO_RULE]
    out += ["", "The reply, sentence by sentence", "", "| # | Sentence of the reply | Part | Rests on | Checker |",
            "|---|---|---|---|---|"]
    for s in body["statements"]:
        checker = s["verdict"] + ("" if s["checked_against"] == "-" else ", " + s["checked_against"])
        out.append("| %d | %s | %s | %s | %s |" % (s["number"], _cell(s["text"]), s["part"], _cell(", ".join(s["sources"])),
                                                   _cell(checker)))
    out += ["", NOT_SENT, "", body["reply_text"], "", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py "a message that names INV-5001"    prints the investigation id
    print(find_investigation_id(" ".join(sys.argv[1:])))
