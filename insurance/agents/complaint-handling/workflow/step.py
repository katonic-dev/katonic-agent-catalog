"""Complaint Handling, the code steps of the workflow form. Plain Python, standard library only.

The model reads the customer's words and gives four judgements (complaint or question, the category, whether a
regulator or a lawyer is mentioned, whether an earlier complaint is about the same matter) and four short pieces of
prose. The conduct system gives every date. The code here does the rest, and it writes the letter and the log entry
around the model's sentences:

find_complaint_id(message)                      the one complaint id in the message
prepare(complaint, procedure, asked_for)        checks what was read and builds the question the model answers
check_answer(complaint, procedure, answer)      holds the model's answer to what was read, or stops
save_body(complaint, procedure, answer)         the body of save_complaint_response, with the letter and the log entry
render_reply(complaint, procedure, answer, saved)   the reply, in the shape the chat form's instructions set

complaint is what get_complaint returns, procedure what get_complaints_procedure returns, answer the model's reply
and saved what save_complaint_response returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

COMPLAINT_ID = r"\bCMP-\d{4}\b"
RULE = {"acknowledgement": "CH-1", "final response": "CH-2", "vulnerable customer": "CH-3", "regulator or lawyer": "CH-4",
        "repeat complaint": "CH-5", "not a complaint": "CH-6", "who decides": "CH-7"}   # the handling rules this form names, by id
DECISION_CATEGORY = "CC-2"                          # the category on a claim decision: the letter then gives the decision as recorded
KINDS = ("a complaint", "a question")               # the closed lists the model chooses from
MENTIONS = ("mentioned", "not mentioned")
MATTERS = ("the same matter", "a different matter")
ACKNOWLEDGEMENT = {"met": ("on time", "made"), "met_late": ("late", "made late"), "not_yet_due": ("on time", "due %s"),
                   "due_today": ("due today", "due today"), "late": ("late", "late")}   # the system's status: the mark, the word of the last line
FINAL_RESPONSE = {"not_yet_due": "on time", "due_today": "due today", "late": "late"}
OFFICER = {"complaints_officer": "a complaints officer", "senior_complaints_officer": "our senior complaints officer"}
DECIDED = {"declined": "declined", "cover_accepted": "accepted for cover"}
TOLD, ASKED, LOOK = ("You told us", "You have told us"), ("You asked", "You have asked"), ("We will look at", "We will look into")
NOT_IN_A_LETTER = (r"\b(?:uphold\w*|upheld|reject\w*|apolog\w*|sorry|regret\w*|compensat\w*|goodwill|gesture|reimburse\w*|waive\w*|"
                   r"our (?:fault|mistake|error|failure)|we (?:were|are|got it) wrong|we failed|we made an? (?:mistake|error)|"
                   r"entitled|liable|liability|unlawful|illegal|in law|by law|"
                   r"decision (?:will stand|stands|was (?:wrong|right|correct|incorrect)))\b")   # what neither sentence of the model in the letter may hold
NO_PROMISE = (r"\b(?:we (?:will|shall|can|would like to|are going to|have|had) (?:now )?(?:refund\w*|pay|paid|offer\w*|send|sent|"
              r"arrange\w*|add|added|issue\w*|cover\w*|cancel\w*|remov\w*|credit\w*|return\w*)|"
              r"will be (?:refunded|paid|sent|issued|added|credited|returned|cancelled|removed))\b")   # nor a promise, also where the customer's account is given: that is written with would
SHORT_DATE = r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}\b"
SIGN_OFF = "Complaints Team, Thornmere Mutual Insurance"
PROSE_LIMIT = 400
AUTHOR = "Complaint Handling (workflow form)"
NOTHING = "Nothing was prepared or saved."
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(code):
    """A code of the system in plain words: in_force is written in force."""
    return str(code if code is not None else "").replace("_", " ")


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".?!" else text + "."


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1][:3], day.year)


def full_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_complaint_id(message):
    """The one complaint id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(COMPLAINT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one complaint by its id, for example CMP-7108. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def procedure_parts(procedure):
    """The categories, the handling rules and who handles what, from the procedure that was read. Stops when a part
    this form names is not there."""
    procedure = procedure if isinstance(procedure, dict) else {}
    categories = {c["category_id"]: c for c in procedure.get("categories") or []
                  if isinstance(c, dict) and c.get("category_id") and c.get("name") and c.get("text")}
    rules = {r["rule_id"]: r for r in procedure.get("handling_rules") or [] if isinstance(r, dict) and r.get("rule_id") and r.get("text")}
    who = procedure.get("who_handles") if isinstance(procedure.get("who_handles"), dict) else {}
    missing = [rule for rule in RULE.values() if rule not in rules] + [role for role in list(OFFICER) + ["policy_servicing"] if not who.get(role)]
    if not categories or missing:
        raise SystemExit("The complaints procedure was not read with its categories, the rules %s and who handles what%s. %s"
                         % (", ".join(RULE.values()), " (missing: %s)" % ", ".join(missing) if missing else "", NOTHING))
    return categories, rules, who


def earlier_complaints(complaint):
    return [e for e in complaint.get("earlier_complaints_by_this_customer") or [] if isinstance(e, dict) and e.get("complaint_id")]


def checked_reads(complaint, procedure, asked_for=""):
    """Stop unless the complaint that was read is the one asked for, is open, and came with the system's dates."""
    if not isinstance(complaint, dict) or not complaint.get("complaint_id"):
        raise SystemExit("The complaint was not read. %s" % NOTHING)
    complaint_id = complaint["complaint_id"]
    if asked_for and complaint_id != asked_for:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s" % (asked_for, complaint_id, NOTHING))
    if complaint.get("status") != "new":
        closed_on = (complaint.get("closed") or {}).get("closed_on")
        raise SystemExit("%s is %s%s. %s" % (complaint_id, _words(complaint.get("status")) or "not open",
                                            ", on %s" % long_date(closed_on) if closed_on else "", NOTHING))
    procedure_parts(procedure)
    care, dates = complaint.get("customer_care_record"), complaint.get("deadlines")
    if not all(complaint.get(k) for k in ("text", "customer", "received", "channel")) or not isinstance(care, dict) \
            or not isinstance(care.get("vulnerable"), bool) or (care["vulnerable"] and not (care.get("reason") and care.get("recorded_on") and care.get("preferred_contact"))):
        raise SystemExit("Complaint %s did not come with its text, its customer, its date received and the customer care record. %s" % (complaint_id, NOTHING))
    ack, final = (dates or {}).get("acknowledgement") or {}, (dates or {}).get("final_response") or {}
    wanted = RULE["vulnerable customer"] if care["vulnerable"] else RULE["final response"]
    if (dates or {}).get("complaint_id") != complaint_id or ack.get("status") not in ACKNOWLEDGEMENT or final.get("status") not in FINAL_RESPONSE \
            or not (ack.get("sentence") and ack.get("due_on") and final.get("sentence") and final.get("due_on")) \
            or ack.get("rule_id") != RULE["acknowledgement"] or final.get("rule_id") != wanted \
            or not isinstance(dates.get("public_holidays_in_the_count"), list):
        raise SystemExit("The system's dates did not come with complaint %s as this form reads them, so no date can be given. %s" % (complaint_id, NOTHING))
    ids = [e["complaint_id"] for e in earlier_complaints(complaint)]
    if len(ids) != len(set(ids)) or len(ids) != len(complaint.get("earlier_complaints_by_this_customer") or []):
        raise SystemExit("Complaint %s lists an earlier complaint twice or without its id. %s" % (complaint_id, NOTHING))
    return complaint_id


def prepare(complaint, procedure, asked_for=""):
    """Check the two reads, then build what the model is given: the customer's words, the categories, the rules that
    are read against words, the claims and the earlier complaints. It is not given the dates, the customer care
    record or who handles what."""
    complaint, procedure = _loaded(complaint), _loaded(procedure)
    complaint_id = checked_reads(complaint, procedure, asked_for)
    categories, rules, _ = procedure_parts(procedure)
    reading = [RULE[k] for k in ("regulator or lawyer", "repeat complaint", "not a complaint", "who decides")]
    return {
        "complaint_id": complaint_id,
        "channel": complaint["channel"],
        "the_customers_words": complaint["text"],
        "claim_the_complaint_names": complaint.get("claim_id") or "",
        "categories": [{"category_id": c["category_id"], "name": c["name"], "text": c["text"]} for c in categories.values()],
        "rules": [{"rule_id": rule, "heading": rules[rule].get("heading", ""), "text": rules[rule]["text"]} for rule in reading],
        "claims_on_the_policy": [{"claim_id": k.get("claim_id"), "claim_is_for": k.get("claim_is_for"), "description": k.get("description"),
                                  "status": _words(k.get("status")),
                                  "decision": {"decision": _words(k["decision"].get("decision")), "reason": k["decision"].get("reason"),
                                               "clause": k["decision"].get("clause")} if k.get("decision") else "none recorded",
                                  "notes": [n.get("text") for n in k.get("notes") or []], "letters_sent": k.get("letters_sent"), "paid": k.get("paid")}
                                 for k in complaint.get("claims_on_the_policy") or []],
        "earlier_complaints_by_this_customer": [{"complaint_id": e["complaint_id"], "received": long_date(e["received"]),
                                                 "category_id": (e.get("closed") or {}).get("category_id", ""),
                                                 "matter": (e.get("closed") or {}).get("matter", ""),
                                                 "outcome_recorded": (e.get("closed") or {}).get("outcome_recorded", ""),
                                                 "the_customers_words_then": e.get("text", "")} for e in earlier_complaints(complaint)],
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "kind" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or "kind" not in answer:
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a field named kind. %s" % NOTHING)
    return answer


def staff_names(complaint, procedure):
    """Every name of a member of staff in what was read. The model's sentences of the letter may hold none of them."""
    names = [str(v).split(",")[0] for v in (procedure.get("who_handles") or {}).values()]
    names.append(str((complaint.get("customer_care_record") or {}).get("recorded_by") or "").split(",")[0])
    for k in complaint.get("claims_on_the_policy") or []:
        names += [(k.get("decision") or {}).get("decided_by")] + [n.get("by") for n in k.get("notes") or []]
    return sorted({n.strip() for n in names if n and n.strip() and not n.strip().lower().startswith("the ")})


def prose_faults(name, value, complaint, procedure, starts=(), letter=False, ours=False):
    """What is wrong with one sentence of the model, as a list. Code cannot tell whether the sentence is true or fair.
    It checks the shape, that every figure is one the customer wrote, and for the letter what a draft may not say."""
    raw, text = str(value if value is not None else ""), _plain(value)
    known = " ".join([complaint["text"], complaint["complaint_id"]] + [str(k.get("claim_id")) for k in complaint.get("claims_on_the_policy") or []]
                     + ["%s %s" % (e["complaint_id"], (e.get("closed") or {}).get("matter", "")) for e in earlier_complaints(complaint)])
    faults = []
    if not text:
        return ["%s is empty" % name]
    if "\n" in raw.strip() or len(text) > PROSE_LIMIT:
        faults.append("%s is not one line of at most %d characters" % (name, PROSE_LIMIT))
    if starts and not text.startswith(starts):
        faults.append('%s does not start with "%s"' % (name, starts[0]))
    figures = sorted(set(re.findall(r"\d+(?:[.,]\d+)*", text)) - set(re.findall(r"\d+(?:[.,]\d+)*", known)))
    if figures:
        faults.append("%s holds a figure the customer did not write (%s)" % (name, ", ".join(figures)))
    if "_" in text or "[" in text or "]" in text or re.search(r"\d{4}-\d{2}-\d{2}", text):
        faults.append("%s holds an underscore, a square bracket or a date as the system stores it" % name)
    if letter:
        said = sorted({found.lower() for found in re.findall(NOT_IN_A_LETTER, text, re.I) + re.findall(NO_PROMISE, text, re.I)})
        if not ours and not all(part.startswith("You ") for part in re.split(r"(?<=[.!?]) +", text)):
            faults.append("%s holds a sentence that does not start with You: it gives the customer's account and nothing of ours" % name)
        if said:
            faults.append("%s holds words a draft response may not hold (%s)" % (name, ", ".join(said)))
        named = [n for n in staff_names(complaint, procedure) if n.lower() in text.lower()]
        if named or "POL-" in text or "ACCT" in text:
            faults.append("%s names a member of staff, a policy id or a bank account" % name)
        if re.search(SHORT_DATE, text):
            faults.append("%s writes a date in short form, and the letter writes dates in full" % name)
    return faults


def _quoted(value, text):
    """The model's quotation, when it is in the customer's words as they stand, or nothing."""
    quote = _plain(value).strip("\"'“”‘’ ")
    return quote if len(quote) >= 10 and quote in _plain(text) else ""


def check_answer(complaint, procedure, answer):
    """Hold the model's answer to the complaint and the procedure that were read. Returns the judgement in a fixed
    form. Any fault stops the run before anything is saved."""
    complaint, procedure, answer = _loaded(complaint), _loaded(procedure), parse_answer(answer)
    complaint_id = checked_reads(complaint, procedure)
    categories, _, _ = procedure_parts(procedure)
    faults = []
    if answer.get("complaint_id") != complaint_id:
        faults.append("it names complaint %s and the complaint read is %s" % (answer.get("complaint_id"), complaint_id))
    kind, mention = answer.get("kind"), answer.get("regulator_or_lawyer")
    if kind not in KINDS:
        raise SystemExit('The model\'s answer was not accepted: it has the kind "%s", which is not one of: %s. %s' % (kind, ", ".join(KINDS), NOTHING))
    is_complaint = kind == KINDS[0]
    category = _plain(answer.get("category_id"))
    quote, regulator_quote = _quoted(answer.get("dissatisfaction_quote"), complaint["text"]), _quoted(answer.get("regulator_or_lawyer_quote"), complaint["text"])
    if mention not in MENTIONS:
        faults.append('regulator_or_lawyer is "%s", which is not one of: %s' % (mention, ", ".join(MENTIONS)))
    elif mention == MENTIONS[0] and not regulator_quote:
        faults.append("the words that mention a regulator or a lawyer are not in the complaint as the customer wrote it")
    elif mention == MENTIONS[1] and _plain(answer.get("regulator_or_lawyer_quote")):
        faults.append("it says no regulator or lawyer is mentioned and still quotes words for one")

    given = [row for row in answer.get("earlier_complaints") or [] if isinstance(row, dict)]
    ids, earlier, same = [row.get("complaint_id") for row in given], earlier_complaints(complaint), []
    if not isinstance(answer.get("earlier_complaints", []), list) or len(given) != len(answer.get("earlier_complaints") or []):
        faults.append("earlier_complaints is not a list of objects")
    for e in earlier:
        if ids.count(e["complaint_id"]) != 1:
            faults.append("earlier complaint %s is %s" % (e["complaint_id"], "missing" if e["complaint_id"] not in ids else "given %d times" % ids.count(e["complaint_id"])))
    for other in sorted({str(i) for i in ids} - {e["complaint_id"] for e in earlier}):
        faults.append("%s is not an earlier complaint by this customer" % other)
    for row in given:
        if row.get("complaint_id") in [e["complaint_id"] for e in earlier]:
            if row.get("matter") not in MATTERS:
                faults.append('earlier complaint %s has the matter "%s", which is not one of: %s' % (row["complaint_id"], row.get("matter"), ", ".join(MATTERS)))
            elif row["matter"] == MATTERS[0]:
                same.append(row["complaint_id"])

    not_shown = _plain(answer.get("records_do_not_show_whether")).rstrip(".")
    faults += prose_faults("about", answer.get("about"), complaint, procedure)
    if is_complaint:
        if category not in categories:
            faults.append("the category %s is not one of: %s" % (category or "(none)", ", ".join(categories)))
        if not quote:
            faults.append("the words of dissatisfaction are not in the complaint as the customer wrote it")
        faults += prose_faults("told_us", answer.get("told_us"), complaint, procedure, TOLD, letter=True)
        faults += prose_faults("will_look_at", answer.get("will_look_at"), complaint, procedure, LOOK, letter=True, ours=True)
        if not_shown:
            faults += prose_faults("records_do_not_show_whether", not_shown, complaint, procedure)
    else:
        if category or _plain(answer.get("dissatisfaction_quote")) or _plain(answer.get("will_look_at")) or not_shown:
            faults.append("a question has no category, no words of dissatisfaction, nothing to look at and no gap in the records")
        if mention == MENTIONS[0] or same:
            faults.append("it calls the item a question and also says it mentions a regulator or a lawyer or repeats an earlier complaint: a person must read it")
        faults += prose_faults("told_us", answer.get("told_us"), complaint, procedure, ASKED, letter=True)
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"is_complaint": is_complaint, "category_id": category if is_complaint else "", "quote": quote, "about": _sentence(answer["about"]),
            "told_us": _sentence(answer["told_us"]), "will_look_at": _sentence(answer["will_look_at"]) if is_complaint else "",
            "not_shown": not_shown, "regulator": mention == MENTIONS[0], "regulator_quote": regulator_quote,
            "earlier": {e["complaint_id"]: e["complaint_id"] in same for e in earlier}}


def routing(complaint, judged):
    """The special rules that apply, who the item goes to and the earlier complaint it is linked to. The vulnerable
    customer rule turns on the customer care record and on nothing else."""
    if not judged["is_complaint"]:
        return [RULE["not a complaint"]], "policy_servicing", ""
    same = sorted((e["received"], e["complaint_id"]) for e in earlier_complaints(complaint) if judged["earlier"][e["complaint_id"]])
    rules = [RULE["vulnerable customer"]] if complaint["customer_care_record"]["vulnerable"] else []
    rules += ([RULE["regulator or lawyer"]] if judged["regulator"] else []) + ([RULE["repeat complaint"]] if same else [])
    return rules, "senior_complaints_officer" if judged["regulator"] else "complaints_officer", same[0][1] if same else ""


def named_claim(complaint):
    return next((k for k in complaint.get("claims_on_the_policy") or [] if k.get("claim_id") and k.get("claim_id") == complaint.get("claim_id")), None)


def letter(complaint, judged):
    """The draft response. Code writes it. The model's words in it are two sentences: what the customer told us and
    what will be looked at. The sentence on the outcome is left out: the complaints officer writes it."""
    _, route, linked = routing(complaint, judged)
    complaint_id, received, claim = complaint["complaint_id"], full_date(complaint["received"]), named_claim(complaint)
    concerns = " It concerns claim %s." % claim["claim_id"] if claim else ""
    if not judged["is_complaint"]:
        paragraphs = ["Thank you for your message, which we received on %s. Its reference is %s.%s" % (received, complaint_id, concerns),
                      judged["told_us"], "Your question has gone to our policy servicing team, who will reply to you."]
    else:
        officer = OFFICER[route][0].upper() + OFFICER[route][1:]
        paragraphs = ["Thank you for telling us about this. We received your complaint on %s. Its reference is %s.%s" % (received, complaint_id, concerns),
                      judged["told_us"]]
        decision = (claim or {}).get("decision")
        if decision and judged["category_id"] == DECISION_CATEGORY:
            paragraphs.append("Our claims record shows that claim %s was %s on %s%s. The reason recorded is: %s %s will look at that decision again."
                              % (claim["claim_id"], DECIDED.get(decision.get("decision"), _words(decision.get("decision"))), full_date(decision["decided_on"]),
                                 " under clause %s" % decision["clause"] if decision.get("clause") else "", _sentence(decision.get("reason") or "none"), officer))
        paragraphs.append(judged["will_look_at"])
        if linked:
            paragraphs.append("This complaint is linked to your earlier complaint %s." % linked)
        paragraphs.append("%s will look into your complaint. We will give you our final response by %s."
                          % (officer, full_date(complaint["deadlines"]["final_response"]["due_on"])))
    return "\n\n".join(["Dear %s," % complaint["customer"]] + paragraphs + [SIGN_OFF])


def special_rules(complaint, judged):
    """One short statement for each special rule that applies, and one for each earlier complaint that is not linked."""
    rules, _, linked = routing(complaint, judged)
    care, out = complaint["customer_care_record"], []
    if RULE["vulnerable customer"] in rules:
        out.append("%s applies: the customer care record marks the customer as vulnerable; contact by %s" % (RULE["vulnerable customer"], care["preferred_contact"]))
    if RULE["regulator or lawyer"] in rules:
        out.append("%s applies: the complaint mentions a regulator, a lawyer or legal action" % RULE["regulator or lawyer"])
    if linked:
        out.append("%s applies: a repeat of the same matter, linked to %s" % (RULE["repeat complaint"], linked))
    out += ["%s is about a different matter and is not linked" % cid for cid, same in judged["earlier"].items() if not same]
    return out


def log_entry(complaint, procedure, judged):
    """The entry for the complaints log. Every date in it is in a sentence of the system."""
    categories, _, who = procedure_parts(procedure)
    rules, route, _ = routing(complaint, judged)
    dates, claim = complaint["deadlines"], named_claim(complaint)
    head = "%s, %s: %s received on %s by %s." % (complaint["complaint_id"], complaint["customer"], "a complaint" if judged["is_complaint"] else "a message",
                                                 long_date(complaint["received"]), complaint["channel"])
    about = "Policy %s%s." % (complaint.get("policy_id") or "not on the record", ", claim %s" % claim["claim_id"] if claim else "")
    if not judged["is_complaint"]:
        return " ".join([head, "It is a question, not a complaint (%s): %s" % (RULE["not a complaint"], judged["about"]), about,
                         "It goes to %s, with no category and no time limit." % who["policy_servicing"]])
    why = RULE["regulator or lawyer"] if judged["regulator"] else RULE["who decides"]
    return " ".join([head, judged["about"], about, "Category %s %s." % (judged["category_id"], categories[judged["category_id"]]["name"]),
                     _plain(dates["acknowledgement"]["sentence"]), _plain(dates["final_response"]["sentence"]),
                     "".join(s + ". " for s in special_rules(complaint, judged)) + ("" if rules else "No special rule applies. ")
                     + "It goes to %s (%s)." % (who[route], why)])


def save_body(complaint, procedure, answer, asked_for=""):
    """The body of save_complaint_response. The save takes no date: the system stores its own with the draft."""
    complaint, procedure = _loaded(complaint), _loaded(procedure)
    checked_reads(complaint, procedure, asked_for)
    judged = check_answer(complaint, procedure, answer)
    rules, route, linked = routing(complaint, judged)
    return {"is_a_complaint": "yes" if judged["is_complaint"] else "no", "category_id": judged["category_id"], "rules_that_apply": rules,
            "route_to": route, "linked_complaint_id": linked, "draft_response": letter(complaint, judged),
            "log_entry": log_entry(complaint, procedure, judged), "drafted_by": AUTHOR}


def claim_cell(k):
    """What the record shows on one claim, on one line."""
    d = k.get("decision")
    decision = "no decision recorded" if not d else "decision: %s by %s%s on %s, reason: %s%s" % (
        _words(d.get("decision")), d.get("decided_by"), ", %s," % d["role"] if d.get("role") else "", long_date(d["decided_on"]),
        _plain(d.get("reason")).rstrip("."), ", clause %s" % d["clause"] if d.get("clause") else "")
    notes = "; ".join("note of %s: %s" % (long_date(n["date"]), _plain(n.get("text")).rstrip(".")) for n in k.get("notes") or []) or "no notes"
    return "; ".join(["%s: %s" % (k.get("claim_is_for"), _plain(k.get("description")).rstrip(".")), "date of loss %s" % long_date(k["date_of_loss"]),
                      "reported %s" % long_date(k["date_reported"]), "status %s" % _words(k.get("status")),
                      "handling team: %s" % (k.get("handling_team") or "none named"), decision, notes,
                      "letters sent: %s" % k.get("letters_sent"), "paid %s" % usd(k.get("paid") or 0)])


def render_reply(complaint, procedure, answer, saved):
    """The reply in the chat form's shape. Every date is the system's, and the letter is the letter that was saved."""
    complaint, procedure, saved = _loaded(complaint), _loaded(procedure), _loaded(saved)
    complaint_id = checked_reads(complaint, procedure)
    judged = check_answer(complaint, procedure, answer)
    body = save_body(complaint, procedure, answer)
    categories, _, who = procedure_parts(procedure)
    rules, route, linked = routing(complaint, judged)
    dates, care, claim = complaint["deadlines"], complaint["customer_care_record"], named_claim(complaint)
    ack, final = dates["acknowledgement"], dates["final_response"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The conduct system did not say that the draft for complaint %s was saved. No reply was written." % complaint_id)
    stored = draft.get("dates_worked_out_by_the_system")
    right_dates = stored is None if not judged["is_complaint"] else isinstance(stored, dict) and \
        [stored.get(k) for k in ("acknowledgement_due_on", "acknowledgement_status", "final_response_rule", "final_response_due_on")] == \
        [ack["due_on"], ack["status"], final["rule_id"], final["due_on"]]
    if [draft.get(k) or "" for k in ("is_a_complaint", "category_id", "route_to", "linked_complaint_id", "draft_response", "log_entry")] != \
            [body[k] for k in ("is_a_complaint", "category_id", "route_to", "linked_complaint_id", "draft_response", "log_entry")] or \
            draft.get("rules_that_apply") != rules or not right_dates:
        raise SystemExit("The saved draft for complaint %s, version %s, does not hold the letter, the log entry and the dates that were checked. "
                         "No reply was written. Read the drafts on the complaint before relying on any of them." % (complaint_id, draft["version"]))

    policy = complaint.get("policy")
    policy_cell = "no policy on the record" if not policy else "%s, %s, holder %s, %s. %s" % (
        policy["policy_id"], _words(policy.get("product")), policy.get("holder"), _words(policy.get("status")),
        (policy.get("cover_on_the_day_received") or {}).get("reason", ""))
    claims = [("Claim %s" % k["claim_id"], "-", claim_cell(k), "noted",
               "the complaint names this claim" if k.get("this_complaint_names_it") else "the complaint does not name this claim")
              for k in complaint.get("claims_on_the_policy") or []] or [("Claims on the policy", "-", "none on record", "noted", "-")]
    first = "%s: %s, %s, received %s, policy %s%s." % (complaint_id, complaint["customer"], complaint["channel"], long_date(complaint["received"]),
                                                      complaint.get("policy_id") or "not on the record", ", claim %s" % claim["claim_id"] if claim else "")
    if not judged["is_complaint"]:
        no_rule = RULE["not a complaint"]
        summary = [first, "A question, not a complaint (%s). %s" % (no_rule, judged["about"]), "No time limit applies: the item is not a complaint.",
                   "It goes to %s (%s)." % (who[route], no_rule), "To do: the policy servicing team answers the question. This draft answers none."]
        rows = [("Complaint or question", no_rule, "A question, not a complaint: %s" % judged["about"], "applies", "-"),
                ("Category", "-", "none: not a complaint", "does not apply", "-"),
                ("Time limits", "%s; %s" % (RULE["acknowledgement"], RULE["final response"]), "no time limit applies: the item is not a complaint", "does not apply", "-"),
                ("Policy", "-", policy_cell, "noted", "-")] + claims + [
                ("Who handles it", no_rule, who[route], "noted", "A question goes to the policy servicing team, who answer it"),
                ("Log entry", "-", body["log_entry"], "noted", "-")]
        proposal = "Proposal: for the policy servicing team: %s is a question, not a complaint" % complaint_id
    else:
        mark, word = ACKNOWLEDGEMENT[ack["status"]]
        word = word % long_date(ack["due_on"]) if "%s" in word else word
        role = "senior complaints officer" if judged["regulator"] else "complaints officer"
        why = RULE["regulator or lawyer"] if judged["regulator"] else RULE["who decides"]
        late = " by %d working day%s" % (ack["working_days_late"], "" if ack["working_days_late"] == 1 else "s") \
            if mark == "late" and isinstance(ack.get("working_days_late"), int) else ""
        made = " on %s" % long_date(ack["acknowledged_on"]) if ack.get("acknowledged_on") else ""
        state = {"met": "made%s" % made, "met_late": "made late%s,%s" % (made, late), "not_yet_due": "not yet due",
                 "due_today": "due today and not late", "late": "late%s" % late}[ack["status"]]
        special = special_rules(complaint, judged)
        summary = [first, "A complaint: %s %s. %s" % (judged["category_id"], categories[judged["category_id"]]["name"], judged["about"]),
                   "Acknowledgement due %s: %s. Final response due %s under %s." % (long_date(ack["due_on"]), state, long_date(final["due_on"]), final["rule_id"]),
                   "It goes to %s (%s). %s" % (who[route], why, "".join(s + ". " for s in special).strip() or "No special rule applies."),
                   "To decide: the %s decides whether the complaint is upheld or rejected, writes that sentence into the response and sends it. "
                   "The draft leaves that sentence out." % role]
        holidays = "; ".join("%s, %s" % (h["name"], long_date(h["date"])) for h in dates["public_holidays_in_the_count"]) or "-"
        vulnerable = "Marked vulnerable. %s Recorded on %s%s. Preferred contact: %s." % (
            _sentence(care["reason"]), long_date(care["recorded_on"]), " by %s" % care["recorded_by"] if care.get("recorded_by") else "",
            care["preferred_contact"]) if care["vulnerable"] else care.get("note") or "The customer care record holds no mark for this customer."
        before = "; ".join("%s, received %s, %s%s. Matter: %s Outcome recorded: %s %s" % (
            e["complaint_id"], long_date(e["received"]), "closed %s, " % long_date(e["closed"]["closed_on"]) if (e.get("closed") or {}).get("closed_on") else "",
            (e.get("closed") or {}).get("category_id") or "no category", _sentence((e.get("closed") or {}).get("matter") or "not recorded"),
            _sentence((e.get("closed") or {}).get("outcome_recorded") or "none"),
            "This is %s." % (MATTERS[0] if judged["earlier"][e["complaint_id"]] else MATTERS[1])) for e in earlier_complaints(complaint))
        gap = "The records read do not show whether %s. The complaints officer finds out." % judged["not_shown"] if judged["not_shown"] else "-"
        handles = ["A complaints officer decides and sends" if not judged["regulator"] else "The complaint mentions a regulator, a lawyer or legal action"]
        handles += ["the complaint goes to the officer on the day it is logged", "contact by %s" % care["preferred_contact"]] if care["vulnerable"] else []
        rows = [("Complaint or question", RULE["not a complaint"], 'A complaint. The customer\'s words: "%s"' % judged["quote"], "does not apply", "-"),
                ("Category", judged["category_id"], "%s: %s" % (categories[judged["category_id"]]["name"], judged["about"]), "noted", gap),
                ("Acknowledgement", ack["rule_id"], ack["sentence"], mark, holidays),
                ("Final response", final["rule_id"], final["sentence"], FINAL_RESPONSE[final["status"]], "-"),
                ("Customer marked vulnerable", RULE["vulnerable customer"], vulnerable, "applies" if care["vulnerable"] else "does not apply", "-"),
                ("Regulator or lawyer mentioned", RULE["regulator or lawyer"],
                 'The customer\'s words: "%s"' % judged["regulator_quote"] if judged["regulator"] else "The complaint mentions no regulator, lawyer or legal action.",
                 "applies" if judged["regulator"] else "does not apply", "-"),
                ("Repeat complaint", RULE["repeat complaint"], before or "No earlier complaint by this customer is on record.",
                 "applies" if linked else "does not apply", "linked to %s" % linked if linked else ("not linked: a different matter" if before else "-")),
                ("Policy", "-", policy_cell, "noted", "-")] + claims + [
                ("Who handles it", why, who[route], "noted", "; ".join(handles)),
                ("Log entry", "-", body["log_entry"], "noted", "-")]
        proposal = "Proposal: for the %s: %s, %s, acknowledgement %s, final response due %s%s" % (
            role, complaint_id, judged["category_id"], word, long_date(final["due_on"]), ", linked to %s" % linked if linked else "")

    out = ["Summary"] + summary + ["Saved: the draft response and the log entry were saved as version %s." % draft["version"],
                                   "", "Draft complaint response. For the complaints officer. Not issued.", "",
                                   "| # | Point | Rule | What the record shows | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in (n,) + row) + " |" for n, row in enumerate(rows, start=1)]
    out += ["", "Draft response. Not sent.", body["draft_response"], "", proposal]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py complaint.json procedure.json answer.json   prints the body of the save
    # python step.py "a message that names CMP-7108"             prints the complaint id
    if len(sys.argv) == 4:
        print(json.dumps(save_body(*[json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]), indent=1))
    else:
        print(find_complaint_id(" ".join(sys.argv[1:])))
