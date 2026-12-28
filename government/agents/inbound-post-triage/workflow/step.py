"""Inbound Post Triage, the code steps of the workflow. Plain Python, standard library only.

The post room scans the letters that arrive and the shared mailboxes fill with email. No system reads them: the post
reader, a published model agent with read tools of the case system, reads one item, says what kind of paper it is,
finds the case or cases it belongs to anywhere in the authority, and quotes each date, each sign of urgency or of a
vulnerable person, each enclosure and any text that tries to instruct its reader. Its answer is one JSON object. These
functions are the controls around it: they check the answer against the item as read before anything is saved, put the
figures question to the case system, which works out every date, working day, urgency rule, team and status, choose the
proposal, and write the reply.

find_item_id(message)                                the one post item id in the message
read_answer(text)                                    the agent's reply as one JSON object, or stop
checked_item(item_read, asked)                       holds the read of the item to the one asked for, or stops
answer_faults(answer, item_read)                     the answer held to the item, and its faults
check_answer(answer, item_read, asked)               holds every part of the answer to the item
first_check(answer, item_read, asked)                the first check: whether it passed, the faults, and the message
                                                     of the second reading
final_answer(first, second, item_read, asked)        the answer the rest of the graph uses: the first where it passed,
                                                     else the second, held to the same check, or stop
figures_question(checked)                            the arguments of the figures operation, from the checked answer
draft_body(checked, figures)                         the arguments of the save: rows, proposal, summary, author
render_reply(item_read, body, saved)                 the reply, once the system says the draft was saved

item_read is what get_post_item returns, figures what work_out_post_figures returns and saved what save_post_triage
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the post reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

ITEM_ID = r"\bPST-\d{4}\b"
ID = r"\b(?:PST|HAA|HRA|LAP|BPA|PCN|REQ|FOI|ENF|RES|BUS|PRM)-\d{4}\b|\b(?:UR|PK)-\d{1,2}\b"
CASE_ID = r"(?:HAA|HRA|LAP|BPA|PCN|REQ|FOI|ENF)-\d{4}"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Inbound Post Triage (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft triage of a post item. For the post room supervisor. Nothing is filed."
KINDS = ("evidence for an application", "appeal or request for review", "objection or representation",
         "reply to a question from an officer", "complaint", "request for information", "change of circumstances",
         "letter from a solicitor or representative", "court or tribunal paper", "payment or cheque",
         "post for another body", "advertising", "new request for a service")
DATE_KINDS = ("hearing", "loss of home or heating", "deadline", "other")
MATCHES = ("reference", "name and address", "both", "address")
MARKS = ("kind of paper", "case matched", "reference does not match", "not told apart", "no case found", "date given",
         "urgent, in the words", "vulnerable, in the words", "vulnerable, registry flag", "enclosure", "for another body",
         "instruction in the item")
QUOTED_MARKS = ("kind of paper", "case matched", "reference does not match", "not told apart", "date given",
                "urgent, in the words", "vulnerable, in the words", "enclosure", "for another body",
                "instruction in the item")
DUTY = "for the duty officer now, an urgency rule is met"
SUPERVISOR = "for the post room supervisor, no one open case is told"
ANOTHER_BODY = "return to sender or pass on, post for another body"
SERVICE_INBOX = "to the service inbox, a new request for a service"
CASE_TEAM = "for the case's team, the item with its case"
DIFFER = "The reading and the sum differ."
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _ids(text):
    return [x.upper() for x in re.findall(ID, str(text or ""), re.I)]


def _flat_ref(text):
    return "".join(ch for ch in str(text or "").upper() if ch.isalnum())


def find_item_id(message):
    """The one post item id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ITEM_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one post item by its id, for example PST-7301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The post reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The post reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The post reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def item_words(item_read):
    """The parts of the item a quote may come from: the sender as written, the reference as written, the subject and
    the text."""
    sender = item_read.get("sender_as_written") or {}
    parts = [sender.get("name"), sender.get("address"), sender.get("email"), item_read.get("reference_as_written"),
             item_read.get("subject"), item_read.get("text")]
    return [_plain(x) for x in parts if x]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_is_in(item_read, quote):
    """A quote is in the item when one part holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = list(item_words(item_read))
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def checked_item(item_read, asked_for=""):
    """The read of the item, held to the item asked for. A read that is not one item, or is another item, stops the run:
    a second reading cannot mend it."""
    item_read = _loaded(item_read)
    if not isinstance(item_read, dict) or not item_read.get("id"):
        raise SystemExit("The read of the post item did not come back as one item. %s" % NOTHING)
    if asked_for and item_read["id"] != asked_for:
        raise SystemExit("The message names %s and the item that was read is %s. %s" % (asked_for, item_read["id"],
                                                                                      NOTHING))
    return item_read


def answer_faults(answer, item_read):
    """The agent's answer held to the item as read and to the lists of the post room. Gives the checked answer and the
    list of faults, each a short sentence: an answer that is not one JSON object, a kind or a mark off the list, an id
    that is not well formed, a missing part, a quote that is not in the item, a figure in a finding found nowhere. It
    stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    item_read = _loaded(item_read)
    pid = item_read["id"]
    faults = []
    if str(answer.get("item", pid)).upper() != pid:
        faults.append("the answer is about %s, not %s" % (answer.get("item"), pid))
    kind = _plain(answer.get("kind")).lower()
    if kind not in KINDS:
        faults.append("the kind %r is not one of the kinds of paper" % answer.get("kind"))
    cases = answer.get("cases") if isinstance(answer.get("cases"), list) else []
    if not isinstance(answer.get("cases"), list):
        faults.append("the answer gives no list of cases")
    case_ids = []
    for c in cases:
        cid = _plain(c).upper()
        if not re.fullmatch(CASE_ID, cid):
            faults.append("the case %s is not a well formed case id" % c)
        elif cid not in case_ids:
            case_ids.append(cid)
    dates = answer.get("dates") if isinstance(answer.get("dates"), list) else []
    checked_dates = []
    for n, x in enumerate(dates, start=1):
        x = x if isinstance(x, dict) else {}
        words, what = _plain(x.get("words")), _plain(x.get("what")).lower()
        if what not in DATE_KINDS:
            faults.append("date %d is for %r, which is not one of the kinds of date" % (n, x.get("what")))
        if not quote_is_in(item_read, words):
            faults.append("the words of date %d are not in %s: %r" % (n, pid, words))
        checked_dates.append({"words": words.strip(QUOTE_ENDS), "what": what})
    findings = answer.get("findings")
    if not isinstance(findings, list) or not findings:
        faults.append("the answer has no finding")
        findings = []
    rows = []
    for k, f in enumerate(findings, start=1):
        f = f if isinstance(f, dict) else {}
        mark, finding, quote = _plain(f.get("mark")).lower(), _plain(f.get("finding")), _plain(f.get("quote"))
        source, match = _plain(f.get("source")) or "-", _plain(f.get("match")).lower()
        if mark not in MARKS:
            faults.append("finding %d has the mark %r, which is not on the list" % (k, f.get("mark")))
        if not finding:
            faults.append("finding %d says nothing" % k)
        tokens = [t for t in re.split(r"[,;\s]+", source) if t and t != "-"]
        for token in tokens:
            if not re.fullmatch(ID, token.upper()):
                faults.append("finding %d cites %s, which is not a well formed id" % (k, token))
        if quote and not quote_is_in(item_read, quote):
            faults.append("the quote of finding %d is not in %s: %r" % (k, pid, quote))
        if mark in QUOTED_MARKS and not quote:
            faults.append("finding %d is marked %s and quotes no words" % (k, mark))
        said = re.sub(ID, " ", finding, flags=re.I)
        where = " ".join([quote, source] + item_words(item_read))
        for figure in re.findall(FIGURE, said):
            if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(figure), where):
                faults.append("finding %d gives the figure %s, which is found nowhere in the item" % (k, figure))
        cited = [t.upper() for t in tokens]
        if mark == "case matched":
            in_cases = [t for t in cited if re.fullmatch(CASE_ID, t)]
            if len(in_cases) != 1:
                faults.append("finding %d is marked case matched and cites %d cases, not one" % (k, len(in_cases)))
            elif in_cases[0] not in case_ids:
                faults.append("finding %d matches %s, which is not in the answer's cases" % (k, in_cases[0]))
            if match not in MATCHES:
                faults.append("finding %d is marked case matched and says it was matched by %r, which is not one of: %s"
                              % (k, f.get("match"), ", ".join(MATCHES)))
            elif match in ("reference", "both") and in_cases and _flat_ref(in_cases[0]) not in _flat_ref(quote):
                faults.append("finding %d says %s was matched by the reference, and its quote does not hold %s"
                              % (k, in_cases[0], in_cases[0]))
        if mark == "not told apart" and len(cited) < 2:
            faults.append("finding %d is marked not told apart and cites %d id(s), not two or more" % (k, len(cited)))
        if mark == "vulnerable, registry flag" and not [t for t in cited if t.startswith("RES-")]:
            faults.append("finding %d is marked vulnerable, registry flag and cites no resident" % k)
        rows.append({"mark": mark, "finding": finding, "quote": quote, "source": ", ".join(cited) or "-",
                     "match": match if mark == "case matched" else ""})
    marks = [r["mark"] for r in rows]
    if marks.count("kind of paper") != 1:
        faults.append("the answer must have one finding marked kind of paper, and it has %d" % marks.count("kind of paper"))
    for cid in case_ids:
        if not [r for r in rows if r["mark"] == "case matched" and cid in _ids(r["source"])]:
            faults.append("the case %s has no finding marked case matched" % cid)
    if case_ids and "no case found" in marks:
        faults.append("the answer names a case and has a finding marked no case found")
    if not case_ids and "no case found" not in marks and "not told apart" not in marks:
        faults.append("the answer names no case, and has no finding marked no case found or not told apart")
    for n, x in enumerate(checked_dates, start=1):
        if x["words"] and not [r for r in rows if r["mark"] == "date given" and x["words"] in r["quote"]]:
            faults.append("date %d, %r, has no finding marked date given that quotes it" % (n, x["words"]))
    return {"item": pid, "kind": kind, "cases": case_ids, "dates": checked_dates, "findings": rows}, faults


def check_answer(answer, item_read, asked_for="", again=False):
    """The agent's answer held to the item as read, strictly. Every fault is named in one sentence and the run stops.
    again says that the answer is the one of the second reading."""
    item_read = checked_item(item_read, asked_for)
    checked, faults = answer_faults(answer, item_read)
    if faults:
        raise SystemExit("The post reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(pid):
    """The message the post reader was handed, word for word, as the agent step gives it."""
    return "Triage post item %s." % pid


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_check(answer, item_read, asked_for=""):
    """The first check of the post reader's answer. It runs the whole check and stops only where the read of the item is
    wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    item_read = checked_item(item_read, asked_for)
    _, faults = answer_faults(answer, item_read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(item_read["id"]), answer, faults)}


def final_answer(first, second, item_read, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    item_read = checked_item(item_read, asked_for)
    checked, faults = answer_faults(first, item_read)
    if not faults:
        return checked
    return check_answer(second, item_read, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_post_figures, from the checked answer: the kind, the cases, each date with what it is
    for, and every resident the answer cites."""
    checked = _loaded(checked)
    residents = []
    for r in checked["findings"]:
        for i in _ids(r["source"]):
            if i.startswith("RES-") and i not in residents:
                residents.append(i)
    return {"item_id": checked["item"], "kind": checked["kind"], "case_ids": checked["cases"],
            "dates": [{"words": x["words"], "what": x["what"]} for x in checked["dates"]], "resident_ids": residents}


def proposal(checked, figures, rows):
    """The first proposal that holds. A vulnerable person is always shown and changes none."""
    marks = {r["mark"] for r in rows}
    if figures.get("urgency_rules_met"):
        return DUTY
    no_case = not checked["cases"] and checked["kind"] not in ("post for another body", "new request for a service")
    if "not told apart" in marks or "disagree" in marks or no_case or [c for c in figures["cases"] if not c.get("open")]:
        return SUPERVISOR
    if checked["kind"] == "post for another body":
        return ANOTHER_BODY
    if checked["kind"] == "new request for a service":
        return SERVICE_INBOX
    return CASE_TEAM


def draft_body(checked, figures):
    """The arguments of save_post_triage. The checked answer is held to what the case system worked out first: an id it
    does not hold, a kind that is not on its list, or date words not in the item stop the run. A registry flag the
    answer marks that the system does not hold, or misses, is saved as a row marked disagree for the supervisor. Then the
    reader's findings in its own words, a row of the system's figures for the kind, each case and each date, the
    proposal chosen by code and a summary in the system's sentences."""
    checked, figures = _loaded(checked), _loaded(figures)
    if figures.get("item_id") != checked["item"]:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("item_id"), checked["item"],
                                                                              NOTHING))
    faults = []
    if figures.get("ids_not_held"):
        faults.append("the authority does not hold %s" % ", ".join(figures["ids_not_held"]))
    if not (figures.get("kind") or {}).get("held"):
        faults.append("the post room has no kind of paper called %s" % checked["kind"])
    for x in figures.get("dates") or []:
        if not x.get("in_item"):
            faults.append("the words %r are not in the item" % x.get("words"))
    if faults:
        raise SystemExit("The triage of %s is not saved: %s. %s" % (checked["item"], "; ".join(faults), NOTHING))
    rows = []
    for r in checked["findings"]:
        finding = r["finding"]
        if r["mark"] == "case matched":
            finding = "%s Matched by: %s." % (finding, r["match"])
        rows.append({"mark": r["mark"], "finding": finding, "quote": r["quote"], "source": r["source"]})
    kind = figures["kind"]
    rows.append({"mark": "team", "finding": _plain(kind["sentence"]), "quote": "", "source": kind.get("id") or "-"})
    for c in figures["cases"]:
        rows.append({"mark": "case open" if c.get("open") else "case not open", "finding": _plain(c["sentence"]),
                     "quote": "", "source": c["case_id"]})
    for x in figures.get("dates") or []:
        rows.append({"mark": "urgency rule met" if x.get("rule_met") else "no urgency rule met",
                     "finding": _plain(x["sentence"]), "quote": "", "source": x.get("rule_met") or "-"})
    flagged = sorted(p["resident_id"] for p in figures.get("residents") or [] if p.get("vulnerability_flag"))
    marked = sorted({i for r in checked["findings"] if r["mark"] == "vulnerable, registry flag"
                     for i in _ids(r["source"]) if i.startswith("RES-")})
    if flagged != marked:
        rows.append({"mark": "disagree", "quote": "", "source": ", ".join(sorted(set(flagged) | set(marked))),
                     "finding": "%s The registry flags %s and the reading marks %s." % (
                         DIFFER, ", ".join(flagged) or "no one", ", ".join(marked) or "no one")})
    chosen = proposal(checked, figures, rows)
    summary = [_plain(figures["sentence"]), _plain(kind["sentence"])]
    summary += [_plain(p["sentence"]) for p in figures.get("residents") or []]
    return {"item_id": checked["item"], "rows": rows, "proposal": chosen, "summary": "\n".join(summary),
            "drafted_by": AUTHOR}


def render_reply(item_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    item_read, body, saved = _loaded(item_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the triage of %s was saved. No reply was written."
                         % item_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was "
                         "written. Read the triages on the item before relying on any of them."
                         % (item_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the triage is saved as a draft on %s. The item is unchanged and nothing is filed."
        % (draft["version"], item_read["id"]),
        "", HEADING, "", "| # | Finding | The item's words | Source | Mark |", "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s |" % (n, _cell(r["finding"]), words, _cell(r["source"]), r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names PST-7301"        prints the post item id
    print(find_item_id(" ".join(sys.argv[1:])))
