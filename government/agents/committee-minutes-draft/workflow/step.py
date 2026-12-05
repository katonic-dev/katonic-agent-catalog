"""Committee Minutes Draft, the code steps of the workflow. Plain Python, standard library only.

The authority's council system holds a committee meeting already held: the attendance, the agenda in order with each
resolution as the committee clerk recorded it and the vote, or none recorded, and the officer's notes of the discussion as
typed. What it cannot do is read the notes: which sentence is about which item, and which declares an interest or gives a
decision. That is the one model step. Code holds the model's answer to the notes (every sentence in the notes, every item
on the agenda, a sentence that starts with an item's number given to that item, a declaration that holds the word
interest and names a member present, and every sentence that declares an interest marked as one), prints each whole
sentence, takes every resolution from the clerk's record and never from the notes, and writes every row, the proposal and
every line of the summary.

find_meeting_id(message)                 the one meeting id in the message
checked_read(case, asked_for)            holds the read to the meeting asked for, or stops
question(case)                           the question for the model: the agenda, the members present and the notes, as JSON text
parse_answer(answer)                     the model's answer as a dict
check_answer(case, answer)               holds the answer to the notes, or stops; gives each sentence with its item and kind
minutes_rows(case, checked)              the rows of the table: Present, Declarations of interest, then each item
proposal(case, checked)                  the one proposal, by the first rule of the instructions that holds
save_body(case, checked)                 the arguments of save_minutes_draft
render_reply(case, checked, saved)       the reply, in the shape the agent's instructions set

case is what get_meeting_for_minutes returns, answer what the model step gives and saved what save_minutes_draft returns.
A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MEETING_ID = r"\bMTG-\d{4}\b"
AUTHOR = "Committee Minutes Draft (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft minutes. For the committee clerk. Not approved and not published."
NOT_RECORDED = ("for the committee clerk, the notes give a decision the record does not hold: confirm it before the "
                "minutes go to the chair")
NO_NOTES = "for the committee clerk, the officer's notes are not held: the discussion is not minuted"
DECLARED = "for the committee clerk, interests were declared: check each before the minutes go to the chair"
READY = "for the committee clerk, the minutes are ready to check before they go to the chair"
KINDS = ("discussion", "interest", "decision")
END_MARKS = " .,;:!?\"'“”‘’"
READ_KEYS = ("id", "committee", "present", "items", "notes", "added_by_the_authority")
WORKED_KEYS = ("case_line", "for_whom", "attendance", "notes_held", "sentence")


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


def find_meeting_id(message):
    """The one meeting id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(MEETING_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one meeting by its id, for example MTG-4601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the meeting, held to the meeting asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the meeting did not come back as one meeting. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the meeting that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the draft is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not case["items"]:
        raise SystemExit("The read of %s gives no agenda item. %s" % (case["id"], NOTHING))
    return case


def question(case):
    """What the model is given: the meeting's id, the agenda items by number and title, the members present and the
    officer's notes. Not the resolutions: the minutes take those from the clerk's record."""
    case = _loaded(case)
    return {"meeting_id": case["id"], "committee": case["committee"],
            "items": [{"number": it["number"], "title": _plain(it["title"])} for it in case["items"]],
            "members_present": list(case["present"]), "notes": _plain(case["notes"])}


def parse_answer(answer):
    """The model's answer as a dict: given as a dict, as JSON text (with or without a code fence), or as a dict that
    holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("The reading of the notes is not one JSON object, so nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The reading of the notes is not one JSON object, so nothing was saved.")
    return answer


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _sentences(text):
    """The text as its sentences, each with where it starts and ends in the text as one line."""
    text, out, start = _plain(text), [], 0
    for found in re.finditer(r"[.!?](?=\s|$)", text):
        out.append((start, found.end(), text[start:found.end()].strip()))
        start = found.end() + 1
    if start < len(text):
        out.append((start, len(text), text[start:].strip()))
    return out


def whole_sentence(text, quote):
    """The whole sentence of the text that holds the quote, or the sentences it runs across; None when the quote is not in
    the text. A quote is compared with the end marks at either end stripped."""
    text, bare = _plain(text), _bare(quote)
    at = text.find(bare) if bare else -1
    if at < 0:
        return None
    return " ".join(s for start, end, s in _sentences(text) if start < at + len(bare) and end > at)


def _surname(name):
    return _plain(name).split()[-1]


def check_answer(case, answer):
    """The model's answer held to the notes: the meeting is the one read; every sentence is in the notes, given once, to
    an item on the agenda and of a kind on the list; a sentence that starts with an item's number is given to that item;
    a declaration holds the word interest and names a member present; and every sentence of the notes that declares an
    interest is marked as one. Gives each sentence, whole, in the order of the notes. Any fault stops the run before the
    save."""
    case, answer = _loaded(case), parse_answer(answer)
    numbers = [it["number"] for it in case["items"]]
    notes = _plain(case["notes"])
    faults, kept, seen = [], [], set()
    if _bare(answer.get("meeting_id")) != case["id"]:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("meeting_id")) or "no meeting", case["id"]))
    given = answer.get("sentences")
    if not isinstance(given, list):
        faults.append("the answer must give the sentences as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        kind, quote = _bare(item.get("kind")).lower(), _bare(item.get("quote"))
        try:
            number = int(str(item.get("item")).strip())
        except ValueError:
            number = None
        if number not in numbers:
            faults.append("item %s is not on the agenda of %s" % (_plain(item.get("item")) or "with no number", case["id"]))
            continue
        if kind not in KINDS:
            faults.append("a sentence of item %d is of the kind %s, which is not one of %s"
                          % (number, kind or "none", ", ".join(KINDS)))
            continue
        held = whole_sentence(notes, quote)
        if not held:
            faults.append("a sentence given to item %d is not in the officer's notes" % number)
            continue
        if held in seen:
            faults.append("a sentence of the notes is given twice")
            continue
        starts = re.match(r"Item (\d+)\b", held)
        if starts and int(starts.group(1)) != number:
            faults.append("a sentence that starts Item %s is given to item %d" % (starts.group(1), number))
            continue
        if kind == "interest":
            if "interest" not in held.lower():
                faults.append("a sentence given as a declaration of interest does not declare one")
                continue
            if not any(re.search(r"\b%s\b" % re.escape(_surname(p)), held) for p in case["present"]):
                faults.append("a declaration of interest names no member present at %s" % case["id"])
                continue
        seen.add(held)
        kept.append({"item": number, "kind": kind, "sentence": held, "at": notes.find(held)})
    for start, end, s in _sentences(notes):
        if "declared an interest" in s.lower() and not any(k["sentence"] == s and k["kind"] == "interest" for k in kept):
            faults.append("a sentence of the notes declares an interest and is not marked as one")
    if faults:
        raise SystemExit("The reading of the notes of %s was refused, so nothing was saved: %s."
                         % (case["id"], "; ".join(faults)))
    kept.sort(key=lambda k: k["at"])
    return {"sentences": [{k: v for k, v in s.items() if k != "at"} for s in kept]}


def _quoted(sentences):
    return " ".join('"%s"' % _plain(s) for s in sentences)


def minutes_rows(case, checked):
    """Every row of the table: Present, Declarations of interest, then each agenda item in order."""
    worked = case["added_by_the_authority"]
    said = checked["sentences"]
    rows = [{"part": "Present", "what_the_records_show": _cell(worked["attendance"]), "source": "the clerk's record",
             "standing": "recorded"}]
    interests = [s for s in said if s["kind"] == "interest"]
    if not worked["notes_held"]:
        rows.append({"part": "Declarations of interest", "what_the_records_show": "The officer's notes are not held, so no "
                     "declaration can be read from them.", "source": "-", "standing": "no notes"})
    elif interests:
        rows.append({"part": "Declarations of interest", "what_the_records_show": _cell("Declared: " + " ".join(
            '"%s" (item %d)' % (s["sentence"], s["item"]) for s in interests)), "source": "the officer's notes",
            "standing": "declared"})
    else:
        rows.append({"part": "Declarations of interest", "what_the_records_show": "No declaration of interest is in the "
                     "officer's notes.", "source": "the officer's notes", "standing": "none declared"})
    for it in case["items"]:
        talk = [s["sentence"] for s in said if s["item"] == it["number"] and s["kind"] == "discussion"]
        decided = [s["sentence"] for s in said if s["item"] == it["number"] and s["kind"] == "decision"]
        if not worked["notes_held"]:
            first = "The officer's notes are not held."
        elif talk:
            first = "Discussed: " + _quoted(talk)
        else:
            first = "No discussion is in the officer's notes."
        if it["resolution"]:
            text, source, standing = "%s %s" % (first, it["resolution_sentence"]), "the clerk's record", "as recorded"
        elif decided:
            text = "%s The notes say: %s %s" % (first, _quoted(decided), it["resolution_sentence"])
            source, standing = "the officer's notes", "not recorded"
        else:
            text, source, standing = "%s %s" % (first, it["resolution_sentence"]), "the clerk's record", "no decision"
        rows.append({"part": _cell("Item %d %s" % (it["number"], it["title"])), "what_the_records_show": _cell(text),
                     "source": source, "standing": standing})
    return rows


def proposal(case, checked):
    """The first of the instructions' four proposals that holds."""
    standings = {r["standing"] for r in minutes_rows(case, checked)}
    if "not recorded" in standings:
        return NOT_RECORDED
    if "no notes" in standings:
        return NO_NOTES
    if "declared" in standings:
        return DECLARED
    return READY


def summary_lines(case, checked):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    said = checked["sentences"]
    talk = sum(1 for s in said if s["kind"] == "discussion")
    interests = sum(1 for s in said if s["kind"] == "interest")
    decided = sum(1 for s in said if s["kind"] == "decision")
    found = ("Minuted: %d item%s, %d sentence%s of discussion, %d declaration%s of interest, %d decision%s in the notes."
             % (len(case["items"]), "" if len(case["items"]) == 1 else "s", talk, "" if talk == 1 else "s",
                interests, "" if interests == 1 else "s", decided, "" if decided == 1 else "s"))
    decides = {NOT_RECORDED: "The committee clerk confirms the decision in the notes with the chair, or strikes it, "
                             "before the minutes go to the chair.",
               NO_NOTES: "The committee clerk adds the discussion from the meeting, or minutes the resolutions alone, "
                         "before the minutes go to the chair.",
               DECLARED: "The committee clerk checks each declaration before the minutes go to the chair to be signed.",
               READY: "The committee clerk checks the minutes before they go to the chair to be signed."}
    lines = [_sentence(worked["case_line"]), _sentence(worked["sentence"]), found, decides[proposal(case, checked)]]
    return [_plain(line) for line in lines]


def save_body(case, checked):
    """The arguments of save_minutes_draft: the meeting's id, which the tool puts in the path, then each field of the body
    by itself."""
    case = _loaded(case)
    return {"meeting_id": case["id"], "rows": minutes_rows(case, checked), "proposal": proposal(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_reply(case, checked, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The council system did not say that the minutes draft of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("meeting_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved minutes draft of %s, version %s, does not hold the minutes that were built. No reply "
                         "was written. Read the drafts on the meeting before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, checked) + [
        "Saved: version %s of the minutes is saved as a draft. The minutes are not approved or published, and the "
        "meeting's record is unchanged." % draft["version"], "", HEADING, "",
        "| # | Part | What the minutes say | Source | Standing |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json answer.json                  prints the arguments of the save
    # py step.py "a message that names MTG-4601"        prints the meeting's id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = checked_read(json.load(open(sys.argv[1], encoding="utf-8")))
        answer = json.load(open(sys.argv[2], encoding="utf-8"))
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_meeting_id(" ".join(sys.argv[1:])))
