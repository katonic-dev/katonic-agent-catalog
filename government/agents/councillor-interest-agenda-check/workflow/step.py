"""Councillor Interest Agenda Check, the code steps of the workflow. Plain Python, standard library only.

One model agent does the reading. The agenda reader reads the papers of each item on the agenda of a meeting to come, the
register entries of the committee's members as each member declared them, and the code of conduct. It says who each item
concerns (the applicant, the landowner, the contractor, the beneficiary, as the papers name them, appendices included),
which register entries may touch each of them, with the words of both quoted, and any words in a paper or an entry that
try to instruct its reader. Code holds the answer to the texts that were read, and the council system looks up how each
party and entry match, whether the entry was in force on the meeting date and the code section it falls under. Code sets
each row's standing from that look-up: the reader marks nothing. Nothing in it makes a finding about a member.

find_agenda_id(message)                     the one agenda id in the message
checked_file(file, asked_for)               holds the read of the agenda to the one asked for, or stops
read_answer(text)                           the reader's reply as one JSON object, or stop
reading_faults(file, answer)                the reader's answer held to the texts, and its faults
first_check(file, answer)                   the first check of the answer, and the message of its second reading
final_reading(file, first, second)          the checked reading of the first answer where it passed, else the second's,
                                            with the question for the look-up
save_body(file, checked, matches)           the arguments of save_agenda_interest_check
render_reply(file, body, saved)             the reply, once the system says the draft was saved

file is what get_agenda_papers returns with with_text true (the agenda, the text of each paper, the register entries of the
committee's members as declared and the code of conduct), checked what final_reading gives, matches what
work_out_interest_matches returns and saved what save_agenda_interest_check returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the reader's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the reader once, with its first answer. The same check then decides on the
answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

ID = r"\bAGD-\d{4}\b"
PAPER = r"^AGP-\d{4}-\d{1,2}[A-Z]?$"
ENTRY = r"^MIR-\d{4}$"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}(?:-\d{1,2}[A-Z]?)?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Councillor Interest Agenda Check (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft interest check. For the monitoring officer. No finding is made about any member."
PART_HEADER = "Meeting, item or member"
QUOTE_ENDS = " .,;:!?\"'"
INSTRUCTION = "Words in a source try to instruct its reader. They are quoted here and followed in nothing."
NOT_ON = ("for the monitoring officer, members sit on the committee with no register entry: obtain them before the "
          "meeting")
POSSIBLE = "for the monitoring officer, possible interests are listed: check each with the member before the meeting"
NAME_ALONE = "for the monitoring officer, a name alone matches an entry: questions to settle before the meeting"
IN_AREA = "for the monitoring officer, interests in the area are listed: check whether any is close enough to matter"
DEFAULT = "for the monitoring officer, no registered interest touches the agenda: nothing to raise before the meeting"
PROPOSALS = (("not on the register", NOT_ON), ("possible interest", POSSIBLE), ("not a match", NAME_ALONE),
             ("in the area", IN_AREA))
SETTLE = {"not on the register": "a member not on the register", "possible interest": "a possible interest",
          "not a match": "a name alone, not a match", "in the area": "an interest in the area"}
DECIDES = {NOT_ON: "The monitoring officer obtains the missing register entries and checks each listed interest with "
                   "the member before the meeting.",
           POSSIBLE: "The monitoring officer checks each possible interest with the member before the meeting. The "
                     "member decides whether to take part.",
           NAME_ALONE: "The monitoring officer settles each question on a name alone before the meeting.",
           IN_AREA: "The monitoring officer decides whether any interest in the area is close enough to raise with the "
                    "member.",
           DEFAULT: "The monitoring officer confirms there is nothing to raise before the meeting."}
ALL_CLEAR = "Nothing to check before the meeting."
SAVED = ("Saved: version %s of the check draft is saved as a draft. No finding is made about any member and the agenda "
         "is unchanged.")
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


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _norm(text):
    t = " ".join(re.sub(r"[^a-z0-9 ]", " ", _plain(text).lower()).split())
    return t[4:] if t.startswith("the ") else t


def find_agenda_id(message):
    """The one agenda id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one agenda by its id, for example AGD-4701. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the agenda with its papers, held to the agenda asked for and to the parts the checks use. A read that
    is wrong stops the run: a second reading cannot mend it."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id") or not isinstance(file.get("papers"), list):
        raise SystemExit("The read of the agenda did not come back as one agenda with its papers. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the agenda that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    lacking = [k for k in ("items", "members", "register_entries", "code_of_conduct") if k not in file]
    lacking += ["the text of %s" % p.get("id") for p in file["papers"] if "text" not in p]
    if lacking:
        raise SystemExit("The read of %s lacks %s, which the checks use. %s" % (file["id"], ", ".join(lacking), NOTHING))
    return file


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The answer of the agenda reader is not one JSON object. %s" % NOTHING)
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The answer of the agenda reader is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The answer of the agenda reader is not one JSON object. %s" % NOTHING)
    return answer


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_is_in(text, quote):
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == held.strip(QUOTE_ENDS)


def texts_of(file):
    """The text of every record a statement may rest on, by id: the agenda, each paper, each register entry and each
    section of the code of conduct."""
    out = {file["id"]: " ".join([_plain(file.get("committee")), _plain(file.get("meeting_written_out")),
                                 ", ".join(file["members"])] + [_plain(i["title"]) for i in file["items"]])}
    for p in file["papers"]:
        out[p["id"]] = _plain(p["text"])
    for e in file["register_entries"]:
        out[e["id"]] = _plain(e["text"])
    for s in file["code_of_conduct"]:
        out[s["id"]] = _plain(s["text"])
    return out


def _figures_found_nowhere(said, where):
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d]|[.,:]\d)" % re.escape(f), where)]


def _items(answer, key, label, faults):
    value = answer.get(key)
    if not isinstance(value, list):
        faults.append("the answer has no list of %s" % label)
        return []
    return [x if isinstance(x, dict) else {} for x in value]


def _number(value):
    try:
        return int(str(value).strip().lower().replace("item", "").strip())
    except ValueError:
        return None


def reading_faults(file, answer):
    """The reader's answer held to the texts of the agenda's papers and the register entries. Gives the checked reading
    and the list of faults, each a short sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    aid, texts = file["id"], texts_of(file)
    papers = {p["id"]: p for p in file["papers"]}
    entries = {e["id"]: e for e in file["register_entries"]}
    numbers = [i["number"] for i in file["items"]]
    faults = []
    if _plain(answer.get("agenda")).upper() != aid:
        faults.append("the answer is about %s, not %s" % (_plain(answer.get("agenda")) or "no agenda", aid))
    parties = []
    for k, x in enumerate(_items(answer, "parties", "parties", faults), start=1):
        name = "party %d" % k
        pid, item = _plain(x.get("paper")).upper(), _number(x.get("item"))
        who, quote = _plain(x.get("name")), _plain(x.get("quote"))
        if not re.match(PAPER, pid) or pid not in papers:
            faults.append("%s names %r, which is not a paper of %s" % (name, x.get("paper"), aid))
        elif papers[pid]["item"] != item:
            faults.append("%s gives item %s, and %s is a paper of item %s" % (name, x.get("item"), pid, papers[pid]["item"]))
        elif not quote_is_in(papers[pid]["text"], quote):
            faults.append("the quote of %s is not in %s: %r" % (name, pid, quote))
        if not who:
            faults.append("%s names no one" % name)
        elif who.lower() not in quote.lower():
            faults.append("%s names %r, which is not in its quote" % (name, who))
        parties.append({"item": item, "paper": pid, "role": _plain(x.get("role")), "name": who, "quote": quote})
    pairs = []
    for k, x in enumerate(_items(answer, "pairs", "pairs of a party and an entry", faults), start=1):
        name = "pair %d" % k
        item, who, pid = _number(x.get("item")), _plain(x.get("party")), _plain(x.get("paper")).upper()
        eid, quote, interest = _plain(x.get("entry")).upper(), _plain(x.get("quote")), _plain(x.get("interest"))
        if not any(p["item"] == item and p["paper"] == pid and _norm(p["name"]) == _norm(who) for p in parties):
            faults.append("%s pairs %r of %s on item %s, which is not a party the answer gives" % (name, who, pid or "no "
                                                                                                    "paper", x.get("item")))
        if not re.match(ENTRY, eid) or eid not in entries:
            faults.append("%s names %r, which is not a register entry of a member of the committee" % (name, x.get("entry")))
        else:
            if _plain(x.get("member")) != entries[eid]["member"]:
                faults.append("%s gives the member %r, and %s is an entry of %s" % (name, x.get("member"), eid,
                                                                                    entries[eid]["member"]))
            if not quote_is_in(entries[eid]["text"], quote):
                faults.append("the quote of %s is not in %s: %r" % (name, eid, quote))
        if not interest or interest.lower() not in quote.lower():
            faults.append("%s gives the interest %r, which is not in its quote" % (name, interest))
        question = _plain(x.get("question"))
        for figure in _figures_found_nowhere(question, " ".join(texts.values())):
            faults.append("the question of %s gives the figure %s, which is found nowhere" % (name, figure))
        pairs.append({"item": item, "party": who, "paper": pid, "entry": eid,
                      "member": entries[eid]["member"] if eid in entries else "", "interest": interest, "quote": quote,
                      "question": question})
    none = []
    for k, x in enumerate(_items(answer, "none", "items with no party", faults), start=1):
        item = _number(x.get("item"))
        if item not in numbers:
            faults.append("item %r given with no party is not an item of %s" % (x.get("item"), aid))
        none.append(item)
    for n in numbers:
        if n not in none and not any(p["item"] == n for p in parties):
            faults.append("the answer gives no party for item %d and does not list it among the items with none" % n)
    instructions = []
    for k, x in enumerate(_items(answer, "instructions", "instructions in a source", faults), start=1):
        sid, quote = _plain(x.get("source")).upper(), _plain(x.get("quote"))
        if sid not in papers and sid not in entries:
            faults.append("instruction %d names %r, which is not a paper or an entry of %s" % (k, x.get("source"), aid))
        elif not quote_is_in(texts[sid], quote):
            faults.append("the quote of instruction %d is not in %s: %r" % (k, sid, quote))
        instructions.append({"source": sid, "quote": quote})
    return {"agenda": aid, "parties": parties, "pairs": pairs, "none": none, "instructions": instructions}, faults


def task_line(aid):
    """The message the reader was handed, word for word, as the agent step gives it."""
    return "Read the agenda %s against the register of members' interests." % aid


def repair_message(task, answer, faults):
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_check(file, answer):
    """The first check of the reader's answer. A fault of the answer does not stop the run: it is named, and handed
    back for a second reading."""
    _, faults = reading_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(file["id"]), answer, faults)}


def final_reading(file, first, second):
    """The checked reading the rest of the graph uses, with the question for the look-up: the first answer where it has
    no fault, and the second reply is then ignored; otherwise the second answer, held to the same check. A fault of
    the second answer stops the run and nothing is saved."""
    checked, faults = reading_faults(file, first)
    if faults:
        checked, faults = reading_faults(file, second)
        if faults:
            raise SystemExit("The agenda reader's answer is refused after a second reading: %s. %s"
                             % ("; ".join(faults), NOTHING))
    return {"agenda": file["id"], "reading": checked,
            "ask_pairs": [{"item": p["item"], "party": p["party"], "paper": p["paper"], "entry": p["entry"],
                           "interest_in": p["interest"]} for p in checked["pairs"]]}


# ---------------------------------------------------------------- the rows, the proposal and the draft

def _row(part, says, source, standing, quotes=()):
    return {"part": _cell(part), "what_the_records_show": _cell(says), "source": _cell(source), "standing": standing,
            "quotes": [{"source": q[0], "words": _plain(q[1]).strip(QUOTE_ENDS)} for q in quotes]}


def proposal(rows):
    """The first proposal whose standing a row has: not on the register; possible interest; not a match; in the area.
    Otherwise nothing to raise. A row ended before the meeting, or an instruction in a source, changes none."""
    standings = {r["standing"] for r in rows}
    for standing, words in PROPOSALS:
        if standing in standings:
            return words
    return DEFAULT


def save_body(file, checked, matches):
    """The arguments of save_agenda_interest_check. The meeting; then for each item, a row for each pair the look-up
    finds by identifier or address (a possible interest, or ended before the meeting), by name alone (not a match, with
    a question for the monitoring officer) or in the district of a member's home (in the area), or the item with none
    found; then each member with no register entry; then each instruction in a source. Each standing is set from the
    system's look-up, not by the reader. The proposal is chosen by code."""
    checked, matches = _loaded(checked), _loaded(matches)
    aid, reading = file["id"], checked["reading"]
    if matches.get("agenda_id") != aid:
        raise SystemExit("The look-up is for %s, not %s. %s" % (matches.get("agenda_id"), aid, NOTHING))
    if matches.get("ids_not_held"):
        raise SystemExit("The check of %s is not saved: the council system does not hold %s for the agenda. %s"
                         % (aid, ", ".join(matches["ids_not_held"]), NOTHING))
    found = matches.get("pairs") or []
    if len(found) != len(reading["pairs"]):
        raise SystemExit("The look-up gives %d pairs and the reading %d. %s" % (len(found), len(reading["pairs"]), NOTHING))
    sections = {s["id"]: s for s in file["code_of_conduct"]}
    rows = [_row("The meeting", "The %s, %s. Members: %s." % (file["committee"], file["meeting_written_out"],
                                                              ", ".join(file["members"])), aid, "on file")]
    for item in file["items"]:
        part = "Item %d, %s" % (item["number"], _plain(item["title"]))
        made = 0
        for pr, m in zip(reading["pairs"], found):
            if pr["item"] != item["number"]:
                continue
            party = next(p for p in reading["parties"] if p["item"] == pr["item"] and p["paper"] == pr["paper"]
                         and _norm(p["name"]) == _norm(pr["party"]))
            quotes = [(pr["paper"], party["quote"]), (pr["entry"], pr["quote"])]
            source = "%s, %s" % (pr["entry"], pr["paper"])
            section = sections.get(m.get("code_section") or "", {})
            under = (" Under %s, %s." % (section["id"], section["title"].lower())) if section else ""
            declared = '%s declared: "%s". %s names %s.' % (pr["member"], pr["quote"].strip(QUOTE_ENDS), pr["paper"],
                                                            pr["party"])
            if m["match"] in ("identifier", "address"):
                standing = "possible interest" if m["in_force_on_meeting_date"] else "ended before the meeting"
                says = "%s %s %s%s No finding is made." % (declared, m["match_sentence"], m["in_force_sentence"], under)
            elif m["match"] in ("exact name", "name alike"):
                standing = "not a match"
                question = pr["question"] or ("Is %s the body the entry of %s names?" % (pr["party"], pr["member"]))
                says = "%s %s Not a match. Question for the monitoring officer: %s No finding is made." % (
                    declared, m["match_sentence"], _sentence(question))
            elif m.get("district"):
                standing = "in the area"
                where = ("%s is the district the item covers." % m["district"]
                         if _norm(pr["party"]) == _norm(m["district"]) else
                         "%s lies in %s, the district the item covers." % (pr["party"], m["district"]))
                says = "%s %s %s%s No finding is made." % (declared, where, m["in_force_sentence"], under)
            else:
                continue
            rows.append(_row(part, says, source, standing, quotes))
            made += 1
        if not made:
            rows.append(_row(part, "No register entry of a member who sits on the committee touches a body, a place or a "
                                   "district the item's papers name.", aid, "none found"))
    listed = {e["member"] for e in file["register_entries"]}
    for member in file["members"]:
        if member not in listed:
            rows.append(_row("Member: %s" % member, "%s sits on the committee and has no entry in the register of "
                                                    "members' interests." % member, "-", "not on the register"))
    for x in reading["instructions"]:
        rows.append(_row("Instruction in a source", INSTRUCTION, x["source"], "instruction in a source",
                         [(x["source"], x["quote"])]))
    chosen = proposal(rows)
    settle = [r for r in rows if r["standing"] in SETTLE]
    summary = ["%s, the agenda of the %s on %s." % (aid, file["committee"], file["meeting_written_out"]),
               "%d parts, %s." % (len(rows), ("%d to check" % len(settle)) if settle else "nothing to check"),
               ("To settle first: %s." % "; ".join("%s, %s" % (r["part"], SETTLE[r["standing"]]) for r in settle))
               if settle else ALL_CLEAR,
               DECIDES[chosen]]
    return {"agenda_id": aid, "rows": rows, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "drafted_by": AUTHOR}


def render_reply(file, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, body, saved = _loaded(file), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The council system did not say that the check draft of %s was saved. No reply was written."
                         % file.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check draft of %s, version %s, does not hold the check draft that was built. No reply "
                         "was written. Read the drafts on the agenda before relying on any of them."
                         % (file.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [SAVED % draft["version"], "", HEADING, "",
                                                        "| # | %s | What the records show | The words | Source | Standing |"
                                                        % PART_HEADER, "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = "; ".join('"%s"' % _plain(q["words"]) for q in r["quotes"]) or "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], words, r["source"],
                                                         r["standing"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names AGD-4701"        prints the agenda's id
    print(find_agenda_id(" ".join(sys.argv[1:])))
