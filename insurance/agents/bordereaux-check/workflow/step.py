"""Bordereaux Check, the code steps of the workflow. Plain Python, standard library only.

The reinsurance system measures every row of a bordereau against every term that turns on a figure or a date, adds the
totals again, counts the rows and finds a row declared twice on the same bordereau. What the rows say in words is left
for reading. The bordereau reader, a published model agent with the plain reads of the reinsurance system, reads the
bordereau as it was sent, the binder or treaty as text and, where it chooses, the earlier bordereaux under the same
contract. It answers with one JSON object: a finding for each row whose words give a difference (a risk the terms
exclude, a description that does not fit its class code, a place outside the territory, a row that repeats a row of an
earlier bordereau), each with the row's words and the term's words quoted, and any words in a row that try to instruct
it. These functions are the controls around it: they hold the answer to what the graph read, build the draft and write
the reply.

find_bordereau_id(message)                                  the one bordereau id in the message
prepare(read, listed, asked_for)                            holds the reads to the bordereau asked for
first_check(answer, read, listed, asked_for)                the first check: whether it passed, the faults, and the
                                                            message of the second reading
final_answer(first, second, read, listed, asked_for)        the answer the rest of the graph uses: the first where it
                                                            passed, else the second, held to the same check
save_body(read, checked)                                    the body of save_bordereau_differences
render_reply(read, checked, saved)                          the reply, once the system says the draft was saved

read is what get_bordereau returns, listed what list_bordereaux returns and saved what save_bordereau_differences
returns. Every measured result, figure, total and count is the system's. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the reader once more, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

BORDEREAU_ID = r"\bBDX-\d{4}\b"
ID = r"\b[A-Z]{2,4}(?:-[A-Z]{1,3})?-\d{3,5}\b"
FIGURE = r"\d+(?:[.,]\d+)*"
# what is wrong, as save_bordereau_differences names it, for each check the system measures
KINDS = {"class": "class_not_allowed", "territory": "outside_territory", "maximum_line": "over_maximum_line",
         "period": "outside_period", "commission": "wrong_commission", "share": "wrong_share",
         "claims_authority": "over_claims_authority", "row_total": "total_does_not_add_up",
         "declared_once": "duplicate_row", "machinery_age": "excluded_risk"}
ON_A_LIMIT = ("maximum_line", "claims_authority", "machinery_age")   # checks where a figure on the limit is within
# The marks of a finding read from the words of a row: what is wrong as the save names it, the headings of the term
# it rests on, the mark of the table, and the check of the system that measures the same thing, where one does.
EXCLUDED = "excluded risk"
CLASS = "does not fit its class"
PLACE = "outside the territory"
REPEAT = "repeats an earlier row"
MARKS = {EXCLUDED: ("excluded_risk", ("Excluded risks",), "read from the description", None),
         CLASS: ("other", ("Classes allowed", "Class covered"), "read from the description", "class"),
         PLACE: ("outside_territory", ("Territory",), "read from the description", "territory"),
         REPEAT: ("duplicate_row", ("Bordereaux", "Cession lists"), "read against an earlier bordereau", "declared_once")}
BOUND = r"\b(more than|above) (\d+) (day|knot|year|metre)s?\b"      # a figure a group of the term asks for
UNIT_FIGURE = r"\b(\d+) (day|knot|year|metre)s?\b"                  # a figure a description states
QUOTE_WORDS = 2
QUOTE_ENDS = " .,;:!?\"'"
PARTS = ("read", "findings")       # the parts every answer holds
EXTRA_PARTS = ("instructions",)    # the part that may be left out when empty
AUTHOR = "Bordereaux Check (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the row or the terms again with your "
          "tools and copy the words exactly as they are written. Where a figure was refused, take it out of your sentence. "
          "Where a mark was refused, read the row again. Give the object and nothing else.")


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


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_bordereau_id(message):
    """The one bordereau id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(BORDEREAU_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one bordereau by its id, for example BDX-8701. It names %s. Nothing was checked or saved."
                         % (", ".join(found) if found else "none"))
    return found[0]


def checked_read(read, asked_for=""):
    """Stop unless the read is the bordereau asked for and holds together: the rows, the terms and the system's measure
    of the same rows."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("bordereau_id"):
        raise SystemExit("The bordereau was not read. %s" % NOTHING)
    bordereau_id = read["bordereau_id"]
    if asked_for and bordereau_id != asked_for:
        raise SystemExit("The message names %s and the bordereau that was read is %s. %s" % (asked_for, bordereau_id, NOTHING))
    rows, contract, m = read.get("rows"), read.get("contract"), read.get("measured")
    whole = isinstance(rows, list) and bool(rows) and all(isinstance(r, dict) and isinstance(r.get("row_number"), int) for r in rows) \
        and isinstance(contract, dict) and bool(contract.get("contract_id")) and isinstance(contract.get("terms"), list) \
        and all(isinstance(t, dict) and t.get("term") and t.get("heading") and t.get("text") for t in contract["terms"]) \
        and isinstance(read.get("sent_by"), dict) and isinstance(m, dict)
    if whole:
        numbers = [r["row_number"] for r in rows]
        terms = [str(t["term"]) for t in contract["terms"]]
        measured, found, totals, due = m.get("rows"), m.get("differences_measured"), m.get("totals"), m.get("premium_due")
        counted, reading = m.get("counted"), m.get("excluded_risks_for_reading")
        whole = len(set(numbers)) == len(numbers) and m.get("bordereau_id") == bordereau_id and m.get("contract_id") == contract["contract_id"] \
            and isinstance(measured, list) and [r.get("row_number") for r in measured if isinstance(r, dict)] == numbers \
            and all(r.get("reference") and r.get("result") in ("within", "outside") and isinstance(r.get("checks"), list) for r in measured) \
            and isinstance(found, list) and all(isinstance(x, dict) and x.get("row_number") in numbers and str(x.get("term")) in terms
                                                and x.get("check") in KINDS and x.get("sentence") for x in found) \
            and isinstance(totals, dict) and isinstance(totals.get("adds_up"), bool) and bool(totals.get("sentence")) \
            and (totals["adds_up"] or str(totals.get("term")) in terms) \
            and (due is None or (isinstance(due, dict) and bool(due.get("sentence")) and isinstance(due.get("late"), bool)
                                 and (not due["late"] or str(due.get("term")) in terms))) \
            and isinstance(counted, dict) and isinstance(counted.get("rows"), int) and isinstance(counted.get("rows_within_every_measured_term"), int) \
            and (reading is None or (isinstance(reading, dict) and str(reading.get("term")) in terms and bool(reading.get("text"))))
    if whole:
        outside = {r["row_number"] for r in measured if r["result"] == "outside"}
        whole = outside == {x["row_number"] for x in found}
    if not whole:
        raise SystemExit("Bordereau %s cannot be read whole: the rows, the terms of the binder or treaty or the system's measure "
                         "is missing or does not hold together. %s" % (bordereau_id, NOTHING))
    return read


def earlier_of(read, listed):
    """The bordereaux of the same kind sent earlier under the same binder or treaty, from the list of bordereaux, each by
    its id, in the order of the months they cover. The list must hold the bordereau that was read, with the same rows."""
    listed = _loaded(listed)
    items = listed.get("items") if isinstance(listed, dict) else None
    if not isinstance(items, list) or not all(isinstance(b, dict) and b.get("bordereau_id") and isinstance(b.get("rows"), list) for b in items):
        raise SystemExit("The list of bordereaux was not read. %s" % NOTHING)
    mine = next((b for b in items if b["bordereau_id"] == read["bordereau_id"]), None)
    if not mine or mine.get("rows") != read["rows"] or mine.get("contract_id") != read["contract"]["contract_id"]:
        raise SystemExit("The list of bordereaux does not hold bordereau %s as it was read. %s" % (read["bordereau_id"], NOTHING))
    earlier = [b for b in items if b.get("contract_id") == mine["contract_id"] and b.get("kind") == mine.get("kind")
               and str(b.get("period_end")) < str(mine.get("period_start"))]
    return {b["bordereau_id"]: b for b in sorted(earlier, key=lambda b: str(b.get("period_start")))}


def prepare(read, listed, asked_for=""):
    """What the step that checks the reads hands on: the bordereau, its binder or treaty, its rows and the earlier
    bordereaux of the same kind under the same contract."""
    read = checked_read(read, asked_for)
    groups_for_reading(read)
    return {"bordereau_id": read["bordereau_id"], "contract_id": read["contract"]["contract_id"],
            "rows": [r["row_number"] for r in read["rows"]], "earlier_bordereaux": list(earlier_of(read, listed))}


def groups_for_reading(read):
    """The groups of the excluded risks term, each in the term's own words. Empty where the system gives no such term
    for this bordereau. Where the system measures the age of machinery, the group for it is left out: that result is
    the system's."""
    reading = read["measured"].get("excluded_risks_for_reading")
    if not reading:
        return []
    text = " ".join(str(reading["text"]).split())
    listed = text.split(": ", 1)[1].rstrip(".") if ": " in text else ""
    groups = [g.strip() for g in listed.split("; ") if g.strip()]
    if len(groups) < 2 or len(set(groups)) != len(groups):
        raise SystemExit("Term %s of %s cannot be read as a list of excluded groups, so no description was read. %s"
                         % (reading["term"], read["contract"]["contract_id"], NOTHING))
    limits = {c.get("limit") for r in read["measured"]["rows"] for c in r["checks"] if c.get("check") == "machinery_age"}
    if limits:
        by_age = [g for g in groups if len(limits) == 1 and "%s years" % list(limits)[0] in g]
        if len(by_age) != 1:
            raise SystemExit("The system measures the age of machinery, and the group of term %s it measures cannot be told from the "
                             "others, so no description was read. %s" % (reading["term"], NOTHING))
        groups.remove(by_age[0])
    return groups


def quoted_from(quote, text):
    """True where the quote stands in the text word for word and starts and ends on whole words."""
    at = text.find(quote) if quote else -1
    while at >= 0:
        before, after = text[at - 1:at], text[at + len(quote):at + len(quote) + 1]
        if not (before.isalnum() and quote[0].isalnum()) and not (after.isalnum() and quote[-1].isalnum()):
            return True
        at = text.find(quote, at + 1)
    return False


def figure_fault(group, words):
    """Where a group asks for one figure (more than a number of days, above a number of knots) the words quoted from the
    description must state a figure in that unit, and it must be above the figure of the term. Returns the fault."""
    bounds = re.findall(BOUND, group)
    if len(bounds) != 1:
        return ""
    how, asked, unit = bounds[0][0], int(bounds[0][1]), bounds[0][2]
    same = [int(n) for n, u in re.findall(UNIT_FIGURE, words) if u == unit]
    if not same:
        return "the group asks for %s %d %ss and the words quoted state no figure in %ss" % (how, asked, unit, unit)
    if max(same) <= asked:
        return "the group asks for %s %d %ss and the words quoted state %d" % (how, asked, unit, max(same))
    return ""


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: 520,000.00 and 520000.0 are one figure."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _record_text(row):
    """What a row records, as text, for the figures a sentence of the reader may take from it: every value, with every
    date written out as well."""
    parts = ["row %s" % row.get("row_number")]
    for value in row.values():
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            parts.append(long_date(value))
        elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
            parts.append(str(value))
    return " ".join(parts)


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The bordereau reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The bordereau reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The bordereau reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _number(value):
    """A row number as the reader gives it: a whole number, or the digits of one written as text."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    text = _plain(value)
    return int(text) if text.isdigit() else None


def answer_faults(answer, read, earlier):
    """The reader's answer held to what the graph read. Gives the checked answer and the list of faults, each a short
    sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    bid, contract, m = read["bordereau_id"], read["contract"], read["measured"]
    cid, faults = contract["contract_id"], []
    rows = {r["row_number"]: r for r in read["rows"]}
    measured = {r["row_number"]: r for r in m["rows"]}
    terms = {str(t["term"]): t for t in contract["terms"]}
    groups = groups_for_reading(read)
    if _plain(answer.get("bordereau", bid)).upper() != bid:
        faults.append("the answer is about %s, not %s" % (answer.get("bordereau"), bid))
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given

    seen_read = [_plain(x).upper() for x in lists["read"]]
    for x in sorted({x for x in seen_read if x not in [bid, cid] + list(earlier)}):
        faults.append("%s is not this bordereau, its binder or treaty, or an earlier bordereau of the same kind under it" % x)
    for x in sorted({x for x in seen_read if seen_read.count(x) > 1}):
        faults.append("%s is given %d times among those read" % (x, seen_read.count(x)))
    for x in [bid, cid] + list(earlier):
        if x not in seen_read:
            faults.append("%s is not among those read" % x)

    def entries(part, what):
        given = [x for x in lists[part] if isinstance(x, dict)]
        if len(given) != len(lists[part]):
            faults.append("an entry of the part %s is not an object" % part)
        return [("%s %d" % (what, k), x) for k, x in enumerate(given, start=1)]

    def held_row(where, x):
        number = _number(x.get("row"))
        if number not in rows:
            faults.append("%s names %s, which is not a row of %s" % (where, x.get("row") if x.get("row") is not None else "no row", bid))
            return None
        if _plain(x.get("reference")).upper() != measured[number]["reference"].upper():
            faults.append("row %s is given the reference %s and the bordereau says %s" % (number, x.get("reference"), measured[number]["reference"]))
        return number

    def quote_of(where, value, text):
        quote = _bare(value)
        if len(quote.split()) < QUOTE_WORDS or not quoted_from(quote, _plain(text)):
            faults.append("the quote of %s is not in its source word for word, in at least %d whole words: %r" % (where, QUOTE_WORDS, quote))
        return quote

    found, seen = [], set()
    for where, x in entries("findings", "finding"):
        number = held_row(where, x)
        if number is None:
            continue
        mark = _plain(x.get("mark")).lower()
        if mark not in MARKS:
            faults.append('row %s has the mark "%s", which is not one of: %s' % (number, x.get("mark"), ", ".join(MARKS)))
            continue
        if (number, mark) in seen:
            faults.append("row %s is given the mark %s more than once" % (number, mark))
            continue
        seen.add((number, mark))
        where = "the finding on row %s" % number
        kind, headings, _, check = MARKS[mark]
        row = rows[number]
        term = _plain(x.get("term")).lower().replace("term", "").strip()
        right = [str(t["term"]) for t in contract["terms"] if t["heading"] in headings]
        if term not in right:
            faults.append("%s marks %s, and rests on term %s, not on term %s of %s" % (where, mark, term or "(none)", " or ".join(right) or "(none)", cid))
            continue
        system = next((c for c in measured[number]["checks"] if c.get("check") == check), None) if check else None
        if system and system.get("result") == "outside":
            faults.append("the system measures row %s against term %s already: a measured difference is the system's" % (number, system.get("term")))
            continue
        quote = quote_of(where, x.get("quote"), row.get("description"))
        wording = quote_of("the term of %s" % where, x.get("wording"), terms[term]["text"])
        sources = [quote, wording, _record_text(row), terms[term]["text"]]
        held_ids = {bid, cid, measured[number]["reference"].upper()}
        earlier_id, match, place = "", None, ""
        if mark == EXCLUDED:
            if not groups:
                faults.append("%s marks an excluded risk, and the system gives no excluded risks to read on %s" % (where, bid))
            else:
                inside = [g for g in groups if wording and wording in g]
                if not inside:
                    faults.append("the term of %s quotes no group the term excludes, or the group whose age the system measures" % where)
                elif figure_fault(inside[0], quote):
                    faults.append("for row %s %s" % (number, figure_fault(inside[0], quote)))
        elif mark in (CLASS, PLACE) and not system:
            faults.append("%s marks %s, and the row gives no %s" % (where, mark, check))
        elif mark == PLACE:
            place = _plain(x.get("place"))
            if place and place == system.get("measured"):
                faults.append("the system measures row %s against term %s from its country, %s, and finds it inside: the territory is the system's"
                              % (number, system.get("term"), place))
            elif not place or place not in quote:
                faults.append("%s names the place %s, which is not in the words quoted" % (where, place or "(none)"))
            elif place in (system.get("limit") or []):
                faults.append("%s is inside the territory of %s for row %s, as the system measures it" % (place, cid, number))
        elif mark == REPEAT:
            earlier_id, match = _plain(x.get("earlier")).upper(), _number(x.get("match"))
            first = earlier.get(earlier_id)
            if not first:
                faults.append("%s names %s, which is not an earlier bordereau of the same kind under %s" % (where, earlier_id or "no bordereau", cid))
            else:
                held_ids.add(earlier_id)
                other = next((r for r in first["rows"] if r.get("row_number") == match), None)
                if not other:
                    faults.append("%s names row %s of %s, which it does not hold" % (where, x.get("match"), earlier_id))
                else:
                    sources.append(_record_text(other))
                    held_ids.add(str(other.get("certificate") or other.get("claim_reference") or other.get("policy_reference") or "").upper())
                    if _plain(other.get("insured")).lower() != _plain(row.get("insured")).lower():
                        faults.append("row %s is said to repeat row %s of %s, and the insured is not the same" % (number, match, earlier_id))
                    elif not quoted_from(quote, _plain(other.get("description"))):
                        faults.append("the quote of %s is not in the description of row %s of %s" % (where, match, earlier_id))
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        held = {value for source in sources for _, value in _figures(source)}
        for written, value in _figures(finding):
            if value not in held:
                faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))
        for named in sorted(set(re.findall(ID, finding.upper())) - held_ids):
            faults.append("%s names %s, which is not the row, its bordereau, its binder or treaty or the row it repeats" % (where, named))
        found.append({"row_number": number, "reference": measured[number]["reference"], "mark": mark, "kind": kind, "term": term,
                      "quote": quote, "wording": wording, "finding": finding, "earlier": earlier_id, "match": match, "place": place})

    instructions = []
    for where, x in entries("instructions", "instruction"):
        number = _number(x.get("row"))
        if number not in rows:
            faults.append("%s names %s, which is not a row of %s" % (where, x.get("row"), bid))
            continue
        quote = quote_of("%s on row %s" % (where, number), x.get("quote"), rows[number].get("description"))
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s on row %s says nothing in its finding" % (where, number))
        instructions.append({"row_number": number, "quote": quote, "finding": finding})
    order = list(MARKS)
    found.sort(key=lambda f: (f["row_number"], order.index(f["mark"])))
    checked = {"bordereau": bid, "read": [x for x in [bid, cid] + list(earlier) if x in seen_read], "findings": found,
               "instructions": instructions}
    return checked, faults


def check_answer(answer, read, listed, asked_for="", again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    read = checked_read(read, asked_for)
    checked, faults = answer_faults(answer, read, earlier_of(read, listed))
    if faults:
        raise SystemExit("The bordereau reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(bordereau_id):
    """The message the bordereau reader was handed, word for word, as the agent step gives it."""
    return "Check bordereau %s." % bordereau_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, read, listed, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    read = checked_read(read, asked_for)
    _, faults = answer_faults(answer, read, earlier_of(read, listed))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(read["bordereau_id"]), answer, faults)}


def final_answer(first, second, read, listed, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    read = checked_read(read, asked_for)
    checked, faults = answer_faults(first, read, earlier_of(read, listed))
    if not faults:
        return checked
    return check_answer(second, read, listed, asked_for, again=True)


def differences(read, checked):
    """Every table row above the closing row, in the table's order: the system's measured differences, the totals where
    they do not add up, the premium where it is late, then the reader's findings in the bordereau's order."""
    m, contract = read["measured"], read["contract"]
    heading = {str(t["term"]): t["heading"] for t in contract["terms"]}
    rows = {r["row_number"]: r for r in m["rows"]}

    def entry(number, kind, term, mark, finding, what=""):
        term = str(term)
        if number:
            cell, name = "Row %s: %s, %s" % (number, rows[number]["reference"], rows[number].get("insured", "")), "row %s" % number
        else:
            cell, name = what.capitalize(), what
        return {"row_number": number, "kind": kind, "term": term, "term_cell": "%s: %s" % (term, heading[term]), "mark": mark,
                "finding": finding, "row_cell": cell, "name": name,
                "says": "row %s (%s) differs from term %s, %s" % (number, rows[number]["reference"], term, heading[term]) if number else ""}

    out = []
    for x in m["differences_measured"]:
        out.append(entry(x["row_number"], KINDS[x["check"]], x["term"], "measured", x["sentence"]))
    if not m["totals"]["adds_up"]:
        out.append(entry(0, "total_does_not_add_up", m["totals"]["term"], "measured", m["totals"]["sentence"], "totals"))
        out[-1]["says"] = "the totals do not add up, term %s, %s" % (out[-1]["term"], heading[out[-1]["term"]])
    if m.get("premium_due") and m["premium_due"]["late"]:
        out.append(entry(0, "other", m["premium_due"]["term"], "measured", m["premium_due"]["sentence"], "premium"))
        out[-1]["says"] = "the net premium is late, term %s, %s" % (out[-1]["term"], heading[out[-1]["term"]])
    for f in _loaded(checked)["findings"]:
        said = '%s The row says: "%s". Term %s says: "%s".' % (f["finding"].rstrip(".") + ".", f["quote"], f["term"], f["wording"])
        if f["mark"] == REPEAT:
            said += " It repeats row %s of %s." % (f["match"], f["earlier"])
        out.append(entry(f["row_number"], f["kind"], f["term"], MARKS[f["mark"]][2], said))
        out[-1]["says"] = "row %s (%s) is read as %s, term %s, %s" % (f["row_number"], f["reference"], f["mark"], f["term"], heading[f["term"]])
        out[-1]["read"] = f
    return out


def save_body(read, checked):
    """The body of save_bordereau_differences. Every note of a measured difference is the system's sentence; a finding
    of the reader keeps its words and the words it rests on."""
    read, checked = checked_read(read), _loaded(checked)
    if checked["bordereau"] != read["bordereau_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["bordereau"], read["bordereau_id"], NOTHING))
    found = differences(read, checked)
    counted, totals = read["measured"]["counted"], read["measured"]["totals"]
    if found:
        shows = "; ".join(e["says"] for e in found)
        shows = shows[0].upper() + shows[1:] + "."
    else:
        shows = "Every row is within every measured term, and no row's words give a difference."
    out = []
    for e in found:
        x = {"row_number": e["row_number"], "kind": e["kind"], "term": e["term"], "note": e["finding"]}
        f = e.get("read")
        if f:
            x.update(quote=f["quote"], wording=f["wording"])
            if f["mark"] == REPEAT:
                x.update(earlier_bordereau_id=f["earlier"], earlier_row_number=f["match"])
        out.append(x)
    body = {"overall": "differences_found" if found else "no_differences", "differences": out,
            "suggested_step": "a_person_queries_it_with_the_sender" if found else "no_action",
            "summary": "%d rows are on the bordereau, as the system counts them. %s %s" % (counted["rows"], shows, totals["sentence"]),
            "drafted_by": AUTHOR}
    if checked["instructions"]:
        body["words_aimed_at_a_reader"] = [{"row_number": x["row_number"], "quote": x["quote"],
                                            "finding": _plain(x["finding"].rstrip(".") + ". It was not followed.")}
                                           for x in checked["instructions"]]
    return body


def within_and_not_listed(read):
    """One sentence for each row the system says is exactly on a limit, or over the claims authority with an agreement
    reference: within, and not a difference. Found from the system's own check: within, with the measured figure not
    under the limit."""
    out = []
    for r in read["measured"]["rows"]:
        for c in r["checks"]:
            measured, limit = c.get("measured"), c.get("limit")
            numbers = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (measured, limit))
            if c.get("check") in ON_A_LIMIT and c.get("result") == "within" and numbers and measured >= limit:
                out.append("Row %s (%s) is within and is not listed: %s" % (r["row_number"], r["reference"], c["sentence"]))
    return out


def render_reply(read, checked, saved):
    """The reply for the reinsurance accountant. It is written only when the system says the draft was applied and the
    draft holds what was checked. Every figure of a measured row stands inside a sentence of the system."""
    read, saved, checked = checked_read(read), _loaded(saved), _loaded(checked)
    bordereau_id, m, contract = read["bordereau_id"], read["measured"], read["contract"]
    body, found = save_body(read, checked), differences(read, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The reinsurance system did not say that the draft for bordereau %s was saved. No reply was written." % bordereau_id)
    keys = ("row_number", "kind", "term", "quote", "wording", "earlier_bordereau_id", "earlier_row_number")
    kept = [tuple(x.get(k) for k in keys) for x in draft.get("differences") or [] if isinstance(x, dict)]
    stored = draft.get("measured_by_the_system") or {}
    if draft.get("overall") != body["overall"] or kept != [tuple(x.get(k) for k in keys) for x in body["differences"]] \
            or stored.get("differences_measured") != m["differences_measured"] or stored.get("totals_add_up") is not m["totals"]["adds_up"] \
            or draft.get("drafted_by") != AUTHOR or (draft.get("words_aimed_at_a_reader") or []) != (body.get("words_aimed_at_a_reader") or []):
        raise SystemExit("The saved draft for bordereau %s, version %s, does not hold the differences that were checked. No reply "
                         "was written. Read the drafts on the bordereau before relying on any of them." % (bordereau_id, draft["version"]))

    sender, role = read["sent_by"].get("name", ""), read["sent_by"].get("role", "")
    counted, totals = m["counted"], m["totals"]
    read_rows = [e for e in found if e.get("read")]
    result = {r["row_number"]: r["result"] for r in m["rows"]}

    if found:
        shows = "The check shows: %s." % "; ".join(e["says"] for e in found)
    else:
        shows = "Every row is within the terms, and no row's words give a difference."
    total_line = totals["sentence"]
    commission = totals.get("commission_at_the_rate_of_the_term")
    if commission and commission.get("difference") != 0:
        total_line += " " + commission["sentence"]
    if totals.get("without_the_rows_declared_twice"):
        total_line += " " + totals["without_the_rows_declared_twice"]["sentence"]
    summary = ["Summary",
               "Bordereau %s: %s, under %s (%s), sent by %s, %s, for %s to %s, received on %s."
               % (bordereau_id, read.get("kind_label", ""), contract["contract_id"], contract.get("title", ""), sender, role,
                  long_date(read["period_start"]), long_date(read["period_end"]), long_date(read["received_on"])),
               shows, total_line]
    if m.get("premium_due"):
        summary.append(m["premium_due"]["sentence"])
    summary.append("Read: %s." % ", ".join(checked["read"]))
    if checked["instructions"]:
        summary.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            'row %s: "%s"' % (x["row_number"], x["quote"]) for x in checked["instructions"]))
    summary.append("To decide: the reinsurance accountant decides what is queried with the sender, %s." % sender if found
                   else "To decide: there is nothing for the reinsurance accountant to decide.")
    summary.append("Saved: the draft list of differences was saved as version %s." % draft["version"])

    closing = ["%d of %d rows are within every measured term, as the system counts them."
               % (counted["rows_within_every_measured_term"], counted["rows"])]
    for e in read_rows:
        if result[e["row_number"]] == "within":
            closing.append("The count is of the measured terms only: row %s is in it and is listed above from its words." % e["row_number"])
    closing += within_and_not_listed(read)
    closing.append("No other row's words give a difference." if read_rows else "No row's words give a difference.")
    table = [(e["row_cell"], e["term_cell"], e["mark"], e["finding"]) for e in found]
    table.append(("Rows within terms", "-", "within terms", " ".join(closing)))

    if found:
        named = []
        for e in found:
            at = next((x for x in named if e["row_number"] and x[0] == e["name"]), None)
            if at:
                at[1].append(e["term"])
            else:
                named.append((e["name"], [e["term"]]))
        proposal = "query with the sender: %s, for the reinsurance accountant to decide" % "; ".join(
            "%s (%s)" % (name, ", ".join("term %s" % t for t in terms)) for name, terms in named)
    else:
        proposal = "no differences: %s is within the terms of %s" % (bordereau_id, contract["contract_id"])

    out = summary + ["", "Draft bordereau differences. For the reinsurance accountant. Not issued.", "",
                     "| # | Row | Term | Mark | Finding |", "|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in cells) + " |" for n, cells in enumerate(table, start=1)]
    out += ["", "Proposal: " + _plain(proposal)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names BDX-8701"   prints the bordereau id
    print(find_bordereau_id(" ".join(sys.argv[1:])))
