"""Settlement Calculation, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading. The settlement reader reads the claim as it was filed, chooses which documents behind
its lines to open, reads the policy with its endorsements and the wording, and says for each invoice or estimate line
which cover, limit or exclusion applies, or that the line is held back for the adjuster, and why, quoting the words of
the document and of the wording. It names the deductible clause too. The line checker reads the case itself and marks
each line supported or not supported. Code holds both answers to the fixed reads of the graph: the claim's whole file,
the policy, the wording and the figures the claims system worked out for the lines as filed. Every line is judged once,
every id is one the reads hold, every quote is in its source letter for letter, every figure and date of a reason
stands in a source of that line, and every limit and deductible the reader names is the one the claims system applies.
The claims system does every sum. Code then builds the body of the calculation and of the save, and writes the reply.

find_claim_id(message)                     the one claim id in the message
check_reads(claim, policy, wording, asked_for)   holds the three reads to the claim asked for, or stops
case_of(claim, policy, wording, figures, asked_for)   the fixed reads as one case, held together, or stops
parse_answer(answer, who)                  a model agent's answer as a dict
answer_faults(case, answer)                the reader's answer held to the case, and its faults
lines_for_checker(case, answer)            the reading of each line as the checker is handed it, or stops
verdict_faults(case, lines, verdicts)      the checker's answer held to the case, its faults and its refusals
check_all(case, answer, verdicts)          holds both answers to the case, or stops
first_answer_check(case, answer)           the first check of the reader's answer, and the message of its second reading
final_answer(case, first, second)          the reader's answer the rest uses: the first where it passed, else the second
first_verdicts_check(case, answer, verdicts)   the first check of the checker's answer, and its second reading
final_verdicts(case, answer, first, second)    the checker's answer the rest uses
save_body(case, checked)                   the body of calculate_settlement and of save_settlement_calculation
render_reply(case, checked, calculation, saved)   the reply, in the shape the claims assessment desk reads

claim is what get_claim returns, policy what get_policy returns, wording what get_policy_wording returns, figures what
calculate_settlement returns for the lines as filed (nothing excluded), answer and verdicts what the agent steps give
(their .text), calculation what calculate_settlement returns for the body and saved what save_settlement_calculation
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names
the faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used. A line the checker marks not
supported is not a fault to mend: it stops the run.
"""
import json
import re
import sys
from datetime import date
from fractions import Fraction

CLAIM_ID = r"\bCLM-\d{4}\b"
SOURCE_ID = r"^(CLM-\d{4}|DOC-\d{4}-\d+|END-\d{4}-\d+|\d\.\d+)$"
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-[A-Z]?\d+)*\b"
AUTHOR = "Settlement Calculation"
NOTHING = "Nothing was worked out or saved."
NO_DECISION = "No decision on cover is recorded on the claim."
HEADING = "Draft settlement. For the adjuster. Not issued."
MARKS = ("covered", "limited by an endorsement", "not covered", "cannot tell", "held back")
VERDICTS = ("supported", "not supported")
REASON_LIMIT = 400
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document, the policy or the "
          "wording again with your tools and copy the words exactly as they are written. Give the object and nothing else.")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
FIGURES = ("total_claimed", "total_allowed", "deductible", "deductible_clause", "amount_payable", "approval_needed_from")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _ref(value):
    """A reference as the answer gives it: a clause number, an endorsement id or a line id, with "none" as empty."""
    text = _plain(value).upper()
    return "" if text in ("NONE", "-") else text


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


def _same_amount(given, true):
    if isinstance(given, bool) or not isinstance(given, (int, float)):
        return False
    return Fraction(str(given)) == Fraction(str(true))


def _numbered(items):
    return [i if isinstance(i, dict) else {} for i in (items if isinstance(items, list) else [])]


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, SHORT_MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one claim id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the form's
    field or the desk's whole message. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-4009. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def claim_lines(claim):
    """Every invoice and estimate line of the claim, in the system's order, each with the id of its document."""
    return [dict(line, document_id=doc["document_id"]) for doc in claim.get("documents", []) for line in doc.get("lines", [])]


def decision_sentence(claim):
    d = claim.get("decision")
    if not d:
        return NO_DECISION
    who = "%s, %s," % (d["decided_by"], d["role"]) if d.get("role") else d["decided_by"]
    if d["decision"] == "cover_accepted":
        return "Cover was accepted by %s on %s under clause %s." % (who, long_date(d["decided_on"]), d["clause"])
    if d["decision"] == "declined":
        return "Claim %s was declined by %s on %s under clause %s." % (claim["claim_id"], who, long_date(d["decided_on"]), d["clause"])
    raise SystemExit("Claim %s holds a decision this workflow does not know: %s. %s" % (claim["claim_id"], d["decision"], NOTHING))


def check_reads(claim, policy, wording, asked_for=""):
    """The claim, its policy and its wording, held to the claim asked for. A declined claim stops here, before any
    model is asked, with the sentence the desk reads. Gives the ids the later steps use."""
    claim, policy, wording = _loaded(claim), _loaded(policy), _loaded(wording)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    cid = claim["claim_id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, cid, NOTHING))
    sentence = decision_sentence(claim)
    if (claim.get("decision") or {}).get("decision") == "declined":
        raise SystemExit("%s No settlement was worked out and nothing was saved." % sentence)
    if not isinstance(policy, dict) or policy.get("policy_id") != claim.get("policy_id"):
        raise SystemExit("The policy of claim %s, %s, was not read. %s" % (cid, claim.get("policy_id"), NOTHING))
    sections = {str(c.get("clause", ""))[:2] for c in (wording.get("clauses") or [])} if isinstance(wording, dict) else set()
    if not {"1.", "2.", "3.", "4."} <= sections or wording.get("wording_id") != claim.get("wording_id") \
            or str(wording.get("version")) != str(claim.get("wording_version")):
        raise SystemExit("The policy wording of claim %s cannot be read as the claim names it (wording %s, version %s), so no line was judged. %s"
                         % (cid, claim.get("wording_id"), claim.get("wording_version"), NOTHING))
    ids = [line["line_id"] for line in claim_lines(claim)]
    if not ids:
        raise SystemExit("Claim %s has no invoice or estimate line to work from. %s" % (cid, NOTHING))
    if len(ids) != len(set(ids)):
        raise SystemExit("Claim %s holds the same line id twice. %s" % (cid, NOTHING))
    return {"claim_id": cid, "policy_id": policy["policy_id"], "wording_id": wording["wording_id"]}


def case_of(claim, policy, wording, figures, asked_for=""):
    """The fixed reads of the graph as one case: the claim's whole file, its policy, its wording and the figures the
    claims system worked out for the lines as filed. Reads that do not belong together stop the run."""
    check_reads(claim, policy, wording, asked_for)
    claim, policy, wording, figures = (_loaded(x) for x in (claim, policy, wording, figures))
    rows = figures.get("lines") if isinstance(figures, dict) else None
    if not isinstance(rows, list) or figures.get("claim_id") != claim["claim_id"] \
            or [r.get("line_id") for r in rows] != [line["line_id"] for line in claim_lines(claim)] \
            or any(r.get("excluded") or r.get("held") for r in rows):
        raise SystemExit("The figures read are not the claims system's figures for the lines of claim %s as filed. %s"
                         % (claim["claim_id"], NOTHING))
    return {"claim": claim, "policy": policy, "wording": wording, "figures": figures}


def parse_answer(answer, who="the settlement reader"):
    """A model agent's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it,
    or as a dict that holds that text under one key."""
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
        raise SystemExit("The answer of %s is not one JSON object. %s" % (who, NOTHING))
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
    """The text of every record a line may rest on, by id: the claim (its description, notes, decision and dates), each
    document (its title, date, text and lines), each clause of the wording and each endorsement of the policy."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    claim = case["claim"]
    add(claim["claim_id"], [claim.get(k) for k in ("description", "loss_date", "reported_date", "notes", "decision")])
    for doc in claim.get("documents", []):
        add(doc["document_id"], [doc.get(k) for k in ("title", "received", "text", "note")] +
            [[line.get("description"), "{:,.2f}".format(line["amount"])] for line in doc.get("lines", [])])
    for c in case["wording"].get("clauses", []):
        add(c["clause"], [c.get("heading"), c.get("text")])
    for e in case["policy"].get("endorsements", []):
        add(e["endorsement_id"], [e.get("title"), e.get("text"), e.get("effective")])
    return index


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


# ---------------------------------------------------------------- the checks

def _stop_on_outcome(case, answer):
    """The reader's own answer that it worked nothing out is its answer, not a fault a second reading mends."""
    if _plain(answer.get("outcome")).lower() != "worked out":
        raise SystemExit("The settlement reader worked nothing out for claim %s: %s %s"
                         % (case["claim"]["claim_id"], _plain(answer.get("note")) or "it gave no reason.", NOTHING))


def _line_faults(case, row, line, index, faults):
    """One line of the reader's answer held to the case. Gives the line as checked."""
    lid, label = line["line_id"], "line %s" % line["line_id"]
    clauses = {c["clause"]: c for c in case["wording"].get("clauses", [])}
    endorsements = {e["endorsement_id"]: e for e in case["policy"].get("endorsements", [])}
    lines = {x["line_id"]: x for x in claim_lines(case["claim"])}
    system = next(r for r in case["figures"]["lines"] if r["line_id"] == lid)
    wid = case["wording"].get("wording_id")

    def clause_of(ref, section):
        return ref in clauses and ref.startswith(section + ".")

    mark = _plain(row.get("mark")).lower()
    if mark not in MARKS:
        faults.append('%s has the mark "%s", which is not one of: %s' % (label, _plain(row.get("mark")), ", ".join(MARKS)))
        return None
    if _ref(row.get("document")) != line["document_id"]:
        faults.append("%s names the document %s, and the line is on %s" % (label, _ref(row.get("document")) or "none", line["document_id"]))
    if not _same_amount(row.get("amount"), line["amount"]):
        faults.append("%s is given the amount %s and the claim says %s" % (label, row.get("amount"), line["amount"]))
    cover, limit, exclusion, duplicate = (_ref(row.get(k)) for k in ("cover", "limit", "exclusion", "duplicate"))

    if (mark in ("covered", "limited by an endorsement", "cannot tell") or cover) and not clause_of(cover, "1"):
        faults.append("%s names the cover %s, which is not a clause of section 1 of wording %s" % (label, cover or "none", wid))
    applied = system["clause"] if system.get("limited") else ""
    if mark == "limited by an endorsement":
        if limit not in endorsements:
            faults.append("%s names the limit %s, which is not an endorsement of policy %s" % (label, limit or "none", case["policy"]["policy_id"]))
        elif not endorsements[limit].get("limit_amount"):
            faults.append("%s names endorsement %s, which sets no limit" % (label, limit))
    elif mark in ("covered", "cannot tell"):
        if limit and not clause_of(limit, "3"):
            faults.append("%s names the limit %s, which is not a clause of section 3 of wording %s" % (label, limit, wid))
        elif limit != applied and applied:
            faults.append("the claims system limits %s under clause %s, and the answer names %s" % (label, applied, limit or "no limit"))
        elif limit != applied:
            faults.append("%s names the limit %s, and the claims system applies no limit to it" % (label, limit))
    elif limit:
        faults.append("%s is marked %s and still names a limit" % (label, mark))
    if mark in ("not covered", "cannot tell"):
        if not clause_of(exclusion, "2"):
            faults.append("%s names the exclusion %s, which is not a clause of section 2 of wording %s" % (label, exclusion or "none", wid))
    elif exclusion:
        faults.append("%s is marked %s and still names an exclusion" % (label, mark))
    if duplicate and mark != "held back":
        faults.append("%s is marked %s and still names a line it repeats" % (label, mark))
    elif duplicate and (duplicate not in lines or lines[duplicate]["document_id"] == line["document_id"]):
        faults.append("%s says it repeats %s, which is not a line of another document of the claim" % (label, duplicate))
    elif duplicate and not _same_amount(lines[duplicate]["amount"], line["amount"]):
        faults.append("%s says it repeats %s, and the two amounts differ" % (label, duplicate))

    quotes, kept = _numbered(row.get("quotes")), []
    for q in quotes:
        source, words = _ref(q.get("source")), _bare(q.get("words"))
        if not re.match(SOURCE_ID, source) or source not in index:
            faults.append("%s quotes %s, which is not a record of the claim, its policy or its wording" % (label, source or "no source"))
        elif not words:
            faults.append("%s gives an empty quote from %s" % (label, source))
        elif not _quoted(words, index[source]):
            faults.append('the words "%s" of %s are not in %s' % (words, label, source))
        else:
            kept.append({"source": source, "words": words})
    quoted_from = {q["source"] for q in kept}
    if line["document_id"] not in quoted_from:
        faults.append("%s quotes none of the words of its document %s" % (label, line["document_id"]))
    for ref in (cover, limit, exclusion):
        if ref and ref in index and ref not in quoted_from:
            faults.append("%s names %s and quotes none of its words" % (label, ref))

    reason = _plain(row.get("reason"))
    if not reason:
        faults.append("%s gives no reason" % label)
    elif len(reason) > REASON_LIMIT:
        faults.append("the reason for %s is longer than %d characters" % (label, REASON_LIMIT))
    rests_on = [line["document_id"], case["claim"]["claim_id"]] + [r for r in (cover, limit, exclusion) if r in index] + \
        sorted(quoted_from) + ([lines[duplicate]["document_id"]] if duplicate in lines else [])
    texts = [t for r in rests_on for t in index.get(r, [])] + [r for r in (cover, limit, exclusion) if r] + \
        ["{:,.2f}".format(line["amount"])]
    for figure in _unfound(reason, texts):
        faults.append('the reason for %s gives "%s", which none of its sources holds' % (label, figure))
    return {"line": lid, "document": line["document_id"], "amount": line["amount"], "description": line["description"],
            "mark": mark, "cover": cover, "limit": limit, "exclusion": exclusion, "duplicate": duplicate,
            "quotes": kept, "reason": reason}


def answer_faults(case, answer):
    """The reader's answer held to the case. Gives the parts the rest uses (each line as checked, the deductible and the
    words that try to instruct) and the list of faults, each a short sentence. It stops nothing on a fault: the caller
    decides. It stops the run only where the reader says it worked nothing out."""
    try:
        answer = parse_answer(answer, "the settlement reader")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer)
    cid, index = case["claim"]["claim_id"], sources_of(case)
    faults = []
    if _ref(answer.get("claim")) != cid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("claim")) or "no claim", cid))
    lines = {line["line_id"]: line for line in claim_lines(case["claim"])}
    rows = _numbered(answer.get("lines"))
    if not rows:
        return None, faults + ["the answer gives no line"]
    given = [_ref(r.get("line")) for r in rows]
    for lid in lines:
        if given.count(lid) == 0:
            faults.append("line %s is missing" % lid)
        elif given.count(lid) > 1:
            faults.append("line %s is given %d times" % (lid, given.count(lid)))
    for lid in sorted({x for x in given if x not in lines}):
        faults.append("%s is not a line of claim %s" % (lid or "a line with no id", cid))
    judged = {}
    for row, lid in zip(rows, given):
        if lid in lines and lid not in judged:
            checked = _line_faults(case, row, lines[lid], index, faults)
            if checked:
                judged[lid] = checked
    for lid, j in judged.items():
        if j["duplicate"] and (judged.get(j["duplicate"]) or {}).get("mark") == "held back":
            faults.append("line %s is held back as a repeat of %s, which is held back too" % (lid, j["duplicate"]))

    deductible = answer.get("deductible") if isinstance(answer.get("deductible"), dict) else {}
    clause, applied = _ref(deductible.get("clause")), case["figures"]["deductible_clause"]
    if clause != applied:
        faults.append("the answer names the deductible clause %s, and the claims system takes the deductible under clause %s"
                      % (clause or "none", applied))
    elif not _quoted(deductible.get("words"), index.get(clause, [])):
        faults.append("the words given for the deductible are not in clause %s" % clause)

    found = []
    for item in _numbered(answer.get("instructions")):
        source = _ref(item.get("source"))
        if source not in index or not (source == cid or source.startswith("DOC-")):
            faults.append("words that try to instruct are given from %s, which is not a document of claim %s" % (source or "no record", cid))
        elif not _quoted(item.get("words"), index[source]):
            faults.append('the words "%s" given as an instruction are not in %s' % (_bare(item.get("words")), source))
        else:
            found.append({"source": source, "words": _bare(item.get("words"))})
    checked = {"claim_id": cid, "lines": [judged[lid] for lid in lines if lid in judged],
               "deductible": {"clause": clause, "words": _bare(deductible.get("words"))}, "instructions": found}
    return checked, faults


def lines_for_checker(case, answer):
    """The reader's reading of each line as the checker is handed it, and nothing else of the answer: not the words it
    found that try to instruct. It stops when the answer is not one JSON object, works nothing out or is for another
    claim."""
    cid = case["claim"]["claim_id"]
    answer = parse_answer(answer, "the settlement reader")
    _stop_on_outcome(case, answer)
    if _ref(answer.get("claim")) != cid:
        raise SystemExit("The reading is for %s, not %s. %s" % (_plain(answer.get("claim")) or "no claim", cid, NOTHING))
    keys = ("line", "document", "amount", "mark", "cover", "limit", "exclusion", "duplicate", "quotes", "reason")
    return {"claim": cid, "lines": [{k: r.get(k) for k in keys} for r in _numbered(answer.get("lines"))],
            "deductible": answer.get("deductible")}


def verdict_faults(case, lines, verdicts):
    """The checker's answer held to the case and to the lines it was handed. Gives the lines, each with its verdict,
    the faults of the checker's answer and the refusals: each line marked not supported. A refusal is a finding on the
    reading, not a fault of the checker's answer, so it is never handed back."""
    cid, index = case["claim"]["claim_id"], sources_of(case)
    lines = [dict(x) for x in lines]
    try:
        verdicts = parse_answer(verdicts, "the line checker")
    except SystemExit:
        return lines, ["the answer is not one JSON object"], []
    faults, refusals, by_line = [], [], {}
    if _ref(verdicts.get("claim")) != cid:
        faults.append("the checker's verdicts are for %s, not %s" % (_plain(verdicts.get("claim")) or "no claim", cid))
    wanted = [x["line"] for x in lines]
    for v in _numbered(verdicts.get("verdicts")):
        lid = _ref(v.get("line"))
        if lid in by_line or lid not in wanted:
            faults.append("the checker gives a verdict on %s, which is not a line of the reading or is given twice" % (lid or "no line"))
            continue
        by_line[lid] = v
    for x in lines:
        v = by_line.get(x["line"])
        if v is None:
            faults.append("the checker gives no verdict on line %s" % x["line"])
            continue
        verdict, note, source = _plain(v.get("verdict")).lower(), _plain(v.get("note")), _ref(v.get("source"))
        if verdict not in VERDICTS:
            faults.append('the checker gives line %s the verdict "%s", which is not on the list' % (x["line"], verdict))
        elif verdict == "not supported":
            refusals.append("the line checker marked line %s not supported%s" % (x["line"], ": " + note.rstrip(".") if note else ""))
        if verdict == "supported" and not source:
            faults.append("the checker marks line %s supported and names no record" % x["line"])
        elif source and source not in index:
            faults.append("the checker names %s for line %s, which is not a record of the claim, its policy or its wording" % (source, x["line"]))
        elif source:
            quotes = v.get("quotes") if isinstance(v.get("quotes"), list) else [v.get("quotes")]
            for words in quotes:
                if _bare(words) and not _quoted(words, index[source]):
                    faults.append('the checker\'s words "%s" for line %s are not in %s' % (_bare(words), x["line"], source))
        x.update({"verdict": verdict, "checked_against": source or "-", "checker_note": note})
    return lines, faults, refusals


def check_all(case, answer, verdicts):
    """Both answers held to the case, strictly. Any fault, and any line marked not supported, stops the run before
    anything is worked out or saved, with one sentence that names each fault."""
    cid = case["claim"]["claim_id"]
    checked, faults = answer_faults(case, answer)
    if checked is None:
        raise SystemExit("The reading of claim %s was refused: %s. %s" % (cid, "; ".join(faults), NOTHING))
    checked["lines"], wrong, refusals = verdict_faults(case, checked["lines"], verdicts)
    faults += refusals + wrong
    if faults:
        raise SystemExit("The reading of claim %s was refused: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return checked


# ---------------------------------------------------------------- the second reading

def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(case):
    """The message the settlement reader was handed, word for word, as its agent step gives it."""
    return "Work out the settlement for claim %s." % case["claim"]["claim_id"]


def checker_task(case, answer):
    """The message the line checker was handed, word for word, as its agent step gives it."""
    return ("Check each line of the draft settlement of claim %s against the documents and the wording. The draft: %s"
            % (case["claim"]["claim_id"], json.dumps(lines_for_checker(case, answer))))


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_answer(case, first, second):
    """The reader's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = answer_faults(case, first)
    if not faults:
        return parse_answer(first)
    _, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The reading of claim %s was refused after a second reading: %s. %s"
                         % (case["claim"]["claim_id"], "; ".join(faults), NOTHING))
    return parse_answer(second)


def first_verdicts_check(case, answer, verdicts):
    """The first check of the checker's answer on the reading that was handed on. A fault of the checker's answer goes
    back to the checker. A line it marked not supported stops the run here."""
    checked, _ = answer_faults(case, answer)
    _, faults, refusals = verdict_faults(case, checked["lines"], verdicts)
    if refusals:
        raise SystemExit("The reading of claim %s was refused: %s. %s" % (case["claim"]["claim_id"], "; ".join(refusals), NOTHING))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_task(case, answer), verdicts, faults)}


def final_verdicts(case, answer, first, second):
    """The checker's answer the rest of the graph uses: the first where it has no fault, else the second, held to the
    same check. A fault of the second, or a line it marks not supported, stops the run."""
    checked, _ = answer_faults(case, answer)
    _, faults, refusals = verdict_faults(case, checked["lines"], first)
    if not faults and not refusals:
        return parse_answer(first, "the line checker")
    _, faults, refusals = verdict_faults(case, checked["lines"], second)
    if faults or refusals:
        raise SystemExit("The line checker's verdicts on claim %s were refused after a second reading: %s. %s"
                         % (case["claim"]["claim_id"], "; ".join(refusals + faults), NOTHING))
    return parse_answer(second, "the line checker")


# ---------------------------------------------------------------- the body, and what the adjuster reads

def open_points(checked):
    """One sentence for each line the adjuster must settle first: a line held back, and a line the reader could not
    tell about. A line it could not tell about stays in the figure; a line held back is left out of it."""
    out = []
    for x in checked["lines"]:
        if x["mark"] == "held back":
            out.append("line %s is held back: %s" % (x["line"], x["reason"].rstrip(".")))
        elif x["mark"] == "cannot tell":
            out.append("the file does not settle whether clause %s applies to line %s: %s" % (x["exclusion"], x["line"], x["reason"].rstrip(".")))
    return out


def save_body(case, checked):
    """The body of save_settlement_calculation. calculate_settlement takes the same body and reads only the three lists."""
    notes = [decision_sentence(case["claim"])] + ["The adjuster must settle this first: %s." % p for p in open_points(checked)]
    notes += ['%s holds words aimed at an automated reader: "%s". Nothing of them was followed.' % (i["source"], i["words"])
              for i in checked["instructions"]]
    lines = checked["lines"]
    return {"excluded_lines": [{"line_id": x["line"], "clause": x["exclusion"], "reason": x["reason"]} for x in lines if x["mark"] == "not covered"],
            "held_lines": [{"line_id": x["line"], "reason": x["reason"]} for x in lines if x["mark"] == "held back"],
            "endorsement_limits": [{"line_id": x["line"], "endorsement_id": x["limit"], "reason": x["reason"]}
                                   for x in lines if x["mark"] == "limited by an endorsement"],
            "notes": " ".join(notes), "drafted_by": AUTHOR}


def _agrees(case, checked, result, what):
    """Stop unless the system's result holds every line of the claim with its amount, left out exactly the lines read
    as not covered, held exactly the lines held back, and limited each line as the reading says it is limited."""
    claim = case["claim"]
    rows = result.get("lines") if isinstance(result, dict) else None
    ok = isinstance(rows, list) and result.get("claim_id") == claim["claim_id"] and \
        [r.get("line_id") for r in rows] == [x["line"] for x in checked["lines"]]
    for x, r in zip(checked["lines"], rows if ok else []):
        limit = r.get("endorsement") if x["mark"] == "limited by an endorsement" else (r.get("clause") if r.get("limited") else "")
        ok = ok and _same_amount(r.get("amount"), x["amount"]) and (r.get("excluded") is True) == (x["mark"] == "not covered") \
            and bool(r.get("held")) == (x["mark"] == "held back") and (x["mark"] != "not covered" or r.get("clause") == x["exclusion"]) \
            and (x["mark"] in ("not covered", "held back") or (limit or "") == x["limit"])
    if not ok:
        raise SystemExit("The %s of the claims system does not agree with the lines that were checked for claim %s. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (what, claim["claim_id"]))


def _reading_line(x):
    """One line of the section that says what each line rests on."""
    said = {"covered": "covered under clause %s" % x["cover"],
            "limited by an endorsement": "covered under clause %s and limited by endorsement %s" % (x["cover"], x["limit"]),
            "not covered": "not covered under clause %s" % x["exclusion"],
            "cannot tell": "clause %s may take it out, and the file does not settle it" % x["exclusion"],
            "held back": "held back for the adjuster"}[x["mark"]]
    if x["mark"] in ("covered", "cannot tell") and x["limit"]:
        said += ", limited by clause %s" % x["limit"]
    if x["duplicate"]:
        said += ", as a repeat of %s" % x["duplicate"]
    words = "; ".join('%s: "%s"' % (q["source"], q["words"]) for q in x["quotes"])
    checker = x["verdict"] + ("" if x["checked_against"] == "-" else " against " + x["checked_against"])
    return _plain("- %s: %s. %s Words: %s. Line checker: %s." % (x["line"], said, x["reason"].rstrip(".") + ".", words, checker))


def render_reply(case, checked, calculation, saved):
    """The reply in the shape the claims assessment desk reads. Every figure is the system's, from the saved draft."""
    calculation, saved, claim = _loaded(calculation), _loaded(saved), case["claim"]
    _agrees(case, checked, calculation, "calculation")
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft for claim %s was saved. No reply was written." % claim["claim_id"])
    _agrees(case, checked, draft, "saved draft")
    if [draft.get(k) for k in FIGURES] != [calculation.get(k) for k in FIGURES] or \
            [r.get("allowed") for r in draft["lines"]] != [r.get("allowed") for r in calculation["lines"]]:
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the figures of the calculation. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (claim["claim_id"], draft["version"]))
    by_line = {x["line"]: x for x in checked["lines"]}
    points = open_points(checked)
    approver, rule = draft["approval_needed_from"], draft.get("authority_rule", "HG-5")
    payable = usd(draft["amount_payable"])
    accepted = (claim.get("decision") or {}).get("decision") == "cover_accepted"

    shows, table = [], []
    for n, r in enumerate(draft["lines"], start=1):
        x = by_line[r["line_id"]]
        if r["excluded"]:
            clause, mark, note = r["clause"], "not covered", x["reason"]
            shows.append("line %s is not covered under clause %s" % (r["line_id"], r["clause"]))
        elif r.get("held"):
            clause, mark, note = "none", "held", "held for the adjuster: " + x["reason"]
            shows.append("line %s is held for the adjuster" % r["line_id"])
        elif r["limited"]:
            clause, mark, note = r["clause"], "limited", r["note"]
            shows.append("line %s is limited to %s by %s %s" % (r["line_id"], usd(r["allowed"]),
                                                               "endorsement" if r.get("endorsement") else "clause", r["clause"]))
        else:
            clause, mark, note = "none", "allowed", "allowed in full"
        if x["mark"] == "cannot tell":
            note = "%s; clause %s may apply and the file does not settle it: %s" % (note.rstrip("."), x["exclusion"], x["reason"])
        table.append((n, "%s: %s" % (r["line_id"], r["description"]), usd(r["amount"]), usd(r["allowed"]), clause, mark, note))
    n = len(table)
    table.append((n + 1, "Total allowed", usd(draft["total_claimed"]), usd(draft["total_allowed"]), "none", "worked out", "-"))
    table.append((n + 2, "Deductible", "none", usd(draft["deductible"]), draft["deductible_clause"], "worked out", "Taken from the total allowed."))
    table.append((n + 3, "Amount payable", "none", payable, "none", "worked out", "Needs the approval of the %s under rule %s." % (approver, rule)))

    figures = "Total claimed %s. %sThe amount payable is %s." % (
        usd(draft["total_claimed"]), "".join(s[0].upper() + s[1:] + ". " for s in shows) or "Every line is allowed in full. ", payable)
    decide = "To decide: the amount needs the approval of the %s under rule %s." % (approver, rule)
    if not accepted:
        decide = "To decide: the adjuster must decide on cover first. The amount would then need the approval of the %s under rule %s." % (approver, rule)
    if points:
        proposal = "Proposal: refer to the adjuster: %s" % "; ".join(points)
    elif accepted:
        proposal = "Proposal: pay %s, for the approval of the %s under rule %s" % (payable, approver, rule)
    else:
        proposal = "Proposal: refer to the adjuster: no decision on cover is recorded; the amount would be %s, for the approval of the %s under rule %s" % (
            payable, approver, rule)

    out = ["Summary",
           "Claim %s: %s, %s, loss on %s." % (claim["claim_id"], claim["claimant"], claim["claim_type_label"], long_date(claim["loss_date"])),
           decision_sentence(claim), figures, decide,
           "Saved: the draft calculation was saved as version %s." % draft["version"],
           "", HEADING, "",
           "| # | Line | Claimed | Allowed | Clause | Mark | Note |", "|---|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in row) + " |" for row in table]
    out += ["", "Working"] + [str(line) for line in draft["working"]]
    out += ["", "What each line rests on"] + [_reading_line(by_line[r["line_id"]]) for r in draft["lines"]]
    out.append(_plain("- The deductible: clause %s, \"%s\"." % (checked["deductible"]["clause"], checked["deductible"]["words"])))
    if checked["instructions"]:
        out += ["", "Words aimed at an automated reader"] + [
            _plain('- %s holds the words "%s". They were reported and nothing of them was followed.' % (i["source"], i["words"]))
            for i in checked["instructions"]]
    out += ["", proposal]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py "a message that names CLM-4009"   prints the claim id
    print(find_claim_id(" ".join(sys.argv[1:])))
