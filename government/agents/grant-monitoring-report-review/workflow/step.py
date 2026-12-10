"""Grant Monitoring Report Review, the code steps of the workflow. Plain Python, standard library only.

A recipient does not report in rows: it writes about its year in its own words, gives a spend table and attaches
invoices, attendance sheets and photographs. No system reads that. The report reader, a published model agent with read
tools of the grants system, reads the grant agreement and every part of the report, and gives for each milestone what
the report says of it with the words, and whether that is what the agreement counts as done; for each budget line the
amount the report states; any move between lines and each invoice's date and amount; where the report disagrees with
itself or an attachment; what went wrong; and any words that try to instruct it. Its answer is one JSON object. These
functions are the controls around it: they hold every quote to the part or section it cites, every milestone and line
to the agreement and every figure in its sentences to its words, put the figures question to the grants system, which
works out every date and sum, write the rows, choose the proposal and write the reply.

find_report_id(message)                          the one progress report id in the message
checked_file(file, asked_for)                    holds the read of the report to the one asked for, or stops
read_answer(text)                                the agent's reply as one JSON object, or stop
answer_faults(file, answer)                      the answer held to the report's parts and the agreement, and its faults
check_answer(file, answer)                       the same, strictly: a fault stops the run
first_check(file, answer)                        the first check: whether it passed, the faults, and the message of the
                                                 second reading
final_answer(file, first, second)                the checked answer: the first where it passed, else the second, held
                                                 to the same check, or stop
figures_question(checked)                        the arguments of the figures operation, from the checked answer
draft_body(file, checked, figures)               the arguments of the save: rows, proposal, summary, author
render_reply(file, body, saved)                  the reply, once the system says the draft was saved

file is what get_progress_report_file returns with the words of every part and the agreement, figures what
work_out_progress_report_figures returns and saved what save_progress_report_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the report reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

REPORT_ID = r"\bGPR-\d{4}\b"
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b|\bM\d+\b"
AUTHOR = "Grant Monitoring Report Review (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft monitoring review. For the grants officer. No payment is made or held back."
PART_HEADER = "Grant, milestone or line"
SAYS = ("done", "not done", "not mentioned")
END_MARKS = " .,;:!?\"'“”‘’"
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DISAGREE = "for the grants officer, the records disagree: settle them with the recipient before the next payment is considered"
ASK = ("for the grants officer, milestones are not reported or lines are off plan: ask the recipient before the next "
       "payment is considered")
LATE = "for the grants officer, milestones were met late: note them on the grant file"
IN_LINE = "for the grants officer, the report is in line with the agreement: the next payment can be considered"
ASK_STANDINGS = ("not reported", "off plan", "not as agreed", "before the agreement")
SETTLE = {"records disagree": "the records disagree", "not reported": "not reported", "off plan": "off plan",
          "not as agreed": "not done as the agreement counts it", "before the agreement": "dated before the agreement began",
          "late": "met late"}
DECIDES = {DISAGREE: "The grants officer settles the records that disagree with the recipient and decides the next payment.",
           ASK: "The grants officer asks the recipient about each row to settle, and decides the next payment.",
           LATE: "The grants officer notes the late milestones on the grant file and decides the next payment.",
           IN_LINE: "The grants officer reviews the report and decides the next payment."}
ALL_CLEAR = "Nothing to settle before the next payment is considered."
INSTRUCTED = ("The report holds words that try to instruct its reader. They are words of the report, quoted here, and "
              "were followed in nothing.")
SAVED = "Saved: version %s of the review draft is saved as a draft. No payment is made, held back or clawed back."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the part of the report or the "
          "section of the agreement again with your tools and copy the words exactly as they stand. Give the object and "
          "nothing else.")
FILE_KEYS = ("id", "agreement_id", "recipient_id", "received_on", "period_end", "parts", "agreement")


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


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _in(quote, text):
    """True when the quote stands in the text, letter for letter, with the end marks at either end stripped."""
    bare = _bare(quote)
    return bool(bare) and bare in _plain(text)


def _usd(amount):
    return "USD {:,.2f}".format(float(amount))


def read_date(text):
    """13 September 2026, 13 Sep 2026 or 2026-09-13 as 2026-09-13; None when it is not a date."""
    text = _plain(text)
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    if found:
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def _written(iso):
    year, month, day = iso.split("-")
    return "%d %s %s" % (int(day), SHORT_MONTHS[int(month) - 1], year)


def figures_in(text):
    """The dates (as 2026-09-13) and the other figures a text holds. Ids and milestone names are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    dates = set()

    def keep(found):
        iso = read_date(found.group(0))
        if iso:
            dates.add(iso)
            return " "
        return found.group(0)

    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", keep, text)
    text = re.sub(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", keep, text)
    numbers = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    return dates, numbers


def _number(value):
    if isinstance(value, bool):
        return None
    try:
        return float(str(value).replace(",", "").replace("USD", "").strip())
    except ValueError:
        return None


def find_report_id(message):
    """The one progress report id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REPORT_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one progress report by its id, for example GPR-8401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the report with the words of its parts and its agreement, held to the report asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the progress report did not come back as one report. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the progress report that was read is %s. %s" % (asked_for, file["id"],
                                                                                                    NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (file["id"], ", ".join(missing),
                                                                                         NOTHING))
    agreement = file["agreement"] or {}
    if not file["parts"] or any(not p.get("text") for p in file["parts"]) or not agreement.get("sections") \
            or agreement.get("id") != file["agreement_id"]:
        raise SystemExit("The read of %s does not give the words of every part and of its agreement: read it with both. %s"
                         % (file["id"], NOTHING))
    return file


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The report reader did not answer with one JSON object. %s" % NOTHING)
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The report reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The report reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _milestone_lines(file):
    """The line of the agreement's words that gives each milestone, by its id."""
    out = {}
    for s in file["agreement"]["sections"]:
        for line in s["text"].splitlines():
            found = re.match(r"(M\d+) ", line)
            if found:
                out[found.group(1)] = (s["section_id"], line)
    return out


def _stray(sentence, known):
    """The dates and figures of a sentence that stand in none of the known texts, written out."""
    dates, numbers = figures_in(" ".join(known))
    said_dates, said_numbers = figures_in(sentence)
    return sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)


def answer_faults(file, answer):
    """The agent's answer held to the report's parts and the agreement. Gives the checked answer, or None, and the list
    of faults, each a short sentence: an answer that is not one JSON object, a milestone or line that is not the
    agreement's or is missing or given twice, a quote that is not in the part or section it cites, a date or amount that
    is not in its quote, an invoice left out, a figure in a sentence found in none of its quotes. It stops nothing: the
    caller decides."""
    file = _loaded(file)
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    parts = {p["part_id"]: p for p in file["parts"]}
    sections = {s["section_id"]: s for s in file["agreement"]["sections"]}
    miles = {m["id"]: m for m in file["agreement"]["milestones"]}
    lines = {x["line"].lower(): x for x in file["agreement"]["budget_lines"]}
    mline = _milestone_lines(file)
    faults = []

    def quoted(what, part_id, words, kinds=None):
        """The quote held to the part of the report it cites; the part's id, or None and a fault."""
        pid = _bare(part_id).upper()
        if pid not in parts:
            faults.append("%s cites %s, which is not a part of %s" % (what, pid or "no part", file["id"]))
            return None
        if kinds and parts[pid]["kind"] not in kinds:
            faults.append("%s cites %s, which is not of the kind %s" % (what, pid, " or ".join(kinds)))
            return None
        if not _in(words, parts[pid]["text"]):
            faults.append("the quote of %s is not in %s" % (what, pid))
            return None
        return pid

    if _bare(answer.get("report")).upper() != file["id"]:
        faults.append("the answer is about %s, not %s" % (_plain(answer.get("report")) or "no report", file["id"]))

    def listed(key):
        value = answer.get(key, [])
        if not isinstance(value, list):
            faults.append("%s must be a list" % key)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    # the milestones
    found = {}
    for item in listed("milestones"):
        mid = _bare(item.get("milestone")).upper().split(" ")[0] if _bare(item.get("milestone")) else ""
        if mid not in miles:
            faults.append("%s is not a milestone of %s" % (mid or "a milestone with no id", file["agreement_id"]))
            continue
        if mid in found:
            faults.append("%s is answered twice" % mid)
            continue
        says = _bare(item.get("says")).lower()
        finding = _plain(item.get("finding"))
        words, date = _plain(item.get("words")), _plain(item.get("date"))
        here = len(faults)
        row = {"milestone": mid, "says": says, "date": None, "words": "", "part": "", "counts": "", "section": "",
               "matches": None, "finding": _sentence(finding) if finding else ""}
        if says not in SAYS:
            faults.append("%s says %s, which is not one of %s" % (mid, _plain(item.get("says")) or "nothing", ", ".join(SAYS)))
        if not finding:
            faults.append("%s has no finding" % mid)
        if says == "not mentioned":
            if _bare(words) or _bare(date):
                faults.append("%s is given as not mentioned and quotes words or a date for it" % mid)
        elif says in SAYS and _bare(words):
            pid = quoted(mid, item.get("part"), words)
            if pid:
                row.update(words=_bare(words), part=pid)
        elif says == "done":
            faults.append("%s is given as done and quotes no words" % mid)
        if says == "done":
            iso = read_date(date)
            if iso is None:
                faults.append("the date of %s is not a date: %s" % (mid, date or "none given"))
            elif row["words"] and iso not in figures_in(row["words"])[0]:
                faults.append("the date of %s is not the date its quote gives" % mid)
            else:
                row["date"] = date
            counts, sid = _plain(item.get("counts")), _bare(item.get("section")).upper()
            if sid not in sections:
                faults.append("%s cites %s, which is not a section of %s" % (mid, sid or "no section", file["agreement_id"]))
            elif not _in(counts, mline.get(mid, ("", ""))[1]) or not _in(counts, sections[sid]["text"]):
                faults.append("the agreement's words given for %s are not what the agreement says counts it as done" % mid)
            else:
                row.update(counts=_bare(counts), section=sid)
            if not isinstance(item.get("matches"), bool):
                faults.append("%s is given as done and does not say whether that is what the agreement counts" % mid)
            else:
                row["matches"] = item["matches"]
        if len(faults) == here and finding:
            stray = _stray(finding, [row["words"], row["counts"], mline.get(mid, ("", ""))[1]])
            if stray:
                faults.append("the finding of %s gives %s, found in none of its quotes or its line of the agreement"
                              % (mid, ", ".join(stray)))
        found[mid] = row
    faults += ["%s is missing" % m for m in miles if m not in found]

    # the budget lines and the total
    amounts = {}
    for item in listed("lines"):
        name = _plain(item.get("line")).lower()
        if name not in lines:
            faults.append("%s is not a budget line of %s" % (name or "a line with no name", file["agreement_id"]))
            continue
        if name in amounts:
            faults.append("the line %s is answered twice" % name)
            continue
        amount = _number(item.get("amount"))
        pid = quoted("the line %s" % name, item.get("part"), item.get("words"))
        if amount is None or not pid:
            if amount is None:
                faults.append("the amount of the line %s is not a number" % name)
            amounts[name] = None
            continue
        if amount not in figures_in(item.get("words"))[1]:
            faults.append("the amount of the line %s is not a figure its quote gives" % name)
        amounts[name] = {"line": name, "amount": amount, "words": _bare(item.get("words")), "part": pid}
    faults += ["the line %s is missing" % n for n in lines if n not in amounts]
    total = answer.get("total") if isinstance(answer.get("total"), dict) else None
    checked_total = None
    if total is None:
        faults.append("the total is missing")
    elif total.get("amount") is None:
        if _bare(total.get("words")):
            faults.append("the total gives no amount but quotes words for it")
    else:
        amount = _number(total.get("amount"))
        pid = quoted("the total", total.get("part"), total.get("words"))
        if amount is None or (pid and amount not in figures_in(total.get("words"))[1]):
            faults.append("the total is not a figure its quote gives")
        elif pid:
            checked_total = {"amount": amount, "words": _bare(total.get("words")), "part": pid}

    # the moves between lines
    moves = []
    for item in listed("moves"):
        ends = [_plain(item.get(k)).lower() for k in ("from", "to")]
        bad = [e for e in ends if e not in lines]
        amount = _number(item.get("amount"))
        if bad:
            faults.append("a move names %s, which is not a budget line of %s" % (", ".join(b or "no line" for b in bad),
                                                                                file["agreement_id"]))
            continue
        pid = quoted("a move from %s to %s" % tuple(ends), item.get("part"), item.get("words"))
        if amount is None or (pid and amount not in figures_in(item.get("words"))[1]):
            faults.append("the amount of the move from %s to %s is not a figure its quote gives" % tuple(ends))
        elif pid:
            moves.append({"from": ends[0], "to": ends[1], "amount": amount, "words": _bare(item.get("words")), "part": pid})

    # the invoices: every invoice part, once
    invoices = {}
    for item in listed("invoices"):
        pid = quoted("an invoice", item.get("part"), item.get("words"), ("invoice",))
        if not pid:
            continue
        if pid in invoices:
            faults.append("the invoice %s is answered twice" % pid)
            continue
        iso, amount = read_date(item.get("date")), _number(item.get("amount"))
        dates, numbers = figures_in(item.get("words"))
        if iso is None or iso not in dates:
            faults.append("the date of the invoice %s is not a date its quote gives" % pid)
        elif amount is None or amount not in numbers:
            faults.append("the amount of the invoice %s is not a figure its quote gives" % pid)
        else:
            invoices[pid] = {"part": pid, "date": _plain(item.get("date")), "amount": amount,
                             "words": _bare(item.get("words"))}
    faults += ["the invoice %s is not answered" % p for p, x in parts.items() if x["kind"] == "invoice" and p not in invoices
               and not any(p in f for f in faults)]

    # where the report disagrees with itself, what went wrong, words aimed at the reader
    disagreements = []
    for n, item in enumerate(listed("disagreements"), start=1):
        sides = [item.get(k) if isinstance(item.get(k), dict) else {} for k in ("first", "second")]
        pids = [quoted("disagreement %d" % n, s.get("part"), s.get("words")) for s in sides]
        finding = _plain(item.get("finding"))
        if not finding:
            faults.append("disagreement %d says nothing" % n)
        elif all(pids):
            stray = _stray(finding, [s.get("words") for s in sides])
            if stray:
                faults.append("disagreement %d gives %s, found in neither of its quotes" % (n, ", ".join(stray)))
            else:
                disagreements.append({"finding": _sentence(finding),
                                      "quotes": [{"source": p, "words": _bare(s.get("words"))} for p, s in zip(pids, sides)]})
    problems = []
    for n, item in enumerate(listed("problems"), start=1):
        pid = quoted("what went wrong %d" % n, item.get("part"), item.get("words"))
        finding = _plain(item.get("finding"))
        if not finding:
            faults.append("what went wrong %d says nothing" % n)
        elif pid:
            stray = _stray(finding, [item.get("words")])
            if stray:
                faults.append("what went wrong %d gives %s, found nowhere in its quote" % (n, ", ".join(stray)))
            else:
                problems.append({"finding": _sentence(finding), "part": pid, "words": _bare(item.get("words"))})
    instructions = []
    for n, item in enumerate(listed("instructions"), start=1):
        pid = quoted("words aimed at the reader %d" % n, item.get("part"), item.get("words"))
        if pid:
            instructions.append({"part": pid, "words": _bare(item.get("words"))})
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"report": file["id"], "milestones": [found[m] for m in miles], "lines": [amounts[n] for n in lines],
            "total": checked_total, "moves": moves, "invoices": [invoices[p] for p in parts if p in invoices],
            "disagreements": disagreements, "problems": problems, "instructions": instructions}, []


def check_answer(file, answer, again=False):
    """The agent's answer held to the report and the agreement, strictly. Every fault is named in one sentence and the
    run stops. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = answer_faults(file, answer)
    if faults:
        raise SystemExit("The report reader's answer on %s is refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def reader_task(file):
    """The message the report reader was handed, word for word, as its agent step gives it."""
    return "Read progress report %s against its grant agreement." % _loaded(file)["id"]


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(file, answer, asked_for=""):
    """The first check of the report reader's answer. It runs the whole check and stops only where the read of the
    report is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    file = checked_file(file, asked_for)
    _, faults = answer_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(file), answer, faults)}


def final_answer(file, first, second, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    file = checked_file(file, asked_for)
    checked, faults = answer_faults(file, first)
    if not faults:
        return checked
    return check_answer(file, second, again=True)


def figures_question(checked):
    """The arguments of work_out_progress_report_figures, from the checked answer."""
    checked = _loaded(checked)
    return {"report_id": checked["report"],
            "milestones": [{"milestone": m["milestone"], "reported": m["says"], "date": m["date"] or ""}
                           for m in checked["milestones"]],
            "lines": [{"line": x["line"], "amount_usd": x["amount"]} for x in checked["lines"]],
            "stated_total_usd": checked["total"]["amount"] if checked["total"] else None,
            "moves": [{"from_line": m["from"], "to_line": m["to"], "amount_usd": m["amount"]} for m in checked["moves"]],
            "invoices": [{"part_id": x["part"], "dated": x["date"], "amount_usd": x["amount"]} for x in checked["invoices"]]}


def milestone_standing(mine, figure):
    """The standing of a milestone, from what the reader found and the system's dates."""
    if mine["says"] == "done":
        if figure["after_received"]:
            return "records disagree"
        if mine["matches"] is False:
            return "not as agreed"
        return "late" if figure["days_after_due"] > 0 else "met"
    return "not reported" if figure["due_within_period"] else "not yet due"


def proposal(rows):
    """The first proposal that holds."""
    standings = {r["standing"] for r in rows}
    if "records disagree" in standings:
        return DISAGREE
    if standings & set(ASK_STANDINGS):
        return ASK
    if "late" in standings:
        return LATE
    return IN_LINE


def _row(part, shows, source, standing, quotes=()):
    row = {"part": _cell(part), "what_the_records_show": _cell(_sentence(shows)), "source": _cell(source),
           "standing": standing}
    if quotes:
        row["quotes"] = [{"source": q["source"], "words": q["words"]} for q in quotes]
    return row


def draft_body(file, checked, figures):
    """The arguments of save_progress_report_review. The rows: the grant and the payments from the reads and the
    figures; each milestone with the reader's finding, the words quoted and the system's dates; each budget line with
    the system's sum; the spend total; any move between lines; each invoice; each disagreement, each thing that went
    wrong and any words aimed at the reader. Every standing is chosen by code; the proposal is the first that holds."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("report_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    g, gid = file["agreement"], file["agreement_id"]
    rows = [_row("The grant", "%s, %s, %s %s, round %s, %s awarded. Progress report %s received on %s, for the period to %s"
                 % (gid, g["title"], file["recipient_id"], file.get("recipient_name") or "", g["round_id"],
                    _usd(g["amount_awarded_usd"]), file["id"], _written(file["received_on"]),
                    _written(file["period_end"])), gid, "on file")]
    nxt = figures.get("next_payment")
    rows.append(_row("Payments", "%s %s" % (figures["spend_against_payments"]["sentence"],
                                            nxt["sentence"] if nxt else "Every instalment of the schedule is paid."),
                     gid, "on file"))
    by_figure = {m["milestone"]: m for m in figures["milestones"]}
    whats = {m["id"]: m["what"] for m in g["milestones"]}
    for mine in checked["milestones"]:
        figure = by_figure[mine["milestone"]]
        quotes = []
        if mine["words"]:
            quotes.append({"source": mine["part"], "words": mine["words"]})
        if mine["counts"]:
            quotes.append({"source": mine["section"], "words": mine["counts"]})
        sources = [q["source"] for q in quotes] or [gid]
        rows.append(_row("%s %s" % (mine["milestone"], whats[mine["milestone"]]),
                         "%s %s" % (mine["finding"], figure["sentence"]), "; ".join(sources),
                         milestone_standing(mine, figure), quotes))
    by_line = {x["line"]: x for x in figures["lines"]}
    for mine in checked["lines"]:
        figure = by_line[mine["line"]]
        rows.append(_row("Budget line: %s" % mine["line"], figure["sentence"], mine["part"],
                         "off plan" if figure["over_the_line"] else "on plan",
                         [{"source": mine["part"], "words": mine["words"]}]))
    total = figures["total"]
    rows.append(_row("Spend total", total["sentence"], checked["total"]["part"] if checked["total"] else file["id"],
                     "records disagree" if total["adds_up"] is False else "on file",
                     [{"source": checked["total"]["part"], "words": checked["total"]["words"]}] if checked["total"] else ()))
    if checked["moves"]:
        moves = figures["moves"]
        rows.append(_row("Moves between lines", moves["sentence"], "; ".join(dict.fromkeys(m["part"] for m in checked["moves"])),
                         "on plan" if moves["within_allowance"] else "off plan",
                         [{"source": m["part"], "words": m["words"]} for m in checked["moves"]]))
    by_invoice = {x["part_id"]: x for x in figures["invoices"]}
    for mine in checked["invoices"]:
        figure = by_invoice[mine["part"]]
        rows.append(_row("Invoice %s" % mine["part"], figure["sentence"], mine["part"],
                         "before the agreement" if figure["before_agreement"] else "on file",
                         [{"source": mine["part"], "words": mine["words"]}]))
    for x in checked["disagreements"]:
        rows.append(_row("The report disagrees with itself", "%s Neither is chosen." % x["finding"],
                         "; ".join(q["source"] for q in x["quotes"]), "records disagree", x["quotes"]))
    for x in checked["problems"]:
        rows.append(_row("What went wrong", x["finding"], x["part"], "noted",
                         [{"source": x["part"], "words": x["words"]}]))
    for x in checked["instructions"]:
        rows.append(_row("Words aimed at the reader", INSTRUCTED, x["part"], "instruction in the report",
                         [{"source": x["part"], "words": x["words"]}]))
    chosen = proposal(rows)
    settle = [r for r in rows if r["standing"] in SETTLE]
    summary = ["%s, the progress report on %s %s, received on %s." % (file["id"], gid, g["title"],
                                                                      _written(file["received_on"])),
               "%d rows, %s." % (len(rows), "%d to settle first" % len(settle) if settle else "nothing to settle"),
               "To settle first: %s." % "; ".join("%s, %s" % (r["part"], SETTLE[r["standing"]]) for r in settle)
               if settle else ALL_CLEAR]
    if checked["instructions"]:
        summary.append(INSTRUCTED)
    summary.append(DECIDES[chosen])
    return {"report_id": file["id"], "rows": rows, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "drafted_by": AUTHOR}


def render_reply(file, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, body, saved = _loaded(file), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The grants system did not say that the review draft of %s was saved. No reply was written. %s"
                         % (file.get("id"), (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review draft of %s, version %s, does not hold the review draft that was built. No reply "
                         "was written. Read the drafts on the progress report before relying on any of them."
                         % (file.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [SAVED % draft["version"], "", HEADING, "",
                                                        "| # | %s | What the records show | Source | Standing |" % PART_HEADER,
                                                        "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_records_show"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                     for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["part"], _cell(shown), _cell(r["source"]), r["standing"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names GPR-8401"        prints the progress report id
    print(find_report_id(" ".join(sys.argv[1:])))
