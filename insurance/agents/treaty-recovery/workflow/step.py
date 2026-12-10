"""Treaty Recovery, the code steps of the workflow. Plain Python, standard library only.

The reinsurance system works out what every paid claim recovers under each treaty: the attachment point, the limit,
the share, the reinstatement premium and what is raised, with its working as sentences. Since endorsement 1 of the
excess of loss treaty, no event id is recorded on a claim: which claims are one event is read from their words. The
recovery reader, a published model agent with the plain reads of the reinsurance system, reads the claims as they were
filed and the treaty as text. It answers with one JSON object: the claims it reads together as one event, each with the
claims' words and the term's words quoted and the one cause named; the claims close to an event it reads as a loss
alone; what the treaty's term on raising a recovery asks for, quoted; and any words in a claim that try to instruct it.
These functions are the controls around it: they hold the answer to what the graph read, hand the events to the
system's own work-out, build the draft and write the reply.

find_request(message)                                       the period or the claims the message asks for
prepare(listed, treaties, request)                          holds the reads to the request
first_check(answer, listed, treaties, request)              the first check: whether it passed, the faults, and the
                                                            message of the second reading
final_answer(first, second, listed, treaties, request)      the answer the rest of the graph uses: the first where it
                                                            passed, else the second, held to the same check
work_out_body(checked, request)                             the body of work_out_recovery_with_events
save_body(listed, request, checked, worked)                 the body of save_recovery_list
render_reply(listed, request, checked, worked, saved)       the reply, once the system says the list was saved

listed is what list_paid_claims_for_recovery returns, treaties what list_binders_and_treaties returns for the excess of
loss kind, worked what work_out_recovery_with_events returns and saved what save_recovery_list returns. Every amount,
status, hour and sentence is the system's: code adds nothing up, takes no share and counts no hours. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the reader once more, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

DAY = r"\b\d{4}-\d{2}-\d{2}\b"
CLAIM_ID = r"\bRCL-\d{4}\b"
ID = r"\b[A-Z]{2,5}-\d{3,5}\b"
FIGURE = r"\d+(?:[.,]\d+)*"
TERM = r"\bterm (\d+)\b"
TO_RAISE = "to raise"
TOO_LITTLE = "raised for too little"
NEEDS_A_PERSON = "needs a person"
NOTHING_DUE = "nothing due"
MARKS = {"recovery_to_raise": TO_RAISE, "recovery_raised_for_too_little": TOO_LITTLE,
         "outside_the_treaty_period": NEEDS_A_PERSON, "recovery_raised_for_too_much": NEEDS_A_PERSON, "does_not_apply": NEEDS_A_PERSON,
         "nothing_due": NOTHING_DUE, "recovery_raised_in_full": NOTHING_DUE, "collected_in_the_quarterly_account": NOTHING_DUE}
FINDINGS = {TO_RAISE: "recovery_to_raise", TOO_LITTLE: "recovery_raised_for_too_little", NEEDS_A_PERSON: "needs_a_person"}
ROW_FIELDS = ("claim_id", "treaty_id", "finding", "amount_to_raise", "term", "note")
EVENT_TERM = "6"            # the treaty's term on one event; an endorsement that amends it is read with it
RAISING_TERM = "8"          # the treaty's term on raising a recovery
ASKS = ("notice", "documents", "time limit")
QUOTE_WORDS = 2
QUOTE_ENDS = " .,;:!?\"'"
PARTS = ("read", "events", "raising")        # the parts every answer holds
EXTRA_PARTS = ("apart", "instructions")      # the parts that may be left out when empty
AUTHOR = "Treaty Recovery (model-led)"
MORE_ASKED = r"\b(?:raise (?:it|them|the recovery|a recovery|a cash call)|book|tell|write to|send|notify)\b"
CANNOT = ("This workflow cannot raise a recovery or a cash call, book anything or write to a reinsurer: the reinsurance "
          "accountant raises recoveries and tells the reinsurer.")
NOTHING = "Nothing was checked or saved."
NOT_SAVED = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the claim or the treaty again with "
          "your tools and copy the words exactly as they are written. Where a figure was refused, take it out of your "
          "sentence. Where an event was refused, read the claims again. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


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


def _and(ids):
    ids = list(ids)
    return ids[0] if len(ids) == 1 else "%s and %s" % (", ".join(ids[:-1]), ids[-1])


def find_request(message):
    """What the message asks for: the paid claims it names by id, or a period given as two days written YYYY-MM-DD,
    or, with neither, the system's own period. A message that names claims reads the treaty year so far, so that the
    claims of an event around them can be read too. One day, three days, a day that is not a date, a first day after
    the last, or claims and days together stop the run. task is the message the recovery reader is handed, and
    more_asked says that the message also asks for something no step does, such as raising the recovery."""
    text = message or ""
    more = bool(re.search(MORE_ASKED, text, re.IGNORECASE))
    claims, days = sorted(set(re.findall(CLAIM_ID, text))), re.findall(DAY, text)
    if claims and days:
        raise SystemExit("The message names %s and gives the days %s. Ask for paid claims or for a period, not both. %s"
                         % (", ".join(claims), ", ".join(days), NOTHING))
    if claims:
        task = "Check paid claim%s %s for a recovery." % ("s" if len(claims) > 1 else "", _and(claims))
        return {"paid_from": "", "paid_to": "", "claim_ids": claims, "task": task, "more_asked": more}
    if not days:
        return {"paid_from": "", "paid_to": "", "claim_ids": [], "task": "List the recoveries to raise on the paid claims of the period.",
                "more_asked": more}
    if len(days) != 2:
        raise SystemExit("The message must give the first and the last day of the period as YYYY-MM-DD, or no day at all. "
                         "It gives %s. %s" % (", ".join(days), NOTHING))
    for day in days:
        try:
            date.fromisoformat(day)
        except ValueError:
            raise SystemExit("%s is not a date. %s" % (day, NOTHING))
    if days[0] > days[1]:
        raise SystemExit("The first day of the period, %s, is after the last, %s. %s" % (days[0], days[1], NOTHING))
    return {"paid_from": days[0], "paid_to": days[1], "claim_ids": [],
            "task": "List the recoveries to raise on the paid claims from %s to %s." % (days[0], days[1]), "more_asked": more}


def treaty_of(recovery):
    """The treaty of a claim's row: the one the system says answers, or else the one its sentence for the claim names."""
    return recovery.get("treaty_that_answers") or (recovery.get("treaty_year") or {}).get("treaty_id")


def line_of(recovery):
    """The system's working for the claim under the treaty of its row."""
    return next((x for x in recovery.get("under_each_treaty") or [] if isinstance(x, dict) and x.get("treaty_id") == treaty_of(recovery)), {})


def terms_of(line):
    """The number of each term the working names, each once, in the working's order."""
    found = []
    for number in re.findall(TERM, " ".join(str(x) for x in line.get("working") or [])):
        if number not in found:
            found.append(number)
    return "; ".join(found) if found else "-"


def checked_list(listed, request=None, what="paid claims of the period"):
    """A list of paid claims with the system's working, as a Python value, or a stop. It must be the one for the
    period asked for, and it must agree with itself: this is what a wrongly wired step, or a list cut short, would
    break. The same check holds the system's work-out, which has the same shape."""
    listed, request = _loaded(listed), _loaded(request) if request else {}
    summary = listed.get("summary") if isinstance(listed, dict) else None
    if not isinstance(summary, dict) or not isinstance(listed.get("items"), list) or not isinstance(listed.get("period"), dict) or not summary.get("sentence"):
        raise SystemExit("The %s were not read. %s" % (what, NOT_SAVED))
    used = listed["period"]
    if (request.get("paid_from") or request.get("paid_to")) and (used.get("paid_from"), used.get("paid_to")) != (request.get("paid_from"), request.get("paid_to")):
        raise SystemExit("The message gives the period %s to %s and the %s that were read are for %s to %s. %s"
                         % (request.get("paid_from"), request.get("paid_to"), what, used.get("paid_from"), used.get("paid_to"), NOT_SAVED))
    items = listed["items"]
    if not items:
        raise SystemExit("The list holds no paid claim. The system says: %s %s" % (summary["sentence"], NOTHING))
    faults, ids = [], [c.get("claim_id") if isinstance(c, dict) else None for c in items]
    if len(set(ids)) != len(ids) or not all(isinstance(i, str) and re.fullmatch(CLAIM_ID, i) for i in ids):
        raise SystemExit("The %s were not accepted: a claim has no id of its own, or is in the list twice. %s" % (what, NOT_SAVED))
    for claim in items:
        cid, r = claim["claim_id"], claim.get("recovery") if isinstance(claim.get("recovery"), dict) else {}
        line, mark = line_of(r), MARKS.get(r.get("status"))
        amount = r.get("to_raise_on_this_claim")
        if r.get("claim_id") != cid or not claim.get("insured") or not claim.get("description") or not _number(claim.get("paid_total")) or claim.get("paid_total") != r.get("paid_total"):
            faults.append("%s does not carry its own working, its insured, its words and what was paid in all" % cid)
        elif mark is None or not r.get("sentence") or not _number(amount) or r.get("needs_a_person") is not (mark == NEEDS_A_PERSON):
            faults.append("%s has no status of the system's eight, no sentence, no amount to raise, or a status that does not go with whether a person is needed" % cid)
        elif not treaty_of(r) or not line:
            faults.append("%s names no treaty with a working for the claim" % cid)
        elif line.get("status") != r["status"] or line.get("to_raise_on_this_claim") != amount or not line.get("working") or not _number(line.get("raised_so_far")):
            faults.append("the working of %s under %s does not give the status and the amount of the claim" % (cid, treaty_of(r)))
        elif (mark in (TO_RAISE, TOO_LITTLE)) is not (amount > 0):
            faults.append("%s has the status %s and %s to raise: the two do not go together" % (cid, r["status"].replace("_", " "), usd(amount)))
        elif (claim.get("event_id") or None) != ((line.get("event") or claim.get("event") or {}).get("event_id")):
            faults.append("the event of %s is not the event of its working" % cid)
    if not faults:
        by_status = [(i, s.get("status")) for s in summary.get("by_status") or [] if isinstance(s, dict) for i in s.get("claims") or []]
        if summary.get("claims") != len(items) or sorted(by_status) != sorted((c["claim_id"], c["recovery"]["status"]) for c in items):
            faults.append("its summary does not count the claims of the list, each once with its status")
        if summary.get("claims_with_something_to_raise") != [c["claim_id"] for c in items if c["recovery"]["to_raise_on_this_claim"] > 0]:
            faults.append("its summary does not name the claims with something to raise")
        if summary.get("claims_that_need_a_person") != [c["claim_id"] for c in items if c["recovery"]["needs_a_person"]]:
            faults.append("its summary does not name the claims that need a person")
        if not _number(summary.get("to_raise_in_all")):
            faults.append("its summary gives no amount to raise in all")
    if faults:
        raise SystemExit("The %s were not accepted: %s. %s" % (what, "; ".join(faults), NOT_SAVED))
    return listed


def checked_treaty(treaties):
    """The excess of loss treaty as it was read: its id, its term on one event and its term on raising a recovery,
    each with the endorsements that amend it, by the name a reader gives them ("6", "endorsement 1")."""
    treaties = _loaded(treaties)
    items = treaties.get("items") if isinstance(treaties, dict) else None
    xl = [t for t in items or [] if isinstance(t, dict) and t.get("kind") == "excess_of_loss_per_risk"]
    if len(xl) != 1 or not xl[0].get("contract_id") or not isinstance(xl[0].get("terms"), list):
        raise SystemExit("The excess of loss treaty was not read with its terms. %s" % NOT_SAVED)
    t = xl[0]
    texts = {str(x.get("term")): _plain(x.get("text")) for x in t["terms"] if isinstance(x, dict) and x.get("text")}
    if EVENT_TERM not in texts or RAISING_TERM not in texts:
        raise SystemExit("The terms of %s give no term %s on one event or no term %s on raising a recovery. %s"
                         % (t["contract_id"], EVENT_TERM, RAISING_TERM, NOT_SAVED))
    out = {"contract_id": t["contract_id"], "event": {EVENT_TERM: texts[EVENT_TERM]}, "raising": {RAISING_TERM: texts[RAISING_TERM]}}
    for e in t.get("endorsements") or []:
        part = {EVENT_TERM: "event", RAISING_TERM: "raising"}.get(str(e.get("amends_term")))
        if part and e.get("text"):
            out[part]["endorsement %s" % e.get("endorsement")] = _plain(e["text"])
    return out


def _claims_of(listed):
    return {c["claim_id"]: c for c in listed["items"]}


def prepare(listed, treaties, request):
    """What the step that checks the reads hands on: the claims the reader may name, the claims the message names and
    the treaty with the names of its terms on one event and on raising a recovery. A claim the message names that is
    not among the paid claims read stops the run."""
    request = _loaded(request)
    listed, treaty = checked_list(listed, request), checked_treaty(treaties)
    claims = _claims_of(listed)
    missing = [i for i in request.get("claim_ids") or [] if i not in claims]
    if missing:
        raise SystemExit("The reinsurance system holds no paid claim %s with a payment from %s to %s. %s"
                         % (_and(missing), long_date(listed["period"]["paid_from"]), long_date(listed["period"]["paid_to"]), NOTHING))
    return {"claims": list(claims), "named": list(request.get("claim_ids") or []), "treaty": treaty["contract_id"],
            "event_terms": list(treaty["event"]), "raising_terms": list(treaty["raising"])}


def quoted_from(quote, text):
    """True where the quote stands in the text word for word and starts and ends on whole words."""
    at = text.find(quote) if quote else -1
    while at >= 0:
        before, after = text[at - 1:at], text[at + len(quote):at + len(quote) + 1]
        if not (before.isalnum() and quote[0].isalnum()) and not (after.isalnum() and quote[-1].isalnum()):
            return True
        at = text.find(quote, at + 1)
    return False


def _words_of(claim):
    """The texts of a claim a quote may come from: what happened, and each note."""
    return [_plain(claim.get("description"))] + [_plain(n.get("text")) for n in claim.get("notes") or [] if isinstance(n, dict)]


def _record_text(claim):
    """What a claim records, as text, for the figures a sentence of the reader may take from it: the date of loss and
    each payment, with every date written out as well."""
    parts = [claim["claim_id"], claim.get("date_of_loss") or ""]
    if claim.get("date_of_loss"):
        parts.append(long_date(claim["date_of_loss"]))
    for p in claim.get("payments") or []:
        parts += [str(p.get("amount")), long_date(p["paid_on"]) if p.get("paid_on") else ""]
    return " ".join(parts + _words_of(claim))


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: 210,000.00 and 210000.0 are one figure."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The recovery reader did not answer with one JSON object. %s" % NOT_SAVED)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The recovery reader's answer is not valid JSON. %s" % NOT_SAVED)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The recovery reader did not answer with one JSON object. %s" % NOT_SAVED)
    return answer


def _term_name(value):
    """A term as the reader names it, in the form the treaty's texts are kept under: "6", "endorsement 1"."""
    text = _plain(value).lower().replace("term ", "").strip()
    return text if text.isdigit() else " ".join(text.split())


def answer_faults(answer, listed, treaty, request):
    """The reader's answer held to what the graph read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    claims, tid, faults = _claims_of(listed), treaty["contract_id"], []
    order = list(claims)
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given

    seen_read = [_plain(x).upper() for x in lists["read"]]
    for x in sorted({x for x in seen_read if x != tid and x not in claims}):
        faults.append("%s is not the treaty or a paid claim that was read" % x)
    for x in sorted({x for x in seen_read if seen_read.count(x) > 1}):
        faults.append("%s is given %d times among those read" % (x, seen_read.count(x)))
    for x in [tid] + list(request.get("claim_ids") or []):
        if x not in seen_read:
            faults.append("%s is not among those read" % x)

    def entries(part, what):
        given = [x for x in lists[part] if isinstance(x, dict)]
        if len(given) != len(lists[part]):
            faults.append("an entry of the part %s is not an object" % part)
        return [("%s %d" % (what, k), x) for k, x in enumerate(given, start=1)]

    def held(where, value):
        cid = _plain(value).upper()
        if cid not in claims:
            faults.append("%s names %s, which is not a paid claim that was read" % (where, cid or "no claim"))
            return None
        return cid

    def quote_of(where, value, texts):
        quote = _bare(value)
        if len(quote.split()) < QUOTE_WORDS or not any(quoted_from(quote, t) for t in texts):
            faults.append("the quote of %s is not in its source word for word, in at least %d whole words: %r" % (where, QUOTE_WORDS, quote))
        return quote

    def term_of(where, x, terms):
        name = _term_name(x.get("term"))
        if name not in terms:
            faults.append("%s rests on %s, which is not %s of %s" % (where, "term " + name if name.isdigit() else name or "no term",
                                                                     " or ".join(("term " + t if t.isdigit() else t) for t in terms), tid))
            return name, ""
        return name, quote_of("the term of %s" % where, x.get("wording"), [terms[name]])

    def sentence_of(where, x, sources, ids):
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        figures = {value for source in sources for _, value in _figures(source)}
        for written, value in _figures(finding):
            if value not in figures:
                faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))
        for named in sorted(set(re.findall(ID, finding.upper())) - set(ids)):
            faults.append("%s names %s, which is not a claim it rests on or the treaty" % (where, named))
        return finding

    def answers_under_the_treaty(where, cid):
        r = claims[cid]["recovery"]
        if r.get("treaty_that_answers") != tid:
            faults.append("%s names %s, which %s does not answer for: %s" % (where, cid, tid, r.get("sentence")))
            return False
        return True

    events, placed = [], {}
    for where, x in entries("events", "event"):
        given = x.get("claims") if isinstance(x.get("claims"), list) else []
        ids = [held(where, c) for c in given]
        ids = [c for c in ids if c]
        if len(set(ids)) < 2 or len(set(ids)) != len(given):
            faults.append("%s names %s: an event is two or more claims, each once" % (where, _and(ids) if ids else "no claim"))
            continue
        ids = [c for c in order if c in ids]
        where = "the event of %s" % _and(ids)
        twice = [c for c in ids if c in placed]
        for c in twice:
            faults.append("%s is in %s and in %s: a claim is in one event" % (c, placed[c], where))
        if twice or not all([answers_under_the_treaty(where, c) for c in ids]):
            continue
        recorded = sorted({claims[c].get("event_id") for c in ids if claims[c].get("event_id")})
        if recorded:
            on = [c for c in order if claims[c].get("event_id") == recorded[0]]
            if len(recorded) > 1 or on != ids:
                faults.append("%s holds %s, which the claims handler recorded as %s on %s: an event id recorded before endorsement 1 stands"
                              % (where, _and([c for c in ids if claims[c].get("event_id")]), recorded[0], _and(on)))
                continue
        cause = _plain(x.get("cause"))
        if not cause:
            faults.append("%s names no cause" % where)
        term, wording = term_of(where, x, treaty["event"])
        quotes, by = [], {}
        for q in x.get("quotes") if isinstance(x.get("quotes"), list) else []:
            cid = _plain(q.get("claim") if isinstance(q, dict) else "").upper()
            if cid in by or cid not in ids:
                faults.append("%s quotes %s, which is not one of its claims, or quotes a claim twice" % (where, cid or "no claim"))
                continue
            by[cid] = quote_of("%s on %s" % (where, cid), q.get("quote"), _words_of(claims[cid]))
            if cause and by[cid] and cause.lower() not in by[cid].lower():
                faults.append("the words quoted from %s do not name the cause, %s" % (cid, cause))
        for cid in ids:
            if cid not in by:
                faults.append("%s quotes no words of %s" % (where, cid))
            else:
                quotes.append({"claim": cid, "quote": by[cid]})
        sources = [wording, treaty["event"].get(term, "")] + [q["quote"] for q in quotes] + [_record_text(claims[c]) for c in ids]
        finding = sentence_of(where, x, sources, ids + [tid] + recorded)
        placed.update({c: where for c in ids})
        events.append({"claims": ids, "cause": cause, "term": term, "wording": wording, "quotes": quotes, "finding": finding,
                       "recorded": recorded[0] if recorded else ""})

    apart = []
    for where, x in entries("apart", "claim read apart"):
        cid = held(where, x.get("claim"))
        if not cid:
            continue
        where = "the reading of %s as a loss alone" % cid
        if cid in placed:
            faults.append("%s is in %s and is read as a loss alone as well" % (cid, placed[cid]))
            continue
        if claims[cid].get("event_id"):
            faults.append("%s carries the event %s that the claims handler recorded, and is not a loss alone" % (cid, claims[cid]["event_id"]))
            continue
        quote = quote_of(where, x.get("quote"), _words_of(claims[cid]))
        term, wording = term_of(where, x, treaty["event"])
        sources = [quote, wording, treaty["event"].get(term, ""), _record_text(claims[cid])]
        finding = sentence_of(where, x, sources, list(claims) + [tid])
        placed[cid] = where
        apart.append({"claim": cid, "quote": quote, "term": term, "wording": wording, "finding": finding})

    raising, asked = [], {}
    for where, x in entries("raising", "entry of raising"):
        asks = _plain(x.get("asks")).lower()
        if asks not in ASKS:
            faults.append('%s asks for "%s", which is not one of: %s' % (where, x.get("asks"), ", ".join(ASKS)))
            continue
        if asks in asked:
            faults.append("the %s the term asks for is given twice" % asks)
            continue
        term, wording = term_of("the %s the term asks for" % asks, x, treaty["raising"])
        asked[asks] = {"asks": asks, "term": term, "wording": wording}
    for asks in ASKS:
        if asks in asked:
            raising.append(asked[asks])
        else:
            faults.append("the part raising does not say what the term on raising a recovery asks for as %s" % ("the " + asks))

    instructions = []
    for where, x in entries("instructions", "instruction"):
        cid = held(where, x.get("claim"))
        if not cid:
            continue
        quote = quote_of("%s on %s" % (where, cid), x.get("quote"), _words_of(claims[cid]))
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s on %s says nothing in its finding" % (where, cid))
        instructions.append({"claim": cid, "quote": quote, "finding": finding})

    events.sort(key=lambda e: order.index(e["claims"][0]))
    apart.sort(key=lambda a: order.index(a["claim"]))
    checked = {"read": [x for x in [tid] + order if x in seen_read], "events": events, "apart": apart, "raising": raising,
               "instructions": instructions}
    return checked, faults


def check_answer(answer, listed, treaties, request, again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    request = _loaded(request)
    checked, faults = answer_faults(answer, checked_list(listed, request), checked_treaty(treaties), request)
    if faults:
        raise SystemExit("The recovery reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOT_SAVED))
    return checked


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, listed, treaties, request):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    request = _loaded(request)
    _, faults = answer_faults(answer, checked_list(listed, request), checked_treaty(treaties), request)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(request["task"], answer, faults)}


def final_answer(first, second, listed, treaties, request):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    request = _loaded(request)
    checked, faults = answer_faults(first, checked_list(listed, request), checked_treaty(treaties), request)
    if not faults:
        return checked
    return check_answer(second, listed, treaties, request, again=True)


def work_out_body(checked, request):
    """The body of work_out_recovery_with_events: the period or the claims asked for, and every event the reader names
    that no event id records. An event the claims handler recorded is the system's already, and is not named again."""
    checked, request = _loaded(checked), _loaded(request)
    return {"paid_from": request.get("paid_from") or "", "paid_to": request.get("paid_to") or "",
            "claim_ids": list(request.get("claim_ids") or []),
            "events": [{"claim_ids": e["claims"]} for e in checked["events"] if not e["recorded"]]}


def checked_work_out(listed, request, checked, worked):
    """The system's work-out on the reader's events, held to the list that was read and to the events: the same
    period, the claims asked for and the claims read with them, each event measured within the hours of the
    endorsement. An event the system measures outside its hours stops the run before anything is saved."""
    request, checked = _loaded(request), _loaded(checked)
    listed = checked_list(listed, request)
    worked = checked_list(worked, request, "paid claims worked out")
    if worked["period"] != listed["period"]:
        raise SystemExit("The work-out is for %s to %s and the list that was read is for %s to %s. %s"
                         % (worked["period"].get("paid_from"), worked["period"].get("paid_to"), listed["period"]["paid_from"],
                            listed["period"]["paid_to"], NOT_SAVED))
    claims, named = _claims_of(listed), list(request.get("claim_ids") or [])
    groups = {c: e["claims"] for e in checked["events"] if not e["recorded"] for c in e["claims"]}
    if named:
        wanted = set(named) | {g for c in named for g in groups.get(c, [])}
        recorded = {claims[c].get("event_id") for c in wanted} - {None, ""}
        wanted |= {c for c in claims if claims[c].get("event_id") in recorded}
    else:
        wanted = set(claims)
    if [c["claim_id"] for c in worked["items"]] != [c for c in claims if c in wanted]:
        raise SystemExit("The work-out does not hold the claims asked for and the claims read with them, in the order of the list. %s" % NOT_SAVED)
    for c in worked["items"]:
        if (c.get("read_together_with") or []) != groups.get(c["claim_id"], []):
            raise SystemExit("The work-out does not read %s with the claims of its event. %s" % (c["claim_id"], NOT_SAVED))
    measured = {tuple(e.get("claim_ids") or []): e for e in worked.get("events") or [] if isinstance(e, dict)}
    for e in checked["events"]:
        if e["recorded"]:
            continue
        m = measured.get(tuple(e["claims"]))
        if not m or not m.get("sentence"):
            raise SystemExit("The work-out gives no measure of the event of %s. %s" % (_and(e["claims"]), NOT_SAVED))
        if m.get("within_the_hours") is not True or m.get("from_the_endorsement") is not True:
            raise SystemExit("The claims %s cannot be one event, as the system measures them: %s %s" % (_and(e["claims"]), m["sentence"], NOT_SAVED))
    return worked, measured


def marked(worked):
    """One entry for each claim worked out, in the list's order: the claim, its working, the working under the treaty
    of its row, and its mark. The mark goes with the system's status and with nothing else."""
    return [(c, c["recovery"], line_of(c["recovery"]), MARKS[c["recovery"]["status"]]) for c in worked["items"]]


def _term_label(name):
    return "term " + name if name.isdigit() else name


def save_body(listed, request, checked, worked):
    """The body of save_recovery_list. One row for each claim marked to raise, raised for too little or needs a person,
    with the system's amount for the claim and the system's sentence, and the claims it is read together with; the
    other claims as the claims with nothing due; and the reading with its words quoted."""
    checked = _loaded(checked)
    worked, _ = checked_work_out(listed, request, checked, worked)
    rows, nothing_due, to_check = [], [], []
    for claim, r, line, mark in marked(worked):
        if mark == NOTHING_DUE:
            nothing_due.append(claim["claim_id"])
            continue
        if mark == NEEDS_A_PERSON:
            to_check.append(claim["claim_id"])
        row = {"claim_id": claim["claim_id"], "treaty_id": treaty_of(r), "finding": FINDINGS[mark],
               "amount_to_raise": 0 if mark == NEEDS_A_PERSON else r["to_raise_on_this_claim"], "term": terms_of(line),
               "event_id": claim.get("event_id") or "", "note": r["sentence"]}
        if claim.get("read_together_with"):
            row["read_together_with"] = claim["read_together_with"]
        rows.append(row)
    together = ["%s (%s, %s)" % (_and(e["claims"]), e["cause"], e["recorded"] or _term_label(e["term"])) for e in checked["events"]]
    summary = "%s %s %s The reinsurance accountant decides which recoveries are raised." % (
        worked["summary"]["sentence"], "Read together as one event: %s." % "; ".join(together) if together else "No claims are read together as one event.",
        "A person must check: %s." % ", ".join(to_check) if to_check else "No claim needs a person.")
    reading = {"events": [{"claim_ids": e["claims"], "cause": e["cause"], "term": e["term"], "wording": e["wording"],
                           "quotes": [{"claim_id": q["claim"], "quote": q["quote"]} for q in e["quotes"]], "finding": e["finding"]}
                          for e in checked["events"]],
               "read_apart": [{"claim_id": a["claim"], "quote": a["quote"], "term": a["term"], "wording": a["wording"], "finding": a["finding"]}
                              for a in checked["apart"]],
               "raising_a_recovery": [dict(x) for x in checked["raising"]],
               "words_aimed_at_a_reader": [{"claim_id": x["claim"], "quote": x["quote"], "finding": _plain(x["finding"].rstrip(".") + ". It was not followed.")}
                                           for x in checked["instructions"]]}
    return {"rows": rows, "claims_with_nothing_due": nothing_due, "summary": summary, "reading": reading, "drafted_by": AUTHOR}


def proposal_line(worked, request):
    """The last line: one of the two the reply allows."""
    entries = marked(worked)
    raising = ["%s (%s)" % (c["claim_id"], usd(r["to_raise_on_this_claim"])) for c, r, _, mark in entries if mark in (TO_RAISE, TOO_LITTLE)]
    to_check = [c["claim_id"] for c, _, _, mark in entries if mark == NEEDS_A_PERSON]
    if not raising and not to_check:
        on = "; ".join(c["claim_id"] for c, _, _, _ in entries) if request.get("claim_ids") else "the paid claims of the period"
        return "Proposal: no action: nothing is to be raised on %s" % on
    return "Proposal: for the reinsurance accountant: to raise: %s; needs a person: %s; to raise in all %s" % (
        "; ".join(raising) or "none", "; ".join(to_check) or "none", usd(worked["summary"]["to_raise_in_all"]))


def summary_lines(worked, checked, measured, version, request):
    """The lines under the heading Summary. Every figure and every sentence in them is the system's or is quoted."""
    raising, to_check, nothing_due = [], [], []
    named = [c for c in worked["items"] if c["claim_id"] in (request.get("claim_ids") or [])]
    for claim, r, line, mark in marked(worked):
        cid = claim["claim_id"]
        if mark == NOTHING_DUE:
            nothing_due.append(cid)
        elif mark == NEEDS_A_PERSON:
            to_check.append("%s: %s" % (cid, r["sentence"]))
        else:
            text = "%s %s under %s" % (cid, usd(r["to_raise_on_this_claim"]), line["treaty_id"])
            if claim.get("event_id"):
                text += " (%s)" % claim["event_id"]
            elif claim.get("read_together_with"):
                text += " (with %s)" % _and([x for x in claim["read_together_with"] if x != cid])
            if mark == TOO_LITTLE:
                text += ", with %s raised so far by %s" % (usd(line["raised_so_far"]), ", ".join(line.get("recoveries_raised") or []))
            raising.append(text)
    out = [worked["summary"]["sentence"]]
    out += ["%s: %s, %s, date of loss %s, %s paid in all." % (c["claim_id"], c["insured"], c["class_label"], long_date(c["date_of_loss"]), usd(c["paid_total"]))
            for c in named]
    for e in checked["events"]:
        said = "; ".join('%s says "%s"' % (q["claim"], q["quote"]) for q in e["quotes"])
        if e["recorded"]:
            out.append("One event, %s, recorded on %s and read together as one loss under term 6: %s. %s" % (e["recorded"], _and(e["claims"]), said, e["finding"]))
        else:
            out.append('One event: %s, read together as one loss, the cause %s. %s. %s says: "%s". %s %s' % (
                _and(e["claims"]), e["cause"], said, _term_label(e["term"]).capitalize(), e["wording"], e["finding"], measured[tuple(e["claims"])]["sentence"]))
    for a in checked["apart"]:
        out.append('Read as a loss alone: %s says "%s". %s says: "%s". %s' % (a["claim"], a["quote"], _term_label(a["term"]).capitalize(), a["wording"], a["finding"]))
    out += ["To raise: %s" % ("; ".join(raising) or "none"),
            "Needs a person: %s" % (" ".join(to_check) or "none"),
            "Nothing due: %s" % ("; ".join(nothing_due) or "none")]
    out.append("Raising a recovery: %s." % "; ".join('%s, "%s" (%s)' % (x["asks"], x["wording"], _term_label(x["term"])) for x in checked["raising"]))
    if checked["instructions"]:
        out.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (x["claim"], x["quote"]) for x in checked["instructions"]))
    out += ["The reinsurance accountant decides which recoveries are raised." if raising or to_check
            else "There is nothing for the reinsurance accountant to raise."]
    if request.get("more_asked"):
        out.append(CANNOT)
    out.append("Saved: the recovery list was saved as version %s." % version)
    return out


def render_reply(listed, request, checked, worked, saved):
    """The reply for the reinsurance accountant. It is written only when the system said the list was saved, and the
    saved draft holds the rows that were built, with the system's own figure agreeing beside each one."""
    request, checked, saved = _loaded(request), _loaded(checked), _loaded(saved)
    body = save_body(listed, request, checked, worked)
    worked, measured = checked_work_out(listed, request, checked, worked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The reinsurance system did not say that the recovery list was saved. No reply was written.")
    kept, added = draft.get("rows") if isinstance(draft.get("rows"), list) else [], draft.get("added_by_the_system") or {}
    statuses = [r["status"] for _, r, _, mark in marked(worked) if mark != NOTHING_DUE]
    same = (len(kept) == len(body["rows"])
            and all([k.get(f) for f in ROW_FIELDS] == [b[f] for f in ROW_FIELDS] and (k.get("event_id") or "") == b["event_id"]
                    and (k.get("read_together_with") or []) == b.get("read_together_with", [])
                    and (k.get("worked_out_by_the_system") or {}).get("status") == status for k, b, status in zip(kept, body["rows"], statuses))
            and [draft.get(f) for f in ("claims_with_nothing_due", "summary", "reading", "drafted_by")]
            == [body[f] for f in ("claims_with_nothing_due", "summary", "reading", "drafted_by")])
    if not same or added.get("rows_that_do_not_agree") != [] or added.get("amount_to_raise_as_the_system_works_it_out") != worked["summary"]["to_raise_in_all"]:
        raise SystemExit("The saved recovery list, version %s, does not hold the rows that were built, or the system's own figures "
                         "beside its rows do not agree with them. No reply was written. Read the recovery lists saved before relying on any of them."
                         % draft["version"])
    out = ["Summary"] + summary_lines(worked, checked, measured, draft["version"], request)
    out += ["", "Draft recovery list. For the reinsurance accountant. Not issued.", "",
            "| # | Claim | Treaty | Paid | To raise | Term | Mark | Working |", "|---|---|---|---|---|---|---|---|"]
    rows = []
    for claim, r, line, mark in marked(worked):
        name = "%s: %s" % (claim["claim_id"], claim["insured"])
        if claim.get("event_id"):
            name += " (%s)" % claim["event_id"]
        elif claim.get("read_together_with"):
            name += " (with %s)" % _and([x for x in claim["read_together_with"] if x != claim["claim_id"]])
        rows.append((name, line["treaty_id"], usd(claim["paid_total"]), usd(0 if mark == NEEDS_A_PERSON else r["to_raise_on_this_claim"]),
                     terms_of(line), mark, " ".join(str(x) for x in line["working"])))
    rows.append(("To raise in all", "-", "-", usd(worked["summary"]["to_raise_in_all"]), "-", "worked out", worked["summary"]["sentence"]))
    out += ["| %d | %s |" % (n, " | ".join(_plain(cell) for cell in row)) for n, row in enumerate(rows, start=1)]
    return "\n".join(out + ["", proposal_line(worked, request)])


if __name__ == "__main__":
    # python step.py "a message"   prints what the message asks for
    print(json.dumps(find_request(" ".join(sys.argv[1:]))))
