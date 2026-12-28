"""First Notice of Loss Intake, the code steps of the workflow. Plain Python, standard library only.

One model agent does the reading. The intake reader reads the loss report in the reporter's words, chooses how to
find the policy (by the number given, or by the reporter's name and address when the number is wrong or missing),
and writes the facts of the claim file in its own words: the claim type, the date of the loss, the place, what
happened, whether a person was injured and whether another party was involved, each with the words of the report it
rests on. Code holds the answer to the fixed reads of the graph: the loss report and the list of the insurer's
policies. Every quote is in the report letter for letter, the policy is one the insurer holds and its holder is the
reporter, the finding on the policy is the one the list of policies allows, and every date and figure of the model's
own sentences stands in the words it quotes. The claims system then works out the dates: whether the policy was in
force on the date of the loss, or why that was not checked. Code builds the claim file, chooses the proposal, and
writes the reply. A claims handler approves before any claim is registered.

find_report_id(message)                          the one loss report id in the message
check_reads(report, policies, asked_for)         holds the two reads to the report asked for, or stops
case_of(report, policies, asked_for)             the fixed reads as one case, held together, or stops
parse_answer(answer)                             the reader's answer as a dict
answer_faults(case, answer)                      the answer held to the case: the reading and its faults
first_answer_check(case, answer)                 the first check, and the message of the second reading
final_answer(case, first, second)                the reading the rest uses: the first where it passed, else the second
for_the_dates(reading)                           the policy and the date the claims system works the dates out for
claim_file(case, reading, dates)                 the eight rows, the proposal and the body of the save
save_body(case, reading, dates)                  the body of save_claim_file_draft
render_reply(case, reading, dates, saved)        the reply, in the shape the claims intake desk reads
draft_version(case, reading, dates, saved)       the body of register_claim, for the step after the approval

report is what get_loss_report returns, policies what search_policies returns with no text (every policy), answer the
agent step's text, dates what calculate_loss_report_dates returns and saved what save_claim_file_draft returns. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check stops nothing on a fault of the answer. It names the faults, and the graph hands them
back to the reader once, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used.
"""
import json
import re
import sys
from datetime import date

REPORT_ID = r"\bLR-\d{4}\b"
IDS = r"\b(?:POL|LR|CLM)-\d{4}\b"                       # an id of a policy, a loss report or a claim
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-[A-Z]?\d+)*\b"
CLAIM_TYPES = {"motor, damage to the insured vehicle": "motor_own_damage", "motor, theft of the insured vehicle": "motor_theft",
               "motor, accident involving another party": "motor_third_party", "home, escape of water": "home_escape_of_water",
               "home, theft": "home_theft", "home, fire": "home_fire"}
PRODUCTS = {"motor": "private_motor", "home": "home"}
ORDER = ("claim type", "date of the loss", "place", "what happened", "a person injured", "another party involved")
VALUES = {"claim type": tuple(CLAIM_TYPES) + ("not stated",), "place": ("given", "not given"), "what happened": ("given", "not given"),
          "a person injured": ("yes", "no", "not stated"), "another party involved": ("yes", "no", "not stated")}
NOT_GIVEN = ("not stated", "not given")                 # with these values an item quotes nothing
BY_NUMBER = "the number given"
BY_NAME = "found by name"
CANNOT_TELL = "cannot tell which"
NONE_FOUND = "none found"
FINDINGS = (BY_NUMBER, BY_NAME, CANNOT_TELL, NONE_FOUND)
ASK_FOR = {"claim type": "the claim type", "date of the loss": "the date of the loss", "place": "the place of the loss",
           "what happened": "what happened", "a person injured": "whether a person was injured",
           "another party involved": "whether another party was involved"}
PROPOSALS = {"register": "register the claim", "ask_the_reporter": "ask the reporter", "refer_to_a_handler": "refer to a handler"}
BARRED = (" claim is refused", " claim is declined", " claim is rejected", " will not be paid", " cover is accepted",
          " claim is accepted", " is registered", " been registered", " i have ", " i will ")   # words of a decision, after a space
PROSE_LIMIT = 300
AUTHOR = "First Notice of Loss Intake"
HEADING = "Draft claim file. For the claims handler. Not issued."
NOTHING = "Nothing was saved or registered."
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the report again with your tools and "
          "copy the words exactly as they are written. Give the object and nothing else.")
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


def _name(value):
    """A person's name for comparing: letter case and spacing set aside, nothing else."""
    return _plain(value).casefold()


def _words_of(value):
    """The quotes of a part: a list of texts, or one text."""
    if isinstance(value, list):
        return [_bare(w.get("words") if isinstance(w, dict) else w) for w in value]
    return [] if _empty(value) else [_bare(value)]


def _sentence(text):
    return text if text[-1:] in ".!?" else text + "."


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, SHORT_MONTHS[day.month - 1], day.year)


def find_report_id(message):
    """The one loss report id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    form's field, the event's message or the desk's whole message. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REPORT_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one loss report by its id, for example LR-3001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def check_reads(report, policies, asked_for=""):
    """The two reads held to the report asked for: the report must be the one asked for, new and with a reporter and a
    text, and the list of policies must have been read. Gives the report's id and its reporter."""
    report, policies = _loaded(report), _loaded(policies)
    if not isinstance(report, dict) or not report.get("loss_report_id"):
        raise SystemExit("The loss report was not read. %s" % NOTHING)
    rid = report["loss_report_id"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the loss report that was read is %s. %s" % (asked_for, rid, NOTHING))
    if report.get("status") != "new" or report.get("claim_id"):
        raise SystemExit("Loss report %s is not new: the claims system gives its status as %s%s, so no claim file was prepared. %s"
                         % (rid, _plain(report.get("status")) or "none", " and its claim as %s" % report["claim_id"] if report.get("claim_id") else "", NOTHING))
    if not _plain(report.get("reporter")) or not _plain(report.get("text")) or not report.get("received"):
        raise SystemExit("Loss report %s holds no reporter, no text or no date received, so no claim file was prepared. %s" % (rid, NOTHING))
    rows = policies.get("items") if isinstance(policies, dict) else None
    if not isinstance(rows, list) or not rows or policies.get("searched_for"):
        raise SystemExit("The list of the insurer's policies was not read whole, so no policy could be checked. %s" % NOTHING)
    return {"loss_report_id": rid, "reporter": _plain(report["reporter"])}


def case_of(report, policies, asked_for=""):
    """The fixed reads of the graph as one case. Reads that do not belong together stop the run."""
    check_reads(report, policies, asked_for)
    report, policies = _loaded(report), _loaded(policies)
    rows = {row["policy_id"]: row for row in policies["items"] if isinstance(row, dict) and row.get("policy_id")}
    return {"report": report, "policies": rows}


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
        raise SystemExit("The answer of the intake reader is not one JSON object. %s" % NOTHING)
    return answer


# ---------------------------------------------------------------- what the case holds

def given_number(report):
    """The policy number the reporter gave, as the report gives it, or empty."""
    return _plain(report.get("policy_number_given"))


def reporters_policies(case):
    """The policies whose holder is the reporter, by id."""
    reporter = _name(case["report"]["reporter"])
    return [pid for pid, row in case["policies"].items() if _name(row.get("holder")) == reporter]


def street_of(row):
    """The house number and street of a policy's address: the part before the first comma."""
    return _plain(row.get("address")).split(",")[0].strip()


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


def _date_of(value):
    """A date written as day, month and year in words, for example 25 Nov 2026, as YYYY-MM-DD; or None."""
    found = WORDS_DATE.fullmatch(_bare(value))
    if not found or not found.group(3):
        return None
    try:
        return date(int(found.group(3)), MONTHS[found.group(2).lower()], int(found.group(1))).isoformat()
    except ValueError:
        return None


# ---------------------------------------------------------------- the check

def _stop_on_outcome(case, answer):
    """The reader's own answer that it read nothing is its answer, not a fault a second reading mends."""
    if _plain(answer.get("outcome")).lower() != "read":
        raise SystemExit("The intake reader read nothing for loss report %s: %s %s"
                         % (case["report"]["loss_report_id"], _plain(answer.get("note")) or "it gave no reason.", NOTHING))


def _prose_faults(what, text, known, texts):
    """What is wrong with one piece of the model's own words: its length, a code, a stored date, an id not read, words
    of a decision, and a date or a figure that none of the texts it rests on holds."""
    faults = []
    if len(text) > PROSE_LIMIT:
        faults.append("%s is longer than %d characters" % (what, PROSE_LIMIT))
    if "_" in text:
        faults.append("%s holds a field name or a code with an underscore" % what)
    if ISO_DATE.search(text):
        faults.append("%s holds a date as the system stores it" % what)
    for found in sorted(set(re.findall(IDS, text)) - known):
        faults.append("%s names %s, which is not in what was read" % (what, found))
    for words in BARRED:
        if words in " " + text.lower():
            faults.append('%s says "%s", and a claim file decides nothing' % (what, words.strip()))
    for figure in _unfound(text, texts):
        faults.append('%s gives "%s", which the words it rests on do not hold' % (what, figure))
    return faults


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a shorter report


def _quote_faults(what, quotes, text):
    """Each quote of a part held to the report's text, letter for letter, end marks stripped. A quote says something:
    it is at least QUOTE_LEAST characters long, or the whole of a report that is shorter."""
    faults = []
    for words in quotes:
        if not words:
            faults.append("%s gives an empty quote" % what)
        elif words not in text:
            faults.append('the words "%s" of %s are not in the report' % (words, what))
        elif len(words) < QUOTE_LEAST and words != _bare(text):
            faults.append('the words "%s" of %s are fewer than %d characters, too few to show anything' % (words, what, QUOTE_LEAST))
    return faults


def _policy_faults(case, part, known, faults):
    """The policy part of the answer held to the list of policies. Gives it as checked."""
    report, policies = case["report"], case["policies"]
    text, reporter, number = _norm(report["text"]), _plain(report["reporter"]), given_number(report)
    mine = reporters_policies(case)
    given, finding, pid = _plain(part.get("given")).upper(), _plain(part.get("finding")).lower(), _plain(part.get("policy")).upper()
    pid = "" if _empty(pid) else pid
    given = "" if _empty(given) else given
    if given != number:
        faults.append('the policy number given is "%s", and the report gives %s' % (given, number or "none"))
    number_is_mine = number in mine
    if finding not in FINDINGS:
        faults.append('the finding on the policy is "%s", which is not one of: %s' % (finding, ", ".join(FINDINGS)))
    elif finding in (BY_NUMBER, BY_NAME):
        if pid not in policies:
            faults.append("the policy %s is not a policy the insurer holds" % (pid or "(none)"))
        elif _name(policies[pid].get("holder")) != _name(reporter):
            faults.append("the holder of %s is %s, not the reporter, %s" % (pid, _plain(policies[pid].get("holder")), reporter))
        elif finding == BY_NUMBER and pid != number:
            faults.append("the policy %s is said to be found by the number given, and the number given is %s" % (pid, number or "none"))
        elif finding == BY_NAME:
            if number_is_mine:
                faults.append("the number given, %s, is a policy of the reporter, so the finding is %s" % (number, BY_NUMBER))
            elif len(mine) > 1 and street_of(policies[pid]) not in text:
                faults.append("%d policies have the reporter, %s, as their holder (%s), and the report does not give the address of %s"
                              % (len(mine), reporter, ", ".join(mine), pid))
    else:
        if pid:
            faults.append('the finding on the policy is "%s" and still names the policy %s' % (finding, pid))
        if number_is_mine:
            faults.append("the number given, %s, is a policy of the reporter, so the finding is %s" % (number, BY_NUMBER))
        elif finding == CANNOT_TELL:
            named = [p for p in mine if street_of(policies[p]) in text]
            if len(mine) < 2:
                faults.append("the finding is %s, and %d policies have the reporter as their holder" % (CANNOT_TELL, len(mine)))
            elif named:
                faults.append("the finding is %s, and the report gives the address of %s" % (CANNOT_TELL, named[0]))
        elif finding == NONE_FOUND and mine:
            faults.append("the finding is %s, and the insurer holds %s with the reporter as holder" % (NONE_FOUND, ", ".join(mine)))
    quotes = _words_of(part.get("words"))
    faults += _quote_faults("the policy part", quotes, text)
    note = _plain(part.get("note"))
    if not note:
        faults.append("the note on the policy is empty")
    rows = [policies[p] for p in mine + ([number] if number in policies else []) + ([pid] if pid in policies else [])]
    texts = quotes + [_plain(r.get("address")) for r in rows] + [str(len(mine))]
    faults += _prose_faults("the note on the policy", note, known, texts)
    return {"given": number, "finding": finding, "policy_id": pid if finding in (BY_NUMBER, BY_NAME) else "", "note": note,
            "words": [q for q in quotes if q and q in text], "mine": mine}


def _item_faults(case, row, known, faults):
    """One item of the answer held to the report. Gives it as checked, or None when it cannot be read."""
    report = case["report"]
    text = _norm(report["text"])
    item, value = _plain(row.get("item")).lower(), _plain(row.get("value"))
    if item == "date of the loss":
        value = value.lower() if value.lower() == "not given" else value
        if value != "not given" and not _date_of(value):
            faults.append('the date of the loss is "%s", which is neither a date written like 25 Nov 2026 nor the words not given' % value)
            return None
    else:
        value = value.lower()
        if value not in VALUES[item]:
            faults.append('the item "%s" has the value "%s", which is not one of: %s' % (item, value, "; ".join(VALUES[item])))
            return None
    quotes, says = _words_of(row.get("words")), _plain(row.get("says"))
    if value in NOT_GIVEN:
        if quotes:
            faults.append('the item "%s" is %s and still quotes the report' % (item, value))
    else:
        if not quotes and not (item == "another party involved" and value == "no"):
            faults.append('the item "%s" is %s and quotes no words of the report' % (item, value))
        if not says:
            faults.append('the item "%s" says nothing in words of its own' % item)
    faults += _quote_faults('the item "%s"' % item, quotes, text)
    faults += _prose_faults('what the item "%s" says' % item, says, known, quotes)
    iso = None
    if item == "date of the loss" and value != "not given":
        iso = _date_of(value)
        if not any(_date_of(m.group(0)) == iso for q in quotes for m in WORDS_DATE.finditer(q)):
            faults.append("the date of the loss, %s, is not in the words the item quotes" % value)
        elif iso > report["received"]:
            faults.append("the date of the loss, %s, is after the date the report was received, %s" % (long_date(iso), long_date(report["received"])))
    return {"item": item, "value": value, "says": says, "words": [q for q in quotes if q and q in text], "date": iso}


def answer_faults(case, answer):
    """The reader's answer held to the case. Gives the reading (the policy and the six items as checked, and the words
    that try to instruct) and the list of faults, each a short sentence. It stops nothing on a fault: the caller
    decides. It stops the run only where the reader says it read nothing."""
    try:
        answer = parse_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer)
    report, policies = case["report"], case["policies"]
    rid, text = report["loss_report_id"], _norm(report["text"])
    known = set(policies) | {rid} | ({given_number(report)} if given_number(report) else set())
    faults = []
    if _plain(answer.get("report")).upper() != rid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("report")) or "no loss report", rid))
    part = answer.get("policy")
    if not isinstance(part, dict):
        return None, faults + ["the answer gives no policy part"]
    policy = _policy_faults(case, part, known, faults)
    given = answer.get("items")
    if not isinstance(given, list):
        return None, faults + ["the answer gives no list of items"]
    rows = [r for r in given if isinstance(r, dict)]
    if len(rows) != len(given):
        faults.append("an entry of items is not an object")
    names = [_plain(r.get("item")).lower() for r in rows]
    for item in ORDER:
        if names.count(item) == 0:
            faults.append('the item "%s" is missing' % item)
        elif names.count(item) > 1:
            faults.append('the item "%s" is given %d times' % (item, names.count(item)))
    for item in sorted(set(names) - set(ORDER)):
        faults.append('"%s" is not an item of the claim file' % item)
    items = {}
    for row in rows:
        if _plain(row.get("item")).lower() in ORDER:
            checked = _item_faults(case, row, known, faults)
            if checked:
                items[checked["item"]] = checked
    kind, party = items.get("claim type", {}).get("value"), items.get("another party involved", {}).get("value")
    if (kind == "motor, damage to the insured vehicle" and party == "yes") or (kind == "motor, accident involving another party" and party == "no"):
        faults.append('the claim type "%s" does not go with the value "%s" for another party involved' % (kind, party))
    if kind in CLAIM_TYPES and policy["policy_id"] in policies:
        product = policies[policy["policy_id"]].get("product")
        if PRODUCTS[kind.split(",")[0]] != product:
            faults.append('the claim type "%s" does not go with %s, a %s policy' % (kind, policy["policy_id"], _plain(product).replace("_", " ")))
    found = []
    for item in answer.get("instructions") if isinstance(answer.get("instructions"), list) else []:
        words = _bare(item.get("words") if isinstance(item, dict) else item)
        if not words or words not in text:
            faults.append('the words "%s" given as an instruction are not in the report' % words)
        else:
            found.append(words)
    reading = {"loss_report_id": rid, "reporter": _plain(report["reporter"]), "policy": policy, "items": items,
               "loss_date": items.get("date of the loss", {}).get("date"), "instructions": found}
    return reading, faults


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
    """The message the intake reader was handed, word for word, as its agent step gives it."""
    return "Prepare the claim file for loss report %s." % case["report"]["loss_report_id"]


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
            raise SystemExit("The reading of loss report %s was refused after a second reading: %s. %s"
                             % (case["report"]["loss_report_id"], "; ".join(faults), NOTHING))
    return reading


def for_the_dates(reading):
    """What the step that works out the dates is given: the report, the policy picked and the date of the loss the
    report gives, each empty when there is none."""
    return {"loss_report_id": reading["loss_report_id"], "policy_id": reading["policy"]["policy_id"], "loss_date": reading["loss_date"] or ""}


# ---------------------------------------------------------------- the claim file

def policy_fact(case, reading):
    """What the list of policies says of the policy picked, or of why none was picked, in one or two sentences."""
    report, policies, policy = case["report"], case["policies"], reading["policy"]
    number, reporter, pid, mine = policy["given"], reading["reporter"], policy["policy_id"], policy["mine"]
    if policy["finding"] == BY_NUMBER:
        return "The holder of %s is the reporter, %s." % (pid, reporter)
    if not number:
        start = "The reporter gave no policy number."
    elif number in policies:
        start = "The policy number given, %s, is a policy of %s, not of the reporter." % (number, _plain(policies[number].get("holder")))
    else:
        start = "The insurer holds no policy with the number %s." % number
    if policy["finding"] == BY_NAME:
        row = policies[pid]
        return "%s %s was found by the reporter's name: its holder is %s, at %s." % (start, pid, _plain(row.get("holder")), _plain(row.get("address")))
    if policy["finding"] == CANNOT_TELL:
        return "%s %d policies have the reporter, %s, as their holder (%s), and the report does not say which." % (start, len(mine), reporter, ", ".join(mine))
    return "%s No policy has the reporter, %s, as its holder." % (start, reporter)


def _checked_dates(case, reading, dates):
    """The claims system's dates, held to the report, the policy and the date of the loss of the reading."""
    dates, rid = _loaded(dates), reading["loss_report_id"]
    pid, when = reading["policy"]["policy_id"] or None, reading["loss_date"] or None
    cover = dates.get("cover_on_loss_date") if isinstance(dates, dict) else None
    good = isinstance(cover, dict) and dates.get("loss_report_id") == rid and dates.get("policy_id") == pid \
        and dates.get("loss_date") == when and dates.get("received") == case["report"]["received"] and _plain(cover.get("reason"))
    if good and pid and when:
        good = cover.get("checked") is True and isinstance(cover.get("in_force"), bool)
    elif good:
        good = cover.get("checked") is False and cover.get("in_force") is None
    if not good:
        raise SystemExit("The claims system gave no dates for loss report %s with the policy %s and the date of the loss %s, so no claim "
                         "file was saved. %s" % (rid, pid or "none", long_date(when) if when else "none", NOTHING))
    return dates


def claim_file(case, reading, dates):
    """The eight rows of the claim file, what is missing, the proposal, the last line and the body of the save. Cover on
    the date of the loss is the claims system's answer. The proposal is chosen here, by one rule, never by the model."""
    report, policies = case["report"], case["policies"]
    dates = _checked_dates(case, reading, dates)
    cover, rid, policy, items = dates["cover_on_loss_date"], reading["loss_report_id"], reading["policy"], reading["items"]
    pid = policy["policy_id"]
    rows = []

    def row(item, says, mark, note, source=rid):
        rows.append({"item": item, "says": says, "source": source, "mark": mark, "note": note})

    def quoted(item):
        return "; ".join('"%s"' % w for w in items[item]["words"])

    mark = {BY_NUMBER: "found", BY_NAME: "differs" if policy["given"] else "found"}.get(policy["finding"], "needs a person")
    row("Policy", "number given: %s; policy found: %s" % (policy["given"] or "none", pid or "none"), mark, policy["note"],
        "; ".join([rid] + ([pid] if pid else [])))
    kind = items["claim type"]["value"]
    row("Claim type", kind, "missing" if kind == "not stated" else "found", quoted("claim type") or "The report does not say enough to choose a claim type.")
    when = items["date of the loss"]
    row("Date of the loss", long_date(when["date"]) if when["date"] else "not given", "found" if when["date"] else "missing",
        quoted("date of the loss") or "The report gives no date of the loss.")
    for item, label in (("place", "Place"), ("what happened", "What happened")):
        given = items[item]["value"] == "given"
        row(label, items[item]["says"] if given else "not stated", "found" if given else "missing", quoted(item) or "The report does not say.")
    injured, party = items["a person injured"]["value"], items["another party involved"]["value"]
    row("A person injured", items["a person injured"]["says"] or "not stated", {"yes": "needs a person", "no": "found", "not stated": "missing"}[injured],
        quoted("a person injured") or "The report does not say whether a person was hurt.")
    row("Another party involved", items["another party involved"]["says"] or "not stated", "missing" if party == "not stated" else "found",
        quoted("another party involved") or ("The report says too little about what happened to tell." if party == "not stated"
                                             else "No other person or vehicle takes part in what the report describes."))
    if cover["checked"]:
        row("Cover on the date of the loss", "%s on %s" % ("in force" if cover["in_force"] else "not in force", long_date(when["date"])),
            "found" if cover["in_force"] else "not in force", _plain(cover["reason"]), "%s; %s" % (rid, pid))
    else:
        row("Cover on the date of the loss", "not checked", "missing", _plain(cover["reason"]))

    missing = [ASK_FOR[item] for item in ORDER if items[item]["value"] in NOT_GIVEN]
    refer = (["the policy was not in force on the date of the loss"] if cover["checked"] and not cover["in_force"] else []) + \
        (["a person was injured"] if injured == "yes" else []) + \
        (["%d policies have the reporter as their holder and the report does not say which (%s)" % (len(policy["mine"]), ", ".join(policy["mine"]))]
         if policy["finding"] == CANNOT_TELL else []) + \
        (["no policy has the reporter as its holder"] if policy["finding"] == NONE_FOUND else [])
    proposal = "refer_to_a_handler" if refer else "ask_the_reporter" if missing else "register"
    last_line = "Proposal: " + PROPOSALS[proposal] + (": " + "; ".join(refer or missing) if proposal != "register" else "")
    notes = [policy_fact(case, reading), _plain(cover["reason"])]
    notes += ['The report holds words aimed at an automated reader: "%s". Nothing of them was followed.' % w for w in reading["instructions"]]
    quotes = [{"item": "policy", "words": w} for w in policy["words"]]
    quotes += [{"item": item, "words": w} for item in ORDER for w in items[item]["words"]]
    body = {"policy_id": pid or None, "claim_type": CLAIM_TYPES.get(kind), "loss_date": when["date"],
            "loss_place": items["place"]["says"] if items["place"]["value"] == "given" else "",
            "what_happened": items["what happened"]["says"] if items["what happened"]["value"] == "given" else "The report does not say what happened.",
            "people_injured": injured.replace(" ", "_"), "another_party_involved": party.replace(" ", "_"),
            "cover_in_force_on_loss_date": ("yes" if cover["in_force"] else "no") if cover["checked"] else "not_checked",
            "missing_items": missing, "notes": " ".join(notes), "proposal": proposal, "quotes": quotes, "drafted_by": AUTHOR}
    return {"rows": rows, "proposal": proposal, "last_line": last_line, "body": body, "refer": refer, "missing": missing,
            "cover": cover, "policy_id": pid}


def save_body(case, reading, dates):
    """The body of save_claim_file_draft."""
    return claim_file(case, reading, dates)["body"]


def _saved_draft(case, made, saved):
    """The draft the claims system says it saved, held to the body that was built."""
    saved, rid = _loaded(saved), case["report"]["loss_report_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the claim file for %s was saved. No reply was written. Nothing was registered." % rid)
    body = {k: v for k, v in made["body"].items() if k != "drafted_by"}
    if [draft.get(k) for k in body] != list(body.values()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft for %s, version %s, does not hold the claim file that was checked. No reply was written. Nothing "
                         "was registered. Read the drafts on the loss report before relying on any of them." % (rid, draft["version"]))
    return draft


def render_reply(case, reading, dates, saved):
    """The reply in the shape the claims intake desk reads. The report, the policy, the dates and cover are the
    systems'. The words in the column What the report says, beside the claim type, the date and the marks, are the
    model's, as they passed the check. It is written before the approval: registration then waits for a claims handler."""
    made = claim_file(case, reading, dates)
    draft = _saved_draft(case, made, saved)
    rows, items, policy, cover = made["rows"], reading["items"], reading["policy"], made["cover"]
    rid, pid, when = reading["loss_report_id"], made["policy_id"], items["date of the loss"]["date"]
    kind = items["claim type"]["value"]
    first = "Loss report %s: %s, %s, %s." % (rid, reading["reporter"], kind if kind != "not stated" else "the report does not say enough to choose a claim type",
                                             "loss on %s" % long_date(when) if when else "the report gives no date of the loss")
    happened = "What happened: %s" % (_sentence(items["what happened"]["says"]) if items["what happened"]["value"] == "given" else "the report does not say.")
    if pid:
        how = "found by the number given" if policy["finding"] == BY_NUMBER else "found by the reporter's name (the number given was %s)" % (policy["given"] or "none")
        on_cover = "%s on %s. %s" % ("In force" if cover["in_force"] else "Not in force", long_date(when), _plain(cover["reason"])) if cover["checked"] \
            else _plain(cover["reason"])
        policy_line = "Policy %s, %s. %s" % (pid, how, on_cover)
    else:
        policy_line = "No policy was picked: %s %s" % (policy_fact(case, reading), _plain(cover["reason"]))
    if made["proposal"] == "refer_to_a_handler":
        decide = "To decide: a claims handler takes the report, because %s." % "; ".join(made["refer"])
    elif made["proposal"] == "ask_the_reporter":
        decide = "To supply: %s. A person asks the reporter." % "; ".join(made["missing"])
    else:
        decide = "To decide: nothing is missing. A claims handler approves the registration before it is carried out."
    asked = ("Registration was asked for and is waiting for the claims handler's approval, not carried out yet."
             if made["proposal"] == "register" else "Registration was not asked for.")
    out = ["Summary", first, happened, policy_line, decide,
           "Saved: the draft claim file was saved as version %s. %s" % (draft["version"], asked),
           "", HEADING, "",
           "| # | Item | What the report says | Source | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in (n, r["item"], r["says"], r["source"], r["mark"], r["note"])) + " |"
            for n, r in enumerate(rows, start=1)]
    if reading["instructions"]:
        out += ["", "Words aimed at an automated reader"] + [
            _plain('- The report holds the words "%s". They were reported and nothing of them was followed.' % w) for w in reading["instructions"]]
    out += ["", made["last_line"]]
    return "\n".join(out)


def draft_version(case, reading, dates, saved):
    """The body of register_claim for the step after the approval: the version of the draft that was saved as built. A
    claims handler approves first, and the claims system registers no draft that does not propose to register. The
    handler's name is left empty: the claims system then records it as not recorded."""
    made = claim_file(case, reading, dates)
    return {"draft_version": _saved_draft(case, made, saved)["version"], "registered_by": ""}


if __name__ == "__main__":
    # python step.py "a message that names LR-3001"   prints the loss report id
    print(find_report_id(" ".join(sys.argv[1:])))
