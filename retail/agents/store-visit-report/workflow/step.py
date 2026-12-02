"""Store Visit Report, the code steps of the workflow. Plain Python, standard library only.

The stores system gives a visit with its checklist, a score and a note for every item, and the area manager's notes as
free text. An item scored 1 or 0 is a finding on the standard the checklist gives for it: code lists those. The notes
are another matter. Whether a sentence says what was seen and which one standard covers it, or is too vague to tie to
one, is in the area manager's words, so one model step reads them. Code splits the notes into numbered sentences, the
model marks each one from a closed list and copies its words, and code holds that answer to the sentences and to the
standards before anything is saved. Code writes every row of the report from the visit's own words and the wording of
the standards.

The stores system does not hold the wording of the standards. The Brand Standards the checklist is scored against are
held here, in BRAND_STANDARDS, as the document numbers them. Put your own in their place.

find_visit(message, visits)          the one visit the message names, by its id or by its site, or a stop
prepare(visit, asked)                checks the read and builds the question the model answers
check_answer(visit, answer, asked)   holds the model's answer to the notes and the standards, or stops
save_body(visit, judged)             the fields of save_visit_report
render_reply(visit, judged, saved)   the reply, in the shape the agent's instructions set

visits is what list_site_visits returns, visit what get_site_visit returns and saved what save_visit_report returns.
A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

VISIT_ID = r"\bSV-\d{4}-\d{2}\b"
SITE_ID = r"\b[RS]-\d{3}\b"
AUTHOR = "Store Visit Report (workflow form)"
NOTHING = "No report was written and nothing was saved."
NOT_MINE = (r"\b(sign|signed|deadline|deadlines|judge|blame|responsible|owner|fix|fixed|give|set|coping|discipline|"
            r"warning|action|actions|fault|days to)\b")
CANNOT = "Cannot sign a report, set actions or judge a colleague. The area manager signs the report and owns the actions."
STANDARDS_DOCUMENT = "Brand Standards, version 2.0"
# The Brand Standards, version 2.0, by number, in the document's own words (retail/policy-library/brand-standards-v2.0.md).
BRAND_STANDARDS = {
    "BS-1.1": "The sign outside is clean and every part of it that lights up is lit.",
    "BS-1.2": "The entrance, the windows and the car park or pavement in front are free of litter.",
    "BS-1.3": "The opening hours on the door are the hours the site trades.",
    "BS-2.1": "A customer who reaches the counter or the till is greeted within 30 seconds.",
    "BS-2.2": "Every colleague in front of customers wears the full uniform and a name badge.",
    "BS-2.3": "When more than five customers wait at one open till, another till is opened.",
    "BS-3.1": "Floors, tables and counters are clean and dry. A spill is cleaned and signed at once.",
    "BS-3.2": "The customer toilets are checked every hour while the site trades, and the check sheet on the door is signed each time.",
    "BS-3.3": "No bin a customer can see is more than three-quarters full.",
    "BS-4.1": "Every product on the menu board or the shelf plan is on sale. A product that is out of stock carries an out-of-stock label.",
    "BS-4.2": "A product on display looks like its photograph in the product guide.",
    "BS-4.3": "No product on display is past the date on its label.",
    "BS-5.1": "The price on the shelf edge or the menu board is the price at the till.",
    "BS-5.2": "Only current promotional material is on show. Material for a promotion that has ended is taken down within 24 hours of its end.",
    "BS-6.1": "A fault in a piece of equipment is written in the maintenance log within the shift in which it is found.",
    "BS-6.2": "No equipment a customer uses is out of use for more than 7 days without a log entry and a date for its repair.",
    "BS-7.1": "Every fire exit is clear and unlocked while the site trades.",
    "BS-7.2": "A wet floor has a wet floor sign beside it until it is dry.",
    "BS-7.3": "The first aid box is sealed and fully stocked.",
    "BS-8.1": "The training record of every colleague on shift is up to date.",
    "BS-8.2": "The daily checks for the day before are signed.",
}
A_FINDING = "a finding"
TO_CLARIFY = "to clarify"
NOT_A_FINDING = "not a finding"
REPEATS = "repeats the checklist"
MARKS = (A_FINDING, TO_CLARIFY, NOT_A_FINDING, REPEATS)
QUOTE_LIMIT = 300
TEXT_KEYS = ("text", "result", "output", "content", "response")
READ_KEYS = ("site_id", "site_name", "town", "date", "time", "area_manager", "standards_document", "checklist", "score",
             "max_score", "notes")
NO_FINDING = "No finding. Every item on the checklist was scored as met, and the notes raise nothing against a standard."
NOTHING_TO_CLARIFY = "Nothing to clarify."
NOT_TIED = "Not tied to a standard."
ACTIONS = "For the area manager to set and agree with the site."
LAST_LINE = "The area manager signs this report and owns the actions."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_visit(message, visits):
    """The one visit the message names: by its visit id, or by its site id looked up in the list of visits. The ids are
    taken by their patterns from anywhere in the text, so the bare id, a sentence, the builder's test form and the
    published form as JSON are all read alike. A message that asks to sign, to set an action or a date, or to judge a
    colleague stops with the set sentences, and so does a message that names no visit, two visits, a site with no visit
    or a site with more than one."""
    text = " ".join(str(message or "").split())
    rows = (_loaded(visits) or {}).get("items") or []
    if re.search(NOT_MINE, re.sub(VISIT_ID + "|" + SITE_ID, " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = set(re.findall(VISIT_ID, text))
    for site in sorted(set(re.findall(SITE_ID, text))):
        held = sorted(r["visit_id"] for r in rows if r.get("site_id") == site)
        if named:
            continue
        if not held:
            raise SystemExit("The store records hold no visit to %s. %s" % (site, NOTHING))
        if len(held) > 1:
            raise SystemExit("%s has more than one visit: %s. Name one visit by its number. %s" % (site, ", ".join(held), NOTHING))
        named |= set(held)
    if len(named) != 1:
        raise SystemExit("The message must name one visit by its number, such as SV-2610-01. It names %s. %s"
                         % (", ".join(sorted(named)) if named else "none", NOTHING))
    return named.pop()


def checked_read(visit, asked=""):
    """The read of the visit, held to the visit asked for, to the parts the report is written from, and to the Brand
    Standards this step holds."""
    visit = _loaded(visit)
    if not isinstance(visit, dict) or not visit.get("visit_id"):
        raise SystemExit("The visit was not read. %s" % NOTHING)
    if asked and visit["visit_id"] != asked:
        raise SystemExit("The message names %s and the visit that was read is %s. %s" % (asked, visit["visit_id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in visit]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the report is written from. %s" % (visit["visit_id"], ", ".join(missing), NOTHING))
    if visit["standards_document"] != STANDARDS_DOCUMENT:
        raise SystemExit("%s is scored against %s, and this workflow holds the wording of %s. %s"
                         % (visit["visit_id"], visit["standards_document"], STANDARDS_DOCUMENT, NOTHING))
    numbers = [x.get("item_no") for x in visit["checklist"] if isinstance(x, dict)]
    if len(numbers) != len(visit["checklist"]) or len(numbers) != len(set(numbers)):
        raise SystemExit("The checklist of %s cannot be told apart by its item numbers. %s" % (visit["visit_id"], NOTHING))
    unknown = sorted({str(x.get("standard")) for x in visit["checklist"] if x.get("standard") not in BRAND_STANDARDS})
    if unknown:
        raise SystemExit("The checklist of %s names %s, which %s does not hold. %s"
                         % (visit["visit_id"], ", ".join(unknown), STANDARDS_DOCUMENT, NOTHING))
    return visit


def sentences(notes):
    """The area manager's notes, one sentence to an entry, as they are written."""
    text = _plain(notes)
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s] if text else []


def _from_checklist(visit):
    return [x for x in visit["checklist"] if x["score"] < x["max_score"]]


def prepare(visit, asked=""):
    """Check the read, then build what the model is given: the standards with their wording, the checklist items that
    are findings, and the notes as numbered sentences. It is given nothing else."""
    visit = checked_read(visit, asked)
    return {"visit_id": visit["visit_id"],
            "standards": [{"standard": k, "wording": v} for k, v in BRAND_STANDARDS.items()],
            "checklist_findings": [{"item_no": x["item_no"], "standard": x["standard"], "item": _plain(x.get("item")),
                                    "score": x["score"], "note": _plain(x.get("note"))} for x in _from_checklist(visit)],
            "sentences": [{"sentence": n, "text": s} for n, s in enumerate(sentences(visit["notes"]), start=1)]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "sentences" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("sentences"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list sentences. %s" % NOTHING)
    return answer


def _quote(says):
    """A quote as it is compared: one line, with an end mark copied after it taken off."""
    says = _plain(says)
    return says[:-1] if says[-1:] in ".!?" else says


def check_answer(visit, answer, asked=""):
    """Hold the model's answer to the notes and the standards: every sentence is marked once, in its order, with a mark
    of the list, and its words are copied from it; a finding names a standard this step holds; a sentence that repeats
    the checklist names an item that is a finding; a sentence to clarify or not a finding names nothing. Any fault stops
    the run."""
    visit = checked_read(visit, asked)
    answer = parse_answer(answer)
    held = sentences(visit["notes"])
    items = {x["item_no"]: x for x in _from_checklist(visit)}
    faults = []
    if answer.get("visit_id") != visit["visit_id"]:
        faults.append("it names visit %s and the visit read is %s" % (answer.get("visit_id"), visit["visit_id"]))
    rows = [row for row in answer["sentences"] if isinstance(row, dict)]
    if len(rows) != len(answer["sentences"]):
        faults.append("an entry of sentences is not an object")
    given = [row.get("sentence") for row in rows]
    for n in range(1, len(held) + 1):
        if given.count(n) != 1:
            faults.append("sentence %d is %s" % (n, "missing" if not given.count(n) else "given %d times" % given.count(n)))
    for n in sorted({str(x) for x in given if x not in range(1, len(held) + 1)}):
        faults.append("%s is not the number of a sentence of the notes" % n)
    if [x for x in given if x in range(1, len(held) + 1)] != sorted(set(given) & set(range(1, len(held) + 1))):
        faults.append("the sentences are not in the order of the notes")
    judged = {}
    for row in rows:
        n = row.get("sentence")
        if n not in range(1, len(held) + 1) or n in judged:
            continue
        mark, says = row.get("mark"), _quote(row.get("says"))
        standard, item = _plain(row.get("standard")), row.get("checklist_item") or 0
        if mark not in MARKS:
            faults.append('sentence %d has the mark "%s", which is not one of: %s' % (n, mark, ", ".join(MARKS)))
            continue
        if len(says) < 3 or len(says) > QUOTE_LIMIT or says not in held[n - 1]:
            faults.append("sentence %d is quoted with words it does not hold letter for letter" % n)
        if mark == A_FINDING:
            if standard not in BRAND_STANDARDS:
                faults.append('sentence %d is a finding on "%s", which is not a standard of %s' % (n, standard, STANDARDS_DOCUMENT))
            if item:
                faults.append("sentence %d is a finding from the notes and still names checklist item %s" % (n, item))
        elif mark == REPEATS:
            if item not in items:
                faults.append("sentence %d is said to repeat checklist item %s, which is not a finding of the checklist" % (n, item))
            if standard:
                faults.append("sentence %d repeats the checklist and still names the standard %s" % (n, standard))
        elif standard or item:
            faults.append("sentence %d is %s and still names a standard or an item" % (n, mark))
        judged[n] = {"sentence": n, "text": held[n - 1], "mark": mark, "standard": standard if mark == A_FINDING else "",
                     "checklist_item": item if mark == REPEATS else 0}
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"visit_id": visit["visit_id"], "sentences": [judged[n] for n in range(1, len(held) + 1)]}


def _standard_order(standard):
    return tuple(int(x) for x in standard[3:].split("."))


def findings(visit, judged):
    """Every finding, in the order of the standard numbers: the checklist items scored below the most, then the
    sentences of the notes marked a finding. Each is in the visit's own words."""
    visit = _loaded(visit)
    out = [{"standard": x["standard"], "source": "checklist", "checklist_item": x["item_no"], "what_was_found": _plain(x.get("note"))}
           for x in _from_checklist(visit)]
    out += [{"standard": s["standard"], "source": "notes", "checklist_item": 0, "what_was_found": s["text"]}
            for s in judged["sentences"] if s["mark"] == A_FINDING]
    return sorted(out, key=lambda f: (_standard_order(f["standard"]), f["source"] != "checklist", f["checklist_item"]))


def to_clarify(judged):
    return [s["text"] for s in judged["sentences"] if s["mark"] == TO_CLARIFY]


def summary_of(visit, judged):
    found, vague = findings(visit, judged), to_clarify(judged)
    if not found:
        out = "No finding."
    else:
        listed = sum(1 for f in found if f["source"] == "checklist")
        out = "%d finding%s: %d from the checklist and %d from the notes." % (
            len(found), "" if len(found) == 1 else "s", listed, len(found) - listed)
    if not vague:
        return out + " " + NOTHING_TO_CLARIFY
    return out + " %d sentence%s of the notes to clarify with the area manager." % (len(vague), "" if len(vague) == 1 else "s")


def save_body(visit, judged):
    """The fields of save_visit_report, each given to the Tool step as its own argument."""
    visit = _loaded(visit)
    return {"visit_id": visit["visit_id"], "findings": findings(visit, judged), "to_clarify": to_clarify(judged),
            "summary": summary_of(visit, judged), "drafted_by": AUTHOR}


def render_reply(visit, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the report that was built was saved."""
    visit, saved = _loaded(visit), _loaded(saved)
    body = save_body(visit, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The store records did not say that the report of %s was saved. No reply was written. %s"
                         % (visit["visit_id"], said))
    if any(draft.get(k) != body[k] for k in ("findings", "to_clarify", "summary", "drafted_by")):
        raise SystemExit("The saved report of %s, version %s, does not hold the report that was built. No reply was written. "
                         "Read the reports on the visit before relying on any of them." % (visit["visit_id"], draft["version"]))
    scores = {x["item_no"]: x["score"] for x in visit["checklist"]}
    out = ["Visit %s" % visit["visit_id"], "Site %s, %s, %s" % (visit["site_id"], _plain(visit["site_name"]), _plain(visit["town"])),
           "Date %s at %s" % (visit["date"], visit["time"]), "Area manager %s" % _plain(visit["area_manager"]),
           "Score %s out of %s" % (visit["score"], visit["max_score"]), "", "Findings", ""]
    if body["findings"]:
        out += ["| # | Standard | Wording of the standard | Where it comes from | What was found |", "|---|---|---|---|---|"]
        out += ["| %d | %s | %s | %s | %s |" % (n, f["standard"], _plain(BRAND_STANDARDS[f["standard"]]),
                                               "Checklist item %d, scored %d" % (f["checklist_item"], scores[f["checklist_item"]])
                                               if f["source"] == "checklist" else "Notes", _plain(f["what_was_found"]))
                for n, f in enumerate(body["findings"], start=1)]
    else:
        out.append(NO_FINDING)
    out += ["", "To clarify with the area manager", ""]
    out += ['"%s" %s' % (s, NOT_TIED) for s in body["to_clarify"]] or [NOTHING_TO_CLARIFY]
    out += ["", "Actions", ACTIONS, "",
            "Draft: version %s of the report is saved for visit %s. Nothing in the visit was changed." % (draft["version"], visit["visit_id"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py visit.json answer.json     prints the body of the save
    import sys
    read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
    print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
