"""Regulatory Monitoring Daily Sweep, the code steps of the workflow. Plain Python, standard library only.

The workflow reads three regulator feeds with the platform's HTTP step: the FCA news feed, the ECB press feed and the
feed of the Meridia Financial Conduct Authority (simulated), the regulator the bank's policies answer to. A Code step
turns each feed into one line per publication, and the platform's compare_last step keeps the copy of the last run under
its own key and says which lines are new. That part is code and gives the same digest sections as before.

Two model agents then do the reading. The publication reader reads each new publication of the Meridia regulator in
full, searches and reads the bank's policy library with its own look-ups, and gives each publication one verdict (gap,
partly covered, covered or no action) with the words of the publication and the words of the policy it rests on, each
with the id of its record, and questions for compliance where the texts do not settle it. The verdict checker reads the
records itself and marks each verdict supported or not supported. Code holds both answers to the fixed reads of the
graph: the regulator's publications as published and every clause of the policy library. Every id is one those reads
hold, every quote is in its source letter for letter, every date and figure of a reason stands in its sources, every
new publication has exactly one verdict, and no verdict is marked not supported. Any fault stops the run before the
save. Code then writes the digest, saves it as a draft for the compliance officer and writes what the officer reads.

tidy_feed(fetched)                       one line per publication, "<date> | <title> | <link>", or UNREADABLE
section(name, lines, compared)           the lines of one regulator's section of the digest
what_is_new(lines, compared, publications)   the new publications of the Meridia regulator, and the reader's task
case_of(publications, policies, new)     the fixed reads as one case, held together, or stops
parse_answer(answer, who)                a model agent's answer as a dict
answer_faults(case, answer)              the reader's answer held to the case, and its faults
verdicts_for_checker(case, answer)       the verdicts as the checker is handed them
mark_faults(case, rows, marks)           the checker's answer held to the case, its faults and its refusals
check_all(case, answer, marks)           holds both answers to the case, or stops
first_answer_check(case, answer)         the first check of the reader's answer, and the message of its second reading
final_answer(case, first, second)        the reader's answer the rest uses: the first where it passed, else the second
first_marks_check(case, answer, marks)   the first check of the checker's answer, and the message of its second reading
final_marks(case, answer, first, second) the checker's answer the rest uses
save_body(case, checked, ...)            the arguments of save_regulatory_digest, with the digest text
render_digest(body, saved)               what the compliance officer reads, once the system says the draft was saved

fetched is what the HTTP step gives (its status and its body, or the body alone), lines is what a tidy step printed,
compared is what the compare_last step gives, publications is what list_regulator_publications returns, policies what
search_policy_library returns with no words (every clause), new what what_is_new printed, answer and marks what the
two agent steps give (their .text) and saved what save_regulatory_digest returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used. A verdict the checker marks not
supported is not a fault to mend: it stops the run.
"""
import json
import re
import sys

UNREADABLE = "UNREADABLE"
FCA = "Financial Conduct Authority (FCA)"
ECB = "European Central Bank (ECB)"
MFCA = "Meridia Financial Conduct Authority (simulated)"
HEADING = "Regulatory monitoring digest. For the compliance officer. Nothing was filed and no policy was changed."
FIRST_COPY = "First copy saved; nothing is reported as new."
TEST_RUN = "Test run: nothing was saved and nothing is reported as new."
NOTHING_NEW = "Nothing new since the last run."
COULD_NOT_READ = "The feed could not be read. Its publications are not listed, and this does not mean it published nothing."
SPOILED = "The saved copy of this feed now holds no publication, so the next run that reads it lists every publication in the feed as new."
ALL_NEW = "Every publication in the feed is listed as new. That is what a run gives after a run that could not read this feed: check the earlier digest."
READ_HEADING = "Read against the bank's policy library"
TITLE_ONLY = ("The FCA and ECB sections list publications by title, date and link. Only the publications of the Meridia Financial "
              "Conduct Authority (simulated) are read in full against the bank's policy library.")
CLOSING = "What a new publication means for the bank, and what to do about it, is for the compliance officer."
AUTHOR = "Regulatory Monitoring"
NOTHING = "No digest was saved."
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ENTITIES = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'", "nbsp": " "}
PUBLICATION_ID = r"^MFCA-\d{4}-\d{3}$"
POLICY_ID = r"^MTB-(?:POL|STD|PRD)-\d{3}$"
CLAUSE = r"^\d+\.\d+$"
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-\d+)?\b"
VERDICTS = ("gap", "partly covered", "covered", "no action")
NEEDS_POLICY = ("partly covered", "covered")
MARKS = ("supported", "not supported")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record gives them. Give the object and nothing else.")
READ_TASK = "Read these new publications of the regulator against the bank's policy library, and give a verdict on each: %s."
NONE_TASK = ("No new publication of the regulator came in since the last run. Answer with an empty list of publications, and "
             "make no look-ups.")
CHECK_TASK = "Check each verdict on the new publications of the regulator against the records. The verdicts: %s"
MONTH_NUMBER = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                                ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                                ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                                ("dec", "december")], start=1) for m in names}
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTH_NUMBER, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    if isinstance(value, str) and value.strip()[:1] in ("{", "["):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def _yes(value):
    """A flag of the comparison, given as true or false, or as the words."""
    return value is True or str(value).strip().lower() in ("true", "yes", "1")


def _unescape(text):
    """The XML and HTML character references of a feed's text, as plain characters."""
    def one(found):
        name = found.group(1)
        if name.startswith("#x") or name.startswith("#X"):
            return chr(int(name[2:], 16))
        if name.startswith("#"):
            return chr(int(name[1:]))
        return ENTITIES.get(name, found.group(0))
    return re.sub(r"&(#[0-9]+|#[xX][0-9a-fA-F]+|[a-zA-Z]+);", one, text)


def _tag(item, name):
    """The text of one element of an item, on one line: CDATA opened, references made plain."""
    found = re.search(r"<" + name + r"\b[^>]*>(.*?)</" + name + ">", item, re.S)
    if not found:
        return ""
    text = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", found.group(1), flags=re.S)
    return " ".join(_unescape(text).split())


def tidy_feed(fetched):
    """One line per publication of the feed, in the feed's order: its date, title and link, separated by " | ".
    UNREADABLE when the HTTP step's status is not 200 or the body holds no item. The HTTP step's output is read as its
    status and body (status or status_code, body or text or content), as JSON text of those, or as the body alone."""
    fetched = _loaded(fetched)
    status, body = None, fetched
    if isinstance(fetched, dict):
        status = fetched.get("status", fetched.get("status_code"))
        body = next((fetched[k] for k in ("body", "text", "content") if k in fetched), "")
    if status is not None and str(status).strip() != "200":
        return UNREADABLE
    if not isinstance(body, str):
        return UNREADABLE
    items = re.findall(r"<item\b[^>]*>(.*?)</item>", body, re.S)
    lines = [" | ".join([_tag(it, "pubDate"), _tag(it, "title"), _tag(it, "link")]) for it in items]
    return "\n".join(lines) if lines else UNREADABLE


def _added(compared, name):
    """The added lines the comparison gives, as a list, whether it gives a list or one text of lines."""
    added = compared.get("added")
    if added is None:
        raise SystemExit("The comparison of the %s feed gives no added lines. Check that the step before is a compare_last "
                 "step and that its output is pasted whole. Nothing was reported." % name)
    if isinstance(added, str):
        added = added.splitlines()
    return [str(line).strip() for line in added if str(line).strip()]


def _day(text):
    """An RSS date, Tue, 24 Nov 2026 09:30:00 GMT, as 24 Nov 2026. Any other date is given as the feed writes it."""
    found = re.search(r"\b(\d{1,2}) (%s) (\d{4})\b" % "|".join(SHORT_MONTHS), text)
    return "%d %s %s" % (int(found.group(1)), found.group(2), found.group(3)) if found else text


def _publication(line):
    """One added line as the row of the digest: the title, the date written out and the link."""
    parts = line.split(" | ")
    if len(parts) < 3:
        return "- %s" % line
    when, title, link = parts[0], " | ".join(parts[1:-1]), parts[-1]
    return "- %s, published %s: %s" % (title or "(no title)", _day(when) if when else "on no date given", link or "no link given")


def _state(name, lines, compared):
    """What one feed's comparison says: the feed could not be read, a first run, nothing new, or the added lines, each a
    whole line this run's feed holds. A comparison that is not a compare_last step's output, or that reports a line the
    feed did not give, stops the run."""
    compared = _loaded(compared)
    if not isinstance(compared, dict) or "first_run" not in compared:
        raise SystemExit("The comparison of the %s feed is not the output of a compare_last step (it gives no first_run). "
                 "Nothing was reported." % name)
    held = [line.strip() for line in str(lines).splitlines() if line.strip()]
    if held in ([], [UNREADABLE]):
        return {"kind": "unreadable", "saved": _yes(compared.get("saved", True)), "rows": []}
    if _yes(compared["first_run"]):
        return {"kind": "first" if _yes(compared.get("saved", True)) else "test", "rows": []}
    added = _added(compared, name)
    rows = []
    for line in added:
        whole = [h for h in held if h == line] or [h for h in held if h.startswith(line)]
        if not whole:
            raise SystemExit("The comparison of the %s feed reports a line the feed did not give in this run: %s. Check that "
                     "the compare_last step is given this feed's tidy step. Nothing was reported." % (name, line[:120]))
        rows.append(whole[0])
    count = compared.get("added_count")
    count = int(count) if str(count).strip().isdigit() else len(rows)
    return {"kind": "added" if rows else "nothing", "rows": rows, "count": count, "held": len(held),
            "truncated": _yes(compared.get("truncated")) or count > len(rows)}


def section(name, lines, compared):
    """The lines of one regulator's section. Every publication listed is a line this run's feed holds and the
    comparison reports as added; every other line is a fixed sentence."""
    state = _state(name, lines, compared)
    out = [name]
    if state["kind"] == "unreadable":
        out.append(COULD_NOT_READ)
        if state["saved"]:
            out.append(SPOILED)
        return out
    if state["kind"] in ("first", "test"):
        out.append(FIRST_COPY if state["kind"] == "first" else TEST_RUN)
        return out
    if state["kind"] == "nothing":
        out.append(NOTHING_NEW)
        return out
    out.append("New since the last run: %d." % state["count"])
    out += [_publication(line) for line in state["rows"]]
    if state["truncated"]:
        out.append("The comparison lists %d of the added lines. More publications were added than are listed here."
                   % len(state["rows"]))
    if state["count"] >= state["held"]:
        out.append(ALL_NEW)
    return out


# ---------------------------------------------------------------- the new publications of the Meridia regulator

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


def _rows(read, what):
    read = _loaded(read)
    if not isinstance(read, dict) or not isinstance(read.get("items"), list):
        raise SystemExit("The read of %s did not come back as a list. %s" % (what, NOTHING))
    return read["items"]


def reader_task(ids):
    """The message the publication reader is handed, word for word, as its agent step gives it."""
    return READ_TASK % ", ".join(ids) if ids else NONE_TASK


def what_is_new(lines, compared, publications):
    """The publications of the Meridia regulator that the comparison reports as new, by the id at the end of each
    link, held to the read of the regulator's publications, and the task of the publication reader. A feed that could not
    be read, a first run and a run with nothing new give no publication to read."""
    state = _state(MFCA, lines, compared)
    held = {p.get("publication_id") for p in _rows(publications, "the regulator's publications")}
    ids = []
    for line in state["rows"]:
        link = line.split(" | ")[-1].strip().rstrip("/")
        pid = link.rsplit("/", 1)[-1]
        if pid not in held:
            raise SystemExit("The regulator's feed lists %s, which the read of its publications does not hold. %s" % (pid, NOTHING))
        if pid not in ids:
            ids.append(pid)
    return {"publications": ids, "task": reader_task(ids)}


def case_of(publications, policies, new):
    """The fixed reads of the graph as one case: every publication of the regulator as published, every clause of the
    policy library, and the ids of the publications that are new in this run. Reads that do not belong together stop
    the run."""
    pubs = {p.get("publication_id"): p for p in _rows(publications, "the regulator's publications")}
    clauses = {}
    for c in _rows(policies, "the policy library"):
        clauses[(c.get("policy_id"), c.get("clause"))] = c
    if not clauses:
        raise SystemExit("The read of the policy library holds no clause. %s" % NOTHING)
    new = _loaded(new)
    ids = new.get("publications") if isinstance(new, dict) else None
    if not isinstance(ids, list):
        raise SystemExit("The list of new publications did not come back as a list. %s" % NOTHING)
    for pid in ids:
        if pid not in pubs or not isinstance(pubs[pid].get("paragraphs"), list):
            raise SystemExit("%s is new, and the read of the regulator's publications does not hold its text. %s" % (pid, NOTHING))
    return {"publications": pubs, "clauses": clauses, "policies": {k[0] for k in clauses}, "new": list(ids)}


def parse_answer(answer, who="the publication reader"):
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

def _publication_words(case, pid):
    """The words of one publication a quote may come from: its title and each paragraph."""
    p = case["publications"][pid]
    return [_norm(p.get("title"))] + [_norm(x.get("text")) for x in p["paragraphs"]]


def _publication_figures(case, pid):
    """Everything of one publication a figure may stand in: its words, its kind, its date and its paragraph numbers."""
    p = case["publications"][pid]
    return _publication_words(case, pid) + [_norm(p.get("kind")), _norm(p.get("published"))] + \
        [str(x.get("number")) for x in p["paragraphs"]]


def _clause_figures(case, key):
    c = case["clauses"][key]
    return [_norm(c.get("text")), _norm(c.get("clause")), _norm(c.get("heading")), _norm(c.get("title"))]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _quoted(quote, texts):
    bare = _bare(quote)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _norm(text))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTH_NUMBER[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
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


def _numbered(items):
    return [i if isinstance(i, dict) else {} for i in (items if isinstance(items, list) else [])]


def _texts(values):
    return [_plain(v) for v in (values if isinstance(values, list) else [values]) if _plain(v)]


# ---------------------------------------------------------------- the checks

def _stop_on_outcome(answer):
    """The reader's own answer that it read nothing is its answer, not a fault a second reading mends."""
    if _plain(answer.get("outcome")).lower() != "read":
        raise SystemExit("The publication reader read nothing: %s %s" % (_sentence(answer.get("note") or "it gave no reason"), NOTHING))


def _check_says(label, pid, row, case, faults):
    """The words of the publication a verdict rests on: each from a publication the reads hold, and in it."""
    kept, figures = [], list(_publication_figures(case, pid))
    for item in _numbered(row.get("says")):
        source = _plain(item.get("source")).upper()
        if not re.match(PUBLICATION_ID, source):
            faults.append("%s quotes from %s, which is not a publication id" % (label, source or "no record"))
        elif source not in case["publications"]:
            faults.append("%s quotes from %s, which the regulator has not published" % (label, source))
        elif not _quoted(item.get("quote"), _publication_words(case, source)):
            faults.append('the words "%s" of %s are not in %s' % (_bare(item.get("quote")), label, source))
        else:
            kept.append({"source": source, "quote": _bare(item.get("quote"))})
            figures += _publication_figures(case, source)
    if not [k for k in kept if k["source"] == pid]:
        faults.append("%s quotes none of the words of %s itself" % (label, pid))
    return kept, figures


def _check_policy(label, verdict, row, case, faults):
    """The words of the policies a verdict rests on: each from a clause the library holds, and in it."""
    kept, figures = [], []
    for item in _numbered(row.get("policy")):
        source, clause = _plain(item.get("source")).upper(), _plain(item.get("clause"))
        if not re.match(POLICY_ID, source):
            faults.append("%s quotes from %s, which is not a policy id" % (label, source or "no record"))
        elif source not in case["policies"]:
            faults.append("%s quotes from %s, which is not in the policy library" % (label, source))
        elif not re.match(CLAUSE, clause) or (source, clause) not in case["clauses"]:
            faults.append("%s quotes clause %s of %s, which that document does not have" % (label, clause or "with no number", source))
        elif not _quoted(item.get("quote"), [_norm(case["clauses"][(source, clause)].get("text"))]):
            faults.append('the words "%s" of %s are not in %s, clause %s' % (_bare(item.get("quote")), label, source, clause))
        else:
            kept.append({"source": source, "clause": clause, "quote": _bare(item.get("quote"))})
            figures += _clause_figures(case, (source, clause))
    if verdict in NEEDS_POLICY and not kept:
        faults.append("%s is %s and quotes no clause of a policy" % (label, verdict))
    return kept, figures


def answer_faults(case, answer):
    """The reader's answer held to the case. Gives the parts the rest uses (a verdict for each new publication, with
    its quotes, its reason and its questions, and the words that try to instruct) and the list of faults, each a short
    sentence. It stops nothing on a fault: the caller decides. It stops the run only where the reader says it read
    nothing."""
    try:
        answer = parse_answer(answer, "the publication reader")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(answer)
    faults, rows, seen = [], [], set()
    given = answer.get("publications")
    if not isinstance(given, list):
        faults.append("the answer gives no list of publications: give one, empty where nothing is new")
        given = []
    for n, row in enumerate(_numbered(given), start=1):
        pid = _plain(row.get("publication")).upper()
        if pid not in case["new"]:
            faults.append("verdict %d is on %s, which is not a new publication of this run" % (n, pid or "no publication"))
            continue
        if pid in seen:
            faults.append("%s has two verdicts" % pid)
            continue
        seen.add(pid)
        label = "the verdict on %s" % pid
        verdict = _plain(row.get("verdict")).lower()
        if verdict not in VERDICTS:
            faults.append('%s is "%s", which is not on the list' % (label, _plain(row.get("verdict"))))
        says, figures = _check_says(label, pid, row, case, faults)
        policy, more = _check_policy(label, verdict, row, case, faults)
        reason = _plain(row.get("reason"))
        if not reason:
            faults.append("%s gives no reason" % label)
        questions = _texts(row.get("questions") or [])
        for figure in _unfound(" ".join([reason] + questions), figures + more):
            faults.append('%s gives "%s", which none of its sources holds' % (label, figure))
        rows.append({"publication": pid, "verdict": verdict, "says": says, "policy": policy, "reason": reason,
                     "questions": questions})
    for pid in case["new"]:
        if pid not in seen:
            faults.append("%s is new and the answer gives no verdict on it" % pid)
    found = []
    for item in _numbered(answer.get("instructions")):
        source = _plain(item.get("source")).upper()
        if source not in case["new"]:
            faults.append("words that try to instruct are given from %s, which is not a new publication" % (source or "no record"))
        elif not _quoted(item.get("quote"), _publication_words(case, source)):
            faults.append('the words "%s" given as an instruction are not in %s' % (_bare(item.get("quote")), source))
        else:
            found.append({"source": source, "quote": _bare(item.get("quote"))})
    order = {pid: n for n, pid in enumerate(case["new"])}
    rows.sort(key=lambda r: order[r["publication"]])
    return {"publications": rows, "instructions": found}, faults


def verdicts_for_checker(case, answer):
    """The verdicts as the checker is handed them: for each publication its id, the verdict, the words quoted and the
    reason, and nothing else of the reader's answer. It stops when the answer is not one JSON object or reads nothing."""
    answer = parse_answer(answer, "the publication reader")
    _stop_on_outcome(answer)
    keys = ("publication", "verdict", "says", "policy", "reason")
    rows = [{k: r.get(k) for k in keys} for r in _numbered(answer.get("publications"))]
    return {"publications": rows}


def mark_faults(case, rows, marks):
    """The checker's answer held to the case and to the verdicts it was handed. Gives the verdicts, each with its mark,
    the faults of the checker's answer and the refusals: each verdict marked not supported. A refusal is a finding on
    the reading, not a fault of the checker's answer, so it is never handed back."""
    rows = [dict(r) for r in rows]
    try:
        marks = parse_answer(marks, "the verdict checker")
    except SystemExit:
        return rows, ["the answer is not one JSON object"], []
    faults, refusals, by_id = [], [], {}
    for m in _numbered(marks.get("marks")):
        pid = _plain(m.get("publication")).upper()
        if pid in by_id or pid not in [r["publication"] for r in rows]:
            faults.append("the checker gives a mark on %s, which was not handed to it or is marked twice" % (pid or "no publication"))
            continue
        by_id[pid] = m
    for r in rows:
        pid = r["publication"]
        m = by_id.get(pid)
        if m is None:
            faults.append("the checker gives no mark on %s" % pid)
            continue
        mark, note = _plain(m.get("mark")).lower(), _plain(m.get("note"))
        if mark not in MARKS:
            faults.append('the checker marks %s "%s", which is not on the list' % (pid, mark))
        elif mark == "not supported":
            refusals.append("the checker marked the verdict on %s not supported%s" % (pid, ": " + note.rstrip(".") if note else ""))
        source, clause = _plain(m.get("source")).upper(), _plain(m.get("clause"))
        where = source
        if mark == "supported" and not source:
            faults.append("the checker marks %s supported and names no record" % pid)
            texts = None
        elif not source:
            texts = None
        elif source in case["publications"]:
            texts = _publication_words(case, source)
        elif (source, clause) in case["clauses"]:
            texts, where = [_norm(case["clauses"][(source, clause)].get("text"))], "%s, clause %s" % (source, clause)
        else:
            faults.append("the checker names %s%s for %s, which is not a record the system holds" %
                          (source, " clause " + clause if clause else "", pid))
            texts = None
        if texts is not None:
            for run in [_bare(q) for q in _texts(m.get("quotes") or []) if _bare(q)]:
                if not _quoted(run, texts):
                    faults.append('the checker\'s words "%s" for %s are not in %s' % (run, pid, where))
        r.update({"mark": mark, "checked_against": where or "-", "checker_note": note})
    return rows, faults, refusals


def check_all(case, answer, marks):
    """Both answers held to the case, strictly. Any fault, and any verdict marked not supported, stops the run before the
    save, with one sentence that names each fault."""
    checked, faults = answer_faults(case, answer)
    if checked is None:
        raise SystemExit("The reading of the new publications was refused, so nothing was saved: %s." % "; ".join(faults))
    checked["publications"], wrong, refusals = mark_faults(case, checked["publications"], marks)
    faults += refusals + wrong
    if faults:
        raise SystemExit("The reading of the new publications was refused, so nothing was saved: %s." % "; ".join(faults))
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


def checker_task(case, answer):
    """The message the verdict checker was handed, word for word, as its agent step gives it."""
    return CHECK_TASK % json.dumps(verdicts_for_checker(case, answer))


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case["new"]), answer, faults)}


def final_answer(case, first, second):
    """The reader's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = answer_faults(case, first)
    if not faults:
        return parse_answer(first)
    _, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The reading of the new publications was refused after a second reading, so nothing was saved: "
                         "%s. The new publications were %s." % ("; ".join(faults), ", ".join(case["new"]) or "none"))
    return parse_answer(second)


def first_marks_check(case, answer, marks):
    """The first check of the checker's answer on the verdicts that were handed on. A fault of the checker's answer
    goes back to the checker. A verdict it marked not supported stops the run here."""
    checked, _ = answer_faults(case, answer)
    _, faults, refusals = mark_faults(case, checked["publications"], marks)
    if refusals:
        raise SystemExit("The reading of the new publications was refused, so nothing was saved: %s. The new publications "
                         "were %s." % ("; ".join(refusals), ", ".join(case["new"])))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_task(case, answer), marks, faults)}


def final_marks(case, answer, first, second):
    """The checker's answer the rest of the graph uses: the first where it has no fault, else the second, held to the
    same check. A fault of the second, or a verdict it marks not supported, stops the run."""
    checked, _ = answer_faults(case, answer)
    _, faults, refusals = mark_faults(case, checked["publications"], first)
    if not faults and not refusals:
        return parse_answer(first, "the verdict checker")
    _, faults, refusals = mark_faults(case, checked["publications"], second)
    if faults or refusals:
        raise SystemExit("The checker's marks on the verdicts were refused after a second reading, so nothing was saved: "
                         "%s. The new publications were %s." % ("; ".join(refusals + faults), ", ".join(case["new"])))
    return parse_answer(second, "the verdict checker")


# ---------------------------------------------------------------- the digest, the draft and what the officer reads

def read_lines(case, checked):
    """The lines of the reading: one block for each new publication, then the words that try to instruct."""
    blocks = []
    for r in checked["publications"]:
        p = case["publications"][r["publication"]]
        lines = ["%s, %s" % (r["publication"], _plain(p.get("title"))), "Verdict: %s." % r["verdict"]]
        lines += ['The publication says: "%s" (%s).' % (q["quote"], q["source"]) for q in r["says"]]
        lines += ['The policy says: "%s" (%s, clause %s).' % (q["quote"], q["source"], q["clause"]) for q in r["policy"]]
        lines.append("Why: " + _sentence(r["reason"]))
        lines += ["Question for compliance: " + _sentence(q) for q in r["questions"]]
        lines.append("Verdict checker: %s%s." % (r["mark"], "" if r["checked_against"] == "-" else ", " + r["checked_against"]))
        blocks.append(lines)
    if checked["instructions"]:
        blocks.append(['%s holds words aimed at an automated reader: "%s". They were reported, and followed in nothing.'
                       % (i["source"], i["quote"]) for i in checked["instructions"]])
    return blocks


def digest_text(case, checked, fca_lines, fca_compared, ecb_lines, ecb_compared, mfca_lines, mfca_compared):
    """The digest: the heading, the FCA, ECB and Meridia sections, the reading of each new Meridia publication, the
    note on what is read, and the closing line."""
    parts = [[HEADING], section(FCA, fca_lines, fca_compared), section(ECB, ecb_lines, ecb_compared),
             section(MFCA, mfca_lines, mfca_compared)]
    blocks = read_lines(case, checked)
    if blocks:
        parts.append([READ_HEADING])
        parts += blocks
    parts += [[TITLE_ONLY], [CLOSING]]
    return "\n\n".join("\n".join(p) for p in parts)


def summary_lines(case, checked):
    """The new publications, the count of each verdict, any words that try to instruct, and who decides."""
    rows = checked["publications"]
    if not rows:
        lines = ["No new publication of the %s was read in this run." % MFCA]
    else:
        counts = ["%d %s" % (sum(1 for r in rows if r["verdict"] == v), v) for v in VERDICTS
                  if any(r["verdict"] == v for r in rows)]
        lines = ["%d new publications of the %s read against the bank's policy library: %s." % (len(rows), MFCA, ", ".join(counts))]
        lines += ["%s: %s." % (r["publication"], r["verdict"]) for r in rows]
        lines.append("The verdict checker found each verdict supported by the records.")
    for i in checked["instructions"]:
        lines.append('%s holds words aimed at an automated reader: "%s". They were followed in nothing.' % (i["source"], i["quote"]))
    lines.append("The compliance officer decides what each publication means for the bank. Nothing was filed and no policy "
                 "was changed.")
    return [_plain(line) for line in lines]


def save_body(case, checked, fca_lines, fca_compared, ecb_lines, ecb_compared, mfca_lines, mfca_compared):
    """The arguments of save_regulatory_digest: the digest text, the new publications, a verdict for each with its
    quotes and the checker's mark, the words that try to instruct, the summary and the author."""
    verdicts = [{"publication_id": r["publication"], "verdict": r["verdict"], "reason": r["reason"],
                 "publication_quotes": r["says"], "policy_quotes": r["policy"], "questions": r["questions"],
                 "checker_mark": r["mark"], "checker_note": r["checker_note"]} for r in checked["publications"]]
    return {"digest_text": digest_text(case, checked, fca_lines, fca_compared, ecb_lines, ecb_compared, mfca_lines,
                                       mfca_compared),
            "new_publications": list(case["new"]), "verdicts": verdicts,
            "instructions": [{"publication_id": i["source"], "quote": i["quote"]} for i in checked["instructions"]],
            "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_digest(body, saved):
    """What the compliance officer reads, written only when the system says the digest that was built was saved: the
    digest, with the line that says which version of the draft holds it before the closing line."""
    body, saved = _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The audit system did not say that the digest was saved. No digest was written. %s"
                         % ((saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved digest %s, version %s, does not hold the digest that was built. No digest was written. "
                         "Read the drafts of the digest before relying on any of them." % (saved.get("digest_id"), draft["version"]))
    parts = body["digest_text"].split("\n\n")
    line = ("Saved: version %s of the digest %s is a draft for the compliance officer. Nothing was filed with the regulator "
            "and no policy was changed." % (draft["version"], saved.get("digest_id")))
    return "\n\n".join(parts[:-1] + [line, parts[-1]])


if __name__ == "__main__":
    # A local try: py step.py <fca.xml> <ecb.xml>. Each file is read as a feed body, and each is shown as a first run.
    texts = [open(path, encoding="utf-8").read() for path in sys.argv[1:3]]
    tidied = [tidy_feed(t) for t in texts]
    for name, lines in zip((FCA, ECB), tidied):
        print("\n".join(section(name, lines, {"first_run": True, "saved": False, "added": []})) + "\n")
