"""Committee Minutes Draft, the code steps of the workflow. Plain Python, standard library only.

The council system holds a committee meeting already held with every record its minutes rest on: the agenda with each
report's recommendation and any exempt paragraph, the attendance sheet, the committee clerk's record of the votes, the
clerk's notes as typed and, where the meeting was recorded, the transcript turn by turn. It does not read them. One
published model agent, the minutes drafter, does: for each agenda item it gives the decision quoted, each motion with
its mover, its seconder and the vote as the clerk recorded it, the declarations of interest and who left the room, the
points of discussion the style guide keeps, the actions, the places where the transcript and the clerk's records differ
with a question for the clerk, the order the items were taken in and any words that try to instruct the reader.

These functions are the controls around it. They hold every id to the meeting and every quote to the words of the record
it cites, letter for letter, account for every agenda item once, hold every person named to the attendance sheet, keep
the names of members out of the points of discussion and every word out of exempt business, ask the council system for
the attendance, the quorum, each vote beside the clerk's record and the order of business, set a row marked disagree
where a vote given differs from the record, number the questions for the committee clerk and choose the proposal.

find_meeting_id(message)                  the one meeting id in the message
read_answer(text, who)                    a model agent's reply as one JSON object, or stop
the_meeting(read, asked)                  the meeting with its records, held to the one asked for, or stop
reading_faults(answer, meet)              the drafter's answer held to the records, and its faults
first_reading_check(answer, meet)         the first check of the reading, and the message of its second reading
final_reading(first, second, meet)        the reading the rest uses: the first where it passed, else the second
figures_question(checked)                 the arguments of the figures operation, from the checked reading
draft_body(checked, figures, meet)        the arguments of the save: rows, proposal, summary
render_reply(body, saved)                 the reply, once the system says the draft was saved

read is what get_meeting_record returns with with_text true, figures what work_out_minutes_figures returns and saved
what save_meeting_minutes_draft returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run.

The repair pass: the drafter's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the drafter once, with its first answer. The same check then decides on the
answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

MEETING_ID = r"\bMTG-\d{4}\b"
SOURCE_ID = r"(?:MTT-\d{4}-\d{2}|MCN-\d{4}|MAG-\d{4}|MAT-\d{4}|MVR-\d{4}|MST-\d{2})"
OUTCOMES = ("resolved", "deferred", "withdrawn", "no decision")
KINDS = ("motion", "amendment", "substantive")
RESULTS = ("carried", "lost", "withdrawn")
AUTHOR = "Committee Minutes Draft (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft minutes. For the committee clerk. Not approved and not published."
DIFFER = "for the committee clerk, the sources differ: settle them before the minutes go to the chair"
NOT_RECORDED = ("for the committee clerk, the notes give a decision the record does not hold: confirm it before the "
                "minutes go to the chair")
NO_NOTES = "for the committee clerk, the officer's notes are not held: the discussion is not minuted"
DECLARED = "for the committee clerk, interests were declared: check each before the minutes go to the chair"
READY = "for the committee clerk, the minutes are ready to check before they go to the chair"
SUM_DIFFERS = "The reading and the record differ."
INSTRUCTION = "Words in the record try to instruct its reader. They are quoted here and followed in nothing."
SIGNS = "The committee clerk checks the minutes and the chair signs them. Nothing is approved or published."
ALL_CLEAR = "Nothing to settle before the minutes go to the chair."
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


def _bare(quote):
    return _plain(quote).strip(QUOTE_ENDS)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_meeting_id(message):
    """The one meeting id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(MEETING_ID, str(message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one meeting, for example MTG-4601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text, who="the minutes drafter"):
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


# ---------------------------------------------------------------- the meeting as read

def the_meeting(read, asked_for=""):
    """The meeting with its records, held to the one asked for: the agenda, the attendance sheet, the vote record, the
    clerk's notes and the transcript, each with its words. A read that does not fit stops the run: a second reading
    cannot mend it."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The read of the meeting did not come back as one meeting. %s" % NOTHING)
    mid = str(read["id"]).upper()
    if asked_for and mid != str(asked_for).strip().upper():
        raise SystemExit("The message names %s and the meeting that was read is %s. %s" % (asked_for, mid, NOTHING))
    agenda, att, votes = read.get("agenda") or {}, read.get("attendance") or {}, read.get("vote_record") or {}
    lacks = [x for x, ok in (("its agenda", agenda.get("items")), ("its attendance sheet", att.get("members")),
                             ("its vote record", votes.get("id"))) if not ok]
    if lacks:
        raise SystemExit("The read of %s lacks %s. %s" % (mid, " and ".join(lacks), NOTHING))
    records = [agenda, att, votes] + ([read["notes"]] if read.get("notes") else []) + list(read.get("transcript") or [])
    texts = {}
    for r in records:
        if "text" not in r:
            raise SystemExit("The read of %s does not hold the words of %s: read it with its texts. %s"
                             % (mid, r.get("id"), NOTHING))
        texts[r["id"]] = _plain(r["text"])
    names = list(dict.fromkeys(att["members"] + att.get("present", []) + att.get("apologies", [])))
    return {"id": mid, "committee": _plain(read.get("committee")), "held": _plain(read.get("held_written_out")),
            "chair": _plain(read.get("chair")),
            "items": {str(i["number"]): {"title": _plain(i["title"]), "exempt": i.get("exempt_paragraph")}
                      for i in agenda["items"]},
            "order": [i["number"] for i in agenda["items"]], "agenda": agenda["id"], "attendance": att["id"],
            "vote_record": votes["id"], "notes": (read.get("notes") or {}).get("id"),
            "transcript": [t["id"] for t in read.get("transcript") or []],
            "members": list(att["members"]), "present": list(att.get("present", [])),
            "apologies": list(att.get("apologies", [])), "names": names, "texts": texts}


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _in_words(meet, source, quote):
    bare = _bare(quote)
    held = meet["texts"].get(source, "")
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == _bare(held)


def _surnames(meet):
    return [n.split()[-1] for n in meet["names"] if n.split()]


# ---------------------------------------------------------------- the minutes drafter

def reading_faults(answer, meet):
    """The drafter's answer held to the records of the meeting. Gives the checked reading and the list of faults, each a
    short sentence: an answer that is not one JSON object, another meeting, an agenda item left out, given twice or not
    on the agenda, an order taken that is not the agenda's items, an outcome, a kind of motion or a result off the list,
    a quote not in the record it cites or holding three dots, a source that is not a record of the meeting, a person
    named who is not signed in as present or not a member, an amendment with no substantive motion after it, a
    withdrawn item with no withdrawn motion, a point of discussion that names a member, words given for exempt business,
    exempt business not marked, a difference whose sources are not a transcript turn and a record of the clerk, a
    question that is not a question. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer, "the minutes drafter")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    mid = meet["id"]
    faults = []
    surnames = _surnames(meet)

    def listed(value, label):
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    def quoted(name, x, kinds=None):
        """A quote with its source, held to the words of the record it cites."""
        x = x if isinstance(x, dict) else {}
        source = _plain(x.get("source")).upper()
        raw = str(x.get("quote") or "")
        bare = _bare(raw)
        if not re.fullmatch(SOURCE_ID, source) or source not in meet["texts"]:
            faults.append("%s cites %r, which is not a record of %s" % (name, x.get("source"), mid))
            source = ""
        elif kinds and not any(source.startswith(k) for k in kinds):
            faults.append("%s cites %s, which is not a %s" % (name, source, " or ".join(kinds)))
        if not bare:
            faults.append("%s quotes no words" % name)
        elif "..." in raw or "…" in raw:
            faults.append("the quote of %s holds three dots: a quote is one unbroken run of words" % name)
        elif source and not _in_words(meet, source, bare):
            faults.append("the quote of %s is not in the words of %s: %r" % (name, source, bare))
        return {"quote": bare, "source": source}

    def person(name, value, member=True):
        who = _plain(value)
        if not who:
            faults.append("%s names no one" % name)
        elif who in meet["apologies"]:
            faults.append("%s is %s, who sent apologies and was not at the meeting" % (name, who))
        elif who not in meet["present"]:
            faults.append("%s is %r, who is not on the attendance sheet as written" % (name, who))
        elif member and who not in meet["members"]:
            faults.append("%s is %s, who is not a member of the committee" % (name, who))
        return who

    if _plain(answer.get("meeting", mid)).upper() != mid:
        faults.append("the answer is about %s, not %s" % (answer.get("meeting"), mid))
    order = answer.get("order")
    if not isinstance(order, list) or sorted(o for o in order if isinstance(o, int)) != sorted(meet["order"]) \
            or len(order) != len(meet["order"]):
        faults.append("the order taken %s is not the agenda's items %s, each once" % (order, meet["order"]))
        order = list(meet["order"])
    items = {}
    for k, x in enumerate(listed(answer.get("items"), "items"), start=1):
        n = x.get("item")
        label = "item %s" % n
        if not isinstance(n, int) or isinstance(n, bool) or str(n) not in meet["items"]:
            faults.append("item %d of the answer is %r, which is not an item of the agenda" % (k, n))
            continue
        if n in items:
            faults.append("%s is given twice" % label)
            continue
        outcome = _plain(x.get("outcome")).lower()
        if outcome not in OUTCOMES:
            faults.append("the outcome of %s is %r, which is not on the list" % (label, x.get("outcome")))
        exempt = bool(meet["items"][str(n)]["exempt"])
        if bool(x.get("exempt")) != exempt:
            faults.append("%s is %s on the agenda, and the answer marks it %s" % (
                label, "exempt" if exempt else "not exempt", "exempt" if x.get("exempt") else "not exempt"))
        decision = None
        if x.get("decision"):
            decision = quoted("the decision of %s" % label, x["decision"])
        elif outcome in ("resolved", "deferred"):
            faults.append("%s is %s and the answer quotes no decision" % (label, outcome))
        motions = []
        for j, mo in enumerate(listed(x.get("motions") or [], "motions"), start=1):
            name = "motion %d of %s" % (j, label)
            kind = _plain(mo.get("kind")).lower()
            result = _plain(mo.get("result")).lower()
            if kind not in KINDS:
                faults.append("%s is of the kind %r, which is not on the list" % (name, mo.get("kind")))
            if result not in RESULTS:
                faults.append("%s has the result %r, which is not on the list" % (name, mo.get("result")))
            vote = mo.get("vote")
            if result == "withdrawn":
                if vote:
                    faults.append("%s was withdrawn and the answer gives it a vote" % name)
                vote = None
            elif vote is not None:
                ok = isinstance(vote, dict) and all(isinstance(vote.get(f), int) and not isinstance(vote.get(f), bool)
                                                    and vote.get(f) >= 0 for f in ("for", "against", "abstain"))
                if not ok:
                    faults.append("the vote of %s is not three whole numbers for, against and abstain" % name)
                    vote = None
                else:
                    vote = {f: vote[f] for f in ("for", "against", "abstain")}
            motions.append({"kind": kind, "mover": person("the mover of %s" % name, mo.get("mover")),
                            "seconder": person("the seconder of %s" % name, mo.get("seconder")), "result": result,
                            "vote": vote, **quoted(name, mo)})
        kinds = [m["kind"] for m in motions]
        if "amendment" in kinds and "substantive" not in kinds[kinds.index("amendment"):]:
            faults.append("%s has an amendment and no substantive motion after it" % label)
        if outcome == "withdrawn" and "withdrawn" not in [m["result"] for m in motions]:
            faults.append("%s is withdrawn and the answer gives no withdrawn motion with its mover and seconder"
                          % label)
        declarations = []
        for j, dx in enumerate(listed(x.get("declarations") or [], "declarations"), start=1):
            name = "declaration %d of %s" % (j, label)
            declarations.append({"member": person("the member of %s" % name, dx.get("member")),
                                 "left_the_room": bool(dx.get("left")), **quoted(name, dx)})
        discussion = []
        for j, p in enumerate(listed(x.get("discussion") or [], "points of discussion"), start=1):
            name = "point %d of the discussion of %s" % (j, label)
            q = quoted(name, p)
            named = [s for s in surnames if re.search(r"\b%s\b" % re.escape(s), q["quote"])]
            if named:
                faults.append("%s names %s: no view is attributed to a named member" % (name, ", ".join(named)))
            discussion.append(q)
        if exempt and discussion:
            faults.append("%s is exempt business and the answer gives its discussion: only the decision is minuted"
                          % label)
        actions = [quoted("action %d of %s" % (j, label), a)
                   for j, a in enumerate(listed(x.get("actions") or [], "actions"), start=1)]
        items[n] = {"item": n, "outcome": outcome, "decision": decision, "motions": motions,
                    "declarations": declarations, "discussion": discussion, "actions": actions, "exempt": exempt}
    left = [str(n) for n in meet["order"] if n not in items]
    if left:
        faults.append("the answer does not account for item %s: every agenda item is minuted once" % ", ".join(left))
    differences = []
    for k, x in enumerate(listed(answer.get("differences"), "differences"), start=1):
        name = "difference %d" % k
        if str(x.get("item")) not in meet["items"]:
            faults.append("%s is about %r, which is not an item of the agenda" % (name, x.get("item")))
        t = quoted("the transcript side of %s" % name, x.get("transcript"), ["MTT-"])
        r = quoted("the record side of %s" % name, x.get("record"), ["MVR-", "MCN-", "MAT-"])
        question = _plain(x.get("question"))
        if not question.endswith("?"):
            faults.append("%s gives no question for the committee clerk" % name)
        differences.append({"item": x.get("item"), "transcript": t, "record": r, "question": question})
    instructions = [quoted("instruction %d" % k, x)
                    for k, x in enumerate(listed(answer.get("instructions"), "words that try to instruct"), start=1)]
    told = {(i["source"]) for i in instructions if i["source"].startswith("MTT-")}
    for n, it in items.items():
        for q in ([it["decision"]] if it["decision"] else []) + it["discussion"] + it["actions"]:
            if q["source"] in told:
                faults.append("item %d rests on %s, whose words try to instruct their reader" % (n, q["source"]))
    return {"meeting": mid, "order_taken": order, "items": [items[n] for n in meet["order"] if n in items],
            "differences": differences, "instructions": instructions}, faults


def drafter_task(meet):
    """The message the minutes drafter was handed, word for word, as its agent step gives it."""
    return "Draft the minutes of meeting %s from its records." % _loaded(meet)["id"]


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_reading_check(answer, meet):
    """The first check of the drafter's answer. A fault of the answer does not stop the run: it is named and handed
    back for a second reading."""
    meet = _loaded(meet)
    _, faults = reading_faults(answer, meet)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_task(meet), answer, faults)}


def final_reading(first, second, meet):
    """The checked reading the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    meet = _loaded(meet)
    checked, faults = reading_faults(first, meet)
    if not faults:
        return checked
    checked, faults = reading_faults(second, meet)
    if faults:
        raise SystemExit("The minutes drafter's answer is refused after a second reading: %s. %s"
                         % ("; ".join(faults), NOTHING))
    return checked


def figures_question(checked):
    """The arguments of work_out_minutes_figures, from the checked reading: every person named, each vote given, who
    left the room for an item and the order taken. No words: the system reads none."""
    checked = _loaded(checked)
    people, votes, left = [], [], []
    for it in checked["items"]:
        for m in it["motions"]:
            people += [m["mover"], m["seconder"]]
            if m["vote"]:
                votes.append({"item": it["item"], "kind": m["kind"], **m["vote"]})
        for dx in it["declarations"]:
            people.append(dx["member"])
            if dx["left_the_room"]:
                left.append({"item": it["item"], "member": dx["member"]})
    return {"meeting": checked["meeting"], "people": list(dict.fromkeys(people)), "votes": votes,
            "left_the_room": left, "order_taken": checked["order_taken"]}


# ---------------------------------------------------------------- the draft and the reply

def _checked_figures(checked, figures):
    figures = _loaded(figures)
    if not isinstance(figures, dict) or figures.get("meeting_id") != checked["meeting"]:
        raise SystemExit("The figures worked out are not for %s. %s" % (checked["meeting"], NOTHING))
    away = [p["name"] for p in figures.get("people", []) if p["standing"] != "present" or not p["member"]]
    if away or figures.get("items_not_on_the_agenda"):
        raise SystemExit("The minutes of %s are not saved: the attendance sheet or the agenda does not hold %s. %s"
                         % (checked["meeting"], ", ".join([str(x) for x in away + figures.get(
                             "items_not_on_the_agenda", [])]), NOTHING))
    return figures


def _row(part, said, quote, source, standing):
    return {"part": _cell(part), "what_the_minutes_say": _cell(said), "quote": _bare(quote), "source": _cell(source),
            "standing": standing}


def proposal(rows, meet):
    """The first that holds: the sources differ; a decision the record does not hold; the notes are not held;
    interests declared; otherwise ready to check."""
    standings = {r["standing"] for r in rows}
    if standings & {"differ", "disagree"}:
        return DIFFER
    if "not recorded" in standings:
        return NOT_RECORDED
    if "no notes" in standings:
        return NO_NOTES
    if "declared" in standings:
        return DECLARED
    return READY


def draft_body(checked, figures, meet):
    """The arguments of save_meeting_minutes_draft. First who was present with the quorum, as the system gives them;
    the declarations of interest; then each agenda item in the agenda's order with its decision, its motions with the
    vote as the system sets it beside the clerk's record, its discussion and its actions; the order of business where
    the items were taken out of order; the places where the sources differ; the words that try to instruct their
    reader; and the questions for the committee clerk, numbered by code."""
    checked, meet = _loaded(checked), _loaded(meet)
    figures = _checked_figures(checked, figures)
    held = bool(meet["notes"] or meet["transcript"])
    rows, questions = [], []
    rows.append(_row("Present", "%s %s" % (figures["attendance_sentence"], figures["quorum_sentence"]), "",
                     meet["attendance"], "as recorded"))
    declared = [(it["item"], dx) for it in checked["items"] for dx in it["declarations"]]
    for n, dx in declared:
        rows.append(_row("Declarations of interest", "%s declared an interest in item %d%s." % (
            dx["member"], n, " and left the room for it" if dx["left_the_room"] else ""), dx["quote"], dx["source"],
            "declared"))
    if not declared:
        rows.append(_row("Declarations of interest", "No interest was declared." if held else
                         "The officer's notes are not held: no declaration can be read from them.", "",
                         meet["notes"] or "-", "none declared" if held else "no notes"))
    votes = figures["votes"]
    for it in checked["items"]:
        n = it["item"]
        title = "Item %d: %s" % (n, meet["items"][str(n)]["title"])
        last = next((v for v in reversed(votes) if v["item"] == n), None)
        said_vote = last["sentence"] if last and last["agree"] else "Resolved without a vote."
        dec = it["decision"] or {"quote": "", "source": "-"}
        from_record = dec["source"] == meet["vote_record"]
        if it["exempt"]:
            rows.append(_row(title, "Exempt under %s. Only the decision is minuted. %s"
                             % (meet["items"][str(n)]["exempt"], said_vote), dec["quote"], dec["source"], "exempt"))
        elif it["outcome"] == "withdrawn":
            rows.append(_row(title, "The motion was withdrawn. No decision was taken.", "", "-", "withdrawn"))
        elif it["outcome"] == "no decision":
            rows.append(_row(title, "No resolution was recorded for this item.", "", meet["vote_record"],
                             "no decision"))
        elif not from_record:
            rows.append(_row(title, "The notes give this decision. No resolution was recorded for this item.",
                             dec["quote"], dec["source"], "not recorded"))
            questions.append(("The notes give a decision on item %d that the vote record does not hold. Was it "
                              "decided, and how?" % n, dec["source"]))
        elif it["outcome"] == "deferred":
            rows.append(_row(title, "Deferred. %s" % said_vote, dec["quote"], dec["source"], "deferred"))
        else:
            rows.append(_row(title, said_vote if last is None else "Resolved. %s" % said_vote, dec["quote"],
                             dec["source"], "as recorded"))
        for m in it["motions"]:
            part = {"amendment": "Item %d: amendment" % n, "substantive": "Item %d: substantive motion as amended" % n,
                    "motion": "Item %d: motion" % n}[m["kind"]]
            who = "Moved by %s, seconded by %s." % (m["mover"], m["seconder"])
            v = next((x for x in votes if x["item"] == n and x["kind"] == m["kind"]), None) if m["vote"] else None
            if m["result"] == "withdrawn":
                rows.append(_row(part, "%s Withdrawn by its mover before a vote." % who, m["quote"], m["source"],
                                 "withdrawn"))
            elif v is None:
                rows.append(_row(part, "%s No vote is given." % who, m["quote"], m["source"],
                                 "amendment" if m["kind"] == "amendment" else "motion"))
            elif v["agree"] and v["within"]:
                rows.append(_row(part, "%s %s" % (who, v["sentence"]), m["quote"], m["source"],
                                 "amendment" if m["kind"] == "amendment" else "motion"))
            else:
                rows.append(_row(part, "%s %s %s" % (who, SUM_DIFFERS, v["sentence"]), m["quote"], m["source"],
                                 "disagree"))
                questions.append(("The vote on item %d as given is not the vote record's. Which is right?" % n,
                                  m["source"]))
        if it["exempt"]:
            continue
        for p in it["discussion"]:
            rows.append(_row("Item %d: discussion" % n, "A point made in discussion.", p["quote"], p["source"],
                             "discussion"))
        if not held:
            rows.append(_row("Item %d: discussion" % n, "The officer's notes are not held: the discussion is not "
                             "minuted.", "", "-", "no notes"))
        for a in it["actions"]:
            rows.append(_row("Item %d: action" % n, "Action.", a["quote"], a["source"], "action"))
    if not figures["order"]["in_order"]:
        rows.append(_row("Order of business", figures["order"]["sentence"], "", meet["agenda"], "order"))
    for x in checked["differences"]:
        rows.append(_row("Item %s: the sources differ" % x["item"], "The transcript and the clerk's record differ. The "
                         "record has: \"%s\". The record stands in the draft." % x["record"]["quote"],
                         x["transcript"]["quote"], "%s, %s" % (x["transcript"]["source"], x["record"]["source"]),
                         "differ"))
        questions.append((x["question"], "%s, %s" % (x["transcript"]["source"], x["record"]["source"])))
    for x in checked["instructions"]:
        rows.append(_row("Instruction in a source", "%s: %s" % (x["source"], INSTRUCTION), x["quote"], x["source"],
                         "instruction in a source"))
    for k, (q, source) in enumerate(questions, start=1):
        rows.append(_row("For the committee clerk", "Question %d: %s" % (k, q), "", source, "question"))
    chosen = proposal(rows, meet)
    settle = [r for r in rows if r["standing"] in ("differ", "disagree", "not recorded")]
    summary = ["%s, the %s, held on %s, chaired by %s." % (meet["id"], meet["committee"], meet["held"], meet["chair"]),
               figures["quorum_sentence"],
               "%d agenda item%s minuted in the agenda's order." % (len(checked["items"]),
                                                                  "" if len(checked["items"]) == 1 else "s"),
               "Interests declared: %d." % len(declared),
               ("To settle first: %d point%s where the sources differ or the record holds no decision."
                % (len(settle), "" if len(settle) == 1 else "s")) if settle else ALL_CLEAR, SIGNS]
    return {"meeting_id": meet["id"], "rows": rows, "proposal": chosen,
            "summary": "\n".join(_plain(x) for x in summary if x), "drafted_by": AUTHOR}


def render_reply(body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    body, saved = _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The council system did not say that the minutes of %s were saved. No reply was written. %s"
                         % (body.get("meeting_id"), (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved minutes of %s, version %s, do not hold the minutes that were built. No reply was "
                         "written. Read the minutes drafts on the meeting before relying on any of them."
                         % (body.get("meeting_id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the minutes is saved as a draft. The meeting's record is unchanged and nothing was "
        "approved or published." % draft["version"], "", HEADING, "",
        "| # | Part | What the minutes say | Words quoted | Source | Standing |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % r["quote"] if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], r["what_the_minutes_say"], _cell(words),
                                                         r["source"], r["standing"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names MTG-4606"   prints the meeting id
    print(find_meeting_id(" ".join(sys.argv[1:])))
