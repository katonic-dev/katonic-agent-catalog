"""Churn Prediction, the code steps of the workflow. Plain Python, standard library only.

The operator's customer system does every measure of this job. One read of a segment gives each line on which one leaving
measure or more is met, as a whole case and in the order of the lines' ids: the line with its status history, the
customer with whether marketing contact is allowed, the account with its notes, the contacts of the last 90 days, the six
measures each with its value, threshold and sentence, and the facts an approved offer turns on. The catalogue's one read
gives the approved offers with their conditions as facts and the one rule of the list. What neither system does is read
a note against the customer record: whether a note or a contact says the customer asked not to be sent offers. That is
the one judgement of this job, and the model step gives it. Code applies every other rule: a fall of usage across a
suspension, a customer who may not be contacted, a customer the customer record says is recorded as vulnerable, the
conditions of each offer and the rule of the list. Code writes every row, the summary, the body of the save and the
reply, and chooses the proposal by a fixed rule. The marker recorded as vulnerable is the operator's own record: code
places it from the read, it is never sent to the model, and no model answer can add it or take it away.

find_segment(message)                               what the run asks for: the segment, one line or none, and the day
checked_read(listing, asked)                        the read of the subscribers, or a stop
checked_offers(offers)                              the read of the approved offers, or a stop
prepare(listing, offers, asked)                     the question for the model: the lines it reads, with their notes
check_answer(listing, offers, answer, asked)        the model's answer held to what was read, or a stop
save_body(listing, offers, judged, asked)           the body of save_retention_list
render_reply(listing, offers, judged, saved, asked) the reply, in the shape the agent's instructions set

listing is what list_subscribers_with_leaving_signs returns, called with the arguments find_segment gives; asked is what
find_segment gives, as JSON text or as a dict; offers is what list_approved_retention_offers returns, answer the model's
JSON and saved what save_retention_list returns. With a line's id the read holds that one line as the list gives it, and
every function below writes its row by the same rules as for the whole segment. A function that cannot go on stops with
plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re

SEGMENT_WORD = r"\b(consumers?|business(?:es)?)\b"
LINE_ID = r"\bLIN-\d+\b"
DATE = r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}\b"
DAY_ASKED = r",\s*for\s+(?!line\b)([^,.]*)"
ASKS_FOR = r"\bretention\b"
OFFERED, NO_CONTACT, NO_FIT, NOT_A_SIGN, DISAGREE = "offer proposed", "no contact", "no offer fits", "not a sign", "disagree"
VULNERABLE = "recorded as vulnerable"
ASKED, SILENT = "asked not to be sent offers", "says nothing against offers"
ANSWER_MARKS = (ASKED, SILENT)
NO_OFFER = "-"
SETTLE_FIRST = "settle the records that disagree before any contact"
DECIDE_OFFERS = "decide on the offers proposed, line by line"
DECIDE_NO_FIT = "decide what to do for the lines no approved offer fits"
DECIDE_VULNERABLE = "decide with the operator's procedure for vulnerable customers whether any contact is made"
NOTHING_TO_OFFER = "nothing to offer: each line is barred from marketing contact or its measure is not read as a sign"
AUTHOR = "Churn Prediction (workflow form)"
RULE = "the offer with the lowest number is proposed"
DECIDES = ("The retention team decides who is contacted and with what. A measure that is met is a sign, not a forecast. "
           "No customer was contacted and no offer was sent.")
NO_FIT_SENTENCE = "No approved offer's conditions are met. The retention team decides."
NOT_ALLOWED = "Marketing contact is not allowed, so no offer is proposed."
VULNERABLE_SENTENCE = ("The customer is recorded as vulnerable, so no offer is proposed. The retention team decides with the "
                       "operator's procedure for vulnerable customers whether any contact is made.")
SUSPENDED = ("The usage fell while the line was suspended, so the measure is not read as a sign of leaving. "
             "No offer is proposed.")
DISAGREE_SENTENCE = "The two records disagree and neither is chosen. No offer is proposed until a person settles it."
HEADING = "Draft retention list. For the retention team. Not issued."
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was saved."
EMPTY = "No retention list was written and nothing was saved."
NO_ENTRY = "No retention entry was written and nothing was saved."
NOT_HELD = "The customer system holds no line with the id %s. Nothing else was read and nothing was saved."
USAGE_DOWN = "CH-1"
SPAN = r"\(([A-Z][a-z]{2}) (\d{4}) to ([A-Z][a-z]{2}) (\d{4})\)"
ON_OFFERS = r"offer|contact|marketing"
READ_KEYS = ("segment", "count", "items", "sentence", "lines_measured", "day", "list_held_for_the_day")
ITEM_KEYS = ("line", "customer", "account", "contacts_of_the_last_90_days", "added_by_the_operator")
FACT_KEYS = ("line_kind", "plan_id", "unpaid_balance", "account_has_an_unpaid_balance", "tenure_months", "marketing_contact",
             "sentence")
MARKER_KEYS = ("recorded_as_vulnerable", "sentence")
CONDITION_KEYS = ("plan_kinds", "plan_ids", "leaving_measures_any_of", "account_has_no_unpaid_balance", "least_tenure_months")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _quoted(text):
    """Words of a record between quotation marks, closed as a sentence: "She asked." or "the words"."""
    text = _plain(text)
    return '"%s"' % text if text[-1:] in ".!?" else '"%s".' % text


def _date(iso):
    """2026-11-05 as 5 Nov 2026."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def _figure(value):
    """A measure's value as the system gives it: 40.0 stays 40.0, 47 stays 47."""
    return "%.1f" % value if isinstance(value, float) else _plain(value)


def _usd(amount):
    return "USD {:,.2f}".format(float(amount))


def _months(count):
    return "1 month" if count == 1 else "%s months" % count


def _number(offer_id):
    return int(str(offer_id).split("-")[-1])


def _iso(text):
    """A day written as 2026-11-28 or as 28 Nov 2026, as 2026-11-28. Anything else as it is."""
    text = _plain(text).replace(",", "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    parts = text.rstrip(".").split()
    if len(parts) == 3 and parts[0].isdigit() and parts[2].isdigit():
        month = [i + 1 for i, m in enumerate(MONTHS) if parts[1].lower().startswith(m.lower())]
        if month:
            return "%s-%02d-%02d" % (parts[2], month[0], int(parts[0]))
    return text


def form_words(message):
    """The words of the form's fields where the run was started from the form and not from a typed message. The Work Room
    gives the form as JSON text, such as {"preset": null, "segment": "consumer", "line_id": "", "day": "", "sources": []}:
    only a field that holds text or a number is a word of the form. None for a typed message."""
    text = " ".join(str(message or "").split())
    if not text.startswith("{"):
        return None
    try:
        form, end = json.JSONDecoder().raw_decode(text)
    except ValueError:
        return None
    if not isinstance(form, dict):
        return None
    values = [str(v) for v in form.values() if isinstance(v, (str, int, float)) and not isinstance(v, bool)] + [text[end:]]
    return " ".join(" ".join(values).split())


def find_segment(message):
    """What the run asks for: the segment, consumer or business; one line by its id, or none for the whole segment; and the
    day of the list, or none for the operator's own date. The answer is the arguments of the read: {"segment": ...,
    "line_id": ..., "day": ...}. With a line named, the segment is not needed: the read gives the line's own. With no line,
    a message that names no segment stops with the two sentences the instructions set, and one that names both stops too.
    A message that names two lines, gives a day that cannot be read, or does not ask for the retention list, stops before
    any read."""
    words = form_words(message)
    text = words if words is not None else " ".join(str(message or "").split())
    if words is None and not re.search(ASKS_FOR, text, re.I):
        raise SystemExit("The message does not ask for the retention list. This workflow prepares the draft retention list for "
                         "the retention team and nothing else: it contacts no customer, sends no offer and changes no record. %s"
                         % NOTHING_READ)
    named = []
    for found in re.findall(LINE_ID, text, re.I):
        if found.upper() not in named:
            named.append(found.upper())
    if len(named) > 1:
        raise SystemExit("The message must name one line, or none for the whole segment, and it names %s. %s"
                         % (" and ".join(named), NOTHING_READ))
    found = sorted({"business" if w.lower().startswith("business") else "consumer" for w in re.findall(SEGMENT_WORD, text, re.I)})
    if not named and not found:
        raise SystemExit("Please name the segment the retention list is for, consumer or business. %s" % NOTHING_READ)
    if not named and len(found) > 1:
        raise SystemExit("The message must name one segment, consumer or business, and it names both. %s" % NOTHING_READ)
    day = re.search(DATE, text)
    given = re.search(DAY_ASKED, text, re.I)
    if not day and given and given.group(1).strip(" .?!"):
        raise SystemExit("The day the message gives, %s, could not be read as a date. %s" % (given.group(1).strip(" .?!"), NOTHING_READ))
    return {"segment": found[0] if len(found) == 1 else "", "line_id": named[0] if named else "",
            "day": _iso(day.group(0)) if day else ""}


def _asked(asked):
    """What find_segment gave, as a dict: {"segment": ..., "line_id": ..., "day": ...}. Nothing given asks for no segment,
    no line and the operator's own date."""
    asked = _loaded(asked) if asked else {}
    return {"segment": _plain((asked or {}).get("segment")).lower(), "line_id": _plain((asked or {}).get("line_id")).upper(),
            "day": _plain((asked or {}).get("day"))}


def _later_period(measure):
    """The later of the two periods the system's sentence on usage names, as the first and last day: ("2026-08-01", "2026-10-31")."""
    spans = re.findall(SPAN, measure["sentence"])
    if len(spans) != 2 or spans[1][0] not in MONTHS or spans[1][2] not in MONTHS:
        return None
    first, year, last, until = spans[1]
    return ("%s-%02d-01" % (year, MONTHS.index(first) + 1), "%s-%02d-31" % (until, MONTHS.index(last) + 1))


def checked_read(listing, asked=None):
    """The read of the subscribers as a Python value, or a stop. A line the system does not hold, a day the system holds no
    list for, a segment's list that holds no line, and one line that is not on its list, each stop with the sentences the
    instructions set. Otherwise the read must be what was asked for, hold every part the list is written from, keep the
    order of the lines' ids and agree with itself."""
    listing, asked = _loaded(listing), _asked(asked)
    if isinstance(listing, dict) and "items" not in listing and asked["line_id"] and "holds no line" in _plain(listing.get("detail")):
        raise SystemExit(NOT_HELD % asked["line_id"])
    if not isinstance(listing, dict) or not isinstance(listing.get("items"), list):
        raise SystemExit("The subscribers of the segment were not read. %s" % NOTHING)
    missing = [key for key in READ_KEYS if key not in listing]
    if missing:
        raise SystemExit("The read of the subscribers does not hold %s, so the list cannot be written from it. %s"
                         % (", ".join(missing), NOTHING))
    segment = _plain(listing["segment"]).lower()
    if asked["day"] and _iso(asked["day"]) != listing["day"]:
        raise SystemExit("The message asks for the list of %s and the list read is of %s. %s"
                         % (asked["day"], _plain(listing.get("day_written_out")) or listing["day"], NOTHING))
    if _plain(listing.get("asked_for")).upper() != asked["line_id"]:
        raise SystemExit("The message asks for %s and the list read is for %s. %s"
                         % (asked["line_id"] or "the whole segment", _plain(listing.get("asked_for")) or "the whole segment", NOTHING))
    if not asked["line_id"] and asked["segment"] and segment != asked["segment"]:
        raise SystemExit("The message names the %s segment and the list read is of %s. %s" % (asked["segment"], segment or "no segment", NOTHING))
    items = listing["items"]
    if listing["list_held_for_the_day"] is not True:
        raise SystemExit("%s %s" % (_sentence(listing["sentence"]), EMPTY))
    if not items:
        raise SystemExit("%s %s" % (_sentence(listing["sentence"]), NO_ENTRY if asked["line_id"] else EMPTY))
    if listing["count"] != len(items):
        raise SystemExit("The read of the %s list gives %s lines and lists %d. %s" % (segment, listing["count"], len(items), NOTHING))
    faults, ids = [], []
    for n, item in enumerate(items, start=1):
        lacks = [key for key in ITEM_KEYS if key not in item] if isinstance(item, dict) else list(ITEM_KEYS)
        if lacks:
            faults.append("item %d of the list does not hold %s" % (n, ", ".join(lacks)))
            continue
        lid = item["line"].get("id")
        ids.append(lid)
        if not re.fullmatch(r"LIN-\d{4}", str(lid)):
            faults.append("%s is not the id of a line" % lid)
            continue
        added = item["added_by_the_operator"]
        measures = added.get("measures") or []
        facts = added.get("facts_an_offer_turns_on") or {}
        if not measures or any(not _plain(m.get("sentence")) or not m.get("id") or "met" not in m for m in measures):
            faults.append("a measure of %s has no id, no sentence or no standing" % lid)
            continue
        met = [m["id"] for m in measures if m["met"]]
        if not met or met != added.get("measures_met"):
            faults.append("the measures met on %s are not the measures the list gives as met" % lid)
        lacks = [key for key in FACT_KEYS if key not in facts]
        if lacks:
            faults.append("the facts of %s do not hold %s" % (lid, ", ".join(lacks)))
        elif (facts["marketing_contact"] == "allowed") is not bool(item["customer"].get("marketing_contact")):
            faults.append("the facts of %s and its customer record say different things on marketing contact" % lid)
        marker = item["customer"].get("vulnerable")
        if not isinstance(marker, dict) or any(key not in marker for key in MARKER_KEYS)                 or not isinstance(marker["recorded_as_vulnerable"], bool) or not _plain(marker["sentence"]):
            faults.append("the customer record of %s does not say whether the customer is recorded as vulnerable" % lid)
        if any(m["id"] == USAGE_DOWN and m["met"] and _later_period(m) is None for m in measures):
            faults.append("the sentence on %s of %s does not name its two periods" % (USAGE_DOWN, lid))
    if len(set(ids)) != len(ids):
        faults.append("a line is listed twice")
    if not faults and ids != sorted(ids):
        faults.append("the lines are not in the order of their ids")
    if asked["line_id"] and ids != [asked["line_id"]]:
        faults.append("the read for %s holds %s" % (asked["line_id"], ", ".join(str(i) for i in ids) or "no line"))
    if faults:
        raise SystemExit("The read of the %s list cannot be used: %s. %s" % (segment, "; ".join(faults), NOTHING))
    return listing


def checked_offers(offers):
    """The read of the approved offers as a Python value, or a stop. Every offer gives its id, its name and its conditions as
    facts, and the rule of the list is the one this workflow applies: the lowest number is proposed."""
    offers = _loaded(offers)
    if not isinstance(offers, dict) or not isinstance(offers.get("items"), list) or not offers["items"]:
        raise SystemExit("The approved retention offers were not read. %s" % NOTHING)
    faults, ids = [], []
    for n, offer in enumerate(offers["items"], start=1):
        oid = (offer or {}).get("id")
        ids.append(oid)
        if not re.fullmatch(r"OFR-\d+", str(oid)) or not _plain((offer or {}).get("name")):
            faults.append("offer %d of the list has no id or no name" % n)
            continue
        lacks = [key for key in CONDITION_KEYS if key not in (offer.get("conditions") or {})]
        if lacks:
            faults.append("the conditions of %s do not hold %s" % (oid, ", ".join(lacks)))
    if len(set(ids)) != len(ids):
        faults.append("an offer is listed twice")
    if RULE not in _plain(offers.get("rule_of_the_list")):
        faults.append('the rule of the list is not "%s"' % RULE)
    if faults:
        raise SystemExit("The approved retention offers cannot be used: %s. %s" % ("; ".join(faults), NOTHING))
    return offers


def _records(item):
    """The notes of a line that a reader sets beside the customer record: the account's notes and the contacts of the last
    90 days, each under an id. A note of the account has none of its own, so it is named by the account and its place."""
    out = {}
    for n, note in enumerate(item["account"].get("notes") or [], start=1):
        out["%s note %d" % (item["account"]["id"], n)] = {"date": note.get("date"), "written_by": note.get("author_role"),
                                                         "text": note.get("text") or "", "kind": "note"}
    for contact in item["contacts_of_the_last_90_days"]:
        out[contact["id"]] = {"date": contact.get("date"), "written_by": contact.get("author_role"),
                              "text": contact.get("note") or "", "kind": "contact"}
    return out


def _suspension(item):
    """The suspension that covers part or all of the later period of a fall of usage that is met, with the note of the
    account written on the day it began, or None. A suspended line carries no usage, so the fall says nothing."""
    usage = [m for m in item["added_by_the_operator"]["measures"] if m["id"] == USAGE_DOWN and m["met"]]
    if not usage:
        return None
    start, end = _later_period(usage[0])
    for entry in item["line"].get("status_history") or []:
        began, ended = str(entry.get("from") or "")[:10], str(entry.get("to") or "")[:10]
        if entry.get("status") == "suspended" and began and began <= end and (not ended or ended >= start):
            note = next((x for x in item["account"].get("notes") or [] if str(x.get("date"))[:10] == began), None)
            return {"entry": entry, "note": note}
    return None


def _left(item):
    """The measures met on the line that a suspension does not explain."""
    explained = {USAGE_DOWN} if _suspension(item) else set()
    return [m for m in item["added_by_the_operator"]["measures"] if m["met"] and m["id"] not in explained]


def _vulnerable(item):
    """True when the customer record says the customer is recorded as vulnerable. The read gives it: nothing else does."""
    return (item["customer"].get("vulnerable") or {}).get("recorded_as_vulnerable") is True


def _to_read(item):
    """True when a reader has something to set beside the customer record: contact is allowed, the customer is not recorded
    as vulnerable, a measure met is left once a suspension is set aside, and the line has a note or a contact."""
    return (bool(item["customer"].get("marketing_contact")) and not _vulnerable(item) and bool(_left(item))
            and bool(_records(item)))


def prepare(listing, offers, asked=None):
    """The question for the model: each line whose customer record allows marketing contact and does not record the customer
    as vulnerable, with a measure met that is a sign, and with a note or a contact, given with the account's notes and the
    contacts. The rest is marked by code. The marker recorded as vulnerable is not sent."""
    listing = checked_read(listing, asked)
    checked_offers(offers)
    out = []
    for item in listing["items"]:
        if not _to_read(item):
            continue
        out.append({"line": item["line"]["id"],
                    "customer_record": "The customer record of %s says marketing contact is allowed." % item["customer"]["id"],
                    "records": [{"record": rid, "date": _date(r["date"]), "written_by": r["written_by"], "text": r["text"]}
                                for rid, r in _records(item).items()]})
    return {"segment": _plain(listing["segment"]), "lines": out}


def check_answer(listing, offers, answer, asked=None):
    """The model's answer held to what was read. Every line the question gave is judged once, with one of the two marks.
    asked not to be sent offers names one record of that line and quotes its words letter for letter, and the words speak
    of offers or contact. says nothing against offers quotes nothing. Any fault stops the run before the save."""
    listing = checked_read(listing, asked)
    checked_offers(offers)
    answer = _loaded(answer)
    asked = {item["line"]["id"]: item for item in listing["items"] if _to_read(item)}
    if not isinstance(answer, dict) or not isinstance(answer.get("lines"), list):
        raise SystemExit("The model's answer holds no list of lines. %s" % NOTHING)
    judged, faults = {}, []
    for entry in answer["lines"]:
        lid = _plain((entry or {}).get("line")).upper()
        mark = _plain((entry or {}).get("mark")).lower()
        record = _plain((entry or {}).get("record"))
        quote = str((entry or {}).get("quote") or "").strip()
        if lid not in asked:
            faults.append("the answer judges %s, which it was not asked about" % (lid or "an entry with no id"))
            continue
        if lid in judged:
            faults.append("the answer judges %s twice" % lid)
            continue
        records = _records(asked[lid])
        if mark not in ANSWER_MARKS:
            faults.append('the mark of %s, "%s", is not one of: %s' % (lid, mark, ", ".join(ANSWER_MARKS)))
        elif record and record not in records:
            faults.append("%s is not a note or a contact of %s" % (record, lid))
        elif quote and (len(quote) > 300 or quote not in records.get(record, {}).get("text", "")):
            faults.append("the quote given for %s is not in the text of %s letter for letter" % (lid, record or "a record it names"))
        elif mark == ASKED and not (record and quote):
            faults.append("%s is marked %s and quotes no record" % (lid, ASKED))
        elif mark == ASKED and not re.search(ON_OFFERS, quote, re.I):
            faults.append("the words quoted for %s say nothing of offers or contact" % lid)
        elif mark == SILENT and (record or quote):
            faults.append("%s is marked %s and still quotes a record" % (lid, SILENT))
        else:
            judged[lid] = {"mark": mark, "record": record, "quote": quote}
    left = [lid for lid in asked if lid not in judged]
    if left and not faults:
        faults.append("the answer leaves out %s" % ", ".join(left))
    if faults:
        raise SystemExit("The model's answer was not used: %s. %s" % ("; ".join(faults), NOTHING))
    for item in listing["items"]:
        judged.setdefault(item["line"]["id"], {"mark": SILENT, "record": "", "quote": ""})
    return judged


def _offers_for(item, offers, left):
    """The approved offers whose every condition is met, lowest number first, and one sentence for each near offer: its
    plan and its measures fit, and another condition is not met."""
    facts = item["added_by_the_operator"]["facts_an_offer_turns_on"]
    met = {m["id"] for m in left}
    fit, near = [], []
    for offer in sorted(offers["items"], key=lambda o: _number(o["id"])):
        c = offer["conditions"]
        plan = facts["line_kind"] in c["plan_kinds"] and facts["plan_id"] in c["plan_ids"]
        measure = not c["leaving_measures_any_of"] or bool(met & set(c["leaving_measures_any_of"]))
        unmet = []
        if c["account_has_no_unpaid_balance"] and facts["account_has_an_unpaid_balance"]:
            unmet.append("it asks for an account with no unpaid balance, and the account has an unpaid balance of %s"
                         % _usd(facts["unpaid_balance"]))
        least = c["least_tenure_months"]
        if least is not None and (facts["tenure_months"] is None or facts["tenure_months"] < least):
            unmet.append("it asks for a tenure of %d months or more, and the tenure is %s" % (least, _months(facts["tenure_months"])))
        if plan and measure and not unmet:
            fit.append(offer)
        elif plan and measure:
            near.append("%s does not fit: %s." % (offer["id"], "; ".join(unmet)))
    return fit, near


def _named(offer):
    return "%s %s" % (offer["id"], _plain(offer["name"]))


def _row(item, offers, judged):
    """One row of the list: the subscriber, the measures met, the reason, the offer proposed and the mark, by the readings
    of the instructions in their order. A customer the customer record says is recorded as vulnerable is marked so before
    any other reading, with no offer: the system's sentence on the marker and what follows from it stand in the reason."""
    lid = item["line"]["id"]
    added = item["added_by_the_operator"]
    met = [m for m in added["measures"] if m["met"]]
    left = _left(item)
    held = _suspension(item)
    reason = [_sentence(m["sentence"]) for m in met] + [_sentence(added["facts_an_offer_turns_on"]["sentence"])]
    offer, also = NO_OFFER, []
    if _vulnerable(item):
        held, left = None, []
    if held:
        e = held["entry"]
        span = "from %s to %s" % (_date(e["from"]), _date(e["to"])) if e.get("to") else "from %s, with no end recorded" % _date(e["from"])
        reason.append("Status history: %s %s, %s." % (_plain(e.get("status")), span, _plain(e.get("reason")).rstrip(".")))
        if held["note"]:
            n = held["note"]
            reason.append("Note of %s by the %s: %s" % (_date(n["date"]), _plain(n.get("author_role")), _quoted(n.get("text"))))
    if _vulnerable(item):
        mark = VULNERABLE
        reason += [_sentence(item["customer"]["vulnerable"]["sentence"]), VULNERABLE_SENTENCE]
    elif not left:
        mark = NOT_A_SIGN
        reason.append(SUSPENDED)
    else:
        if held:
            reason.append("The usage fell while the line was suspended, so %s is not read as a sign of leaving. The line is read by "
                          "the measures that are left: %s." % (USAGE_DOWN, ", ".join(m["id"] for m in left)))
        j = judged[lid]
        if not item["customer"].get("marketing_contact"):
            mark = NO_CONTACT
            reason.append(NOT_ALLOWED)
        elif j["mark"] == ASKED:
            mark = DISAGREE
            r = _records(item)[j["record"]]
            who = ("Contact %s" % j["record"]) if r["kind"] == "contact" else ("Note of the account %s" % item["account"]["id"])
            reason += ["Customer record %s: marketing contact is allowed." % item["customer"]["id"],
                       "%s of %s by the %s: %s" % (who, _date(r["date"]), _plain(r["written_by"]), _quoted(r["text"])),
                       DISAGREE_SENTENCE]
        else:
            fit, near = _offers_for(item, offers, left)
            if len(fit) == 1:
                mark, offer = OFFERED, fit[0]
                reason.append("Offer that fits: %s." % _named(fit[0]))
            elif fit:
                mark, offer, also = OFFERED, fit[0], fit[1:]
                reason += ["Offers that fit: %s." % " and ".join(o["id"] for o in fit), _sentence(offers["rule_of_the_list"]),
                           "Also fitting: %s." % "; ".join(_named(o) for o in also)]
            else:
                mark = NO_FIT
                reason.append(NO_FIT_SENTENCE)
            reason += near
    return {"line": lid, "subscriber": "%s, %s" % (lid, item["customer"]["id"]),
            "measures": "; ".join("%s %s: %s against %s" % (m["id"], _plain(m["name"]), _figure(m["value"]), _plain(m["threshold"]))
                                  for m in met),
            "reason": " ".join(_plain(x) for x in reason), "offer": NO_OFFER if offer == NO_OFFER else offer["id"],
            "offer_named": NO_OFFER if offer == NO_OFFER else _named(offer), "also": [o["id"] for o in also], "mark": mark}


def table_rows(listing, offers, judged):
    return [_row(item, offers, judged) for item in listing["items"]]


def proposal(rows):
    """The next step for the retention team, from the marks of the rows, the first of these that holds: a row marked
    disagree; a row marked offer proposed; a row marked no offer fits; a row marked recorded as vulnerable; otherwise
    nothing to offer."""
    marks = {r["mark"] for r in rows}
    if DISAGREE in marks:
        return SETTLE_FIRST
    if OFFERED in marks:
        return DECIDE_OFFERS
    if NO_FIT in marks:
        return DECIDE_NO_FIT
    if VULNERABLE in marks:
        return DECIDE_VULNERABLE
    return NOTHING_TO_OFFER


def summary_lines(listing, rows, asked=None):
    """The lines under the heading Summary, without the line that says whether the draft was saved. For one line: the line
    with its customer and the system's sentence on it, then the offer proposed or the mark."""
    if _asked(asked)["line_id"]:
        item, row = listing["items"][0], rows[0]
        said = ("Offer proposed: %s" % row["offer_named"]) if row["mark"] == OFFERED else ("No offer proposed: %s" % row["mark"])
        return ["Line %s, %s (%s). %s" % (row["line"], _plain(item["customer"].get("name")), item["customer"]["id"],
                                          _sentence(listing["sentence"])), said, DECIDES]
    proposed = ["%s (%s)" % (r["line"], r["offer"]) for r in rows if r["mark"] == OFFERED]
    other = ["%s (%s)" % (r["line"], r["mark"]) for r in rows if r["mark"] != OFFERED]
    return [_sentence(listing["sentence"]), "Offer proposed: %s" % ("; ".join(proposed) or "none"),
            "No offer proposed: %s" % ("; ".join(other) or "none"), DECIDES]


def save_body(listing, offers, judged, asked=None):
    """The body of save_retention_list: the segment, one entry for each line in the order of the list, the proposal, the
    summary and the author, and for one line its id, so that the system keeps the entry apart from the segment's list. An
    entry with no offer proposed sends a hyphen and no other offer."""
    listing = checked_read(listing, asked)
    offers = checked_offers(offers)
    rows = table_rows(listing, offers, judged)
    entries = [{"line_id": r["line"], "reasons": "%s. %s" % (r["measures"], r["reason"]), "offer": r["offer"],
                "offers_also_fitting": r["also"], "mark": r["mark"]} for r in rows]
    return {"segment": _plain(listing["segment"]), "entries": entries, "proposal": proposal(rows),
            "summary": "\n".join(summary_lines(listing, rows, asked)), "drafted_by": AUTHOR, "line_id": _asked(asked)["line_id"]}


def render_reply(listing, offers, judged, saved, asked=None):
    """The reply in the shape the instructions set. Written only when the system says the draft was applied, the draft it
    holds is the body that was checked, and every line of its list has an entry."""
    listing = checked_read(listing, asked)
    offers = checked_offers(offers)
    saved = _loaded(saved)
    body = save_body(listing, offers, judged, asked)
    draft = (saved or {}).get("draft") or {}
    if not (saved or {}).get("applied"):
        raise SystemExit("The system did not say the retention list was saved: %s %s"
                         % (_plain((saved or {}).get("detail") or "no answer."), NOTHING))
    mine = [(e["line_id"], e["offer"], list(e["offers_also_fitting"]), e["mark"]) for e in body["entries"]]
    kept = [(e.get("line_id"), e.get("offer"), list(e.get("offers_also_fitting") or []), e.get("mark")) for e in draft.get("entries", [])]
    if (kept != mine or draft.get("summary") != body["summary"] or draft.get("proposal") != body["proposal"]
            or _plain(draft.get("line_id")).upper() != body["line_id"]):
        raise SystemExit("The saved retention list is not the one that was checked. Read the saved retention lists before relying on it.")
    if saved.get("lines_of_the_list_with_no_entry") or saved.get("entries_for_lines_not_on_the_list"):
        raise SystemExit("The system says the saved retention list does not match its list: %s Read the saved retention lists "
                         "before relying on it." % _sentence(saved.get("sentence")))
    rows = table_rows(listing, offers, judged)
    out = ["Summary"] + summary_lines(listing, rows, asked)
    if body["line_id"]:
        out.append("Saved: the draft retention entry of %s was saved as version %s, kept apart from the %s segment's retention "
                   "list." % (body["line_id"], draft["version"], body["segment"]))
    else:
        out.append("Saved: the draft retention list was saved as version %s. %s" % (draft["version"], _sentence(saved.get("sentence"))))
    out += ["", HEADING, "", "| # | Subscriber | Measures met | Reason | Offer proposed | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["subscriber"], r["measures"], r["reason"], r["offer_named"], r["mark"])
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
