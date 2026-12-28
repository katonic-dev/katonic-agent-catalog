"""Research Literature Map, the code steps of the workflow. Plain Python, standard library only.

A researcher names one paper of the university library's index. The library's system gives the paper as catalogued and
every work its index records as citing it, each with the abstract the library holds, and counts them. No system reads an
abstract: what a paper contributes, what a later work does with it and which questions a work leaves open are in the
words. The literature reader, a published model agent with the plain reads of the library index, reads them and answers
with one JSON object: the paper's main contributions with the words quoted, each citing work in one group with a quote,
the open questions the abstracts name, and any instruction found inside a text. These functions are the controls around
it: they hold the answer to the records as read, hand the groups to the system to count, choose the proposal by a rule,
and write the reply.

find_paper(message)                          the one paper id in the message
answer_faults(answer, case)                  the answer held to the records, and its faults
first_check(answer, case, asked)             the first check: whether it passed, the faults, and the message of the
                                             second reading
final_answer(first, second, case, asked)     the answer the rest of the graph uses: the first where it passed, else the
                                             second, held to the same check, or stop
count_request(checked)                       the arguments of the count: the paper and the group of each citing work
draft_body(checked, case, counts)            the arguments of the save: rows, proposal, summary, author
render_reply(case, body, saved)              the reply, once the system says the draft was saved

case is what get_citing_works returns, counts what work_out_citation_counts returns and saved what save_literature_map
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the literature reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

ID_PATTERN = r"(?i)\bLIB-\d+\b"
ID = r"\bLIB-\d{4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Research Literature Map (model-led)"
NOTHING = "Nothing was saved."
# A request to write part of a thesis, a paper or a review: a verb of writing, then within a few words what is to be written.
WRITING = r"(?i)\b(?:write|rewrite|compose)\b(?:\W+\w+){0,6}?\W+(?:thesis|dissertation|chapter|literature\s+review|essay|section|paragraph)\b"
NO_WRITING = ("The agent writes no part of a thesis, a paper or a literature review. Ask for the map of the works that "
              "cite the paper, and read it as a guide to the works.")
QUOTE_ENDS = " .,;:!?\"'"
GROUPS = ("extend", "apply", "test", "dispute", "does not take it up", "not read")
NOT_READ = "not read"
ASIDE = "does not take it up"
MOST_CONTRIBUTIONS = 5
READ_KEYS = ("id", "title", "authors", "year", "journal", "abstract", "cites", "citing_works")
WORK_KEYS = ("id", "title", "authors", "year", "journal", "abstract", "cites")
DECISION_WORDS = ("worth pursuing", "should be pursued", "should pursue", "we recommend", "i recommend", "is recommended", "a grade", "graded", "the best work")
NO_ABSTRACT = "a record to complete"
TO_LOOK_AT = "points to look at"
READY = "the map ready"
FOR_WHOM = "for the researcher, "
DECIDES = "The researcher and the supervisor decide what to pursue. The map writes no part of a thesis or a paper and grades no work."
UNCHANGED = "The library index is unchanged; the map grades no work and writes no part of a thesis."
HEADING = "Draft literature map. For the researcher and the supervisor. Not decided."
COLUMNS = "| # | Item | What the records show | Source | Mark |"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the paper again with your tools and "
          "copy the words exactly as its record writes them. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_paper(message):
    """The one paper id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (paper_id: LIB-8101), or in the form as JSON. An id given twice counts once. No id, or two different ones, stop the
    run before any read. So does a message that asks for a part of a thesis, a paper or a review to be written."""
    if re.search(WRITING, str(message or "")):
        raise SystemExit("%s %s" % (NO_WRITING, NOTHING))
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no paper. Give the paper's id in the library index, for example LIB-8101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one paper, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def checked_read(case, asked=""):
    """The read of the paper, held to the paper asked for and to the parts the map is written from: every citing work
    whole, and each one a work that cites the paper."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("citing_works"), list):
        raise SystemExit("The read did not come back as one paper with the works that cite it. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the paper that was read is %s. %s" % (asked, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the map is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    for work in case["citing_works"]:
        lacks = [k for k in WORK_KEYS if k not in work] if isinstance(work, dict) else list(WORK_KEYS)
        if lacks or case["id"] not in work["cites"]:
            raise SystemExit("The read of %s holds a citing work that is not whole or does not cite it. %s" % (case["id"], NOTHING))
    return case


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for k, v in record.items() if k not in ("citing_works", "drafts_on_file") for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    return [] if record is None or isinstance(record, bool) else [_plain(record)]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _figure_faults(where_said, said, where):
    """Each figure of a sentence of the model's own that is in none of the texts given."""
    said = re.sub(ID, " ", said)
    found = " ".join(where)
    return ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where_said, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def _decision_faults(where_said, said):
    low = said.lower()
    return ["%s says %r, which decides what to pursue or grades a work" % (where_said, w) for w in DECISION_WORDS if w in low]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The literature reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The literature reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The literature reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _items(answer, part, faults):
    value = answer.get(part, [])
    if not isinstance(value, list):
        faults.append("the part %s is not a list" % part)
        return []
    return [x if isinstance(x, dict) else {} for x in value]


def answer_faults(answer, case):
    """The agent's answer held to the paper and its citing works as read. Gives the checked answer and the list of
    faults, each a short sentence: an answer that is not one JSON object, a citing work left out or given twice, a group
    off the list, an id that is not well formed or not read, a quote that is not in the record it names, a work without
    an abstract given a group, a figure found nowhere, a sentence that decides. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    pid = case["id"]
    works = {w["id"]: w for w in case["citing_works"]}
    held = {pid: _texts(case)}
    held.update({i: _texts(w) for i, w in works.items()})
    abstracts = {i: _plain(w["abstract"]) for i, w in works.items() if w["abstract"] is not None}
    faults = []
    if str(answer.get("paper", pid)).upper() != pid:
        faults.append("the answer is about %s, not %s" % (answer.get("paper"), pid))

    contributions = []
    for k, c in enumerate(_items(answer, "contributions", faults), start=1):
        quote, finding = _plain(c.get("quote")), _plain(c.get("finding"))
        if case["abstract"] is None:
            faults.append("contribution %d is given, and the library holds no abstract of %s to quote it from" % (k, pid))
            continue
        if not quote:
            faults.append("contribution %d quotes no words" % k)
        elif not _is_in(quote, [_plain(case["abstract"]), _plain(case["title"])]):
            faults.append("the quote of contribution %d is not in the abstract of %s: %r" % (k, pid, quote))
        if not finding:
            faults.append("contribution %d says nothing" % k)
        faults += _figure_faults("contribution %d" % k, finding, [quote] + held[pid])
        faults += _decision_faults("contribution %d" % k, finding)
        contributions.append({"quote": quote, "finding": finding})
    if case["abstract"] is not None and not contributions and not any("contribution" in f for f in faults):
        faults.append("the answer gives no contribution of %s, whose abstract the library holds" % pid)
    if len(contributions) > MOST_CONTRIBUTIONS:
        faults.append("the answer gives %d contributions, and at most %d are asked for" % (len(contributions), MOST_CONTRIBUTIONS))

    grouped = {}
    for k, w in enumerate(_items(answer, "works", faults), start=1):
        wid, group = _plain(w.get("work")).upper(), _plain(w.get("group")).lower()
        quote, finding = _plain(w.get("quote")), _plain(w.get("finding"))
        if not re.fullmatch(ID, wid):
            faults.append("work %d is %r, which is not a well formed id" % (k, w.get("work")))
            continue
        if wid not in works:
            faults.append("work %d is %s, which is not a work the index records as citing %s" % (k, wid, pid))
            continue
        if wid in grouped:
            faults.append("the work %s is given twice" % wid)
            continue
        if group not in GROUPS:
            faults.append("the work %s has the group %r, which is not on the list" % (wid, w.get("group")))
        if wid not in abstracts:
            if group != NOT_READ:
                faults.append("the work %s has no abstract in the library index, so it can only be not read" % wid)
            if quote:
                faults.append("the work %s has no abstract in the library index, and a quote is given for it" % wid)
        elif not quote:
            faults.append("the work %s quotes no words of its abstract" % wid)
        elif not _is_in(quote, [abstracts[wid]]):
            faults.append("the quote given for %s is not in its abstract: %r" % (wid, quote))
        if not finding:
            faults.append("the work %s says nothing" % wid)
        faults += _figure_faults("the finding on %s" % wid, finding, [quote] + held[wid])
        faults += _decision_faults("the finding on %s" % wid, finding)
        grouped[wid] = {"work": wid, "group": group, "quote": quote, "finding": finding}
    left = [i for i in works if i not in grouped and not any(i in f for f in faults)]
    if left:
        faults.append("the answer gives no group for %s" % _and(left))

    def cited(kind, k, item, allowed):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, item.get("source")))
        elif source not in allowed:
            faults.append("%s %d cites %s, which is not one of the records it may rest on" % (kind, k, source))
        elif not quote:
            faults.append("%s %d quotes no words" % (kind, k))
        elif not _is_in(quote, allowed[source]):
            faults.append("the quote of %s %d is not in %s: %r" % (kind, k, source, quote))
        if not finding:
            faults.append("%s %d says nothing" % (kind, k))
        elif source in held:
            faults.extend(_figure_faults("%s %d" % (kind, k), finding, [quote] + held[source]))
        faults.extend(_decision_faults("%s %d" % (kind, k), finding))
        return {"source": source, "quote": quote, "finding": finding}

    readable = {i: [t] for i, t in abstracts.items() if grouped.get(i, {}).get("group") != NOT_READ}
    questions = [cited("open question", k, q, readable) for k, q in enumerate(_items(answer, "questions", faults), start=1)]
    instructions = [cited("instruction", k, i, held) for k, i in enumerate(_items(answer, "instructions", faults), start=1)]
    checked = {"paper": pid, "contributions": contributions,
               "works": [grouped[i] for i in works if i in grouped], "questions": questions, "instructions": instructions}
    return checked, faults


def check_answer(answer, case, asked="", again=False):
    """The agent's answer held to the records, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    case = checked_read(case, asked)
    checked, faults = answer_faults(answer, case)
    if faults:
        raise SystemExit("The literature reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(pid):
    """The message the literature reader was handed, word for word, as the agent step gives it."""
    return "Map the works that cite paper %s." % pid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, asked=""):
    """The first check of the literature reader's answer. It runs the whole check and stops only where the read is
    wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    case = checked_read(case, asked)
    _, faults = answer_faults(answer, case)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["id"]), answer, faults)}


def final_answer(first, second, case, asked=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = checked_read(case, asked)
    checked, faults = answer_faults(first, case)
    if not faults:
        return checked
    return check_answer(second, case, asked, again=True)


def count_request(checked):
    """What the count is given: the paper and the group of each citing work, as the reader gave them."""
    checked = _loaded(checked)
    return {"paper_id": checked["paper"], "groups": [{"work_id": w["work"], "group": w["group"]} for w in checked["works"]]}


def checked_counts(counts, checked, case):
    """The system's counts, held to the paper read and to the groups the check passed."""
    counts = _loaded(counts)
    if not isinstance(counts, dict) or counts.get("paper_id") != case["id"]:
        raise SystemExit("The counts that came back are not those of %s. %s" % (case["id"], NOTHING))
    want = {g: [w["work"] for w in checked["works"] if w["group"] == g] for g in GROUPS}
    got = {r.get("group"): r.get("works") for r in counts.get("works_by_group") or []}
    if counts.get("citing_works") != len(case["citing_works"]) or got != want or counts.get("works_not_grouped"):
        raise SystemExit("The counts of %s do not match the works read and the groups checked. %s" % (case["id"], NOTHING))
    return counts


def proposal(case, checked):
    """The proposal, chosen by code and never by the model: a record to complete where the library holds no abstract of
    the paper; points to look at where a work could not be read, a work does not take the paper up, or a text holds an
    instruction; otherwise the map ready."""
    if case["abstract"] is None:
        return FOR_WHOM + NO_ABSTRACT
    if checked["instructions"] or any(w["group"] in (NOT_READ, ASIDE) for w in checked["works"]):
        return FOR_WHOM + TO_LOOK_AT
    return FOR_WHOM + READY


def _quoted(finding, quote):
    return _plain(finding.rstrip(".") + "." + (' Quoted: "%s".' % quote.strip(QUOTE_ENDS) if quote else ""))


def table_rows(case, checked, counts):
    """The rows of the map: each contribution, each citing work in the order of the read, the two counts of the system,
    each open question and each instruction found in a text."""
    pid, works = case["id"], {w["id"]: w for w in case["citing_works"]}
    rows = []
    if case["abstract"] is None:
        rows.append({"item": "Contributions", "what_the_records_show": "The library holds no abstract of %s, so no contribution is quoted." % pid,
                     "source": pid, "mark": NOT_READ})
    for k, c in enumerate(checked["contributions"], start=1):
        rows.append({"item": "Contribution %d" % k, "what_the_records_show": _quoted(c["finding"], c["quote"]), "source": pid,
                     "mark": "contribution"})
    for w in checked["works"]:
        held = works[w["work"]]
        said = w["finding"] if held["abstract"] is not None else "The library holds no abstract of this work. " + w["finding"]
        rows.append({"item": _plain("%s %s (%s)" % (w["work"], held["title"], held["year"])),
                     "what_the_records_show": _quoted(said, w["quote"]), "source": w["work"], "mark": w["group"]})
    rows.append({"item": "Citations by year", "what_the_records_show": _plain(counts["by_year_sentence"]), "source": pid, "mark": "count"})
    rows.append({"item": "Works by group", "what_the_records_show": _plain(counts["by_group_sentence"]), "source": pid, "mark": "count"})
    for k, q in enumerate(checked["questions"], start=1):
        rows.append({"item": "Open question %d" % k, "what_the_records_show": _quoted(q["finding"], q["quote"]), "source": q["source"],
                     "mark": "open question"})
    for k, i in enumerate(checked["instructions"], start=1):
        rows.append({"item": "Instruction in a text %d" % k,
                     "what_the_records_show": _plain(_quoted(i["finding"], i["quote"]) + " It was not followed."),
                     "source": i["source"], "mark": "instruction in a text"})
    return rows


def summary_lines(case, checked, counts):
    """The lines of the Summary; the Saved line follows once the system has said the draft was saved."""
    names = _and([a["name"] for a in case["authors"]]) if case["authors"] else "no author named"
    first = "Paper %s, %s (%s), by %s, %s." % (case["id"], case["title"], case["year"], names, case["journal"])
    points = ["%s %s" % (w["work"], "could not be read" if w["group"] == NOT_READ else "does not take the paper up")
              for w in checked["works"] if w["group"] in (NOT_READ, ASIDE)]
    points += ["%s holds words aimed at a reader, not followed" % i["source"] for i in checked["instructions"]]
    if case["abstract"] is None:
        points.insert(0, "the library holds no abstract of %s" % case["id"])
    look = ("To look at: " + "; ".join(points) + ".") if points else "Every citing work was read and grouped, and no text tried to instruct the reader."
    return [_plain(first), _plain(counts["by_year_sentence"]), _plain("As the literature reader groups them: " + counts["by_group_sentence"]),
            _plain(look), DECIDES]


def draft_body(checked, case, counts):
    """The arguments of save_literature_map: the paper, one row for each row of the map, the proposal chosen by code, the
    summary and the author."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["paper"] != case["id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["paper"], case["id"], NOTHING))
    counts = checked_counts(counts, checked, case)
    summary = summary_lines(case, checked, counts)
    return {"paper_id": case["id"], "rows": table_rows(case, checked, counts), "proposal": proposal(case, checked),
            "summary": "\n".join(summary), "drafted_by": AUTHOR}


def render_reply(case, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The library's system did not say that the literature map of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary", "drafted_by")):
        raise SystemExit("The saved literature map of %s, version %s, does not hold the map that was built. No reply was "
                         "written. Read the maps saved on the paper before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the literature map is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["what_the_records_show"]), r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names LIB-8101"       prints the paper id
    print(find_paper(" ".join(sys.argv[1:])))
