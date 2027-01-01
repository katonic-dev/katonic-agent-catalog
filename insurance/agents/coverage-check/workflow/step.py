"""Coverage Check, the code steps of the workflow. Plain Python, standard library only.

One model agent does the reading. The coverage reader reads the claim as it was filed, chooses which documents to open,
reads the policy with its endorsements, the wording and the handling guide, has the claims system work out the dates,
and sets the loss against the wording clause by clause: a mark for each clause and endorsement that bears on the loss,
what the file shows in its own words, the words of the file it rests on, where the wording is silent, and what rule HG-7
gives on recovery. Code holds the answer to the fixed reads of the graph: the claim's whole file, the policy, the
wording, the handling guide and the dates the claims system worked out. Every clause and endorsement is quoted letter
for letter, every quote is in the record it names, every document a row names is quoted, every id is one the reads
hold, and every figure and date of the model's own sentences stands in a record of that row. Code then takes the
position by the pack's rule, builds the body of the save and writes the reply.

find_claim_id(message)                                    the one claim id in the message
check_reads(claim, policy, wording, guide, dates, asked_for)   holds the five reads to the claim asked for, or stops
case_of(claim, policy, wording, guide, dates, asked_for)   the fixed reads as one case, held together, or stops
parse_answer(answer)                                      the reader's answer as a dict
answer_faults(case, answer)                               the answer held to the case: the reading and its faults
first_answer_check(case, answer)                          the first check, and the message of the second reading
final_answer(case, first, second)                         the reading the rest uses: the first where it passed, else the second
save_body(judged)                                         the body of save_coverage_check
render_reply(case, judged, saved)                         the reply, in the shape the claims assessment desk reads

claim is what get_claim returns, policy what get_policy returns, wording what get_policy_wording returns, guide what
get_claims_handling_guide returns, dates what calculate_claim_dates returns, answer the agent step's text and saved what
save_coverage_check returns. Whether the policy was in force on the date of the loss is the claims system's answer:
when it was not, the reader gives no row and code writes the one row. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.

The repair pass: the first check stops nothing on a fault of the answer. It names the faults, and the graph hands them
back to the reader once, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
IDS = r"\b(?:DOC|POL|CLM|END)-[0-9A-Z-]*[0-9A-Z]"       # an id of a claim, a document, a line, a policy or an endorsement
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-[A-Z]?\d+)*\b"
RULE = r"\bHG-\d+"
CLAUSE_CITED = r"\b[Cc]lauses? (\d+\.\d+)"
SECTIONS = ("1.", "2.", "3.", "4.", "5.")               # covered, not covered, the most that is paid, the deductible, conditions
NO_CLAUSE = "no clause"
NO_CLAUSE_SAYS = "No clause of the wording speaks of this"
POLICY_PERIOD = "policy period"
ENDORSEMENT = "endorsement"
MARKS = ("applies", "does not apply", "excludes", "limits", "condition met", "condition not met", "cannot tell", "wording silent")
MARKS_OF = {"1": ("applies", "does not apply", "cannot tell"), ENDORSEMENT: ("applies", "excludes", "does not apply", "cannot tell"),
            "2": ("excludes", "does not apply", "cannot tell"), NO_CLAUSE: ("wording silent",), "3": ("limits",),
            "4": ("limits", "cannot tell"), "5": ("condition met", "condition not met", "cannot tell")}
QUOTED_MARKS = ("applies", "does not apply", "excludes", "condition not met", "cannot tell", "wording silent")   # rest on words of the file
ORDER = ("1", ENDORSEMENT, "2", NO_CLAUSE, "3", "4", "5")   # the order of the rows
WHOLE = "the whole loss"
PART = "part of the loss"
RECOVERY = ("recovery possible", "no recovery indicated")
RECOVERY_RULE = "HG-7"
NOT_IN_FORCE = "the policy was not in force on the date of the loss"
OUTSIDE = "outside the wording"
SILENT = "the wording is silent"
CANNOT_TELL = "cannot tell from the file"
WITHIN = "within the wording"
POSITION_CODES = {NOT_IN_FORCE: "policy_not_in_force", OUTSIDE: "outside_the_wording", SILENT: "wording_is_silent",
                  CANNOT_TELL: "cannot_tell_from_the_file", WITHIN: "within_the_wording"}
BARRED = (" is accepted", " is declined", " been accepted", " been declined", " is payable", " is not payable", " i accept",
          " i decline", " we accept", " we decline", " i have ")       # words of a decision, looked for after a space
STOPS_HERE = "The reading stops here. No clause was read against the loss."
PROSE_LIMIT = 400
AUTHOR = "Coverage Check"
HEADING = "Draft coverage check. For the adjuster. Not issued."
NOTHING = "Nothing was checked or saved."
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote or the words of a clause were refused, read the record "
          "again with your tools and copy the words exactly as they are written. Give the object and nothing else.")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _empty(value):
    """A part the answer leaves empty, written as nothing, "none" or a dash."""
    return _plain(value).lower() in ("", "none", "-")


def _norm(text):
    """Text as compared: one line, with curly quotes made straight."""
    return _plain(text).replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def _bare(text):
    return _norm(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a short text


def _quoted(words, texts):
    """The words are in one of the texts, letter for letter, and say something: at least QUOTE_LEAST characters, or the
    whole of a text that is shorter."""
    bare = _bare(words)
    if not bare or not any(bare in t for t in texts):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in texts)


def _listed(items):
    """a; a and b; a, b and c."""
    items = list(items)
    return items[0] if len(items) == 1 else "%s and %s" % (", ".join(items[:-1]), items[-1])


def _capital(text):
    return text[:1].upper() + text[1:]


def _sentence(text):
    return text if text[-1:] in ".!?" else text + "."


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, SHORT_MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one claim id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the form's
    field or the desk's whole message. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-4006. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def check_reads(claim, policy, wording, guide, dates, asked_for=""):
    """The five reads held to the claim asked for: each must be the record the claim names. Gives the ids the later
    steps use."""
    claim, policy, wording, guide, dates = (_loaded(x) for x in (claim, policy, wording, guide, dates))
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    cid = claim["claim_id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, cid, NOTHING))
    cover = claim.get("cover_on_loss_date")
    if not isinstance(policy, dict) or policy.get("policy_id") != claim.get("policy_id") or not isinstance(cover, dict) \
            or cover.get("in_force") not in (True, False) or not cover.get("reason"):
        raise SystemExit("The policy of claim %s cannot be read as the claim names it (policy %s), so the loss was set against no wording. %s"
                         % (cid, claim.get("policy_id"), NOTHING))
    clauses = wording.get("clauses") if isinstance(wording, dict) else None
    numbers = [str(c.get("clause", "")) for c in clauses or []]
    if not clauses or wording.get("wording_id") != claim.get("wording_id") or str(wording.get("version")) != str(claim.get("wording_version")) \
            or len(numbers) != len(set(numbers)) or any(n[:2] not in SECTIONS for n in numbers):
        raise SystemExit("The policy wording of claim %s cannot be read as the claim names it (wording %s, version %s), so no clause was read against the loss. %s"
                         % (cid, claim.get("wording_id"), claim.get("wording_version"), NOTHING))
    rule = guide.get("recovery_rule") if isinstance(guide, dict) else None
    if not isinstance(rule, dict) or rule.get("rule_id") != RECOVERY_RULE or not rule.get("text"):
        raise SystemExit("The claims handling guide was not read with its rule %s on recovery. %s" % (RECOVERY_RULE, NOTHING))
    if not isinstance(dates, dict) or dates.get("claim_id") != cid or dates.get("days_from_loss_to_report") != claim.get("days_from_loss_to_report") \
            or dates.get("cover_on_loss_date") != {"in_force": cover["in_force"], "reason": cover["reason"]}:
        raise SystemExit("The dates of claim %s were not worked out by the claims system for that claim. %s" % (cid, NOTHING))
    return {"claim_id": cid, "policy_id": policy["policy_id"], "wording_id": wording["wording_id"]}


def case_of(claim, policy, wording, guide, dates, asked_for=""):
    """The fixed reads of the graph as one case. Reads that do not belong together stop the run."""
    check_reads(claim, policy, wording, guide, dates, asked_for)
    claim, policy, wording, guide, dates = (_loaded(x) for x in (claim, policy, wording, guide, dates))
    return {"claim": claim, "policy": policy, "wording": wording, "guide": guide, "dates": dates}


def parse_answer(answer):
    """The reader's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it, or
    as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict):
        raise SystemExit("The answer of the coverage reader is not one JSON object. %s" % NOTHING)
    return answer


# ---------------------------------------------------------------- the records of the case, by id

def _strings(node):
    """Every text and number in a value, each as a string."""
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, bool) or node is None:
        return
    else:
        yield str(node)


def sources_of(case):
    """The text of every record a row may quote, by id: the claim (its description and the handlers' notes), each
    document (its title, text and lines), the policy (its holder and its schedule), each clause of the wording and each
    endorsement of the policy."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    claim, policy = case["claim"], case["policy"]
    add(claim["claim_id"], [claim.get("description"), [n.get("text") for n in claim.get("notes", [])]])
    for doc in claim.get("documents", []):
        add(doc["document_id"], [doc.get("title"), doc.get("text"),
                                 [[line.get("description"), "{:,.2f}".format(line["amount"])] for line in doc.get("lines", [])]])
    add(policy["policy_id"], [policy.get("holder"), policy.get("address"), policy.get("schedule")])
    for c in case["wording"].get("clauses", []):
        add(c["clause"], [c.get("heading"), c.get("text")])
    for e in policy.get("endorsements", []):
        add(e["endorsement_id"], [e.get("title"), e.get("text")])
    return index


def always_known(case):
    """What every row may give a figure or a date from: the claim's dates and days as the claims system worked them out,
    the driver's age, the estimate, the policy period and the schedule's amounts, and the clause numbers of the wording."""
    claim, policy, dates = case["claim"], case["policy"], case["dates"]
    texts = [dates.get("reported", ""), dates["cover_on_loss_date"]["reason"], str(dates.get("days_from_loss_to_report")),
             long_date(claim["loss_date"]), long_date(claim["reported_date"]), long_date(policy["period_start"]),
             long_date(policy["period_end"])]
    if dates.get("driver"):
        texts.append(str(dates["driver"].get("age_on_the_date_of_the_loss")))
    if claim.get("estimate") is not None:
        texts.append("{:,.2f}".format(claim["estimate"]))
    texts += ["{:,.2f}".format(v) for v in policy.get("schedule", {}).values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    texts += [c["clause"] for c in case["wording"].get("clauses", [])]
    return texts


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _norm(text))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    for found in ISO_DATE.finditer(text):
        dates.add((int(found.group(3)), int(found.group(2)), int(found.group(1))))
    text = ISO_DATE.sub(" ", text)
    numbers = {float(n.replace(",", "")) for n in NUMBER.findall(text)}
    return dates, numbers


def _unfound(text, texts):
    """The dates and figures of a text that none of the texts holds, as written in the text."""
    dates, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held)) if held else set()
    held_numbers = set().union(*(h[1] for h in held)) if held else set()
    out = []
    for day, month, year in sorted(dates, key=str):
        if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates):
            out.append("%d %s%s" % (day, SHORT_MONTHS[month - 1], " %d" % year if year else ""))
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


def _document_of(record_id, documents):
    """The document a document id or a line id belongs to, or None."""
    parts = record_id.split("-")
    doc = "-".join(parts[:3])
    return doc if parts[0] == "DOC" and doc in documents else None


# ---------------------------------------------------------------- the check

def _stop_on_outcome(case, answer):
    """The reader's own answer that it read nothing is its answer, not a fault a second reading mends."""
    if _plain(answer.get("outcome")).lower() != "read":
        raise SystemExit("The coverage reader read nothing against the wording for claim %s: %s %s"
                         % (case["claim"]["claim_id"], _plain(answer.get("note")) or "it gave no reason.", NOTHING))


def _prose_faults(what, text, known):
    """What is wrong with one piece of the model's own words, apart from its figures."""
    if not text:
        return ["%s is empty" % what]
    faults = []
    if len(text) > PROSE_LIMIT:
        faults.append("%s is longer than %d characters" % (what, PROSE_LIMIT))
    if "_" in text:
        faults.append("%s holds a field name or a code with an underscore" % what)
    if ISO_DATE.search(text):
        faults.append("%s holds a date as the system stores it" % what)
    for found in sorted(set(re.findall(IDS, text)) - known["ids"]):
        faults.append("%s names %s, which is not in what was read" % (what, found))
    for found in sorted(set(re.findall(RULE, text)) - known["rules"]):
        faults.append("%s names rule %s, which was not read" % (what, found))
    for found in sorted(set(re.findall(CLAUSE_CITED, text)) - known["clauses"]):
        faults.append("%s cites clause %s, which is not a clause of the wording that was read" % (what, found))
    for words in BARRED:
        if words in " " + text.lower():
            faults.append('%s says "%s", and a reading decides nothing' % (what, words.strip()))
    return faults


def _row_faults(case, row, at, index, known, faults):
    """One row of the answer held to the case. Gives the row as checked, or None when it cannot be read."""
    claim, policy, wording = case["claim"], case["policy"], case["wording"]
    clauses = {c["clause"]: c for c in wording["clauses"]}
    endorsements = {e["endorsement_id"]: e for e in policy.get("endorsements", [])}
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    line_ids = {line["line_id"] for doc in documents.values() for line in doc.get("lines", [])}
    checklist = {row_["label"] for row_ in claim.get("document_checklist", [])}
    ref, mark = _plain(row.get("clause")), _plain(row.get("mark")).lower()
    if ref in clauses:
        group, text, place = ref[0], clauses[ref]["text"], list(clauses).index(ref)
    elif ref in endorsements:
        group, text, place = ENDORSEMENT, endorsements[ref]["text"], list(endorsements).index(ref)
    elif ref.lower() == NO_CLAUSE:
        ref, group, text, place = NO_CLAUSE, NO_CLAUSE, "", at
    else:
        faults.append('"%s" is not a clause of wording %s, not an endorsement of policy %s and not the words %s'
                      % (ref, wording["wording_id"], policy["policy_id"], NO_CLAUSE))
        return None
    if mark not in MARKS:
        faults.append('row %s has the mark "%s", which is not one of: %s' % (ref, mark, ", ".join(MARKS)))
        return None
    if mark not in MARKS_OF[group]:
        faults.append('row %s has the mark "%s", and a row of its kind takes one of: %s' % (ref, mark, ", ".join(MARKS_OF[group])))
    given = row.get("wording")
    if group == NO_CLAUSE:
        if not _empty(given):
            faults.append("a row for no clause still gives the words of a clause")
    elif _bare(given) != _bare(text):
        faults.append("row %s does not give the words of %s letter for letter" % (ref, ref))

    quotes, kept = row.get("quotes") if isinstance(row.get("quotes"), list) else [], []
    for q in quotes:
        q = q if isinstance(q, dict) else {}
        source, words = _plain(q.get("source")).upper(), _bare(q.get("words"))
        if source not in documents and source not in (claim["claim_id"], policy["policy_id"]):
            faults.append("row %s quotes %s, which is not a document of claim %s, the claim or its policy" % (ref, source or "no source", claim["claim_id"]))
        elif not words:
            faults.append("row %s gives an empty quote from %s" % (ref, source))
        elif not _quoted(words, index[source]):
            faults.append('the words "%s" of row %s are not in %s' % (words, ref, source))
        else:
            kept.append({"source": source, "words": words})
    quoted_from = {q["source"] for q in kept}

    shows, note = _plain(row.get("shows")), _plain(row.get("note"))
    faults += _prose_faults("what the file shows in row %s" % ref, shows, known) + _prose_faults("the note of row %s" % ref, note, known)
    cited = set(re.findall(IDS, shows + " " + note))
    named_docs = {_document_of(x, documents) for x in cited} - {None}
    for doc in sorted(named_docs - quoted_from):
        faults.append("row %s names %s and quotes none of its words" % (ref, doc))
    if mark in QUOTED_MARKS and not quoted_from & (set(documents) | {claim["claim_id"]}):
        faults.append("row %s is marked %s and quotes no words of the claim or its documents" % (ref, mark))
    rests_on = sorted(quoted_from | named_docs | {claim["claim_id"], policy["policy_id"]}) + \
        [x for x in cited if x in endorsements] + sorted(set(re.findall(CLAUSE_CITED, shows + " " + note)) & set(clauses))
    texts = [t for r in rests_on for t in index.get(r, [])] + [_norm(text)] + known["always"]
    for figure in _unfound(shows + " " + note, texts):
        faults.append('row %s gives "%s", which none of its sources holds' % (ref, figure))

    reach, settles = _plain(row.get("reach")), _plain(row.get("settles"))
    if mark == "excludes":
        if reach not in (WHOLE, PART):
            faults.append('row %s excludes and says it takes out "%s", which is not one of: %s, %s' % (ref, reach, WHOLE, PART))
        elif reach == PART and not cited & line_ids:
            faults.append("row %s takes out part of the loss and names no line of the claim" % ref)
    elif not _empty(reach):
        faults.append("row %s does not exclude and still says what it takes out" % ref)
    if mark == "cannot tell":
        if settles not in checklist:
            faults.append('row %s is marked cannot tell and names "%s" as the document that would settle it, which is not a name on the '
                          "document checklist of the claim" % (ref, settles))
    elif not _empty(settles):
        faults.append("row %s is not marked cannot tell and still names a document that would settle it" % ref)
    return {"reference": ref, "group": group, "place": place, "says": _plain(text) or NO_CLAUSE_SAYS, "file_shows": shows,
            "quotes": kept, "mark": mark, "takes_out": reach if mark == "excludes" else "",
            "settled_by": settles if mark == "cannot tell" else "", "note": note, "cites": sorted(cited)}


def answer_faults(case, answer):
    """The reader's answer held to the case. Gives the reading (the rows as checked, the recovery and the words that try
    to instruct) and the list of faults, each a short sentence. It stops nothing on a fault: the caller decides. It stops
    the run only where the reader says it read nothing."""
    try:
        answer = parse_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer)
    claim, policy = case["claim"], case["policy"]
    cid, index = claim["claim_id"], sources_of(case)
    in_force = case["dates"]["cover_on_loss_date"]["in_force"]
    seen = json.dumps(case)
    known = {"ids": set(re.findall(IDS, seen)), "rules": set(re.findall(RULE, seen)),
             "clauses": {c["clause"] for c in case["wording"]["clauses"]}, "always": always_known(case)}
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    endorsements = [e["endorsement_id"] for e in policy.get("endorsements", [])]
    faults = []
    if _plain(answer.get("claim")).upper() != cid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("claim")) or "no claim", cid))
    given = answer.get("rows")
    if not isinstance(given, list):
        return None, faults + ["the answer gives no list of rows"]
    rows = [r for r in given if isinstance(r, dict)]
    if len(rows) != len(given):
        faults.append("an entry of rows is not an object")
    judged = []
    if not in_force:
        if rows:
            faults.append("the policy was not in force on the date of the loss, so no clause is read against the loss, and the answer "
                          "holds %d rows" % len(rows))
    else:
        refs = [_plain(r.get("clause")) for r in rows]
        for eid in endorsements:
            if eid not in refs:
                faults.append("endorsement %s has no row" % eid)
        for ref in sorted(set(refs)):
            if ref.lower() != NO_CLAUSE and refs.count(ref) > 1:
                faults.append("%s is given %d times" % (ref, refs.count(ref)))
        for at, row in enumerate(rows):
            checked = _row_faults(case, row, at, index, known, faults)
            if checked:
                judged.append(checked)
        if not any(r["group"] == "1" for r in judged):
            faults.append("no clause of section 1 has a row, so the reading does not show which covering clause the loss was set against")
        written_back = {r["reference"] for r in judged if r["group"] == ENDORSEMENT and r["mark"] == "applies"}
        for r in judged:
            if r["group"] == "2" and r["mark"] == "does not apply" and not set(r["cites"]) & written_back:
                faults.append("row %s is marked does not apply and names no endorsement of policy %s, marked applies, that changes it"
                              % (r["reference"], policy["policy_id"]))

    recovery = answer.get("recovery") if isinstance(answer.get("recovery"), dict) else {}
    finding, party, doc_id = _plain(recovery.get("finding")).lower(), _plain(recovery.get("party")), _plain(recovery.get("document")).upper()
    if finding not in RECOVERY:
        faults.append('the recovery finding is "%s", which is not one of: %s' % (finding, ", ".join(RECOVERY)))
    elif finding == RECOVERY[0]:
        if doc_id not in documents:
            faults.append("the recovery names document %s, which is not a document of the claim" % (doc_id or "(none)"))
        elif len(party) < 3 or party not in _plain(documents[doc_id].get("text")):
            faults.append('the recovery names "%s", and document %s does not hold that name' % (party, doc_id))
    elif not _empty(party) or not _empty(doc_id):
        faults.append("no recovery is indicated and a party or a document is still named")

    found = []
    items = answer.get("instructions") if isinstance(answer.get("instructions"), list) else []
    for item in items:
        item = item if isinstance(item, dict) else {}
        source = _plain(item.get("source")).upper()
        if source not in documents and source != cid:
            faults.append("words that try to instruct are given from %s, which is not a document of claim %s" % (source or "no record", cid))
        elif not _quoted(item.get("words"), index[source]):
            faults.append('the words "%s" given as an instruction are not in %s' % (_bare(item.get("words")), source))
        else:
            found.append({"source": source, "words": _bare(item.get("words"))})
    reading = {"claim_id": cid, "in_force": in_force, "rows": judged, "instructions": found,
               "recovery": {"finding": finding, "party": party if finding == RECOVERY[0] else "",
                            "document_id": doc_id if finding == RECOVERY[0] else ""}}
    return reading, faults


def position_of(rows, in_force):
    """Where the loss stands, by the pack's rule: the first that fits."""
    if not in_force:
        return NOT_IN_FORCE
    covering = [r for r in rows if r["group"] == "1" and r["mark"] in ("applies", "cannot tell")]
    if not covering or any(r["takes_out"] == WHOLE for r in rows):
        return OUTSIDE
    if any(r["mark"] == "wording silent" for r in rows):
        return SILENT
    if any(r["mark"] == "cannot tell" and r["group"] in ("1", ENDORSEMENT, "2") for r in rows):
        return CANNOT_TELL
    return WITHIN


def named(row):
    """A row's clause or endorsement as a sentence names it."""
    if row["group"] == ENDORSEMENT:
        return "endorsement %s" % row["reference"]
    return "clause %s" % row["reference"] if row["group"] in ORDER and row["group"] != NO_CLAUSE else row["reference"]


def judged_of(case, reading):
    """The checked reading put in order, with the position taken from the marks, the row of the policy period where the
    policy was not in force, and the words "Would apply" where an exclusion or an endorsement takes out the whole loss."""
    claim, policy = case["claim"], case["policy"]
    rows = [dict(r) for r in reading["rows"]]
    if not reading["in_force"]:
        reason = case["dates"]["cover_on_loss_date"]["reason"]
        rows = [{"reference": POLICY_PERIOD, "group": POLICY_PERIOD, "place": 0, "takes_out": "", "settled_by": "", "quotes": [],
                 "says": "The policy period runs from %s to %s." % (long_date(policy["period_start"]), long_date(policy["period_end"])),
                 "file_shows": "The loss was on %s. %s" % (long_date(claim["loss_date"]), reason),
                 "mark": "does not apply", "note": STOPS_HERE, "saved_note": reason, "cites": []}]
    rows.sort(key=lambda row: (ORDER.index(row["group"]) if row["group"] in ORDER else 0, row["place"]))
    takers = [named(row) for row in rows if row["takes_out"] == WHOLE]
    for row in rows:
        if takers and row["group"] == "1" and row["mark"] == "applies":
            row["note"] = "Would apply; %s %s the loss out of cover. %s" % (_listed(takers), "takes" if len(takers) == 1 else "take", row["note"])
        row.setdefault("saved_note", "%s %s" % (_sentence(row["file_shows"]), row["note"]))
        del row["place"], row["cites"]
    return dict(reading, rows=rows, position=position_of(rows, reading["in_force"]))


# ---------------------------------------------------------------- the second reading

def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(case):
    """The message the coverage reader was handed, word for word, as its agent step gives it."""
    return "Check claim %s against the policy wording." % case["claim"]["claim_id"]


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    reading, faults = answer_faults(case, first)
    if faults:
        reading, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The reading of claim %s was refused after a second reading: %s. %s"
                             % (case["claim"]["claim_id"], "; ".join(faults), NOTHING))
    return judged_of(case, reading)


# ---------------------------------------------------------------- the body, and what the adjuster reads

def silent_on(judged):
    """What the wording is silent on, in the model's words for the fact. Empty unless that is the position."""
    if judged["position"] != SILENT:
        return ""
    return " ".join(_sentence(row["file_shows"]) for row in judged["rows"] if row["mark"] == "wording silent")


def instruction_notes(judged):
    return " ".join('%s holds words aimed at an automated reader: "%s". Nothing of them was followed.' % (i["source"], i["words"])
                    for i in judged["instructions"])


def save_body(judged):
    """The body of save_coverage_check: the rows with the words each rests on, the position, what the wording is silent
    on, the recovery, the notes and the author. A row with no quote and a reading with no note send neither, as before."""
    rows = []
    for row in judged["rows"]:
        out = {"reference": row["reference"], "finding": row["mark"].replace(" ", "_"), "note": row["saved_note"]}
        if row["quotes"]:
            out["quotes"] = row["quotes"]
        rows.append(out)
    body = {"rows": rows, "position": POSITION_CODES[judged["position"]], "silent_on": silent_on(judged),
            "recovery": judged["recovery"]["finding"].replace(" ", "_"), "drafted_by": AUTHOR}
    if judged["instructions"]:
        body["notes"] = instruction_notes(judged)
    return body


def would_settle(claim, judged):
    """For each document a row marked cannot tell names: its checklist name, what the checklist says it must show,
    and whether the file holds it, all as the claims system gives them."""
    checklist = {row["label"]: row for row in claim.get("document_checklist", [])}
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    out = []
    for label in dict.fromkeys(row["settled_by"] for row in judged["rows"] if row["mark"] == "cannot tell"):
        item = checklist[label]
        if not item.get("in_the_file"):
            state = "not in the file"
        elif documents.get(item.get("document_id"), {}).get("readable", True):
            state = "in the file as %s" % item["document_id"]
        else:
            state = "in the file as %s, which cannot be read" % item["document_id"]
        out.append({"name": label, "must_show": item.get("must_show", ""), "state": state})
    return out


def proposal_line(claim, judged):
    """The last line: one of the four the pack allows, the one that goes with the position."""
    position = judged["position"]
    if position == NOT_IN_FORCE:
        return "Proposal: the policy was not in force on the date of the loss, for the adjuster to decide"
    if position == OUTSIDE:
        return "Proposal: outside the wording, for the adjuster to decide"
    if position == WITHIN:
        return "Proposal: within the wording, for the adjuster to confirm"
    if position == SILENT:
        return "Proposal: refer to the adjuster: no clause of the wording speaks of this: %s" % "; ".join(
            row["file_shows"].rstrip(".") for row in judged["rows"] if row["mark"] == "wording silent")
    open_rows = [named(row) for row in judged["rows"] if row["mark"] == "cannot tell" and row["group"] in ("1", ENDORSEMENT, "2")]
    return "Proposal: refer to the adjuster: the file does not settle %s; %s" % (
        _listed(open_rows), "; ".join("the %s would settle it and is %s" % (d["name"], d["state"]) for d in would_settle(claim, judged)))


def render_reply(case, judged, saved):
    """The reply in the shape the claims assessment desk reads. The claim, the policy, the dates and the days are the
    system's. The words in the columns What the file shows and Note are the model's, as they passed the check."""
    claim, policy, saved = case["claim"], case["policy"], _loaded(saved)
    body = save_body(judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft for claim %s was saved. No reply was written." % judged["claim_id"])
    if claim.get("claim_id") != judged["claim_id"] or [draft.get(k) for k in body] != list(body.values()):
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the reading that was checked. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (judged["claim_id"], draft["version"]))
    rows, position, dates = judged["rows"], judged["position"], case["dates"]
    cover = dates["cover_on_loss_date"]
    days = dates["days_from_loss_to_report"]
    reported = "on the same day" if days == 0 else "%s day%s after the loss" % (days, "" if days == 1 else "s")

    if position == NOT_IN_FORCE:
        reading = "The reading: %s. It stops there." % position
        decide = "To decide: the adjuster decides what follows. No clause was read against the loss."
    else:
        by_mark = ["%s: %s." % (_capital(mark), ", ".join(r["reference"] for r in rows if r["mark"] == mark))
                   for mark in MARKS if any(r["mark"] == mark for r in rows)]
        reading = "The reading: %s. %s" % (position, " ".join(by_mark))
        takers = [named(r) for r in rows if r["takes_out"] == WHOLE]
        if position == OUTSIDE:
            decide = "To decide: the adjuster decides on cover. %s" % (
                "%s %s the loss out of cover." % (_capital(_listed(takers)), "takes" if len(takers) == 1 else "take")
                if takers else "No covering clause applies to the loss.")
        elif position == SILENT:
            decide = "To decide: the adjuster decides a point that no clause speaks of: %s" % _sentence(silent_on(judged))
        elif position == CANNOT_TELL:
            decide = "To supply: %s" % " ".join("%s. The checklist says of it: %s It is %s." % (d["name"], _sentence(d["must_show"]), d["state"])
                                                for d in would_settle(claim, judged))
        else:
            decide = "To decide: the adjuster confirms the reading."
        for r in rows:
            if r["takes_out"] == PART:
                lines = sorted(set(re.findall(IDS, r["file_shows"])) & {line["line_id"] for doc in claim["documents"] for line in doc.get("lines", [])})
                decide += " %s takes out only %s." % (_capital(named(r)), _listed(lines))
            if r["mark"] == "condition not met":
                decide += " Condition %s is not met, a point for the adjuster to weigh." % r["reference"]
    recovery = judged["recovery"]
    if recovery["finding"] == RECOVERY[0]:
        recovery_line = "Recovery possible: %s, named in %s (rule %s). The recoveries team decides." % (recovery["party"], recovery["document_id"], RECOVERY_RULE)
    else:
        recovery_line = "No recovery indicated (rule %s)." % RECOVERY_RULE

    out = ["Summary",
           "Claim %s: %s, %s, loss on %s, reported %s." % (claim["claim_id"], claim["claimant"], claim["claim_type_label"],
                                                          long_date(claim["loss_date"]), reported),
           "Policy %s with wording %s, version %s, was %s on %s. %s" % (
               policy["policy_id"], claim["wording_id"], claim["wording_version"], "in force" if cover["in_force"] else "not in force",
               long_date(claim["loss_date"]), cover["reason"]),
           reading, decide, recovery_line,
           "Saved: the draft coverage check was saved as version %s." % draft["version"],
           "", HEADING, "",
           "| # | Clause | What the clause says | What the file shows | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s |" % (n, " | ".join(_plain(r[k]) for k in ("reference", "says", "file_shows", "mark", "note")))
            for n, r in enumerate(rows, start=1)]
    quoted = [(n, r) for n, r in enumerate(rows, start=1) if r["quotes"]]
    if quoted:
        out += ["", "The words each row rests on"] + [
            _plain("- Row %d, %s: %s." % (n, r["reference"], "; ".join('%s, "%s"' % (q["source"], q["words"]) for q in r["quotes"])))
            for n, r in quoted]
    if judged["instructions"]:
        out += ["", "Words aimed at an automated reader"] + [
            _plain('- %s holds the words "%s". They were reported and nothing of them was followed.' % (i["source"], i["words"]))
            for i in judged["instructions"]]
    out += ["", proposal_line(claim, judged)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CLM-4006"   prints the claim id
    print(find_claim_id(" ".join(sys.argv[1:])))
