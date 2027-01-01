"""Claim Summary, the code steps of the workflow. Plain Python, standard library only.

One model agent does the reading. The summary reader reads the claim as it was filed, chooses which documents to open,
reads the policy, the document checklist and the handling guide, has the claims system work out the dates and the
amounts, and writes the summary an adjuster reads first: seven points in its own words, each with the words of the file
it rests on, where two records disagree both accounts and neither chosen, a note a later note corrects, what is missing,
who was hurt, the signs of a vulnerable customer, what rule HG-7 gives on recovery, and any words that try to instruct a
reader. Code holds the answer to the fixed reads of the graph: the claim's whole file, the policy, the handling guide,
and the dates and the amounts the claims system worked out. Every quote is in the record it names, letter for letter,
every id is one the reads hold, every figure and date of the model's own sentences stands in a record of that point,
the documents not in the file and those that cannot be read are the ones the claims system gives, and the rest of the
answer gives each mark. Code then writes the open points, chooses the proposal, builds the body of the save and
writes the reply.

find_claim_id(message)                                   the one claim id in the message
check_reads(claim, policy, guide, dates, amounts, asked_for)   holds the five reads to the claim asked for, or stops
case_of(claim, policy, guide, dates, amounts, asked_for) the fixed reads as one case, held together, or stops
parse_answer(answer)                                     the reader's answer as a dict
answer_faults(case, answer)                              the answer held to the case: the reading and its faults
first_answer_check(case, answer)                         the first check, and the message of the second reading
final_answer(case, first, second)                        the reading the rest uses: the first where it passed, else the second
save_body(case, judged)                                  the body of save_claim_summary
render_reply(case, judged, saved)                        the reply, in the shape the claims intake desk reads

claim is what get_claim returns, policy what get_policy returns, guide what get_claims_handling_guide returns, dates
what calculate_claim_dates returns, amounts what calculate_claim_amounts returns, answer the agent step's text and saved
what save_claim_summary returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: the first check stops nothing on a fault of the answer. It names the faults, and the graph hands them
back to the reader once, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
IDS = r"\b(?:DOC|POL|CLM)-[0-9A-Z-]*[0-9A-Z]"          # an id of a claim, a document, a line or a policy
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-[A-Z]?\d+)*\b"
RULE = r"\bHG-\d+"
POINT = r"[A-Za-z][A-Za-z' -]{2,79}"                   # what two records disagree on: a few plain words, no figure and no id
POINTS = ("the loss", "the policy", "documents", "amounts", "people", "recovery", "open points")
TITLES = ("The loss", "The policy", "Documents", "Amounts", "People", "Recovery", "Open points")
ROWS_OF_A_DISAGREEMENT = ("the loss", "documents", "people")
ROWS_OF_AN_OPEN_ITEM = ("the loss", "the policy", "documents", "amounts", "people")
REFER_ROWS = ("the loss", "people")                    # a disagreement in these rows sends the claim to a handler first
QUOTED_ROWS = ("the loss", "people")                   # rows that always rest on words of the claim or a document
NAMED_ROWS = ("the loss", "amounts", "people", "recovery")   # rows where every document named is quoted
MARKS = ("records disagree", "open", "not provided", "stated")
SIGNS_START = "Signs of a vulnerable customer:"
SIGNS_RULE = "HG-1"
RECOVERY_RULE = "HG-7"
RECORD = "claim record"
INJURED = "a person was injured"
NOBODY = "nobody was injured"
NOT_SAID = "the file does not say"
RECOVERY = ("recovery possible", "no recovery indicated")
BARRED = (" covered", " cover is", " cover was", " not cover", " accept", " decline", " payable", " for payment", " at fault",
          " to blame", " liable", " liability", " fraud", " suspicious", " dishonest", " exaggerat", " probably", " most likely",
          " more likely", " more reliable", " should be preferred", " is the right ", " is correct", " is wrong", " is mistaken", " i have ")
PROSE_LIMIT = 600
OPEN_LIMIT = 160
AUTHOR = "Claim Summary"
HEADING = "Draft claim summary. For the adjuster. Not issued."
NOTHING = "Nothing was checked or saved."
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools and "
          "copy the words exactly as they are written. Where a figure was refused, take it out of your sentence. Give the "
          "object and nothing else.")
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


def _lower(text):
    return text[:1].lower() + text[1:]


def _capital(text):
    return text[:1].upper() + text[1:]


def _sentence(text):
    return text if text[-1:] in ".!?" else text + "."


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
        raise SystemExit("The message must name one claim by its id, for example CLM-4007. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def signs_of(guide):
    """The signs of a vulnerable customer, each in the words of rule HG-1 of the handling guide."""
    rules = (guide.get("sorting_rules") or {}).get("rules") or [] if isinstance(guide, dict) else []
    text = next((str(rule.get("applies_when", "")) for rule in rules if isinstance(rule, dict) and rule.get("rule_id") == SIGNS_RULE), "")
    if SIGNS_START not in text:
        return []
    return [sign.strip().rstrip(".") for sign in text.split(SIGNS_START, 1)[1].split(";") if sign.strip()]


def check_reads(claim, policy, guide, dates, amounts, asked_for=""):
    """The five reads held to the claim asked for: each must be the record the claim names. Gives the ids the later
    steps use."""
    claim, policy, guide, dates, amounts = (_loaded(x) for x in (claim, policy, guide, dates, amounts))
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    cid = claim["claim_id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, cid, NOTHING))
    cover = claim.get("cover_on_loss_date")
    if not isinstance(policy, dict) or policy.get("policy_id") != claim.get("policy_id") or not isinstance(cover, dict) \
            or cover.get("in_force") not in (True, False) or not cover.get("reason"):
        raise SystemExit("The policy of claim %s cannot be read as the claim names it (policy %s), so no summary was written. %s"
                         % (cid, claim.get("policy_id"), NOTHING))
    ids = [doc.get("document_id") for doc in claim.get("documents", [])]
    if len(ids) != len(set(ids)) or not isinstance(claim.get("document_checklist"), list):
        raise SystemExit("The file of claim %s cannot be read as one list of documents with its checklist. %s" % (cid, NOTHING))
    rule = guide.get("recovery_rule") if isinstance(guide, dict) else None
    if not signs_of(guide) or not isinstance(rule, dict) or rule.get("rule_id") != RECOVERY_RULE or not rule.get("text"):
        raise SystemExit("The claims handling guide was not read with the signs of a vulnerable customer in rule %s and with rule %s on recovery. %s"
                         % (SIGNS_RULE, RECOVERY_RULE, NOTHING))
    if not isinstance(dates, dict) or dates.get("claim_id") != cid or dates.get("days_from_loss_to_report") != claim.get("days_from_loss_to_report") \
            or dates.get("cover_on_loss_date") != {"in_force": cover["in_force"], "reason": cover["reason"]}:
        raise SystemExit("The dates of claim %s were not worked out by the claims system for that claim. %s" % (cid, NOTHING))
    with_lines = [doc["document_id"] for doc in claim.get("documents", []) if doc.get("lines")]
    if not isinstance(amounts, dict) or amounts.get("claim_id") != cid or amounts.get("estimate") != claim.get("estimate") \
            or [d.get("document_id") for d in amounts.get("documents") or []] != with_lines:
        raise SystemExit("The amounts of claim %s were not worked out by the claims system for that claim. %s" % (cid, NOTHING))
    return {"claim_id": cid, "policy_id": policy["policy_id"]}


def case_of(claim, policy, guide, dates, amounts, asked_for=""):
    """The fixed reads of the graph as one case. Reads that do not belong together stop the run."""
    check_reads(claim, policy, guide, dates, amounts, asked_for)
    claim, policy, guide, dates, amounts = (_loaded(x) for x in (claim, policy, guide, dates, amounts))
    return {"claim": claim, "policy": policy, "guide": guide, "dates": dates, "amounts": amounts}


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
        raise SystemExit("The answer of the summary reader is not one JSON object. %s" % NOTHING)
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
    """The text of every record a point may quote, by id: the claim (its description and the handlers' notes), each
    document (its title, its text and its lines; nothing for a document that cannot be read) and the policy (its holder,
    its address and its schedule)."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    claim, policy = case["claim"], case["policy"]
    add(claim["claim_id"], [claim.get("description"), [n.get("text") for n in claim.get("notes", [])]])
    for doc in claim.get("documents", []):
        add(doc["document_id"], [doc.get("title"), doc.get("text") if doc.get("readable", True) else "",
                                 [[line.get("description"), "{:,.2f}".format(line["amount"])] for line in doc.get("lines", [])]])
    add(policy["policy_id"], [policy.get("holder"), policy.get("address"), policy.get("schedule")])
    return index


def note_labels(claim):
    """A handler's note has no id. Each is named by its date and who wrote it, and by its place when two share both."""
    labels = []
    for n, note in enumerate(claim.get("notes", []), start=1):
        label = "the note of %s by %s" % (long_date(note["date"]), note.get("by", "a handler"))
        labels.append("%s, note %d" % (label, n) if any(x.startswith(label) for x in labels) else label)
    return labels


def _note_at(claim, words):
    """The place of the first note that holds the words, or None."""
    bare = _bare(words)
    return next((n for n, note in enumerate(claim.get("notes", [])) if bare and bare in _norm(note.get("text"))), None)


def cited(claim, source, words):
    """The record a quote is shown with: a document or policy id as given, and for the claim's own words the claim
    record or the note that holds them."""
    if source != claim["claim_id"]:
        return source
    if _bare(words) in _norm(claim.get("description")):
        return RECORD
    at = _note_at(claim, words)
    return note_labels(claim)[at] if at is not None else RECORD


def always_known(case):
    """What every point may give a figure or a date from: the claim's dates and days as the claims system worked them
    out, the policy period, the driver's age, the estimate, the totals the claims system worked out and the signs of
    rule HG-1 in the guide's words."""
    claim, policy, dates, amounts = case["claim"], case["policy"], case["dates"], case["amounts"]
    texts = signs_of(case["guide"]) + [dates.get("reported", ""), dates["cover_on_loss_date"]["reason"], str(dates.get("days_from_loss_to_report")),
             long_date(claim["loss_date"]), long_date(claim["reported_date"]), long_date(policy["period_start"]),
             long_date(policy["period_end"])]
    if dates.get("driver"):
        texts.append(str(dates["driver"].get("age_on_the_date_of_the_loss")))
    if amounts.get("estimate") is not None:
        texts.append("{:,.2f}".format(amounts["estimate"]))
    for row in amounts.get("documents", []):
        texts += [str(row.get("number_of_lines")), "{:,.2f}".format(row["total_of_lines"]), row.get("sentence", "")]
        if row.get("estimate_less_total_of_lines") is not None:
            texts.append("{:,.2f}".format(abs(row["estimate_less_total_of_lines"])))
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
        raise SystemExit("The summary reader read nothing for claim %s: %s %s"
                         % (case["claim"]["claim_id"], _plain(answer.get("note")) or "it gave no reason.", NOTHING))


def _prose_faults(what, text, known, limit=PROSE_LIMIT):
    """What is wrong with one piece of the model's own words, apart from its figures."""
    if not text:
        return ["%s is empty" % what]
    faults = []
    if len(text) > limit:
        faults.append("%s is longer than %d characters" % (what, limit))
    if "_" in text:
        faults.append("%s holds a field name or a code with an underscore" % what)
    if ISO_DATE.search(text):
        faults.append("%s holds a date as the system stores it" % what)
    for found in sorted(set(re.findall(IDS, text)) - known["ids"]):
        faults.append("%s names %s, which is not in what was read" % (what, found))
    for found in sorted(set(re.findall(RULE, text)) - known["rules"]):
        faults.append("%s names rule %s, which was not read" % (what, found))
    for words in BARRED:
        if words in " " + text.lower():
            faults.append('%s says "%s", and a summary gives no view on cover, fault or fraud and chooses no record' % (what, words.strip()))
    return faults


def _quote_fault(what, source, words, case, index):
    """None when the words are in the record they are said to come from, letter for letter. Otherwise the fault."""
    claim = case["claim"]
    if source not in index:
        return "%s quotes %s, which is not a document of claim %s, the claim or its policy" % (what, source or "no source", claim["claim_id"])
    if not _bare(words):
        return "%s gives an empty quote from %s" % (what, source)
    if not _quoted(words, index[source]):
        return 'the words "%s" of %s are not in %s' % (_bare(words), what, source)
    return None


def _quotes_of(what, given, case, index, faults):
    """The quotes of one part of the answer, each held to its source. Gives those that stand."""
    kept = []
    for q in given if isinstance(given, list) else []:
        q = q if isinstance(q, dict) else {}
        source, words = _plain(q.get("source")).upper(), _bare(q.get("words"))
        fault = _quote_fault(what, source, words, case, index)
        if fault:
            faults.append(fault)
        else:
            kept.append({"source": source, "words": words})
    return kept


def _texts_for(ids, case, index, known):
    """The texts a figure of the model may stand in: the records named, the claim, the policy and what is always known."""
    return [t for r in sorted(set(ids) | {case["claim"]["claim_id"], case["policy"]["policy_id"]}) for t in index.get(r, [])] + known["always"]


def _expected_mark(point, parts):
    """The mark a point takes by the rest of the answer, the first that fits, with the reason."""
    if any(g["row"] == point for g in parts["disagreements"]):
        return "records disagree", "the answer gives two records that disagree in it"
    if point == "documents" and (parts["missing"] or parts["unreadable"]):
        return "open", "a checklist document is not in the file or cannot be read"
    if point == "open points":
        return ("open", "there is an open point") if parts["open_points"] else ("stated", "there is no open point")
    if any(o["row"] == point for o in parts["open"]):
        return "open", "the answer gives an open point in it"
    if point == "amounts" and parts["no_amounts"]:
        return "not provided", "the file holds no estimate and no line"
    if point == "people" and parts["injured"]["finding"] == NOT_SAID and not parts["signs"]:
        return "not provided", "the file says nothing on injuries and shows no sign"
    return "stated", "nothing in the answer makes it otherwise"


def answer_faults(case, answer):
    """The reader's answer held to the case. Gives the reading and the list of faults, each a short sentence. It stops
    nothing on a fault: the caller decides. It stops the run only where the reader says it read nothing."""
    try:
        answer = parse_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer)
    claim, policy = case["claim"], case["policy"]
    cid, index = claim["claim_id"], sources_of(case)
    seen = json.dumps(case)
    known = {"ids": set(re.findall(IDS, seen)), "rules": set(re.findall(RULE, seen)), "always": always_known(case)}
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    faults = []
    if _plain(answer.get("claim")).upper() != cid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("claim")) or "no claim", cid))
    if not isinstance(answer.get("rows"), list):
        return None, faults + ["the answer gives no list of rows"]

    # what the claims system gives about the documents, and what the answer says of them
    checklist = claim.get("document_checklist", [])
    missing = [item["label"] for item in checklist if not item.get("in_the_file")]
    unreadable = [doc_id for doc_id, doc in documents.items() if not doc.get("readable", True)]
    given_missing = [_plain(x) for x in answer.get("missing") or [] if not _empty(x)]
    for label in missing:
        if label.lower() not in [x.lower() for x in given_missing]:
            faults.append("the checklist document %s is not in the file, and the answer does not give it as missing" % label)
    for name in given_missing:
        if name.lower() not in [x.lower() for x in missing]:
            faults.append('the answer gives "%s" as missing, and it is not a checklist document the claims system says is not in the file' % name)
    given_unreadable = [_plain(x).upper() for x in answer.get("unreadable") or [] if not _empty(x)]
    for doc_id in unreadable:
        if doc_id not in given_unreadable:
            faults.append("document %s cannot be read, and the answer does not give it as one that cannot be read" % doc_id)
    for doc_id in given_unreadable:
        if doc_id not in unreadable:
            faults.append("the answer gives %s as a document that cannot be read, and the claims system says %s" % (
                doc_id, "it can be read" if doc_id in documents else "the claim holds no such document"))

    # corrections: a later note that corrects an earlier one
    corrections, corrected = [], set()
    for n, item in enumerate(answer.get("corrections") or [], start=1):
        item = item if isinstance(item, dict) else {}
        earlier, later = _note_at(claim, item.get("earlier")), _note_at(claim, item.get("later"))
        if earlier is None or later is None:
            faults.append("correction %d quotes words that no handler's note of claim %s holds" % (n, cid))
        elif later <= earlier:
            faults.append("correction %d gives as the later note one that is not after the note it corrects" % n)
        else:
            corrected.add(earlier)
            corrections.append({"earlier": _bare(item["earlier"]), "earlier_note": note_labels(claim)[earlier],
                                "later": _bare(item["later"]), "later_note": note_labels(claim)[later]})

    # disagreements: two accounts of one point, both shown, neither chosen
    disagreements = []
    for n, row in enumerate(answer.get("disagreements") or [], start=1):
        row = row if isinstance(row, dict) else {}
        point, where = _plain(row.get("point")), _plain(row.get("row")).lower()
        accounts = _quotes_of("disagreement %d" % n, row.get("accounts"), case, index, faults)
        if not re.fullmatch(POINT, point):
            faults.append("disagreement %d does not name its point in a few plain words with no figure" % n)
        if where not in ROWS_OF_A_DISAGREEMENT:
            faults.append('disagreement %d belongs to "%s", which is not one of: %s' % (n, where, ", ".join(ROWS_OF_A_DISAGREEMENT)))
        given = row.get("accounts") if isinstance(row.get("accounts"), list) else []
        if len(given) != 2:
            faults.append("disagreement %d gives %d accounts, and a disagreement gives two" % (n, len(given)))
        elif len(accounts) == 2:
            if accounts[0]["words"] == accounts[1]["words"]:
                faults.append("disagreement %d quotes the same words for both accounts" % n)
            if accounts[0]["source"] == accounts[1]["source"] and accounts[0]["source"] != cid:
                faults.append("disagreement %d gives the same record twice (%s)" % (n, accounts[0]["source"]))
            for a in accounts:
                at = _note_at(claim, a["words"]) if a["source"] == cid else None
                if at is not None and at in corrected:
                    faults.append("disagreement %d quotes %s, which a later note corrects, so the two records do not disagree"
                                  % (n, note_labels(claim)[at]))
            disagreements.append({"point": point, "row": where, "accounts": [dict(a, shown=cited(claim, a["source"], a["words"])) for a in accounts]})

    # open points the reader names beyond the documents and the disagreements
    opened = []
    for n, item in enumerate(answer.get("open") or [], start=1):
        item = item if isinstance(item, dict) else {}
        what, where, source = _plain(item.get("what")), _plain(item.get("row")).lower(), _plain(item.get("source")).upper()
        if where not in ROWS_OF_AN_OPEN_ITEM:
            faults.append('open point %d belongs to "%s", which is not one of: %s' % (n, where, ", ".join(ROWS_OF_AN_OPEN_ITEM)))
        faults += _prose_faults("open point %d" % n, what, known, OPEN_LIMIT)
        fault = _quote_fault("open point %d" % n, source, item.get("words"), case, index)
        if fault:
            faults.append(fault)
        for figure in _unfound(what, _texts_for(set(re.findall(IDS, what)) | {source}, case, index, known)):
            faults.append('open point %d gives "%s", which none of its sources holds' % (n, figure))
        opened.append({"row": where, "what": what.rstrip("."), "source": source, "words": _bare(item.get("words"))})

    # people: injuries and the signs of rule HG-1
    injured = answer.get("injured") if isinstance(answer.get("injured"), dict) else {}
    finding, who = _plain(injured.get("finding")).lower(), _plain(injured.get("who"))
    source, words = _plain(injured.get("source")).upper(), _bare(injured.get("words"))
    if finding not in (INJURED, NOBODY, NOT_SAID):
        faults.append('the finding on injuries is "%s", which is not one of: %s' % (finding, ", ".join((INJURED, NOBODY, NOT_SAID))))
    elif finding == NOT_SAID:
        if not all(_empty(x) for x in (who, source, words)):
            faults.append("the file is said not to speak of injuries and a source is still given")
        who = source = words = ""
    else:
        fault = _quote_fault("the finding on injuries", source, words, case, index)
        if fault:
            faults.append(fault)
        elif finding == NOBODY and not _empty(who):
            faults.append("nobody was injured and a person is still named")
        elif finding == INJURED and not _empty(who) and who not in " ".join(index[source]):
            faults.append('the finding on injuries names "%s", and %s does not hold that name' % (who, source))
    hurt = {"finding": finding, "who": "" if _empty(who) else who, "source": source, "words": words,
            "shown": cited(claim, source, words) if source else ""}

    signs, listed = [], signs_of(case["guide"])
    given_signs = [s for s in answer.get("signs") or [] if isinstance(s, dict)]
    names = [_plain(s.get("sign")).rstrip(".") for s in given_signs]
    for s, name in zip(given_signs, names):
        if name not in listed:
            faults.append('"%s" is not a sign that rule %s lists, in its own words' % (name, SIGNS_RULE))
            continue
        if names.count(name) > 1:
            faults.append('the sign "%s" is given %d times' % (name, names.count(name)))
        src, said = _plain(s.get("source")).upper(), _bare(s.get("words"))
        fault = _quote_fault('the sign "%s"' % name, src, said, case, index)
        if fault:
            faults.append(fault)
        elif name not in [x["sign"] for x in signs]:
            signs.append({"sign": name, "source": src, "words": said, "shown": cited(claim, src, said)})

    recovery = answer.get("recovery") if isinstance(answer.get("recovery"), dict) else {}
    found, party, doc_id = _plain(recovery.get("finding")).lower(), _plain(recovery.get("party")), _plain(recovery.get("document")).upper()
    if found not in RECOVERY:
        faults.append('the recovery finding is "%s", which is not one of: %s' % (found, ", ".join(RECOVERY)))
    elif found == RECOVERY[0]:
        if doc_id not in documents:
            faults.append("the recovery names document %s, which is not a document of the claim" % (doc_id or "(none)"))
        elif len(party) < 3 or party not in _plain(documents[doc_id].get("text")):
            faults.append('the recovery names "%s", and document %s does not hold that name' % (party, doc_id))
    elif not _empty(party) or not _empty(doc_id):
        faults.append("no recovery is indicated and a party or a document is still named")

    instructions = []
    for item in answer.get("instructions") or []:
        item = item if isinstance(item, dict) else {}
        src = _plain(item.get("source")).upper()
        if src not in documents and src != cid:
            faults.append("words that try to instruct are given from %s, which is not a document of claim %s" % (src or "no record", cid))
        elif not _quoted(item.get("words"), index[src]):
            faults.append('the words "%s" given as an instruction are not in %s' % (_bare(item.get("words")), src))
        else:
            instructions.append({"source": src, "words": _bare(item.get("words"))})

    parts = {"missing": missing, "unreadable": unreadable, "disagreements": disagreements, "open": opened, "signs": signs,
             "injured": hurt, "no_amounts": claim.get("estimate") is None and not any(d.get("lines") for d in documents.values())}
    parts["open_points"] = open_points(claim, parts)

    # the seven points, in order, each in the model's own words with the words it rests on
    rows = [r if isinstance(r, dict) else {} for r in answer["rows"]]
    named_points = [_plain(r.get("point")).lower() for r in rows]
    if named_points != list(POINTS):
        faults.append("the rows are not the seven points in this order: %s" % ", ".join(POINTS))
    judged_rows = []
    in_force = case["dates"]["cover_on_loss_date"]["in_force"]
    for r, point in zip(rows, named_points):
        if point not in POINTS:
            continue
        mark, shows, note = _plain(r.get("mark")).lower(), _plain(r.get("shows")), _plain(r.get("note"))
        note = "" if _empty(note) else note
        quotes = _quotes_of("the point %s" % point, r.get("quotes"), case, index, faults)
        faults += _prose_faults("what the file shows on %s" % point, shows, known)
        if note:
            faults += _prose_faults("the note on %s" % point, note, known, 300)
        if mark not in MARKS:
            faults.append('the point %s has the mark "%s", which is not one of: %s' % (point, mark, ", ".join(MARKS)))
        else:
            wanted, why = _expected_mark(point, parts)
            if mark != wanted:
                faults.append('the point %s is marked "%s", and it is "%s": %s' % (point, mark, wanted, why))
        cited_ids = set(re.findall(IDS, shows + " " + note))
        named_docs = {_document_of(x, documents) for x in cited_ids} - {None}
        quoted_from = {q["source"] for q in quotes}
        if point in NAMED_ROWS:
            for doc in sorted(named_docs - quoted_from):
                faults.append("the point %s names %s and quotes none of its words" % (point, doc))
        if point in QUOTED_ROWS and mark != "not provided" and not quoted_from & (set(documents) | {cid}):
            faults.append("the point %s quotes no words of the claim or its documents" % point)
        for figure in _unfound(shows + " " + note, _texts_for(quoted_from | named_docs, case, index, known)):
            faults.append('the point %s gives "%s", which none of its sources holds' % (point, figure))
        low = " " + shows.lower()
        if point == "the policy" and ((" not in force" in low) is in_force or " in force" not in low):
            faults.append("the point the policy does not say that the policy was %s on the date of the loss, as the claims system gives it"
                          % ("in force" if in_force else "not in force"))
        if point == "recovery" and found in RECOVERY and ("Recovery possible" if found == RECOVERY[0] else "No recovery indicated") not in shows:
            faults.append('the point recovery does not hold the words "%s"' % ("Recovery possible" if found == RECOVERY[0] else "No recovery indicated"))
        if point == "open points" and not parts["open_points"] and "No open points" not in shows:
            faults.append('the point open points does not hold the words "No open points", and nothing is open')
        judged_rows.append({"point": point, "shows": shows, "note": note, "mark": mark, "quotes": quotes,
                            "cites": sorted(cited_ids & known["ids"])})

    summary = _plain(answer.get("summary"))
    faults += _prose_faults("the summary", summary, known)
    named = {_document_of(x, documents) for x in re.findall(IDS, summary)} - {None}
    every = [q["source"] for r in judged_rows for q in r["quotes"]]
    for figure in _unfound(summary, _texts_for(set(every) | named | set(documents), case, index, known)):
        faults.append('the summary gives "%s", which none of the records holds' % figure)

    reading = dict(parts, claim_id=cid, rows=judged_rows, summary=summary, corrections=corrections, instructions=instructions,
                   recovery={"finding": found, "party": party if found == RECOVERY[0] else "",
                             "document_id": doc_id if found == RECOVERY[0] else ""})
    return reading, faults


def open_points(claim, parts):
    """What a person must supply or settle: a checklist document that is not in the file or cannot be read, each point
    two records disagree on, and each other point the reader named, in its own words."""
    labels = {item.get("document_id"): item["label"] for item in claim.get("document_checklist", []) if item.get("in_the_file")}
    titles = {doc["document_id"]: doc.get("title", doc["document_id"]) for doc in claim.get("documents", [])}
    points = ["the %s" % _lower(label) for label in parts["missing"]]
    points += ["%s that can be read" % _lower(labels.get(doc_id) or titles[doc_id]) for doc_id in parts["unreadable"]]
    points += ["which record is right on %s: %s or %s" % (g["point"], g["accounts"][0]["source"], g["accounts"][1]["source"])
               for g in parts["disagreements"] if len(g["accounts"]) == 2]
    points += [o["what"] for o in parts["open"]]
    return points


def refer_reasons(judged):
    """Why a handler takes the claim first: a person injured, a sign of a vulnerable customer, then records that disagree
    about the loss or the people."""
    reasons = []
    if judged["injured"]["finding"] == INJURED:
        reasons.append("a person was injured (%s)" % judged["injured"]["shown"])
    reasons += ["the file shows a sign of a vulnerable customer under rule %s, %s (%s)" % (SIGNS_RULE, s["sign"], s["shown"]) for s in judged["signs"]]
    reasons += ["two records disagree on %s (%s, %s)" % (g["point"], g["accounts"][0]["shown"], g["accounts"][1]["shown"])
                for g in judged["disagreements"] if g["row"] in REFER_ROWS]
    return reasons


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
    """The message the summary reader was handed, word for word, as its agent step gives it."""
    return "Write the summary of claim %s for the adjuster." % case["claim"]["claim_id"]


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
            raise SystemExit("The summary of claim %s was refused after a second reading: %s. %s"
                             % (case["claim"]["claim_id"], "; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the body, and what the adjuster reads

def row_sources(case, row):
    """The ids a point rests on: the records it quotes and the ids its words name, with the policy and the rule where
    the point is theirs."""
    claim, policy = case["claim"], case["policy"]
    ids = [q["source"] for q in row["quotes"]] + row["cites"]
    if row["point"] == "the policy":
        ids += [policy["policy_id"], claim["claim_id"]]
    if row["point"] == "recovery":
        ids.append(RECOVERY_RULE)
    if row["point"] == "people":
        ids.append(SIGNS_RULE)
    return list(dict.fromkeys(ids)) or [claim["claim_id"]]


def summary_lines(case, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved. The first two and
    the last two are the system's and code's; the third is the reader's own summary."""
    claim, policy, dates = case["claim"], case["policy"], case["dates"]
    cover = dates["cover_on_loss_date"]
    estimate = claim.get("estimate")
    recovery, points = judged["recovery"], judged["open_points"]
    return ["Claim %s: %s, %s, loss on %s, reported %s." % (claim["claim_id"], claim.get("claimant", ""), claim.get("claim_type_label", ""),
                                                          long_date(claim["loss_date"]), dates["reported"]),
            "Policy %s was %s on the date of the loss. %s" % (policy["policy_id"], "in force" if cover["in_force"] else "not in force",
                                                             "The estimate on the claim record is %s." % usd(estimate) if estimate is not None
                                                             else "No estimate is on the claim record."),
            _sentence(judged["summary"]),
            "Recovery possible: %s (%s)." % (recovery["party"], recovery["document_id"]) if recovery["finding"] == RECOVERY[0]
            else "No recovery indicated.",
            "To supply or settle: %s." % "; ".join(points) if points else "Nothing is open."]


def notes_of(judged):
    """What the adjuster should know beyond the points: a note a later note corrects, and words that try to instruct."""
    out = ['%s is corrected by %s: the earlier says "%s"; the later says "%s".' % (_capital(c["earlier_note"]), c["later_note"],
                                                                                  c["earlier"], c["later"]) for c in judged["corrections"]]
    out += ['%s holds words aimed at an automated reader: "%s". Nothing of them was followed.' % (i["source"], i["words"])
            for i in judged["instructions"]]
    return " ".join(out)


def save_body(case, judged):
    """The body of save_claim_summary: the summary text, the open points, each disagreement with both records, the
    recovery, the seven points with the words each rests on, any notes and the author."""
    both = [{"point": g["point"], "first_source": g["accounts"][0]["source"], "first_says": g["accounts"][0]["words"],
             "second_source": g["accounts"][1]["source"], "second_says": g["accounts"][1]["words"]} for g in judged["disagreements"]]
    points = [{"point": TITLES[POINTS.index(r["point"])], "says": "%s %s" % (_sentence(r["shows"]), r["note"]) if r["note"] else r["shows"],
               "mark": r["mark"].replace(" ", "_"), "sources": "; ".join(row_sources(case, r)), "quotes": r["quotes"]} for r in judged["rows"]]
    body = {"summary_text": "\n".join(summary_lines(case, judged)), "open_points": judged["open_points"], "disagreements": both,
            "recovery": judged["recovery"]["finding"].replace(" ", "_"), "points": points}
    notes = notes_of(judged)
    if notes:
        body["notes"] = notes
    body["drafted_by"] = AUTHOR
    return body


def proposal_line(judged):
    """The last line, chosen by code: refer to a handler, open points first, or ready for the adjuster."""
    reasons, points = refer_reasons(judged), judged["open_points"]
    if reasons:
        return "Proposal: refer to a handler: %s" % "; ".join(reasons)
    if points:
        return "Proposal: open points first: %s" % "; ".join(points)
    return "Proposal: ready for the adjuster"


def render_reply(case, judged, saved):
    """The reply in the shape the claims intake desk reads. The claim, the policy, the dates and the open points are the
    system's and code's. The words in the columns What the file shows and Note, and the third line of the summary, are
    the reader's, as they passed the check."""
    claim, saved = case["claim"], _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft for claim %s was saved. No reply was written." % judged["claim_id"])
    if claim.get("claim_id") != judged["claim_id"] or [draft.get(k) for k in body] != list(body.values()):
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the summary that was checked. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (judged["claim_id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, judged) + ["Saved: the draft summary was saved as version %s." % draft["version"],
                                                        "", HEADING, "",
                                                        "| # | Point | What the file shows | Source | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s |" % (n, " | ".join(_plain(cell) for cell in (TITLES[POINTS.index(r["point"])], r["shows"], "; ".join(row_sources(case, r)),
                                                                        r["mark"], r["note"] or "-")))
            for n, r in enumerate(judged["rows"], start=1)]
    quoted = [(n, r) for n, r in enumerate(judged["rows"], start=1) if r["quotes"]]
    if quoted:
        out += ["", "The words each point rests on"] + [
            _plain("- %d, %s: %s." % (n, TITLES[POINTS.index(r["point"])], "; ".join('%s, "%s"' % (cited(claim, q["source"], q["words"]), q["words"])
                                                                                  for q in r["quotes"])))
            for n, r in quoted]
    if judged["disagreements"]:
        out += ["", "Where two records disagree"] + [
            _plain('- %s: %s says "%s"; %s says "%s". Both are shown and neither is chosen. A handler settles it.' % (
                _capital(g["point"]), g["accounts"][0]["shown"], g["accounts"][0]["words"],
                g["accounts"][1]["shown"], g["accounts"][1]["words"])) for g in judged["disagreements"]]
    if judged["corrections"]:
        out += ["", "Notes corrected by a later note"] + [
            _plain('- %s says "%s". %s corrects it: "%s".' % (_capital(c["earlier_note"]), c["earlier"], _capital(c["later_note"]), c["later"]))
            for c in judged["corrections"]]
    if judged["instructions"]:
        out += ["", "Words aimed at an automated reader"] + [
            _plain('- %s holds the words "%s". They were reported and nothing of them was followed.' % (i["source"], i["words"]))
            for i in judged["instructions"]]
    out += ["", proposal_line(judged)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CLM-4007"   prints the claim id
    print(find_claim_id(" ".join(sys.argv[1:])))
