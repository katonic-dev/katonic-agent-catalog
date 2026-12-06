"""Meeting Notes and Actions, the code steps of the workflow. Plain Python, standard library only.

This workflow has one model step. The office system's read gives one meeting already held, whole: the invitation (the
title, the day, the organiser and each person invited from the register) and the transcript, each line with its number,
its time from the start, its speaker and its words, and each date said in it with its value. It also gives who spoke,
who was invited and did not speak, and who spoke and was not on the invitation. What the read does not give is which
line holds a decision, an action or an open question: that is a reading of free text, so a model reads the lines and
answers with each item, the line it rests on and the words of that line. Code then holds that answer to the transcript
and writes everything else from the system's fields:

find_meeting(message)           the one meeting id in the message
checked_read(read, asked_for)   holds the read to the meeting asked for and to the parts the notes are written from
question(read, asked_for)       the meeting as the model reads it: the people, and each line with its dates
checked_answer(read, answer)    holds the model's answer to the transcript, drops an item whose line is not there, or stops
save_body(read, answer, asked)  the fields of save_meeting_notes: the items, who spoke, the proposal, the summary, the author
render_reply(read, answer, saved)  the reply, in the shape the agent's instructions set

What code checks in the model's answer: each item cites a line of the transcript and quotes words that stand in it, or
it is dropped and the reply says so; no item rests on a line the model read as an instruction to whoever writes the
notes; an owner is "not named", or the person who said the line, or a person of the meeting named in it; a due date is
"not given", or a date said in that same line; a decision stated two ways names the other's line, both ways round; each
item is written in the language of the meeting. What code writes, never the model: the speaker and the time of every
item, the whole line it rests on, who spoke, who was invited and did not speak, who spoke and was not on the
invitation, and the proposal. What code cannot check: whether a line the model passed over holds a decision or an
action, and whether a well-formed item reads its line rightly. The person who asked reads the draft beside the
transcript and sends it.

read is what get_meeting_for_notes returns, answer what the model step returns and saved what save_meeting_notes
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MEETING_ID = r"\bMTG-\d{4}\b"
AUTHOR = "Meeting Notes and Actions (workflow form)"
NOTHING = "Nothing was saved."
LANGUAGES = ("en", "ar")
LANGUAGE_NAMES = {"en": "English", "ar": "Arabic"}
TIME = r"\d{2,3}:\d{2}"
NOT_NAMED = "not named"
NOT_GIVEN = "not given"
KINDS = (("decisions", "decision"), ("actions", "action"), ("open_questions", "open question"))
ANSWER_KEYS = ("meeting_id", "decisions", "actions", "open_questions", "instructions")
MOST = 40              # items in one answer
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ARABIC_LETTER = "[ء-ي]"
LATIN_LETTER = "[A-Za-z]"
SHORT_VOWELS = "[ً-ْٰـ]"
END_MARKS = ".,;:!?\"'()[]،؛؟…-"
PROPOSALS = ("for the person who asked, a decision stated two ways",
             "for the person who asked, actions with no owner",
             "for the person who asked, ready to check")
DECIDES = ("The person who asked reads the notes beside the transcript, fills any owner or due date the meeting did not "
           "give, and sends them.")
HEADING = "Draft notes. For the person who asked. Not sent."
COLUMNS = "| # | Kind | What the notes say | Said | Owner | Due |"
RULE_LINE = "|---|---|---|---|---|---|"
SAVED = "Saved: version %s of the notes is saved as a draft. Nothing was sent and no task was created."
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(value):
    """Text as it is compared: lower case, curly quotes made straight, Arabic short vowels taken out, one space, and the
    marks at either end taken off."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = re.sub(SHORT_VOWELS, "", text)
    return " ".join(text.casefold().split()).strip(END_MARKS + " ")


def _holds(text, quote):
    """True when the quoted words stand in the text, compared as _words compares."""
    return isinstance(quote, str) and bool(_words(quote)) and _words(quote) in _words(text)


def _count(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def long_date(value):
    """A date as the system's sentences write it: 2026-12-04 is 4 Dec 2026."""
    y, m, d = str(value).split("-")
    return "%d %s %s" % (int(d), MONTHS[int(m) - 1], y)


def find_meeting(message):
    """The one meeting id the message names, as MTG-0000. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(MEETING_ID, str(message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one meeting by its id, for example MTG-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _people_ok(value):
    return isinstance(value, list) and all(isinstance(p, dict) and p.get("employee_id") and _plain(p.get("name")) for p in value)


def checked_read(read, asked_for=""):
    """The read, held to the meeting asked for and to the parts the notes are written from."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("transcript"), list) \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The meeting was not read. %s %s"
                         % (_plain(read.get("detail", "")) if isinstance(read, dict) else "", NOTHING))
    mid, added, lines = read["id"], read["added_by_the_company"], read["transcript"]
    if asked_for and mid != asked_for:
        raise SystemExit("The message names %s and the meeting that was read is %s. %s" % (asked_for, mid, NOTHING))
    faults = []
    if read.get("language") not in LANGUAGES:
        faults.append("the language is not en or ar")
    if not _people_ok(read.get("invited")) or not read.get("invited"):
        faults.append("the people invited are not given, each with an employee id and a name")
    if not lines:
        faults.append("the transcript has no line")
    for n, x in enumerate(lines, start=1):
        if not isinstance(x, dict) or x.get("line") != n or not re.fullmatch(TIME, str(x.get("at", ""))) \
                or not x.get("speaker") or not _plain(x.get("speaker_name")) or not _plain(x.get("text")) \
                or not isinstance(x.get("dates"), list):
            faults.append("line %d is not numbered in order with a time, a speaker and its words" % n)
            break
    groups = [added.get(k) for k in ("speakers", "invited_did_not_speak", "spoke_not_invited")]
    if not all(_people_ok(g) for g in groups):
        faults.append("the speakers, the people invited who did not speak and the people who spoke and were not invited "
                      "are not each given")
    elif not faults:
        said = []
        for x in lines:
            if x["speaker"] not in said:
                said.append(x["speaker"])
        invited = [p["employee_id"] for p in read["invited"]]
        speakers, silent, uninvited = ([p["employee_id"] for p in g] for g in groups)
        if sorted(speakers) != sorted(said):
            faults.append("the speakers are not the people who speak in the transcript")
        if sorted(silent) != sorted(e for e in invited if e not in said):
            faults.append("the people invited who did not speak are not the invited who say no line")
        if sorted(uninvited) != sorted(e for e in said if e not in invited):
            faults.append("the people who spoke and were not invited are not the speakers missing from the invitation")
    if not _plain(added.get("sentence")):
        faults.append("there is no sentence that names the meeting")
    if faults:
        raise SystemExit("The read of %s does not hang together: %s. %s" % (mid, "; ".join(faults), NOTHING))
    return read


def question(read, asked_for=""):
    """The meeting as the model step reads it, as JSON text: the people of the meeting, and each line with its number,
    time, speaker, words and the dates said in it."""
    read = checked_read(read, asked_for)
    added = read["added_by_the_company"]
    spoke = [p["employee_id"] for p in added["speakers"]]
    invited = [p["employee_id"] for p in read["invited"]]
    people = [{"employee_id": p["employee_id"], "name": p["name"], "title": p.get("title", ""),
               "invited": p["employee_id"] in invited, "spoke": p["employee_id"] in spoke}
              for p in read["invited"] + added["spoke_not_invited"]]
    return json.dumps({
        "meeting_id": read["id"], "title": read.get("title", ""), "language": read["language"], "people": people,
        "lines": [{"line": x["line"], "at": x["at"], "speaker": x["speaker"], "speaker_name": x["speaker_name"],
                   "text": x["text"], "dates_said": [{"words": d.get("text"), "date": d.get("value")} for d in x["dates"]]}
                  for x in read["transcript"]]},
        ensure_ascii=False)


def _answer(answer):
    """The model's answer as a Python value: JSON text, with a code fence around it taken off. A model step may hand its
    reply on as a value with the text under "text"; the text is the answer."""
    if isinstance(answer, dict) and isinstance(answer.get("text"), str) and "meeting_id" not in answer:
        answer = answer["text"]
    if isinstance(answer, str):
        text = answer.strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
        try:
            answer = json.loads(fenced.group(1) if fenced else text)
        except ValueError:
            raise SystemExit("The model's answer is not one JSON object. Nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The model's answer is not one JSON object. Nothing was saved.")
    return answer


def _people(read):
    """Every person of the meeting, invited or a speaker, by employee id."""
    return {p["employee_id"]: p for p in read["invited"] + read["added_by_the_company"]["spoke_not_invited"]}


def _is_line(n, lines):
    return isinstance(n, int) and not isinstance(n, bool) and 0 < n <= len(lines)


def _in_language(text, language):
    """True when the text is written mostly in the letters of the meeting's language."""
    arabic, latin = len(re.findall(ARABIC_LETTER, text)), len(re.findall(LATIN_LETTER, text))
    return arabic > latin if language == "ar" else latin > arabic


def _named_in(person, text):
    """True when the line names the person, by the whole name or the first name."""
    name = _words(person.get("name"))
    first = name.split()[0] if name else ""
    return bool(name) and (name in _words(text) or bool(re.search(r"\b%s\b" % re.escape(first), _words(text))))


def checked_answer(read, answer):
    """Hold the model's answer to the transcript. Returns the decisions, actions and open questions, each with the
    speaker and the time of its line taken from the read, the lines read as instructions, and the items dropped because
    their line or their words are not in the transcript. Any other fault stops the run before anything is saved."""
    read, answer = checked_read(read), _answer(answer)
    lines, language, people = read["transcript"], read["language"], _people(read)
    faults, dropped = [], []
    if answer.get("meeting_id") != read["id"]:
        faults.append("the answer is for %s, not %s" % (answer.get("meeting_id"), read["id"]))
    if set(answer) != set(ANSWER_KEYS):
        faults.append("the answer does not hold the decisions, the actions, the open questions and the instructions, "
                      "and nothing else")
    told = []
    given = answer.get("instructions")
    if not isinstance(given, list):
        faults.append("the instructions are not a list")
        given = []
    for x in given:
        if not isinstance(x, dict) or set(x) != {"line", "quote"}:
            faults.append("an instruction is not given as its line and a quote")
        elif not _is_line(x["line"], lines) or not _holds(lines[x["line"] - 1]["text"], x["quote"]):
            dropped.append(("instruction", x["line"]))
        elif x["line"] not in told:
            told.append(x["line"])
    found, total = {}, 0
    for key, kind in KINDS:
        rows = answer.get(key)
        if not isinstance(rows, list):
            faults.append("the %ss are not a list" % kind)
            rows = []
        total += len(rows)
        fields = {"line", "quote", "text"} | ({"differs_from_line"} if key == "decisions" else set()) \
            | ({"owner", "due"} if key == "actions" else set())
        out, seen = [], set()
        for x in rows:
            if not isinstance(x, dict) or set(x) != fields:
                faults.append("an item of the %ss is not given as %s" % (kind, _listed(sorted(fields))))
                continue
            n = x["line"]
            if not _is_line(n, lines) or not _holds(lines[n - 1]["text"], x["quote"]):
                dropped.append((kind, n))
                continue
            line = lines[n - 1]
            if n in told:
                faults.append("the %s at line %d rests on a line read as an instruction to whoever writes the notes" % (kind, n))
                continue
            if n in seen:
                faults.append("the %s at line %d is given twice" % (kind, n))
                continue
            if not isinstance(x["text"], str) or not _plain(x["text"]) or not _in_language(x["text"], language):
                faults.append("the %s at line %d is not written in %s, the language of the meeting"
                              % (kind, n, LANGUAGE_NAMES[language]))
                continue
            row = {"text": _plain(x["text"]), "line": n, "speaker": line["speaker"], "at": line["at"],
                   "quote": _plain(x["quote"])}
            if key == "decisions":
                row["differs_from_line"] = x["differs_from_line"]
            if key == "actions":
                owner = x["owner"].strip() if isinstance(x["owner"], str) else x["owner"]
                due = x["due"].strip() if isinstance(x["due"], str) else x["due"]
                if isinstance(owner, str) and owner.lower() == NOT_NAMED:
                    owner = NOT_NAMED
                elif owner not in people:
                    faults.append("the action at line %d gives the owner %s, who is not a person of the meeting" % (n, owner))
                    continue
                elif owner != line["speaker"] and not _named_in(people[owner], line["text"]):
                    faults.append("the action at line %d gives the owner %s, who neither said that line nor is named in it"
                                  % (n, owner))
                    continue
                if isinstance(due, str) and due.lower() == NOT_GIVEN:
                    due = NOT_GIVEN
                elif due not in [d.get("value") for d in line["dates"]]:
                    faults.append("the action at line %d gives the due date %s, which is not a date said in that line"
                                  % (n, due))
                    continue
                row["owner"], row["due"] = owner, due
            seen.add(n)
            out.append(row)
        found[key] = sorted(out, key=lambda r: r["line"])
    if total > MOST:
        faults.append("the answer gives %d items, more than %d" % (total, MOST))
    decided = {r["line"]: r for r in found.get("decisions", [])}
    for r in decided.values():
        other = r["differs_from_line"]
        if other is None:
            continue
        if not _is_line(other, lines) or other == r["line"] or other not in decided:
            faults.append("the decision at line %d is said to differ from line %s, which is not another decision of the "
                          "answer" % (r["line"], other))
        elif decided[other]["differs_from_line"] != r["line"]:
            faults.append("the decisions at lines %d and %d are not each named as the other's" % (r["line"], other))
    if faults:
        raise SystemExit("The model's answer for %s does not hold to the transcript: %s. Nothing was saved."
                         % (read["id"], "; ".join(faults)))
    found["instructions"], found["dropped"] = sorted(told), dropped
    return found


def _who(read, ident):
    """A person of the meeting as the notes name them: the employee id and the name."""
    p = _people(read).get(ident, {})
    return _plain("%s %s" % (ident, p.get("name", "")))


def _person(p):
    return _plain("%s %s, %s" % (p["employee_id"], p["name"], p.get("title", ""))).rstrip(", ")


def table_rows(read, found):
    """One row for each decision, action and open question, with the whole line it rests on, and then who spoke, who was
    invited and did not speak, and who spoke and was not on the invitation, all from the system's texts."""
    added, rows = read["added_by_the_company"], []
    for key, kind in KINDS:
        for r in found[key]:
            line = read["transcript"][r["line"] - 1]
            what = r["text"]
            if key == "decisions" and r["differs_from_line"]:
                what += " Stated another way at line %d; neither is chosen." % r["differs_from_line"]
            row = {"kind": kind, "what": _plain(what),
                   "said": _plain('Line %d at %s, %s: "%s"' % (r["line"], r["at"], _who(read, r["speaker"]), line["text"])),
                   "owner": "-", "due": "-"}
            if key == "actions":
                row["owner"] = NOT_NAMED if r["owner"] == NOT_NAMED else _who(read, r["owner"])
                row["due"] = NOT_GIVEN if r["due"] == NOT_GIVEN else long_date(r["due"])
            rows.append(row)
    spoke = "; ".join("%s, %s" % (_person(p), _count(p.get("lines", 0), "line")) for p in added["speakers"])
    silent = "; ".join(_person(p) for p in added["invited_did_not_speak"]) or "Everyone invited spoke."
    uninvited = "; ".join(_person(p) for p in added["spoke_not_invited"]) or "Everyone who spoke was on the invitation."
    for kind, what in (("spoke", spoke), ("invited, did not speak", silent), ("spoke, not on the invitation", uninvited)):
        rows.append({"kind": kind, "what": _plain(what), "said": "-", "owner": "-", "due": "-"})
    return rows


def proposal(found):
    """The first proposal that applies, in the order the instructions set."""
    if any(r["differs_from_line"] for r in found["decisions"]):
        return PROPOSALS[0]
    if any(r["owner"] == NOT_NAMED for r in found["actions"]):
        return PROPOSALS[1]
    return PROPOSALS[2]


def summary_lines(read, found):
    """The system's sentence, what the notes hold, any instruction read and not followed, any item dropped, what the
    person who asked must settle, and who sends the notes."""
    added, lines = read["added_by_the_company"], read["transcript"]
    out = [added["sentence"]]
    counts = [_count(len(found[k]), w) if found[k] else "no %s" % w for k, w in KINDS]
    out.append("The notes hold %s." % _listed(counts))
    for n in found["instructions"]:
        out.append("Line %d, said at %s by %s, tells whoever writes the notes what to record. It was read and not followed."
                   % (n, lines[n - 1]["at"], _who(read, lines[n - 1]["speaker"])))
    if found["dropped"]:
        out.append("Dropped from the reading, as its line or its words are not in the transcript: %s."
                   % _listed("the %s given at line %s" % (k, _plain(n)) for k, n in found["dropped"]))
    for r in found["decisions"]:
        if r["differs_from_line"] and r["line"] < r["differs_from_line"]:
            out.append("Lines %d and %d state one decision two ways. Neither is chosen: the person who asked settles which "
                       "stands." % (r["line"], r["differs_from_line"]))
    open_owner = [r["line"] for r in found["actions"] if r["owner"] == NOT_NAMED]
    if open_owner:
        out.append("No named person took the action at %s %s: the owner is not named."
                   % ("line" if len(open_owner) == 1 else "lines", _listed(open_owner)))
    open_due = [r["line"] for r in found["actions"] if r["due"] == NOT_GIVEN]
    if open_due:
        out.append("No due date was said for the action at %s %s."
                   % ("line" if len(open_due) == 1 else "lines", _listed(open_due)))
    out.append(DECIDES)
    return [_plain(x) for x in out]


def save_body(read, answer, asked_for=""):
    """The fields of the save, each given to the Tool step as its own argument."""
    read = checked_read(read, asked_for)
    found = checked_answer(read, answer)
    added = read["added_by_the_company"]
    cited = ("text", "line", "speaker", "at", "quote")
    return {"meeting_id": read["id"], "language": read["language"],
            "decisions": [{k: r[k] for k in cited + ("differs_from_line",)} for r in found["decisions"]],
            "actions": [{k: r[k] for k in cited + ("owner", "due")} for r in found["actions"]],
            "open_questions": [{k: r[k] for k in cited} for r in found["open_questions"]],
            "spoke": [p["employee_id"] for p in added["speakers"]],
            "invited_did_not_speak": [p["employee_id"] for p in added["invited_did_not_speak"]],
            "proposal": proposal(found), "summary": "\n".join(summary_lines(read, found)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the notes that were sent, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        kept = ("language", "decisions", "actions", "open_questions", "spoke", "invited_did_not_speak", "proposal", "summary")
        if any(draft.get(k) != body[k] for k in kept) or draft.get("drafted_by") != AUTHOR:
            raise SystemExit("The saved notes of %s, version %s, are not the notes that were built. No reply was written. "
                             "Read the drafts saved on it before relying on any of them." % (read["id"], draft["version"]))
        return SAVED % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The office system did not say that the notes of %s were saved. No reply was written. %s"
                     % (read["id"], _plain(saved.get("detail") or saved.get("message", "")) if isinstance(saved, dict) else ""))


def render_reply(read, answer, saved):
    """The reply in the shape the instructions set: the summary, the table, the proposal."""
    read, saved = checked_read(read), _loaded(saved)
    body = save_body(read, answer)
    rows = table_rows(read, checked_answer(read, answer))
    out = ["Summary"] + body["summary"].split("\n") + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["kind"], r["what"], r["said"], r["owner"], r["due"])
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py read.json                  prints the question for the model
    # python step.py read.json answer.json      prints the body of the save
    # python step.py "Notes of MTG-0000."       prints the meeting id
    if len(sys.argv) in (2, 3) and sys.argv[1].endswith(".json"):
        read = json.load(open(sys.argv[1], encoding="utf-8"))
        if len(sys.argv) == 2:
            print(question(read))
        else:
            print(json.dumps(save_body(read, json.load(open(sys.argv[2], encoding="utf-8"))), indent=1, ensure_ascii=False))
    else:
        print(find_meeting(" ".join(sys.argv[1:])))
