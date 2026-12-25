"""Renewal Review, the code steps of the workflow. Plain Python, standard library only.

A renewal's record holds the expiring terms, the claims of the period and the system's sums. The broker's letters and
the claim notes on the renewal's file are text that no system reads. The renewal reader, a published model agent with
the plain reads of the underwriting system, opens the letters and notes it chooses and answers with one JSON object:
the letters and notes it read; each change in the risk a letter or a note reports, with the renewal rule it bears on
and, where the words say the risk is other than the schedule gives, the field of the schedule; each claim note that
gives a claim another date or amount than the claims record; and any words that try to instruct it. Every statement
carries the document's id and its words. These functions are the controls around it: they hold the answer to the
renewal as read, keep every sum and loss ratio the system's, apply the renewal rules to what was found, choose the next
step in the order the rules give, and write the reply.

find_renewal_id(message)                                   the one renewal id in the message
read_summary(renewal, documents, asked_for)                holds the two reads to the renewal asked for
answer_faults(answer, renewal, documents)                  the answer held to the reads, and its faults
first_check(answer, renewal, documents, asked_for)         the first check: whether it passed, the faults, and the
                                                           message of the second reading
final_answer(first, second, renewal, documents, asked_for) the answer the rest of the graph uses: the first where it
                                                           passed, else the second, held to the same check, or stop
checked_summary(checked)                                   what the check hands on, in short
draft_body(checked, renewal, documents)                    the body of save_renewal_review
render_reply(renewal, documents, checked, saved)           the reply, once the system says the draft was saved

renewal is what get_renewal returns, documents what get_renewal_documents returns, and saved what
save_renewal_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the renewal reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

RENEWAL_ID = r"\bRNW-\d{4}\b"
ID = r"\b(?:RNW-\d{4}(?:-[LN]\d+)?|RN-\d|[A-Z]{2,4}-\d{3,4})\b"
FIGURE = r"\d+(?:[.,]\d+)*"
RULES = ("RN-1", "RN-2", "RN-3", "RN-4", "RN-5")
DEPENDS = "depends_on_the_disagreement"
READ_RULES = ("RN-2", "RN-3")              # the rules code applies to the changes the reader found
CHANGE_MARKS = ("RN-2", "RN-3", "none")    # the closed list the reader chooses from, for a change
CLAIM_MARKS = ("RN-5", "none")             # and for a claim note
# The fields of the schedule a letter may contradict, and the rule each bears on, from the texts of the renewal rules.
SCHEDULE_RULES = {"occupancy": "RN-2", "sprinklers": "RN-3", "construction_class": "none", "total_sum_insured": "none",
                  "deductible": "none"}
SCHEDULE_KEYS = {"occupancy": "insured_item"}   # where the expiring terms hold a field under another name
CHANGE_WORDS = {"RN-2": ("change of occupancy", "occupancy"), "RN-3": ("change in protections", "protections")}
ASKS = {"RN-1": "a referral to a senior underwriter before terms are offered",
        "RN-2": "a survey before terms are offered",
        "RN-3": "a referral to a senior underwriter before terms are offered",
        "RN-4": "both loss ratios are shown",
        "RN-5": "the claims team is asked to settle the point before terms are offered"}
WHO = {"ready_for_the_underwriter": "The underwriter decides the terms.",
       "refer_to_the_senior_underwriter": "A senior underwriter sees the renewal before terms are offered, and the underwriter decides the terms.",
       "survey_before_terms": "A person orders the survey, and the underwriter decides the terms.",
       "ask_the_claims_team": "The claims team settles which record is right, and the underwriter decides the terms."}
FIGURES = ("claims", "open_claims", "paid", "outstanding_reserves", "incurred", "loss_ratio_on_payments_percent", "loss_ratio_percent")
PARTS = ("read", "changes", "claims")   # the parts every answer holds
EXTRA_PARTS = ("instructions",)          # the part that may be left out when empty
QUOTE_LEAST = 10        # a quote is at least this long, so that it says something
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
QUOTE_ENDS = " .,;:!?\"'"
AUTHOR = "Renewal Review (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the letter or note again with your "
          "tools and copy the words exactly as it writes them. Where a figure was refused, take it out of your sentence. "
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


def _words(value):
    """A code of the system in plain words: yes and no for true and false, and no underscore."""
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value).replace("_", " ")


def usd(amount):
    return "USD {:,.2f}".format(amount)


def percent(value):
    return "{:,.2f} percent".format(value)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_renewal_id(message):
    """The one renewal id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(RENEWAL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one renewal by its id, for example RNW-6702. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _rule(renewal, rule_id):
    return next(r for r in renewal["rules"] if r["rule_id"] == rule_id)


def _system_says(renewal):
    """The ids of the rules the system says apply, and of those it says depend on the disagreement."""
    return ([r["rule_id"] for r in renewal["rules"] if r["applies"] is True],
            [r["rule_id"] for r in renewal["rules"] if r["applies"] == DEPENDS])


def check_read(renewal, asked_for=""):
    """Stop unless the read is one renewal, the one asked for, and its parts agree with each other: the five rules once
    each, an answer on each that is yes, no or depends, and the facts each answer rests on."""
    renewal = _loaded(renewal)
    if not isinstance(renewal, dict) or not renewal.get("renewal_id"):
        if asked_for:
            raise SystemExit("The underwriting system holds no renewal with the id %s. %s" % (asked_for, NOTHING))
        raise SystemExit("The renewal was not read. %s" % NOTHING)
    renewal_id = renewal["renewal_id"]
    if asked_for and renewal_id != asked_for:
        raise SystemExit("The message names %s and the renewal that was read is %s. %s" % (asked_for, renewal_id, NOTHING))
    terms, totals, rules = renewal.get("expiring_terms"), renewal.get("totals"), renewal.get("rules")
    faults = []
    if not isinstance(terms, dict) or not terms.get("policy_id") or not terms.get("sentence"):
        faults.append("it holds no expiring terms")
    if not isinstance(totals, dict) or [k for k in FIGURES + ("working",) if k not in totals]:
        faults.append("it holds no totals")
    if not isinstance(rules, list) or [r.get("rule_id") for r in rules if isinstance(r, dict)] != list(RULES) or len(rules) != len(RULES):
        faults.append("its rules are not %s, each once" % ", ".join(RULES))
    if faults:
        raise SystemExit("The read of renewal %s does not hold together: %s. No review was written. %s" % (renewal_id, "; ".join(faults), NOTHING))
    for r in rules:
        if not (r.get("applies") is True or r.get("applies") is False or r.get("applies") == DEPENDS) or not r.get("sentence"):
            faults.append("rule %s has no answer that is yes, no or depends on the disagreement, with a sentence" % r["rule_id"])
    if faults:
        raise SystemExit("The read of renewal %s does not hold together: %s. No review was written. %s" % (renewal_id, "; ".join(faults), NOTHING))
    on, depends = _system_says(renewal)
    disputes = renewal.get("record_disagreements") or []
    claim_ids = [c.get("claim_id") for c in renewal.get("claims_of_the_period") or []]
    if renewal.get("rules_that_apply") != on or (renewal.get("rules_that_depend_on_the_disagreement") or []) != depends:
        faults.append("its list of the rules that apply is not the one its rule rows give")
    if ("RN-5" in on) != bool(disputes):
        faults.append("rule RN-5 and the list of records that disagree do not agree")
    if [x for x in disputes if x.get("claim_id") not in claim_ids or not x.get("claims_record") or not x.get("policy_record")]:
        faults.append("a disagreement names no claim of the period, or lacks one of its two accounts")
    if disputes and [k for k in FIGURES + ("working",) if k not in (renewal.get("totals_leaving_out_the_disputed_claims") or {})]:
        faults.append("it holds no totals that leave the disputed claims out")
    if depends and (depends != ["RN-1"] or not disputes):
        faults.append("a rule depends on a disagreement and the read does not show how")
    if "RN-1" in on + depends and [k for k in ("measured", "limit") if not isinstance(_rule(renewal, "RN-1").get(k), (int, float))]:
        faults.append("rule RN-1 gives no loss ratio or no limit")
    for rule_id in READ_RULES:
        kind = CHANGE_WORDS[rule_id][1]
        if (rule_id in on) != bool([c for c in renewal.get("changes_reported") or [] if c.get("kind") == kind]):
            faults.append("rule %s and the changes reported of the kind %s do not agree" % (rule_id, kind))
    if ("RN-4" in on) != bool(totals["open_claims"]):
        faults.append("rule RN-4 and the count of open claims do not agree")
    if faults:
        raise SystemExit("The read of renewal %s does not hold together: %s. No review was written. %s" % (renewal_id, "; ".join(faults), NOTHING))
    return renewal


def checked_reads(renewal, documents, asked_for=""):
    """The two reads, held to each other: the letters and notes read are those of the renewal read, each once, and each
    note is about a claim of the period. A read that does not fit stops the run: a second reading cannot mend it."""
    renewal, documents = check_read(renewal, asked_for), _loaded(documents)
    renewal_id = renewal["renewal_id"]
    items = documents.get("items") if isinstance(documents, dict) else None
    claims = [c["claim_id"] for c in renewal.get("claims_of_the_period") or []]
    ids = [x.get("document_id") for x in items if isinstance(x, dict)] if isinstance(items, list) else []
    if not isinstance(items, list) or documents.get("renewal_id") != renewal_id or len(ids) != len(items) \
            or len(ids) != len(set(ids)) or [i for i in ids if not str(i).startswith(renewal_id + "-")] \
            or [x for x in items if x.get("claim_id") and x["claim_id"] not in claims] or [x for x in items if not x.get("text")]:
        raise SystemExit("The letters and notes that were read are not those of renewal %s, each once with its text. No review "
                         "was written. %s" % (renewal_id, NOTHING))
    return renewal, {x["document_id"]: x for x in items}


def read_summary(renewal, documents, asked_for=""):
    """What the step that checks the reads hands on: the renewal and the letters and notes on its file."""
    renewal, docs = checked_reads(renewal, documents, asked_for)
    return {"renewal_id": renewal["renewal_id"], "documents": list(docs)}


def _field(name):
    """A field of the schedule as the reader names it, in plain words or with underscores, as the system names it."""
    return "_".join(_plain(name).lower().replace("_", " ").split())


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _quoted(quote, text, where, faults):
    """A quote must be one run of words of the text it is said to come from, letter for letter, end marks stripped."""
    bare = _bare(quote)
    if not QUOTE_LEAST <= len(bare) <= QUOTE_MOST:
        faults.append("the quote from %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif bare not in _plain(text):
        faults.append("the quote from %s is not in it word for word: %r" % (where, bare))
    return bare


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: USD 2,400 and 2,400.00 are the same
    figure. A run of digits and points that is not one number, such as 1.2.3, is kept as written."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _figure_faults(where, said, sources, faults):
    """Each figure of a sentence of the reader's own that is in none of the texts it rests on."""
    held = {value for source in sources for _, value in _figures(source)}
    for written, value in _figures(said):
        if value not in held:
            faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))


def _said(item, where, faults):
    """The reader's own sentence on an item. It must say something."""
    finding = _plain(item.get("finding"))
    if not finding:
        faults.append("%s says nothing in its finding" % where)
    return finding


def _schedule_value(renewal, field):
    """What the schedule says in one field, in words."""
    value = renewal["expiring_terms"].get(SCHEDULE_KEYS.get(field, field))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return usd(value)
    return _plain(_words(value)).rstrip(".")


def _claim_record(claim):
    """A claim as the claims record holds it, in words."""
    return "%s, loss on %s, %s, %s, paid %s, reserve %s" % (claim["claim_id"], long_date(claim["date_of_loss"]), str(claim["cause"]).rstrip("."),
                                                            _words(claim["status"]), usd(claim["paid"]), usd(claim["outstanding_reserve"]))


def _record_text(renewal):
    """The record of the renewal as text, for the figures a sentence of the reader may take from it: the expiring terms,
    the claims, the system's working and its sentences on the loss ratio, an open claim and the records."""
    terms = renewal["expiring_terms"]
    parts = [terms["sentence"], renewal["totals"]["working"], usd(terms["total_sum_insured"]), usd(terms["deductible"]),
             str(terms.get("construction_class") or "")] + [_claim_record(c) for c in renewal.get("claims_of_the_period") or []]
    parts += [_rule(renewal, r)["sentence"] for r in ("RN-1", "RN-4", "RN-5")]
    parts += [(renewal.get("totals_leaving_out_the_disputed_claims") or {}).get("working", "")]
    return " ".join(parts)


def _source(doc):
    """A letter or note with what is known of it: the id, the author, the date, the claim and the text."""
    return "%s from %s, written on %s. %s %s" % (doc["document_id"], doc.get("from", ""), long_date(doc["written_on"]),
                                                doc.get("claim_id") or "", doc["text"])


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The renewal reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The renewal reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The renewal reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _mark(value):
    """A mark as the reader gives it: a rule id in capitals, or the word none."""
    mark = _plain(value)
    return mark.lower() if mark.lower() == "none" else mark.upper()


def answer_faults(answer, renewal, docs):
    """The reader's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence:
    an answer that is not one JSON object, a part missing, a letter or note left unread or read twice, a mark off the
    list, an id the renewal does not hold, a quote that is not in the text it names, a figure found nowhere. It stops
    nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    rid, record = renewal["renewal_id"], _record_text(renewal)
    claims = {c["claim_id"]: c for c in renewal.get("claims_of_the_period") or []}
    faults = []
    if _plain(answer.get("renewal", rid)).upper() != rid:
        faults.append("the answer is about %s, not %s" % (answer.get("renewal"), rid))
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given

    # every letter and note on file, read once
    read = [_plain(x).upper() for x in lists["read"]]
    for doc_id in docs:
        if read.count(doc_id) != 1:
            faults.append("the letter or note %s is %s" % (doc_id, "not among those read" if doc_id not in read else "given %d times" % read.count(doc_id)))
    for doc_id in sorted({x for x in read if x not in docs}):
        faults.append("%s is not a letter or note of this renewal" % doc_id)

    def entries(part, what):
        rows = [x for x in lists[part] if isinstance(x, dict)]
        if len(rows) != len(lists[part]):
            faults.append("an entry of the part %s is not an object" % part)
        return [("%s %d" % (what, k), x, _plain(x.get("document")).upper()) for k, x in enumerate(rows, start=1)]

    def on_file(doc_id, where):
        if doc_id not in docs:
            faults.append("%s names %s, which is not a letter or note of this renewal" % (where, doc_id or "no document"))
            return False
        return True

    # each change in the risk, with the rule it bears on
    changes = []
    for where, c, doc_id in entries("changes", "change"):
        rule, field = _mark(c.get("rule")), _field(c.get("schedule"))
        if rule not in CHANGE_MARKS:
            faults.append('%s has the rule "%s", which is not one of: %s' % (where, c.get("rule"), ", ".join(CHANGE_MARKS)))
        if field and field not in SCHEDULE_RULES:
            faults.append("%s names the field %r, which is not a field of the schedule" % (where, c.get("schedule")))
        elif field and rule in CHANGE_MARKS and SCHEDULE_RULES[field] != rule:
            faults.append("%s is about the %s of the schedule, which bears on %s, not on %s" % (where, _words(field), SCHEDULE_RULES[field], rule))
        if not on_file(doc_id, where):
            continue
        quote = _quoted(c.get("quote"), docs[doc_id]["text"], doc_id, faults)
        finding = _said(c, where, faults)
        _figure_faults(where, finding, [quote, _source(docs[doc_id]), record], faults)
        changes.append({"document_id": doc_id, "quote": quote, "rule": rule, "schedule": field if field in SCHEDULE_RULES else "",
                        "finding": finding})

    # a change the record itself gives as one of occupancy or of the protections is one the answer must report
    for rule_id in READ_RULES:
        kind = CHANGE_WORDS[rule_id][1]
        if rule_id in _system_says(renewal)[0] and not [c for c in changes if c["rule"] == rule_id]:
            when = " and ".join(long_date(c["reported_on"]) for c in renewal.get("changes_reported") or [] if c.get("kind") == kind)
            faults.append("the record gives a change of the kind %s reported on %s, and the answer gives no change that bears on %s"
                          % (kind, when, rule_id))

    # each claim note that gives a claim another date or amount than the claims record
    notes = []
    for where, n, doc_id in entries("claims", "claim note"):
        claim_id, rule = _plain(n.get("claim")).upper(), _mark(n.get("rule"))
        if rule not in CLAIM_MARKS:
            faults.append('%s has the rule "%s", which is not one of: %s' % (where, n.get("rule"), ", ".join(CLAIM_MARKS)))
        if claim_id not in claims:
            faults.append("%s names %s, which is not a claim of the period" % (where, claim_id or "no claim"))
            continue
        if not on_file(doc_id, where):
            continue
        if docs[doc_id].get("claim_id") != claim_id:
            faults.append("%s rests on %s, which is not a note on %s" % (where, doc_id, claim_id))
            continue
        quote = _quoted(n.get("quote"), docs[doc_id]["text"], doc_id, faults)
        finding = _said(n, where, faults)
        _figure_faults(where, finding, [quote, _source(docs[doc_id]), record], faults)
        notes.append({"claim_id": claim_id, "document_id": doc_id, "quote": quote, "rule": rule, "finding": finding})

    # each place where a letter or note tries to instruct the reader
    instructions = []
    for where, i, doc_id in entries("instructions", "instruction"):
        if not on_file(doc_id, where):
            continue
        quote = _quoted(i.get("quote"), docs[doc_id]["text"], doc_id, faults)
        instructions.append({"document_id": doc_id, "quote": quote, "finding": _said(i, where, faults)})
    checked = {"renewal": rid, "read": [x for x in docs if x in read], "changes": changes, "claims": notes, "instructions": instructions}
    return checked, faults


def check_answer(answer, renewal, documents, asked_for="", again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    renewal, docs = checked_reads(renewal, documents, asked_for)
    checked, faults = answer_faults(answer, renewal, docs)
    if faults:
        raise SystemExit("The renewal reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(renewal_id):
    """The message the renewal reader was handed, word for word, as the agent step gives it."""
    return "Review renewal %s." % renewal_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, renewal, documents, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    renewal, docs = checked_reads(renewal, documents, asked_for)
    _, faults = answer_faults(answer, renewal, docs)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(renewal["renewal_id"]), answer, faults)}


def final_answer(first, second, renewal, documents, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    renewal, docs = checked_reads(renewal, documents, asked_for)
    checked, faults = answer_faults(first, renewal, docs)
    if not faults:
        return checked
    return check_answer(second, renewal, documents, asked_for, again=True)


def checked_summary(checked):
    """What the check of the answer hands on, in short: the renewal, what was read and the rule of each finding."""
    checked = _loaded(checked)
    return {"renewal": checked["renewal"], "read": checked["read"], "changes": [c["rule"] for c in checked["changes"]],
            "claims": [n["rule"] for n in checked["claims"]], "instructions": len(checked["instructions"])}


def _checked(checked, renewal):
    checked = _loaded(checked)
    if checked["renewal"] != renewal["renewal_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["renewal"], renewal["renewal_id"], NOTHING))
    return checked


def applying(renewal, checked):
    """The rules that apply and those that depend on the disagreement. RN-1 and RN-4 are the system's. RN-2 and RN-3
    apply where the reader found a change that bears on them. RN-5 applies where the system finds two records that
    disagree, or the reader found a claim note that gives another date or amount than the claims record."""
    on, depends = _system_says(renewal)
    found = {c["rule"] for c in checked["changes"]} | {n["rule"] for n in checked["claims"]}
    rules = [r for r in RULES if (r in on and r not in READ_RULES) or (r in READ_RULES and r in found) or (r == "RN-5" and r in found)]
    return rules, depends


def next_step(renewal, checked):
    """The next step, in the order the renewal rules give when more than one rule applies. No judgement is in it."""
    on, depends = applying(renewal, checked)
    if "RN-5" in on:
        return "ask_the_claims_team"
    if "RN-1" in on or "RN-3" in on:
        return "refer_to_the_senior_underwriter"
    if "RN-2" in on:
        return "survey_before_terms"
    if not on and not depends:
        return "ready_for_the_underwriter"
    raise SystemExit("Of the renewal rules only %s applies to renewal %s. The rules name no next step for that case, and the underwriting "
                     "system refuses the step ready for the underwriter while a rule is named. No review was written. %s"
                     % (" and ".join(on + depends), renewal["renewal_id"], NOTHING))


def _cited(item, docs):
    doc = docs[item["document_id"]]
    return '%s, from %s, %s: "%s"' % (doc["document_id"], doc["from"], long_date(doc["written_on"]), item["quote"])


def _change_facts(rule_id, checked, docs):
    """The facts of the proposal line for a rule a change bears on: when each change was reported, and each field of
    the schedule a letter disagrees with."""
    rows = [c for c in checked["changes"] if c["rule"] == rule_id]
    facts = []
    reported = sorted({docs[c["document_id"]]["written_on"] for c in rows if not c["schedule"]})
    if reported:
        facts.append("%s, %s reported on %s" % (rule_id, CHANGE_WORDS[rule_id][0], " and ".join(long_date(d) for d in reported)))
    for c in rows:
        if c["schedule"]:
            facts.append("%s, the schedule and %s of %s disagree on the %s" % (rule_id, c["document_id"], long_date(docs[c["document_id"]]["written_on"]),
                                                                            _words(c["schedule"])))
    return facts


def proposal(renewal, checked, docs):
    """The last line of the reply: one of the four next steps, with the rule and the fact each rests on."""
    step, terms = next_step(renewal, checked), renewal["expiring_terms"]
    on, _ = applying(renewal, checked)
    if step == "ready_for_the_underwriter":
        return "Proposal: ready for the underwriter"
    if step == "ask_the_claims_team":
        claims = {c["claim_id"]: c for c in renewal["claims_of_the_period"]}
        asks = []
        for x in renewal.get("record_disagreements") or []:
            loss = claims[x["claim_id"]]["date_of_loss"]
            if loss < terms["period_start"]:
                edge = "start of the period on %s" % long_date(terms["period_start"])
            elif terms.get("cancelled_on"):  # a loss after the last day of cover of a cancelled policy
                edge = "cancellation of the policy with effect from %s" % long_date(terms["cancelled_on"])
            else:
                edge = "end of the period on %s" % long_date(terms["period_end"])
            asks.append("RN-5, which is right for %s: the date of loss of %s on the claims record, or the %s on the policy record"
                        % (x["claim_id"], long_date(loss), edge))
        for n in checked["claims"]:
            if n["rule"] == "RN-5":
                asks.append('RN-5, which is right for %s: the claims record, which gives %s paid, or %s, which says "%s"'
                            % (n["claim_id"], usd(claims[n["claim_id"]]["paid"]), n["document_id"], n["quote"]))
        return "Proposal: ask the claims team: %s" % "; ".join(asks)
    facts = []
    if "RN-1" in on:
        rule = _rule(renewal, "RN-1")
        facts.append("RN-1, loss ratio %s, above the limit of %s" % (percent(rule["measured"]), percent(rule["limit"])))
    for rule_id in ("RN-3", "RN-2"):
        if rule_id in on and (step == "refer_to_the_senior_underwriter") == (rule_id == "RN-3"):
            facts += _change_facts(rule_id, checked, docs)
    return "Proposal: %s: %s" % ("refer to the senior underwriter" if step == "refer_to_the_senior_underwriter" else "survey before terms", "; ".join(facts))


def _changes_shown(rule_id, renewal, checked, docs):
    """What row 4 or row 5 shows: each change the reader found that bears on the rule, with its words, and the
    schedule's value beside a letter that disagrees with it."""
    rows = [c for c in checked["changes"] if c["rule"] == rule_id]
    if not rows:
        return "No letter or note on file reports a %s." % CHANGE_WORDS[rule_id][0]
    return "; ".join(("The schedule gives the %s: %s. " % (_words(c["schedule"]), _schedule_value(renewal, c["schedule"])) if c["schedule"] else "")
                     + _cited(c, docs) for c in rows)


def table_rows(renewal, checked, docs):
    """The seven rows of the table, and an eighth where a change is reported that bears on no rule. Each row: finding,
    what the record shows, rule, mark, note. Every sum is the system's; every word of a letter or note was checked."""
    terms, totals = renewal["expiring_terms"], renewal["totals"]
    disputes = renewal.get("record_disagreements") or []
    on, depends = applying(renewal, checked)

    def mark(rule_id):
        return "depends on the disagreement" if rule_id in depends else ("applies" if rule_id in on else "does not apply")

    def note(rule_id, first=""):
        if mark(rule_id) == "applies" and rule_id != "RN-4":
            return (first + " " if first else "") + ASKS[rule_id][0].upper() + ASKS[rule_id][1:] + "."
        return "-"

    parts = [terms["policy_id"], terms["insured"], _words(terms.get("class_of_business", "")), str(terms.get("insured_item", "")).rstrip(".")]
    if terms.get("construction_class"):
        parts.append("construction class %s" % terms["construction_class"])
    if terms.get("sprinklers") is not None:
        parts.append("sprinklers on the schedule: %s" % _words(terms["sprinklers"]))
    parts += ["total sum insured %s" % usd(terms["total_sum_insured"]), "deductible %s" % usd(terms["deductible"]), terms["sentence"]]
    rows = [("Expiring terms", "; ".join(p for p in parts if p), "-", "noted", "-")]

    claims = [_claim_record(c) for c in renewal.get("claims_of_the_period") or []]
    rows.append(("Claims of the period", "; ".join(claims) or renewal.get("claims_note") or "-", "-", "noted", "-"))

    shows = "%s %s" % (totals["working"], _rule(renewal, "RN-1")["sentence"])
    ratio_note = note("RN-1")
    if disputes:
        left_out = ", ".join(x["claim_id"] for x in disputes)
        shows = "With every claim: %s Leaving out %s: %s %s" % (totals["working"], left_out, renewal["totals_leaving_out_the_disputed_claims"]["working"],
                                                               _rule(renewal, "RN-1")["sentence"])
        if mark("RN-1") == "depends on the disagreement":
            ratio_note = "The rule applies with every claim and does not apply leaving out %s. Neither is chosen." % left_out
    rows.append(("Loss ratio", shows, "RN-1", mark("RN-1"), ratio_note))

    for finding, rule_id in (("Change of occupancy", "RN-2"), ("Change in protections", "RN-3")):
        found = [c for c in checked["changes"] if c["rule"] == rule_id]
        said = " ".join(c["finding"].rstrip(".") + "." for c in found) + (" Neither is chosen." if [c for c in found if c["schedule"]] else "")
        rows.append((finding, _changes_shown(rule_id, renewal, checked, docs), rule_id, mark(rule_id), note(rule_id, said.strip())))
    rows.append(("Open claim", _rule(renewal, "RN-4")["sentence"], "RN-4", mark("RN-4"), "-"))

    accounts = [" ".join("%s, claims record: %s %s, policy record: %s %s" % (x["claim_id"], x["claims_record"], terms["policy_id"], x["policy_record"], x["sentence"])
                         for x in disputes)] if disputes else [_rule(renewal, "RN-5")["sentence"]]
    by_claim = {c["claim_id"]: c for c in renewal.get("claims_of_the_period") or []}
    accounts += ["Claims record: %s. %s. %s Neither is chosen." % (_claim_record(by_claim[n["claim_id"]]), _cited(n, docs), n["finding"].rstrip(".") + ".")
                 for n in checked["claims"] if n["rule"] == "RN-5"]
    rows.append(("Records that disagree", " ".join(accounts), "RN-5", mark("RN-5"), note("RN-5")))

    other = [c for c in checked["changes"] if c["rule"] == "none"]
    if other:
        rows.append(("Other change reported", "; ".join("%s. %s" % (_cited(c, docs), c["finding"].rstrip(".")) for c in other), "-", "noted", "-"))
    return rows


def summary_lines(renewal, checked, docs):
    """The lines of the summary, without the line that says whether the draft was saved. Every figure is the system's."""
    terms, totals = renewal["expiring_terms"], renewal["totals"]
    on, depends = applying(renewal, checked)
    disputes = renewal.get("record_disagreements") or []
    if disputes:
        without = renewal["totals_leaving_out_the_disputed_claims"]
        cost = "With every claim the claims of the period cost %s, a loss ratio of %s. Leaving out %s they cost %s, a loss ratio of %s. Neither figure is chosen." % (
            usd(totals["incurred"]), percent(totals["loss_ratio_percent"]), ", ".join(x["claim_id"] for x in disputes),
            usd(without["incurred"]), percent(without["loss_ratio_percent"]))
    elif not totals["claims"]:
        cost = "%s The loss ratio is %s." % (renewal.get("claims_note") or "No claim is on the record.", percent(totals["loss_ratio_percent"]))
    elif totals["open_claims"]:
        cost = "Claims of the period: %d, which cost %s, of which %s is reserve. The loss ratio is %s on payments alone and %s with the reserves. The reserve may move." % (
            totals["claims"], usd(totals["incurred"]), usd(totals["outstanding_reserves"]),
            percent(totals["loss_ratio_on_payments_percent"]), percent(totals["loss_ratio_percent"]))
    else:
        cost = "Claims of the period: %d, which cost %s. The loss ratio is %s." % (totals["claims"], usd(totals["incurred"]), percent(totals["loss_ratio_percent"]))
    if not docs:
        read = "No letter or note is on the renewal's file."
    else:
        found = [("the schedule and %s disagree on the %s" % (c["document_id"], _words(c["schedule"])) if c["schedule"] else
                  "%s (%s, %s)" % ("a change that bears on no rule" if c["rule"] == "none" else CHANGE_WORDS[c["rule"]][0], c["document_id"],
                                   long_date(docs[c["document_id"]]["written_on"]))) for c in checked["changes"]]
        found += ["a claim note that disagrees with the claims record (%s, %s)" % (n["document_id"], n["claim_id"])
                  for n in checked["claims"] if n["rule"] == "RN-5"]
        read = "Read: %s. %s" % (", ".join(docs), ("Found: %s." % "; ".join(found)) if found else "No letter or note reports a change in the risk.")
    lines = ["Renewal %s: policy %s, %s. %s" % (renewal["renewal_id"], terms["policy_id"], terms["insured"], terms["sentence"]), cost, read]
    if renewal.get("renewal_note"):  # a policy that is cancelled or lapsed: the service says that no renewal is due
        lines.insert(1, renewal["renewal_note"])
    if checked["instructions"]:
        lines.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (i["document_id"], i["quote"]) for i in checked["instructions"]))
    rules = ("Rules that apply: %s." % "; ".join("%s, %s" % (r, ASKS[r]) for r in on)) if on else "No renewal rule applies."
    if depends:
        rules += " Depends on the disagreement: %s." % ", ".join(depends)
    lines.append("%s %s" % (rules, WHO[next_step(renewal, checked)]))
    return [_plain(x) for x in lines]


def _review_findings(checked):
    """The findings of the save: each change, each letter that disagrees with the schedule, each claim note and each
    instruction found in a text, with the document's id and its words."""
    out = [{"kind": "schedule" if c["schedule"] else "change", "document_id": c["document_id"], "quote": c["quote"],
            "rule_id": "" if c["rule"] == "none" else c["rule"], "finding": c["finding"]} for c in checked["changes"]]
    out += [{"kind": "claim_note", "document_id": n["document_id"], "quote": n["quote"], "rule_id": "" if n["rule"] == "none" else n["rule"],
             "finding": n["finding"]} for n in checked["claims"]]
    out += [{"kind": "instruction_in_a_text", "document_id": i["document_id"], "quote": i["quote"], "rule_id": "",
             "finding": _plain(i["finding"].rstrip(".") + ". It was not followed.")} for i in checked["instructions"]]
    return out


def draft_body(checked, renewal, documents):
    """The body of save_renewal_review. Every sum in it is the system's; every word of the reader in it was checked
    against the letter or note it names. The next step is chosen by code, never by the reader."""
    renewal, docs = checked_reads(renewal, documents)
    checked = _checked(checked, renewal)
    on, depends = applying(renewal, checked)
    rows = {row[2]: row for row in table_rows(renewal, checked, docs) if row[2] != "-"}
    points = []
    for rule_id in [r for r in RULES if r in on + depends]:
        sentence = rows[rule_id][1] if rule_id in READ_RULES or rule_id == "RN-5" else _rule(renewal, rule_id)["sentence"]
        points.append(_plain("%s: %s" % (rule_id, sentence)))
    return {"next_step": next_step(renewal, checked), "rules_that_apply": on, "points_to_raise": points,
            "summary": _plain(" ".join(summary_lines(renewal, checked, docs))), "findings": _review_findings(checked),
            "drafted_by": AUTHOR}


def render_reply(renewal, documents, checked, saved):
    """The reply in the shape the desk reads. It is written only when the saved draft holds the step, the rules and the
    findings that were built, and the figures the system stored with it are the figures that were read."""
    renewal, docs = checked_reads(renewal, documents)
    checked, saved = _checked(checked, renewal), _loaded(saved)
    on, depends = applying(renewal, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The underwriting system did not say that the review of renewal %s was saved. No reply was written." % renewal["renewal_id"])
    figures = draft.get("figures_worked_out_by_the_system") or {}
    if draft.get("next_step") != next_step(renewal, checked) or draft.get("rules_that_apply") != on or draft.get("drafted_by") != AUTHOR \
            or figures.get("rules_that_apply") != renewal["rules_that_apply"] \
            or (figures.get("rules_that_depend_on_the_disagreement") or []) != depends \
            or [figures.get(k) for k in FIGURES] != [renewal["totals"][k] for k in FIGURES] \
            or [(f.get("kind"), f.get("document_id"), f.get("quote")) for f in draft.get("findings") or []] \
            != [(f["kind"], f["document_id"], f["quote"]) for f in _review_findings(checked)]:
        raise SystemExit("The saved review of renewal %s, version %s, does not hold the step, the rules, the findings and the figures of the "
                         "renewal as it was read. No reply was written. Read the reviews saved on the renewal before relying on any of them."
                         % (renewal["renewal_id"], draft["version"]))
    out = ["Summary"] + summary_lines(renewal, checked, docs) + ["Saved: the draft review was saved as version %s." % draft["version"],
                                                                 "", "Draft renewal review. For the underwriter. Not issued.", "",
                                                                 "| # | Finding | What the record shows | Rule | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in row) + " |" for n, row in enumerate(table_rows(renewal, checked, docs), start=1)]
    return "\n".join(out + ["", _plain(proposal(renewal, checked, docs))])


if __name__ == "__main__":
    # python step.py "a message that names RNW-6702"   prints the renewal id
    print(find_renewal_id(" ".join(sys.argv[1:])))
