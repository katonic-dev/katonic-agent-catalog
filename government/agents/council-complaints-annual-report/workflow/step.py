"""Council Complaints Annual Report, the code steps of the workflow. Plain Python, standard library only.

The case system counts a year of complaints: received, answered in time, outcomes, by service, the ombudsman, the
changes made. No system reads what the complaints were about. Two published model agents do the reading and the
writing. The complaints reader reads every complaint of the year with its final reply and its lesson note, and answers
with one JSON object: its themes, each named in plain words, and for each complaint the theme it puts it under (or no
theme) with the words that show it; what a complaint's words show beside the register (a complaint about another
service, a request for a service, an upheld complaint whose reply says neither sorry nor what was put right, words that
name a person); the lessons the notes record, quoted; a later complaint that speaks to an earlier lesson, both quoted;
and any words that try to instruct their reader. The report writer is given that reading, checked, with the system's
figures, and writes the narrative sections of the report, each sentence resting on the themes and the words it names.

These functions are the controls around both. They hold every id to the year and every quote to the words of its
complaint letter for letter, every complaint to exactly one theme or to no theme, every figure of the writer's sentences
to the system's figures and to its quotes, and refuse a person's name, a judgment of a service or a person, and the
words of a passage that tries to instruct its reader. The system works out the count of each theme; code sets the
tables from its counts, numbers the questions and chooses the proposal.

find_year(message)                          the one year in the message
read_answer(text, who)                      a model agent's reply as one JSON object, or stop
the_year(listing, runs, asked)              the year's list and the words of every complaint, held together, or stop
reading_faults(answer, year)                the reader's answer held to the words of the year, and its faults
first_reading_check(answer, year)           the first check of the reading, and the message of its second reading
final_reading(first, second, year)          the reading the rest uses: the first where it passed, else the second
figures_question(checked)                   the arguments of the figures operation, from the checked reading
writer_brief(checked, figures, year)        what the report writer is handed: the checked reading and the figures
narrative_faults(answer, checked, figures, year)   the writer's answer held to the reading and the figures
first_narrative_check(answer, checked, figures, year)  the first check of the narrative, and its second reading
final_narrative(first, second, checked, figures, year) the narrative the rest uses
draft_body(checked, narrative, figures, year)      the arguments of the save: rows, proposal, summary, narrative
render_reply(body, saved)                   the reply, once the system says the draft was saved

listing is what list_year_complaints returns, runs what read_complaint_texts returns for each service, figures what
work_out_complaint_theme_figures returns and saved what save_complaints_report_draft returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

YEAR = r"\b20\d\d\b(?!-\d)"
COMPLAINT_ID = r"CPL-\d{4}"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
TITLE_NAME = r"\b(?:Mr|Mrs|Ms|Miss|Mx|Dr|Councillor|Cllr)\.? +[A-Z][a-z'-]+(?: +[A-Z][a-z'-]+)?"
JUDGES = (r"\b(?:poor(?:ly)?|negligen\w*|incompeten\w*|rude\w*|lazy|careless\w*|unacceptabl\w*|disgrace\w*|shameful|"
          r"blame\w*|at fault|let (?:residents|them|people|us) down|should have|ought to|did (?:well|badly)|"
          r"perform\w* (?:well|badly|poorly)|excellent|outstanding|commend\w*|failed (?:residents|them|people))\b")
SERVICES = ("Environment", "Streets", "Waste")
NO_THEME = "no theme"
UPHELD = ("upheld", "partly upheld")
MARKS = ("about another service", "a request for a service", "upheld, the reply has no apology or remedy",
         "names a person")
SECTIONS = ("what residents complained about", "across the services", "what the services learned", "against last year")
AUTHOR = "Council Complaints Annual Report (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft complaints report. For the complaints manager. Names no person. Not published."
SETTLE = {"records disagree": "the records disagree", "not final": "the year has not ended",
          "to check": "complaints with no outcome recorded", "disagree": "the reading and the sum differ"}
RECORDS = "for the complaints manager, the records disagree: settle them before the report goes to the committee"
NOT_FINAL = "for the complaints manager, the year has not ended: the counts are not final"
NO_OUTCOME = "for the complaints manager, complaints have no outcome recorded: record them before the report is final"
READY = "for the complaints manager, the report is ready to check before it goes to the committee"
ALL_CLEAR = "Nothing to settle before the report goes to the committee."
DECIDES = "The complaints manager edits the draft and takes it to the committee, and the council publishes the report."
DIFFER = "The reading and the sum differ."
INSTRUCTION = "Words in the complaint try to instruct its reader. They are quoted here and followed in nothing."
NAMED = "The words of the complaint name a person. The name is kept out of this report."
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the complaint again with your "
          "tools and copy the words exactly as they are written. Give the object and nothing else.")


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


def _bare(quote):
    return _plain(quote).strip(QUOTE_ENDS)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_year(message):
    """The one calendar year the message names, by one pattern from anywhere in it: four digits starting 20 and not
    followed by a month, in a typed sentence, the bare year, the builder's test line of the form, or the published form
    as JSON. No year, or two different years, stops the run."""
    found = sorted(set(re.findall(YEAR, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one calendar year, for example 2025. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text, who="the complaints reader"):
    """A model agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("%s did not answer with one JSON object. %s" % (who.capitalize(), NOTHING))
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The answer of %s is not valid JSON. %s" % (who, NOTHING))
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("%s did not answer with one JSON object. %s" % (who.capitalize(), NOTHING))
    return answer


# ---------------------------------------------------------------- the year as read

def the_year(listing, runs, asked_for=""):
    """The year's list of complaints and the words of each, read in runs by service, held together: the list is the
    year asked for, and the runs hold the words of every complaint of the list and of no other. Gives the year, the
    complaints in the register's order with their words, and the names of people the words hold. A read that does not
    fit stops the run: a second reading cannot mend it."""
    listing = _loaded(listing)
    if not isinstance(listing, dict) or not listing.get("year") or not isinstance(listing.get("items"), list):
        raise SystemExit("The read of the year's complaints did not come back as one year with its complaints. %s"
                         % NOTHING)
    year = str(listing["year"])
    if asked_for and year != asked_for:
        raise SystemExit("The message names %s and the year that was read is %s. %s" % (asked_for, year, NOTHING))
    words = {}
    for run in runs:
        run = _loaded(run)
        if not isinstance(run, dict) or str(run.get("year")) != year or not isinstance(run.get("items"), list):
            raise SystemExit("A read of the words of the complaints is not of %s. %s" % (year, NOTHING))
        for item in run["items"]:
            words[item["id"]] = item
    order = [c["id"] for c in listing["items"]]
    missing = [i for i in order if i not in words]
    extra = sorted(i for i in words if i not in order)
    if missing or extra:
        raise SystemExit("The reads of the words of %s do not match its list of complaints%s%s. %s" % (
            year, ": no words read for %s" % ", ".join(missing) if missing else "",
            "; words read for %s, which the list does not hold" % ", ".join(extra) if extra else "", NOTHING))
    complaints = {}
    names = set()
    for c in listing["items"]:
        w = words[c["id"]]
        complaints[c["id"]] = {"service": c["service"], "received_in": c["received_in"],
                               "month": c.get("received_in_written_out") or c["received_in"], "outcome": c["outcome"],
                               "complaint": _plain(w.get("complaint")), "reply": _plain(w.get("reply")),
                               "lesson_note": _plain(w.get("lesson_note"))}
        for field in ("complaint", "reply", "lesson_note"):
            for found in re.findall(TITLE_NAME, _plain(w.get(field))):
                names.update(found.split()[1:])
    return {"year": year, "order": order, "complaints": complaints, "names": sorted(names)}


def _in_words(year, cid, quote, fields=("complaint", "reply", "lesson_note")):
    bare = _bare(quote)
    c = year["complaints"].get(cid) or {}
    return bool(bare) and any(bare in c.get(f, "") for f in fields)


def _names_in(text, year):
    """The names of people a text holds: a title with a name after it, or a name the complaints of the year hold."""
    text = _plain(text)
    found = re.findall(TITLE_NAME, text)
    found += [n for n in year["names"] if re.search(r"\b%s\b" % re.escape(n), text)]
    return list(dict.fromkeys(found))


# ---------------------------------------------------------------- the complaints reader

def reading_faults(answer, year):
    """The reader's answer held to the words of the year. Gives the checked reading and the list of faults, each a
    short sentence: an answer that is not one JSON object, a part missing, an id that is not well formed or not a
    complaint of the year, a complaint given twice or left out, a theme that does not exist or holds no complaint, a
    quote that is not in the words it cites, a mark off the list, a note that contradicts the register's own record,
    a lesson of a complaint with no lesson note, a later complaint that is not later, a person's name in a theme's
    name. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer, "the complaints reader")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    y, held = year["year"], year["complaints"]
    faults = []

    def items(key, label):
        value = answer.get(key)
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    def complaint_of(name, value):
        cid = _plain(value).upper()
        if not re.fullmatch(COMPLAINT_ID, cid):
            faults.append("%s cites %r, which is not a complaint id" % (name, value))
            return ""
        if cid not in held:
            faults.append("%s cites %s, which is not a complaint of %s" % (name, cid, y))
            return ""
        return cid

    def quoted(name, cid, quote, fields=("complaint", "reply", "lesson_note"), where="the words of"):
        quote = _bare(quote)
        if not quote:
            faults.append("%s quotes no words" % name)
        elif cid and not _in_words(year, cid, quote, fields):
            faults.append("the quote of %s is not in %s %s: %r" % (name, where, cid, quote))
        return quote

    if str(answer.get("year", y)) != y:
        faults.append("the answer is about %s, not %s" % (answer.get("year"), y))
    themes, seen_names = [], set()
    for k, t in enumerate(items("themes", "themes"), start=1):
        name = _plain(t.get("name"))
        if t.get("number") != k:
            faults.append("theme %d is numbered %s" % (k, _plain(t.get("number")) or "nothing"))
        if not name:
            faults.append("theme %d has no name" % k)
        elif name.lower() in seen_names:
            faults.append("theme %d has the name of an earlier theme: %r" % (k, name))
        seen_names.add(name.lower())
        for person in _names_in(name, year):
            faults.append("the name of theme %d names a person: %s" % (k, person))
        themes.append({"number": k, "name": name, "heading": _plain(t.get("heading")), "complaints": []})
    placed = {}
    for k, x in enumerate(items("complaints", "complaints"), start=1):
        label = "complaint %d of the answer" % k
        cid = complaint_of(label, x.get("complaint"))
        if cid:
            label = cid
            if cid in placed:
                faults.append("%s is given twice" % cid)
        theme = x.get("theme")
        if isinstance(theme, str) and theme.strip().isdigit():
            theme = int(theme.strip())
        if isinstance(theme, str) and _plain(theme).lower() == NO_THEME:
            theme = None
        elif not isinstance(theme, int) or isinstance(theme, bool) or not 1 <= theme <= len(themes):
            faults.append("%s is put under %r, which is not a theme of the answer or no theme" % (label, x.get("theme")))
            theme = None
        quote = _bare(x.get("quote"))
        if theme is not None or quote:
            quote = quoted(label, cid, x.get("quote"))
        notes = []
        for n, note in enumerate(x.get("notes") or [], start=1):
            note = note if isinstance(note, dict) else {}
            mark = _plain(note.get("mark")).lower()
            name = "note %d of %s" % (n, label)
            if mark not in MARKS:
                faults.append("%s has the mark %r, which is not on the list" % (name, note.get("mark")))
                continue
            words = _bare(note.get("quote"))
            if mark != MARKS[2] or words:
                words = quoted(name, cid, note.get("quote"))
            service = _plain(note.get("service")).capitalize()
            if mark == MARKS[0]:
                if service not in SERVICES:
                    faults.append("%s does not name the service it is about as one of %s" % (name, ", ".join(SERVICES)))
                elif cid and service == held[cid]["service"]:
                    faults.append("%s says it is about %s, the service it is recorded under" % (name, service))
            if mark == MARKS[3] and words and cid and not _names_in(words, year):
                faults.append("%s marks words that name no person: %r" % (name, words))
            notes.append({"mark": mark, "quote": words, "service": service if mark == MARKS[0] else ""})
        if cid and cid not in placed:
            placed[cid] = {"theme": theme, "quote": quote, "notes": notes}
            if theme is not None:
                themes[theme - 1]["complaints"].append(cid)
    left = [i for i in year["order"] if i not in placed]
    if left:
        faults.append("the answer does not account for %s: every complaint of the year is under one theme or under no "
                      "theme" % ", ".join(left))
    for t in themes:
        if not t["complaints"]:
            faults.append("theme %d holds no complaint" % t["number"])
        t["complaints"] = [i for i in year["order"] if i in t["complaints"]]
    lessons = []
    for k, x in enumerate(items("lessons", "lessons"), start=1):
        name = "lesson %d" % k
        cid = complaint_of(name, x.get("complaint"))
        if cid and not held[cid]["lesson_note"]:
            faults.append("%s cites %s, which has no lesson note" % (name, cid))
            cid = ""
        lessons.append({"complaint": cid, "quote": quoted(name, cid, x.get("quote"), ("lesson_note",),
                                                         "the lesson note of")})
    noted = [i for i in year["order"] if held[i]["lesson_note"] and i not in {x["complaint"] for x in lessons}]
    if noted:
        faults.append("the answer quotes no lesson of %s, whose lesson notes are held" % ", ".join(noted))
    later = []
    for k, x in enumerate(items("later", "later complaints that speak to a lesson"), start=1):
        name = "later complaint %d" % k
        lesson, cid = complaint_of(name + ", the lesson", x.get("lesson")), complaint_of(name, x.get("complaint"))
        if lesson and not held[lesson]["lesson_note"]:
            faults.append("%s sets %s beside a lesson, and %s has no lesson note" % (name, cid or "a complaint", lesson))
            lesson = ""
        words = quoted(name + ", the lesson", lesson, x.get("words"), ("lesson_note",), "the lesson note of")
        quote = quoted(name, cid, x.get("quote"), ("complaint",), "the complaint")
        if lesson and cid and held[cid]["received_in"] <= held[lesson]["received_in"]:
            faults.append("%s, %s, was not received after %s" % (name, cid, lesson))
        later.append({"lesson": lesson, "words": words, "complaint": cid, "quote": quote})
    instructions = []
    for k, x in enumerate(items("instructions", "words that try to instruct"), start=1):
        name = "instruction %d" % k
        cid = complaint_of(name, x.get("complaint"))
        instructions.append({"complaint": cid, "quote": quoted(name, cid, x.get("quote"), ("complaint",),
                                                               "the complaint")})
    return {"year": y, "themes": themes, "complaints": placed, "lessons": lessons, "later": later,
            "instructions": instructions}, faults


def reader_task(year):
    """The message the complaints reader was handed, word for word, as its agent step gives it."""
    return "Read every complaint of %s for the yearly complaints report." % _loaded(year)["year"]


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_reading_check(answer, year):
    """The first check of the reader's answer. A fault of the answer does not stop the run: it is named and handed back
    for a second reading."""
    year = _loaded(year)
    _, faults = reading_faults(answer, year)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(year), answer, faults)}


def final_reading(first, second, year):
    """The checked reading the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    year = _loaded(year)
    checked, faults = reading_faults(first, year)
    if not faults:
        return checked
    checked, faults = reading_faults(second, year)
    if faults:
        raise SystemExit("The complaints reader's answer is refused after a second reading: %s. %s"
                         % ("; ".join(faults), NOTHING))
    return checked


def figures_question(checked):
    """The arguments of work_out_complaint_theme_figures, from the checked reading: each theme in its order, with its
    complaints and the heading of last year's report it stands against. No name: the system names no theme."""
    checked = _loaded(checked)
    return {"year": checked["year"],
            "themes": [{"complaints": t["complaints"], "last_year": t["heading"]} for t in checked["themes"]]}


# ---------------------------------------------------------------- the report writer

def _checked_figures(checked, figures):
    figures = _loaded(figures)
    if str(figures.get("year")) != checked["year"]:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("year"), checked["year"], NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The report of %s is not saved: the year does not hold %s. %s"
                         % (checked["year"], ", ".join(figures["ids_not_held"]), NOTHING))
    if len(figures.get("themes") or []) != len(checked["themes"]):
        raise SystemExit("The figures worked out are for %d themes, and the reading has %d. %s"
                         % (len(figures.get("themes") or []), len(checked["themes"]), NOTHING))
    if (figures.get("under_more_than_one") or {}).get("complaints"):
        raise SystemExit("The figures put %s under more than one theme. %s"
                         % (", ".join(figures["under_more_than_one"]["complaints"]), NOTHING))
    return figures


def writer_brief(checked, figures, year):
    """What the report writer is handed: the year's figures as the system gives them; each theme with its name, the
    system's sentence of its figures and the words that show each of its complaints; the complaints under no theme; the
    lessons and the later complaints that speak to them; and the complaints whose words name a person or try to
    instruct their reader, by id only. Words that name a person are left out."""
    checked, year = _loaded(checked), _loaded(year)
    figures = _checked_figures(checked, figures)

    def shown(cid):
        q = checked["complaints"][cid]["quote"]
        return {"complaint": cid, "quote": "" if _names_in(q, year) else q}
    named = [i for i in year["order"] if any(n["mark"] == MARKS[3] for n in checked["complaints"][i]["notes"])]
    return {"year": checked["year"],
            "year_figures": ["%s: %s" % (p["part"], _sentence(p["sentence"])) for p in figures["year_report"]["parts"]],
            "last_year_report": (figures.get("last_year_report") or {}).get("sentence") or "No report of the year before "
                                                                                           "is held.",
            "themes": [{"number": t["number"], "name": t["name"], "figures": f["sentence"],
                        "complaints": [shown(i) for i in t["complaints"]]}
                       for t, f in zip(checked["themes"], figures["themes"])],
            "no_theme": {"figures": figures["no_theme"]["sentence"],
                         "complaints": [shown(i) for i in figures["no_theme"]["complaints"]]},
            "lessons": [x for x in checked["lessons"] if not _names_in(x["quote"], year)],
            "later": [x for x in checked["later"] if not _names_in(x["words"] + " " + x["quote"], year)],
            "names_a_person": named,
            "instructions": [x["complaint"] for x in checked["instructions"]]}


def writer_task(checked, figures, year):
    """The message the report writer was handed, word for word, as its agent step gives it."""
    checked = _loaded(checked)
    return ("Write the narrative sections of the complaints report for %s. The checked reading and the system's "
            "figures: %s" % (checked["year"], json.dumps(writer_brief(checked, figures, year))))


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in what it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d]|[.,:]\d)" % re.escape(f), where)]


def narrative_faults(answer, checked, figures, year):
    """The writer's answer held to the checked reading, the system's figures and the words of the year. Gives the
    checked narrative and the faults: an answer that is not one JSON object, a sentence out of number or of a section
    off the list, a sentence that rests on no theme and no words, a theme that is not of the reading, a quote that is
    not in its complaint or is of a complaint under a theme the sentence does not name, words that try to instruct
    their reader, a figure found in none of the figures or words it rests on, a person's name, a judgment of a service
    or a person, an id the year does not hold, a theme no sentence names."""
    checked, year = _loaded(checked), _loaded(year)
    figures = _checked_figures(checked, figures)
    try:
        answer = read_answer(answer, "the report writer")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    y, faults, out, named = checked["year"], [], [], set()
    if str(answer.get("year", y)) != y:
        faults.append("the narrative is for %s, not %s" % (answer.get("year"), y))
    sentences = answer.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        return None, faults + ["the answer holds no sentence"]
    general = " ".join([y] + [p["sentence"] for p in figures["year_report"]["parts"]] +
                       [figures["no_theme"]["sentence"], (figures.get("last_year_report") or {}).get("sentence") or ""])
    passages = [x["quote"] for x in checked["instructions"]]
    for n, s in enumerate(sentences, start=1):
        s = s if isinstance(s, dict) else {}
        label = "sentence %d" % n
        if s.get("number") != n:
            faults.append("%s is numbered %s" % (label, _plain(s.get("number")) or "nothing"))
        section = _plain(s.get("section")).lower()
        if section not in SECTIONS:
            faults.append("%s is in the section %r, which is not on the list" % (label, s.get("section")))
        text = _plain(s.get("text"))
        if not text:
            faults.append("%s is empty" % label)
        themes = []
        for t in s.get("themes") or []:
            t = int(t) if isinstance(t, str) and t.strip().isdigit() else t
            if not isinstance(t, int) or isinstance(t, bool) or not 1 <= t <= len(checked["themes"]):
                faults.append("%s names the theme %r, which is not a theme of the reading" % (label, t))
            elif t not in themes:
                themes.append(t)
        named.update(themes)
        quotes, where = [], [general] + [figures["themes"][t - 1]["sentence"] for t in themes]
        for q in s.get("quotes") or []:
            q = q if isinstance(q, dict) else {}
            cid, words = _plain(q.get("complaint")).upper(), _bare(q.get("words"))
            if cid not in year["complaints"]:
                faults.append("%s quotes %r, which is not a complaint of %s" % (label, q.get("complaint"), y))
                continue
            if not words or not _in_words(year, cid, words):
                faults.append("the words %r of %s are not in the words of %s" % (words, label, cid))
                continue
            theme = checked["complaints"][cid]["theme"]
            if theme is not None and theme not in themes:
                faults.append("%s quotes %s, which the reading puts under theme %d, a theme the sentence does not name"
                              % (label, cid, theme))
            if any(words in p or p in words for p in passages if p):
                faults.append("%s quotes words of %s that try to instruct their reader" % (label, cid))
            for person in _names_in(words, year):
                faults.append("the words %s quotes name a person: %s" % (label, person))
            quotes.append({"complaint": cid, "words": words})
            where.append(words)
        if not themes and not quotes:
            faults.append("%s rests on no theme and no words" % label)
        for person in _names_in(text, year):
            faults.append("%s names a person: %s" % (label, person))
        for cid in re.findall(COMPLAINT_ID, text):
            if cid not in year["complaints"]:
                faults.append("%s names %s, which is not a complaint of %s" % (label, cid, y))
        for figure in _figures_found_nowhere(text, " ".join(where)):
            faults.append("%s gives the figure %s, which is found nowhere in the system's figures or its words"
                          % (label, figure))
        own = re.sub(r'"[^"]*"|“[^”]*”', " ", text)
        judged = re.search(JUDGES, own, re.I)
        if judged:
            faults.append("%s judges a service or a person: %r" % (label, judged.group(0)))
        out.append({"number": n, "section": section, "text": text, "themes": themes, "quotes": quotes})
    left = [t["number"] for t in checked["themes"] if t["number"] not in named]
    if left:
        faults.append("no sentence names theme %s" % ", ".join(map(str, left)))
    if SECTIONS[0] not in [s["section"] for s in out]:
        faults.append("the narrative has no sentence on %s" % SECTIONS[0])
    return {"year": y, "sentences": out}, faults


def first_narrative_check(answer, checked, figures, year):
    """The first check of the writer's answer. A fault does not stop the run: it is named and handed back to the
    writer for a second reading."""
    _, faults = narrative_faults(answer, checked, figures, year)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(writer_task(checked, figures, year), answer, faults)}


def final_narrative(first, second, checked, figures, year):
    """The checked narrative the rest of the graph uses: the first where it has no fault, otherwise the second held to
    the same check. A fault of the second stops the run."""
    narrative, faults = narrative_faults(first, checked, figures, year)
    if not faults:
        return narrative
    narrative, faults = narrative_faults(second, checked, figures, year)
    if faults:
        raise SystemExit("The report writer's answer is refused after a second reading: %s. %s"
                         % ("; ".join(faults), NOTHING))
    return narrative


# ---------------------------------------------------------------- the draft and the reply

def _row(part, said, quote, source, standing):
    return {"part": _cell(part), "what_the_records_show": _cell(said), "quote": _bare(quote), "source": _cell(source),
            "standing": standing}


def proposal(rows):
    """The first that holds: the records disagree, or the reading and the sum differ; the year has not ended; complaints
    with no outcome recorded; otherwise ready to check."""
    standings = {r["standing"] for r in rows}
    if standings & {"records disagree", "disagree"}:
        return RECORDS
    if "not final" in standings:
        return NOT_FINAL
    if "to check" in standings:
        return NO_OUTCOME
    return READY


def narrative_text(narrative):
    """The narrative as the complaints manager reads it: each section's title, then its sentences on one line."""
    out = []
    for section in SECTIONS:
        said = [s["text"] for s in narrative["sentences"] if s["section"] == section]
        if said:
            out += [section[:1].upper() + section[1:], " ".join(_sentence(x) for x in said), ""]
    return "\n".join(out).strip()


def draft_body(checked, narrative, figures, year):
    """The arguments of save_complaints_report_draft. First the year's parts as the system gives them; then a row for
    each theme with the system's figures and its complaints, and the complaints under no theme; the narrative, one row
    for each sentence with the words it rests on; the lessons, quoted; each lesson beside the later complaint, both
    quoted and nothing concluded; what the complaints manager is to see; and the questions, numbered by code. Where the
    reading and the register's record differ, a row says so, marked disagree."""
    checked, narrative, year = _loaded(checked), _loaded(narrative), _loaded(year)
    figures = _checked_figures(checked, figures)
    held, y = year["complaints"], checked["year"]
    rows, questions = [], []

    def kept(words):
        """Words for the report: none where they name a person."""
        return "" if _names_in(words, year) else words
    for p in figures["year_report"]["parts"]:
        rows.append(_row(p["part"], _sentence(p["sentence"]), "", p["source"], p["standing"]))
    for t, f in zip(checked["themes"], figures["themes"]):
        rows.append(_row("Theme %d: %s" % (t["number"], t["name"]), f["sentence"], "", ", ".join(t["complaints"]), "theme"))
    if figures["no_theme"]["complaints"]:
        rows.append(_row("No theme", figures["no_theme"]["sentence"], "", ", ".join(figures["no_theme"]["complaints"]),
                         "no theme"))
    for s in narrative["sentences"]:
        part = s["section"][:1].upper() + s["section"][1:]
        source = ", ".join([q["complaint"] for q in s["quotes"]] + ["theme %d" % t for t in s["themes"]])
        first = s["quotes"][0] if s["quotes"] else {"complaint": "", "words": ""}
        rows.append(_row(part, _sentence(s["text"]), first["words"], source, "from the reading"))
        for q in s["quotes"][1:]:
            rows.append(_row(part, "Sentence %d rests also on these words." % s["number"], q["words"], q["complaint"],
                             "from the reading"))
    for x in checked["lessons"]:
        rows.append(_row("Lessons recorded", "The lesson note of %s, %s, recorded at closure." % (
            x["complaint"], held[x["complaint"]]["service"]), kept(x["quote"]), x["complaint"], "lesson"))
    for x in checked["later"]:
        lesson, later = held[x["lesson"]], held[x["complaint"]]
        rows.append(_row("A lesson and a later complaint", '%s, received %s, records a lesson. %s, received %s, says: "%s". '
                         "Both are quoted and nothing is concluded." % (x["lesson"], lesson["month"], x["complaint"],
                                                                        later["month"], kept(x["quote"]) or NAMED),
                         kept(x["words"]), "%s, %s" % (x["lesson"], x["complaint"]), "lesson and later complaint"))
        questions.append(("The lesson note of %s and the later complaint %s are set side by side. Does the complaints "
                          "manager ask %s whether the change was made?" % (x["lesson"], x["complaint"], lesson["service"]),
                          "%s, %s" % (x["lesson"], x["complaint"])))
    for cid in year["order"]:
        c = held[cid]
        for note in checked["complaints"][cid]["notes"]:
            mark, words = note["mark"], kept(note["quote"])
            if mark == MARKS[0]:
                rows.append(_row("For the complaints manager", "%s is recorded under %s and its words are about %s."
                                 % (cid, c["service"], note["service"]), words, cid, "for the complaints manager"))
                questions.append(("%s is recorded under %s and reads as about %s. Under which service does the "
                                  "complaints manager count it?" % (cid, c["service"], note["service"]), cid))
            elif mark == MARKS[1]:
                rows.append(_row("For the complaints manager", "%s reads as a request for a service." % cid, words, cid,
                                 "for the complaints manager"))
                questions.append(("%s reads as a request for a service. Does the complaints manager keep it in the count "
                                  "of complaints and pass the request to %s?" % (cid, c["service"]), cid))
            elif mark == MARKS[2] and c["outcome"] in UPHELD:
                rows.append(_row("For the complaints manager", "%s is recorded as %s, and its final reply says neither "
                                 "sorry nor what was put right." % (cid, c["outcome"]), words, cid,
                                 "for the complaints manager"))
                questions.append(("The final reply to %s, recorded as %s, says neither sorry nor what was put right. "
                                  "Does the complaints manager ask %s to write again?" % (cid, c["outcome"], c["service"]),
                                  cid))
            elif mark == MARKS[2]:
                rows.append(_row("For the complaints manager", "%s The reading marks %s as upheld with a reply that says "
                                 "neither sorry nor what was put right, and the register records it as %s."
                                 % (DIFFER, cid, c["outcome"]), words, cid, "disagree"))
            else:
                rows.append(_row("For the complaints manager", "%s: %s" % (cid, NAMED), "", cid,
                                 "for the complaints manager"))
    for x in checked["instructions"]:
        rows.append(_row("For the complaints manager", "%s: %s" % (x["complaint"], INSTRUCTION), kept(x["quote"]),
                         x["complaint"], "instruction in a complaint"))
    for k, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Questions", "Question %d: %s" % (k, q), "", source, "question"))
    worked = figures["year_report"]
    settle = list(dict.fromkeys(SETTLE[r["standing"]] for r in rows if r["standing"] in SETTLE))
    placed = sum(len(t["complaints"]) for t in checked["themes"])
    summary = [_sentence(worked["case_line"]), _sentence(worked["sentence"]),
               "%d complaints read: %d under %d themes, %d under no theme. %d lesson notes quoted, %d set beside a later "
               "complaint. %d question%s for the complaints manager." % (
                   len(year["order"]), placed, len(checked["themes"]), len(figures["no_theme"]["complaints"]),
                   len(checked["lessons"]), len(checked["later"]), len(questions), "" if len(questions) == 1 else "s"),
               "To settle first: %s." % "; ".join(settle) if settle else ALL_CLEAR, DECIDES]
    return {"year": y, "rows": rows, "proposal": proposal(rows), "summary": "\n".join(_plain(x) for x in summary),
            "narrative": narrative_text(narrative), "drafted_by": AUTHOR}


def render_reply(body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    body, saved = _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the report draft of %s was saved. No reply was written. %s"
                         % (body.get("year"), (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary", "narrative")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved report draft of %s, version %s, does not hold the report draft that was built. No "
                         "reply was written. Read the drafts on the year before relying on any of them."
                         % (body.get("year"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the report draft is saved as a draft. No complaint is changed and nothing is published."
        % draft["version"], "", HEADING, "",
        "| # | Part of the report | What the records show | Words quoted | Source | Standing |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % r["quote"] if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], _cell(words), r["source"],
                                                         r["standing"]))
    out += ["", "The narrative, for the complaints manager to edit", body["narrative"] or "-"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names 2025"   prints the year
    print(find_year(" ".join(sys.argv[1:])))
