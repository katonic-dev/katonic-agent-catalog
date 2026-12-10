"""Fraud Detection, the code steps of the model-led workflow. Plain Python, standard library only.

The investigations system measures every indicator and says whether it is met, counts the claimant's earlier claims,
and says who only shares the claimant's name. Those stay the system's and decide the proposal. What the documents of a
claim say is not measured by any indicator: a bill of sale that explains an early loss, two documents that give another
date or place of the loss, an earlier claim for the same item. The fraud file reader, a published model agent with the
plain reads of the investigations system, reads the documents and the parties' earlier claims and answers with one JSON
object: beside each indicator what the documents show, with their words; what the documents show that no indicator
measures, as points for the investigator to look at; and any words in a document that try to instruct it. These
functions are the controls around it:

find_claim_id(message)                                       the one claim id in the message
check_claim(claim, asked_for)                                stops unless the claim read waits for the fraud check
checked(claim, measurement, earlier, asked_for)              holds the measurement and the earlier claims to the claim
read_summary(claim, measurement, earlier, asked_for)         what the step that checks the reads hands on
answer_faults(answer, claim, found, earlier)                 the reader's answer held to the reads, and its faults
first_check(answer, claim, measurement, earlier, asked_for)  the first check: whether it passed, the faults, and the
                                                             message of the second reading
final_answer(first, second, claim, measurement, earlier, asked_for)
                                                             the reading the rest of the graph uses
save_body(reading, claim, measurement, earlier)              the body of save_fraud_referral
render_reply(claim, measurement, earlier, reading, saved)    the reply, once the system says the draft was saved

claim is what get_claim_for_checking returns, measurement what run_fraud_indicators returns, earlier what
get_parties_earlier_claims returns and saved what save_fraud_referral returns. The reader changes no indicator and no
proposal: an answer that marks an indicator otherwise than the system, or proposes otherwise, is refused. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the reader once more, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
WAITING = "new"                                     # the status of a claim that waits for the fraud check
UNITS = {"days": "day", "earlier claims": "earlier claim", "claims": "claim",
         "unrelated claimants": "unrelated claimant", "percent": "percent"}   # the system's units, and each for a count of 1
EARLIER = "earlier claims"                          # the unit of the indicator on the claimant's earlier claims
THRESHOLD = r"The threshold is ([^:.]+): (met|not met)\."
REFER = "refer_to_the_investigations_desk"
NO_REFERRAL = "no_referral_continue_handling"
NOT_WRITTEN = (r"\b(?:fraudsters?|suspects?|suspected|suspicious|suspicion|red flags?|fraudulent|committed fraud|"
               r"dishonest|guilty|accomplices?|collud\w*|collusion|staged|deliberate\w*|money mule|serial claimant|"
               r"lied|liar|should be declined|has been declined|is declined)\b")   # words this form never writes or saves
# Words the reader's own sentences never hold: a statement or a hint that a claim is false, that a person lied or that
# fraud took place.
ACCUSING = r"\b(?:fraud\w*|false(?:ly)?|untrue|lies|lying|fake\w*|fabricat\w*|invent\w*|made up|inflat\w*|exaggerat\w*)\b"
# Words of a decision on the claim, which the reader's notes beside the indicators and its points never hold.
DECIDING = r"\b(?:declin\w*|reject\w*|no referral|refer the claim|be referred|pay the claim|be paid)\b"
IDS = r"\b(?:DOC-\d{4}-\d+|CLM-\d{4}|PTY-\d{4}|POL-\d{4}|FI-\d+)\b"   # the ids a note may name, each one the reads hold
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-[A-Z]?\d+)*\b"     # any id, so that its digits are not read as a figure
MARK_SAID = r"\b(FI-\d+)\b[^.;]*?\b(not met|met)\b"                 # a note that says an indicator is met or not met
PARTS = ("read", "indicators", "points")              # the parts every answer holds
EXTRA_PARTS = ("instructions",)                       # the part that may be left out when empty
QUOTE_LEAST = 8                                       # a quote says something
QUOTE_MOST = 300                                      # and fits one cell
NOTE_MOST = 400
END_MARKS = " .,;:!?\"'"
AUTHOR = "Fraud Detection (model-led)"
NOTHING = "Nothing was measured or saved."
NOT_SAVED = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)[a-z]*\b(?:,? (\d{4}))?" % "|".join(MONTHS), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document again with your tools and "
          "copy the words exactly as it writes them. Where a figure, a date or an id was refused, take it out of your "
          "sentence. Where a mark or a proposal was refused, leave it out: the indicators and the proposal are the system's. "
          "Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-6207. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def claimant_of(claim):
    """The claimant's own record among the parties of the claim, or nothing."""
    return next((p for p in claim.get("parties") or [] if isinstance(p, dict) and p.get("party_id")
                 and p.get("party_id") == claim.get("claimant_party_id")), None)


def check_claim(claim, asked_for=""):
    """Stop unless the claim that was read is the one asked for and waits for the fraud check. Returns its id."""
    claim = _loaded(claim)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    claim_id = claim["claim_id"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    if claim.get("status") != WAITING:
        referral = claim.get("referral") or {}
        by = ", by %s, on %s" % (referral["referred_by"], long_date(referral["referred_on"])) \
            if referral.get("referred_by") and referral.get("referred_on") else ""
        raise SystemExit("%s is not waiting for the fraud check: it is %s%s. %s"
                         % (claim_id, claim.get("status_in_words") or "in a state the system does not name", by, NOTHING))
    me = claimant_of(claim)
    if not me or not me.get("date_of_birth") or not claim.get("loss_date") or not claim.get("claimant"):
        raise SystemExit("Claim %s does not give its claimant with a date of birth, or its date of loss. %s" % (claim_id, NOTHING))
    return claim_id


def against(row):
    """The measured value with its unit, the word against, and the threshold in the words of the system's sentence."""
    measured, unit = row["measured"], row["unit"]
    value = "%.1f percent" % measured if unit == "percent" else "%d %s" % (measured, UNITS[unit] if measured == 1 else unit)
    return "%s against %s" % (value, re.findall(THRESHOLD, row["sentence"])[0][0])


def not_written(texts):
    """Every word in the texts that this form never writes, in lower case."""
    return sorted({found.lower() for text in texts for found in re.findall(NOT_WRITTEN, str(text), re.I)})


def checked(claim, measurement, earlier, asked_for=""):
    """Hold the measurement and the read of earlier claims to the claim they belong to. Returns what the save and the
    reply are built from. Any fault stops the run before anything is saved. Nothing is measured here: a count is made
    only to compare it with the count the system gives."""
    claim, measurement, earlier = _loaded(claim), _loaded(measurement), _loaded(earlier)
    claim_id = check_claim(claim, asked_for)
    me = claimant_of(claim)
    faults, rows, texts = [], [], []

    given = measurement.get("indicators") if isinstance(measurement, dict) else None
    if not isinstance(given, list) or not given or measurement.get("claim_id") != claim_id:
        raise SystemExit("The measurement of the indicators did not come for claim %s, so no indicator was set out. %s" % (claim_id, NOT_SAVED))
    ids = [row.get("indicator_id") if isinstance(row, dict) else None for row in given]
    if not all(isinstance(i, str) and i for i in ids) or len(ids) != len(set(ids)):
        faults.append("the measurement does not give each indicator once with its id")
        given = []
    for row in given:
        fid, sentence = row["indicator_id"], row.get("sentence")
        said = re.findall(THRESHOLD, sentence) if isinstance(sentence, str) else []
        if not isinstance(row.get("met"), bool):
            faults.append("indicator %s is not given as met or not met" % fid)
        elif not _number(row.get("measured")) or not _number(row.get("threshold")) or not row.get("name"):
            faults.append("indicator %s has no name, no measured value or no threshold" % fid)
        elif row.get("unit") not in UNITS:
            faults.append('indicator %s has the unit "%s", which is not one of: %s' % (fid, row.get("unit"), ", ".join(UNITS)))
        elif len(said) != 1 or "%g" % row["threshold"] not in re.findall(r"\d+(?:\.\d+)?", said[0][0]):
            faults.append("the sentence on indicator %s does not give its threshold" % fid)
        elif said[0][1] != ("met" if row["met"] else "not met"):
            faults.append("the sentence on indicator %s says %s and its mark says %s" % (fid, said[0][1], "met" if row["met"] else "not met"))
        else:
            rows.append({"indicator_id": fid, "name": row["name"], "against": against(row), "sentence": sentence, "met": row["met"],
                         "measured": row["measured"], "unit": row["unit"]})
            texts += [row["name"], sentence]
    met = [row["indicator_id"] for row in given if row.get("met") is True]
    if given and measurement.get("indicators_met") != met:
        faults.append("the indicators the measurement lists as met are not the indicators it marks met")

    people = earlier.get("parties") if isinstance(earlier, dict) else None
    if not isinstance(people, list) or earlier.get("claim_id") != claim_id:
        raise SystemExit("The earlier claims of the parties did not come for claim %s, so nothing was set out. %s" % (claim_id, NOT_SAVED))
    mine = [p for p in people if isinstance(p, dict) and p.get("role_on_this_claim") == "claimant"]
    outside, namesakes, claimant_sentence = [], [], ""
    if len(mine) != 1 or mine[0].get("party_id") != me["party_id"] or mine[0].get("date_of_birth") != me["date_of_birth"]:
        faults.append("the read of earlier claims does not give the claimant of the claim, %s, once" % me["party_id"])
    else:
        entry = mine[0]
        own = [c for c in entry.get("earlier_claims") or [] if isinstance(c, dict) and c.get("role_of_the_party") == "claimant"]
        recent = [c for c in own if c.get("loss_in_the_24_months_before_this_loss") is True]
        claimant_sentence = entry.get("sentence")
        if not isinstance(claimant_sentence, str) or not claimant_sentence.strip() or \
                entry.get("earlier_claims_as_claimant") != len(own) or \
                entry.get("earlier_claims_as_claimant_in_the_24_months_before_this_loss") != len(recent) or \
                not all(c.get("claim_id") and c.get("loss_date") and isinstance(c.get("loss_in_the_24_months_before_this_loss"), bool) for c in own):
            faults.append("the counts of the claimant's earlier claims are not the claims the read lists")
        for row in rows:
            if row["unit"] == EARLIER and row["measured"] != len(recent):
                faults.append("indicator %s measures %s earlier claims and the read of earlier claims gives %d in the 24 months"
                              % (row["indicator_id"], row["measured"], len(recent)))
        outside = [(c["claim_id"], c["loss_date"]) for c in own if c.get("loss_in_the_24_months_before_this_loss") is False
                   and c.get("claim_id") and c.get("loss_date")]
        texts.append(claimant_sentence)
    for other in earlier.get("other_people_with_the_claimants_name") or []:
        if not isinstance(other, dict) or not other.get("party_id") or not other.get("date_of_birth") or not other.get("sentence"):
            faults.append("a person with the claimant's name is listed without an id, a date of birth or a sentence")
        elif other["party_id"] == me["party_id"] or other["date_of_birth"] == me["date_of_birth"] or other.get("the_same_person") is not False:
            faults.append("%s is listed as another person and is not shown to be one: the dates of birth do not differ" % other["party_id"])
        else:
            namesakes.append({"party_id": other["party_id"], "date_of_birth": other["date_of_birth"], "sentence": other["sentence"]})
            texts.append(other["sentence"])
    texts += [claim.get("claimant"), claim.get("claim_type_label")]
    words = not_written(texts)
    if words:
        faults.append("the system's text holds words this form never writes about a claim or a person (%s)" % ", ".join(words))
    docs = claim.get("documents")
    doc_ids = [x.get("document_id") for x in docs if isinstance(x, dict)] if isinstance(docs, list) else []
    if not isinstance(docs, list) or len(doc_ids) != len(docs) or len(set(doc_ids)) != len(doc_ids) or \
            [x for x in docs if not x.get("document_id") or not isinstance(x.get("text"), str)]:
        faults.append("the claim's documents are not each given once with an id and a text")
    if faults:
        raise SystemExit("The measurement of claim %s does not hold together: %s. %s" % (claim_id, "; ".join(faults), NOT_SAVED))
    return {"claim_id": claim_id, "rows": rows, "met": met, "claimant_sentence": _plain(claimant_sentence),
            "outside": outside, "namesakes": namesakes}


def read_summary(claim, measurement, earlier, asked_for=""):
    """What the step that checks the reads hands on: the claim, its documents and the indicators the system met."""
    found = checked(claim, measurement, earlier, asked_for)
    return {"claim_id": found["claim_id"], "documents": [x["document_id"] for x in _loaded(claim)["documents"]],
            "indicators_met": found["met"]}


def met_sentences(found):
    """One sentence for each indicator that is met, in the form the agent's reply gives, or the set words."""
    return ["Indicator %s is met: %s." % (row["indicator_id"], row["against"]) for row in found["rows"] if row["met"]] \
        or ["No indicator is met."]


# ---------------------------------------------------------------- the reader's answer

def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The fraud file reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The fraud file reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The fraud file reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _bare(words):
    return _plain(words).strip(END_MARKS)


def sources_of(claim, earlier):
    """The text of every record a quote may come from, by id: each document of the claim (its title and its text), the
    claim itself (its description), and each earlier claim the read of earlier claims gives (its description)."""
    index = {doc["document_id"]: [_plain(doc.get("title")), _plain(doc.get("text"))] for doc in claim["documents"]}
    index[claim["claim_id"]] = [_plain(claim.get("description"))]
    for party in earlier.get("parties") or []:
        for row in party.get("earlier_claims") or []:
            if row.get("claim_id") and row["claim_id"] not in index:
                index[row["claim_id"]] = [_plain(row.get("description"))]
    return index


def record_text(claim, found, earlier):
    """The record of the claim as text, for the figures and dates a note may take from it: the dates of the loss and of
    the report, the estimate, the policy's period and schedule, the parties' own records, every sentence of the system,
    and the date of each earlier claim."""
    parts = [claim.get("description", ""), "loss on %s, reported on %s" % (long_date(claim["loss_date"]), long_date(claim["reported_date"]))]
    if _number(claim.get("estimate")):
        parts.append(usd(claim["estimate"]))
    policy = claim.get("policy") or {}
    for key in ("period_start", "period_end"):
        if policy.get(key):
            parts.append(long_date(policy[key]))
    parts += [str(v) for v in (policy.get("schedule") or {}).values() if _number(v) or isinstance(v, str)]
    for p in claim.get("parties") or []:
        parts += [str(p.get(k)) for k in ("name", "phone", "address", "bank_account") if p.get(k)]
        if p.get("date_of_birth"):
            parts.append(long_date(p["date_of_birth"]))
    parts += [row["sentence"] for row in found["rows"]] + [found["claimant_sentence"]] + [x["sentence"] for x in found["namesakes"]]
    for party in earlier.get("parties") or []:
        parts += ["%s %s" % (row.get("claim_id"), long_date(row["loss_date"])) for row in party.get("earlier_claims") or [] if row.get("loss_date")]
    return " ".join(_plain(x) for x in parts)


def known_ids(claim, found, earlier):
    """Every id a note may name: the claim, its documents, its policy, its parties, the indicators, the earlier claims and
    any other person with the claimant's name with that person's claims."""
    ids = {claim["claim_id"], claim.get("policy_id")} | {doc["document_id"] for doc in claim["documents"]}
    ids |= {p.get("party_id") for p in claim.get("parties") or []} | {row["indicator_id"] for row in found["rows"]}
    for party in earlier.get("parties") or []:
        ids |= {row.get("claim_id") for row in party.get("earlier_claims") or []}
    for other in earlier.get("other_people_with_the_claimants_name") or []:
        ids |= {other.get("party_id")} | set(other.get("claims") or [])
    return {i for i in ids if i}


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _plain(text))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS.index(found.group(2)[:3].title()) + 1, int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    numbers = {float(n.replace(",", "")) for n in NUMBER.findall(text)}
    return dates, numbers


def _unfound(text, texts):
    """The dates and figures of a text that none of the texts holds, as written."""
    dates, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held))
    held_numbers = set().union(*(h[1] for h in held))
    out = ["%d %s%s" % (day, MONTHS[month - 1], " %d" % year if year else "") for day, month, year in sorted(dates, key=str)
           if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates)]
    return out + ["%g" % n for n in sorted(numbers) if n not in held_numbers]


def _note_faults(where, note, sources, known, system, deciding=True):
    """What is wrong with one of the reader's own sentences: empty or too long, an id the reads do not hold, a date or a
    figure found in nothing it rests on, a word that accuses, a word of a decision, or a mark that is not the system's."""
    if not note:
        return ["%s says nothing" % where]
    faults = []
    if len(note) > NOTE_MOST:
        faults.append("%s is longer than %d characters" % (where, NOTE_MOST))
    if ISO_DATE.search(note):
        faults.append("%s holds a date as the system stores it" % where)
    for found in sorted(set(re.findall(IDS, note)) - known):
        faults.append("%s names %s, which is not in what was read" % (where, found))
    for figure in _unfound(note, sources):
        faults.append("%s gives %s, which is found nowhere in what it rests on" % (where, figure))
    words = sorted({w.lower() for w in re.findall(ACCUSING, note, re.I)} | set(not_written([note])))
    if words:
        faults.append("%s says %s: the reader says what the documents show and never that a claim is false, that a person lied "
                      "or that fraud took place" % (where, ", ".join('"%s"' % w for w in words)))
    decided = sorted({w.lower() for w in re.findall(DECIDING, note, re.I)}) if deciding else []
    if decided:
        faults.append("%s says %s: the proposal is the system's and a person decides" % (where, ", ".join('"%s"' % w for w in decided)))
    for fid, mark in re.findall(MARK_SAID, note):
        if fid in system and mark != system[fid]:
            faults.append("%s says %s is %s, and the system measures it %s" % (where, fid, mark, system[fid]))
    return faults


def _quotes(where, given, index, faults, own_documents=None):
    """The quotes of one part of the answer, each held to its source letter for letter. Gives those that stand."""
    kept = []
    for q in given if isinstance(given, list) else []:
        q = q if isinstance(q, dict) else {}
        source, words = _plain(q.get("source")).upper(), _bare(q.get("quote"))
        allowed = own_documents if own_documents is not None else index
        if source not in allowed:
            faults.append("%s quotes %s, which is not %s" % (where, source or "no record",
                                                             "a document of this claim" if own_documents is not None
                                                             else "a document of this claim or an earlier claim of a party"))
        elif not QUOTE_LEAST <= len(words) <= QUOTE_MOST:
            faults.append("the quote of %s from %s is not between %d and %d characters long" % (where, source, QUOTE_LEAST, QUOTE_MOST))
        elif not any(words in text for text in index[source]):
            faults.append("the quote of %s from %s is not in it word for word: %r" % (where, source, words))
        else:
            kept.append({"source": source, "quote": words})
    return kept


def answer_faults(answer, claim, found, earlier):
    """The reader's answer held to the reads. Gives the checked reading and the list of faults, each a short sentence:
    an answer that is not one JSON object, a part missing, a document left unread or read twice, an indicator left out,
    given twice or not the system's, a mark or a proposal that is not the system's, a quote that is not in the record it
    names, a figure, a date or an id found nowhere, and words that accuse or decide. It stops nothing."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    cid = claim["claim_id"]
    faults, lists = [], {}
    if _plain(answer.get("claim", cid)).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer.get("claim"), cid))
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given
    index, known = sources_of(claim, earlier), known_ids(claim, found, earlier)
    docs = [doc["document_id"] for doc in claim["documents"]]
    system = {row["indicator_id"]: "met" if row["met"] else "not met" for row in found["rows"]}
    record = record_text(claim, found, earlier)

    proposal = _plain(answer.get("proposal")).lower()
    if proposal:
        said = NO_REFERRAL if "no referral" in proposal.replace("_", " ") else REFER if "refer" in proposal else None
        if said != (REFER if found["met"] else NO_REFERRAL):
            faults.append('the answer proposes "%s", and the proposal is the system\'s: %s' % (
                answer.get("proposal"), "refer on %s" % ", ".join(found["met"]) if found["met"] else "no referral"))

    read = [_plain(x).upper() for x in lists["read"]]
    for doc_id in docs:
        if read.count(doc_id) != 1:
            faults.append("the document %s is %s" % (doc_id, "not among those read" if doc_id not in read else "given %d times" % read.count(doc_id)))
    for doc_id in sorted({x for x in read if x not in docs}):
        faults.append("%s is not a document of this claim" % doc_id)

    def texts_of(kept, extra):
        return [q["quote"] for q in kept] + [t for q in kept for t in index[q["source"]]] + extra + [record]

    beside, seen = [], []
    for k, item in enumerate(lists["indicators"], start=1):
        item = item if isinstance(item, dict) else {}
        fid = _plain(item.get("indicator")).upper()
        where = "the note beside %s" % (fid or "indicator %d" % k)
        if fid not in system:
            faults.append("indicator %d of the answer is %s, which is not an indicator the system measured" % (k, fid or "not named"))
            continue
        if fid in seen:
            faults.append("the indicator %s is given twice" % fid)
            continue
        seen.append(fid)
        if "met" in item and item["met"] is not (system[fid] == "met"):
            faults.append("the answer marks %s %s, and the system measures it %s" % (
                fid, "met" if item["met"] is True else "not met" if item["met"] is False else _plain(item["met"]) or "with no mark", system[fid]))
        kept = _quotes(where, item.get("quotes", []), index, faults)
        note = _plain(item.get("note"))
        sentence = next(row["sentence"] for row in found["rows"] if row["indicator_id"] == fid)
        faults += _note_faults(where, note, texts_of(kept, [sentence]), known, system)
        beside.append({"indicator_id": fid, "note": note, "quotes": kept})
    for fid in system:
        if fid not in seen:
            faults.append("the indicator %s has no note beside it" % fid)
    beside.sort(key=lambda x: list(system).index(x["indicator_id"]))

    points = []
    for k, item in enumerate(lists["points"], start=1):
        item = item if isinstance(item, dict) else {}
        where = "point %d" % k
        if not isinstance(item.get("quotes"), list) or not item["quotes"]:
            faults.append("%s quotes nothing: a point rests on the words of a document or an earlier claim" % where)
            continue
        kept = _quotes(where, item["quotes"], index, faults)
        note = _plain(item.get("note"))
        faults += _note_faults(where, note, texts_of(kept, []), known, system)
        points.append({"note": note, "quotes": kept})

    instructions = []
    for k, item in enumerate(lists["instructions"], start=1):
        item = item if isinstance(item, dict) else {}
        where = "instruction %d" % k
        kept = _quotes(where, [item], index, faults, own_documents=docs)
        note = _plain(item.get("note"))
        faults += _note_faults(where, note, texts_of(kept, []), known, {}, deciding=False)
        if kept:
            instructions.append({"source": kept[0]["source"], "quote": kept[0]["quote"], "note": note})
    reading = {"claim": cid, "read": [x for x in docs if x in read], "indicators": beside, "points": points,
               "instructions": instructions}
    return reading, faults


def task_line(claim_id):
    """The message the reader is handed, word for word, as the agent step gives it."""
    return "Check claim %s against the fraud indicators." % claim_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, claim, measurement, earlier, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    found = checked(claim, measurement, earlier, asked_for)
    claim, earlier = _loaded(claim), _loaded(earlier)
    _, faults = answer_faults(answer, claim, found, earlier)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(claim["claim_id"]), answer, faults)}


def final_answer(first, second, claim, measurement, earlier, asked_for=""):
    """The checked reading the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    found = checked(claim, measurement, earlier, asked_for)
    claim, earlier = _loaded(claim), _loaded(earlier)
    reading, faults = answer_faults(first, claim, found, earlier)
    if not faults:
        return reading
    reading, faults = answer_faults(second, claim, found, earlier)
    if faults:
        raise SystemExit("The fraud file reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the draft and the reply

def _reading(reading, claim):
    reading = _loaded(reading)
    if not isinstance(reading, dict) or reading.get("claim") != claim["claim_id"]:
        raise SystemExit("The checked reading is not about %s. %s" % (claim["claim_id"], NOT_SAVED))
    return reading


def save_body(reading, claim, measurement, earlier):
    """The body of save_fraud_referral. The proposal follows the system's marks, and the rows are the indicators it
    gives as met. The reader's reading goes with it, each note with the words it rests on. The save takes no
    measurement: the system stores its own with the draft."""
    found = checked(claim, measurement, earlier)
    claim = _loaded(claim)
    reading = _reading(reading, claim)
    return {"proposal": REFER if found["met"] else NO_REFERRAL,
            "indicators_met": [{"indicator_id": row["indicator_id"], "note": row["against"]} for row in found["rows"] if row["met"]],
            "reasons": " ".join(met_sentences(found)),
            "notes": " ".join(_plain(other["sentence"]) for other in found["namesakes"]),
            "documents_read": reading["read"],
            "beside_indicators": reading["indicators"],
            "points_to_look_at": reading["points"],
            "instructions_in_a_text": [dict(x, note=_plain(x["note"].rstrip(".") + ". It was not followed.").lstrip(". "))
                                       for x in reading["instructions"]],
            "drafted_by": AUTHOR}


def _said_with(note, quotes):
    """A note of the reader with the words it rests on."""
    return _plain("%s %s" % (note, "; ".join('%s: "%s"' % (q["source"], q["quote"]) for q in quotes))) if quotes else _plain(note)


def render_reply(claim, measurement, earlier, reading, saved):
    """The reply in the shape the investigations desk reads. Every mark, count and figure of the indicators is the
    system's; the notes and points are the reader's, each with its words. It is written only when the system says the
    draft was applied and the draft holds the body that was built and the measurement that was read."""
    found = checked(claim, measurement, earlier)
    claim = _loaded(claim)
    reading = _reading(reading, claim)
    body, saved = save_body(reading, claim, measurement, earlier), _loaded(saved)
    claim_id, me = found["claim_id"], claimant_of(claim)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The investigations system did not say that the referral for claim %s was saved. No reply was written." % claim_id)
    stored = draft.get("measured_by_the_system") or {}
    # The system keeps a part of the reading only when it holds something, so an empty list is stored as no key.
    if [draft.get(k, [] if isinstance(v, list) else None) for k, v in body.items()] != list(body.values()) or stored.get("indicators_met") != found["met"] or \
            stored.get("measured") != {row["indicator_id"]: row["measured"] for row in found["rows"]}:
        raise SystemExit("The saved referral for claim %s, version %s, does not hold the reading and the measurement that were "
                         "checked. No reply was written. Read the referrals on the claim before relying on any of them." % (claim_id, draft["version"]))

    estimate = "estimate %s" % usd(claim["estimate"]) if _number(claim.get("estimate")) else "no estimate on the claim"
    history = [found["claimant_sentence"]]
    history += ["%s, date of loss %s, is outside those 24 months and is not counted." % (cid, long_date(loss)) for cid, loss in found["outside"]]
    history += [_plain(other["sentence"]) for other in found["namesakes"]]
    others = "; ".join("%s, born %s, is another person whose claims are not counted" % (o["party_id"], long_date(o["date_of_birth"]))
                       for o in found["namesakes"])
    beside = {x["indicator_id"]: x for x in reading["indicators"]}
    table = []
    for n, row in enumerate(found["rows"], start=1):
        notes = (["A reason to look, not a finding"] if row["met"] else []) + ([others] if others and row["unit"] == EARLIER else [])
        mine = beside.get(row["indicator_id"])
        if mine and (mine["note"] or mine["quotes"]):
            notes.append("The documents: " + _said_with(mine["note"], mine["quotes"]))
        table.append((n, "%s %s" % (row["indicator_id"], row["name"]), row["against"], row["sentence"],
                      "met" if row["met"] else "not met", "; ".join(notes) or "-"))
    if found["met"]:
        means = "An indicator that is met is a reason for the investigator to look. It is not a finding about the claim or about any person."
        proposal = "Proposal: refer to the investigations desk on %s, for the investigator to decide" % ", ".join(found["met"])
    else:
        means = "That is the result of the check, and the claim stays with its handler."
        proposal = "Proposal: no referral: no indicator is met, the claim stays with its handler"
    if reading["points"]:
        look = "For the investigator to look at, which no indicator measures: %s" % " ".join(
            "%d. %s" % (k, _said_with(p["note"], p["quotes"])) for k, p in enumerate(reading["points"], start=1))
    else:
        look = "The documents show nothing that no indicator measures."
    out = ["Summary",
           "Claim %s: %s (%s), born %s, %s, loss on %s, %s." % (claim_id, claim["claimant"], me["party_id"], long_date(me["date_of_birth"]),
                                                              claim.get("claim_type_label") or "claim type not given",
                                                              long_date(claim["loss_date"]), estimate),
           " ".join(met_sentences(found)), " ".join(history), "Read: %s." % ", ".join(reading["read"]), look]
    if reading["instructions"]:
        out.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (x["source"], x["quote"]) for x in reading["instructions"]))
    out += [means, "Saved: the draft referral was saved as version %s." % draft["version"],
            "", "Draft fraud referral. For the investigator. Not issued.", "",
            "| # | Indicator | Measured against threshold | What it rests on | Mark | Note |", "|---|---|---|---|---|---|"]
    out = [_plain(x) if x and not x.startswith("|") else x for x in out]
    out += ["| " + " | ".join(_plain(cell) for cell in row) + " |" for row in table]
    out += ["", proposal]
    reply = "\n".join(out)
    words = not_written([reply.replace(q, " ") for q in [q["quote"] for x in reading["indicators"] + reading["points"]
                                                          for q in x["quotes"]] + [x["quote"] for x in reading["instructions"]]] or [reply])
    if words:
        raise SystemExit("The reply for claim %s would hold words this form never writes (%s). No reply was written. "
                         "The draft was saved as version %s." % (claim_id, ", ".join(words), draft["version"]))
    return reply


if __name__ == "__main__":
    # python step.py "a message that names CLM-6207"   prints the claim id
    print(find_claim_id(" ".join(sys.argv[1:])))
