"""Contact Summary, the code steps of the workflow. Plain Python, standard library only.

The operator's customer system gives one transcript whole in one read: every turn with its number, its time, its speaker
and its text, the system's count of turns and minutes, the customer, the account with every line and its number, and
the case with its line. It does not read a turn. So the reading is the one thing a model is given: why the customer made
contact, what was agreed and what is still to do. The model answers by choosing marks from closed lists and copying the
words of the turns, letter for letter. Code holds every quote to the turn it is said to come from, and writes every row,
the case note, the summary and the reply from those quotes and from the system's fields. The model writes none of them.

The one check of two records is code's: a phone number the customer says in a turn is looked up among the lines of the
account, and set beside the line the case is on.

find_transcript_id(message)            the one transcript id in the message
prepare(transcript, asked_for)         checks the read and builds the question the model answers
check_answer(transcript, answer)       holds the model's answer to what was read, or stops
save_body(transcript, judged)          the arguments of save_contact_summary
render_reply(transcript, judged, saved)   the reply, in the shape the agent's instructions set

transcript is what get_transcript returns and saved what save_contact_summary returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

TRANSCRIPT_ID = r"\bTRN-\d{4}\b"
NOTHING = "Nothing was summarised or saved."
AUTHOR = "Contact Summary (workflow form)"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
CUSTOMER, CARE_AGENT = "customer", "care agent"
WHY, AGREED, TO_DO, FURTHER = "why the customer made contact", "what was agreed", "still to do", "a further finding"
POINT_WORDS = {WHY: "Why the customer made contact", AGREED: "What was agreed", TO_DO: "Still to do", FURTHER: "A further finding"}
AGREED_MARKS = ("agreed", "worth a look", "unclear")
TO_DO_MARKS = ("to do", "not agreed", "unclear")
TO_SETTLE = ("worth a look", "unclear", "not agreed", "disagree")
WHO = ("the care agent", "the customer")
UNREADABLE = ("amount", "date", "time", "value")
INAUDIBLE = "[inaudible]"
MATTER_LIMIT = 80
QUOTE_LIMIT = 300
READ_AND_CONFIRM = "for the care agent to read and confirm"
SETTLE = "for the care agent, with a point to settle before it is saved"
PHONE = r"\+\d{3} \d{3} \d{4}"
A_TIME = (r"\b\d{1,2}:\d{2}\b|\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b"
          r"|\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|today|tomorrow|tonight)\b")
READ_KEYS = ("id", "kind", "started", "ended", "case_id", "account_id", "care_agent", "turns", "added_by_the_operator")
ADDED_KEYS = ("turn_count", "length_minutes", "customer", "account", "case")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _matter(value):
    """The customer's words that name a matter, as one line without the spaces or the punctuation at either end, so
    that a full stop or a question mark copied with the words does not change the note."""
    return _plain(value).strip(" .,;:!?")


def _capital(text):
    return text[:1].upper() + text[1:]


def _n(count, one, many=None):
    """A count with its word, in the singular for one: 1 turn, 14 turns."""
    return "%s %s" % ("{:,}".format(count), one if count == 1 else (many or one + "s"))


def when(iso):
    """2026-11-27 or 2026-11-27T10:02 as 27 Nov 2026."""
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def turn_words(turns):
    """The turns a row rests on, as the Turn cell writes them: 9; 8 and 9; 2 to 7; 3, 6 and 9. None is a hyphen."""
    numbers = sorted(set(turns))
    if not numbers:
        return "-"
    pieces, start = [], numbers[0]
    for i, n in enumerate(numbers):
        if i + 1 == len(numbers) or numbers[i + 1] != n + 1:
            if n - start >= 2:
                pieces.append("%d to %d" % (start, n))
            else:
                pieces += [str(x) for x in range(start, n + 1)]
            if i + 1 < len(numbers):
                start = numbers[i + 1]
    return pieces[0] if len(pieces) == 1 else ", ".join(pieces[:-1]) + " and " + pieces[-1]


def _turns_phrase(turns):
    return ("turn " if len(set(turns)) == 1 else "turns ") + turn_words(turns)


def find_transcript_id(message):
    """The one transcript id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(TRANSCRIPT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one transcript by its id, for example TRN-1401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(transcript, asked_for=""):
    """The read of the transcript as a Python value, or a stop: it must be the transcript asked for and hold every part
    the reply is written from, with its turns numbered 1 and up."""
    transcript = _loaded(transcript)
    if not isinstance(transcript, dict) or not transcript.get("id"):
        raise SystemExit("The transcript was not read. %s" % NOTHING)
    if asked_for and transcript["id"] != asked_for:
        raise SystemExit("The message names %s and the transcript that was read is %s. %s" % (asked_for, transcript["id"], NOTHING))
    missing = [key for key in READ_KEYS if key not in transcript]
    missing += [key for key in ADDED_KEYS if key not in (transcript.get("added_by_the_operator") or {})]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the summary cannot be written from it. %s"
                         % (transcript["id"], ", ".join(missing), NOTHING))
    numbers = [turn.get("turn") for turn in transcript["turns"] or []]
    if not numbers or numbers != list(range(1, len(numbers) + 1)):
        raise SystemExit("The turns of %s are not numbered 1 to %d in order. %s" % (transcript["id"], len(numbers), NOTHING))
    if not transcript["added_by_the_operator"].get("case"):
        raise SystemExit("The read of %s gives no case. %s" % (transcript["id"], NOTHING))
    return transcript


def prepare(transcript, asked_for=""):
    """Check the read, then build what the model is given: the transcript's id, whether it was a call or a chat, and its
    turns, each with its number, its speaker and its text. It is given nothing else: not the account, not the case and
    not the notes on the case, so that no figure of theirs can reach a row."""
    transcript = checked_read(transcript, asked_for)
    return {"transcript_id": transcript["id"], "kind": transcript["kind"],
            "turns": [{"turn": t["turn"], "speaker": t.get("speaker", ""), "text": t.get("text", "")} for t in transcript["turns"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "reasons" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not all(isinstance(answer.get(k), list) for k in ("reasons", "agreed", "to_do")):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the lists reasons, agreed "
                         "and to_do. %s" % NOTHING)
    return answer


def _quotes(row, turns, where, faults):
    """The quotes of one row, each held to its turn: a turn of the transcript by the customer or the care agent, and
    words that the turn holds letter for letter."""
    out = []
    quotes = row.get("quotes")
    if not isinstance(quotes, list) or not quotes:
        faults.append("%s quotes no turn" % where)
        return out
    for q in quotes:
        if not isinstance(q, dict):
            faults.append("%s has a quote that is not an object" % where)
            continue
        n, says = q.get("turn"), _plain(q.get("says"))
        if not isinstance(n, int) or isinstance(n, bool) or n not in turns:
            faults.append("%s quotes turn %s, which the transcript does not have" % (where, n))
        elif turns[n]["speaker"] not in (CUSTOMER, CARE_AGENT):
            faults.append("%s quotes turn %d, which is the system's and not a speaker's" % (where, n))
        elif len(says) < 3 or len(says) > QUOTE_LIMIT:
            faults.append("%s quotes fewer than 3 or more than %d characters of turn %d" % (where, QUOTE_LIMIT, n))
        elif says not in _plain(turns[n].get("text")):
            faults.append("%s quotes words that turn %d does not hold word for word" % (where, n))
        else:
            out.append({"turn": n, "speaker": turns[n]["speaker"], "says": says})
    return out


def check_answer(transcript, answer):
    """Hold the model's answer to what was read. Every quote is in its turn letter for letter, and so is the matter of a
    reason, in a turn of the customer inside that reason's run of turns. Every mark is one of its
    list. A quote that holds the mark [inaudible] is in a row marked unclear, and a row marked unclear quotes one. A
    promise is the care agent's words and is not also something still to do. A thing with no time agreed names no time
    in its turns and is not also written as agreed. Any fault stops the run."""
    transcript = checked_read(transcript)
    answer = parse_answer(answer)
    turns = {t["turn"]: t for t in transcript["turns"]}
    faults = []
    if answer.get("transcript_id") != transcript["id"]:
        faults.append("it names transcript %s and the transcript read is %s" % (answer.get("transcript_id"), transcript["id"]))
    reasons, matters, last = [], [], 0
    if not answer["reasons"]:
        faults.append("it gives no reason for contact")
    for i, row in enumerate(answer["reasons"], 1):
        where = "reason %d" % i
        if not isinstance(row, dict):
            faults.append("%s is not an object" % where)
            continue
        matter, first, final = _matter(row.get("matter")), row.get("first_turn"), row.get("last_turn")
        named = 3 <= len(matter) <= MATTER_LIMIT and INAUDIBLE not in matter
        if not named:
            faults.append("%s names its matter in fewer than 3 or more than %d characters, or with the mark %s"
                          % (where, MATTER_LIMIT, INAUDIBLE))
        elif matter in matters:
            faults.append('the matter "%s" is given twice' % matter)
        if not all(isinstance(x, int) and not isinstance(x, bool) and x in turns for x in (first, final)) or first > final:
            faults.append("%s runs from turn %s to turn %s, which is not a run of turns of the transcript" % (where, first, final))
            continue
        if named and not [n for n in range(first, final + 1)
                          if turns[n]["speaker"] == CUSTOMER and matter in _plain(turns[n].get("text"))]:
            faults.append('%s names its matter as "%s", words that no turn of the customer from turn %d to turn %d holds '
                          "word for word" % (where, matter, first, final))
        if first <= last:
            faults.append("%s starts at turn %d, inside or before the matter before it" % (where, first))
        last = final
        quotes = _quotes(row, turns, where, faults)
        if quotes and quotes[0]["speaker"] != CUSTOMER:
            faults.append("%s first quotes the care agent and not the customer" % where)
        if [q for q in quotes if not first <= q["turn"] <= final]:
            faults.append("%s quotes a turn outside its run of turns" % where)
        matters.append(matter)
        reasons.append({"matter": matter, "turns": list(range(first, final + 1)), "quotes": quotes})
    lists = {}
    for name, marks in (("agreed", AGREED_MARKS), ("to_do", TO_DO_MARKS)):
        lists[name] = []
        for i, row in enumerate(answer[name], 1):
            where = "%s row %d" % (name.replace("_", " "), i)
            if not isinstance(row, dict):
                faults.append("%s is not an object" % where)
                continue
            matter, mark, unread = _matter(row.get("matter")), row.get("mark"), _plain(row.get("cannot_be_read"))
            if matter not in matters:
                faults.append('%s is on the matter "%s", which is not one of the reasons given' % (where, matter))
            if mark not in marks:
                faults.append('%s has the mark "%s", which is not one of: %s' % (where, mark, ", ".join(marks)))
                continue
            quotes = _quotes(row, turns, where, faults)
            inaudible = [q["turn"] for q in quotes if INAUDIBLE in q["says"]]
            if mark == "unclear":
                if not inaudible:
                    faults.append("%s is marked unclear and quotes no words with the mark %s" % (where, INAUDIBLE))
                if unread not in UNREADABLE:
                    faults.append('%s is marked unclear and says what cannot be read as "%s", which is not one of: %s'
                                  % (where, unread, ", ".join(UNREADABLE)))
            else:
                if inaudible:
                    faults.append("%s quotes the mark %s at turn %d and is not marked unclear" % (where, INAUDIBLE, inaudible[0]))
                if unread:
                    faults.append("%s is not marked unclear and still says something cannot be read" % where)
            if mark == "worth a look" and quotes and quotes[0]["speaker"] != CARE_AGENT:
                faults.append("%s is marked worth a look and does not first quote the care agent" % where)
            if name == "to_do" and _plain(row.get("who")) not in WHO:
                faults.append('%s says who does it as "%s", which is not one of: %s' % (where, row.get("who"), ", ".join(WHO)))
            if mark == "not agreed":
                timed = [q["turn"] for q in quotes if re.search(A_TIME, turns[q["turn"]].get("text", ""), re.I)]
                if timed:
                    faults.append("%s is marked not agreed and turn %d names a day or a time" % (where, timed[0]))
            if quotes:
                lists[name].append({"matter": matter, "mark": mark, "who": _plain(row.get("who")), "quotes": quotes,
                                    "turns": sorted({q["turn"] for q in quotes}), "cannot_be_read": unread,
                                    "unread_turn": inaudible[0] if inaudible else None})
    promised = {n for row in lists["agreed"] if row["mark"] == "worth a look" for n in row["turns"]}
    untimed = {n for row in lists["to_do"] if row["mark"] == "not agreed" for n in row["turns"]}
    for n in sorted(promised & {n for row in lists["to_do"] for n in row["turns"]}):
        faults.append("the promise of turn %d is also given as something still to do" % n)
    for n in sorted(untimed & {n for row in lists["agreed"] for n in row["turns"]}):
        faults.append("turn %d is given as not agreed, with no time, and also as agreed" % n)
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"transcript_id": transcript["id"], "reasons": reasons, "agreed": lists["agreed"], "to_do": lists["to_do"]}


# ---------------------------------------------------------------- the rows, from the quotes and the system's fields

def _said(quote):
    return 'the %s said "%s" (turn %d)' % (quote["speaker"], quote["says"], quote["turn"])


def _named(matter):
    """A matter as the note writes it: the customer's own words, in quotation marks."""
    return '"%s"' % matter


def _on(judged, matter, text):
    """Where a contact had two matters or more, a row says which one it is on, before its text."""
    return ("On the matter %s: %s" % (_named(matter), text[:1].lower() + text[1:]) if len(judged["reasons"]) > 1
            else _capital(text))


def line_rows(transcript):
    """A further finding for each phone number the customer says in a turn that is not the number of the line the case
    is on. The number is looked up among the lines of the account as the read gives them. Neither record is chosen."""
    transcript = _loaded(transcript)
    added = transcript["added_by_the_operator"]
    case, lines = added["case"], (added.get("account") or {}).get("lines") or []
    by_number = {line.get("number"): line.get("id") for line in lines}
    case_line = case.get("line_id")
    case_number = next((line.get("number") for line in lines if line.get("id") == case_line), None)
    named = {}
    for turn in transcript["turns"]:
        if turn.get("speaker") == CUSTOMER:
            for number in re.findall(PHONE, turn.get("text", "")):
                if by_number.get(number) != case_line or not case_line:
                    named.setdefault(number, []).append(turn["turn"])
    rows = []
    for number, at in named.items():
        on = ("The case %s is on the line %s (%s)" % (case["id"], case_line, case_number) if case_line
              else "The case %s is on no line" % case["id"])
        given = ("which the account %s gives as the line %s" % (added["account"]["id"], by_number[number]) if number in by_number
                 else "which is not among the lines of the account %s" % added["account"]["id"])
        rows.append({"point": FURTHER, "turns": sorted(set(at)), "mark": "disagree",
                     "what_was_said": "%s; at %s the customer names %s, %s. Neither is chosen." % (on, _turns_phrase(at), number, given)})
    return rows


def points(transcript, judged):
    """Every row of the table, in the order of the three points, then the further findings."""
    transcript = _loaded(transcript)
    rows = []
    for r in judged["reasons"]:
        rows.append({"point": WHY, "turns": r["turns"], "mark": "reason",
                     "what_was_said": "The matter %s: %s." % (_named(r["matter"]), "; ".join(_said(q) for q in r["quotes"]))})
    for matter in [r["matter"] for r in judged["reasons"]]:
        mine = [row for row in judged["agreed"] if row["matter"] == matter]
        if not mine and len(judged["reasons"]) > 1:
            rows.append({"point": AGREED, "turns": [], "mark": "nothing",
                         "what_was_said": "Nothing was agreed on the matter %s." % _named(matter)})
        for row in mine:
            said = "; ".join(_said(q) for q in row["quotes"])
            if row["mark"] == "worth a look":
                first, rest = row["quotes"][0], row["quotes"][1:]
                text = _on(judged, matter, 'The care agent said: "%s" (turn %d)%s. Recorded as said. Whether it stands is not settled.' % (
                    first["says"], first["turn"], "".join("; " + _said(q) for q in rest)))
            elif row["mark"] == "unclear":
                text = _on(judged, matter, "%s. The %s could not be made out: it cannot be read at turn %d." % (
                    said, row["cannot_be_read"], row["unread_turn"]))
            else:
                text = _on(judged, matter, said + ".")
            rows.append({"point": AGREED, "turns": row["turns"], "mark": row["mark"], "what_was_said": text})
    if not judged["agreed"] and len(judged["reasons"]) == 1:
        rows.append({"point": AGREED, "turns": [], "mark": "nothing", "what_was_said": "nothing"})
    for row in judged["to_do"]:
        said = "; ".join(_said(q) for q in row["quotes"])
        text = _on(judged, row["matter"], "%s does it: %s." % (row["who"], said))
        if row["mark"] == "not agreed":
            text += " No time was agreed."
        elif row["mark"] == "unclear":
            text += " The %s could not be made out: it cannot be read at turn %d." % (row["cannot_be_read"], row["unread_turn"])
        rows.append({"point": TO_DO, "turns": row["turns"], "mark": row["mark"], "what_was_said": text})
    if not judged["to_do"]:
        rows.append({"point": TO_DO, "turns": [], "mark": "nothing", "what_was_said": "nothing"})
    rows += line_rows(transcript)
    return [{"point": r["point"], "what_was_said": _plain(r["what_was_said"]), "turns": sorted(set(r["turns"])), "mark": r["mark"]}
            for r in rows]


def proposal(rows):
    return SETTLE if any(row["mark"] in TO_SETTLE for row in rows) else READ_AND_CONFIRM


def case_note(transcript, judged):
    """The case note in its three parts, each on a line of its own, from the same rows as the table."""
    rows = points(transcript, judged)

    def part(point):
        said = [r["what_was_said"] for r in rows if r["point"] == point]
        return " ".join(said) if said != ["nothing"] else "nothing."

    first = part(WHY) + "".join(" " + r["what_was_said"] + " Not settled." for r in rows if r["point"] == FURTHER)
    return "\n".join(["Why the customer made contact: " + first, "What was agreed: " + part(AGREED), "Still to do: " + part(TO_DO)])


def _settle_words(row):
    at = _turns_phrase(row["turns"])
    if row["mark"] == "worth a look":
        return "a promise by the care agent, recorded as said (%s)" % at
    if row["mark"] == "unclear":
        return "a value that could not be made out (%s)" % at
    if row["mark"] == "not agreed":
        return "a time for what was asked, as no time was agreed (%s)" % at
    return "which line the matter is on (%s)" % at


def summary_lines(transcript, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    transcript = _loaded(transcript)
    added = transcript["added_by_the_operator"]
    customer, case, line = added["customer"] or {}, added["case"], added.get("line_the_contact_is_recorded_on")
    on = "the line %s (%s)" % (line["id"], line.get("number", "")) if line else "on no line"
    lines = ["%s: a %s on %s from %s to %s, %s and %s by the system's count, %s (%s), the case %s, %s, taken by %s." % (
        transcript["id"], transcript["kind"], when(transcript["started"]), transcript["started"][11:16], transcript["ended"][11:16],
        _n(added["turn_count"], "turn"), _n(added["length_minutes"], "minute"), customer.get("name", ""), customer.get("id", ""),
        case["id"], on, (transcript["care_agent"] or {}).get("name", ""))]
    many = len(judged["reasons"]) > 1
    why = "; ".join("%s (%s)" % (_named(r["matter"]), _turns_phrase(r["turns"])) for r in judged["reasons"])
    agreed = []
    for matter in [r["matter"] for r in judged["reasons"]]:
        mine = [row for row in judged["agreed"] if row["matter"] == matter]
        agreed += ["%s (%s)" % (_named(matter), _turns_phrase(row["turns"])) if many else _turns_phrase(row["turns"]) for row in mine]
        if not mine and many:
            agreed.append("nothing on the matter %s" % _named(matter))
    todo = ["%s%s (%s)" % (row["who"], ", no time agreed" if row["mark"] == "not agreed" else "", _turns_phrase(row["turns"]))
            for row in judged["to_do"]]
    lines.append("Why: %s. Agreed: %s. Still to do: %s." % (why, "; ".join(agreed) or "nothing", "; ".join(todo) or "nothing"))
    settle = [_settle_words(r) for r in points(transcript, judged) if r["mark"] in TO_SETTLE]
    lines.append("To settle before the note is saved: %s." % "; ".join(settle) if settle
                 else "Nothing needs settling before the note is saved.")
    return lines


def save_body(transcript, judged):
    """The arguments of save_contact_summary as one object: the transcript's id, which the tool puts in the path, then
    the body's fields at the top level, as the tool imported from the operator's OpenAPI file takes them."""
    transcript = _loaded(transcript)
    rows = points(transcript, judged)
    return {"transcript_id": transcript["id"], "points": rows, "note": case_note(transcript, judged), "proposal": proposal(rows),
            "summary": "\n".join(summary_lines(transcript, judged)), "drafted_by": AUTHOR}


def render_reply(transcript, judged, saved):
    """The reply in the shape the instructions set. Every row is written here, from the checked answer and the system's fields."""
    transcript, saved = _loaded(transcript), _loaded(saved)
    body = save_body(transcript, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The customer system did not say that the draft for %s was saved. No reply was written." % judged["transcript_id"])
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "transcript_id")}
    if transcript.get("id") != judged["transcript_id"] or any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft for %s, version %s, does not hold the summary that was checked. No reply was written. "
                         "Read the contact summaries saved on the transcript before relying on any of them."
                         % (judged["transcript_id"], draft["version"]))
    out = ["Summary"] + summary_lines(transcript, judged) + [
        "Saved: the draft was saved as version %s." % draft["version"],
        "", "Draft case note. For the care agent who took the contact. Not issued.", "",
        "| # | Point | What was said | Turn | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, POINT_WORDS[r["point"]], r["what_was_said"], turn_words(r["turns"]), r["mark"])
            for n, r in enumerate(body["points"], start=1)]
    return "\n".join(out + ["", "Case note", body["note"], "", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py transcript.json answer.json      prints the body of the save
    # python step.py "a message that names TRN-1401"  prints the transcript id
    if len(sys.argv) == 3:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
    else:
        print(find_transcript_id(" ".join(sys.argv[1:])))
