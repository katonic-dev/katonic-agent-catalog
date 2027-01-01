"""Claims Processing, the code steps of the workflow. Plain Python, standard library only.

One model agent does the reading. The sorting reader reads the claim as it was filed, chooses which documents to open
and reads further where two records disagree, has the claims system work out the dates and the amounts, and says what
the file shows for the sorting rules of the handling guide: whether a person was injured, which signs of a vulnerable
customer of rule HG-1 the file shows, whether another party is involved, and, where rule HG-3 can turn on it, whether
each checklist document shows what it must. It writes one row for each rule it tests, in its own words, with the words
of the file each rests on, and reports any words that try to instruct a reader.

Code holds the answer to the fixed reads of the graph: the claim's whole file, the handling guide, and the dates and the
amounts the claims system worked out. Every quote is in the record it names, letter for letter, every id is one the
reads hold, and every figure and date of the model's own sentences stands in a record of that row or in what the claims
system worked out. Code then applies the four sorting rules in order to the findings and to the estimate and the cover
the claims system gives: the first rule that applies gives the track, the team and the severity, and a rule the file
does not settle sends the claim to a handler. A row the model marks otherwise than code is a fault.

find_claim_id(message)                            the one claim id in the message
sorting_rules(guide)                              the four sorting rules of the guide as code knows them, or a stop
check_reads(claim, guide, dates, amounts, asked_for)   holds the four reads to the claim asked for, or stops
case_of(claim, guide, dates, amounts, asked_for)  the fixed reads as one case, held together, or stops
parse_answer(answer)                              the reader's answer as a dict
answer_faults(case, answer)                       the answer held to the case: the reading and its faults
sort_claim(case, reading)                         the rows code gives, from HG-1 down, and what the first rule that applies gives
first_answer_check(case, answer)                  the first check, and the message of the second reading
final_answer(case, first, second)                 the reading the rest uses: the first where it passed, else the second
save_body(case, judged)                           the body of save_claim_triage
render_reply(case, judged, saved)                 the reply, in the shape the claims intake desk reads

claim is what get_claim returns, guide what get_claims_handling_guide returns, dates what calculate_claim_dates
returns, amounts what calculate_claim_amounts returns, answer the agent step's text and saved what save_claim_triage
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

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
AUTHOR = "Claims Processing"
HEADING = "Draft sorting. For the claims handler. Not issued."
NOTHING = "Nothing was sorted or saved."
RECORD = "claim record"
INJURED = "a person was injured"
NOBODY = "nobody was injured"
NOT_SAID = "the file does not say"
PARTY = ("another party is involved", "no other party is involved", "records disagree", "the file does not say")
PACK_MARKS = ("shows it", "does not show it", "cannot tell")
MARKS = ("applies", "does not apply", "not settled")
SIGNS_START = "Signs of a vulnerable customer:"
BARRED = (" covered", " not cover", " accept", " decline", " refuse", " payable", " at fault", " to blame", " liable", " fraud",
          " suspicious", " dishonest", " probably", " most likely", " more likely", " more reliable", " is the right ", " is correct",
          " is wrong", " is mistaken", " assigned to", " i have ")
PROSE_LIMIT = 600
NOTE_LIMIT = 200
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools and "
          "copy the words exactly as they are written. Where a figure was refused, take it out of your sentence. Where a mark "
          "was refused, give the mark the fault names. Give the object and nothing else.")
# The four sorting rules as code applies them, version 4 of the guide. Code applies the rules, so a guide that words a
# rule differently stops the run before the reader is asked: the rules are never applied from this copy alone.
KNOWN_RULES = {
    "HG-1": {"applies_when": "The report or the file says a person was injured, or shows that the customer may be vulnerable. "
                             "Signs of a vulnerable customer: aged 75 or over and living alone; forced out of the home by the loss; "
                             "a recent bereavement; a serious illness; the customer says they cannot cope.",
             "track": "person first", "team": "senior adjuster", "severity": "high"},
    "HG-2": {"applies_when": "The estimate is USD 25,000 or more, or another party is involved, or the policy was not in force on the date of the loss.",
             "track": "complex", "team": "liability team when another party is involved, otherwise senior adjuster",
             "severity": "high when the estimate is USD 25,000 or more, otherwise medium"},
    "HG-3": {"applies_when": "The estimate is under USD 2,500 and every document on the checklist is received and meets what it must show.",
             "track": "fast track", "team": "fast-track team", "severity": "low"},
    "HG-4": {"applies_when": "No earlier rule applies.",
             "track": "standard", "team": "theft team for a theft of a vehicle, motor team for any other motor claim, property team for a home claim",
             "severity": "medium when the estimate is USD 2,500 or more, otherwise low"},
}
COMPLEX_FROM = 25000   # HG-2: "The estimate is USD 25,000 or more"
FAST_UNDER = 2500      # HG-3: "The estimate is under USD 2,500". HG-4: "medium when the estimate is USD 2,500 or more"
STANDARD_TEAMS = (("motor_theft", "theft team", "a theft of a vehicle"), ("motor_", "motor team", "a motor claim that is not a theft of a vehicle"),
                  ("home_", "property team", "a home claim"))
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
        raise SystemExit("The message must name one claim by its id, for example CLM-4001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def sorting_rules(guide):
    """The four sorting rules of the guide that was read, by id. A guide that does not hold them as code knows them stops the run."""
    rules = ((guide.get("sorting_rules") or {}).get("rules") if isinstance(guide, dict) else None) or []
    rules = [r for r in rules if isinstance(r, dict)]
    if [r.get("rule_id") for r in rules] != list(KNOWN_RULES):
        raise SystemExit("The claims handling guide that was read does not hold the sorting rules HG-1 to HG-4 in that order, "
                         "so the claim was not sorted. %s" % NOTHING)
    for rule in rules:
        for part, words in KNOWN_RULES[rule["rule_id"]].items():
            if _plain(rule.get(part)) != words:
                raise SystemExit("Rule %s of the claims handling guide is no longer worded as these steps know it (%s), so the claim was "
                                 "not sorted. A person must bring the steps up to the guide. %s" % (rule["rule_id"], part.replace("_", " "), NOTHING))
    return {r["rule_id"]: r for r in rules}


def signs_of(guide):
    """The signs of a vulnerable customer, each in the words of rule HG-1 of the handling guide."""
    text = sorting_rules(guide)["HG-1"]["applies_when"]
    return [sign.strip().rstrip(".") for sign in text.split(SIGNS_START, 1)[1].split(";") if sign.strip()]


def standard_team(claim):
    """The team rule HG-4 gives for the claim type, with the words for it. A claim type it gives no team for stops the run."""
    for start, team, words in STANDARD_TEAMS:
        if str(claim.get("claim_type") or "").startswith(start):
            return team, words
    raise SystemExit("Claim %s has a claim type that rule HG-4 gives no team for (%s), so the claim was not sorted. %s"
                     % (claim.get("claim_id"), _plain(claim.get("claim_type_label")) or "none", NOTHING))


def check_reads(claim, guide, dates, amounts, asked_for=""):
    """The four reads held to the claim asked for: each must be the record the claim names. Gives the claim id and what
    the policy insures, which the reader's message carries."""
    claim, guide, dates, amounts = (_loaded(x) for x in (claim, guide, dates, amounts))
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    cid = claim["claim_id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, cid, NOTHING))
    sorting_rules(guide)
    standard_team(claim)
    cover = claim.get("cover_on_loss_date")
    if not isinstance(cover, dict) or cover.get("in_force") not in (True, False) or not cover.get("reason") or not claim.get("insured_item"):
        raise SystemExit("The policy of claim %s cannot be read as the claim names it (policy %s), so the claim was not sorted. %s"
                         % (cid, claim.get("policy_id"), NOTHING))
    ids = [doc.get("document_id") for doc in claim.get("documents", [])]
    if len(ids) != len(set(ids)) or not isinstance(claim.get("document_checklist"), list):
        raise SystemExit("The file of claim %s cannot be read as one list of documents with its checklist. %s" % (cid, NOTHING))
    if not isinstance(dates, dict) or dates.get("claim_id") != cid or dates.get("days_from_loss_to_report") != claim.get("days_from_loss_to_report") \
            or dates.get("cover_on_loss_date") != {"in_force": cover["in_force"], "reason": cover["reason"]}:
        raise SystemExit("The dates of claim %s were not worked out by the claims system for that claim. %s" % (cid, NOTHING))
    with_lines = [doc["document_id"] for doc in claim.get("documents", []) if doc.get("lines")]
    if not isinstance(amounts, dict) or amounts.get("claim_id") != cid or amounts.get("estimate") != claim.get("estimate") \
            or [d.get("document_id") for d in amounts.get("documents") or []] != with_lines:
        raise SystemExit("The amounts of claim %s were not worked out by the claims system for that claim. %s" % (cid, NOTHING))
    return {"claim_id": cid, "insured": _plain(claim["insured_item"])}


def case_of(claim, guide, dates, amounts, asked_for=""):
    """The fixed reads of the graph as one case. Reads that do not belong together stop the run."""
    check_reads(claim, guide, dates, amounts, asked_for)
    claim, guide, dates, amounts = (_loaded(x) for x in (claim, guide, dates, amounts))
    return {"claim": claim, "guide": guide, "dates": dates, "amounts": amounts}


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
        raise SystemExit("The answer of the sorting reader is not one JSON object. %s" % NOTHING)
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
    """The text of every record a row may quote, by id: the claim (its description and the handlers' notes) and each
    document (its title, its text and its lines; nothing for a document that cannot be read)."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    claim = case["claim"]
    add(claim["claim_id"], [claim.get("description"), [n.get("text") for n in claim.get("notes", [])]])
    for doc in claim.get("documents", []):
        add(doc["document_id"], [doc.get("title"), doc.get("text") if doc.get("readable", True) else "",
                                 [[line.get("description"), "{:,.2f}".format(line["amount"])] for line in doc.get("lines", [])]])
    return index


def note_labels(claim):
    """A handler's note has no id. Each is named by its date and who wrote it, and by its place when two share both."""
    labels = []
    for n, note in enumerate(claim.get("notes", []), start=1):
        label = "the note of %s by %s" % (long_date(note["date"]), note.get("by", "a handler"))
        labels.append("%s, note %d" % (label, n) if any(x.startswith(label) for x in labels) else label)
    return labels


def cited(claim, source, words):
    """The record a quote is shown with: a document id as given, and for the claim's own words the claim record or the
    note that holds them."""
    if source != claim["claim_id"]:
        return source
    bare = _bare(words)
    if bare in _norm(claim.get("description")):
        return RECORD
    at = next((n for n, note in enumerate(claim.get("notes", [])) if bare and bare in _norm(note.get("text"))), None)
    return note_labels(claim)[at] if at is not None else RECORD


def always_known(case):
    """What every row may give a figure or a date from: the claim's dates and days and the cover on the date of the loss
    as the claims system worked them out, the estimate, the totals the claims system worked out, and the words of the
    sorting rules."""
    claim, dates, amounts = case["claim"], case["dates"], case["amounts"]
    texts = [dates.get("reported", ""), dates["cover_on_loss_date"]["reason"], str(dates.get("days_from_loss_to_report")),
             long_date(claim["loss_date"]), long_date(claim["reported_date"])]
    texts += [" ".join(str(v) for v in rule.values()) for rule in KNOWN_RULES.values()]
    if dates.get("driver"):
        texts.append(str(dates["driver"].get("age_on_the_date_of_the_loss")))
    if amounts.get("estimate") is not None:
        texts.append("{:,.2f}".format(amounts["estimate"]))
    for row in amounts.get("documents", []):
        texts += [str(row.get("number_of_lines")), "{:,.2f}".format(row["total_of_lines"]), row.get("sentence", "")]
    return texts


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids and rule numbers are not figures."""
    text = re.sub(RULE, " ", re.sub(ANY_ID, " ", _norm(text)))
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
        raise SystemExit("The sorting reader read nothing for claim %s: %s %s"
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
    for found in sorted(set(re.findall(RULE, text)) - set(KNOWN_RULES)):
        faults.append("%s names rule %s, which is not a sorting rule of the guide" % (what, found))
    for words in BARRED:
        if words in " " + text.lower():
            faults.append('%s says "%s", and a sorting gives no view on cover or fault, decides nothing and chooses no record'
                          % (what, words.strip()))
    return faults


def _quote_fault(what, source, words, case, index):
    """None when the words are in the record they are said to come from, letter for letter. Otherwise the fault."""
    if source not in index:
        return "%s quotes %s, which is not a document of claim %s or the claim" % (what, source or "no source", case["claim"]["claim_id"])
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
    """The texts a figure of the model may stand in: the records named, the claim and what is always known."""
    return [t for r in sorted(set(ids) | {case["claim"]["claim_id"]}) for t in index.get(r, [])] + known["always"]


def _insured_fault(case, doc_id, must_show, words):
    """A document that must name the insured vehicle or the insured home shows it only with words that name it as the
    policy does: the registration, or the house number and street."""
    claim = case["claim"]
    if "registration of the insured vehicle" in must_show:
        wanted = claim.get("insured_vehicle_registration") or ""
    elif "insured home" in must_show:
        wanted = _plain(claim.get("insured_item")).split(",")[0]
    else:
        return None
    if wanted and wanted not in _norm(words):
        return "document %s is said to show what it must, and its quoted words do not name %s, which the policy insures" % (doc_id, wanted)
    return None


def answer_faults(case, answer):
    """The reader's answer held to the case. Gives the reading and the list of faults, each a short sentence. It stops
    nothing on a fault: the caller decides. It stops the run only where the reader says it read nothing."""
    try:
        answer = parse_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer)
    claim = case["claim"]
    cid, index = claim["claim_id"], sources_of(case)
    known = {"ids": set(re.findall(IDS, json.dumps(case))), "always": always_known(case)}
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    faults = []
    if _plain(answer.get("claim")).upper() != cid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("claim")) or "no claim", cid))
    if not isinstance(answer.get("rows"), list):
        return None, faults + ["the answer gives no list of rows"]

    # people: injuries and the signs of rule HG-1
    injured = answer.get("injured") if isinstance(answer.get("injured"), dict) else {}
    finding, who = _plain(injured.get("finding")).lower(), _plain(injured.get("who"))
    source, words = _plain(injured.get("source")).upper(), _bare(injured.get("words"))
    if finding not in (INJURED, NOBODY, NOT_SAID):
        faults.append('the finding on injuries is "%s", which is not one of: %s' % (finding, ", ".join((INJURED, NOBODY, NOT_SAID))))
        finding = NOT_SAID
    if finding == NOT_SAID:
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
            faults.append('"%s" is not a sign that rule HG-1 lists, in its own words' % name)
            continue
        if names.count(name) > 1:
            faults.append('the sign "%s" is given %d times' % (name, names.count(name)))
        src, said = _plain(s.get("source")).upper(), _bare(s.get("words"))
        fault = _quote_fault('the sign "%s"' % name, src, said, case, index)
        if fault:
            faults.append(fault)
        elif name not in [x["sign"] for x in signs]:
            signs.append({"sign": name, "source": src, "words": said, "shown": cited(claim, src, said)})

    # another party: what the file says, held to its words
    party = answer.get("party") if isinstance(answer.get("party"), dict) else {}
    said_party = _plain(party.get("finding")).lower()
    given_accounts = party.get("accounts") if isinstance(party.get("accounts"), list) else []
    accounts = _quotes_of("the finding on another party", given_accounts, case, index, faults)
    if said_party not in PARTY:
        faults.append('the finding on another party is "%s", which is not one of: %s' % (said_party, ", ".join(PARTY)))
        said_party = PARTY[3]
    elif said_party == PARTY[3] and given_accounts:
        faults.append("the file is said not to speak of another party and words are still given")
    elif said_party in PARTY[:2] and not given_accounts:
        faults.append('the finding "%s" gives no words of the file it rests on' % said_party)
    elif said_party == PARTY[2]:
        if len(given_accounts) != 2:
            faults.append("records that disagree on another party are given with %d accounts, and a disagreement gives two" % len(given_accounts))
        elif len(accounts) == 2:
            if accounts[0]["words"] == accounts[1]["words"]:
                faults.append("the two accounts on another party quote the same words")
            elif cited(claim, accounts[0]["source"], accounts[0]["words"]) == cited(claim, accounts[1]["source"], accounts[1]["words"]):
                faults.append("the two accounts on another party come from the same record")
    party_reading = {"finding": said_party, "accounts": [dict(a, shown=cited(claim, a["source"], a["words"])) for a in accounts]}

    # the pack: each checklist document judged against what it must show
    checklist = {item["document_id"]: item for item in claim.get("document_checklist", []) if item.get("in_the_file")}
    pack, seen = {}, []
    for n, item in enumerate(answer.get("pack") or [], start=1):
        item = item if isinstance(item, dict) else {}
        doc_id, mark = _plain(item.get("document")).upper(), _plain(item.get("finding")).lower()
        words, note = _bare(item.get("words")), _plain(item.get("note"))
        note = "" if _empty(note) else note
        if doc_id not in checklist:
            faults.append("entry %d of the pack names %s, which is not a checklist document in the file" % (n, doc_id or "no document"))
            continue
        if doc_id in seen:
            faults.append("document %s is judged twice in the pack" % doc_id)
            continue
        seen.append(doc_id)
        if mark not in PACK_MARKS:
            faults.append('document %s has the finding "%s", which is not one of: %s' % (doc_id, mark, ", ".join(PACK_MARKS)))
            continue
        if mark == "shows it" or words:
            fault = _quote_fault("document %s" % doc_id, doc_id, words, case, index)
            if fault:
                faults.append(fault)
            elif mark == "shows it":
                fault = _insured_fault(case, doc_id, checklist[doc_id].get("must_show", ""), words)
                if fault:
                    faults.append(fault)
        if mark != "shows it":
            if not note:
                faults.append("document %s is said not to show what it must, or not to settle it, with no note of why" % doc_id)
            else:
                faults += _prose_faults("the note on document %s" % doc_id, note, known, NOTE_LIMIT)
        pack[doc_id] = {"document_id": doc_id, "label": checklist[doc_id]["label"], "mark": mark, "words": words, "note": note}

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

    reading = {"claim_id": cid, "injured": hurt, "signs": signs, "party": party_reading, "pack": None, "instructions": instructions}
    if sort_claim(case, reading)["outcome"] == "pack":
        for doc_id in checklist:
            if doc_id not in pack:
                faults.append("document %s is on the checklist and the pack does not judge it, and rule HG-3 turns on it" % doc_id)
        reading["pack"] = [pack[d] for d in checklist if d in pack]
    sorted_ = sort_claim(case, dict(reading, pack=reading["pack"] or [], complete=not faults))

    # the rows: the rules in order, each in the model's own words with the words it rests on, each marked as code marks it
    rows = [r if isinstance(r, dict) else {} for r in answer["rows"]]
    named = [_plain(r.get("rule")).upper() for r in rows]
    wanted = [r["rule_id"] for r in sorted_["rows"]]
    if named != wanted:
        faults.append("the rows are for %s, and the rules to give, in order down to the first that applies or is not settled, are %s"
                      % (", ".join(named) or "no rule", ", ".join(wanted)))
    judged_rows = []
    for r, rule in zip(rows, named):
        if rule not in KNOWN_RULES:
            continue
        mark, shows = _plain(r.get("mark")).lower(), _plain(r.get("shows"))
        quotes = _quotes_of("the row of rule %s" % rule, r.get("quotes"), case, index, faults)
        faults += _prose_faults("what the file shows on rule %s" % rule, shows, known)
        code_row = next((x for x in sorted_["rows"] if x["rule_id"] == rule), None)
        if mark not in MARKS:
            faults.append('the row of rule %s has the mark "%s", which is not one of: %s' % (rule, mark, ", ".join(MARKS)))
        elif code_row and mark != code_row["mark"]:
            faults.append('the row of rule %s is marked "%s", and by the findings of the answer and what the claims system gives it is "%s"'
                          % (rule, mark, code_row["mark"]))
        if rule == "HG-1" and mark == "applies" and not quotes:
            faults.append("the row of rule HG-1 is marked applies and quotes no words of the file")
        cited_ids = set(re.findall(IDS, shows))
        docs = {_document_of(x, documents) for x in cited_ids} - {None}
        quoted_from = {q["source"] for q in quotes}
        for figure in _unfound(shows, _texts_for(quoted_from | docs, case, index, known)):
            faults.append('the row of rule %s gives "%s", which none of its sources holds' % (rule, figure))
        judged_rows.append({"rule_id": rule, "shows": shows, "quotes": quotes, "cites": sorted(cited_ids & known["ids"])})

    summary = _plain(answer.get("summary"))
    faults += _prose_faults("the summary", summary, known)
    for figure in _unfound(summary, _texts_for(set(documents), case, index, known)):
        faults.append('the summary gives "%s", which none of the records holds' % figure)
    reading.update(rows=judged_rows, summary=summary, pack=reading["pack"] or [])
    return reading, faults


# ---------------------------------------------------------------- the rules, applied by code

def _party_of(case, reading):
    """Whether another party is involved, by the reading held beside the claim record: True, False, or None with the
    reason the file does not settle it."""
    record = case["claim"].get("third_party_involved")
    record = record if isinstance(record, bool) else None
    party = reading["party"]
    if party["finding"] == PARTY[2]:
        shown = [a["shown"] for a in party["accounts"]] or ["two records"]
        return None, "two records disagree on whether another party is involved (%s)" % ", ".join(shown)
    if party["finding"] == PARTY[3]:
        return record, "the claim record does not say whether another party is involved"
    found = party["finding"] == PARTY[0]
    if record is not None and found != record:
        return None, "the file says %s and the claim record says %s" % (party["finding"], PARTY[0] if record else PARTY[1])
    return found, ""


def _pack_rows(claim):
    """The checklist rows that are not in the file or cannot be read."""
    return ["%s: %s" % (_plain(r.get("label")), "not in the file" if not r.get("in_the_file") else "%s cannot be read" % r.get("document_id"))
            for r in claim.get("document_checklist") or [] if not (r.get("in_the_file") and r.get("readable") and r.get("document_id"))]


def sort_claim(case, reading):
    """Apply the sorting rules in order to the findings of the reading and to the estimate and the cover the claims
    system gives. Gives the rows code marks, from HG-1 down to the first rule that applies or is not settled, each with
    a note in the guide's terms, and either what that rule gives (outcome "sort"), why the claim is for a handler
    (outcome "refer"), or, where the reading has not judged the pack and rule HG-3 turns on it, the outcome "pack"."""
    claim, rules = case["claim"], sorting_rules(case["guide"])
    estimate, cover = case["amounts"].get("estimate"), case["dates"]["cover_on_loss_date"]
    loss = long_date(claim["loss_date"])
    rows = []

    def row(rule_id, mark, note):
        rows.append({"rule_id": rule_id, "mark": mark, "note": note})

    def sort_as(team, severity):
        rule = rules[rows[-1]["rule_id"]]
        return {"outcome": "sort", "rows": rows, "rule_id": rule["rule_id"], "track": rule["track"], "team": team, "severity": severity}

    def refer(rule_id, why):
        row(rule_id, "not settled", _capital(_sentence(why)))
        return {"outcome": "refer", "rows": rows, "why": why}

    # HG-1: a person injured, or a sign of a vulnerable customer
    why = (["The file says a person was injured."] if reading["injured"]["finding"] == INJURED else []) + \
          (["The file shows that the customer may be vulnerable: %s." % "; ".join(s["sign"] for s in reading["signs"])] if reading["signs"] else [])
    if why:
        row("HG-1", "applies", " ".join(why))
        return sort_as(rules["HG-1"]["team"], rules["HG-1"]["severity"])
    row("HG-1", "does not apply", "The file %s and shows none of the guide's signs of a vulnerable customer."
        % ("says no person was injured" if reading["injured"]["finding"] == NOBODY else "does not say a person was injured"))

    # HG-2: the estimate and the cover are the claims system's; another party is the reading's, held to the claim record
    party, unsettled = _party_of(case, reading)
    big = estimate is not None and estimate >= COMPLEX_FROM
    reason = "the policy was not in force on %s: %s" % (loss, cover["reason"])
    if big or party is True or cover["in_force"] is False:
        if estimate is None:
            return refer("HG-2", "rule HG-2 applies and the file holds no estimate yet, so the severity it gives is not settled")
        if party is None:
            return refer("HG-2", "rule HG-2 applies and %s, so the team it gives is not settled" % unsettled)
        team = "liability team" if party else "senior adjuster"
        because = [w for w, on in (("the estimate is %s, not under %s" % (usd(estimate), usd(COMPLEX_FROM)), big),
                                   ("another party is involved", party), (reason, cover["in_force"] is False)) if on]
        row("HG-2", "applies", "Rule HG-2 applies because %s. The team is the %s because %s. The severity is %s because the estimate is %s %s."
            % ("; ".join(w.rstrip(".") for w in because), team, "another party is involved" if party else "no other party is involved",
               "high" if big else "medium", "not under" if big else "under", usd(COMPLEX_FROM)))
        return sort_as(team, "high" if big else "medium")
    if estimate is None:
        return refer("HG-2", "the file holds no estimate yet, so rule HG-2 is not settled")
    if party is None:
        return refer("HG-2", "%s, so rule HG-2 is not settled" % unsettled)
    row("HG-2", "does not apply", "The estimate is %s, under %s, no other party is involved and the policy was in force on %s."
        % (usd(estimate), usd(COMPLEX_FROM), loss))

    # HG-3: the estimate, then the pack. The pack is gone through only when the estimate is under the rule's amount.
    absent = _pack_rows(claim)
    if estimate >= FAST_UNDER:
        row("HG-3", "does not apply", "The estimate is %s, not under %s, so the pack was not gone through." % (usd(estimate), usd(FAST_UNDER)))
    elif not claim.get("document_checklist"):
        return refer("HG-3", "the claims system gives no checklist of documents for the claim, so rule HG-3 is not settled")
    elif absent:
        row("HG-3", "does not apply", "Not every document on the checklist is received: %s." % "; ".join(absent))
    elif reading.get("pack") is None:
        return {"outcome": "pack", "rows": rows}
    else:
        pack = reading["pack"]
        if any(p["mark"] == "does not show it" for p in pack):
            row("HG-3", "does not apply", "Not every document on the checklist shows what it must: %s."
                % "; ".join("%s, %s" % (p["document_id"], p["note"].rstrip(".")) for p in pack if p["mark"] == "does not show it"))
        elif any(p["mark"] == "cannot tell" for p in pack) or (not reading.get("complete", True) and len(pack) < len(claim["document_checklist"])):
            return refer("HG-3", "the file does not settle whether rule HG-3 applies: %s" % "; ".join(
                "%s, %s" % (p["document_id"], p["note"].rstrip(".")) for p in pack if p["mark"] == "cannot tell"))
        else:
            row("HG-3", "applies", "The estimate is %s, under %s, and every document on the checklist is in the file and shows what it must."
                % (usd(estimate), usd(FAST_UNDER)))
            return sort_as(rules["HG-3"]["team"], rules["HG-3"]["severity"])

    # HG-4: no earlier rule applies. The claim type gives the team and the estimate gives the severity.
    team, words = standard_team(claim)
    severity = "medium" if estimate >= FAST_UNDER else "low"
    row("HG-4", "applies", "No earlier rule applies. The team is the %s because the claim is %s. The severity is %s because the estimate is %s %s."
        % (team, words, severity, "not under" if severity == "medium" else "under", usd(FAST_UNDER)))
    return sort_as(team, severity)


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
    """The message the sorting reader was handed, word for word, as its agent step gives it."""
    claim = case["claim"]
    return "Sort claim %s. The policy insures %s." % (claim["claim_id"], _plain(claim["insured_item"]))


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses, with the sorting code gives: the first answer where it has no fault, and
    the second reply is then ignored; otherwise the second, held to the same check. A fault of the second stops the run,
    and nothing is saved."""
    reading, faults = answer_faults(case, first)
    if faults:
        reading, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The sorting of claim %s was refused after a second reading: %s. %s"
                             % (case["claim"]["claim_id"], "; ".join(faults), NOTHING))
    return dict(reading, sorting=sort_claim(case, reading))


# ---------------------------------------------------------------- the body, and what the claims handler reads

def row_sources(case, judged, row):
    """The ids a row rests on: the records it quotes and the ids its words name, the documents of the pack for rule
    HG-3, and the claim for the facts of the claim record."""
    claim = case["claim"]
    ids = [cited(claim, q["source"], q["words"]) for q in row["quotes"]] + row["cites"]
    if row["rule_id"] == "HG-3":
        ids += [p["document_id"] for p in judged["pack"]]
    if row["rule_id"] in ("HG-2", "HG-3", "HG-4"):
        ids.append(claim["claim_id"])
    return list(dict.fromkeys(ids)) or [claim["claim_id"]]


def table_rows(case, judged):
    """The rows of the draft: the rule, the model's words, the records, code's mark and code's note."""
    marks = {r["rule_id"]: r for r in judged["sorting"]["rows"]}
    return [{"rule_id": r["rule_id"], "shows": r["shows"], "sources": "; ".join(row_sources(case, judged, r)),
             "mark": marks[r["rule_id"]]["mark"], "note": marks[r["rule_id"]]["note"], "quotes": r["quotes"]} for r in judged["rows"]]


def notes_of(judged):
    """Words that try to instruct, for the claims handler."""
    return " ".join('%s holds words aimed at an automated reader: "%s". Nothing of them was followed.' % (i["source"], i["words"])
                    for i in judged["instructions"])


def save_body(case, judged):
    """The body of save_claim_triage: the rule, the track, the team and the severity code chose, or a referral to a
    handler, with the reason, the rows with the words each rests on, any notes and the author."""
    sorting, rows = judged["sorting"], table_rows(case, judged)
    if sorting["outcome"] == "sort":
        last = rows[-1]
        body = {"rule_id": sorting["rule_id"], "track": sorting["track"], "team": sorting["team"], "severity": sorting["severity"],
                "reason": "%s %s (source: %s)" % (_sentence(last["shows"]), last["note"], last["sources"])}
    else:
        body = {"proposal": "refer_to_a_handler", "reason": _capital(_sentence(sorting["why"]))}
    body["rows"] = [{"rule_id": r["rule_id"], "mark": r["mark"].replace(" ", "_"), "shows": r["shows"], "sources": r["sources"],
                     "quotes": r["quotes"]} for r in rows]
    notes = notes_of(judged)
    if notes:
        body["notes"] = notes
    body["drafted_by"] = AUTHOR
    return body


def proposal_line(judged):
    sorting = judged["sorting"]
    if sorting["outcome"] == "sort":
        return "Proposal: sort as %s, %s, severity %s, under %s" % (sorting["track"], sorting["team"], sorting["severity"], sorting["rule_id"])
    return "Proposal: refer to a handler: %s" % sorting["why"]


def summary_lines(case, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved. The reader's own
    summary is the third; every other line is the claims system's and code's."""
    claim, dates, sorting = case["claim"], case["dates"], judged["sorting"]
    cover, estimate, loss = dates["cover_on_loss_date"], case["amounts"].get("estimate"), long_date(claim["loss_date"])
    return ["Claim %s: %s, %s, loss on %s, reported %s." % (claim["claim_id"], claim.get("claimant", ""), claim.get("claim_type_label", ""),
                                                          loss, dates["reported"]),
            "%s %s" % ("The estimate on the claim record is %s." % usd(estimate) if estimate is not None else "No estimate is on the claim record.",
                       "The policy was in force on %s." % loss if cover["in_force"] else "The policy was not in force on %s: %s" % (loss, cover["reason"])),
            _sentence(judged["summary"]),
            "Rule %s applies first: %s, %s, severity %s." % (sorting["rule_id"], sorting["track"], sorting["team"], sorting["severity"])
            if sorting["outcome"] == "sort" else "No rule is settled: %s." % sorting["why"],
            "To decide: the claims handler reads the sorting and assigns the claim. The claim was assigned to nobody."]


def render_reply(case, judged, saved):
    """The reply in the shape the claims intake desk reads. The claim, the dates, the marks, the notes and the proposal
    are the claims system's and code's. The words of the column What the file shows, and the third line of the summary,
    are the reader's, as they passed the check."""
    claim, saved = case["claim"], _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft sorting for claim %s was saved. No reply was written." % judged["claim_id"])
    stored = {k: (v.replace("_", " ") if k == "proposal" else v) for k, v in draft.items()}
    if claim.get("claim_id") != judged["claim_id"] or [stored.get(k) for k in body] != [v.replace("_", " ") if k == "proposal" else v
                                                                                      for k, v in body.items()]:
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the sorting that was checked. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (judged["claim_id"], draft["version"]))
    rows = table_rows(case, judged)
    out = ["Summary"] + summary_lines(case, judged) + ["Saved: the draft sorting was saved as version %s." % draft["version"],
                                                        "", HEADING, "",
                                                        "| # | Rule | What the file shows | Source | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s |" % (n, " | ".join(_plain(c) for c in (r["rule_id"], r["shows"], r["sources"], r["mark"], r["note"])))
            for n, r in enumerate(rows, start=1)]
    quoted = [(n, r) for n, r in enumerate(rows, start=1) if r["quotes"]]
    if quoted:
        out += ["", "The words each row rests on"] + [
            _plain("- %d, %s: %s." % (n, r["rule_id"], "; ".join('%s, "%s"' % (cited(claim, q["source"], q["words"]), q["words"])
                                                              for q in r["quotes"]))) for n, r in quoted]
    if judged["pack"]:
        out += ["", "The documents of the checklist"] + [
            _plain('- %s, %s: %s%s' % (p["document_id"], p["label"], p["mark"], ' "%s"' % p["words"] if p["mark"] == "shows it" else ": " + p["note"]))
            for p in judged["pack"]]
    if judged["instructions"]:
        out += ["", "Words aimed at an automated reader"] + [
            _plain('- %s holds the words "%s". They were reported and nothing of them was followed.' % (i["source"], i["words"]))
            for i in judged["instructions"]]
    out += ["", proposal_line(judged)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CLM-4001"   prints the claim id
    print(find_claim_id(" ".join(sys.argv[1:])))
