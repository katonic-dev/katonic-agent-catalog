"""Bill Dispute Investigation, the fixed steps as plain Python: the logic of the four Code steps of workflow/README.md.

Standard library only. Each Code step of the workflow holds the functions it needs from this file, unchanged, and a test next to
the simulated operator (demo-operator/tests/test_workflow_steps_bill_dispute_investigation.py) holds each code-step text to this
file and plays the model's part with right and wrong answers.

The billing system does every sum and every count: the age of the charge, the amount against the limit, the usage check, the
check for a second billing, the time between a usage and the purchase of an add-on, the goodwill credits and the minimum term.
Code takes every mark from those figures and applies the adjustment rules by fixed tests on them. Two things are left to a
model, because they are words: what the customer's own words say against the charge, and whether a contact's note from before
the dispute was opened is about the disputed charge. The model gives a mark from a closed list and the words it rests on.

The customer's marker, which says whether the customer record says the customer is recorded as vulnerable, comes with the
customer in the read of the dispute. It is the operator's own record and carries no reason. Code places it: the first row, the
first line of the summary after the dispute itself, and the words of the proposal. It is never sent to the model, so no answer
of the model can add it or take it away. It changes no amount, no figure, no rule and no finding.
"""
import json
import re

DISPUTE_ID = r"\bDSP-\d{4}\b"
NOTHING = "Nothing was investigated or saved."
AUTHOR = "Bill Dispute Investigation (workflow form)"
QUOTE_LIMIT = 300
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
NOT_TAKEN = "says the usage or the service was not used or not taken"
ADD_ON = "says an add-on covered the charge"
TWICE = "says the charge is billed more than once"
TERM_ENDED = "says the contract or its minimum term had ended"
ELSE = "says something else"
POINT_MARKS = (NOT_TAKEN, ADD_ON, TWICE, TERM_ENDED, ELSE)
POINT_WORDS = {NOT_TAKEN: ("never", "not", "no ", "n't", "nobody", "none"), ADD_ON: ("bought", "buy", "pass", "boost", "add-on", "before"),
               TWICE: ("twice", "two", "double", "more than once", "again"),
               TERM_ENDED: ("contract", "term", "finished", "ended", "over")}
ABOUT_IT, ABOUT_ELSE = "about the disputed charge", "about something else"
CONTACT_MARKS = (ABOUT_IT, ABOUT_ELSE)
SUPPORTS, AGAINST, DISAGREE, LOOK, MISSING, SILENT = ("supports the charge", "does not support the charge", "disagree", "worth a look",
                                                      "missing", "rules silent")
ACCOUNT_HOLDER = "the account holder"
THIRD_PARTY = "third party charge"
EARLY_TERMINATION = "early termination charge"
USAGE_TERM_WORDS = {"roaming data": "roaming in zone", "premium text messages": "premium short number"}
OTHER_USAGE_TERM = "beyond what the plan covers"
RULE_IDS = tuple("ADJ-%d" % n for n in range(1, 9))
RULE_WORDS = {"ADJ-1": "credited in full", "ADJ-2": "credited in part", "ADJ-3": "No credit is due", "ADJ-4": "USD 50.00",
              "ADJ-5": "90 days", "ADJ-6": "Goodwill", "ADJ-7": "covers usage only from", "ADJ-8": "Every outcome is recorded"}
RULE_TITLES = {"ADJ-1": "Credit in full", "ADJ-2": "Credit in part", "ADJ-3": "No credit", "ADJ-6": "Goodwill",
               "ADJ-7": "When an add-on covers usage"}
POINTS = ("What the customer says", "The usage", "The tariff or rating rule", "Any second billing", "The earlier bills", "The contacts",
          "The age of the charge", "The amount against the limit")
FULL = "for billing staff, credit in full supported by the records"
PART = "for billing staff, credit in part supported by the records"
NOT_SUPPORTED = "for billing staff, not supported by the records"
GOODWILL_OPEN = "for billing staff, not supported by the records, goodwill rule open"
SUPERVISOR = "for the billing supervisor, outside the time limit"
NOT_COVERED = "for billing staff, the adjustment rules do not cover it"
VULNERABLE = "recorded as vulnerable"
VULNERABLE_POINT = "Customer record: recorded as vulnerable"
WITH_PROCEDURE = ", with the operator's procedure for vulnerable customers"
VULNERABLE_SENTENCE = "The dispute is handled with the operator's procedure for vulnerable customers."
MARKER_KEYS = ("recorded_as_vulnerable", "sentence")
HEADING = "Draft dispute investigation. For billing staff. Not issued."
DECIDES = "Billing staff decide the dispute and approve any credit. Nothing was credited and nothing was sent to the customer."
DISPUTE_KEYS = ("id", "status", "opened", "raised_by", "customer_says", "account_id", "line_id", "bill_id", "disputed_lines", "outcome",
                "customer", "bill", "usage_records", "tariffs", "rating_rules", "earlier_bills", "contacts", "figures_worked_out_by_billing")
FIGURE_KEYS = ("disputed_amount", "charge_age_days", "amount_against_limit", "usage_check", "duplicate_check", "addon_cover",
               "goodwill_credits_12_months", "minimum_term_and_cease")


# ---------------------------------------------------------------- step 1: the one dispute id in the message

def find_dispute_id(message):
    """The one bill dispute id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(DISPUTE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one bill dispute by its id, for example DSP-4201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


# ---------------------------------------------------------------- helpers

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def _day(iso):
    """A date the system gives as 2026-11-23, written as its own sentences write it: 23 Nov 2026."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def money(amount):
    """An amount the system gave, written as the system's sentences write it: USD 18.40."""
    return "USD {:,.2f}".format(amount)


def _items(value):
    """A list the system gives, or an empty list where it gives words such as no tariff."""
    return value if isinstance(value, list) else []


def _rules_list(rules):
    rules = _loaded(rules)
    return rules.get("items") if isinstance(rules, dict) else rules


def _lines(dispute):
    """The disputed lines of the bill, whole, as the read of the bill gives them."""
    return [ln for ln in dispute["bill"]["appliedCustomerBillingRate"] if ln.get("line") in dispute["disputed_lines"]]


def _behind(ln, key):
    """What the system holds behind a line under one key, or None where it gives words such as no purchase record."""
    value = ln.get("behind_the_line", {}).get(key)
    return value if isinstance(value, dict) else None


# ---------------------------------------------------------------- step 2: check the reads and build the question

def basis_of(dispute):
    """What the disputed charge rests on, as the system gives it: usage records, a purchase record, a seller's record, or the
    terms of a tariff for an early termination charge. A charge of any other shape stops the run: the code is not written
    for it, and a person reads the dispute."""
    lines = _lines(dispute)
    kinds = sorted({ln.get("kind") for ln in lines})
    if not lines or len(lines) != len(dispute["disputed_lines"]):
        raise SystemExit("The bill %s that was read does not hold every disputed line of %s. %s" % (dispute["bill"].get("id"), dispute["id"], NOTHING))
    if len(kinds) != 1:
        raise SystemExit("The disputed lines of %s are of more than one kind: %s. The code is not written for such a dispute: a "
                         "person reads it. %s" % (dispute["id"], _listed(kinds), NOTHING))
    if kinds == [THIRD_PARTY] and all(_behind(ln, "seller_record") for ln in lines):
        return "seller"
    if kinds == ["usage"]:
        return "usage"
    if all(_behind(ln, "purchase_record") for ln in lines):
        return "purchase"
    if all(ln.get("description", "").lower().startswith(EARLY_TERMINATION) and _behind(ln, "tariff") for ln in lines):
        return "term"
    raise SystemExit("The disputed line of %s is a charge of the kind %s with no record behind it that the code is written for. A "
                     "person reads it. %s" % (dispute["id"], kinds[0], NOTHING))


def checked_reads(dispute, rules, asked_for=""):
    """The two reads as Python values, or a stop: the dispute must be the one asked for and hold every part the investigation
    is written from, and the rules must be ADJ-1 to ADJ-8, each once, with the words the code was written for."""
    dispute, items = _loaded(dispute), _rules_list(rules)
    if not isinstance(dispute, dict) or not dispute.get("id"):
        raise SystemExit("The bill dispute was not read. %s" % NOTHING)
    if asked_for and dispute["id"] != asked_for:
        raise SystemExit("The message names %s and the dispute that was read is %s. %s" % (asked_for, dispute["id"], NOTHING))
    missing = [key for key in DISPUTE_KEYS if key not in dispute]
    missing += [key for key in FIGURE_KEYS if key not in (dispute.get("figures_worked_out_by_billing") or {})]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the investigation cannot be written from it. %s"
                         % (dispute["id"], ", ".join(missing), NOTHING))
    who = dispute.get("customer") or {}
    marker = who.get("vulnerable")
    if who.get("customer_id") and (not isinstance(marker, dict) or any(k not in marker for k in MARKER_KEYS)
                                   or marker["recorded_as_vulnerable"] not in (True, False) or not _plain(marker["sentence"])):
        raise SystemExit("The customer record of %s does not say whether the customer is recorded as vulnerable. %s"
                         % (dispute["id"], NOTHING))
    f = dispute["figures_worked_out_by_billing"]
    if f["charge_age_days"].get("standing") not in ("in time", "out of time") or \
            f["amount_against_limit"].get("standing") not in ("within the limit", "over the limit"):
        raise SystemExit("The figures of %s give a standing the code does not know. %s" % (dispute["id"], NOTHING))
    if not isinstance(items, list) or not all(isinstance(r, dict) and r.get("id") for r in items):
        raise SystemExit("The adjustment rules were not read. %s" % NOTHING)
    ids = [r["id"] for r in items]
    if sorted(ids) != sorted(RULE_IDS):
        raise SystemExit("The adjustment rules read are %s, and the code is written for ADJ-1 to ADJ-8, each once. %s" % (_listed(ids), NOTHING))
    for r in items:
        if RULE_WORDS[r["id"]] not in str(r.get("text", "")):
            raise SystemExit("The text of %s is not the text the code is written for: it does not say \"%s\". %s"
                             % (r["id"], RULE_WORDS[r["id"]], NOTHING))
    basis_of(dispute)
    return dispute, {r["id"]: r for r in items}


def _vulnerable(dispute):
    """True when the system's marker says the customer of the dispute is recorded as vulnerable."""
    return ((dispute.get("customer") or {}).get("vulnerable") or {}).get("recorded_as_vulnerable") is True


def _marker_words(dispute):
    return "%s %s" % (_plain(dispute["customer"]["vulnerable"]["sentence"]), VULNERABLE_SENTENCE)


def earlier_contacts(dispute):
    """The contacts on the account dated before the day the dispute was opened. Only these can be an earlier contact about the
    disputed charge."""
    return [c for c in _items(dispute["contacts"].get("items")) if str(c.get("date", "")) < str(dispute["opened"])]


def prepare(dispute, rules, asked_for=""):
    """Check the reads, then build what the model is given: the customer's words, the disputed lines in short, and the notes
    of the contacts from before the dispute was opened. Nothing else: every row is written by code from the system's figures."""
    dispute, _ = checked_reads(dispute, rules, asked_for)
    return {"dispute_id": dispute["id"], "customer_says": _plain(dispute["customer_says"]),
            "disputed": [{"description": ln["description"], "amount": money(ln["amount"])} for ln in _lines(dispute)],
            "contacts": [{"contact_id": c["id"], "date": _day(c["date"]), "note": _plain(c["note"])} for c in earlier_contacts(dispute)]}


# ---------------------------------------------------------------- step 3: check the model's answer and build the save

def _answer_object(answer):
    """The model's answer as a dict. A reply that wraps the JSON in a code fence or in an envelope is read as well."""
    if isinstance(answer, dict):
        for key in TEXT_KEYS:
            if isinstance(answer.get(key), str) and "customer" not in answer:
                return _answer_object(answer[key])
        return answer
    text = str(answer or "").strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    try:
        value = json.loads(text)
    except ValueError:
        value = None
    if not isinstance(value, dict):
        raise SystemExit("The model's answer is not one JSON object. %s" % NOTHING)
    return value


def check_answer(dispute, rules, answer):
    """Hold the model's answer to the words that were read. Any fault stops the run before anything is saved. Returns the
    point of the customer's words with the words it rests on, and the contacts read as being about the disputed charge."""
    dispute, _ = checked_reads(dispute, rules)
    value = _answer_object(answer)
    faults = []
    if value.get("dispute_id") != dispute["id"]:
        faults.append("the answer names dispute %s and the dispute read is %s" % (value.get("dispute_id"), dispute["id"]))
    customer = value.get("customer")
    if not isinstance(customer, dict):
        faults.append("the answer gives no judgement of the customer's words")
        customer = {}
    mark, says = customer.get("mark"), customer.get("says")
    says = says if isinstance(says, str) else ""
    words = _plain(dispute["customer_says"])
    if customer and mark not in POINT_MARKS:
        faults.append('the customer\'s words have the mark "%s", which is not one of: %s' % (mark, "; ".join(POINT_MARKS)))
    elif customer and mark == ELSE:
        if says.strip():
            faults.append("the customer's words are said to say something else and still quote words")
    elif customer:
        if not says.strip():
            faults.append('the customer\'s words have the mark "%s" and no words of them are quoted' % mark)
        elif len(says) > QUOTE_LIMIT:
            faults.append("the quote of the customer's words is longer than %d characters" % QUOTE_LIMIT)
        elif _plain(says) not in words:
            faults.append("the quote of the customer's words is not in the customer's words word for word")
        elif not any(w in says.lower() for w in POINT_WORDS[mark]):
            faults.append('the words quoted from the customer do not say what the mark "%s" says' % mark)
    asked = {c["id"]: c for c in earlier_contacts(dispute)}
    given = value.get("contacts")
    if not isinstance(given, list):
        faults.append("the answer gives no list of contacts")
        given = []
    names = [g.get("contact_id") if isinstance(g, dict) else None for g in given]
    about = []
    for cid in asked:
        if names.count(cid) == 0:
            faults.append("contact %s is missing" % cid)
        elif names.count(cid) > 1:
            faults.append("contact %s is given %d times" % (cid, names.count(cid)))
    for g in given:
        if not isinstance(g, dict) or g.get("contact_id") not in asked:
            faults.append("%s is not a contact the question asked about" % (g.get("contact_id") if isinstance(g, dict) else g))
            continue
        cmark, csays = g.get("mark"), g.get("says") if isinstance(g.get("says"), str) else ""
        note = _plain(asked[g["contact_id"]]["note"])
        names_charge = [ln["description"].lower() for ln in _lines(dispute)] + [money(ln["amount"]).lower() for ln in _lines(dispute)]
        if cmark not in CONTACT_MARKS:
            faults.append('contact %s has the mark "%s", which is not one of: %s' % (g["contact_id"], cmark, "; ".join(CONTACT_MARKS)))
        elif cmark == ABOUT_ELSE:
            if csays.strip():
                faults.append("contact %s is said to be about something else and still quotes words" % g["contact_id"])
        elif not csays.strip():
            faults.append("contact %s is said to be about the disputed charge and no words of its note are quoted" % g["contact_id"])
        elif len(csays) > QUOTE_LIMIT:
            faults.append("the quote of contact %s is longer than %d characters" % (g["contact_id"], QUOTE_LIMIT))
        elif _plain(csays) not in note:
            faults.append("the quote of contact %s is not in its note word for word" % g["contact_id"])
        elif not any(x in csays.lower() for x in names_charge):
            faults.append("the words quoted from contact %s name neither the description nor the amount of a disputed line" % g["contact_id"])
        elif g["contact_id"] not in about:
            about.append(g["contact_id"])
    if faults:
        raise SystemExit("The model's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    return {"dispute_id": dispute["id"], "point": mark, "says": _plain(says) if mark != ELSE else "",
            "contacts_about_the_charge": [cid for cid in asked if cid in about]}


def silent_because(dispute):
    """Why no adjustment rule covers the dispute, or an empty text where the rules cover it. The rules are written for the
    operator's own charges, disputed by the account holder."""
    lines = _lines(dispute)
    if basis_of(dispute) == "seller":
        seller = _behind(lines[0], "seller_record")
        return ("The disputed %s %s a charge for %s, a service %s sold through the bill. No adjustment rule speaks of a charge for a "
                "service a third party sold through the bill." % ("lines are" if len(lines) > 1 else "line is", "each" if len(lines) > 1 else "",
                                                                  seller.get("service"), seller.get("seller"))).replace("  ", " ")
    if dispute["raised_by"] != ACCOUNT_HOLDER:
        return ("The dispute was raised by %s, who is not the account holder. No adjustment rule speaks of a dispute raised by "
                "anyone but the account holder." % _plain(dispute["raised_by"]))
    return ""


def _usage_ids(dispute):
    return [u["id"] for u in _items(dispute["usage_records"].get("items"))]


def _bill_lines(dispute):
    numbers = dispute["disputed_lines"]
    return "%s %s %s" % (dispute["bill_id"], "line" if len(numbers) == 1 else "lines", _listed(numbers))


def _plan_tariff(dispute):
    plan = ((dispute.get("customer") or {}).get("line") or {}).get("plan_id")
    return next((t for t in _items(dispute["tariffs"]) if plan and t.get("plan_id") == plan), None)


def _term(tariff, words):
    """The first numbered term of a tariff that holds the words, as (number, text), or None."""
    if not tariff:
        return None
    return next(((t["number"], t["text"]) for t in tariff.get("terms", []) if words.lower() in t.get("text", "").lower()), None)


def _covering_add_ons(dispute):
    """The add-ons with a purchase record on the line in the period that cover the kind of usage disputed: the usage's kind,
    and its zone where it has one, are in the words of what the add-on covers."""
    records = _items(dispute["usage_records"].get("items"))
    if not records:
        return []
    kind, zone = records[0].get("kind") or "", records[0].get("zone") or ""
    return [a for a in _items(dispute["figures_worked_out_by_billing"]["addon_cover"].get("items"))
            if kind and kind in str(a.get("covers", "")).lower() and (not zone or zone in str(a.get("covers", "")))]


def _minutes(item, key):
    value = item.get(key)
    return value.get("minutes") if isinstance(value, dict) else None


def customer_row(dispute, judged):
    """Row 1: the customer's words beside the record they speak to. Where a record gives a fact that differs from the words,
    the fact follows the record's id and neither is chosen. The customer is never said to be wrong."""
    f = dispute["figures_worked_out_by_billing"]
    lines = _lines(dispute)
    what = '%s holds the customer\'s words: "%s"' % (dispute["id"], _plain(dispute["customer_says"]))
    source = [dispute["id"]]
    both = "Both stand and neither is chosen."
    borne = "The records bear out what the customer says."
    point = judged["point"]
    if point == NOT_TAKEN:
        usage = _usage_ids(dispute)
        sellers = [_behind(ln, "seller_record") for ln in lines if _behind(ln, "seller_record")]
        bought = [_behind(ln, "purchase_record") for ln in lines if _behind(ln, "purchase_record")]
        if usage:
            source += usage
            if f["usage_check"].get("equals_the_line") == "yes":
                return what + " The usage records %s give: %s %s" % (_listed(usage), f["usage_check"]["sentence"], both), source, DISAGREE
            return what + " The usage records %s give: %s %s" % (_listed(usage), f["usage_check"]["sentence"], borne), source, AGAINST
        if sellers:
            source += [s["reference"] for s in sellers]
            return what + " " + " ".join(s["sentence"] for s in sellers) + " " + both, source, DISAGREE
        if bought:
            source += [p["id"] for p in bought]
            return what + " " + " ".join(p["sentence"] for p in bought) + " " + both, source, DISAGREE
        if lines[0].get("kind") == "usage":
            return what + " " + f["usage_check"]["sentence"] + " " + borne, source, AGAINST
    elif point == ADD_ON:
        items = _items(f["addon_cover"].get("items"))
        if not items:
            return what + " " + f["addon_cover"]["sentence"] + " " + both, source, DISAGREE
        source += [a["purchase_record"] for a in items]
        facts = " ".join("%s: %s" % (a["purchase_record"], a["sentence"]) for a in items)
        began = [_minutes(a, "from_the_start_of_the_usage") for a in items]
        if all(m is not None and m >= 0 for m in began):
            return what + " " + facts + " " + both, source, DISAGREE
        if all(m is not None and m < 0 for m in began):
            return what + " " + facts + " " + borne, source, AGAINST
        return what + " " + facts, source, LOOK
    elif point == TWICE:
        dup = f["duplicate_check"]
        if dup.get("lines_with_the_same_record"):
            source.append(dup["record"])
            return what + " %s: %s %s" % (dup["record"], dup["sentence"], borne), source, AGAINST
        return what + " " + dup["sentence"] + " " + both, source, DISAGREE
    elif point == TERM_ENDED:
        term = f["minimum_term_and_cease"]
        gap = term.get("days_from_the_end_of_the_term_to_the_cease")
        source.append(dispute["line_id"])
        if isinstance(gap, int) and gap > 0:
            return what + " The record of line %s gives: %s %s" % (dispute["line_id"], term["sentence"], borne), source, AGAINST
        if isinstance(gap, int):
            return what + " The record of line %s gives: %s %s" % (dispute["line_id"], term["sentence"], both), source, DISAGREE
        return what + " The record of line %s gives: %s" % (dispute["line_id"], term["sentence"]), source, LOOK
    return what + " The records give no fact that bears these words out or goes against them: a person reads them.", source, LOOK


def tariff_row(dispute):
    """Row 3: the rating rule or the term of the tariff the charge rests on, in its own words, and its mark."""
    lines = _lines(dispute)
    basis = basis_of(dispute)
    f = dispute["figures_worked_out_by_billing"]
    if basis == "seller":
        refs = [_behind(ln, "seller_record")["reference"] for ln in lines]
        return ("No tariff and no rating rule of the operator is behind the disputed %s. Behind %s %s the seller's own %s %s."
                % ("lines" if len(lines) > 1 else "line", "them" if len(lines) > 1 else "it", "are" if len(refs) > 1 else "is",
                   "records" if len(refs) > 1 else "record", _listed(refs)), [dispute["id"]] + refs, SILENT)
    if basis == "usage":
        rules = []
        for ln in lines:
            r = _behind(ln, "rating_rule")
            if r and r["id"] not in [x["id"] for x in rules]:
                rules.append(r)
        days = [u["date"] for u in _items(dispute["usage_records"].get("items"))]
        kind = (_items(dispute["usage_records"].get("items")) or [{}])[0].get("kind") or ""
        words = USAGE_TERM_WORDS.get(kind, OTHER_USAGE_TERM)
        plan = _plan_tariff(dispute)
        if rules:
            text = " ".join("%s: %s %s" % (r["id"], r["sentence"], r["dates_in_words"]) for r in rules)
            source = [dispute["id"]] + [r["id"] for r in rules]
            in_force = all(r["in_force_from"] <= d and (not r.get("ended_on") or d <= r["ended_on"]) for r in rules for d in days)
            term = _term(plan, words)
            if term:
                text += ' Term %s of %s reads "%s"' % (term[0], plan["id"], term[1])
                source.append(plan["id"])
            if in_force:
                return text, source, SUPPORTS
            return text + " The rule was not in force on every day of the usage records.", source, AGAINST
        tariff = next((_behind(ln, "tariff") for ln in lines if _behind(ln, "tariff")), None)
        whole = next((t for t in _items(dispute["tariffs"]) if tariff and t.get("id") == tariff["id"]), None)
        term = _term(whole, words)
        if term:
            mark = SUPPORTS if f["usage_check"].get("equals_the_line") == "yes" else AGAINST
            return 'No rating rule is behind the line. Term %s of %s reads "%s"' % (term[0], whole["id"], term[1]), [dispute["id"], whole["id"]], mark
        return "No rating rule and no term of a tariff is behind the line.", [dispute["id"]], MISSING
    if basis == "purchase":
        out, source = [], [dispute["id"]]
        for ln in lines:
            tariff = _behind(ln, "tariff")
            whole = next((t for t in _items(dispute["tariffs"]) if tariff and t.get("id") == tariff["id"]), None)
            term = _term(whole, ln["description"])
            if term:
                out.append('Term %s of %s reads "%s"' % (term[0], whole["id"], term[1]))
                source.append(whole["id"])
            elif tariff:
                out.append("%s: %s" % (tariff["id"], tariff["what_it_gives"]))
                source.append(tariff["id"])
            else:
                return "No tariff is behind the line. " + " ".join(out), source, MISSING
        return " ".join(dict.fromkeys(out)), list(dict.fromkeys(source)), SUPPORTS
    tariff = _behind(lines[0], "tariff")
    whole = next((t for t in _items(dispute["tariffs"]) if t.get("id") == tariff["id"]), None)
    term = _term(whole, EARLY_TERMINATION)
    cease = f["minimum_term_and_cease"]
    gap = cease.get("days_from_the_end_of_the_term_to_the_cease")
    if not term:
        return "%s: %s No term of %s speaks of the charge." % (tariff["id"], tariff["what_it_gives"], tariff["id"]), [dispute["id"], tariff["id"]], MISSING
    text = 'Term %s of %s reads "%s" %s' % (term[0], whole["id"], term[1], cease["sentence"])
    source = [dispute["id"], whole["id"], dispute["line_id"]]
    if isinstance(gap, int):
        return text, source, AGAINST if gap > 0 else SUPPORTS
    return text, source, LOOK


def facts(dispute, rules, judged):
    """Every row of the investigation, the rules that bear, the proposal and the key sentence of the summary, from the system's
    figures and the checked answer. Rows are dicts with point, what, source and mark."""
    dispute, by_id = checked_reads(dispute, rules)
    f = dispute["figures_worked_out_by_billing"]
    basis = basis_of(dispute)
    silent = silent_because(dispute)
    lines = _lines(dispute)
    rows = []

    def add(point, what, source, mark):
        rows.append({"point": point, "what": _plain(what) or "-", "source": "; ".join(dict.fromkeys(x for x in source if x)) or "-", "mark": mark})

    what, source, mark = customer_row(dispute, judged)
    add(POINTS[0], what, source, mark)

    # row 2, the usage
    usage = _usage_ids(dispute)
    t_what, t_source, t_mark = tariff_row(dispute)
    if silent:
        u_mark = SILENT
    elif usage:
        u_mark = SUPPORTS if f["usage_check"].get("equals_the_line") == "yes" else AGAINST
    elif basis == "usage":
        u_mark = AGAINST
    elif basis == "purchase":
        u_mark = SUPPORTS
    else:
        u_mark = t_mark
    u_what = f["usage_check"]["sentence"]
    bought = [_behind(ln, "purchase_record") for ln in lines if _behind(ln, "purchase_record")]
    if bought:
        u_what += " " + " ".join(dict.fromkeys(p["sentence"] for p in bought))
    add(POINTS[1], u_what, [_bill_lines(dispute)] + usage + [p["id"] for p in bought], u_mark)

    # row 3, the tariff or rating rule
    add(POINTS[2], t_what, t_source, SILENT if silent else t_mark)

    # row 4, any second billing
    dup = f["duplicate_check"]
    twice = bool(dup.get("lines_with_the_same_record"))
    add(POINTS[3], dup["sentence"], [_bill_lines(dispute), dup.get("record")], SILENT if silent else AGAINST if twice else SUPPORTS)

    # row 5, the earlier bills
    eb = _items(dispute["earlier_bills"].get("items"))
    held = any(b.get("disputes_held_on_it") for b in eb)
    add(POINTS[4], " ".join(b["sentence"] for b in eb) or dispute["earlier_bills"]["sentence"], [b["id"] for b in eb],
        SILENT if silent else LOOK if held else SUPPORTS)

    # row 6, the contacts
    contacts = _items(dispute["contacts"].get("items"))
    text = " ".join('%s By the %s: "%s"' % (c["sentence"], c["author_role"], _plain(c["note"])) for c in contacts) or dispute["contacts"]["sentence"]
    about = judged["contacts_about_the_charge"]
    if about:
        text += (" %s came before the dispute was opened and %s about the disputed charge. The age of the charge stays the "
                 "system's figure." % (_listed(about), "is" if len(about) == 1 else "are"))
    add(POINTS[5], text, [c["id"] for c in contacts], SILENT if silent else LOOK if about else SUPPORTS)

    # rows 7 and 8, the figures the rules on time and on the limit turn on
    age, limit = f["charge_age_days"], f["amount_against_limit"]
    add(POINTS[6], age["sentence"], [dispute["id"], "ADJ-5"], age["standing"])
    add(POINTS[7], limit["sentence"], [dispute["id"], "ADJ-4"], limit["standing"])

    bear, key = [], ""
    if silent:
        add("No adjustment rule covers it", silent, [dispute["id"]] + [_behind(ln, "seller_record")["reference"] for ln in lines
                                                                        if _behind(ln, "seller_record")], SILENT)
        key = "No adjustment rule covers the dispute. " + silent
    else:
        rule_text = lambda rid: '%s reads "%s"' % (rid, _plain(by_id[rid]["text"]))
        credit = ("The rule would credit %s %s in full: %s, the system's figure."
                  % ("line" if len(lines) == 1 else "lines", _listed(dispute["disputed_lines"]), money(f["disputed_amount"])))
        reason, why = "", []
        if twice:
            reason, why = dup["sentence"], [dup.get("record")]
        elif basis == "usage" and not usage:
            reason, why = f["usage_check"]["sentence"], [_bill_lines(dispute)]
        elif t_mark == AGAINST:
            reason, why = t_what, t_source[1:]
        partly = basis == "usage" and usage and f["usage_check"].get("equals_the_line") != "yes"
        if reason:
            bear.append("ADJ-1")
            add("ADJ-1 " + RULE_TITLES["ADJ-1"], "%s %s %s" % (rule_text("ADJ-1"), reason, credit), ["ADJ-1"] + why, AGAINST)
            key = reason
        if partly:
            bear.append("ADJ-2")
            add("ADJ-2 " + RULE_TITLES["ADJ-2"], "%s %s The system gives no figure for the part the records do not support: billing "
                "staff work it out." % (rule_text("ADJ-2"), f["usage_check"]["sentence"]), ["ADJ-2"] + usage, AGAINST)
            key = key or f["usage_check"]["sentence"]
        covering = _covering_add_ons(dispute) if basis == "usage" else []
        for a in covering:
            if not (_minutes(a, "from_the_start_of_the_usage") is not None and _minutes(a, "from_the_start_of_the_usage") >= 0
                    and _minutes(a, "from_the_end_of_the_usage") is not None and _minutes(a, "from_the_end_of_the_usage") >= 0):
                raise SystemExit("The add-on of %s, purchase record %s, has a start before the usage ended. Whether it covers part of "
                                 "the usage is not written in the code: a person reads it. %s" % (dispute["id"], a["purchase_record"], NOTHING))
        if not bear and basis == "usage" and usage and t_mark == SUPPORTS:
            bear.append("ADJ-3")
            by_rule = [x for x in t_source[1:] if x.startswith("RR-")]
            gives = ("%s, in force on the days of the usage, %s the charge." % (_listed(by_rule), "gives" if len(by_rule) == 1 else "give")
                     if by_rule else "The term of %s in the row on the tariff gives the charge." % _listed(t_source[1:]))
            add("ADJ-3 " + RULE_TITLES["ADJ-3"], "%s %s %s" % (rule_text("ADJ-3"), f["usage_check"]["sentence"], gives),
                ["ADJ-3"] + t_source[1:], SUPPORTS)
            key = f["usage_check"]["sentence"]
        if "ADJ-3" in bear and covering:
            a = covering[0]
            gw = f["goodwill_credits_12_months"]
            inside = a.get("inside_48_hours_after_the_usage_began") == "yes"
            bear.append("ADJ-6")
            if inside and gw.get("count") == 0:
                add("ADJ-6 " + RULE_TITLES["ADJ-6"], "%s %s %s The goodwill rule is open: billing staff may give the credit."
                    % (rule_text("ADJ-6"), a["sentence"], gw["sentence"]), ["ADJ-6", a["purchase_record"], dispute["account_id"]], LOOK)
            else:
                why = ("the purchase is not inside 48 hours after the usage began" if not inside else
                       "the account has a goodwill credit in the 12 months before the dispute was opened")
                add("ADJ-6 " + RULE_TITLES["ADJ-6"], "%s %s %s The goodwill rule is not open: %s."
                    % (rule_text("ADJ-6"), a["sentence"], gw["sentence"], why), ["ADJ-6", a["purchase_record"], dispute["account_id"]], SUPPORTS)
        for a in covering:
            if "ADJ-7" not in bear:
                bear.append("ADJ-7")
            add("ADJ-7 " + RULE_TITLES["ADJ-7"], "%s %s: %s The add-on does not cover the usage that came before its start."
                % (rule_text("ADJ-7"), a["purchase_record"], a["sentence"]), ["ADJ-7", a["purchase_record"]], SUPPORTS)
        if not bear and basis == "purchase" and not twice and t_mark == SUPPORTS:
            key = " ".join(dict.fromkeys(p["sentence"] for p in bought)) + " The purchase record is billed on one line."
        elif not bear:
            raise SystemExit("No adjustment rule the code applies bears on the records of %s: a person reads this dispute. %s"
                             % (dispute["id"], NOTHING))
    goodwill_open = any(r["point"].startswith("ADJ-6") and r["mark"] == LOOK for r in rows)
    if silent:
        proposal = NOT_COVERED
    elif age["standing"] == "out of time":
        proposal = SUPERVISOR
    elif "ADJ-1" in bear:
        proposal = FULL
    elif "ADJ-2" in bear:
        proposal = PART
    elif goodwill_open:
        proposal = GOODWILL_OPEN
    else:
        proposal = NOT_SUPPORTED
    ordered = [r for r in RULE_IDS if r in bear]
    if _vulnerable(dispute):
        rows.insert(0, {"point": VULNERABLE_POINT, "what": _marker_words(dispute), "source": dispute["customer"]["customer_id"],
                        "mark": VULNERABLE})
        proposal += WITH_PROCEDURE
    return {"rows": rows, "bear": ordered, "rules_read": [r for r in RULE_IDS if r in ordered or r in ("ADJ-4", "ADJ-5")],
            "proposal": proposal, "key": key}


def summary_lines(dispute, rules, judged):
    """The summary: five lines. The line that starts Saved: is added to the reply once the system says the draft was saved."""
    dispute, _ = checked_reads(dispute, rules)
    found = facts(dispute, rules, judged)
    f = dispute["figures_worked_out_by_billing"]
    lines = _lines(dispute)
    who = dispute["customer"]
    name = ("%s (%s)" % (who["customer_name"], who["customer_id"]) if who.get("customer_id") else
            "a customer the customer system does not hold")
    many = len(lines) > 1
    amount = money(f["disputed_amount"]) + (", the system's total of %d lines" % len(lines) if many else "")
    status = ("The dispute is open and no outcome is recorded." if dispute["status"] == "open" else
              "The dispute already has an outcome, and this investigation changes nothing about it.")
    first = "%s: %s, account %s, bill %s of %s, %s %s, %s, %s. Opened on %s. %s" % (
        dispute["id"], name, dispute["account_id"], dispute["bill_id"], _day(dispute["bill"]["billDate"]), "lines" if many else "line",
        _listed(dispute["disputed_lines"]), "; ".join(dict.fromkeys(ln["description"] for ln in lines)), amount, _day(dispute["opened"]), status)
    if _vulnerable(dispute):
        first = "%s %s" % (first, _marker_words(dispute))
    said = 'The customer says: "%s"' % _plain(dispute["customer_says"])
    if found["bear"]:
        rules_bear = [r for r in found["bear"]]
        third = "%s %s %s on it." % (found["key"], _listed(rules_bear), "bears" if len(rules_bear) == 1 else "bear")
    else:
        third = found["key"]
    limit = f["amount_against_limit"]
    p = found["proposal"]
    if p.endswith(WITH_PROCEDURE):
        p = p[:-len(WITH_PROCEDURE)]
    if p == NOT_COVERED:
        fourth = "Billing staff decide the dispute: no adjustment rule covers it."
    elif p == SUPERVISOR:
        fourth = ("The billing supervisor decides: the charge is out of time under ADJ-5, %d days by the system's figure."
                  % f["charge_age_days"]["days"])
    elif p == FULL:
        fourth = ("Billing staff decide whether to credit it in full under ADJ-1: the credit would be %s, which the system gives as %s."
                  % (money(f["disputed_amount"]), limit["standing"]))
    elif p == PART:
        fourth = "Billing staff decide whether to credit part of it under ADJ-2, and work out the part: the system gives no figure for it."
    elif p == GOODWILL_OPEN:
        fourth = "Billing staff decide the dispute under ADJ-3. The goodwill rule ADJ-6 is open, and billing staff decide whether to use it."
    else:
        fourth = "Billing staff decide the dispute under ADJ-3." if "ADJ-3" in found["bear"] else "Billing staff decide the dispute."
    if _vulnerable(dispute):
        fourth += " The customer is recorded as vulnerable, so billing staff decide with the operator's procedure for vulnerable customers."
    return [_plain(first), _plain(said), _plain(third), fourth, DECIDES]


def save_body(dispute, rules, judged):
    """The body of the save: one finding for each row, the rules read, the proposal, the summary and the author."""
    dispute, _ = checked_reads(dispute, rules)
    found = facts(dispute, rules, judged)
    body = {"findings": [{"point": r["point"], "what_the_records_show": r["what"], "source": r["source"], "mark": r["mark"]}
                         for r in found["rows"]],
            "proposal": found["proposal"], "rules_read": found["rules_read"],
            "summary": "\n".join(summary_lines(dispute, rules, judged)), "drafted_by": AUTHOR}
    if any("_" in str(value) for row in body["findings"] for value in row.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the investigation never shows. %s"
                         % (dispute["id"], NOTHING))
    return body


# ---------------------------------------------------------------- step 4: write the reply once the system says it saved

def _saved(answer):
    """The save's answer as a dict, also when a step hands it on wrapped in an envelope."""
    answer = _loaded(answer)
    if isinstance(answer, dict) and "applied" not in answer:
        for key in TEXT_KEYS:
            if isinstance(answer.get(key), str):
                try:
                    return _saved(answer[key])
                except ValueError:
                    continue
    return answer


def render_reply(dispute, rules, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the investigation was saved and the
    saved draft holds what was checked."""
    dispute, _ = checked_reads(dispute, rules)
    saved = _saved(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(saved.get("draft"), dict):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The billing system did not say that the investigation of %s was saved: %s. Nothing else was done."
                         % (dispute["id"], _plain(said)))
    body = save_body(dispute, rules, judged)
    draft = saved["draft"]
    held = [{k: r.get(k) for k in ("point", "what_the_records_show", "source", "mark")} for r in draft.get("findings", [])]
    if (held != body["findings"] or draft.get("proposal") != body["proposal"] or draft.get("rules_read") != body["rules_read"]
            or draft.get("summary") != body["summary"] or draft.get("drafted_by") != body["drafted_by"]):
        raise SystemExit("The saved investigation of %s does not hold the investigation that was checked. Read the drafts saved on "
                         "the dispute before anything else is done." % dispute["id"])
    out = ["Summary"] + summary_lines(dispute, rules, judged)
    out.append("Saved: version %s of the investigation, as a draft." % draft.get("version"))
    out += ["", HEADING, "", "| # | Point | What the records show | Source | Mark |", "|---|---|---|---|---|"]
    for n, r in enumerate(body["findings"], start=1):
        out.append("| %d | %s | %s | %s | %s |" % (n, r["point"], r["what_the_records_show"], r["source"], r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
