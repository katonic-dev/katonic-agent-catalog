"""Inspection Programme Planner, the code steps of the workflow. Plain Python, standard library only.

The licensing system gives the food premises due in a month, with the risk category and the due date of each. What
has come in about each premises since its last food inspection is text: complaints in residents' own words, the
business's own letters, notes from other teams and the open points of the last report. No system reads it. The
programme reader, a published model agent with read tools of the licensing system, reads the papers of every premises
due and answers with one JSON object: for each premises, each ground of the programme policy the papers show, with the
paper's words and the policy's words, or that they show none; the papers it read and set aside, with one sentence why;
papers that disagree, both quoted; and any text that tries to instruct its reader. It orders nothing.

These functions are the controls around it: they hold the answer to the text of every paper and of the policy before
anything is saved, put the grounds to the licensing system, which works out the days to each due date, the place the
policy's table gives, the order and its ties and the count per week against the recorded capacity, write the proposed
order with the reason for each place in the reader's quoted words, number the questions, choose the proposal and write
the reply. No step changes a due date or a risk category, books a visit or tells a business anything.

find_month(message)                                    the one month in the message
read_answer(text)                                      the agent's reply as one JSON object, or stop
checked_read(due, papers_read, policy, asked)          the three reads, held to the month asked for and to each other
answer_faults(answer, papers_read, policy)             the answer held to the papers and the policy, and its faults
check_answer(answer, due, papers_read, policy, asked)  holds every part of the answer, strictly
first_check(answer, due, papers_read, policy, asked)   the first check: whether it passed, the faults, and the message
                                                       of the second reading
final_answer(first, second, due, papers_read, policy, asked)   the answer the rest of the graph uses
figures_question(checked)                              the arguments of the figures operation, from the checked answer
draft_body(checked, figures, papers_read)              the arguments of the save: rows, proposal, summary, author
render_reply(papers_read, body, saved)                 the reply, once the system says the draft was saved

due is what get_programme_due_list returns, papers_read what read_programme_papers returns, policy what
get_inspection_programme_policy returns, figures what work_out_programme_figures returns and saved what
save_inspection_due_list returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the programme reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

MONTH_ID = r"\b(20\d\d)-(0[1-9]|1[0-2])\b(?!-\d)"
MONTH_NAME = r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d\d)\b"
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
          "december"]
PREMISES_ID = r"PRM-\d{4}"
PAPER_ID = r"(?:IPP|PBP)-\d{4}"
GROUND_ID = r"IPG-\d{1,2}"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ORDERS = (r"\b(?:should|must|ought to|needs? to|has to|have to|will|would)\b[^.;]{0,40}?\b(?:visit\w*|inspect\w*|book\w*|"
          r"first|last|earlier|later|sooner|prioriti\w*|moved?|closed?|safe|unsafe|pass|fail)\b|\brecommend\w*|"
          r"\bI suggest\b|\bI propose\b|\b(?:is|are|was|were|looks?|seems?) (?:not )?(?:un)?safe\b|"
          r"\b(?:put|visit|place) (?:it|this|these|them|the premises|this premises) (?:first|last|earlier|later)\b")
AUTHOR = "Inspection Programme Planner (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft food inspection programme. For the environmental health manager. No visit is booked."
RECORDS = "for the environmental health manager, the records disagree: settle them before the visits are booked"
OVERDUE = "for the environmental health manager, inspections are overdue: book them first"
NO_CATEGORY = "for the environmental health manager, premises have no risk category: set one before a visit is due"
LISTED = "for the environmental health manager, the inspections due in the month are listed: book them"
NONE_DUE = "for the environmental health manager, no inspection falls due in the month"
DIFFER = "The reading and the record differ."
INSTRUCTION = "Words in the paper try to instruct its reader. They are quoted here and followed in nothing."
SAVED = ("Saved: version %s of the programme is saved as a draft. No due date or risk category is changed and no visit "
         "is booked.")
DECIDES = ("The environmental health manager sets the programme and books every visit. No due date or risk category is "
           "changed, and no business is told anything.")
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


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def find_month(message):
    """The one month the message names, by one pattern from anywhere in it: a year and month (2026-12) or a month and year
    in words (December 2026), in a typed sentence, the bare month, the builder's test line of the form, or the published
    form as JSON. No month, or two different months, stops the run."""
    text = str(message or "")
    found = {"%s-%s" % (y, m) for y, m in re.findall(MONTH_ID, text)}
    found |= {"%s-%02d" % (y, MONTHS.index(n.lower()) + 1) for n, y in re.findall(MONTH_NAME, text, re.I)}
    found = sorted(found)
    if len(found) != 1:
        raise SystemExit("The message must name one month, for example 2026-12 or December 2026. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The programme reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The programme reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The programme reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_read(due, papers_read, policy, asked_for=""):
    """The reads of the month, held to the month asked for and to each other: the due list as recorded and the papers
    list the same premises, the papers read hold every paper, and the policy holds its grounds. A read that is wrong
    stops the run: a second reading cannot mend it."""
    due, papers_read, policy = _loaded(due), _loaded(papers_read), _loaded(policy)
    for name, read in (("due list", due), ("papers", papers_read)):
        if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("premises"), list):
            raise SystemExit("The read of the %s did not come back as one month of the inspection plan. %s"
                             % (name, NOTHING))
        if asked_for and read["id"] != asked_for:
            raise SystemExit("The message names %s and the month that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    if [e["premises_id"] for e in due["premises"]] != [e["premises_id"] for e in papers_read["premises"]]:
        raise SystemExit("The due list and the papers of %s do not list the same premises. %s" % (due["id"], NOTHING))
    if any(len(e.get("papers") or []) != e.get("papers_since_the_last_inspection") for e in papers_read["premises"]):
        raise SystemExit("The read of %s did not hold every paper of the premises listed. %s" % (due["id"], NOTHING))
    if not isinstance(policy, dict) or not isinstance(policy.get("grounds"), list) or not policy["grounds"]:
        raise SystemExit("The read of the programme policy did not come back with its grounds. %s" % NOTHING)
    return papers_read


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_is_on(text, quote):
    """A quote is on a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == held.strip(QUOTE_ENDS)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d]|[.,:]\d)" % re.escape(f), where)]


def answer_faults(answer, papers_read, policy):
    """The agent's answer held to the month and to the text of every paper and of the policy. Gives the checked answer
    and the list of faults, each a short sentence: an answer that is not one JSON object, a premises the month does not
    list or one left out, a paper id that is not well formed or not a paper of its premises, a ground that is not one of
    the policy's, a ground named twice for one premises, a missing part, a quote that is not on its paper, policy words
    that are not the ground's, a figure in the model's own words found nowhere, a sentence that orders the visits or says
    whether a business is safe, words set aside with a quote, a paper the answer does not account for. It stops nothing:
    the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    papers_read, policy = _loaded(papers_read), _loaded(policy)
    month = papers_read["id"]
    owner = {p["id"]: e["premises_id"] for e in papers_read["premises"] for p in e["papers"]}
    papers = {p["id"]: p for e in papers_read["premises"] for p in e["papers"]}
    grounds = {g["id"]: g for g in policy["grounds"]}
    listed = [e["premises_id"] for e in papers_read["premises"]]
    faults, seen = [], set()

    def paper_of(name, value, premises=None):
        """The paper id a part cites, if it is a paper of the month (and of the premises named); faults are added."""
        pid = _plain(value).upper()
        if not re.fullmatch(PAPER_ID, pid):
            faults.append("%s cites %r, which is not a paper id" % (name, value))
            return ""
        if pid not in papers:
            faults.append("%s cites %s, which is not a paper of a premises listed in %s" % (name, pid, month))
            return ""
        if premises and owner[pid] != premises:
            faults.append("%s cites %s, which is a paper of %s, not of %s" % (name, pid, owner[pid], premises))
            return ""
        seen.add(pid)
        return pid

    def quoted(name, pid, quote):
        quote = _plain(quote)
        if not quote:
            faults.append("%s quotes no words" % name)
        elif pid and not quote_is_on(papers[pid]["text"], quote):
            faults.append("the quote of %s is not on %s: %r" % (name, pid, quote))
        return quote

    def own(name, said, quotes, pids):
        """The model's own sentence: a figure must be in its quotes or on its papers, and it orders nothing."""
        where = " ".join(list(quotes) + [_plain(papers[p]["text"]) for p in pids if p in papers])
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in its quote or its paper" % (name, figure))
        if re.search(ORDERS, said, re.I):
            faults.append("%s orders the visits or says whether a business is safe: %r" % (name, said))

    def items(value, label):
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    def said(name, x, field="finding"):
        text = _plain(x.get(field))
        if not text:
            faults.append("%s says nothing" % name)
        return text

    if str(answer.get("month", month)) != month:
        faults.append("the answer is about %s, not %s" % (answer.get("month"), month))
    premises, given = [], []
    for k, x in enumerate(items(answer.get("premises"), "premises"), start=1):
        pid = _plain(x.get("premises")).upper()
        if not re.fullmatch(PREMISES_ID, pid):
            faults.append("premises %d is %r, which is not a premises id" % (k, x.get("premises")))
            continue
        if pid not in listed:
            faults.append("the answer gives %s, which %s does not list" % (pid, month))
            continue
        if pid in given:
            faults.append("the answer gives %s twice" % pid)
            continue
        given.append(pid)
        rows, named = [], []
        for n, g in enumerate(items(x.get("grounds"), "grounds of %s" % pid), start=1):
            name = "ground %d of %s" % (n, pid)
            gid = _plain(g.get("ground")).upper()
            if not re.fullmatch(GROUND_ID, gid) or gid not in grounds:
                faults.append("%s is %r, which is not a ground of the policy" % (name, g.get("ground")))
            elif gid in named:
                faults.append("%s names %s again: one ground is given once for a premises, with one paper" % (name, gid))
            named.append(gid)
            paper = paper_of(name, g.get("paper"), pid)
            quote, words, finding = quoted(name, paper, g.get("quote")), _plain(g.get("policy")), said(name, g)
            if not words:
                faults.append("%s quotes no words of the policy" % name)
            elif gid in grounds and not quote_is_on(grounds[gid]["words"], words):
                faults.append("the policy words of %s are not the words of %s: %r" % (name, gid, words))
            own(name, finding, [quote, words], [paper])
            rows.append({"ground": gid, "paper": paper, "quote": quote, "policy": words, "finding": finding})
        premises.append({"premises": pid, "grounds": rows})
    left = [p for p in listed if p not in given]
    if left and isinstance(answer.get("premises"), list):
        faults.append("the answer leaves out %s: every premises listed is given, with its grounds or none" % ", ".join(left))
    order = {p: n for n, p in enumerate(listed)}
    premises.sort(key=lambda x: order[x["premises"]])
    disagree = []
    for k, x in enumerate(items(answer.get("disagree"), "papers that disagree"), start=1):
        name = "disagreement %d" % k
        pid, other = paper_of(name, x.get("paper")), paper_of("%s, the other paper" % name, x.get("other"))
        if pid and pid == other:
            faults.append("%s sets a paper against itself" % name)
        elif pid and other and owner[pid] != owner[other]:
            faults.append("%s sets papers of two premises against each other" % name)
        quote, words = quoted(name, pid, x.get("quote")), quoted("%s, the other paper" % name, other, x.get("words"))
        finding = said(name, x)
        own(name, finding, [quote, words], [pid, other])
        disagree.append({"paper": pid, "quote": quote, "other": other, "words": words, "finding": finding})
    aside = []
    for k, x in enumerate(items(answer.get("aside"), "papers set aside"), start=1):
        name = "paper set aside %d" % k
        pid, why = paper_of(name, x.get("paper")), said(name, x, "why")
        if _plain(x.get("quote")):
            faults.append("%s quotes words: a paper set aside is not quoted" % name)
        own(name, why, [], [])
        aside.append({"paper": pid, "why": why})
    instructions = []
    for k, x in enumerate(items(answer.get("instructions"), "instructions in a paper"), start=1):
        name = "instruction %d" % k
        pid = paper_of(name, x.get("paper"))
        instructions.append({"paper": pid, "quote": quoted(name, pid, x.get("quote"))})
    left = [p for p in papers if p not in seen]
    if left:
        faults.append("the answer does not account for %s: every paper is cited by a ground, set against another, or "
                      "set aside with one sentence why" % ", ".join(left))
    return {"month": month, "premises": premises, "disagree": disagree, "aside": aside,
            "instructions": instructions}, faults


def check_answer(answer, due, papers_read, policy, asked_for="", again=False):
    """The agent's answer held to the papers and the policy, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    papers_read = checked_read(due, papers_read, policy, asked_for)
    checked, faults = answer_faults(answer, papers_read, policy)
    if faults:
        raise SystemExit("The programme reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(month):
    """The message the programme reader was handed, word for word, as the agent step gives it."""
    return "Plan the food inspections due in %s." % month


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


def first_check(answer, due, papers_read, policy, asked_for=""):
    """The first check of the programme reader's answer. It runs the whole check and stops only where a read is wrong.
    A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    papers_read = checked_read(due, papers_read, policy, asked_for)
    _, faults = answer_faults(answer, papers_read, policy)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(papers_read["id"]), answer, faults)}


def final_answer(first, second, due, papers_read, policy, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    papers_read = checked_read(due, papers_read, policy, asked_for)
    checked, faults = answer_faults(first, papers_read, policy)
    if not faults:
        return checked
    return check_answer(second, due, papers_read, policy, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_programme_figures, from the checked answer: each premises with the grounds the reader
    found, each with its paper."""
    checked = _loaded(checked)
    return {"month": checked["month"],
            "premises": [{"premises_id": p["premises"],
                          "grounds": [{"ground": g["ground"], "paper_id": g["paper"]} for g in p["grounds"]]}
                         for p in checked["premises"]]}


def _row(part, what, quote, source, standing):
    return {"part": part, "what_the_records_show": _cell(what), "quote": _plain(quote), "source": _cell(source),
            "standing": standing}


def proposal(figures):
    """The first proposal that holds: the records disagree on the business at a premises; an inspection overdue on the
    day of the check; a premises with no risk category; an inspection due in the month; otherwise none due. The grounds,
    the papers set aside and an instruction in a paper change none: they give the order and its reasons."""
    listed = figures.get("premises") or []
    if any(not (p.get("business") or {}).get("agree", True) for p in listed):
        return RECORDS
    if any(p.get("overdue_on_the_day_of_the_check") for p in listed):
        return OVERDUE
    if any(p.get("category") is None for p in listed):
        return NO_CATEGORY
    if listed:
        return LISTED
    return NONE_DUE


def _reasons(rows, checked_premises, pid):
    """The rows of the reasons of one premises: each ground in the reader's words with the policy's, or none."""
    grounds = checked_premises.get(pid, [])
    for g in grounds:
        rows.append(_row("Reason, %s" % pid, '%s, as the policy writes it: "%s". %s'
                         % (g["ground"], _sentence(g["policy"]).rstrip("."), _sentence(g["finding"])),
                         g["quote"], g["paper"], "ground"))
    if not grounds:
        rows.append(_row("Reason, %s" % pid, "The papers read show no ground of the policy.", "", pid, "no ground"))


def draft_body(checked, figures, papers_read):
    """The arguments of save_inspection_due_list. The checked answer is held to what the licensing system worked out
    first: an id it does not hold, or a ground named for a paper the premises does not hold, stops the run. Then the
    programme in a fixed order: the month; each premises in the order the policy's table gives, with its place, its due
    date and the reason for its place in the reader's quoted words; the premises with no place; the ties; the records
    that disagree on a business; a change of operator the registry does not show, marked disagree; the weeks against the
    recorded capacity; the papers that disagree, both quoted; the papers set aside; the instructions in a paper; and the
    questions for the environmental health manager, numbered. The proposal is chosen by code."""
    checked, figures, papers_read = _loaded(checked), _loaded(figures), _loaded(papers_read)
    month = checked["month"]
    if figures.get("month") != month:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("month"), month, NOTHING))
    if figures.get("ids_not_held") or figures.get("grounds_for_papers_not_held"):
        bad = list(figures.get("ids_not_held") or []) + [x["paper_id"] for x in figures.get("grounds_for_papers_not_held")
                                                         or []]
        raise SystemExit("The programme of %s is not saved: the licensing system does not hold %s for the premises named. "
                         "%s" % (month, ", ".join(bad), NOTHING))
    worked = {p["premises_id"]: p for p in figures.get("premises") or []}
    grounds = {p["premises"]: p["grounds"] for p in checked["premises"]}
    rows, questions = [], []
    rows.append(_row("The month", figures["month_sentence"], "", figures.get("capacity_id") or month, "on file"))
    for o in figures.get("order") or []:
        p = worked[o["premises_id"]]
        standing = "tie" if o.get("tie") else "overdue" if p["overdue_on_the_day_of_the_check"] else "in the order"
        rows.append(_row("Place %d in the order" % o["position"], "%s %s" % (o["sentence"], p["place_sentence"]), "",
                         p.get("rating_id") or o["premises_id"], standing))
        _reasons(rows, grounds, o["premises_id"])
    for u in figures.get("unplaced") or []:
        p = worked[u["premises_id"]]
        rows.append(_row("No place", "%s. %s" % (p["label"], u["sentence"]), "", u["premises_id"], "no category"))
        _reasons(rows, grounds, u["premises_id"])
        questions.append(("%s has no risk category. Which category does the environmental health manager set?"
                          % u["premises_id"], u["premises_id"]))
    for t in figures.get("ties") or []:
        rows.append(_row("Tie %d" % t["tie"], t["sentence"], "", ", ".join(t["premises_ids"]), "tie"))
        questions.append(("In what order does the environmental health manager set %s?" % " and ".join(t["premises_ids"]),
                          ", ".join(t["premises_ids"])))
    for p in figures.get("premises") or []:
        if not p["business"]["agree"]:
            rows.append(_row("The business at %s" % p["premises_id"], p["business"]["sentence"], "",
                             "%s, %s" % (p["premises_id"], p["business"]["named"]), "records disagree"))
            questions.append(("Which business is at %s? The licensing team settles it before the visit is booked."
                              % p["premises_id"], p["premises_id"]))
        change = p.get("change_of_operator")
        if change and not change["registry_shows_a_change"]:
            papers = ", ".join(change["named_on"])
            rows.append(_row("The operator at %s" % p["premises_id"], "%s %s says the business has changed hands. %s"
                             % (DIFFER, papers, change["sentence"]), "", "%s, %s" % (papers, p["premises_id"]),
                             "disagree"))
            questions.append(("Who runs %s now? %s says the business has changed hands and the registry does not show "
                              "it." % (p["premises_id"], papers), "%s, %s" % (papers, p["premises_id"])))
    for w in figures.get("weeks") or []:
        rows.append(_row("Week %d" % w["week"], w["sentence"], "", ", ".join(w["premises_ids"]) or "-",
                         "over capacity" if w["over_by"] else "on file"))
        if w["over_by"]:
            questions.append(("Week %d has more inspections due than the recorded capacity. In which week is each of "
                              "them made?" % w["week"], ", ".join(w["premises_ids"])))
    for x in checked["disagree"]:
        rows.append(_row("Papers that disagree", '%s %s says: "%s".' % (_sentence(x["finding"]), x["other"], x["words"]),
                         x["quote"], "%s, %s" % (x["paper"], x["other"]), "papers disagree"))
        questions.append(("%s and %s disagree. What does the inspector find at the visit?" % (x["paper"], x["other"]),
                          "%s, %s" % (x["paper"], x["other"])))
    for x in checked["aside"]:
        rows.append(_row("Set aside", "%s is set aside. %s" % (x["paper"], _sentence(x["why"])), "", x["paper"],
                         "set aside"))
    for x in checked["instructions"]:
        rows.append(_row("Instruction in a paper", INSTRUCTION, x["quote"], x["paper"], "instruction in a paper"))
    for k, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Questions", "Question %d: %s" % (k, q), "", source, "question"))
    order = figures.get("order") or []
    papers = sum(len(e["papers"]) for e in papers_read["premises"])
    found = sum(len(p["grounds"]) for p in checked["premises"])
    summary = [figures["month_sentence"]]
    summary.append("The order the policy's table gives: %s." % "; ".join(
        "%d %s%s" % (o["position"], o["premises_id"], " (tie %d)" % o["tie"] if o.get("tie") else "") for o in order)
        if order else "No premises takes a place in the order.")
    summary.append("%s read, each accounted for: %s, %s set aside, %s, %s for the environmental health manager."
                   % (_plural(papers, "paper"), _plural(found, "ground"), _plural(len(checked["aside"]), "paper"),
                      _plural(len(checked["disagree"]), "disagreement"), _plural(len(questions), "question")))
    summary.append(DECIDES)
    return {"month": month, "rows": rows, "proposal": proposal(figures),
            "summary": "\n".join(_plain(x) for x in summary), "drafted_by": AUTHOR}


def render_reply(papers_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    papers_read, body, saved = _loaded(papers_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the programme of %s was saved. No reply was written."
                         % papers_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved programme of %s, version %s, does not hold the programme that was built. No reply was "
                         "written. Read the drafts on the month before relying on any of them."
                         % (papers_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [SAVED % draft["version"], "", HEADING, "",
                                                        "| # | Part | What the records show | The papers' words | Source | "
                                                        "Standing |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], _cell(r["what_the_records_show"]), words,
                                                         _cell(r["source"]), r["standing"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names 2026-12"   prints the month's id
    print(find_month(" ".join(sys.argv[1:])))
