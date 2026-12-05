"""Disclosure Redaction Proposal, the code steps of the workflow. Plain Python, standard library only.

The authority's case system holds the records an information officer marked for release on a request, each with its text
as held and the notes the authority holds on parts of it; the exemptions a part may be redacted under (EX-1, EX-2, EX-8);
and every resident and member of staff of the registry named in the texts, with whether EX-1 protects them. What it
cannot do is read the texts for the passages to redact. That is the one model step. Code holds the model's answer to the
records (every passage in its record, every exemption one of the list, EX-2 and EX-8 only where a note of the record rests
them, no EX-1 passage that names a person EX-1 does not protect, and every protected person's name inside an EX-1
passage), prints the whole sentence that holds each passage, and writes every row, the proposal and every line of the
summary.

find_request_id(message)                 the one information request id in the message
checked_read(case, asked_for)            holds the read to the request asked for, or stops
question(case)                           the question for the model: the exemptions and the records' texts, as JSON text
parse_answer(answer)                     the model's answer as a dict
check_answer(case, answer)               holds the answer to the records, or stops; gives each passage marked
proposal_rows(case, checked)             the rows of the table: each passage marked, then each record with none
proposal(case, checked)                  the one proposal, by the first rule of the instructions that holds
save_body(case, checked)                 the arguments of save_redaction_proposal
render_reply(case, checked, saved)       the reply, in the shape the agent's instructions set

case is what get_release_texts returns, answer what the model step gives and saved what save_redaction_proposal returns.
A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bFOI-\d{4}\b"
AUTHOR = "Disclosure Redaction Proposal (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft redaction proposal. For the information officer. Nothing is redacted or released."
QUALIFIED = ("for the information officer, passages are marked under a qualified exemption: a public interest test is "
             "needed before release")
MARKED = "for the information officer, passages are marked for redaction: check each before release"
CLEAN = "for the information officer, nothing is marked: the records can be released as they are"
TO_REDACT = "to redact"
NOTHING_TO_REDACT = "nothing to redact"
END_MARKS = " .,;:!?\"'“”‘’"
TELEPHONE = re.compile(r"(?<![0-9])[0-9]{4} [0-9]{3} [0-9]{3}(?![0-9])")   # a number as the records write one
READ_KEYS = ("id", "records", "part_exemptions", "people_named", "added_by_the_authority")
WORKED_KEYS = ("case_line", "for_whom", "sentence")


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


def find_request_id(message):
    """The one information request id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REQUEST_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one information request by its id, for example FOI-6301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the records marked for release, held to the request asked for and to the parts the draft is written
    from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the records marked for release did not come back as one information request. %s"
                         % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the draft is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not case["records"] or not case["part_exemptions"]:
        raise SystemExit("The read of %s gives no record marked for release or no exemption. %s" % (case["id"], NOTHING))
    return case


def question(case):
    """What the model is given: the request's id and text, the exemptions a part may be redacted under, the people named
    with whether EX-1 protects them, and each record's text with its notes."""
    case = _loaded(case)
    return {"request_id": case["id"], "request": _plain(case.get("request_text")),
            "exemptions": [{"id": e["id"], "title": e["title"], "exemption": _plain(e["exemption"])}
                           for e in case["part_exemptions"]],
            "people_named": [{"name": p["name"], "protected_by_ex1": p["protected_by_ex1"], "why": _plain(p["sentence"])}
                             for p in case["people_named"]],
            "records": [{"record": r["record_id"], "title": r["title"], "text": _plain(r["text"]),
                         "notes": [{"exemption": n.get("exemption"), "note": _plain(n["text"])} for n in r["notes"]]}
                        for r in case["records"]]}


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
            raise SystemExit("The reading of the records is not one JSON object, so nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The reading of the records is not one JSON object, so nothing was saved.")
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


def check_answer(case, answer):
    """The model's answer held to the records: the request is the one read; every passage is in the record it names,
    once; every exemption is one of the list; EX-2 and EX-8 only where a note of that record rests on them; no EX-1
    passage names a person EX-1 does not protect; every protected person's name in a record is inside an EX-1 passage
    of that record; every note of a record under EX-2 or EX-8 has a passage of that record marked under it; and every
    telephone number in a record is inside a passage marked. Gives each passage marked, in the order of the records and of the text, with the whole sentence that
    holds it. Any fault stops the run before the save."""
    case, answer = _loaded(case), parse_answer(answer)
    records = {r["record_id"]: r for r in case["records"]}
    allowed = [e["id"] for e in case["part_exemptions"]]
    faults, kept, seen = [], [], set()
    if _bare(answer.get("request_id")) != case["id"]:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("request_id")) or "no request", case["id"]))
    given = answer.get("marks")
    if not isinstance(given, list):
        faults.append("the answer must give the marks as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        rid, eid, quote = _bare(item.get("record")).upper(), _bare(item.get("exemption")).upper(), _bare(item.get("quote"))
        if rid not in records:
            faults.append("%s is not a record marked for release on %s" % (rid or "a record with no id", case["id"]))
            continue
        if eid not in allowed:
            faults.append("a passage of %s is marked under %s, which is not an exemption a part may be redacted under"
                          % (rid, eid or "no exemption"))
            continue
        text = _plain(records[rid]["text"])
        held = whole_sentence(text, quote)
        if not held:
            faults.append("the passage marked under %s in %s is not in that record" % (eid, rid))
            continue
        if (rid, quote) in seen:
            faults.append("a passage of %s is marked twice" % rid)
            continue
        if eid != "EX-1" and not any(n.get("exemption") == eid for n in records[rid]["notes"]):
            faults.append("%s holds no note under %s, so no passage of it can be marked under %s" % (rid, eid, eid))
            continue
        named = [p for p in case["people_named"] if p["name"] in quote and not p["protected_by_ex1"]]
        if eid == "EX-1" and named:
            faults.append("the passage marked under EX-1 in %s names %s %s, whom EX-1 does not protect"
                          % (rid, named[0]["id"], named[0]["name"]))
            continue
        seen.add((rid, quote))
        kept.append({"record": rid, "exemption": eid, "quote": quote, "sentence": held, "at": text.find(quote)})
    for p in case["people_named"]:
        for rid in p["named_in"] if p["protected_by_ex1"] else []:
            if not any(k["record"] == rid and k["exemption"] == "EX-1" and p["name"] in k["quote"] for k in kept):
                faults.append("%s %s is named in %s and no passage marked under EX-1 holds the name" % (p["id"], p["name"], rid))
    for rid, record in records.items():
        marked = [k for k in kept if k["record"] == rid]
        for eid in sorted({n.get("exemption") for n in record["notes"] if n.get("exemption") in allowed}):
            if not any(k["exemption"] == eid for k in marked):
                faults.append("%s holds a note under %s and no passage of it is marked under %s" % (rid, eid, eid))
        for number in TELEPHONE.findall(_plain(record["text"])):
            if not any(number in k["quote"] for k in marked):
                faults.append("%s holds a telephone number and no passage marked holds it" % rid)
    if faults:
        raise SystemExit("The reading of the records of %s was refused, so nothing was saved: %s."
                         % (case["id"], "; ".join(faults)))
    order = [r["record_id"] for r in case["records"]]
    kept.sort(key=lambda k: (order.index(k["record"]), k["at"]))
    return {"marks": [{k: v for k, v in m.items() if k != "at"} for m in kept]}


def _grounds(case, record, mark):
    """Why the passage may be redacted, in the system's words: the note it rests on, or the person EX-1 protects."""
    if mark["exemption"] != "EX-1":
        note = next(n for n in record["notes"] if n.get("exemption") == mark["exemption"])
        return _sentence(note["text"])
    people = [p for p in case["people_named"] if p["protected_by_ex1"] and p["name"] in mark["quote"]]
    if people:
        return _sentence(people[0]["sentence"])
    return "the passage is personal information of a living person other than the requester."


def proposal_rows(case, checked):
    """Every row of the table: each passage marked, in the order of the records and of the text, then each record with
    nothing marked."""
    titles = {r["record_id"]: r for r in case["records"]}
    exemptions = {e["id"]: e["title"] for e in case["part_exemptions"]}
    rows = []
    for m in checked["marks"]:
        r = titles[m["record"]]
        rows.append({"part": _cell("%s %s" % (r["record_id"], r["title"])),
                     "what_the_records_show": _cell('Redact "%s" in: "%s" %s, %s: %s' % (
                         m["quote"], _plain(m["sentence"]), m["exemption"], exemptions[m["exemption"]].lower(),
                         _grounds(case, r, m))),
                     "source": m["exemption"], "standing": TO_REDACT})
    marked = {m["record"] for m in checked["marks"]}
    for r in case["records"]:
        if r["record_id"] not in marked:
            rows.append({"part": _cell("%s %s" % (r["record_id"], r["title"])),
                         "what_the_records_show": "Nothing marked: the record is released as it is.", "source": "-",
                         "standing": NOTHING_TO_REDACT})
    return rows


def proposal(case, checked):
    """The first of the instructions' three proposals that holds."""
    qualified = {e["id"] for e in case["part_exemptions"] if e["qualified"]}
    if any(m["exemption"] in qualified for m in checked["marks"]):
        return QUALIFIED
    if checked["marks"]:
        return MARKED
    return CLEAN


def summary_lines(case, checked):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    marks = checked["marks"]
    by = ", ".join("%s %d" % (e["id"], sum(1 for m in marks if m["exemption"] == e["id"])) for e in case["part_exemptions"]
                   if any(m["exemption"] == e["id"] for m in marks))
    clean = [r["record_id"] for r in case["records"] if not any(m["record"] == r["record_id"] for m in marks)]
    found = ("Marked: %d passage%s (%s)." % (len(marks), "" if len(marks) == 1 else "s", by) if marks else "Nothing marked.")
    if clean and marks:
        found += " Nothing marked in %s." % ", ".join(clean)
    decides = {QUALIFIED: "The information officer weighs the public interest and decides each passage before release.",
               MARKED: "The information officer checks each passage and decides what is redacted before release.",
               CLEAN: "The information officer decides whether the records are released as they are."}
    lines = [_sentence(worked["case_line"]), _sentence(worked["sentence"]), found, decides[proposal(case, checked)]]
    return [_plain(line) for line in lines]


def save_body(case, checked):
    """The arguments of save_redaction_proposal: the request's id, which the tool puts in the path, then each field of
    the body by itself."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": proposal_rows(case, checked), "proposal": proposal(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_reply(case, checked, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the redaction proposal of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("request_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved redaction proposal of %s, version %s, does not hold the proposal that was built. No "
                         "reply was written. Read the proposals on the request before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, checked) + [
        "Saved: version %s of the redaction proposal is saved as a draft. The request and its records are unchanged."
        % draft["version"], "", HEADING, "", "| # | Record | Passage to redact | Exemption | Standing |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json answer.json                  prints the arguments of the save
    # py step.py "a message that names FOI-6301"        prints the request's id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = checked_read(json.load(open(sys.argv[1], encoding="utf-8")))
        answer = json.load(open(sys.argv[2], encoding="utf-8"))
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
