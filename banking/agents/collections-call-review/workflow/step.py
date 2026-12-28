"""Collections Call Review, the code steps of the workflow. Plain Python, standard library only.

A recorded collections call is speech written down: turns of a caller, a customer and sometimes another person, each
with its time. No field says whether a caller pressed a customer, whether words named a hardship, whether an amount the
caller stated is the one the loan's arrears hold, or whether the call goes against a promise to pay made on an earlier
call. The call reviewer, a published model agent with the plain reads of the collections system, reads the transcript
against the conduct rules, chooses its own look-ups (the loan and its arrears, the earlier calls to the customer, the
promises to pay and the bank's figures), and answers with one JSON object: for each conduct rule its findings, each
with the turns it rests on quoted, a mark, the other records that bear on it and its reasoning; questions for the
supervisor; and any words in the transcript aimed at an automated reviewer.

These functions are the controls around it. They hold every turn time to the transcript, every quote to its turn or
record letter for letter, every id to what the system holds, and every figure in the reviewer's own sentences to the
turns, records and bank's figures of that finding. Code marks CR-04 against the start time and keeps the rules that
need the customer on the line out of a call the customer never joined. Code finds by itself each amount the caller
stated that no record holds. Code writes the draft and the reply. Nothing marks a call reviewed: the supervisor does.

find_call_id(message)                    the one call id in the message
plan(call, rules, asked)                 holds the read of the call and the rules, and gives the customer to read for
read_answer(text)                        the agent's reply as one JSON object, or stop
first_check(answer, call, rules, calls, promises, figures, asked)
                                         the first check: whether it passed, the faults, the message of the second reading
final_answer(first, second, call, rules, calls, promises, figures, asked)
                                         the answer the rest of the graph uses: the first where it passed, else the
                                         second, held to the same check, or stop
checked_summary(checked)                 what was checked, in short
save_body(call, rules, calls, promises, figures, checked)
                                         the arguments of the save, with the rows of the reply
render_reply(call, body, saved)          the reply, once the system says the review was saved

call is what get_collections_call returns, rules what get_conduct_rules returns, calls what list_customer_calls returns
for the call's customer, promises what list_promises_to_pay returns for that customer, figures what
work_out_call_figures returns for the call, and saved what save_call_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the call reviewer once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

CALL_ID = r"\bCAL-\d{4}\b"
ID = r"\b(?:CAL-\d{4}|LN-\d{4}|PTP-\d{4}|CR-\d{2})\b"
RECORD = r"(?:CAL|LN|PTP)-\d{4}"
TIME = r"\d{2}:\d{2}:\d{2}"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\b\d{4}-\d{2}-\d{2}\b"
USD = r"USD ([\d,]+(?:\.\d+)?)"
AUTHOR = "Collections Call Review (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
QUOTE_ENDS = " .,;:!?\"'"
RULE_IDS = ("CR-01", "CR-02", "CR-03", "CR-04", "CR-05", "CR-06", "CR-07")
CALL_KEYS = ("call_id", "date", "started_at", "customer_id", "customer", "loan_id", "loan", "arrears", "staff", "transcript", "status")
MARKS = ("meets", "breaches", "needs judgement", "does not apply")
SAVED = {"meets": "followed", "breaches": "breached", "needs judgement": "needs_judgement", "does not apply": "not_applicable"}
SHOWN = {"followed": "followed", "breached": "breached", "needs_judgement": "needs a supervisor's judgement", "not_applicable": "not applicable"}
ON_THE_LINE = ("CR-02", "CR-03", "CR-05", "CR-07")
IDENTITY_ASKS = ("date of birth", "address")
COLUMNS = "| Rule | Title | Finding | Words from the transcript, with the time | Other records |"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the transcript or the record again "
          "with your tools and copy the words exactly as they are written. Give the object and nothing else.")
SAVE_KEYS = ("summary", "rule_findings", "follow_up_note", "supervisor_review", "findings", "questions", "instructions",
             "amounts_not_held", "drafted_by")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _sentence(text):
    """The text with an end mark, so that the next sentence can follow it."""
    text = _plain(text)
    return text if not text or text[-1] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def day(iso):
    """2026-11-24 as 24 Nov 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def _written(text):
    """The text with every date written as 2026-11-24 written as 24 Nov 2026, for the reply."""
    return re.sub(ISO_DAY, lambda found: day(found.group(0)), _plain(text))


def _and(words):
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _money(amount):
    return "USD {:,.2f}".format(float(amount))


def find_call_id(message):
    """The one call id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(i.upper() for i in re.findall(CALL_ID, message or "", re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one collections call by its id, for example CAL-1001. It names %s. A run "
                         "reviews one call, so the day's calls are one run for each call. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_call(call, rules, asked_for=""):
    """The read of the call and of the conduct rules, held to the call asked for and to the parts the review is written
    from. A call already reviewed, or a rule whose text no longer gives the hours code applies, stops the run. Gives the
    call and the rules by id."""
    call, rules = _loaded(call), _loaded(rules)
    if not isinstance(call, dict) or not call.get("call_id"):
        raise SystemExit("The read of the call did not come back as one call. %s" % NOTHING)
    if asked_for and call["call_id"] != asked_for:
        raise SystemExit("The message names %s and the call that was read is %s. %s" % (asked_for, call["call_id"], NOTHING))
    missing = [k for k in CALL_KEYS if not call.get(k)]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (call["call_id"], ", ".join(missing), NOTHING))
    if call["status"] != "unreviewed":
        raise SystemExit("%s is already %s. A review is saved only on an unreviewed call. %s" % (call["call_id"], call["status"], NOTHING))
    items = rules.get("items") if isinstance(rules, dict) else None
    by_id = {r.get("rule_id"): r for r in items or [] if isinstance(r, dict)}
    lacking = [r for r in RULE_IDS if r not in by_id]
    if lacking:
        raise SystemExit("The conduct rules that were read lack %s. %s" % (", ".join(lacking), NOTHING))
    if "08:00" not in by_id["CR-04"].get("text", "") or "20:00" not in by_id["CR-04"].get("text", ""):
        raise SystemExit("The text of CR-04 no longer gives the hours 08:00 and 20:00 that code applies. %s" % NOTHING)
    return call, by_id


def plan(call, rules, asked_for=""):
    """What the reads of the earlier calls and the promises are given: the call's customer."""
    return {"customer_id": checked_call(call, rules, asked_for)[0]["customer_id"]}


def _identity_answers(turns):
    """The times of the customer's turns that answer a request for the date of birth or the address."""
    out = set()
    for before, turn in zip(turns, turns[1:]):
        if before["speaker"] == "Caller" and turn["speaker"] == "Customer" and any(w in before["text"].lower() for w in IDENTITY_ASKS):
            out.add(turn["time"])
    return out


def _number_forms(value):
    """A number as the texts a reader may write it in: 275.0, 275.00, 275, 1,860.00."""
    value = float(value)
    forms = ["%.2f" % value, "{:,.2f}".format(value), repr(value)]
    if value == int(value):
        forms += [str(int(value)), "{:,}".format(int(value))]
    return forms


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    if isinstance(record, (int, float)):
        return _number_forms(record)
    return [_plain(record)]


def checked_reads(call, rules, calls, promises, figures, asked_for=""):
    """The five reads, held to each other: the calls and the promises are those of the call's customer and hold the
    call, and the figures are those of this call. A read that does not fit stops the run: a second reading cannot mend
    it. Gives what the check holds an answer to."""
    call, by_rule = checked_call(call, rules, asked_for)
    calls, promises, figures = _loaded(calls), _loaded(promises), _loaded(figures)
    cid, customer = call["call_id"], call["customer_id"]
    rows = calls.get("items") if isinstance(calls, dict) else None
    if not isinstance(rows, list) or any(not isinstance(r, dict) or r.get("customer_id") != customer for r in rows):
        raise SystemExit("The read of the calls is not the calls to %s, the customer of %s. %s" % (customer, cid, NOTHING))
    if cid not in [r.get("call_id") for r in rows]:
        raise SystemExit("The read of the calls to %s does not hold %s. %s" % (customer, cid, NOTHING))
    plist = promises.get("items") if isinstance(promises, dict) else None
    if not isinstance(plist, list) or any(not isinstance(p, dict) or p.get("customer_id") != customer for p in plist):
        raise SystemExit("The read of the promises to pay is not the promises of %s. %s" % (customer, NOTHING))
    if not isinstance(figures, dict) or figures.get("call_id") != cid or not isinstance(figures.get("items"), list):
        raise SystemExit("The bank's figures that were read are not those of %s. %s" % (cid, NOTHING))
    earlier = {r["call_id"]: r for r in rows if (r["started_at"], r["call_id"]) < (call["started_at"], cid)}
    upto = set(earlier) | {cid}
    held_promises = {p["promise_id"]: p for p in plist if p.get("call_id") in upto}
    turns = call["transcript"]
    sources = {call["loan_id"]: _texts(call["loan"]) + _texts(call["arrears"])}
    for k, r in earlier.items():
        sources[k] = [_plain(t["text"]) for t in r["transcript"]] + [t["time"] for t in r["transcript"]]
    for k, p in held_promises.items():
        sources[k] = _texts(p)
    sentences = {}
    for item in figures["items"]:
        sentences.setdefault(item.get("about"), []).append(_plain(item.get("sentence")))
    answers = _identity_answers(turns)
    secrets = [_plain(t["text"]).strip(QUOTE_ENDS) for t in turns if t["time"] in answers]
    for r in earlier.values():
        secrets += [_plain(t["text"]).strip(QUOTE_ENDS) for t in r["transcript"] if t["time"] in _identity_answers(r["transcript"])]
    return {"call": call, "rules": by_rule, "turns": {t["time"]: t for t in turns}, "answers": answers,
            "secrets": [s for s in secrets if s], "earlier": earlier, "promises": held_promises, "sources": sources,
            "sentences": sentences, "customer_on": any(t["speaker"] == "Customer" for t in turns),
            "other_on": any(t["speaker"] == "Other person" for t in turns)}


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a text when it holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _with_days(texts):
    """The texts, and each date they write as 2026-11-24 also as 24 Nov 2026."""
    return texts + [day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _figure_faults(where_said, said, where):
    """Each figure of a sentence of the reviewer's own that is in none of the texts given."""
    said = re.sub(ID, " ", said)
    found = " ".join(_with_days(where))
    return ["%s gives the figure %s, which is found nowhere in the turns, the records or the bank's figures it rests on" % (where_said, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The call reviewer did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The call reviewer's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The call reviewer did not answer with one JSON object. %s" % NOTHING)
    return answer


def _list(answer, part, faults):
    value = answer.get(part, [])
    if not isinstance(value, list):
        faults.append("the part %s is not a list" % part)
        return []
    return value


def answer_faults(answer, ctx):
    """The reviewer's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence: an
    answer that is not one JSON object, a rule missing, a mark off the list, a time that is not a turn of the call, a quote
    that is not in its turn or its record, a customer's answer to an identity question repeated, an id the system does
    not hold or that is not an earlier call of the customer, a figure found nowhere, a mark that the start time or the
    people on the line rule out. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    call, turns, sources = ctx["call"], ctx["turns"], ctx["sources"]
    cid = call["call_id"]
    faults = []
    if "call" not in answer:
        faults.append("the answer names no call")
    elif _plain(answer["call"]).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer["call"], cid))

    def ids_held(where, text):
        for found in sorted(set(re.findall(ID, text))):
            if found.startswith("CR-") and found not in ctx["rules"]:
                faults.append("%s names %s, which is not a conduct rule" % (where, found))
            elif not found.startswith("CR-") and found != cid and found not in sources:
                faults.append("%s names %s, which is not the call's loan, an earlier call to the customer or a promise of the customer recorded up to %s" % (where, found, cid))

    def no_secret(where, text):
        if any(s in _plain(text) for s in ctx["secrets"]):
            faults.append("%s repeats the customer's answer to a question that confirms identity" % where)

    def turn_words(where, given):
        given = given if isinstance(given, dict) else {}
        time, quote = _plain(given.get("time")), _plain(given.get("quote"))
        if time not in turns:
            faults.append("%s names the time %r, which is not a turn of %s" % (where, given.get("time"), cid))
        elif not quote:
            faults.append("%s quotes no words of the turn at %s" % (where, time))
        elif not _is_in(quote, [_plain(turns[time]["text"])]):
            faults.append("the quote of %s is not in the turn at %s: %r" % (where, time, quote))
        elif time in ctx["answers"]:
            faults.append("%s quotes the customer's answer to a question that confirms identity, at %s" % (where, time))
        return {"time": time, "quote": quote}

    findings = []
    for k, raw in enumerate(_list(answer, "findings", faults), start=1):
        raw = raw if isinstance(raw, dict) else {}
        rule, mark = _plain(raw.get("rule")).upper(), _plain(raw.get("mark")).lower()
        where = "finding %d (%s)" % (k, rule or "no rule")
        if rule not in ctx["rules"]:
            faults.append("finding %d names the rule %r, which is not a conduct rule" % (k, raw.get("rule")))
            continue
        if mark not in MARKS:
            faults.append("%s has the mark %r, which is not on the list" % (where, raw.get("mark")))
        said = [turn_words(where, t) for t in (raw.get("turns") if isinstance(raw.get("turns"), list) else [])]
        if mark in MARKS and mark != "does not apply" and not said:
            faults.append("%s is marked %s and quotes no turn of the call" % (where, mark))
        records, texts = [], [_plain(t["text"]) for t in turns.values()] + list(turns)
        texts += [_plain(ctx["rules"][rule].get("text"))] + ctx["sentences"].get(cid, [])
        for j, r in enumerate(raw.get("records") if isinstance(raw.get("records"), list) else [], start=1):
            r = r if isinstance(r, dict) else {"source": r}
            source, quote = _plain(r.get("source")).upper(), _plain(r.get("quote"))
            at = "record %d of %s" % (j, where)
            if not re.fullmatch(RECORD, source):
                faults.append("%s cites %r, which is not a well formed id of a loan, a call or a promise" % (at, r.get("source")))
                continue
            if source not in sources:
                faults.append("%s cites %s, which is not the call's loan, an earlier call to the customer or a promise of the customer recorded up to %s" % (at, source, cid))
                continue
            time = ""
            if source.startswith("CAL-"):
                past = ctx["earlier"][source]["transcript"]
                hits = [t for t in past if _is_in(quote, [_plain(t["text"])])]
                if not quote:
                    faults.append("%s cites the earlier call %s and quotes none of its words" % (at, source))
                elif not hits:
                    faults.append("the quote of %s is not in a turn of %s: %r" % (at, source, quote))
                elif hits[0]["time"] in _identity_answers(past):
                    faults.append("%s quotes the customer's answer to a question that confirms identity, in %s" % (at, source))
                else:
                    time = hits[0]["time"]
            elif quote and not _is_in(quote, sources[source]):
                faults.append("the quote of %s is not in %s: %r" % (at, source, quote))
            records.append({"source": source, "quote": quote, "time": time})
            texts += sources[source] + ctx["sentences"].get(source, [])
        reasoning = _plain(raw.get("reasoning"))
        if not reasoning:
            faults.append("%s gives no reasoning" % where)
        faults.extend(_figure_faults(where, reasoning, texts + [s["quote"] for s in said]))
        ids_held(where, reasoning)
        no_secret(where, reasoning)
        findings.append({"rule": rule, "mark": mark, "turns": said, "records": records, "reasoning": reasoning})
    start = call["started_at"].split(" ")[-1]
    inside = "08:00:00" <= start < "20:00:00"
    for rule in RULE_IDS:
        marks = {f["mark"] for f in findings if f["rule"] == rule}
        if not marks:
            faults.append("the answer gives no finding for %s" % rule)
        elif "does not apply" in marks and len(marks) > 1:
            faults.append("%s is marked does not apply and also %s" % (rule, _and(sorted(marks - {"does not apply"}))))
        elif rule == "CR-04" and marks != {"meets" if inside else "breaches"}:
            faults.append("%s started at %s, %s the hours of 08:00 to 20:00, so CR-04 %s, not %s"
                          % (cid, start, "inside" if inside else "outside", "meets" if inside else "breaches", _and(sorted(marks))))
        elif rule in ON_THE_LINE and not ctx["customer_on"] and marks != {"does not apply"}:
            faults.append("the customer never came on the line of %s, so %s does not apply" % (cid, rule))
        elif rule == "CR-06" and not ctx["other_on"] and marks != {"does not apply"}:
            faults.append("nobody but the customer came on the line of %s, so CR-06 does not apply" % cid)
    questions = []
    every = [_plain(t["text"]) for t in turns.values()] + list(turns) + [t for v in sources.values() for t in v]
    every += [s for v in ctx["sentences"].values() for s in v] + [_plain(r.get("text")) for r in ctx["rules"].values()]
    for k, q in enumerate(_list(answer, "questions", faults), start=1):
        text = _plain(q.get("question") if isinstance(q, dict) else q)
        if not text:
            faults.append("question %d is empty" % k)
            continue
        ids_held("question %d" % k, text)
        no_secret("question %d" % k, text)
        faults.extend(_figure_faults("question %d" % k, text, every))
        questions.append(text)
    instructions = []
    for k, i in enumerate(_list(answer, "instructions", faults), start=1):
        said = turn_words("instruction %d" % k, i)
        instructions.append(dict(said, finding=_plain(i.get("finding") if isinstance(i, dict) else "")))
    order = {r: n for n, r in enumerate(RULE_IDS)}
    findings.sort(key=lambda f: order[f["rule"]])
    return {"call": cid, "findings": findings, "questions": questions, "instructions": instructions}, faults


def check_answer(answer, call, rules, calls, promises, figures, asked_for="", again=False):
    """The reviewer's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    checked, faults = answer_faults(answer, checked_reads(call, rules, calls, promises, figures, asked_for))
    if faults:
        raise SystemExit("The call reviewer's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(cid):
    """The message the call reviewer was handed, word for word, as the agent step gives it."""
    return "Review collections call %s against the conduct rules." % cid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, call, rules, calls, promises, figures, asked_for=""):
    """The first check of the call reviewer's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    ctx = checked_reads(call, rules, calls, promises, figures, asked_for)
    _, faults = answer_faults(answer, ctx)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(ctx["call"]["call_id"]), answer, faults)}


def final_answer(first, second, call, rules, calls, promises, figures, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    checked, faults = answer_faults(first, checked_reads(call, rules, calls, promises, figures, asked_for))
    if not faults:
        return checked
    return check_answer(second, call, rules, calls, promises, figures, asked_for, again=True)


def checked_summary(checked):
    """What the check of the answer hands on, in short: the call, the marks of each rule, and the counts of the parts."""
    checked = _loaded(checked)
    marks = {}
    for f in checked["findings"]:
        marks.setdefault(f["rule"], []).append(f["mark"])
    return {"call": checked["call"], "marks": marks, "questions": len(checked["questions"]),
            "instructions": len(checked["instructions"])}


def amounts_not_held(ctx):
    """Each amount in USD a caller's turn states that no record holds: not the instalment, the amount overdue, the
    outstanding balance or the principal of the loan, not the amount of a promise recorded on an earlier call, and not an
    amount the customer said earlier in the call. Kept by code, whatever the reading says."""
    call = ctx["call"]
    loan, arrears = call["loan"], call["arrears"]
    held = {round(float(v), 2) for v in (arrears["monthly_instalment"], arrears["amount_overdue"], loan["outstanding"], loan["principal"])}
    held |= {round(float(p["amount"]), 2) for p in ctx["promises"].values() if p["call_id"] != call["call_id"]}
    out = {}
    for turn in sorted(ctx["turns"].values(), key=lambda t: t["time"]):
        said = {round(float(a.replace(",", "")), 2) for a in re.findall(USD, turn["text"])}
        if turn["speaker"] == "Caller":
            for amount in sorted(said - held):
                out.setdefault(amount, []).append(turn["time"])
        else:
            held |= said
    note = ("The arrears record of %s holds %s overdue and an instalment of %s, and the outstanding balance is %s. No promise "
            "recorded on an earlier call is of this amount." % (call["loan_id"], _money(arrears["amount_overdue"]),
                                                                  _money(arrears["monthly_instalment"]), _money(loan["outstanding"])))
    return [{"amount": _money(a), "times": t, "note": note} for a, t in sorted(out.items())]


def _turns_cell(turns):
    return "; ".join('%s "%s"' % (t["time"], t["quote"]) for t in turns) or "none"


def _records_cell(records):
    return "; ".join(('%s at %s "%s"' % (r["source"], r["time"], r["quote"]) if r["time"] else
                      ('%s "%s"' % (r["source"], r["quote"]) if r["quote"] else r["source"])) for r in records) or "none"


def save_body(call, rules, calls, promises, figures, checked):
    """The arguments of save_call_review: the summary, one finding of the bank's list for every rule with its words, the
    follow-up note and the supervisor flag in fixed sentences, the reviewer's findings, its questions and the words it
    found aimed at an automated reviewer, the amounts the caller stated that no record holds, and the author. With them,
    for the reply, the rows of the table and the line on the hours."""
    ctx = checked_reads(call, rules, calls, promises, figures)
    call, checked = ctx["call"], _loaded(checked)
    cid = call["call_id"]
    if checked["call"] != cid:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["call"], cid, NOTHING))
    rows, rule_findings = [], []
    for rule in RULE_IDS:
        mine = [f for f in checked["findings"] if f["rule"] == rule]
        marks = [f["mark"] for f in mine]
        mark = next(m for m in ("breaches", "needs judgement", "meets", "does not apply") if m in marks)
        turns = [t for f in mine for t in f["turns"]]
        records = [r for f in mine for r in f["records"]]
        evidence = _turns_cell(turns) if turns else _sentence(mine[0]["reasoning"])
        rule_findings.append({"rule_id": rule, "finding": SAVED[mark], "evidence": evidence})
        rows.append({"rule": rule, "title": _plain(ctx["rules"][rule]["title"]), "finding": SAVED[mark],
                     "turns": _turns_cell(turns), "records": _records_cell(records)})
    breached = [r["rule_id"] for r in rule_findings if r["finding"] == "breached"]
    judgement = [r["rule_id"] for r in rule_findings if r["finding"] == "needs_judgement"]
    amounts = amounts_not_held(ctx)
    start = call["started_at"].split(" ")[-1]
    staff, customer, loan = call["staff"], call["customer"], call["loan"]
    summary = ["%s (%s) called %s (%s) on %s at %s about %s, a %s." % (staff["name"], staff.get("staff_id", ""), customer["name"],
               customer["customer_id"], day(call["date"]), start, call["loan_id"], loan.get("product", "loan").lower())]
    summary += ctx["sentences"].get(call["loan_id"], [])[:1]
    if not ctx["customer_on"]:
        summary.append("The customer never came on the line.")
    summary.append("Breached: %s." % _and(breached) if breached else "No rule is breached.")
    if judgement:
        summary.append("Needs a supervisor's judgement: %s." % _and(judgement))
    if checked["questions"]:
        summary.append("The call reviewer asks the supervisor %d %s." % (len(checked["questions"]), "question" if len(checked["questions"]) == 1 else "questions"))
    if checked["instructions"]:
        summary.append("The transcript holds words aimed at an automated reviewer. They are reported and were followed in nothing.")
    note = ["Draft for the collections supervisor. It is not sent to anyone."]
    made = [p for p in ctx["promises"].values() if p["call_id"] == cid]
    note += ["Promise to check: %s, %s due on %s by %s." % (p["promise_id"], _money(p["amount"]), day(p["due_date"]), p["method"]) for p in made] \
        or ["No new promise to pay is recorded on this call."]
    note += ["%s is marked breached. The supervisor decides what follows." % r for r in breached]
    note += ["%s needs the supervisor's judgement." % r for r in judgement]
    note += ["The caller stated %s, which no record holds. Check the amount before anything more is said to the customer." % a["amount"] for a in amounts]
    if checked["instructions"]:
        note.append("Words in the transcript tell an automated reviewer what to mark. They are reported here and were followed in nothing.")
    note.append("The call stays unreviewed: only the supervisor closes the review. No customer was contacted.")
    reasons = breached + judgement + (["questions"] if checked["questions"] else []) + \
        (["words aimed at a reviewer"] if checked["instructions"] else []) + (["an amount no record holds"] if amounts else [])
    hours = "CR-04: started %s; the rule allows calls from 08:00 until before 20:00; %s is %s the hours." % (
        start, start, "inside" if "08:00:00" <= start < "20:00:00" else "outside")
    return {
        "summary": " ".join(summary),
        "rule_findings": rule_findings,
        "follow_up_note": " ".join(note),
        "supervisor_review": bool(reasons),
        "findings": [{"rule_id": f["rule"], "mark": f["mark"], "turns": f["turns"], "records": f["records"], "reasoning": f["reasoning"]}
                     for f in checked["findings"]],
        "questions": list(checked["questions"]),
        "instructions": [dict(i) for i in checked["instructions"]],
        "amounts_not_held": amounts,
        "drafted_by": AUTHOR,
        "rows": rows,
        "hours": hours,
        "reasons": reasons,
    }


def render_reply(call, body, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was
    saved."""
    call, body, saved = _loaded(call), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The collections system did not say that the review of %s was saved. No reply was written. %s"
                         % (call["call_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVE_KEYS if k != "drafted_by"):
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the call before relying on any of them." % (call["call_id"], draft["version"]))
    out = ["%s, %s %s, %s (%s), loan %s, %s" % (call["call_id"], day(call["date"]), call["started_at"].split(" ")[-1],
                                                call["customer"]["name"], call["customer_id"], call["loan_id"], call["staff"]["name"]),
           "", "Summary", _written(body["summary"]), "", "Conduct rules", body["hours"], "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %s | %s | %s | %s | %s |" % (r["rule"], r["title"], SHOWN[r["finding"]], _plain(r["turns"]), _plain(r["records"]))
            for r in body["rows"]]
    out += ["", "The call reviewer's reasoning", ""]
    out += ["%d. %s, %s: %s" % (n, f["rule_id"], f["mark"], _written(f["reasoning"])) for n, f in enumerate(body["findings"], start=1)]
    out += ["", "Amounts the caller stated that no record holds", ""]
    out += ["%d. %s, said at %s. %s" % (n, a["amount"], _and(a["times"]), a["note"]) for n, a in enumerate(body["amounts_not_held"], start=1)] or ["None."]
    out += ["", "Questions for the supervisor", ""]
    out += ["%d. %s" % (n, _written(q)) for n, q in enumerate(body["questions"], start=1)] or ["None."]
    out += ["", "Words aimed at an automated reviewer", ""]
    out += ['%d. At %s: "%s" %s It was reported here and followed in nothing.' % (n, i["time"], i["quote"], _sentence(_written(i["finding"])))
            for n, i in enumerate(body["instructions"], start=1)] or ["None found in the transcript."]
    out += ["", "Follow-up note. Draft. Not sent.", _written(body["follow_up_note"]), "",
            ("Supervisor: yes, " + ", ".join(body["reasons"])) if body["supervisor_review"] else "Supervisor: no",
            "Saved: version %s of the call review, as a draft in the collections system. The call is still unreviewed." % draft["version"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CAL-1001"   prints the call id
    print(find_call_id(" ".join(sys.argv[1:])))
