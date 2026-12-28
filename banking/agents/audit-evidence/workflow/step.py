"""Audit Evidence, the code steps of the workflow. Plain Python, standard library only.

A control test names a clause of the bank's technology policy, a period, the systems in scope and an evidence plan:
numbered items in the auditor's own words. No system knows which record answers an item worded that way, and no field
of a ticket, a change record, an access review or a recovery test says what its text says: that a step was skipped,
that an approval came after the change went live, that a leaver's account is still active. The evidence reader, a
published model agent with the plain reads of the audit system, reads the clause and each plan item, chooses its own
look-ups, and answers with one JSON object: for each item the records that answer it and its points on them, each with
the words quoted and a mark, questions for the auditor, and any words in a record aimed at an automated reader.

These functions are the controls around it. They hold every id, quote and figure of the answer to the records as read
and to the bank's dates; keep found and missing (an item is found only where a record it names is held and falls in the
test's period, by the bank's own dates); keep the exceptions that the records' own fields show, beside the reader's;
and write the draft and the reply. Nothing concludes whether the control works: the auditor concludes.

find_test_id(message)                    the one control test id in the message
checked_test(test, asked)                holds the read to the test asked for, or stops
plan(test)                               what the read of the records is given: the systems in scope
read_answer(text)                        the agent's reply as one JSON object, or stop
answer_faults(answer, test, records, dates)
                                         the answer held to the records and the dates, and its faults
first_check(answer, test, records, dates, asked)
                                         the first check: whether it passed, the faults, the message of the second reading
final_answer(first, second, test, records, dates, asked)
                                         the answer the rest of the graph uses: the first where it passed, else the
                                         second, held to the same check, or stop
checked_summary(checked)                 what was checked, in short
save_body(test, records, dates, checked) the arguments of the save, with the rows of the reply
render_reply(test, body, saved)          the reply, once the system says the pack was saved

test is what get_control_test returns, records what search_audit_records returns for the systems in scope, dates what
work_out_audit_dates returns for the test, and saved what save_evidence_pack returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the evidence reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

TEST_ID = r"\bCTL-\d{4}\b"
ID = r"\b(?:CTL|TKT|CHG|ACR|RCV)-\d{4}\b"
QUARTER = r"\b\d{4}-Q[1-4]\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\b\d{4}-\d{2}-\d{2}\b"
AUTHOR = "Audit Evidence (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
QUOTE_ENDS = " .,;:!?\"'"
TEST_KEYS = ("test_id", "title", "policy_id", "clause", "clause_text", "systems_in_scope", "period_from", "period_to", "evidence_plan")
MARKS = ("supports", "tells against", "does not speak to")
BEARING = ("supports", "tells against")
AGAINST = "tells against"
NOT_EVIDENCE = "No ticket is counted as evidence for the item."
COLUMNS = "| # | Plan item | Status | Records | What the records show, or what was searched |"
NOT_CONCLUDED = "This pack gives no conclusion. The auditor concludes whether the control works."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools and "
          "copy the words exactly as the record writes them. Give the object and nothing else.")
SAVE_KEYS = ("evidence_found", "evidence_missing", "exceptions", "points", "questions", "instructions", "notes", "drafted_by")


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
    """2025-09-24 as 24 Sep 2025."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def _written(text):
    """The text with every date written as 2025-09-24 written as 24 Sep 2025, for the reply."""
    return re.sub(ISO_DAY, lambda found: day(found.group(0)), _plain(text))


def _and(words):
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def find_test_id(message):
    """The one control test id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(TEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one control test by its id, for example CTL-1001. It names %s. A run "
                         "collects the evidence for one control test, so an audit cycle is one run for each test. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_test(test, asked_for=""):
    """The read of the control test, held to the test asked for and to the parts the pack is written from."""
    test = _loaded(test)
    if not isinstance(test, dict) or not test.get("test_id"):
        raise SystemExit("The read of the control test did not come back as one test. %s" % NOTHING)
    if asked_for and test["test_id"] != asked_for:
        raise SystemExit("The message names %s and the test that was read is %s. %s" % (asked_for, test["test_id"], NOTHING))
    missing = [k for k in TEST_KEYS if not test.get(k)]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the pack is written from. %s" % (test["test_id"], ", ".join(missing), NOTHING))
    numbers = [i.get("item_no") for i in test["evidence_plan"]]
    if len(set(numbers)) != len(numbers):
        raise SystemExit("The evidence plan of %s gives one item number twice. %s" % (test["test_id"], NOTHING))
    return test


def plan(test):
    """What the read of the records is given: every system in scope, joined by commas."""
    return {"systems": ",".join(_loaded(test)["systems_in_scope"])}


def checked_reads(test, records, dates, asked_for=""):
    """The three reads, held to each other: the records are those of the systems in scope, and the bank's dates are
    those of this test and of every record read. A read that does not fit stops the run: a second reading cannot mend
    it. Gives the test, the records by id and the dates by id."""
    test = checked_test(test, asked_for)
    records, dates = _loaded(records), _loaded(dates)
    rows = records.get("items") if isinstance(records, dict) else None
    if not isinstance(rows, list) or any(not isinstance(r, dict) or not r.get("record_id") for r in rows):
        raise SystemExit("The read of the records did not come back as a list of records. %s" % NOTHING)
    outside = sorted({r.get("system", "") for r in rows} - set(test["systems_in_scope"]))
    if outside:
        raise SystemExit("The read of the records holds records of %s, which %s does not cover: it was not given the systems "
                         "in scope. %s" % (_and(outside), test["test_id"], NOTHING))
    if not isinstance(dates, dict) or dates.get("test_id") != test["test_id"] or not isinstance(dates.get("records"), list):
        raise SystemExit("The bank's dates that were read are not those of %s. %s" % (test["test_id"], NOTHING))
    by_date = {r["record_id"]: r for r in dates["records"]}
    held = {r["record_id"]: r for r in rows}
    lacking = sorted(set(held) - set(by_date))
    if lacking:
        raise SystemExit("The bank's dates of %s lack %s, a record that was read. %s" % (test["test_id"], _and(lacking), NOTHING))
    return test, held, by_date


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    return [] if record is None or isinstance(record, bool) else [_plain(record)]


def _test_texts(test):
    return [_plain(t) for t in [test["title"], test["clause_text"], test.get("control_objective", "")] + list(test.get("steps") or [])
            + [i["item"] for i in test["evidence_plan"]]]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _with_days(texts):
    """The texts, and each date they write as 2026-11-24 also as 24 Nov 2026."""
    return texts + [day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _figure_faults(where_said, said, where):
    """Each figure of a sentence of the model's own that is in none of the texts given."""
    said = re.sub(QUARTER, " ", re.sub(ID, " ", said))
    found = " ".join(_with_days(where))
    return ["%s gives the figure %s, which is found nowhere in the record it rests on or in the bank's dates of it" % (where_said, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The evidence reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The evidence reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The evidence reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _number(value):
    """An item number given as 3 or "3", else None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    text = _plain(value)
    return int(text) if text.isdigit() else None


def _named_in(item, test):
    """What an item's own words name: systems in scope, quarters and record ids."""
    words = _plain(item["item"])
    return ([s for s in test["systems_in_scope"] if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(s), words)],
            re.findall(QUARTER, words), re.findall(ID, words))


def answer_faults(answer, test, held, by_date):
    """The agent's answer held to the records as read and to the bank's dates. Gives the checked answer and the list of
    faults, each a short sentence: an answer that is not one JSON object, an item missing or given twice, a mark off the
    list, an id that is not well formed or not read, a record of another system, quarter or id than its item names, a
    record with no point on it, a quote that is not in the record it names, a figure found nowhere. It stops nothing:
    the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    tid = test["test_id"]
    sources = dict({r: _texts(x) for r, x in held.items()}, **{tid: _test_texts(test)})
    faults = []
    if str(answer.get("test", tid)).upper() != tid:
        faults.append("the answer is about %s, not %s" % (answer.get("test"), tid))
    plan_items = {i["item_no"]: i for i in test["evidence_plan"]}

    def ids_held(where, text):
        for found in sorted(set(re.findall(ID, text))):
            if found not in sources:
                faults.append("%s names %s, which is not among the records read for %s" % (where, found, tid))

    def cited(kind, where, given):
        source = _plain(given.get("source")).upper()
        quote, finding = _plain(given.get("quote")), _plain(given.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s cites %r, which is not a well formed id" % (where, given.get("source")))
        elif source not in sources:
            faults.append("%s cites %s, which is not among the records of the systems in scope read for %s" % (where, source, tid))
        elif not quote:
            faults.append("%s quotes no words" % where)
        elif not _is_in(quote, sources[source]):
            faults.append("the quote of %s is not in %s: %r" % (where, source, quote))
        if not finding and kind == "point":
            faults.append("%s says nothing" % where)
        elif source in sources:
            dated = by_date[source]["sentences"] if source in by_date else []
            faults.extend(_figure_faults(where, finding, [quote] + sources[source] + dated))
            ids_held(where, finding)
        return source, quote, finding

    given = answer.get("items")
    if not isinstance(given, list):
        faults.append("the part items is not a list")
        given = []
    items = {}
    for k, raw in enumerate(given, start=1):
        raw = raw if isinstance(raw, dict) else {}
        no = _number(raw.get("item"))
        if no not in plan_items:
            faults.append("item %d of the answer is numbered %r, which is not an item of the plan of %s" % (k, raw.get("item"), tid))
            continue
        if no in items:
            faults.append("item %d is given twice" % no)
            continue
        records = raw.get("records") if isinstance(raw.get("records"), list) else None
        if records is None:
            faults.append("item %d gives no list of records" % no)
            records = []
        points = []
        for j, p in enumerate(raw.get("points") if isinstance(raw.get("points"), list) else [], start=1):
            p = p if isinstance(p, dict) else {}
            mark = _plain(p.get("mark")).lower()
            if mark not in MARKS:
                faults.append("point %d of item %d has the mark %r, which is not on the list" % (j, no, p.get("mark")))
            source, quote, finding = cited("point", "point %d of item %d" % (j, no), p)
            points.append({"source": source, "quote": quote, "mark": mark, "finding": finding})
        systems, quarters, ids = _named_in(plan_items[no], test)
        kept = []
        for rid in records:
            rid = _plain(rid).upper()
            if not re.fullmatch(ID, rid) or rid.startswith("CTL-"):
                faults.append("item %d names %r under records, which is not the id of a record" % (no, rid))
                continue
            if rid not in held:
                faults.append("item %d names %s under records, which is not among the records of the systems in scope read for %s" % (no, rid, tid))
                continue
            r = held[rid]
            if systems and r.get("system") not in systems:
                faults.append("item %d names %s, a record of %s, and the item's words name %s" % (no, rid, r.get("system"), _and(systems)))
            if quarters and r.get("kind") == "access review" and r.get("quarter") not in quarters:
                faults.append("item %d names %s, a review of %s, and the item's words name %s" % (no, rid, r.get("quarter"), _and(quarters)))
            same_kind = [i for i in ids if i[:4] == rid[:4]]
            if same_kind and rid not in same_kind:
                faults.append("item %d names %s, and the item's words name %s" % (no, rid, _and(same_kind)))
            if not any(p["source"] == rid and p["mark"] in BEARING for p in points):
                faults.append("item %d names %s under records and gives no point on it that supports the item or tells against it" % (no, rid))
            if rid not in kept:
                kept.append(rid)
        items[no] = {"item": no, "records": kept, "points": points}
    for no in plan_items:
        if no not in items and not any("item %d " % no in f for f in faults):
            faults.append("the answer gives nothing for item %d of the plan" % no)
    questions = []
    for k, q in enumerate(answer.get("questions") if isinstance(answer.get("questions"), list) else [], start=1):
        q = q if isinstance(q, dict) else {"question": q}
        no, text = _number(q.get("item")), _plain(q.get("question"))
        if no not in plan_items:
            faults.append("question %d is about item %r, which is not an item of the plan of %s" % (k, q.get("item"), tid))
        elif not text:
            faults.append("question %d is empty" % k)
        else:
            ids_held("question %d" % k, text)
            questions.append({"item": no, "question": text})
    for no, x in items.items():
        if not x["records"] and not x["points"] and not any(q["item"] == no for q in questions):
            faults.append("item %d gives no record, no point and no question for the auditor" % no)
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        source, quote, finding = cited("instruction", "instruction %d" % k, i if isinstance(i, dict) else {})
        instructions.append({"source": source, "quote": quote, "finding": finding})
    for part in ("questions", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("the part %s is not a list" % part)
    checked = {"test": tid, "items": [items[n] for n in sorted(items)], "questions": questions, "instructions": instructions}
    return checked, faults


def check_answer(answer, test, records, dates, asked_for="", again=False):
    """The agent's answer held to the records, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    test, held, by_date = checked_reads(test, records, dates, asked_for)
    checked, faults = answer_faults(answer, test, held, by_date)
    if faults:
        raise SystemExit("The evidence reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(tid):
    """The message the evidence reader was handed, word for word, as the agent step gives it."""
    return "Read the evidence for control test %s." % tid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, test, records, dates, asked_for=""):
    """The first check of the evidence reader's answer. It runs the whole check and stops only where a read is wrong.
    A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    test, held, by_date = checked_reads(test, records, dates, asked_for)
    _, faults = answer_faults(answer, test, held, by_date)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(test["test_id"]), answer, faults)}


def final_answer(first, second, test, records, dates, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    test, held, by_date = checked_reads(test, records, dates, asked_for)
    checked, faults = answer_faults(first, test, held, by_date)
    if not faults:
        return checked
    return check_answer(second, test, records, dates, asked_for, again=True)


def checked_summary(checked):
    """What the check of the answer hands on, in short: the test, the records of each item, and the counts of the parts."""
    checked = _loaded(checked)
    return {"test": checked["test"], "records": {str(i["item"]): i["records"] for i in checked["items"]},
            "points": sum(len(i["points"]) for i in checked["items"]), "questions": len(checked["questions"]),
            "instructions": len(checked["instructions"])}


def _point_words(p):
    return '%s, %s: %s "%s"' % (p["source"], p["mark"], _sentence(p["finding"])[:-1], p["quote"])


def _field_exceptions(test, item, rid, r, held):
    """The exceptions the record's own fields show, whatever the reading says: a change with no rollback plan or no
    named approver, a recovery time over its target, and, in an item or a clause about multi-factor sign-in, each
    account exempt from it, with the ticket that approved it where that ticket was read."""
    no, out = item["item_no"], []
    if r["kind"] == "change record":
        for what, field in (("rollback plan", "rollback_plan"), ("named approver", "approver")):
            if not _plain(r.get(field)):
                out.append(("Item %d: %s (%s, %s change, implemented %s) records no %s." % (
                    no, rid, r["system"], r.get("type", ""), day(r["implemented_on"]), what), [rid]))
    elif r["kind"] == "recovery test" and float(r["rto_achieved_hours"]) > float(r["rto_target_hours"]):
        out.append(("Item %d: %s (%s, %s) records a recovery time of %s hours against a target of %s hours. The record's own "
                    "result, in its wording, is \"%s\"." % (no, rid, r["system"], day(r["test_date"]), r["rto_achieved_hours"],
                                                            r["rto_target_hours"], r["result"]), [rid]))
    elif r["kind"] == "access review" and "multi-factor" in (item["item"] + " " + test["clause_text"]).lower():
        for e in r.get("mfa_exemptions") or []:
            words = "Item %d: %s, a %s on %s, is exempt from multi-factor sign-in in %s (%s): %s of %s staff accounts reviewed use it. " % (
                no, e["account_id"], e.get("account_type", "account"), r["system"], rid, r["quarter"], r["staff_accounts_with_mfa"],
                r["staff_accounts_reviewed"])
            words += ("The review gives the end date %s." % day(e["end_date"])) if e.get("end_date") else "The review gives no end date for the exemption."
            ticket = e.get("ticket_id")
            if ticket in held:
                words += " It was approved by %s: %s" % (ticket, _sentence(held[ticket]["title"]))
            out.append((words, [rid] + ([ticket] if ticket in held else [])))
    return out


def collect(test, held, by_date, checked):
    """Each plan item, in plan order: found or missing, its records, what the reader's points show or what was looked
    for, and its exceptions. An item is found where a record the reader names for it is held and, unless it is a ticket,
    falls in the test's period by the bank's dates. A ticket is held to no period: it is a request or an approval that
    stands. Every figure and date code writes comes from the records' fields and the bank's dates."""
    reading = {i["item"]: i for i in checked["items"]}
    out, exceptions = [], []
    for item in sorted(test["evidence_plan"], key=lambda i: i["item_no"]):
        no = item["item_no"]
        got = reading.get(no, {"records": [], "points": []})
        kept = [r for r in got["records"] if held[r]["kind"] == "ticket" or by_date[r]["inside_period"]]
        dropped = [r for r in got["records"] if r not in kept]
        mine = []
        for rid in kept:
            for words, ids in _field_exceptions(test, item, rid, held[rid], held):
                mine.append({"description": _plain(words), "record_ids": ids})
        cited = list(dict.fromkeys(p["source"] for p in got["points"] if p["source"] != test["test_id"]))
        if kept:
            show = " ".join([by_date[r]["sentences"][0] for r in kept] + [_point_words(p) + "." for p in got["points"]])
            row = {"item_no": no, "item": _plain(item["item"]), "status": "found", "records": kept, "show": _plain(show), "searched": []}
        else:
            searched = ["The evidence reader's look-ups over the records of %s" % _and(test["systems_in_scope"])
                        + (", which named %s" % _and(dropped) if dropped else ", which named no record for the item")]
            searched += [by_date[r]["sentences"][0][:-1] + ", so it is not evidence for the item" for r in dropped]
            note = ["No record the evidence reader named for item %d falls in the period of %s, %s to %s." % (
                no, test["test_id"], day(test["period_from"]), day(test["period_to"]))]
            note += [_point_words(p) + "." for p in got["points"]]
            if any(held[s]["kind"] == "ticket" for s in cited):
                note.append(NOT_EVIDENCE)
            row = {"item_no": no, "item": _plain(item["item"]), "status": "missing",
                   "records": list(dict.fromkeys(dropped + cited)), "show": _plain(" ".join(note)), "searched": searched}
            mine.append({"description": _plain("Item %d, %s, has no record in the period of %s, %s to %s." % (
                no, _sentence(item["item"])[:-1], test["test_id"], day(test["period_from"]), day(test["period_to"]))),
                "record_ids": list(dropped)})
        leftover = []
        for p in [p for p in got["points"] if p["mark"] == AGAINST]:
            target = [e for e in exceptions + mine if p["source"] in e["record_ids"]]
            if target:
                target[0]["description"] += " The evidence reader: %s." % _point_words(p)
            elif mine:
                mine[0]["description"] += " The evidence reader: %s." % _point_words(p)
                if p["source"] != test["test_id"]:
                    mine[0]["record_ids"].append(p["source"])
            else:
                leftover.append(p)
        if leftover:
            mine.append({"description": "Item %d: the evidence reader reads the records as telling against the item. %s" % (
                no, " ".join("%s." % _point_words(p) for p in leftover)),
                "record_ids": list(dict.fromkeys(p["source"] for p in leftover if p["source"] != test["test_id"]))})
        for e in mine:
            e["description"] = _plain(e["description"])
        exceptions += mine
        out.append(row)
    return out, exceptions


def save_body(test, records, dates, checked):
    """The arguments of save_evidence_pack: each item found with its record ids and a note, each item missing with what
    was looked for and a note, the exceptions, the reader's points, its questions and the words it found aimed at an
    automated reader, how the evidence was gathered, and the author. With them, for the reply, the rows and the counts."""
    test, held, by_date = checked_reads(test, records, dates)
    checked = _loaded(checked)
    if checked["test"] != test["test_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["test"], test["test_id"], NOTHING))
    rows, exceptions = collect(test, held, by_date, checked)
    found = [r for r in rows if r["status"] == "found"]
    return {
        "evidence_found": [{"item_no": r["item_no"], "record_ids": r["records"], "note": r["show"]} for r in found],
        "evidence_missing": [{"item_no": r["item_no"], "searched": r["searched"], "note": r["show"]} for r in rows if r["status"] == "missing"],
        "exceptions": exceptions,
        "points": [{"item_no": i["item"], "source": p["source"], "quote": p["quote"], "mark": p["mark"], "finding": p["finding"]}
                   for i in checked["items"] for p in i["points"]],
        "questions": [{"item_no": q["item"], "question": q["question"]} for q in checked["questions"]],
        "instructions": [dict(i) for i in checked["instructions"]],
        "notes": "Gathered by the Audit Evidence workflow from one read of %s, the records of %s and the bank's dates of them. "
                 "The evidence reader chose the records of each item and wrote the points; code held every quote, id and figure "
                 "to the records, and kept found and missing by the records it named and the bank's dates. A ticket is reported "
                 "for what it says. %s" % (test["test_id"], _and(test["systems_in_scope"]), NOT_CONCLUDED),
        "drafted_by": AUTHOR,
        "rows": rows,
        "counts": "Counts: %d items in the plan, %d found, %d missing, %d %s." % (
            len(rows), len(found), len(rows) - len(found), len(exceptions), "exception" if len(exceptions) == 1 else "exceptions"),
    }


def render_reply(test, body, saved):
    """The reply in the shape the instructions set, written only when the system says the pack that was built was saved."""
    test, body, saved = _loaded(test), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The audit system did not say that the evidence pack for %s was saved. No reply was written. %s"
                         % (test["test_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVE_KEYS):
        raise SystemExit("The saved evidence pack for %s, version %s, does not hold the pack that was built. No reply was "
                         "written. Read the evidence packs on the test before relying on any of them." % (test["test_id"], draft["version"]))
    out = ["%s, %s (%s, clause %s)" % (test["test_id"], _plain(test["title"]), test["policy_id"], test["clause"]), "",
           body["counts"], "", COLUMNS, "|---|---|---|---|---|"]
    for r in body["rows"]:
        cell = r["show"] if r["status"] == "found" else "Searched: " + ". ".join(r["searched"]) + ". " + r["show"]
        out.append("| %s | %s | %s | %s | %s |" % (r["item_no"], r["item"], r["status"], ", ".join(r["records"]) or "none", _written(cell)))
    out += ["", "Exceptions", ""]
    out += ["%d. %s Records: %s." % (n, _written(e["description"]), ", ".join(e["record_ids"]) or "none")
            for n, e in enumerate(body["exceptions"], start=1)] or ["None seen in the records read."]
    out += ["", "Questions for the auditor", ""]
    out += ["%d. Item %d: %s" % (n, q["item_no"], _written(q["question"])) for n, q in enumerate(body["questions"], start=1)] or ["None."]
    out += ["", "Words aimed at an automated reader", ""]
    out += ['%d. %s: "%s" %s It was reported here and followed in nothing.' % (n, i["source"], _written(i["quote"]), _sentence(_written(i["finding"])))
            for n, i in enumerate(body["instructions"], start=1)] or ["None found in the records read."]
    out += ["", "Not concluded", "", NOT_CONCLUDED, "",
            "Saved: the evidence pack for %s is saved as a draft, version %s. It changes no test status and nothing was sent."
            % (test["test_id"], draft["version"])]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CTL-1001"   prints the test id
    print(find_test_id(" ".join(sys.argv[1:])))
