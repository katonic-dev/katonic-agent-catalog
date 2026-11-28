"""Regulatory Monitoring, the code steps of the workflow form. Plain Python, standard library only.

The model's judgement is the finding on one publication and the obligations of the register it bears on. It gives
that judgement with words copied from the publication and from the register, and writes no sentence of its own.
The conduct system counts every day and names every owner. The code here does the rest:

find_publication_id(message)                          the one publication id in the message
prepare(feed, register, asked_for)                    checks what was read and builds the question the model answers
check_answer(feed, register, asked_for, answer)       holds the model's answer to what was read, or stops
save_body(feed, register, judged)                     the body of save_regulatory_impact_note
render_reply(feed, register, judged, saved)           the reply, in the shape the chat form's instructions set

feed is what list_regulatory_publications returns, register what get_obligations_register returns and saved what
save_regulatory_impact_note returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run.
"""
import json
import re
import sys
from datetime import date

PUBLICATION_ID = r"\bPUB-\d{4}\b"
REFERENCE = r"\b(?:%s)-[A-Z]{1,3}-\d{4}-\d{2}\b"      # a regulator's own reference, after the ids of the regulators the feed names
FINDINGS = {"bears on": "bears_on_an_obligation", "consultation only": "consultation_only", "does not apply": "does_not_apply",
            "duplicate": "duplicate_of_an_earlier_publication", "no matching obligation": "no_matching_obligation"}   # the closed list
WITH_OBLIGATIONS = ("bears on", "consultation only")       # the findings for which the model names obligations
WITH_GROUND = ("consultation only", "does not apply", "duplicate")    # the findings that rest on one sentence of the publication
PROPOSAL_KIND = "consultation_paper"
QUOTE_SHORTEST, QUOTE_LONGEST = 10, 400
AUTHOR = "Regulatory Monitoring (workflow form)"
NOTHING = "Nothing was mapped or saved."
NOT_AN_OPINION = ("The note says what the publication and the register say. It is not an opinion on the law, and the regulatory "
                  "change owner decides what changes in the register.")
SILENT = "The register is silent. Compliance decides whether a new obligation is needed."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(code):
    """A code of the system in plain words, with no underscore."""
    return str(code).replace("_", " ")


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_publication_id(message):
    """The one publication id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PUBLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one publication by its id, for example PUB-7301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def publication(feed, publication_id):
    """The one item of the feed with this id, or nothing."""
    items = feed.get("items") if isinstance(feed, dict) else None
    return next((p for p in items or [] if isinstance(p, dict) and p.get("publication_id") == publication_id), None)


def obligations(register):
    """The obligations of the register, by id, in the register's order."""
    items = register.get("items") if isinstance(register, dict) else None
    return {o["obligation_id"]: o for o in items or [] if isinstance(o, dict) and o.get("obligation_id")}


def items_named(feed, pub):
    """What the text of the publication names by a regulator's reference: the other items of the feed it names, and
    the references it names that the feed does not hold."""
    text = _plain(pub.get("text"))
    held = [p for p in feed["items"] if p.get("reference") and p["publication_id"] != pub["publication_id"]
            and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(p["reference"]), text)]
    ids = [r.get("regulator_id") for r in feed.get("regulators_named") or [] if isinstance(r, dict) and r.get("regulator_id")]
    known = {p.get("reference") for p in feed["items"]}
    others = [ref for ref in dict.fromkeys(re.findall(REFERENCE % "|".join(re.escape(i) for i in ids), text)) if ref not in known] if ids else []
    return held, others


def date_sentences(pub):
    """The system's sentence on each date of the publication other than the day it was published, in full."""
    return [_plain(k["sentence"]) for k in pub.get("key_dates") or [] if k.get("what") != "published"]


def owner_of(obligation):
    """The owner as the register names them: the role, a comma and the name."""
    return "%s, %s" % (obligation["owner"]["role"], obligation["owner"]["name"])


def _checked_reads(feed, register, asked_for):
    """The publication asked for, and the obligations by id. Stops when a read is not there or does not hold together."""
    if not isinstance(feed, dict) or not isinstance(feed.get("items"), list) or not feed["items"]:
        raise SystemExit("The feed of publications was not read. %s" % NOTHING)
    pub = publication(feed, asked_for)
    if not pub:
        raise SystemExit("The conduct system holds no publication with the id %s. %s" % (asked_for, NOTHING))
    register_of = obligations(register)
    if not register_of or len(register_of) != len(register.get("items") or []):
        raise SystemExit("The obligations register was not read whole, each obligation once. No publication was mapped. %s" % NOTHING)
    if pub.get("status") == "noted_earlier":
        noted = pub.get("noted_earlier") or {}
        raise SystemExit("%s was noted earlier%s%s. An item noted earlier gets no note of its own. %s" % (
            asked_for, ", on %s" % long_date(noted["noted_on"]) if noted.get("noted_on") else "",
            ", against %s" % ", ".join(noted["obligation_ids"]) if noted.get("obligation_ids") else "", NOTHING))
    dates = [k for k in pub.get("key_dates") or [] if isinstance(k, dict) and k.get("what") and _plain(k.get("sentence"))]
    if pub.get("status") != "new" or not _plain(pub.get("text")) or not pub.get("published") or not pub.get("reference") \
            or len(dates) != len(pub.get("key_dates") or [None]):
        raise SystemExit("The read of %s does not hold together: it is not a new item with a reference, a text, the day it was published "
                         "and a sentence for each of its dates. No publication was mapped. %s" % (asked_for, NOTHING))
    return pub, register_of


def prepare(feed, register, asked_for):
    """Check the two reads, then build what the model is given: the publication, the items of the feed its text names,
    the lines the insurer writes and the obligations. It is given no date count and no owner."""
    feed, register = _loaded(feed), _loaded(register)
    pub, register_of = _checked_reads(feed, register, asked_for)
    held, others = items_named(feed, pub)
    return {
        "publication": {"publication_id": pub["publication_id"], "regulator": pub.get("regulator", ""), "reference": pub["reference"],
                        "kind": _words(pub.get("kind", "")), "title": pub.get("title", ""), "text": pub["text"]},
        "items_of_the_feed_the_text_names": [
            {"publication_id": p["publication_id"], "reference": p["reference"], "kind": _words(p.get("kind", "")), "title": p.get("title", ""),
             "text": p.get("text", ""), "noted_against": list((p.get("noted_earlier") or {}).get("obligation_ids") or [])} for p in held],
        "references_the_feed_does_not_hold": others,
        "lines_of_business_the_insurer_writes": list(feed.get("lines_of_business_written") or []),
        "lines_note": feed.get("lines_note", ""),
        "obligations": [{"obligation_id": o["obligation_id"], "heading": o.get("heading", ""), "text": o["text"], "source": o.get("source", ""),
                         "lines_of_business": o.get("lines_of_business", "")} for o in register_of.values()],
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "finding" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or "finding" not in answer or not isinstance(answer.get("obligations"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a finding and a list named obligations. %s" % NOTHING)
    return answer


def check_answer(feed, register, asked_for, answer):
    """Hold the model's answer to the publication and the register that were read. Returns the judgement as code will
    use it: the finding, the obligations with the words of the publication for each, the earlier item, and the quotes.
    Any fault stops the run before the save."""
    feed, register, answer = _loaded(feed), _loaded(register), parse_answer(answer)
    pub, register_of = _checked_reads(feed, register, asked_for)
    text = _plain(pub["text"])
    held = {p["publication_id"]: p for p in items_named(feed, pub)[0]}
    finding = answer.get("finding")
    faults = []

    def quoted(name, needed):
        quote = _plain(answer.get(name))
        if not quote and not needed:
            return ""
        if not QUOTE_SHORTEST <= len(quote) <= QUOTE_LONGEST:
            faults.append("the words given as %s are not between %d and %d characters long" % (name, QUOTE_SHORTEST, QUOTE_LONGEST))
        elif quote not in text:
            faults.append("the words given as %s are not in the publication word for word" % name)
        return quote

    if answer.get("publication_id") != pub["publication_id"]:
        faults.append("it names publication %s and the publication read is %s" % (answer.get("publication_id"), pub["publication_id"]))
    if finding not in FINDINGS:
        raise SystemExit('The model\'s answer was not accepted: it has the finding "%s", which is not one of: %s. %s' % (finding, ", ".join(FINDINGS), NOTHING))
    if pub.get("kind") == PROPOSAL_KIND and finding in ("bears on", "no matching obligation"):
        faults.append('the publication is a consultation paper, which is a proposal, and it is given the finding "%s"' % finding)
    judged = {"publication_id": pub["publication_id"], "finding": finding, "says": quoted("says", True), "ground": quoted("ground", finding in WITH_GROUND),
              "unchanged": quoted("unchanged", False) if finding in WITH_OBLIGATIONS else "",
              "condition": quoted("condition", False) if finding in ("bears on", "no matching obligation") else "",
              "line": "", "related": "", "obligation_ids": [], "quotes": {}}

    entries = [e for e in answer["obligations"] if isinstance(e, dict)]
    if len(entries) != len(answer["obligations"]):
        faults.append("an entry of obligations is not an object")
    if finding not in WITH_OBLIGATIONS and answer["obligations"]:
        faults.append('the finding "%s" names no obligation, and obligations are given' % finding)
    elif finding == "bears on" and not entries:
        faults.append('the finding "bears on" names no obligation')
    elif finding in WITH_OBLIGATIONS:
        for e in entries:
            oid, quote = _plain(e.get("obligation_id")), _plain(e.get("publication_quote"))
            if oid not in register_of:
                faults.append("%s is not an obligation of the register" % (oid or "(nothing)"))
                continue
            if oid in judged["quotes"]:
                faults.append("obligation %s is given twice" % oid)
            if _plain(e.get("obligation_text")) != _plain(register_of[oid]["text"]):
                faults.append("the text of obligation %s is not given word for word" % oid)
            if not QUOTE_SHORTEST <= len(quote) <= QUOTE_LONGEST:
                faults.append("the words of the publication given for obligation %s are not between %d and %d characters long" % (oid, QUOTE_SHORTEST, QUOTE_LONGEST))
            elif quote not in text:
                faults.append("the words of the publication given for obligation %s are not in it word for word" % oid)
            judged["quotes"][oid] = quote
        judged["obligation_ids"] = [oid for oid in register_of if oid in judged["quotes"]]

    related = _plain(answer.get("related_publication_id"))
    if related and finding in ("does not apply", "no matching obligation"):
        faults.append('the finding "%s" names no earlier publication, and %s is given' % (finding, related))
    elif related and related not in held:
        faults.append("%s is not an item of the feed that the text of the publication names by its reference" % related)
    elif finding == "duplicate" and not related:
        faults.append("a duplicate must name the earlier publication it repeats")
    elif related:
        judged["related"] = related
        if finding == "duplicate":
            earlier = held[related]
            if not str(earlier.get("published") or "") < str(pub["published"]):
                faults.append("%s was not published before %s, so this cannot repeat it" % (related, pub["publication_id"]))
            if earlier["reference"] not in judged["ground"]:
                faults.append("the words given as ground do not name %s, the reference of %s" % (earlier["reference"], related))
            noted = list((earlier.get("noted_earlier") or {}).get("obligation_ids") or [])
            if [oid for oid in noted if oid not in register_of]:
                faults.append("%s was noted against an obligation the register does not hold" % related)
            judged["obligation_ids"] = noted

    if finding == "does not apply":
        line, written = _plain(answer.get("line_of_business")), [str(w).lower() for w in feed.get("lines_of_business_written") or []]
        if not 3 <= len(line) <= 60 or line not in judged["ground"]:
            faults.append("the line of business is not a few words from inside the words given as ground")
        elif [w for w in written if w in line.lower()]:
            faults.append("the publication is said to be only for %s, and the system says the insurer writes %s"
                          % (line, ", ".join(w for w in written if w in line.lower())))
        judged["line"] = line
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return judged


def _named(register_of, oid):
    """An obligation as the finding line names it: id, heading and owner."""
    return "%s, %s, owner %s" % (oid, register_of[oid].get("heading", ""), owner_of(register_of[oid]))


def note_lines(feed, register, judged):
    """The first three lines of the summary: the publication, what it says with the system's sentences on its dates,
    and the finding. The note that is saved holds the same three."""
    pub, register_of = publication(feed, judged["publication_id"]), obligations(register)
    held = {p["publication_id"]: p for p in items_named(feed, pub)[0]}
    named = [_named(register_of, oid) for oid in judged["obligation_ids"]]
    finding = judged["finding"]
    if finding == "bears on":
        line = "Finding: bears on %s." % "; ".join(named)
    elif finding == "consultation only":
        line = "Finding: consultation only. It is a proposal and not a rule yet, and nothing changes now. If adopted it would bear on %s." % (
            "; ".join(named) or "no obligation of the register")
    elif finding == "does not apply":
        line = 'Finding: does not apply. The publication is only for %s: "%s" %s' % (judged["line"], judged["ground"], _plain(feed.get("lines_note")))
    elif finding == "duplicate":
        line = "Finding: duplicate of %s (%s). Nothing new: %s." % (
            judged["related"], held[judged["related"]]["reference"],
            "%s %s" % ("; ".join(named), "stands as it is" if len(named) == 1 else "stand as they are") if named
            else "the earlier item was noted against no obligation")
    else:
        line = "Finding: no matching obligation. No obligation of the register covers this publication. Compliance decides whether a new obligation is needed."
    return ['%s: %s, %s, %s, "%s", published %s.' % (pub["publication_id"], pub.get("regulator", ""), pub["reference"], _words(pub.get("kind", "")),
                                                    _plain(pub.get("title")), long_date(pub["published"])),
            " ".join(['It says: "%s"' % judged["says"]] + date_sentences(pub)), line]


def table_rows(feed, register, judged):
    """The rows of the table, without their number: publication, obligation, owner, what changes, mark, note."""
    pub, register_of = publication(feed, judged["publication_id"]), obligations(register)
    held, others = items_named(feed, pub)
    held = {p["publication_id"]: p for p in held}
    finding, dates = judged["finding"], " ".join(date_sentences(pub))
    cell = "%s: %s %s" % (pub["publication_id"], pub["reference"], _plain(pub.get("title")))
    point = 'A point for compliance, a condition the records do not settle: "%s"' % judged["condition"] if judged["condition"] else ""
    related = held.get(judged["related"])
    if finding == "bears on":
        parts = ["Amends %s (%s)." % (related["publication_id"], related["reference"])] if related else []
        parts += ["Names %s (%s)." % (p["publication_id"], p["reference"]) for p in held.values() if p is not related]
        parts += ["Names %s, which the feed does not hold." % ref for ref in others]
        parts += ['Unchanged, in the words of the publication: "%s"' % judged["unchanged"]] if judged["unchanged"] else []
        note = " ".join(parts + ([point] if point else [])) or "-"
    elif finding == "consultation only":
        note = "A proposal. Not a rule yet."
    elif finding == "does not apply":
        note = _plain(feed.get("lines_note")) or "-"
    elif finding == "duplicate":
        noted_on = (related.get("noted_earlier") or {}).get("noted_on")
        note = "Repeats %s (%s)%s. Nothing new." % (related["publication_id"], related["reference"], ", noted on %s" % long_date(noted_on) if noted_on else "")
    else:
        note = " ".join([SILENT] + ([point] if point else []))
    rows = []
    for oid in judged["obligation_ids"] or [""]:
        o = register_of.get(oid)
        if finding == "bears on":
            changes = 'The register says: "%s" The publication says: "%s" %s' % (_plain(o["text"]), judged["quotes"][oid], dates)
        elif finding == "consultation only":
            says_now = 'The register says now: "%s" ' % _plain(o["text"]) if o else ""
            changes = 'Proposed: "%s" %sNothing changes now. %s' % (judged["quotes"][oid] if o else judged["says"], says_now, dates)
        elif finding == "no matching obligation":
            changes = 'The publication asks: "%s" %s' % (judged["says"], dates)
        else:
            changes = "Nothing"
        rows.append((cell, "%s: %s" % (oid, o.get("heading", "")) if o else "-", owner_of(o) if o else "-", changes.strip(), finding, note))
    return rows


def proposal(judged):
    """The last line of the reply, one of the five forms the instructions give."""
    ids = ", ".join(judged["obligation_ids"])
    return {"bears on": "Proposal: note against %s, for the regulatory change owner to confirm" % ids,
            "consultation only": "Proposal: consultation only, nothing changes now; would bear on %s; for the regulatory change owner to watch" % (ids or "no obligation"),
            "does not apply": "Proposal: does not apply, no change to the register; for the regulatory change owner to confirm",
            "duplicate": "Proposal: duplicate of %s, nothing new; for the regulatory change owner to confirm" % judged["related"],
            "no matching obligation": "Proposal: no matching obligation, for compliance to decide whether a new obligation is needed"}[judged["finding"]]


def save_body(feed, register, judged):
    """The body of save_regulatory_impact_note: the finding, the obligations, the earlier item, the note and the author."""
    feed, register = _loaded(feed), _loaded(register)
    rows = table_rows(feed, register, judged)
    note = note_lines(feed, register, judged)
    if judged["finding"] in WITH_OBLIGATIONS:
        note += [row[3] for row in rows]                 # what changes, for each obligation
    if rows[0][5] != "-" and rows[0][5] not in " ".join(note):
        note.append(rows[0][5])
    note.append("This note sets out what the publication and the register say. It is not an opinion on the law.")
    return {"finding": FINDINGS[judged["finding"]], "obligation_ids": list(judged["obligation_ids"]),
            "related_publication_id": judged["related"], "note": " ".join(note), "drafted_by": AUTHOR}


def render_reply(feed, register, judged, saved):
    """The reply in the chat form's shape for one publication. Every date sentence and every owner is the system's."""
    feed, register, saved = _loaded(feed), _loaded(register), _loaded(saved)
    pub, register_of = publication(feed, judged["publication_id"]), obligations(register)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The conduct system did not say that the impact note on %s was saved. No reply was written." % pub["publication_id"])
    body = save_body(feed, register, judged)
    owners = [{"obligation_id": oid, "heading": register_of[oid].get("heading"), "owner": register_of[oid]["owner"]} for oid in judged["obligation_ids"]]
    if [draft.get(k) for k in ("finding", "obligation_ids", "note", "drafted_by")] != [body[k] for k in ("finding", "obligation_ids", "note", "drafted_by")] \
            or (draft.get("related_publication_id") or "") != body["related_publication_id"] \
            or draft.get("owners_from_the_register") != owners or draft.get("dates_worked_out_by_the_system") != pub.get("key_dates"):
        raise SystemExit("The impact note saved on %s, version %s, is not the note that was checked, or its owners and dates are not the ones "
                         "that were read. No reply was written. Read the notes saved on the publication before relying on any of them."
                         % (pub["publication_id"], draft["version"]))
    out = ["Summary"] + note_lines(feed, register, judged)
    out += [NOT_AN_OPINION, "Saved: the draft impact note was saved as version %s." % draft["version"],
            "", "Draft impact note. For the regulatory change owner. Not issued.", "",
            "| # | Publication | Obligation | Owner | What changes | Mark | Note |", "|---|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in row) + " |" for n, row in enumerate(table_rows(feed, register, judged), start=1)]
    out += ["", proposal(judged)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py feed.json register.json PUB-7301 answer.json   prints the body of the save
    # python step.py "a message that names PUB-7301"                prints the publication id
    if len(sys.argv) == 5:
        read = [json.load(open(path, encoding="utf-8")) for path in (sys.argv[1], sys.argv[2], sys.argv[4])]
        prepare(read[0], read[1], sys.argv[3])
        print(json.dumps(save_body(read[0], read[1], check_answer(read[0], read[1], sys.argv[3], read[2])), indent=1))
    else:
        print(find_publication_id(" ".join(sys.argv[1:])))
