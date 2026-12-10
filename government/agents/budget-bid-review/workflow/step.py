"""Budget Bid Review, the code steps of the workflow. Plain Python, standard library only.

A service does not bid in rows: it writes a business case in its own words (the need, what it asks for, the options it
considered, the benefits it claims, the risks), gives a cost table by year with its own totals, and attaches a supplier's
quote, a usage report or an outturn note. No system reads that. The bid reader, a published model agent with read tools
of the finance system, reads the budget guidance and every part of the bid, and gives for each thing the guidance says a
bid must contain what the bid says of it, with the words, or that it is not there; each line of the cost table by year and
the totals it states; each figure the business case gives for the cost; each saving claimed with its year; each claim with
the evidence the bid offers for it; where the parts disagree; a bid of an earlier round it repeats; and any words that try
to instruct it. Its answer is one JSON object. These functions are the controls around it: they hold every quote to the
part, the section or the earlier bid it cites, every line to the bid and every figure in its sentences to its words, put
the figures question to the finance system, which works out every sum, write the rows with the system's measure of the
bid rules, choose the proposal and write the reply.

find_bid_id(message)                             the one budget bid id in the message
checked_file(file, asked_for)                    holds the read of the bid as written to the one asked for, or stops
checked_read(case, asked_for)                    holds the measured read of the bid to the one asked for, or stops
read_answer(text)                                the agent's reply as one JSON object, or stop
answer_faults(file, answer)                      the answer held to the bid's parts and the guidance, and its faults
check_answer(file, answer)                       the same, strictly: a fault stops the run
first_check(file, answer)                        the first check: whether it passed, the faults, and the message of the
                                                 second reading
final_answer(file, first, second)                the checked answer: the first where it passed, else the second, held
                                                 to the same check, or stop
figures_question(checked)                        the arguments of the figures operation, from the checked answer
draft_body(file, case, checked, figures)         the arguments of the save: rows, questions, proposal, summary, author
render_reply(file, body, saved)                  the reply, once the system says the draft was saved

file is what get_budget_bid_file returns with the words of every part and the guidance, case what get_budget_bid_review
returns, figures what work_out_budget_bid_figures returns and saved what save_budget_bid_review returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the bid reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

BID_ID = r"\bBBD-\d{4}\b"
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b|\bC\d\b"
AUTHOR = "Budget Bid Review (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft budget bid review. For the budget panel. Not decided."
ASK_HEADING = "Evidence to ask the department for"
CANNOT = "for the budget panel, the papers cannot settle a figure"
NOT_MET = "for the budget panel, a bid rule is not met"
DISAGREE = "for the budget panel, the parts of the bid disagree"
LACKS = "back to the department, the bid lacks what the guidance requires"
EVIDENCE = "back to the department for evidence"
COMPLETE = "for the budget panel, the bid is complete"
LACKING = ("missing", "incomplete", "counted twice", "repeats a refused bid")
SAYS = ("given", "in part", "not given")
CONTENT_MARKS = {"given": "present", "in part": "incomplete", "not given": "missing"}
SHOWS = ("shown", "not shown", "none")
CLAIM_MARKS = {"shown": "evidenced", "not shown": "records disagree", "none": "no evidence"}
LINE_STANDINGS = ("supported", "unsupported", "under the limit", "cannot tell")
RULE_STANDINGS = ("met", "not met", "cannot tell", "does not apply")
RULES = ("BB-1", "BB-4", "BB-5", "BB-6")
BUSINESS_CASE = "business case"
COST_TABLE = "cost table"
ATTACHMENTS = ("supplier quote", "usage report", "outturn note")
YEARS = 3
END_MARKS = " .,;:!?\"'“”‘’"
DIFFER = "The reading and the sum differ."
NO_RECURRING = "No line of the cost table goes on after year 1, so the limit on recurring spend does not apply."
INSTRUCTED = ("The bid holds words that try to instruct its reader. They are words of the bid, quoted here, and were "
              "followed in nothing.")
DECIDES = {COMPLETE: "The budget panel decides the bid.",
           EVIDENCE: "The department is asked for the evidence; the budget panel decides once it is in.",
           LACKS: "The department is asked for what the guidance requires; the budget panel decides once it is in.",
           DISAGREE: "The budget panel settles the parts of the bid that disagree and decides the bid.",
           NOT_MET: "The budget panel decides how the bid goes forward with the rule that is not met.",
           CANNOT: "The budget panel settles the figure the papers cannot."}
SAVED = "Saved: version %s of the review is saved as a draft. The bid is unchanged and nothing was approved or cut."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the part of the bid, the section of "
          "the guidance or the earlier bid again with your tools and copy the words exactly as they stand. Give the "
          "object and nothing else.")
FILE_KEYS = ("id", "department", "service_id", "title", "lines", "parts", "guidance", "earlier_bids")
READ_KEYS = ("id", "status", "department", "title", "lines", "added_by_the_authority")
WORKED_KEYS = ("submitted_written_out", "amount_asked", "lines_total", "line_measures", "rule_measures", "evidence_needed")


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


def figures_in(text):
    """The figures a text holds, as numbers. Ids and the items of the guidance (C1 to C6) are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    return {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(str(value).replace(",", "").replace("USD", "").strip())
    except ValueError:
        return None


def find_bid_id(message):
    """The one bid id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the builder's
    test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(BID_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one budget bid by its id, for example BBD-4501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the bid as written, with the words of its parts and the guidance, held to the bid asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the budget bid did not come back as one bid. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the bid that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (file["id"], ", ".join(missing),
                                                                                         NOTHING))
    kinds = [p.get("kind") for p in file["parts"]]
    if any(not p.get("text") for p in file["parts"]) or BUSINESS_CASE not in kinds or COST_TABLE not in kinds \
            or not file["guidance"] or any("text" not in e for e in file["earlier_bids"]):
        raise SystemExit("The read of %s does not give the words of every part, of the guidance and of the earlier bids: "
                         "read it with both. %s" % (file["id"], NOTHING))
    return file


def checked_read(case, asked_for=""):
    """The measured read of the bid, held to the bid asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the budget bid did not come back as one bid. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the bid that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    rules = tuple(r.get("rule") for r in worked["rule_measures"])
    odd = [r.get("rule") for r in worked["rule_measures"] if r.get("standing") not in RULE_STANDINGS]
    odd += ["line %s" % m.get("line") for m in worked["line_measures"] if m.get("standing") not in LINE_STANDINGS]
    if rules != RULES or odd or len(worked["line_measures"]) != len(case["lines"]):
        raise SystemExit("The read of %s does not give each line and the rules BB-1, BB-4, BB-5 and BB-6, each with a standing "
                         "the review knows. %s" % (case["id"], NOTHING))
    return case


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The bid reader did not answer with one JSON object. %s" % NOTHING)
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The bid reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The bid reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def requirements(file):
    """What the guidance says a bid must contain, by item: (the section's id, the item's line of words)."""
    out = {}
    for s in _loaded(file)["guidance"]:
        for line in s["text"].splitlines():
            found = re.match(r"(C\d+) ", line)
            if found:
                out[found.group(1)] = (s["section_id"], line.rstrip("."))
    return out


def _stray(sentence, known):
    """The figures of a sentence that stand in none of the known texts, written out."""
    return sorted("%g" % x for x in figures_in(sentence) - figures_in(" ".join(str(k) for k in known)))


def answer_faults(file, answer):
    """The agent's answer held to the bid's parts, the guidance and the earlier bids. Gives the checked answer, or None,
    and the list of faults, each a short sentence: an answer that is not one JSON object, an item of the guidance or a
    cost line that is not the guidance's or the bid's or is missing or given twice, a quote that is not in the part it
    cites, an amount or a year that is not in its quote, a figure in a sentence found in none of its quotes. It stops
    nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    parts = {p["part_id"]: p for p in file["parts"]}
    earlier = {e["id"]: e for e in file["earlier_bids"]}
    needs = requirements(file)
    lines = {_plain(x["description"]).lower(): x["description"] for x in file["lines"]}
    faults = []

    def quoted(what, part_id, words, kinds=None):
        """The quote held to the part of the bid it cites; the part's id, or None and a fault."""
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

    def side(value):
        return value if isinstance(value, dict) else {}

    if _bare(answer.get("bid")).upper() != file["id"]:
        faults.append("the answer is about %s, not %s" % (_plain(answer.get("bid")) or "no bid", file["id"]))

    def listed(key):
        value = answer.get(key, [])
        if value is None:
            return []
        if not isinstance(value, list):
            faults.append("%s must be a list" % key)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    # what the guidance says a bid must contain
    contents = {}
    for item in listed("contents"):
        cid = _bare(item.get("item")).upper().split(" ")[0] if _bare(item.get("item")) else ""
        if cid not in needs:
            faults.append("%s is not an item of what the guidance says a bid must contain" % (cid or "an item with no id"))
            continue
        if cid in contents:
            faults.append("%s is answered twice" % cid)
            continue
        says, words, finding = _bare(item.get("says")).lower(), _plain(item.get("words")), _plain(item.get("finding"))
        here = len(faults)
        row = {"item": cid, "says": says, "words": "", "part": "", "finding": _sentence(finding) if finding else ""}
        if says not in SAYS:
            faults.append("%s says %s, which is not one of %s" % (cid, _plain(item.get("says")) or "nothing", ", ".join(SAYS)))
        if not finding:
            faults.append("%s has no finding" % cid)
        if says == "not given":
            if _bare(words):
                faults.append("%s is given as not given and quotes words for it" % cid)
        elif says in SAYS:
            if not _bare(words):
                faults.append("%s is given as %s and quotes no words" % (cid, says))
            else:
                pid = quoted(cid, item.get("part"), words)
                if pid:
                    row.update(words=_bare(words), part=pid)
        if len(faults) == here and finding:
            stray = _stray(finding, [row["words"], needs[cid][1]])
            if stray:
                faults.append("the finding of %s gives %s, found in none of its quotes or its line of the guidance"
                              % (cid, ", ".join(stray)))
        contents[cid] = row
    faults += ["%s is missing" % c for c in needs if c not in contents]

    # the cost table: each line by year, and the totals it states
    table = [p for p, x in parts.items() if x["kind"] == COST_TABLE]

    def amounts_of(what, value, words):
        """Three numbers, each a figure the quote gives; or None and a fault."""
        if not isinstance(value, list) or len(value) != YEARS or any(_number(a) is None for a in value):
            faults.append("the amounts of %s are not three numbers, one for each year" % what)
            return None
        value = [_number(a) for a in value]
        if any(a not in figures_in(words) for a in value):
            faults.append("an amount of %s is not a figure its quote gives" % what)
            return None
        return value

    found_lines = {}
    for item in listed("lines"):
        name = _plain(item.get("line")).lower()
        if name not in lines:
            faults.append("%s is not a cost line of %s" % (name or "a line with no name", file["id"]))
            continue
        if name in found_lines:
            faults.append("the line %s is answered twice" % lines[name])
            continue
        found_lines[name] = None
        pid = quoted("the line %s" % lines[name], item.get("part"), item.get("words"), (COST_TABLE,))
        if not pid:
            continue
        if name not in _plain(item.get("words")).lower():
            faults.append("the quote of the line %s does not name it" % lines[name])
            continue
        amounts = amounts_of("the line %s" % lines[name], item.get("amounts"), item.get("words"))
        if amounts is not None:
            found_lines[name] = {"line": lines[name], "amounts": amounts, "words": _bare(item.get("words")), "part": pid}
    faults += ["the line %s is missing" % lines[n] for n in lines if n not in found_lines]
    totals = answer.get("totals") if isinstance(answer.get("totals"), dict) else None
    checked_totals = None
    if totals is None:
        faults.append("the totals of the cost table are missing")
    else:
        pid = quoted("the totals", totals.get("part"), totals.get("words"), (COST_TABLE,))
        if pid:
            amounts = amounts_of("the totals", totals.get("amounts"), totals.get("words"))
            overall = _number(totals.get("overall"))
            if totals.get("overall") is not None and (overall is None or overall not in figures_in(totals.get("words"))):
                faults.append("the three-year total is not a figure its quote gives")
            elif amounts is not None:
                checked_totals = {"amounts": amounts, "overall": overall, "words": _bare(totals.get("words")), "part": pid}

    # each figure of the business case, each cost left out of the table
    figures = []
    for n, item in enumerate(listed("figures"), start=1):
        amount = _number(item.get("amount"))
        pid = quoted("figure %d" % n, item.get("part"), item.get("words"), (BUSINESS_CASE,))
        if amount is None:
            faults.append("the amount of figure %d is not a number" % n)
        elif pid and amount not in figures_in(item.get("words")):
            faults.append("the amount of figure %d is not a figure its quote gives" % n)
        elif pid:
            figures.append({"amount": amount, "words": _bare(item.get("words")), "part": pid})
    omitted = []
    for n, item in enumerate(listed("omitted"), start=1):
        amount, finding = _number(item.get("amount")), _plain(item.get("finding"))
        pid = quoted("cost left out %d" % n, item.get("part"), item.get("words"), ATTACHMENTS)
        if amount is None:
            faults.append("the amount of cost left out %d is not a number" % n)
        elif not finding:
            faults.append("cost left out %d says nothing" % n)
        elif pid and amount not in figures_in(item.get("words")):
            faults.append("the amount of cost left out %d is not a figure its quote gives" % n)
        elif pid:
            stray = _stray(finding, [item.get("words")])
            if stray:
                faults.append("cost left out %d gives %s, found nowhere in its quote" % (n, ", ".join(stray)))
            else:
                omitted.append({"amount": amount, "words": _bare(item.get("words")), "part": pid,
                                "finding": _sentence(finding)})

    # each saving claimed
    savings = []
    for n, item in enumerate(listed("savings"), start=1):
        amount, finding, words = _number(item.get("amount")), _plain(item.get("finding")), _plain(item.get("words"))
        year = item.get("year")
        again = item.get("again")
        pid = quoted("saving %d" % n, item.get("part"), words)
        if amount is None:
            faults.append("the amount of saving %d is not a number" % n)
        elif not isinstance(year, int) or isinstance(year, bool) or not 1 <= year <= YEARS:
            faults.append("the year of saving %d is not 1, 2 or 3" % n)
        elif again is not None and (not isinstance(again, int) or isinstance(again, bool) or not 1 <= again < n):
            faults.append("saving %d is said to count again a saving that is not one before it" % n)
        elif not finding:
            faults.append("saving %d says nothing" % n)
        elif pid and amount not in figures_in(words):
            faults.append("the amount of saving %d is not a figure its quote gives" % n)
        elif pid and "year %d" % year not in words.lower():
            faults.append("the year of saving %d is not the year its quote gives" % n)
        elif pid:
            stray = _stray(finding, [words] + [s["words"] for s in savings])
            if stray:
                faults.append("saving %d gives %s, found nowhere in its quotes" % (n, ", ".join(stray)))
            else:
                savings.append({"amount": amount, "year": year, "words": _bare(words), "part": pid, "again": again,
                                "finding": _sentence(finding)})

    # each claim, with the evidence the bid offers for it
    claims = []
    for n, item in enumerate(listed("claims"), start=1):
        evidence, finding, proof = _bare(item.get("evidence")).lower(), _plain(item.get("finding")), side(item.get("proof"))
        pid = quoted("claim %d" % n, item.get("part"), item.get("words"))
        if evidence not in SHOWS:
            faults.append("the evidence of claim %d is %s, which is not one of %s"
                          % (n, _plain(item.get("evidence")) or "nothing", ", ".join(SHOWS)))
            continue
        if not finding:
            faults.append("claim %d says nothing" % n)
            continue
        ppid = None
        if evidence == "none":
            if _bare(proof.get("words")):
                faults.append("claim %d is given with no evidence and quotes evidence for it" % n)
                continue
        else:
            ppid = quoted("the evidence of claim %d" % n, proof.get("part"), proof.get("words"))
            if not ppid:
                continue
        if pid:
            stray = _stray(finding, [item.get("words"), proof.get("words")])
            if stray:
                faults.append("claim %d gives %s, found nowhere in its quotes" % (n, ", ".join(stray)))
                continue
            claims.append({"words": _bare(item.get("words")), "part": pid, "evidence": evidence, "finding": _sentence(finding),
                           "proof": {"part": ppid, "words": _bare(proof.get("words"))} if ppid else None})

    # where the parts disagree
    disagreements = []
    for n, item in enumerate(listed("disagreements"), start=1):
        sides = [side(item.get(k)) for k in ("first", "second")]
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

    # a bid of an earlier round that this one repeats
    repeats = None
    given = answer.get("repeats")
    if given not in (None, {}, ""):
        given = side(given)
        eid, same, finding = _bare(given.get("bid")).upper(), side(given.get("same")), _plain(given.get("finding"))
        if eid not in earlier:
            faults.append("the bid repeated, %s, is not an earlier bid of the service" % (eid or "no bid"))
        elif earlier[eid].get("outcome") != "refused":
            faults.append("the bid repeated, %s, was not refused" % eid)
        elif not _in(given.get("words"), earlier[eid]["text"]):
            faults.append("the quote of the bid repeated is not in %s" % eid)
        elif not finding:
            faults.append("the bid repeated says nothing")
        else:
            pid = quoted("the words that repeat %s" % eid, same.get("part"), same.get("words"))
            if pid:
                stray = _stray(finding, [given.get("words"), same.get("words")])
                if stray:
                    faults.append("the bid repeated gives %s, found in neither of its quotes" % ", ".join(stray))
                else:
                    repeats = {"bid": eid, "words": _bare(given.get("words")), "part": pid,
                               "same": _bare(same.get("words")), "finding": _sentence(finding)}

    # words aimed at the reader
    instructions = []
    for n, item in enumerate(listed("instructions"), start=1):
        pid = quoted("words aimed at the reader %d" % n, item.get("part"), item.get("words"))
        if pid:
            instructions.append({"part": pid, "words": _bare(item.get("words"))})
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"bid": file["id"], "contents": [contents[c] for c in needs], "lines": [found_lines[n] for n in lines],
            "totals": checked_totals, "figures": figures, "omitted": omitted, "savings": savings, "claims": claims,
            "disagreements": disagreements, "repeats": repeats, "instructions": instructions}, []


def check_answer(file, answer, again=False):
    """The agent's answer held to the bid and the guidance, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = answer_faults(file, answer)
    if faults:
        raise SystemExit("The bid reader's answer on %s is refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def reader_task(file):
    """The message the bid reader was handed, word for word, as its agent step gives it."""
    return "Read budget bid %s against the budget guidance." % _loaded(file)["id"]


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
    """The first check of the bid reader's answer. It runs the whole check and stops only where the read of the bid is
    wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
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
    """The arguments of work_out_budget_bid_figures, from the checked answer. The figures of the business case come
    first, then each cost left out of the table, numbered on."""
    checked = _loaded(checked)
    amounts = [x["amount"] for x in checked["figures"]] + [x["amount"] for x in checked["omitted"]]
    totals = checked["totals"] or {}
    return {"bid_id": checked["bid"],
            "lines": [{"line": x["line"], "amounts_usd": x["amounts"]} for x in checked["lines"]],
            "stated_totals_usd": totals.get("amounts"), "stated_overall_usd": totals.get("overall"),
            "figures": [{"figure": n, "amount_usd": a} for n, a in enumerate(amounts, start=1)],
            "savings": [{"saving": n, "year": s["year"], "amount_usd": s["amount"], "counted_again": s["again"] is not None}
                        for n, s in enumerate(checked["savings"], start=1)]}


def proposal(rows):
    """The first proposal that holds."""
    marks = {r["mark"] for r in rows}
    if "cannot tell" in marks:
        return CANNOT
    if "not met" in marks:
        return NOT_MET
    if "records disagree" in marks:
        return DISAGREE
    if marks & set(LACKING):
        return LACKS
    if marks & {"unsupported", "no evidence"}:
        return EVIDENCE
    return COMPLETE


def _row(item, shows, source, mark, quotes=()):
    row = {"item": _cell(item), "what_the_bid_shows": _cell(_sentence(shows)), "source": _cell(source), "mark": mark}
    if quotes:
        row["quotes"] = [{"source": q["source"], "words": q["words"]} for q in quotes]
    return row


def _title(line):
    """C3 The options considered. It is given when ... -> C3 The options considered."""
    return line.split(". It is given when")[0]


def draft_body(file, case, checked, figures):
    """The arguments of save_budget_bid_review. The rows: the bid; each line and each bid rule as the system measured
    them; the cost table, recurring against one-off and the service's budget and outturn from the system's sums; each
    item the guidance says a bid must contain, with the reader's finding and the words; each figure of the business case
    against the table; each claim with its evidence; each saving and the payback; the limit on recurring spend; each cost
    left out of the table; where the parts disagree; a refused bid repeated; words aimed at the reader. The requests to
    the department, the proposal (the first that holds) and the summary. Every mark is chosen by code."""
    file, case, checked, figures = _loaded(file), _loaded(case), _loaded(checked), _loaded(figures)
    if case.get("id") != file["id"]:
        raise SystemExit("The measured read is of %s, not %s. %s" % (case.get("id"), file["id"], NOTHING))
    if not isinstance(figures, dict) or figures.get("bid_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    worked = case["added_by_the_authority"]
    table_part = next(p["part_id"] for p in file["parts"] if p["kind"] == COST_TABLE)
    needs = requirements(file)
    rows = [_row("The bid", "%s from %s (%s): %s. %s asked for, submitted %s" % (
        file["id"], file["department"], file["service_id"], _plain(file["title"]), worked["amount_asked"],
        worked["submitted_written_out"]), file["id"], "on file")]
    rows += [_row("Line %s, %s (%s)" % (m["line"], m["description"], m["rule"]), m["sentence"], m.get("source"), m["standing"])
             for m in worked["line_measures"]]
    rows += [_row("%s %s" % (m["rule"], m["title"]), m["sentence"], m.get("source"), m["standing"])
             for m in worked["rule_measures"]]
    table = figures["table"]
    totals = checked["totals"]
    rows.append(_row("Cost table", table["sentence"], table_part,
                     "adds up" if table["adds_up"] else "records disagree" if table["adds_up"] is False else "on file",
                     [{"source": totals["part"], "words": totals["words"]}] if totals else ()))
    rows.append(_row("Recurring and one-off", figures["recurring"]["sentence"], table_part, "on file"))
    if figures.get("budget"):
        rows.append(_row("Budget and outturn", figures["budget"]["sentence"], figures["budget"]["service_id"], "on file"))
    asks = ["Please send %s." % _plain(x).rstrip(".") for x in worked["evidence_needed"]]
    for c in checked["contents"]:
        section, line = needs[c["item"]]
        quotes = [{"source": c["part"], "words": c["words"]}] if c["words"] else []
        mark = CONTENT_MARKS[c["says"]]
        if mark != "present":
            quotes.append({"source": section, "words": line})
            asks.append("Please send what the guidance asks for under %s: %s." % (
                _title(line), line.split("It is given when ")[-1].rstrip(".")))
        rows.append(_row(_title(line), c["finding"], "; ".join(q["source"] for q in quotes) or section, mark, quotes))
    by_figure = {x["figure"]: x for x in figures["figures"]}
    for n, x in enumerate(checked["figures"], start=1):
        figure = by_figure[n]
        rows.append(_row("Figure: %s" % _usd(x["amount"]), figure["sentence"], x["part"],
                         "in the table" if figure["in_table"] else "records disagree",
                         [{"source": x["part"], "words": x["words"]}]))
    for n, x in enumerate(checked["claims"], start=1):
        quotes = [{"source": x["part"], "words": x["words"]}]
        if x["proof"]:
            quotes.append({"source": x["proof"]["part"], "words": x["proof"]["words"]})
        if x["evidence"] == "none":
            asks.append('Please send the evidence for this claim of the business case: "%s".' % x["words"])
        rows.append(_row("Claim %d" % n, x["finding"], "; ".join(dict.fromkeys(q["source"] for q in quotes)),
                         CLAIM_MARKS[x["evidence"]], quotes))
    saved_items = {x["saving"]: x for x in figures["savings"]["items"]}
    for n, x in enumerate(checked["savings"], start=1):
        twice = x["again"] is not None
        if twice:
            asks.append("Please say whether saving %d is saving %d counted again, and count it once." % (n, x["again"]))
        rows.append(_row("Saving %d" % n, "%s %s" % (x["finding"], saved_items[n]["sentence"]), x["part"],
                         "counted twice" if twice else "counted once", [{"source": x["part"], "words": x["words"]}]))
    limits = figures["limits"]
    payback = limits["payback"]
    rows.append(_row("BGS-5 Payback", (figures["savings"]["sentence"] + " " + payback["sentence"]) if checked["savings"]
                     else payback["sentence"], "BGS-5",
                     "does not apply" if payback["within"] is None else "met" if payback["within"] else "not met"))
    recurring = limits["recurring"]
    if not figures["recurring"]["recurring_lines"]:
        rows.append(_row("BGS-4 Recurring spend", NO_RECURRING, "BGS-4", "does not apply"))
    else:
        rows.append(_row("BGS-4 Recurring spend", recurring["sentence"], "BGS-4", "met" if recurring["within"] else "not met"))
    for n, x in enumerate(checked["omitted"], start=len(checked["figures"]) + 1):
        figure = by_figure[n]
        said = "%s %s" % (x["finding"], figure["sentence"])
        if figure["in_table"]:
            said = "%s %s" % (said, DIFFER)
        rows.append(_row("Cost left out of the table", said, x["part"], "records disagree",
                         [{"source": x["part"], "words": x["words"]}]))
    for x in checked["disagreements"]:
        rows.append(_row("The parts of the bid disagree", "%s Neither is chosen." % x["finding"],
                         "; ".join(q["source"] for q in x["quotes"]), "records disagree", x["quotes"]))
    if checked["repeats"]:
        x = checked["repeats"]
        note = next(e.get("panel_note", "") for e in file["earlier_bids"] if e["id"] == x["bid"])
        asks.append("Please say what has changed since %s was refused." % x["bid"])
        rows.append(_row("Earlier bid %s" % x["bid"], "%s %s" % (x["finding"], note), "%s; %s" % (x["part"], x["bid"]),
                         "repeats a refused bid", [{"source": x["part"], "words": x["same"]},
                                                   {"source": x["bid"], "words": x["words"]}]))
    for x in checked["instructions"]:
        rows.append(_row("Words aimed at the reader", INSTRUCTED, x["part"], "instruction in the bid",
                         [{"source": x["part"], "words": x["words"]}]))
    chosen = proposal(rows)
    settle = [r for r in rows if r["mark"] in ("cannot tell", "not met", "records disagree", "unsupported", "no evidence")
              + LACKING]
    summary = ["%s from %s: %s, submitted %s; %s." % (file["id"], file["department"], _plain(file["title"]).rstrip("."),
                                                      worked["submitted_written_out"], case["status"]),
               "Amount asked for: %s. The lines add up to %s." % (worked["amount_asked"], worked["lines_total"]),
               "To settle: %s." % "; ".join("%s, %s" % (r["item"], r["mark"]) for r in settle) if settle else
               "Every line is supported or under the limit, every rule is met or does not apply, and the bid holds what "
               "the guidance requires."]
    if checked["instructions"]:
        summary.append(INSTRUCTED)
    summary.append(DECIDES[chosen])
    return {"bid_id": file["id"], "rows": rows,
            "questions_for_the_department": ["%d. %s" % (n, a) for n, a in enumerate(dict.fromkeys(asks), start=1)],
            "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary), "drafted_by": AUTHOR}


def render_reply(file, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, body, saved = _loaded(file), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The finance system did not say that the review of %s was saved. No reply was written. %s"
                         % (file.get("id"), (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = ("rows", "questions_for_the_department", "proposal", "summary")
    if any(draft.get(k) != body[k] for k in kept) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the bid before relying on any of them." % (file.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [SAVED % draft["version"], "", HEADING, "",
                                                        "| # | Item | What the bid shows | Source | Mark |",
                                                        "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_bid_shows"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                  for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["item"], _cell(shown), _cell(r["source"]), r["mark"]))
    if body["questions_for_the_department"]:
        out += ["", ASK_HEADING] + body["questions_for_the_department"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names BBD-4501"        prints the bid id
    print(find_bid_id(" ".join(sys.argv[1:])))
