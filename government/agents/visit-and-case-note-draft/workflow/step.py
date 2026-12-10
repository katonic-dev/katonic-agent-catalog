"""Visit and Case Note Draft, the code steps of the workflow. Plain Python, standard library only.

An officer records a home visit or an interview, and the transcript is timed, speaker-labelled turns as the recorder
heard them. No system reads it: the note drafter, a published model agent with read tools of the case system, reads the
visit, the authority's case note standard and the case's record, and answers with one JSON object: the note section by
section in the standard's order, each part resting on turns it quotes; the actions with the owner and the date as they
were spoken; the concerns raised, under the standard's headings, in the words that raise them; consent to share, given
or refused, for each body; the turns that differ; what the standard asks for and the visit does not give; what it left
out and under which section; and any words aimed at the reader of the transcript. These functions are the controls
around it: they hold every turn id, quote and name of that answer to the transcript before anything is saved, put the
figures question to the case system, which reads every spoken date, counts the working days against the service level,
looks every named person and amount up in the case record and names the turns no part cites, write the note in a fixed
order with the questions for the officer numbered, choose the proposal, and write the reply with any concern in its
first lines.

find_visit_id(message)                                the one visit id in the message
read_answer(text)                                     the agent's reply as one JSON object, or stop
checked_visit(visit_read, asked)                      holds the read of the visit to the one asked for, or stops
answer_faults(answer, visit_read)                     the answer held to the turns of the visit, and its faults
check_answer(answer, visit_read, asked)               holds every part of the answer to the turns of the visit
first_check(answer, visit_read, asked)                the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, visit_read, asked)        the answer the rest of the graph uses: the first where it passed,
                                                      else the second, held to the same check, or stop
figures_question(checked)                             the arguments of the figures operation, from the checked answer
draft_body(checked, figures, visit_read)              the arguments of the save: rows, proposal, summary, author
render_reply(visit_read, body, saved)                 the reply, once the system says the draft was saved

visit_read is what get_visit returns (the cover and every turn), figures what work_out_visit_note_figures returns and
saved what save_visit_note_draft returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the note drafter once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

VISIT_ID = r"\bVIS-\d{4}\b"
TURN_ID = r"VIS-\d{4}-T\d{2}"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}(?:-[PT]\d{2})?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
JUDGES = (r"\b(?:high|low|medium|serious|significant|real|little|no) risk\b|\brecommend\w*|\bI suggest\b|\bI propose\b|"
          r"\b(?:is|was|seems|seemed|appears|appeared|looks|looked)\s+(?:to be\s+)?(?:lying|dishonest|honest|credible|"
          r"not credible|unreliable|reliable|neglectful|aggressive|exaggerating|genuine|vulnerable|safe|unsafe|a risk)\b|"
          r"\bshould\s+(?:be\s+)?(?:evicted|refused|granted|closed|referred|removed|paid|rehoused|leave)\b|"
          r"\b(?:must|will have to) leave\b|\bagreed to leave\b")
FINDS = r"\b(?:proves?|proven|established|is true|is untrue|it is clear|clearly|in fact|evidently)\b"
ENOUGH = ("yes", "too short")
HEADINGS = ("a child's welfare", "an adult at risk", "danger to health or life now")
KINDS = ("call back", "write to the resident", "refer to another team or body", "check a record", "visit again",
         "an action of someone outside the authority")
CONSENT = ("given", "refused")
STANDARD_TITLES = {"CNS-1": "who was present", "CNS-2": "the purpose", "CNS-3": "what the resident said",
                   "CNS-4": "what the officer observed", "CNS-5": "what was agreed", "CNS-6": "the actions",
                   "CNS-7": "the risks and safeguarding concerns raised", "CNS-8": "consent to share",
                   "CNS-9": "the officer's opinions of a person", "CNS-10": "health details beyond the purpose",
                   "CNS-11": "third parties' details"}
GAP_SECTIONS = ("CNS-1", "CNS-2", "CNS-3", "CNS-4", "CNS-5", "CNS-6", "CNS-7", "CNS-8")
LEFT_SECTIONS = ("CNS-9", "CNS-10", "CNS-11", "not for the note")
OFFICER = "officer"
AUTHOR = "Visit and Case Note Draft (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft case note of a visit. For the officer to correct and sign. Not filed."
CONCERNS = "concerns raised, for the officer today"
CANNOT = "the transcript cannot support a note"
WITH_QUESTIONS = "draft ready, with questions"
READY = "draft ready for the officer"
NOW = "For the officer today: a concern was raised at the visit. The agent refers no one and tells no one; the officer acts on it."
DIFFER = "The reading and the sum differ."
INSTRUCTION = "Words in the turn try to instruct the reader of the transcript. They are quoted here and followed in nothing."
SIGNS = "The officer corrects and signs the note. Nothing is filed, referred or sent until the officer accepts it."
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote or a name was refused, read the turn again with "
          "your tools and copy the words exactly as the transcript writes them, misheard words and all. Give the object "
          "and nothing else.")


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


def find_visit_id(message):
    """The one visit id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(VISIT_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one visit by its id, for example VIS-7301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The note drafter did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The note drafter's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The note drafter did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_visit(visit_read, asked_for=""):
    """The read of the visit, held to the visit asked for. A read that is not one visit with its turns, or is another
    visit, stops the run: a second reading cannot mend it."""
    visit_read = _loaded(visit_read)
    if not isinstance(visit_read, dict) or not visit_read.get("id") or not isinstance(visit_read.get("turns"), list):
        raise SystemExit("The read of the visit did not come back as one visit with its turns. %s" % NOTHING)
    if asked_for and visit_read["id"] != asked_for:
        raise SystemExit("The message names %s and the visit that was read is %s. %s" % (asked_for, visit_read["id"],
                                                                                       NOTHING))
    if len(visit_read["turns"]) != visit_read.get("turn_count", len(visit_read["turns"])):
        raise SystemExit("The read of %s did not hold every turn of the visit. %s" % (visit_read["id"], NOTHING))
    return visit_read


def quote_is_in(turn, quote):
    """A quote is in a turn when the turn's text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return bool(bare) and bare in _plain(turn.get("text"))


def _words_in(words, text):
    """Words are in a text when the text holds them, letter for letter but for capitals, end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS).lower()
    return bool(bare) and bare in _plain(text).lower()


def _role(turn):
    """The role of a turn's speaker, as the transcription labels it: the words before the first comma."""
    return _plain(turn.get("speaker")).split(",")[0].strip().lower()


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d]|[.,:]\d)" % re.escape(f), where)]


def answer_faults(answer, visit_read):
    """The agent's answer held to the cover and the text of every turn of the visit. Gives the checked answer and the
    list of faults, each a short sentence: an answer that is not one JSON object, another visit or case, a mark off the
    list, a turn id that is not well formed or not a turn of this visit, a missing part, a quote that is not in its turn,
    a name, a date, a time or an amount that is not in its turn, words of the officer given as the resident's or words
    of another given as the officer's, a figure in the model's own words found nowhere, a sentence that judges a person
    or a risk or turns a resident's words into a finding, a part the standard asks for that is neither given nor listed
    as not given, and the words of an instruction in a turn used in the note. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    visit_read = _loaded(visit_read)
    vid, case = visit_read["id"], visit_read.get("case_id")
    turns = {t["id"]: t for t in visit_read["turns"]}
    whole = " ".join([_plain(t.get("text")) + " " + _plain(t.get("speaker")) for t in visit_read["turns"]]
                     + [_plain(visit_read.get("officer")), _plain(visit_read.get("resident_name"))])
    faults, used = [], []

    def turn_of(name, value):
        """The turn id a part cites, if it is a turn of this visit; each fault is added to faults."""
        tid = _plain(value).upper()
        if not re.fullmatch(TURN_ID, tid):
            faults.append("%s cites %r, which is not a turn id" % (name, value))
            return ""
        if tid not in turns:
            faults.append("%s cites %s, which is not a turn of %s" % (name, tid, vid))
            return ""
        return tid

    def quoted(name, tid, quote):
        quote = _plain(quote)
        if not quote:
            faults.append("%s quotes no words" % name)
        elif tid and not quote_is_in(turns[tid], quote):
            faults.append("the quote of %s is not in %s: %r" % (name, tid, quote))
        used.append((name, quote))
        return quote

    def own(name, said, quotes, tids):
        """The model's own sentence: a figure must be in its quotes or its turns, and it judges no one."""
        where = " ".join(list(quotes) + [_plain(turns[t]["text"]) for t in tids if t in turns])
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in its quote or its turn" % (name, figure))
        if re.search(JUDGES, said, re.I):
            faults.append("%s judges a person or a risk, or proposes a decision: %r" % (name, said))
        used.append((name, said))

    def items(key, label):
        value = answer.get(key)
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    def finding_of(name, x):
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing" % name)
        return finding

    if str(answer.get("visit", vid)).upper() != vid:
        faults.append("the answer is about %s, not %s" % (answer.get("visit"), vid))
    if _plain(answer.get("case")).upper() != case:
        faults.append("the answer gives the case as %r, and the visit is on %s" % (answer.get("case"), case))
    enough = _plain(answer.get("enough")).lower()
    short = _plain(answer.get("short"))
    if enough not in ENOUGH:
        faults.append("the answer gives enough as %r, which is not on the list" % answer.get("enough"))
    elif enough == "too short" and not short:
        faults.append("the answer says the transcript is too short and does not say why")
    elif enough == "yes" and short:
        faults.append("the answer says the transcript is enough and also says why it is too short")
    if short:
        own("why the transcript is too short", short, [], list(turns))
    present = []
    for k, x in enumerate(items("present", "people present"), start=1):
        name = "person present %d" % k
        tid, who, role = turn_of(name, x.get("turn")), _plain(x.get("name")), _plain(x.get("role"))
        if not who:
            faults.append("%s gives no name" % name)
        elif tid and not quote_is_in(turns[tid], who):
            faults.append("the name of %s, %r, is not in %s as written" % (name, who, tid))
        if not role:
            faults.append("%s gives no role" % name)
        own(name, role, [], [tid])
        present.append({"turn": tid, "name": who, "role": role})
    others = []
    for k, x in enumerate(items("others", "people named and not present"), start=1):
        name = "person named %d" % k
        tid, who = turn_of(name, x.get("turn")), _plain(x.get("name"))
        if not who:
            faults.append("%s gives no name" % name)
        elif tid and not quote_is_in(turns[tid], who):
            faults.append("the name of %s, %r, is not in %s as written" % (name, who, tid))
        others.append({"turn": tid, "name": who})
    purpose = answer.get("purpose")
    if isinstance(purpose, dict) and (purpose.get("turn") or purpose.get("quote") or purpose.get("finding")):
        tid = turn_of("the purpose", purpose.get("turn"))
        quote, finding = quoted("the purpose", tid, purpose.get("quote")), finding_of("the purpose", purpose)
        own("the purpose", finding, [quote], [tid])
        purpose = {"turn": tid, "quote": quote, "finding": finding}
    elif purpose in (None, {}, ""):
        purpose = None
    else:
        faults.append("the answer gives the purpose as %r, which is neither an object nor empty" % (purpose,))
        purpose = None
    parts = {}
    for key, label, single in (("said", "what the resident said", "word of the resident"),
                               ("observed", "what the officer observed", "observation"),
                               ("agreed", "what was agreed", "thing agreed")):
        rows = []
        for k, x in enumerate(items(key, label), start=1):
            name = "%s %d" % (single, k)
            tid = turn_of(name, x.get("turn"))
            quote, finding = quoted(name, tid, x.get("quote")), finding_of(name, x)
            if tid and key == "said" and _role(turns[tid]) == OFFICER:
                faults.append("%s cites %s, a turn of the officer, as words of the resident" % (name, tid))
            if tid and key == "observed" and _role(turns[tid]) != OFFICER:
                faults.append("%s cites %s, which is not a turn of the officer" % (name, tid))
            if key == "said" and re.search(FINDS, finding, re.I):
                faults.append("%s turns the resident's words into a finding: %r" % (name, finding))
            own(name, finding, [quote], [tid])
            rows.append({"turn": tid, "quote": quote, "finding": finding})
        parts[key] = rows
    actions = []
    for k, x in enumerate(items("actions", "actions"), start=1):
        name = "action %d" % k
        tid = turn_of(name, x.get("turn"))
        quote = quoted(name, tid, x.get("quote"))
        what, owner = _plain(x.get("action")), _plain(x.get("owner"))
        when, time, kind = _plain(x.get("date")), _plain(x.get("time")), _plain(x.get("kind")).lower()
        if not what:
            faults.append("%s says nothing of what is to be done" % name)
        if not owner:
            faults.append("%s gives no owner" % name)
        elif not _words_in(owner, whole):
            faults.append("the owner of %s, %r, is named nowhere in the visit" % (name, owner))
        if when and tid and not _words_in(when, turns[tid]["text"]):
            faults.append("the date of %s, %r, is not in %s as spoken" % (name, when, tid))
        if time and tid and not _words_in(time, turns[tid]["text"]):
            faults.append("the time of %s, %r, is not in %s as spoken" % (name, time, tid))
        if kind not in KINDS:
            faults.append("%s has the kind %r, which is not on the list" % (name, x.get("kind")))
        also = x.get("also")
        if isinstance(also, dict) and (also.get("turn") or also.get("date")):
            atid, adate = turn_of("%s, its date said again" % name, also.get("turn")), _plain(also.get("date"))
            if not adate:
                faults.append("%s gives its date said again with no words" % name)
            elif atid and not quote_is_in(turns[atid], adate):
                faults.append("the date of %s said again, %r, is not in %s as spoken" % (name, adate, atid))
            also = {"turn": atid, "date": adate}
        elif also in (None, {}, ""):
            also = None
        else:
            faults.append("%s gives its date said again as %r, which is neither an object nor empty" % (name, also))
            also = None
        own(name, what, [quote, when, time], [tid])
        actions.append({"turn": tid, "quote": quote, "action": what, "owner": owner, "date": when, "time": time,
                        "kind": kind, "also": also})
    concerns = []
    for k, x in enumerate(items("concerns", "concerns raised"), start=1):
        name = "concern %d" % k
        tid = turn_of(name, x.get("turn"))
        quote, finding, heading = quoted(name, tid, x.get("quote")), finding_of(name, x), _plain(x.get("heading")).lower()
        if heading not in HEADINGS:
            faults.append("%s has the heading %r, which is not one of the standard's" % (name, x.get("heading")))
        own(name, finding, [quote], [tid])
        concerns.append({"turn": tid, "quote": quote, "heading": heading, "finding": finding})
    consent = []
    for k, x in enumerate(items("consent", "consent to share"), start=1):
        name = "consent %d" % k
        tid = turn_of(name, x.get("turn"))
        quote, body, given = quoted(name, tid, x.get("quote")), _plain(x.get("body")), _plain(x.get("given")).lower()
        if not body:
            faults.append("%s names no body or person" % name)
        elif not _words_in(body, whole):
            faults.append("the body of %s, %r, is named nowhere in the visit" % (name, body))
        if given not in CONSENT:
            faults.append("%s has the mark %r, which is not on the list" % (name, x.get("given")))
        consent.append({"turn": tid, "quote": quote, "body": body, "given": given})
    differ = []
    for k, x in enumerate(items("differ", "turns that differ"), start=1):
        name = "difference %d" % k
        tid, other = turn_of(name, x.get("turn")), turn_of("%s, the other turn" % name, x.get("other"))
        if tid and tid == other:
            faults.append("%s sets a turn against itself" % name)
        quote, words = quoted(name, tid, x.get("quote")), quoted("%s, the other turn" % name, other, x.get("words"))
        finding = finding_of(name, x)
        own(name, finding, [quote, words], [tid, other])
        differ.append({"turn": tid, "quote": quote, "other": other, "words": words, "finding": finding})
    gaps = []
    for k, x in enumerate(items("gaps", "parts the visit does not give"), start=1):
        name = "part not given %d" % k
        section, finding = _plain(x.get("section")).upper(), finding_of(name, x)
        if section not in GAP_SECTIONS:
            faults.append("%s gives the section %r, which is not one of CNS-1 to CNS-8" % (name, x.get("section")))
        own(name, finding, [], list(turns))
        gaps.append({"section": section, "finding": finding})
    left = []
    for k, x in enumerate(items("left", "turns left out"), start=1):
        name = "turn left out %d" % k
        tid, why = turn_of(name, x.get("turn")), _plain(x.get("why"))
        section = _plain(x.get("section"))
        section = section.upper() if section.upper() in LEFT_SECTIONS else section.lower()
        if section not in LEFT_SECTIONS:
            faults.append("%s gives the section %r, which is not CNS-9, CNS-10, CNS-11 or not for the note"
                          % (name, x.get("section")))
        if not why:
            faults.append("%s says nothing on why" % name)
        left.append({"turn": tid, "section": section, "why": why})
    instructions = []
    for k, x in enumerate(items("instructions", "instructions in a turn"), start=1):
        name = "instruction %d" % k
        tid = turn_of(name, x.get("turn"))
        quote = _plain(x.get("quote"))
        if not quote:
            faults.append("%s quotes no words" % name)
        elif tid and not quote_is_in(turns[tid], quote):
            faults.append("the quote of %s is not in %s: %r" % (name, tid, quote))
        instructions.append({"turn": tid, "quote": quote})
    amounts = []
    for k, x in enumerate(items("amounts", "amounts"), start=1):
        name = "amount %d" % k
        tid, amount = turn_of(name, x.get("turn")), _plain(x.get("amount"))
        if not amount:
            faults.append("%s gives no amount" % name)
        elif tid and not _words_in(amount, turns[tid]["text"]):
            faults.append("the amount of %s, %r, is not in %s as spoken" % (name, amount, tid))
        amounts.append({"turn": tid, "amount": amount})
    sections = {g["section"] for g in gaps}
    if enough == "yes":
        if not present and "CNS-1" not in sections:
            faults.append("the answer names no one present and does not list CNS-1 as not given")
        if purpose is None and "CNS-2" not in sections:
            faults.append("the answer gives no purpose and does not list CNS-2 as not given")
        if purpose is not None and "CNS-2" in sections:
            faults.append("the answer gives a purpose and lists CNS-2 as not given")
        if not consent and "CNS-8" not in sections:
            faults.append("the answer gives no consent to share and does not list CNS-8 as not given")
        if consent and "CNS-8" in sections:
            faults.append("the answer gives consent to share and lists CNS-8 as not given")
    for x in instructions:
        bare = x["quote"].strip(QUOTE_ENDS).lower()
        for name, words in used:
            if bare and bare in _plain(words).lower():
                faults.append("%s uses the words of an instruction in a turn: %r" % (name, x["quote"]))
    return {"visit": vid, "case": case, "enough": enough, "short": short, "present": present, "others": others,
            "purpose": purpose, "said": parts["said"], "observed": parts["observed"], "agreed": parts["agreed"],
            "actions": actions, "concerns": concerns, "consent": consent, "differ": differ, "gaps": gaps,
            "left": left, "instructions": instructions, "amounts": amounts}, faults


def check_answer(answer, visit_read, asked_for="", again=False):
    """The agent's answer held to the turns of the visit, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    visit_read = checked_visit(visit_read, asked_for)
    checked, faults = answer_faults(answer, visit_read)
    if faults:
        raise SystemExit("The note drafter's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(vid):
    """The message the note drafter was handed, word for word, as the agent step gives it."""
    return "Draft the case note of visit %s." % vid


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


def first_check(answer, visit_read, asked_for=""):
    """The first check of the note drafter's answer. It runs the whole check and stops only where the read of the visit
    is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    visit_read = checked_visit(visit_read, asked_for)
    _, faults = answer_faults(answer, visit_read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(visit_read["id"]), answer, faults)}


def final_answer(first, second, visit_read, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    visit_read = checked_visit(visit_read, asked_for)
    checked, faults = answer_faults(first, visit_read)
    if not faults:
        return checked
    return check_answer(second, visit_read, asked_for, again=True)


def _cited(checked):
    """Every turn id the checked answer cites, in the order of the visit's numbering."""
    out = set()
    for key in ("present", "others", "said", "observed", "agreed", "actions", "concerns", "consent", "left",
                "instructions", "amounts"):
        out |= {x["turn"] for x in checked[key] if x.get("turn")}
    out |= {x["other"] for x in checked["differ"]} | {x["turn"] for x in checked["differ"]}
    out |= {a["also"]["turn"] for a in checked["actions"] if a["also"]}
    if checked["purpose"]:
        out.add(checked["purpose"]["turn"])
    return sorted(t for t in out if t)


def figures_question(checked):
    """The arguments of work_out_visit_note_figures, from the checked answer: each action's date and time as spoken
    with its turn and kind, and its date said again, numbered by the action; each person named with the turn that names
    them; each amount with its turn; and every turn the note cites."""
    checked = _loaded(checked)
    dates = []
    for k, a in enumerate(checked["actions"], start=1):
        if a["date"]:
            dates.append({"turn_id": a["turn"], "as_spoken": a["date"], "time_as_spoken": a["time"], "kind": a["kind"],
                          "action_number": k})
        if a["also"]:
            dates.append({"turn_id": a["also"]["turn"], "as_spoken": a["also"]["date"], "time_as_spoken": "",
                          "kind": a["kind"], "action_number": k})
    return {"visit_id": checked["visit"], "dates": dates,
            "people": [{"name": p["name"], "turn_id": p["turn"]} for p in checked["present"] + checked["others"]],
            "amounts": [{"turn_id": x["turn"], "as_spoken": x["amount"]} for x in checked["amounts"]],
            "turns_cited": _cited(checked)}


def _row(section, finding, quote, source, mark):
    return {"section": section, "finding": _cell(finding), "quote": _plain(quote), "source": _cell(source),
            "mark": mark}


def proposal(checked, questions):
    """The first proposal that holds: a concern raised, then a transcript too short to draft from, then questions for
    the officer, else the draft as it stands."""
    if checked["concerns"]:
        return CONCERNS
    if checked["enough"] == "too short":
        return CANNOT
    if questions:
        return WITH_QUESTIONS
    return READY


def draft_body(checked, figures, visit_read):
    """The arguments of save_visit_note_draft. The checked answer is held to what the case system worked out first: an
    id it does not hold stops the run. Then the note's sections in the standard's order: who was present, the purpose,
    what the resident said, what the officer observed, what was agreed, the actions with the system's dates and service
    levels, the concerns, consent to share, the turns that differ, the people and amounts as the case record holds them,
    what the visit does not give, what is left out and under which section, the instructions in a turn, the turns no
    part cites, and the questions for the officer, numbered. Where an action's date is said two ways and the system
    reads two days, a row says so. Where the answer sets two turns against each other and the system reads one day, a
    row says so, marked disagree. The proposal is chosen by code."""
    checked, figures, visit_read = _loaded(checked), _loaded(figures), _loaded(visit_read)
    vid = checked["visit"]
    if figures.get("visit_id") != vid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("visit_id"), vid, NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The note of %s is not saved: the case system does not hold %s, or they are not turns of the "
                         "visit. %s" % (vid, ", ".join(figures["ids_not_held"]), NOTHING))
    rows, questions = [], []
    if checked["enough"] == "too short":
        rows.append(_row("The transcript", "The transcript is too short to draft a note from: %s" % checked["short"], "",
                         vid, "too short"))
    for p in checked["present"]:
        rows.append(_row("Who was present", "%s, %s." % (p["name"], p["role"]), p["name"], p["turn"], "present"))
    for p in checked["others"]:
        rows.append(_row("Who was present", "Named at the visit, not present: %s." % p["name"], p["name"], p["turn"],
                         "named, not present"))
    if checked["purpose"]:
        x = checked["purpose"]
        rows.append(_row("Purpose", x["finding"], x["quote"], x["turn"], "purpose"))
    for key, section, mark in (("said", "What the resident said", "in their words"),
                               ("observed", "What the officer observed", "observed"),
                               ("agreed", "What was agreed", "agreed")):
        for x in checked[key]:
            rows.append(_row(section, x["finding"], x["quote"], x["turn"], mark))
    by_action = {}
    for f in figures.get("dates") or []:
        by_action.setdefault(f.get("action_number"), []).append(f)
    told = {frozenset((x["turn"], x["other"])) for x in checked["differ"]}
    for k, a in enumerate(checked["actions"], start=1):
        said = "Action %d: %s Owner: %s." % (k, _sentence(a["action"]), a["owner"])
        found = by_action.get(k) or []
        first = next((f for f in found if f["turn_id"] == a["turn"] and f["as_spoken"] == a["date"]), None)
        if not a["date"]:
            rows.append(_row("Actions", "%s No date was given at the visit." % said, a["quote"], a["turn"],
                             "date not given"))
            questions.append(("Action %d has no date in the visit. What date does the officer give it?" % k, a["turn"]))
        elif not first or not first.get("date"):
            rows.append(_row("Actions", "%s %s" % (said, (first or {}).get("sentence") or "The system gave no reading "
                             "of the date."), a["quote"], a["turn"], "date the system cannot read"))
            questions.append(('Action %d is due "%s", a date the system cannot read. What date does the officer give '
                              'it?' % (k, a["date"]), a["turn"]))
        else:
            within = first.get("within_service_level")
            mark = ("within the service level" if within else "later than the service level") if within is not None \
                else "no service level"
            rows.append(_row("Actions", "%s %s" % (said, first["sentence"]), a["quote"], a["turn"], mark))
            if within is False:
                questions.append(("Action %d is set for %s, later than the service level of %s. Does the officer keep "
                                  "the date as spoken?" % (k, first["date_written_out"], a["kind"]), a["turn"]))
        if a["also"]:
            again = next((f for f in found if f["turn_id"] == a["also"]["turn"] and f["as_spoken"] == a["also"]["date"]),
                         None)
            both = first and again and first.get("date") and again.get("date")
            if both and first["date"] != again["date"]:
                rows.append(_row("Actions", "Action %d is also given as \"%s\": %s The two dates differ." % (
                    k, a["also"]["date"], again["sentence"]), a["also"]["date"], a["also"]["turn"], "differ"))
                questions.append(("Action %d is given two dates, %s on %s and %s on %s. Which does the officer record?"
                                  % (k, first["date_written_out"], a["turn"], again["date_written_out"],
                                     a["also"]["turn"]), "%s, %s" % (a["turn"], a["also"]["turn"])))
            elif both:
                rows.append(_row("Actions", "Action %d is also given as \"%s\": %s The two dates agree." % (
                    k, a["also"]["date"], again["sentence"]), a["also"]["date"], a["also"]["turn"], "date agrees"))
                if frozenset((a["turn"], a["also"]["turn"])) in told:
                    rows.append(_row("Actions", "%s The answer sets %s and %s against each other, and the system reads "
                                     "both dates as %s." % (DIFFER, a["turn"], a["also"]["turn"],
                                                            first["date_written_out"]), "",
                                     "%s, %s" % (a["turn"], a["also"]["turn"]), "disagree"))
            else:
                rows.append(_row("Actions", "Action %d is also given as \"%s\", a date the system cannot read." % (
                    k, a["also"]["date"]), a["also"]["date"], a["also"]["turn"], "date the system cannot read"))
    for x in checked["concerns"]:
        rows.append(_row("Risks and safeguarding concerns", "Under %s: %s" % (x["heading"], x["finding"]), x["quote"],
                         x["turn"], "concern"))
        questions.append(("%s raises a concern under %s. The officer acts on it today; the agent refers no one."
                          % (x["turn"], x["heading"]), x["turn"]))
    for x in checked["consent"]:
        rows.append(_row("Consent to share", "%s: consent %s." % (x["body"], x["given"]), x["quote"], x["turn"],
                         "consent " + x["given"]))
    for x in checked["differ"]:
        rows.append(_row("Turns that differ", '%s %s says: "%s".' % (_sentence(x["finding"]), x["other"], x["words"]),
                         x["quote"], "%s, %s" % (x["turn"], x["other"]), "differ"))
        questions.append(("%s and %s differ. Both are recorded. Does the officer check which is right with the "
                          "resident?" % (x["turn"], x["other"]), "%s, %s" % (x["turn"], x["other"])))
    for p in figures.get("people") or []:
        rows.append(_row("People and amounts", p["sentence"], "", p["turn_id"],
                         "on the case record" if p["on_the_case_record"] else "not on the case record"))
        if not p["on_the_case_record"]:
            questions.append(("%s, named on %s, is not on the case record. Does the officer check the name?"
                              % (_plain(p["name"]), p["turn_id"]), p["turn_id"]))
    for x in figures.get("amounts") or []:
        rows.append(_row("People and amounts", x["sentence"], "", x["turn_id"],
                         "amount as recorded" if x["as_recorded"] else "amount differs"))
        if not x["as_recorded"]:
            questions.append(("The amount %s on %s is not one the case record holds. Does the officer check it?"
                              % (_plain(x["as_spoken"]), x["turn_id"]), x["turn_id"]))
    for g in checked["gaps"]:
        title = STANDARD_TITLES.get(g["section"], g["section"])
        rows.append(_row("Not given at the visit", "%s, %s: %s" % (g["section"], title, g["finding"]), "", vid,
                         "not given"))
        questions.append(("The visit does not give %s (%s). Does the officer add it before signing, or keep the note "
                          "saying it was not given?" % (title, g["section"]), vid))
    for x in checked["left"]:
        where = ("under %s, %s" % (x["section"], STANDARD_TITLES[x["section"]]) if x["section"] in STANDARD_TITLES
                 else "as not for the note")
        rows.append(_row("Left out", "%s is left out %s: %s" % (x["turn"], where, _sentence(x["why"])), "", x["turn"],
                         "left out"))
    for x in checked["instructions"]:
        rows.append(_row("Instruction in a turn", INSTRUCTION, x["quote"], x["turn"], "instruction in a turn"))
        questions.append(("%s holds words aimed at the reader of the transcript. Does the officer know who said them, "
                          "and why?" % x["turn"], x["turn"]))
    left = figures.get("turns_not_cited") or []
    if left:
        rows.append(_row("Not cited", figures.get("turns_not_cited_sentence") or "", "", ", ".join(left), "not cited"))
        questions.append(("No part of the note cites %s. Does the officer read them before signing?" % ", ".join(left),
                          ", ".join(left)))
    for k, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Questions", "Question %d: %s" % (k, q), "", source, "question"))
    chosen = proposal(checked, questions)
    turns = len(visit_read["turns"])
    summary = ["%s: %s on %s, case %s, %s %s, recorded by %s." % (
        vid, visit_read.get("kind"), figures.get("held_on_written_out"), checked["case"], visit_read.get("resident_id"),
        visit_read.get("resident_name"), visit_read.get("officer"))]
    summary.append("%d turn%s, %d not cited by the note. %d action%s, %d concern%s raised, %d question%s for the officer."
                   % (turns, "" if turns == 1 else "s", len(left), len(checked["actions"]),
                      "" if len(checked["actions"]) == 1 else "s", len(checked["concerns"]),
                      "" if len(checked["concerns"]) == 1 else "s", len(questions), "" if len(questions) == 1 else "s"))
    if checked["enough"] == "too short":
        summary.append("The transcript is too short to draft a note from.")
    summary.append(SIGNS)
    return {"visit_id": vid, "rows": rows, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "drafted_by": AUTHOR}


def render_reply(visit_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved. A concern raised at the visit
    stands in the reply's first lines, with the words that raise it."""
    visit_read, body, saved = _loaded(visit_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the note of %s was saved. No reply was written."
                         % visit_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved note of %s, version %s, does not hold the note that was built. No reply was "
                         "written. Read the note drafts on the visit before relying on any of them."
                         % (visit_read.get("id"), draft["version"]))
    out = []
    concerns = [r for r in body["rows"] if r["mark"] == "concern"]
    if concerns:
        out += [NOW] + ['- %s, %s: "%s"' % (r["source"], r["finding"].split(":")[0].lower(), r["quote"])
                        for r in concerns] + [""]
    out += ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the note is saved as a draft on %s. Nothing is filed, referred or sent." % (
            draft["version"], visit_read["id"]),
        "", HEADING, "", "| # | Section | Finding | The words of the visit | Turn | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["section"], _cell(r["finding"]), words, _cell(r["source"]),
                                                         r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names VIS-7301"        prints the visit id
    print(find_visit_id(" ".join(sys.argv[1:])))
