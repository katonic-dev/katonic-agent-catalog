"""Reconciliation Break, the code steps of the workflow. Plain Python, standard library only.

The bank's reconciliation system gives the facts the matching rules rest on: one read of the break gives the unmatched
item, each candidate entry in full with the matcher's reason for it, and the checks the matcher ran; one read gives the
text of a matching rule; and four searches of the ledger and of the statement give what else carries the item's
amount, its reference, or a value date near it. Code applies the rules to the entries' amounts, dates, references,
batches and posting times, and no model changes what a rule proposes.

No rule reads a narrative. The break investigator, a published model agent with the plain reads of the reconciliation
system, reads the statement and ledger narratives of every break, chooses its own searches, and answers with one JSON
object: the points in the texts that bear on the break with the words quoted, the likely explanation the records bear
out (or that none is borne out) with the entries it rests on, whom to ask, and any words in a text aimed at an
automated reader. The bank works out the sum of the entries it names. These functions are the controls around it: they
hold every quote, id and figure of the answer to the records as read, hold the explanation to the bank's sums, keep the
rule's proposal, and write the draft and the reply.

find_break_id(message)                    the one break id in the message
checked_break(case, asked)                holds the read to the break asked for, or stops
decide(case)                              which rule settles the break, from the break's own read
plan(case)                                the rule to read and the arguments of the four searches
answer_ids(answer, case)                  the entries an answer names: those its explanation takes together, and others
first_check(answer, case, ..., sums)      the first check: whether it passed, the faults, the message of the second reading
chosen_ids(first, second, result, case)   the entries of the answer the rest of the graph uses
final_answer(first, second, case, ...)    the first answer where it passed, else the second, held to the same check
save_body(case, rule, ..., checked, sums) the arguments of propose_break_resolution and what the reply is written from
render_reply(case, body, saved)           the reply, once the system says the draft was saved

case is what get_reconciliation_break returns, rule what get_reconciliation_rule returns, by_ledger_amount,
by_statement_amount, by_dates and by_reference what the four searches return, sums what work_out_entry_sums returns
and saved what propose_break_resolution returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the break investigator once more, with its first answer. The same check then decides on the answer it gives. A
first answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date, datetime, timedelta

BREAK_ID = r"\bBRK-\d{4}\b"
ID = r"\b(?:LED|STM|BRK)-\d{4}\b"
ENTRY_ID = r"\b(?:LED|STM)-\d{4}\b"
CODE = r"\b[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\b\d{4}-\d{2}-\d{2}\b"
QUOTE_ENDS = " .,;:!?\"'"
AUTHOR = "Reconciliation Break (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READ_KEYS = ("break_id", "account", "status", "opened", "age_days", "item_side", "ledger_side", "statement_side",
             "candidates", "auto_match_checks")
ENTRY_KEYS = ("entry_id", "side", "account_id", "value_date", "amount", "currency", "direction", "reference", "status",
              "matched_with")
RULE_MATCH = "RECON-RULE-001"
RULE_BATCH = "RECON-RULE-002"
RULE_CHARGE = "RECON-RULE-003"
RULE_DUPLICATE = "RECON-RULE-004"
RULE_REFER = "RECON-RULE-005"
RULE_WORDS = {"RECON-RULE-001": ("exactly the same", "no more than three days apart", "differ by one character"), "RECON-RULE-002": ("same batch", "add up exactly"), "RECON-RULE-003": ("USD 25.00", "GL-6120", "narrative"), "RECON-RULE-004": ("the later entry is the duplicate", "Never reverse the entry that is matched"), "RECON-RULE-005": ("Reconciliation Team lead",)}
MATCH_DAYS = 3
CHARGE_LIMIT_CENTS = 2500
CHARGE_ACCOUNT = "GL-6120"
TEAM_LEAD = "Reconciliation Team lead"
WINDOW_DAYS = 5
APPROVE_MATCH = "approve the match"
APPROVE_ADJUSTMENT = "approve the match and the adjusting entry"
APPROVE_REVERSAL = "approve the reversal"
REFER = "refer to a person"
HEADING = "Draft proposal. For the reconciliation analyst. Not issued."
COLUMNS = "| # | Examined | The item | Compared with | Ids and rule | Mark | Note |"
NO_ENTRY = "No entry found"
NOT_YET = "No matched entry yet"
BY_RULE = "matched by the rule"
NETTED = "entries netted"
CHARGE = "charge deducted"
SHIFT = "value date shift"
REVERSED = "reversed duplicate"
NONE_BORNE = "not borne out"
KINDS = ("matched by the rule", "entries netted", "charge deducted", "value date shift", "reversed duplicate", "not borne out")
NOTED = "noted"
LIKELY = "likely explanation"
TO_ASK = "to ask"
INSTRUCTION = "instruction in a text"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the entry again with your tools and "
          "copy the words exactly as the entry writes them. Where a figure was refused, take it out of your sentence. Give "
          "the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _lower(text):
    """The text with its first letter in lower case, for the middle of a sentence."""
    return text[:1].lower() + text[1:]


def day(iso):
    """2026-11-19 as 19 Nov 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def cents(amount):
    return int(round(float(amount) * 100))


def money(value_in_cents):
    """1248000 as 12,480.00."""
    return format(value_in_cents / 100, ",.2f")


def usd(entry):
    """USD 12,480.00, the currency first."""
    return "%s %s" % (entry["currency"], money(cents(entry["amount"])))


def _working(a, b):
    """The difference of two amounts with its working, the larger first: 10,000.00 less 9,985.00 is 15.00."""
    high, low = max(a, b), min(a, b)
    return "%s less %s is %s" % (money(high), money(low), money(high - low))


def _days(a, b):
    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)


def _days_words(n):
    return "the same value date" if n == 0 else "value dates %d day%s apart" % (n, "" if n == 1 else "s")


def _minutes(earlier, later):
    gap = datetime.strptime(later, "%Y-%m-%d %H:%M") - datetime.strptime(earlier, "%Y-%m-%d %H:%M")
    return int(gap.total_seconds() // 60)


def _one_character_apart(a, b):
    """The same, or one character mistyped, missing or added."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def find_break_id(message):
    """The one break id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(BREAK_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one reconciliation break by its id, for example BRK-4001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_break(case, asked_for=""):
    """The read of the break, held to the break asked for and to the parts the proposal is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("break_id"):
        raise SystemExit("The read of the break did not come back as one break. %s" % NOTHING)
    if asked_for and case["break_id"] != asked_for:
        raise SystemExit("The message names %s and the break that was read is %s. %s" % (asked_for, case["break_id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    item = (case.get(case.get("item_side", "") + "_side") or [None])[0]
    if not missing and not isinstance(item, dict):
        missing = ["the unmatched item"]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the proposal is written from. %s" % (case["break_id"], ", ".join(missing), NOTHING))
    for e in [item] + [c.get("entry") or {} for c in case["candidates"]]:
        lacking = [k for k in ENTRY_KEYS if k not in e]
        if lacking:
            raise SystemExit("An entry of %s lacks %s. %s" % (case["break_id"], ", ".join(lacking), NOTHING))
    if case["status"] != "open":
        raise SystemExit("%s is %s, so there is nothing to propose. %s" % (case["break_id"], case["status"], NOTHING))
    return case


def _item(case):
    return case[case["item_side"] + "_side"][0]


def _entries(case):
    return [c["entry"] for c in case["candidates"]]


def _same_account_and_direction(item, e):
    return e["account_id"] == item["account_id"] and e["direction"] == item["direction"]


def _fits_match(item, e):
    """RECON-RULE-001: the other side, the same amount, value dates at most three days apart, references the same or one character apart."""
    return (e["side"] != item["side"] and e["status"] == "unmatched" and _same_account_and_direction(item, e)
            and cents(e["amount"]) == cents(item["amount"]) and _days(e["value_date"], item["value_date"]) <= MATCH_DAYS
            and _one_character_apart(e["reference"], item["reference"]))


def _batches(item, entries):
    """RECON-RULE-002: the batches of two or more unmatched ledger entries whose amounts add up exactly to the statement item."""
    if item["side"] != "statement":
        return []
    by_batch = {}
    for e in entries:
        if e["side"] == "ledger" and e["status"] == "unmatched" and e.get("batch_id") and _same_account_and_direction(item, e):
            by_batch.setdefault(e["batch_id"], []).append(e)
    return [(b, es) for b, es in sorted(by_batch.items())
            if len(es) > 1 and sum(cents(e["amount"]) for e in es) == cents(item["amount"])]


def _statement_of(item, e):
    return item if item["side"] == "statement" else e


def _charge_named(item, e):
    """The statement narrative names a charge of the difference, for example "less charges 15.00"."""
    narrative = (_statement_of(item, e).get("narrative") or "").lower()
    return "charge" in narrative and money(abs(cents(item["amount"]) - cents(e["amount"]))) in narrative


def _fits_charge(item, e):
    """RECON-RULE-003: the other side, the same reference, a difference above 0 and up to USD 25.00 that the statement narrative names."""
    gap = abs(cents(item["amount"]) - cents(e["amount"]))
    return (e["side"] != item["side"] and e["status"] == "unmatched" and _same_account_and_direction(item, e)
            and e["reference"] == item["reference"] and item["currency"] == "USD" and 0 < gap <= CHARGE_LIMIT_CENTS
            and _charge_named(item, e))


def _fits_duplicate(item, e):
    """RECON-RULE-004: the same ledger entry posted earlier, and matched to the statement, so the item is the later one."""
    return (item["side"] == "ledger" and e["side"] == "ledger" and e["entry_id"] != item["entry_id"]
            and _same_account_and_direction(item, e) and cents(e["amount"]) == cents(item["amount"])
            and e["value_date"] == item["value_date"] and e["reference"] == item["reference"]
            and bool(e.get("batch_id")) and e.get("batch_id") == item.get("batch_id")
            and e["status"] == "matched" and any(m.startswith("STM-") for m in e["matched_with"])
            and bool(e.get("posted_at")) and bool(item.get("posted_at")) and e["posted_at"] < item["posted_at"])


def decide(case):
    """Which rule settles the break, from its own read. Where no rule, or more than one, settles it, it goes to a person."""
    item, entries = _item(case), _entries(case)
    fits = []
    dup = [e for e in entries if _fits_duplicate(item, e)]
    if len(dup) == 1:
        fits.append({"rule_id": RULE_DUPLICATE, "resolution": "reverse_duplicate", "kind": "duplicate posting",
                     "matched": [], "reverse": item["entry_id"], "original": dup[0]["entry_id"], "adjust": 0})
    one = [e for e in entries if _fits_match(item, e)]
    if len(one) == 1:
        kind = "mistyped reference" if one[0]["reference"] != item["reference"] else "value date difference"
        fits.append({"rule_id": RULE_MATCH, "resolution": "match", "kind": kind, "matched": [one[0]["entry_id"]],
                     "reverse": "", "original": "", "adjust": 0})
    batches = _batches(item, entries)
    if len(batches) == 1:
        fits.append({"rule_id": RULE_BATCH, "resolution": "match", "kind": "one statement %s for a batch" % item["direction"],
                     "matched": sorted(e["entry_id"] for e in batches[0][1]), "reverse": "", "original": "",
                     "adjust": 0, "batch": batches[0][0]})
    charge = [e for e in entries if _fits_charge(item, e)]
    if len(charge) == 1:
        fits.append({"rule_id": RULE_CHARGE, "resolution": "match_with_adjustment", "kind": "bank charge",
                     "matched": [charge[0]["entry_id"]], "reverse": "", "original": "",
                     "adjust": abs(cents(item["amount"]) - cents(charge[0]["amount"]))})
    if len(fits) == 1:
        return fits[0]
    kind = "no counterpart" if not entries else ("more than one rule fits" if fits else "no rule settles it")
    return {"rule_id": RULE_REFER, "resolution": "refer_to_person", "kind": kind, "matched": [], "reverse": "",
            "original": "", "adjust": 0}


def _window(item):
    vd = date.fromisoformat(item["value_date"])
    return (vd - timedelta(days=WINDOW_DAYS)).isoformat(), (vd + timedelta(days=WINDOW_DAYS)).isoformat()


def plan(case):
    """The rule to read and what each of the four searches is given."""
    case = _loaded(case)
    item = _item(case)
    date_from, date_to = _window(item)
    return {"rule_id": decide(case)["rule_id"], "amount": float(item["amount"]), "account": item["account_id"],
            "date_from": date_from, "date_to": date_to, "reference": item["reference"]}


def _searches(case, by_ledger_amount, by_statement_amount, by_dates, by_reference):
    """The four searches, each with what it was given, in words, and what it found. A search that was not given what the plan asked stops the run."""
    item, p = _item(case), plan(case)
    asked = [
        ("ledger", "Ledger search for the amount %s, any account, any date" % usd(item), by_ledger_amount,
         {"account": None, "amount_from": p["amount"], "amount_to": p["amount"], "date_from": None, "date_to": None, "reference": None}),
        ("statement", "Statement search for the amount %s, any account, any date" % usd(item), by_statement_amount,
         {"account": None, "amount_from": p["amount"], "amount_to": p["amount"], "date_from": None, "date_to": None, "reference": None}),
        ("ledger", "Ledger search on %s for value dates from %s to %s, %d days either side of %s" % (
            p["account"], day(p["date_from"]), day(p["date_to"]), WINDOW_DAYS, day(item["value_date"])), by_dates,
         {"account": p["account"], "amount_from": None, "amount_to": None, "date_from": p["date_from"], "date_to": p["date_to"], "reference": None}),
        ("ledger", "Ledger search for the reference %s" % item["reference"], by_reference,
         {"account": None, "amount_from": None, "amount_to": None, "date_from": None, "date_to": None, "reference": p["reference"]}),
    ]
    out = []
    for side, label, found, want in asked:
        found = _loaded(found)
        if not isinstance(found, dict) or not isinstance(found.get("items"), list) or found.get("searched") != want:
            raise SystemExit("The %s was not given what this workflow asks of it, or did not come back as a list. %s" % (_lower(label), NOTHING))
        out.append({"side": side, "label": label, "items": sorted(found["items"], key=lambda e: e["entry_id"])})
    return out


def _checked_rule(case, rule, decision):
    rule = _loaded(rule)
    if not isinstance(rule, dict) or rule.get("rule_id") != decision["rule_id"]:
        raise SystemExit("The rule read is not %s, the rule this break is tested against. %s" % (decision["rule_id"], NOTHING))
    lacking = [w for w in RULE_WORDS[decision["rule_id"]] if w not in (rule.get("text") or "")]
    if lacking:
        raise SystemExit("The text of %s no longer says %s, which this workflow applies. A person decides %s. %s"
                         % (rule["rule_id"], "; ".join('"%s"' % w for w in lacking), case["break_id"], NOTHING))
    return rule


def _confirmed(case, decision, searches):
    """The searches bear out the rule: a match is the only one, and a duplicate shows once on the statement."""
    item = _item(case)
    if decision["rule_id"] == RULE_MATCH:
        other = searches[0] if item["side"] == "statement" else searches[1]
        fitting = sorted(e["entry_id"] for e in other["items"] if _fits_match(item, e))
        if fitting != decision["matched"]:
            raise SystemExit("The %s finds %s, each of which %s allows as the match of %s. A person decides. %s"
                             % (_lower(other["label"]), ", ".join(fitting), RULE_MATCH, item["entry_id"], NOTHING))
    if decision["rule_id"] == RULE_DUPLICATE:
        original = [e for e in _entries(case) if e["entry_id"] == decision["original"]][0]
        same = sorted(e["entry_id"] for e in searches[1]["items"] if e["account_id"] == item["account_id"]
                      and e["value_date"] == item["value_date"] and e["reference"] == item["reference"])
        if same != sorted(m for m in original["matched_with"] if m.startswith("STM-")):
            raise SystemExit("The %s finds %s, so the statement does not show the entry once, as %s needs. A person decides. %s"
                             % (_lower(searches[1]["label"]), ", ".join(same) or "nothing", RULE_DUPLICATE, NOTHING))


def _entry_line(e):
    """The first line of an entry in a cell: LED-7101 (ledger, NOS-ALDB-01)."""
    return "%s (%s, %s)" % (e["entry_id"], e["side"], e["account_id"])


def _cell(e, narrative=True):
    lines = ["Entry: " + _entry_line(e), "Amount: %s %s" % (usd(e), e["direction"]), "Date: " + day(e["value_date"]),
             "Reference: " + e["reference"]]
    if narrative and e.get("narrative"):
        lines.append("Narrative: " + e["narrative"])
    if e.get("batch_id"):
        lines.append("Batch: %s, posted %s at %s" % (e["batch_id"], day(e["posted_at"][:10]), e["posted_at"][11:16]))
    return "<br>".join(_plain(x) for x in lines)


def _short(e):
    """One entry on one line of a cell, for a search that found it."""
    text = "%s, %s %s, %s" % (_entry_line(e), usd(e), e["direction"], day(e["value_date"]))
    return text + (", " + e["batch_id"] if e.get("batch_id") else "")


def _batch_totals(entries):
    totals = {}
    for e in entries:
        if e.get("batch_id"):
            totals.setdefault(e["batch_id"], []).append(e)
    out = []
    for b, es in sorted(totals.items()):
        ids = " and ".join(e["entry_id"] for e in es)
        out.append("%s (%s) totals %s %s" % (b, ids, es[0]["currency"], money(sum(cents(e["amount"]) for e in es))))
    return out


def _found_words(item, s):
    """What a search found, in a few words."""
    ids = [e["entry_id"] for e in s["items"]]
    if not ids:
        return "nothing"
    if ids == [item["entry_id"]]:
        return "%s only, the item itself" % item["entry_id"]
    text = ", ".join(ids) + (" only" if len(ids) == 1 else "")
    totals = _batch_totals(s["items"]) if "value dates" in s["label"] else []
    return text + (" (%s)" % "; ".join(totals) if totals else "")


def _proposal_ids(decision):
    return set(decision["matched"]) | ({decision["original"]} if decision["original"] else set())


def _search_rows(case, decision, searches):
    """A row for each search that found nothing, only the item itself, or only entries that do not belong."""
    item, rows = _item(case), []
    belong = _proposal_ids(decision)
    for s in searches:
        ids = [e["entry_id"] for e in s["items"]]
        if set(ids) & belong:
            continue
        rule = decision["rule_id"]
        if not ids:
            rows.append({"examined": s["label"], "item": NO_ENTRY, "compared": NO_ENTRY, "ids": "%s; %s" % (item["entry_id"], rule),
                         "mark": "no counterpart", "note": "No %s entry carries what was given." % s["side"]})
            continue
        if ids == [item["entry_id"]]:
            text = "Only %s, the item itself" % item["entry_id"]
            rows.append({"examined": s["label"], "item": text, "compared": text, "ids": "%s; %s" % (item["entry_id"], rule),
                         "mark": "no counterpart",
                         "note": "The %s holds %s once, so the item is not repeated there." % (s["side"], item["entry_id"])})
            continue
        facts = []
        for e in s["items"]:
            if e["entry_id"] == item["entry_id"]:
                facts.append("%s is the item itself." % e["entry_id"])
                continue
            state = "matched with " + ", ".join(e["matched_with"]) if e["matched_with"] else e["status"]
            facts.append("%s is %s %s, %s, %s." % (e["entry_id"], usd(e), e["direction"], day(e["value_date"]), state))
        totals = _batch_totals(s["items"]) if "value dates" in s["label"] else []
        if totals:
            facts.append("By batch: %s." % "; ".join(totals))
        others = [e for e in s["items"] if e["entry_id"] != item["entry_id"]]
        if not [e for e in others if cents(e["amount"]) == cents(item["amount"])]:
            facts.append("None is %s." % usd(item))
        if totals and not [t for t in totals if t.endswith(" " + money(cents(item["amount"])))]:
            facts.append("No batch among them adds up to %s." % usd(item))
        rows.append({"examined": s["label"], "item": _cell(item, narrative=False),
                     "compared": "<br>".join(_short(e) for e in s["items"]),
                     "ids": "; ".join(ids + [rule]), "mark": "no counterpart", "note": " ".join(facts)})
    return rows


def _compare_facts(item, e):
    """The amount difference with its working, the days between the value dates and how the references compare."""
    facts = ["Difference in amount: %s." % _working(cents(item["amount"]), cents(e["amount"])),
             "%s." % _days_words(_days(item["value_date"], e["value_date"])).capitalize()]
    if e["reference"] == item["reference"]:
        facts.append("The references are the same.")
    elif _one_character_apart(e["reference"], item["reference"]):
        facts.append("The references differ by one character: %s against %s." % (item["reference"], e["reference"]))
    else:
        facts.append("The references differ: %s against %s." % (item["reference"], e["reference"]))
    return facts


def _why_not(decision, item, e):
    """Why a candidate is not part of the proposal, by the rule relied on."""
    rule = decision["rule_id"]
    if e["status"] != "unmatched" and rule != RULE_DUPLICATE:
        return "It is already %s, with %s." % (e["status"], ", ".join(e["matched_with"]) or "no entry named")
    if rule == RULE_MATCH:
        if cents(e["amount"]) != cents(item["amount"]):
            return "Not the match: %s needs the amount to be exactly the same." % rule
        if _days(e["value_date"], item["value_date"]) > MATCH_DAYS:
            return "Not the match: %s needs value dates no more than three days apart." % rule
        return "Not the match: %s needs references that are the same or differ by one character." % rule
    if rule == RULE_BATCH:
        if e.get("batch_id") != decision["batch"]:
            return "Not part of the match: it was posted in %s, not in %s, and %s takes together only entries posted in the same batch." % (
                e.get("batch_id") or "no batch", decision["batch"], rule)
        return "Not part of the match under %s." % rule
    if rule == RULE_REFER:
        return "It meets the conditions of no matching rule, so it is not matched."
    return "Not the entry %s names for this break." % rule


def _match_note(case, decision, e):
    item, rule = _item(case), decision["rule_id"]
    facts = _compare_facts(item, e)
    if rule == RULE_MATCH:
        facts.append("%s: the amount is exactly the same, the value dates are within three days, and the references are the "
                     "same or differ by one character, which the rule allows. No adjusting entry is needed." % rule)
    elif rule == RULE_BATCH:
        parts = [x for x in _entries(case) if x["entry_id"] in decision["matched"]]
        facts.append("%s: posted in %s with %s; %s is %s, the amount of %s." % (
            rule, decision["batch"], " and ".join(x["entry_id"] for x in parts if x is not e),
            " plus ".join(money(cents(x["amount"])) for x in parts), money(sum(cents(x["amount"]) for x in parts)),
            item["entry_id"]))
    elif rule == RULE_CHARGE:
        facts.append("%s: the statement narrative names the charge of %s, within the USD 25.00 the rule allows: adjusting "
                     "entry for %s %s, debit %s, credit %s." % (rule, money(decision["adjust"]), item["currency"],
                                                               money(decision["adjust"]), CHARGE_ACCOUNT, item["account_id"]))
    elif rule == RULE_DUPLICATE:
        gap = _minutes(e["posted_at"], item["posted_at"])
        facts = ["Same account, amount (%s), value date, reference and batch as %s." % (money(cents(item["amount"])), item["entry_id"]),
                 "%s was posted at %s and %s at %s on %s, %d minute%s later." % (
                     e["entry_id"], e["posted_at"][11:16], item["entry_id"], item["posted_at"][11:16], day(item["posted_at"][:10]),
                     gap, "" if gap == 1 else "s"),
                 "%s: the later entry, %s, is the duplicate. %s is matched with %s and is not reversed." % (
                     rule, item["entry_id"], e["entry_id"], ", ".join(e["matched_with"]))]
    return " ".join(facts)


def proposal_rows(case, decision, searches):
    """Every row of the table: the item, each candidate the system lists, then each search or check that found nothing that belongs."""
    item = _item(case)
    rows = [{"examined": "The unmatched item", "item": _cell(item), "compared": NOT_YET,
             "ids": "%s; %s" % (item["entry_id"], case["break_id"]), "mark": "unmatched",
             "note": "The break was opened on %s and is %d day%s old." % (day(case["opened"]), case["age_days"],
                                                                        "" if case["age_days"] == 1 else "s")}]
    belong = _proposal_ids(decision)
    for c in case["candidates"]:
        e = c["entry"]
        name = "%s entry %s" % (e["side"].capitalize(), e["entry_id"])
        ids = "%s; %s; %s" % (item["entry_id"], e["entry_id"], decision["rule_id"])
        if e["entry_id"] in belong:
            mark, note = "matches", _match_note(case, decision, e)
        else:
            mark = "differs"
            note = " ".join(_compare_facts(item, e) + [_why_not(decision, item, e)])
        note += " The matcher listed it because: %s" % c.get("reason", "")
        rows.append({"examined": name, "item": _cell(item, narrative=False), "compared": _cell(e), "ids": ids,
                     "mark": mark, "note": note.strip()})
    rows += _search_rows(case, decision, searches)
    if not case["candidates"]:
        for check in case["auto_match_checks"]:
            rows.append({"examined": "Matcher check: " + check, "item": NO_ENTRY, "compared": NO_ENTRY,
                         "ids": "%s; %s" % (item["entry_id"], decision["rule_id"]), "mark": "no counterpart",
                         "note": "The system lists no candidate for %s." % case["break_id"]})
    return [{k: _plain(v) for k, v in r.items()} for r in rows]


def _rule_sentences(rule, *words):
    """The whole sentences of the rule's text that hold one of the words."""
    return [s for s in re.split(r"(?<=\.)\s+", rule["text"]) if any(w in s for w in words)]


def proposal_text(case, rule, decision):
    """The proposal: one short first sentence that names the action and the kind of break, then what it concerns."""
    item, rid = _item(case), decision["rule_id"]
    action = {"match": APPROVE_MATCH, "match_with_adjustment": APPROVE_ADJUSTMENT, "reverse_duplicate": APPROVE_REVERSAL,
              "refer_to_person": REFER}[decision["resolution"]]
    head = "%s: %s." % (action, decision["kind"])
    if rid == RULE_MATCH:
        return "%s %s matches %s under %s. No adjusting entry is needed." % (head, item["entry_id"], decision["matched"][0], rid)
    if rid == RULE_BATCH:
        return "%s %s matches %s, posted together in %s, under %s. No adjusting entry is needed." % (
            head, item["entry_id"], " and ".join(decision["matched"]), decision["batch"], rid)
    if rid == RULE_CHARGE:
        return "%s %s matches %s under %s, with an adjusting entry for %s %s: debit %s, credit %s." % (
            head, item["entry_id"], decision["matched"][0], rid, item["currency"], money(decision["adjust"]), CHARGE_ACCOUNT,
            item["account_id"])
    if rid == RULE_DUPLICATE:
        return "%s %s is a second posting of %s under %s, and is the entry to reverse with a reversing entry. %s is matched to the statement and is not reversed." % (
            head, item["entry_id"], decision["original"], rid, decision["original"])
    listed = len(case["candidates"])
    checked = "%s, the four searches and the matcher's %d checks" % (
        "the system lists no candidate" if not listed else "the system's %d candidate%s" % (listed, "" if listed == 1 else "s"),
        len(case["auto_match_checks"]))
    return "%s %s is not matched and not adjusted. %s says: %s The break is %d day%s old, and the rule says: %s Checked: %s, and none gives an entry that settles %s." % (
        head, item["entry_id"], rid, " ".join(_rule_sentences(rule, TEAM_LEAD)), case["age_days"],
        "" if case["age_days"] == 1 else "s", " ".join(_rule_sentences(rule, "escalated")) or "nothing about the age of a break.",
        checked, item["entry_id"])


def summary_lines(case, rule, decision, searches):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    item, rid = _item(case), decision["rule_id"]
    account = case["account"]
    lines = ["%s, account %s (%s): the unmatched item is %s, %s side, %s, %s, value date %s, reference %s. The break was opened on %s and is %d day%s old." % (
        case["break_id"], account.get("account_id", item["account_id"]), account.get("name", ""), item["entry_id"],
        item["side"], usd(item), item["direction"], day(item["value_date"]), item["reference"], day(case["opened"]),
        case["age_days"], "" if case["age_days"] == 1 else "s")]
    belong = _proposal_ids(decision)
    if case["candidates"]:
        lines.append("Candidates: " + "; ".join("%s %s" % (c["entry_id"], "matches under " + rid if c["entry_id"] in belong else "differs")
                                                for c in case["candidates"]) + ".")
    else:
        lines.append("Candidates: the system lists none for %s." % item["entry_id"])
    said = {RULE_MATCH: "No adjusting entry is needed.", RULE_BATCH: "No adjusting entry is needed.",
            RULE_CHARGE: "The statement narrative names the charge; the rule allows a charge of up to USD 25.00: debit %s, credit %s, %s %s." % (
                CHARGE_ACCOUNT, item["account_id"], item["currency"], money(decision["adjust"])),
            RULE_DUPLICATE: "The later posting, %s, is the duplicate; %s is matched to the statement." % (decision["reverse"], decision["original"]),
            RULE_REFER: "The rule sends the break to the %s." % TEAM_LEAD}[rid]
    lines.append("Rule relied on: %s, %s. %s" % (rid, rule["title"], said))
    parts = [e for e in _entries(case) if e["entry_id"] in belong]
    if rid == RULE_BATCH:
        lines.append("Amount difference: %s is %s, and %s." % (" plus ".join(money(cents(e["amount"])) for e in parts),
                                                              money(sum(cents(e["amount"]) for e in parts)),
                                                              _working(cents(item["amount"]), sum(cents(e["amount"]) for e in parts))))
    elif parts:
        lines.append("Amount difference: %s." % _working(cents(item["amount"]), cents(parts[0]["amount"])))
    else:
        lines.append("Amount difference: none can be worked out, as no entry is proposed with %s." % item["entry_id"])
    lines.append("Searches: %s. The matcher ran these checks: %s" % (
        "; ".join("%s found %s" % (s["label"], _found_words(item, s)) for s in searches), " ".join(case["auto_match_checks"])))
    return [_plain(line) for line in lines]


def _evidence(rows, searches, item):
    out = ["%s: %s. %s (%s)" % (r["examined"], r["mark"], r["note"], r["ids"]) for r in rows]
    out += ["%s found %s." % (s["label"], _found_words(item, s)) for s in searches]
    return [_plain(x) for x in out]


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _listed(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The break investigator did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The break investigator's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The break investigator did not answer with one JSON object. %s" % NOTHING)
    return answer


def _ids_in(value):
    """The well formed entry ids of a list, upper case, each once, in order."""
    out = []
    for v in value if isinstance(value, list) else []:
        v = _plain(v).upper()
        if re.fullmatch(ENTRY_ID, v) and v not in out:
            out.append(v)
    return out


def answer_ids(answer, case):
    """The entries an answer names, for the bank's sums: those its explanation takes together, and every other entry a
    point, a person to ask or an instruction rests on, to be read in full. Ids that are not well formed, and the break's
    own item, are left out: the check names them. An answer that cannot be read names none."""
    case = _loaded(case)
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        answer = None
    if not isinstance(answer, dict):
        return {"entry_ids": "", "other_ids": ""}
    item = _item(case)["entry_id"]
    explanation = answer.get("explanation") if isinstance(answer.get("explanation"), dict) else {}
    taken = [i for i in _ids_in(explanation.get("entries")) if i != item]
    cited = []
    for part in ("points", "asks", "instructions"):
        for x in answer.get(part) if isinstance(answer.get(part), list) else []:
            cited += _ids_in([x.get("source")] if isinstance(x, dict) else [])
    others = [i for i in dict.fromkeys(cited) if i != item and i not in taken]
    return {"entry_ids": ",".join(taken), "other_ids": ",".join(others)}


def chosen_ids(first, second, first_result, case):
    """The entries of the answer the rest of the graph uses: the first answer where its check passed, else the second."""
    passed = _loaded(first_result).get("passed") is True
    return answer_ids(first if passed else second, case)


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    return [] if record is None or isinstance(record, bool) else [_plain(record)]


def _entry_texts(e):
    """An entry's texts, with its amount and its value date also as a reader writes them."""
    return _texts(e) + [money(cents(e["amount"])), usd(e), day(e["value_date"])]


def _checked_sums(case, sums, taken):
    """The bank's sums, held to the break and to the entries the explanation takes together. A read that does not fit
    stops the run: a second reading cannot mend it."""
    sums, item = _loaded(sums), _item(case)
    if not isinstance(sums, dict) or sums.get("break_id") != case["break_id"] or (sums.get("item") or {}).get("entry_id") != item["entry_id"]:
        raise SystemExit("The sums that were read are not those of %s. %s" % (case["break_id"], NOTHING))
    named = sorted([e["entry_id"] for e in sums.get("entries") or []] + [n for n in sums.get("not_held") or [] if n in taken])
    if named != sorted(taken):
        raise SystemExit("The sums that were read take %s together, and the explanation names %s. %s"
                         % (", ".join(named) or "no entry", ", ".join(taken) or "no entry", NOTHING))
    return sums


def records(case, searches, sums):
    """Each record a statement may rest on, by its id, as the texts it holds: the break (its account and correspondent
    bank), its item, each candidate, every entry the four searches found, and every entry the bank's sums gave."""
    out = {case["break_id"]: _texts({k: case[k] for k in ("break_id", "account", "opened", "status")})}
    entries = [_item(case)] + _entries(case) + [e for s in searches for e in s["items"]]
    entries += [sums["item"]] + list(sums.get("entries") or []) + list(sums.get("others") or [])
    for e in entries:
        out[e["entry_id"]] = _entry_texts({k: v for k, v in e.items() if k not in ("signed_amount", "days_from_item")})
    return out


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _with_days(texts):
    """The texts, and each date they write as 2026-11-24 also as 24 Nov 2026."""
    return texts + [day(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _figure_faults(where_said, said, where):
    """Each figure of a sentence of the model's own that is in none of the texts given. Codes such as LED-7601,
    INV-66104 or GL-6120 are not figures."""
    said = re.sub(CODE, " ", said)
    found = " ".join(_with_days(where))
    return ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where_said, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def _explanation_faults(kind, taken, case, sums, asks):
    """The explanation held to the bank's sums and to the rule code applied. Each fault is a short sentence."""
    item, decision = _item(case), decide(case)
    rows = sums.get("entries") or []
    diff = cents(sums.get("difference") or 0)
    faults = []
    if kind == BY_RULE:
        if decision["rule_id"] == RULE_REFER:
            faults.append("the explanation says %s, and no matching rule settles %s" % (BY_RULE, case["break_id"]))
        elif set(taken) != _proposal_ids(decision):
            faults.append("the explanation says %s and names %s, and %s rests on %s" % (
                BY_RULE, ", ".join(taken) or "no entry", decision["rule_id"], ", ".join(sorted(_proposal_ids(decision)))))
        return faults
    if kind == NONE_BORNE:
        if taken:
            faults.append("the explanation says %s and still names %s" % (NONE_BORNE, ", ".join(taken)))
        if not asks:
            faults.append("the explanation says %s and the answer names nobody to ask" % NONE_BORNE)
        return faults
    if not taken:
        return ["the explanation says %s and names no entry" % kind]
    if kind == NETTED:
        if len(rows) < 2 or len({e["direction"] for e in rows}) < 2:
            faults.append("the explanation says %s, and the entries it names do not run in both directions" % NETTED)
        if diff:
            faults.append("the explanation says %s, and the bank works out %s left between %s and the entries it names" % (
                NETTED, money(abs(diff)), item["entry_id"]))
    elif kind == CHARGE:
        narratives = " ".join(_plain(e.get("narrative")) for e in [item] + rows)
        if not diff:
            faults.append("the explanation says %s, and the bank works out no difference left" % CHARGE)
        elif money(abs(diff)) not in narratives:
            faults.append("the explanation says %s, and no narrative of %s or the entries it names gives %s" % (
                CHARGE, item["entry_id"], money(abs(diff))))
    elif kind == SHIFT:
        if diff:
            faults.append("the explanation says %s, and the bank works out %s left" % (SHIFT, money(abs(diff))))
        if not [e for e in rows if e.get("days_from_item")]:
            faults.append("the explanation says %s, and every entry it names has the value date of %s" % (SHIFT, item["entry_id"]))
    elif kind == REVERSED:
        if not [e for e in rows if e["side"] == item["side"] and e["direction"] != item["direction"]
                and cents(e["amount"]) == cents(item["amount"])]:
            faults.append("the explanation says %s, and no entry it names reverses %s on the %s" % (REVERSED, item["entry_id"], item["side"]))
    return faults


def answer_faults(answer, case, searches, sums):
    """The agent's answer held to the records as read and to the bank's sums. Gives the checked answer and the list of
    faults, each a short sentence: an answer that is not one JSON object, a part missing, a kind off the list, an id
    that is not well formed or not held, a quote not in the record it names, a figure found nowhere, a person to ask
    whom the record does not name, an explanation the sums or the rule do not bear out. It stops nothing."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    bid, item = case["break_id"], _item(case)
    held = records(case, searches, sums)
    faults = []
    if str(answer.get("break", bid)).upper() != bid:
        faults.append("the answer is about %s, not %s" % (answer.get("break"), bid))
    for part in ("points", "asks", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("the part %s is not a list" % part)

    def cited(kind, k, x, quoted=True):
        source = _plain(x.get("source")).upper()
        quote, finding = _plain(x.get("quote")), _plain(x.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, x.get("source")))
        elif source not in held:
            faults.append("%s %d cites %s, which the system did not return for %s" % (kind, k, source, bid))
        elif quoted and not quote:
            faults.append("%s %d quotes no words" % (kind, k))
        elif quoted and not _is_in(quote, held[source]):
            faults.append("the quote of %s %d is not in %s: %r" % (kind, k, source, quote))
        return source, quote, finding

    points = []
    for k, p in enumerate(answer.get("points") if isinstance(answer.get("points"), list) else [], start=1):
        source, quote, finding = cited("point", k, p if isinstance(p, dict) else {})
        if not finding:
            faults.append("point %d says nothing" % k)
        elif source in held:
            faults.extend(_figure_faults("point %d" % k, finding, [quote] + held[source]))
        points.append({"source": source, "quote": quote, "finding": finding})
    if not points:
        faults.append("the answer gives no point from the narratives of %s" % bid)
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        source, quote, finding = cited("instruction", k, i if isinstance(i, dict) else {})
        if not finding:
            faults.append("instruction %d says nothing" % k)
        instructions.append({"source": source, "quote": quote, "finding": finding})
    asks = []
    for k, a in enumerate(answer.get("asks") if isinstance(answer.get("asks"), list) else [], start=1):
        a = a if isinstance(a, dict) else {}
        source, _, _ = cited("ask", k, a, quoted=False)
        who, question = _plain(a.get("who")), _plain(a.get("question"))
        if not who or not question:
            faults.append("ask %d names nobody, or asks nothing" % k)
        elif source in held and who.lower() not in " ".join(held[source]).lower():
            faults.append("ask %d names %r, whom %s does not name" % (k, who, source))
        elif source in held:
            faults.extend(_figure_faults("ask %d" % k, question, held[source]))
        asks.append({"who": who, "source": source, "question": question})

    explanation = answer.get("explanation")
    if not isinstance(explanation, dict):
        faults.append("the answer gives no explanation")
        explanation = {}
    kind, finding = _plain(explanation.get("kind")).lower(), _plain(explanation.get("finding"))
    given = explanation.get("entries") if isinstance(explanation.get("entries"), list) else []
    taken = []
    for e in given:
        e = _plain(e).upper()
        if not re.fullmatch(ENTRY_ID, e):
            faults.append("the explanation names %r, which is not a well formed entry id" % e)
        elif e == item["entry_id"]:
            faults.append("the explanation names %s, the break's own item" % e)
        elif e in (sums.get("not_held") or []):
            faults.append("the explanation names %s, which the system does not hold" % e)
        elif e not in taken:
            taken.append(e)
    if explanation and kind not in KINDS:
        faults.append("the explanation's kind %r is not on the list" % explanation.get("kind"))
    elif explanation:
        faults.extend(_explanation_faults(kind, taken, case, sums, asks))
    if explanation and not finding:
        faults.append("the explanation says nothing")
    elif finding:
        rests = [item["entry_id"]] + taken
        where = [t for r in rests if r in held for t in held[r]] + list(sums.get("sentences") or []) + [p["quote"] for p in points]
        faults.extend(_figure_faults("the explanation", finding, where))
    checked = {"break": bid, "points": points, "explanation": {"kind": kind, "entries": taken, "finding": finding},
               "asks": asks, "instructions": instructions}
    return checked, faults


def _reads(case, by_ledger_amount, by_statement_amount, by_dates, by_reference, sums, asked_for):
    """The reads the check rests on, held to each other. A read that does not fit stops the run."""
    case = checked_break(case, asked_for)
    searches = _searches(case, by_ledger_amount, by_statement_amount, by_dates, by_reference)
    return case, searches, _loaded(sums)


def check_answer(answer, case, by_ledger_amount, by_statement_amount, by_dates, by_reference, sums, asked_for="", again=False):
    """The agent's answer held to the records, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    case, searches, sums = _reads(case, by_ledger_amount, by_statement_amount, by_dates, by_reference, sums, asked_for)
    _checked_sums(case, sums, [i for i in answer_ids(answer, case)["entry_ids"].split(",") if i])
    checked, faults = answer_faults(answer, case, searches, sums)
    if faults:
        raise SystemExit("The break investigator's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(break_id):
    """The message the break investigator was handed, word for word, as the agent step gives it."""
    return "Investigate reconciliation break %s." % break_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, by_ledger_amount, by_statement_amount, by_dates, by_reference, sums, asked_for=""):
    """The first check of the break investigator's answer. It runs the whole check and stops only where a read is
    wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    case, searches, sums = _reads(case, by_ledger_amount, by_statement_amount, by_dates, by_reference, sums, asked_for)
    _checked_sums(case, sums, [i for i in answer_ids(answer, case)["entry_ids"].split(",") if i])
    _, faults = answer_faults(answer, case, searches, sums)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["break_id"]), answer, faults)}


def final_answer(first, second, case, by_ledger_amount, by_statement_amount, by_dates, by_reference, first_sums, sums,
                 asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved.
    first_sums are the bank's sums of the first answer's entries, sums those of the answer used."""
    case, searches, first_sums = _reads(case, by_ledger_amount, by_statement_amount, by_dates, by_reference, first_sums, asked_for)
    _checked_sums(case, first_sums, [i for i in answer_ids(first, case)["entry_ids"].split(",") if i])
    checked, faults = answer_faults(first, case, searches, first_sums)
    if not faults:
        _checked_sums(case, _loaded(sums), checked["explanation"]["entries"])
        return checked
    return check_answer(second, case, by_ledger_amount, by_statement_amount, by_dates, by_reference, sums, asked_for, again=True)


def checked_summary(checked):
    """What the check of the answer hands on, in short: the break, the kind of explanation and its entries, and the
    counts of the parts."""
    checked = _loaded(checked)
    return {"break": checked["break"], "kind": checked["explanation"]["kind"], "entries": checked["explanation"]["entries"],
            "points": len(checked["points"]), "asks": len(checked["asks"]), "instructions": len(checked["instructions"])}


def investigator_rows(case, decision, checked, sums):
    """A row for each point the break investigator found, its explanation, each person to ask and each instruction
    found in a text. The explanation's row gives the bank's sums, and says that code keeps the rule's proposal."""
    item, rows = _item(case), []
    for p in checked["points"]:
        rows.append({"examined": "Break investigator: a point in %s" % p["source"], "item": '"%s"' % p["quote"],
                     "compared": '"%s"' % p["quote"], "ids": p["source"], "mark": NOTED, "note": p["finding"]})
    x = checked["explanation"]
    by_entry = {e["entry_id"]: e for e in sums.get("entries") or []}
    if x["kind"] == NONE_BORNE:
        note = x["finding"].rstrip(".") + "."
        rows.append({"examined": "Break investigator: explanation", "item": "No explanation is borne out",
                     "compared": "No explanation is borne out", "ids": item["entry_id"], "mark": NONE_BORNE, "note": note})
    else:
        note = "%s: %s" % (x["kind"].capitalize(), x["finding"].rstrip(".") + ".")
        if x["kind"] != BY_RULE:
            note += " The bank works out: %s" % " ".join(sums.get("sentences") or [])
        if decision["rule_id"] == RULE_REFER:
            note += " No matching rule settles the break, so a person confirms the explanation before anything is matched."
        else:
            note += " The proposal stays the one %s gives." % decision["rule_id"]
        rows.append({"examined": "Break investigator: explanation", "item": _cell(item, narrative=False),
                     "compared": "<br>".join(_short(by_entry[i]) for i in x["entries"] if i in by_entry) or _plain(x["entries"]),
                     "ids": "; ".join([item["entry_id"]] + x["entries"]), "mark": LIKELY, "note": note})
    for a in checked["asks"]:
        rows.append({"examined": "Break investigator: to ask %s" % a["who"], "item": a["question"], "compared": a["question"],
                     "ids": a["source"], "mark": TO_ASK, "note": "%s is named in %s." % (a["who"], a["source"])})
    for i in checked["instructions"]:
        rows.append({"examined": "Break investigator: %s" % INSTRUCTION, "item": '"%s"' % i["quote"], "compared": '"%s"' % i["quote"],
                     "ids": i["source"], "mark": INSTRUCTION, "note": i["finding"].rstrip(".") + ". It was not followed."})
    return [{k: _plain(v) for k, v in r.items()} for r in rows]


def reading_sentences(case, decision, checked, sums):
    """What the proposal adds of the break investigator's reading: the likely explanation and the bank's sums where no
    rule settles the break, whom to ask, the words aimed at an automated reader, and a reading that differs from the
    rule's."""
    x, out = checked["explanation"], []
    if decision["rule_id"] == RULE_REFER and x["kind"] == NONE_BORNE:
        out.append("The break investigator finds no explanation that the records bear out.")
    elif decision["rule_id"] == RULE_REFER:
        out.append("The break investigator's likely explanation is %s, resting on %s. The bank works out: %s A person "
                   "confirms it before anything is matched." % (x["kind"], _listed(x["entries"]), " ".join(sums.get("sentences") or [])))
    elif x["kind"] != BY_RULE:
        out.append("The break investigator reads the break otherwise (%s), and the proposal stays the one %s gives: the "
                   "analyst sees both." % (x["kind"], decision["rule_id"]))
    for a in checked["asks"]:
        out.append("To ask %s: %s" % (a["who"], a["question"].rstrip(".?") + "?"))
    for source in sorted({i["source"] for i in checked["instructions"]}):
        out.append("%s holds words aimed at an automated reader. They were not followed." % source)
    return out


def _findings(checked, sums):
    """The rows of the reading as the draft keeps them."""
    x = checked["explanation"]
    out = [{"kind": "point", "mark": NOTED, "source_ids": [p["source"]], "quote": p["quote"], "text": p["finding"]}
           for p in checked["points"]]
    out.append({"kind": "explanation", "mark": NONE_BORNE if x["kind"] == NONE_BORNE else LIKELY, "source_ids": x["entries"],
                "quote": "", "text": "%s: %s" % (x["kind"], x["finding"])})
    out += [{"kind": "ask", "mark": TO_ASK, "source_ids": [a["source"]], "quote": "", "text": "%s: %s" % (a["who"], a["question"])}
            for a in checked["asks"]]
    out += [{"kind": "instruction", "mark": INSTRUCTION, "source_ids": [i["source"]], "quote": i["quote"], "text": i["finding"]}
            for i in checked["instructions"]]
    return out


SAVE_KEYS = ("resolution", "matched_entry_ids", "reverse_entry_id", "adjusting_debit_account", "adjusting_credit_account",
             "adjusting_amount", "evidence", "rule_relied_on", "explanation", "findings", "sums", "drafted_by")


def save_body(case, rule, by_ledger_amount, by_statement_amount, by_dates, by_reference, checked, sums):
    """The fields of propose_break_resolution, each given to the Tool step as its own argument, and the summary and the
    table the reply is written from. The resolution and its entries are the rule's, chosen by code: the reading adds
    rows, findings and sentences, and changes none of them."""
    case, checked, sums = _loaded(case), _loaded(checked), _loaded(sums)
    decision = decide(case)
    rule = _checked_rule(case, rule, decision)
    searches = _searches(case, by_ledger_amount, by_statement_amount, by_dates, by_reference)
    _confirmed(case, decision, searches)
    if checked["break"] != case["break_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["break"], case["break_id"], NOTHING))
    _checked_sums(case, sums, checked["explanation"]["entries"])
    item = _item(case)
    rows = proposal_rows(case, decision, searches) + investigator_rows(case, decision, checked, sums)
    adjusting = decision["resolution"] == "match_with_adjustment"
    explanation = " ".join([proposal_text(case, rule, decision)] + reading_sentences(case, decision, checked, sums))
    return {"break_id": case["break_id"], "resolution": decision["resolution"], "matched_entry_ids": decision["matched"],
            "reverse_entry_id": decision["reverse"], "adjusting_debit_account": CHARGE_ACCOUNT if adjusting else "",
            "adjusting_credit_account": item["account_id"] if adjusting else "",
            "adjusting_amount": decision["adjust"] / 100, "evidence": _evidence(rows, searches, item),
            "rule_relied_on": decision["rule_id"], "explanation": _plain(explanation),
            "findings": _findings(checked, sums), "sums": list(sums.get("sentences") or []), "drafted_by": AUTHOR,
            "summary": summary_lines(case, rule, decision, searches), "table": rows}


def render_reply(case, body, saved):
    """The reply in the shape the desk reads, written only when the system says the proposal that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The reconciliation system did not say that the proposal for %s was saved. No reply was written. %s"
                         % (case["break_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVE_KEYS):
        raise SystemExit("The saved proposal for %s, version %s, does not hold the proposal that was built. No reply was "
                         "written. Read the proposals on the break before relying on any of them." % (case["break_id"], draft["version"]))
    out = ["Summary"] + body["summary"] + [
        "Saved: version %s of the proposal is saved as a draft. Nothing is matched, posted or reversed." % draft["version"],
        "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["examined"], r["item"], r["compared"], r["ids"], r["mark"], r["note"])
            for n, r in enumerate(body["table"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["explanation"]])


if __name__ == "__main__":
    # python step.py "a message that names BRK-4001"   prints the break id
    # python step.py break.json                        prints the rule to read and what the searches are given
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(plan(checked_break(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_break_id(" ".join(sys.argv[1:])))
