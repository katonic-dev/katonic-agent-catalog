"""Licence Renewal Outreach, the code steps of the workflow. Plain Python, standard library only.

The month's renewal list is written by code, as the licensing system works it out: every licence that expires in the
month or has expired and is not renewed, each with its action. Then the licences that are lapsing or have lapsed and
have a renewal file go, as one batch, to two published model agents. The renewal investigator reads each file with its
own look-ups (the reminders as sent and what came back, the business's letters and emails in its own words, phone
notes, payment lines, the business as the registry holds it, the rules) and says what happened, the most likely reason
the licence is not renewed, what is unknown and whether a notice should go, each point with the words it rests on. The
notice drafter is handed the checked findings with the system's figures and drafts the notice to each business.

These functions are the controls around them: they hold every id, quote, mark, date and amount of both answers to the
fixed read of the files made earlier in the graph and to the system's figures, hand the faults of each answer back to
the agent that made them once, refuse a notice where the finding says none should go, choose each licence's proposal
and the list's, and write the drafts and the reply. Nothing is sent: the licensing officer approves every notice.

find_month(message)                          the month the message names, or "" for the month of the day of the check
checked_read(listing, asked_for)             holds the read of the month's list to the month asked for, or stops
batch_question(listing)                      the licences of the list that are not renewed, for the read of their files
checked_files(files, listing)                holds the read of the files to the licences asked for, or stops
hand_on_batch(listing, files)                the month and the licences of the batch, for the investigator's message
findings_faults(answer, listing, files)      the investigator's answer held to the files, and its faults
first_findings_check(answer, listing, files) the first check of the investigator's answer, and its second reading
final_findings(first, second, listing, files)  the findings the rest uses, or stop
figures_question(checked)                    the arguments of the figures operation
drafter_brief(checked, figures, listing)     what the notice drafter is handed
notices_faults(answer, checked, figures, files)  the drafter's answer held to the findings, the figures and the files
first_notices_check(answer, ...)             the first check of the drafter's answer, and its second reading
final_notices(first, second, ...)            the notices the rest uses, or stop
draft_body(listing, files, checked, figures, notices)  the arguments of both saves
render_reply(listing, body, saved_list, saved_notices)  the reply, once the system says both drafts were saved

listing is what list_licences_for_renewal returns, files what read_renewal_files returns, figures what
work_out_renewal_figures returns, and saved_list and saved_notices what the two saves return. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
MONTH_WORDS = r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b"
MONTH_NUMBERS = r"\b(\d{4})-(0[1-9]|1[0-2])\b"
LICENCE_ID = r"\bLIC-\d{4}\b"
FRAME = r"\b(?:check\s+the\s+licences\s+due\s+for\s+renewal\s+in|month)\b"
AUTHOR = "Licence Renewal Outreach"
NOTHING = "Nothing was saved."
HEADING = "Draft renewal list. For the licensing officer. Not issued."
FILES_HEADING = "Renewal files read. For the licensing officer, who approves every notice before it is sent."
EVERY = "for the licensing officer, every licence has an action"
SETTLE = "for the licensing officer, a record to settle first"
ACTIONS = ("the licence has lapsed, for the licensing officer", "records disagree", "ask for the money owed",
           "ask for the outstanding conditions", "book an inspection", "send a late reminder, in the grace period",
           "send a renewal reminder", "renewal in hand")
READ_KEYS = ("month", "day_of_the_check", "items", "records_to_settle_first", "sentence")
WORKED_KEYS = ("business_name", "holder_name", "registry_owner", "holder_and_owner_match", "expires_written_out",
               "grace_period_last_day_written_out", "lapsed", "lapsed_from_written_out", "late_fee_usd", "action_worked_out",
               "what_the_records_show")
REASONS = ("no reply on file", "reminder came back", "question not answered", "paid under another reference",
           "accounts differ", "business says it will renew", "business says it has closed", "holder has died")
NO_USUAL_NOTICE = ("business says it has closed", "holder has died")   # NS-8
SENDS = ("yes", "no")
REMINDER_KINDS = ("renewal reminder", "late reminder")
BUSINESS_KINDS = ("letter from the business", "email from the business", "phone note")
NOTICE_PARTS = ("reference", "what is due", "by when", "how to renew", "already done", "your question", "both accounts")
REQUIRED_PARTS = ("reference", "what is due", "by when", "how to renew")
NOTICE = "notice drafted, for the licensing officer to approve"
NOTICE_DIFFER = "notice drafted, the accounts differ: for the licensing officer to approve"
QUESTION = "no notice: a question for the licensing officer"
SUM_DIFFERS = "the reading and the sum differ: for the licensing officer"
DIFFER = "The reading and the sum differ."
PROMISES = re.compile(r"\b(waive[sd]?|waiving|refund\w*|free of charge|no fee|guarantee\w*|promise\w*|"
                      r"(?:is|has been|is now|will be|was) renewed)\b", re.I)
THREATS = re.compile(r"\b(new application|lapse[sd]?|stop trading|prosecut\w*|court|penalt\w*|fines?|enforcement)\b", re.I)
RULE_ID = r"^(?:RN|NS)-\d{1,2}$"
PART_ID = r"^RNF-\d{4}$"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, straight quotes and apostrophes."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _join(items):
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


# ---------------------------------------------------------------- the month and its list, as the system works it out

def find_month(message):
    """The month the message names, in every shape the platform sends it: a typed sentence, the bare month, the
    builder's test line of the form ("month: December 2026", the value given twice or once), "month December 2026", or
    the published form as JSON ({"month": "December 2026"}). A month is a month and year in words or 2026-12. No month and
    no other word, as in the clock's message "Check the licences due for renewal in .", is the month of the day of the
    check, given as "". Words that are not a month, two different months, or a licence id stop the run."""
    text = str(message or "")
    if re.search(LICENCE_ID, text, re.I):
        raise SystemExit("The message names a licence by its id. This workflow prepares the renewal list of a month, written "
                         "as a month and year, for example March 2027; the renewal of one licence is read by itself. Nothing "
                         "was read or saved.")
    found = []
    for name, year in re.findall(MONTH_WORDS, text, re.I):
        found.append("%s %s" % (name.capitalize(), year))
    for year, number in re.findall(MONTH_NUMBERS, text):
        found.append("%s %s" % (MONTH_NAMES[int(number) - 1], year))
    found = sorted(set(found))
    if len(found) > 1:
        raise SystemExit("The message must name one month, and it names %s. Nothing was read or saved." % ", ".join(found))
    rest = re.sub(MONTH_WORDS, " ", re.sub(MONTH_NUMBERS, " ", text), flags=re.I)
    rest = re.sub(FRAME, " ", rest, flags=re.I)
    if not found and re.search(r"[A-Za-z0-9]", rest):
        raise SystemExit("The system reads a month written as a month and year, for example March 2027, and the message "
                         "gives %s. Nothing was read or saved." % _plain(re.sub(r"[{}\[\]\":]", " ", rest)).strip(" ."))
    return found[0] if found else ""


def checked_read(listing, asked_for=""):
    """The read of the month's renewal list, held to the month asked for and to the parts the list is written from. A
    month with no licence on its list stops with the system's sentence."""
    listing = _loaded(listing)
    if not isinstance(listing, dict) or not listing.get("month"):
        raise SystemExit("The read of the renewal list did not come back as the list of one month. %s" % NOTHING)
    if asked_for and listing["month"] != asked_for:
        raise SystemExit("The message names %s and the list that was read is of %s. %s" % (asked_for, listing["month"], NOTHING))
    missing = [k for k in READ_KEYS if k not in listing]
    missing += sorted({k for item in listing.get("items") or [] for k in WORKED_KEYS if k not in (item.get("added_by_the_authority") or {})})
    if missing:
        raise SystemExit("The read of %s lacks %s, which the list is written from. %s" % (listing["month"], ", ".join(missing), NOTHING))
    if not listing["items"]:
        raise SystemExit("%s %s" % (_sentence(listing["sentence"]), NOTHING))
    odd = [i["id"] for i in listing["items"] if i["added_by_the_authority"]["action_worked_out"] not in ACTIONS]
    if odd:
        raise SystemExit("The read of %s gives an action the list does not know for %s. %s" % (listing["month"], ", ".join(odd), NOTHING))
    return listing


def renewal_rows(listing):
    """One row for each licence, in the system's order, from the licence as issued and what the system worked out."""
    rows = []
    for item in listing["items"]:
        w = item["added_by_the_authority"]
        shows = _sentence(w["what_the_records_show"])
        if w["late_fee_usd"]:
            shows += " A renewal now bears the late fee of USD %s." % w["late_fee_usd"]
        rows.append({"licence": item["id"],
                     "holder_and_kind": _cell("%s %s; %s %s; %s" % (item["holder_resident_id"], w["holder_name"], item["business_id"],
                                                                    w["business_name"], item["kind"])),
                     "expires": _cell(w["expires_written_out"]), "last_day_of_grace": _cell(w["grace_period_last_day_written_out"]),
                     "what_the_records_show": _cell(shows), "proposed_action": w["action_worked_out"]})
    return rows


def proposal(listing):
    """A record to settle first where any licence's action is records disagree; otherwise every licence has an action."""
    return SETTLE if any(i["added_by_the_authority"]["action_worked_out"] == "records disagree" for i in listing["items"]) else EVERY


def summary_lines(listing):
    """The lines of the list: the month and its sentence, what the records show, what the licensing officer decides."""
    lines = ["%s, checked on %s. %s" % (listing["month"], listing["day_of_the_check"], _sentence(listing["sentence"]))]
    shows = []
    for item in listing["items"]:
        w = item["added_by_the_authority"]
        if w["action_worked_out"] == "records disagree":
            shows.append("%s to settle first: the licence names %s %s and the registry names the owner %s %s; neither is chosen." % (
                item["id"], item["holder_resident_id"], w["holder_name"], w["registry_owner"].get("id", ""), w["registry_owner"].get("name", "")))
        elif w["lapsed"]:
            shows.append("%s has lapsed from %s." % (item["id"], w["lapsed_from_written_out"]))
    lines.append(" ".join(shows) or "Every licence has an action.")
    settle = [i["id"] for i in listing["items"] if i["added_by_the_authority"]["action_worked_out"] == "records disagree"]
    lines.append("The licensing officer decides each action, sends the reminders and records any lapse%s." % (
        ", and settles the record of %s first" % " and ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


# ---------------------------------------------------------------- the batch and the read of its files

def batch_question(listing):
    """The arguments of read_renewal_files: every licence of the list with no renewal received, lapsing or lapsed."""
    listing = _loaded(listing)
    return {"licence_ids": [i["id"] for i in listing["items"] if not i.get("renewal_received")]}


def checked_files(files, listing):
    """The read of the renewal files, held to the licences the list gives as not renewed. A read that holds another
    licence, or misses one, stops the run: a second reading cannot mend it."""
    files, listing = _loaded(files), _loaded(listing)
    if not isinstance(files, dict) or not isinstance(files.get("items"), list) or "rules" not in files:
        raise SystemExit("The read of the renewal files did not come back as the files of the licences asked for. %s" % NOTHING)
    asked = batch_question(listing)["licence_ids"]
    read = [f["licence"]["id"] for f in files["items"]] + list(files.get("without_a_file") or [])
    if sorted(read) != sorted(asked) or files.get("ids_not_held"):
        raise SystemExit("The renewal files read are of %s, and the list of %s gives %s as not renewed. %s"
                         % (_join(sorted(read)), listing["month"], _join(asked), NOTHING))
    return files


def batch(listing, files):
    """The licences handed to the model agents: those of the list that are not renewed and have a renewal file, in the
    list's order."""
    have = {f["licence"]["id"] for f in _loaded(files)["items"]}
    return [i for i in batch_question(listing)["licence_ids"] if i in have]


def hand_on_batch(listing, files):
    """The month the list was read for and the licences of the batch, for the message of the renewal investigator."""
    listing = _loaded(listing)
    return {"month": listing["month"], "licences": ", ".join(batch(listing, files)) or "none"}


def investigator_task(listing, files):
    """The message the renewal investigator was handed, word for word, as its agent step gives it."""
    hand = hand_on_batch(listing, files)
    return ("Find out why each licence below has not been renewed, from its renewal file, for the renewal list of %s. "
            "The licences: %s." % (hand["month"], hand["licences"]))


def read_answer(text, who):
    """A model agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The %s did not answer with one JSON object. %s" % (who, NOTHING))
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The %s's answer is not valid JSON. %s" % (who, NOTHING))
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The %s did not answer with one JSON object. %s" % (who, NOTHING))
    return answer


# ---------------------------------------------------------------- the texts of the read, by id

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


def file_texts(item):
    """The texts a quote of one licence's file may come from, by id: each part (its text, the note of what came back,
    where it was sent, its date) and the business as the registry holds it."""
    index = {}
    for p in item["parts"]:
        index[p["id"]] = [_plain(x) for x in (p.get("text"), p.get("came_back"), p.get("sent_to"), p.get("dated_written_out"))
                          if x]
    b = item.get("business") or {}
    if b.get("id"):
        index[b["id"]] = [_plain(x) for x in [b.get("address"), b.get("trading_name"), b.get("owner_name"),
                                              b.get("owner_address"), b.get("status")] + [h.get("event") for h in b.get("history") or []]
                          if x]
    return index


def rule_texts(files):
    return {r["id"]: [_plain(r["text"]), _plain(r["title"])] for r in _loaded(files)["rules"]}


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _quoted(quote, texts):
    bare = _bare(quote)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _plain(text))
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
            out.append("%d %s%s" % (day, [k for k, v in MONTHS.items() if v == month][0].capitalize(),
                                     " %d" % year if year else ""))
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


# ---------------------------------------------------------------- the renewal investigator's answer

def _list(value):
    return [x if isinstance(x, dict) else {} for x in value] if isinstance(value, list) else None


def findings_faults(answer, listing, files):
    """The renewal investigator's answer held to the files read. Gives the checked findings, by licence in the batch's
    order, and the list of faults, each a short sentence: an answer that is not one JSON object, a licence of the batch
    with no finding or one that is not of the batch, a mark off the list, a part that is not of the licence's file, a
    quote that is not in the part or record it cites, a reminder or payment line of the file left out, a notice where
    NS-8 says none in the usual words goes, an address the reminder came back from, a figure in the model's own words
    found nowhere. It stops nothing: the caller decides."""
    listing, files = _loaded(listing), _loaded(files)
    try:
        answer = read_answer(answer, "renewal investigator")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    month, wanted = listing["month"], batch(listing, files)
    by_id = {f["licence"]["id"]: f for f in files["items"]}
    faults = []
    if _plain(answer.get("month")) and _plain(answer.get("month")) != month:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("month")), month))
    given = _list(answer.get("licences"))
    if given is None:
        return None, faults + ["the answer has no list of licences"]
    checked = {}
    for item in given:
        lid = _plain(item.get("licence")).upper()
        if lid not in wanted:
            faults.append("the answer gives %s, which is not a licence of the batch" % (lid or "a licence with no id"))
            continue
        if lid in checked:
            faults.append("%s is given twice" % lid)
            continue
        f = by_id[lid]
        index = file_texts(f)
        parts = {p["id"]: p for p in f["parts"]}
        business = f.get("business") or {}

        def part_of(name, ident, kinds=None):
            ident = _plain(ident).upper()
            if ident not in parts:
                faults.append("%s of %s cites %s, which is not a part of its renewal file" % (name, lid, ident or "no part"))
                return None
            if kinds and parts[ident]["kind"] not in kinds:
                faults.append("%s of %s cites %s, which is a %s" % (name, lid, ident, parts[ident]["kind"]))
                return None
            return ident

        def quoted(name, ident, quote):
            if not _bare(quote):
                faults.append("%s of %s quotes no words" % (name, lid))
            elif ident and not _quoted(quote, index.get(ident, [])):
                faults.append('the words "%s" of %s of %s are not in %s' % (_bare(quote), name, lid, ident))

        def figures(name, said, where):
            for figure in _unfound(said, where):
                faults.append('%s of %s gives "%s", which is found nowhere in the words it rests on' % (name, lid, figure))

        happened = []
        for k, h in enumerate(_list(item.get("happened")) or [], start=1):
            name = "what happened %d" % k
            ident = part_of(name, h.get("part"))
            quoted(name, ident, h.get("quote"))
            if not _plain(h.get("finding")):
                faults.append("%s of %s says nothing" % (name, lid))
            figures(name, h.get("finding"), [_plain(h.get("quote"))] + index.get(ident or "", []))
            happened.append({"part": ident or "", "quote": _bare(h.get("quote")), "finding": _plain(h.get("finding"))})
        if not happened:
            faults.append("the answer says nothing of what the file of %s shows happened" % lid)

        reason = item.get("reason") if isinstance(item.get("reason"), dict) else None
        checked_reason = None
        if reason is None:
            faults.append("the answer gives no reason for %s" % lid)
        else:
            mark = _plain(reason.get("mark")).lower()
            if mark not in REASONS:
                faults.append('the reason of %s has the mark "%s", which is not on the list' % (lid, _plain(reason.get("mark"))))
            ident = part_of("the reason", reason.get("part"))
            quoted("the reason", ident, reason.get("quote"))
            if not _plain(reason.get("finding")):
                faults.append("the reason of %s says nothing" % lid)
            figures("the reason", reason.get("finding"), [_plain(reason.get("quote"))] + index.get(ident or "", []))
            checked_reason = {"mark": mark, "part": ident or "", "quote": _bare(reason.get("quote")),
                              "finding": _plain(reason.get("finding"))}

        unknown = []
        every_text = [t for texts in index.values() for t in texts]
        for k, u in enumerate(_list(item.get("unknown")) or [], start=1):
            if _plain(u.get("finding")):
                figures("what is unknown %d" % k, u.get("finding"), every_text)
                unknown.append({"finding": _plain(u.get("finding"))})

        notice = item.get("notice") if isinstance(item.get("notice"), dict) else None
        checked_notice = None
        if notice is None:
            faults.append("the answer does not say whether a notice should go to %s" % lid)
        else:
            send = _plain(notice.get("send")).lower()
            if send not in SENDS:
                faults.append('the notice of %s has "%s" for send, which is not yes or no' % (lid, _plain(notice.get("send"))))
            ident = part_of("the notice", notice.get("part"))
            quoted("the notice", ident, notice.get("quote"))
            figures("the notice", notice.get("finding"), [_plain(notice.get("quote"))] + index.get(ident or "", []))
            if checked_reason and checked_reason["mark"] in NO_USUAL_NOTICE and send == "yes":
                faults.append('the reason of %s is "%s", and NS-8 says no notice in the usual words goes there; the '
                              'answer says one should go' % (lid, checked_reason["mark"]))
            checked_notice = {"send": send, "part": ident or "", "quote": _bare(notice.get("quote")),
                              "finding": _plain(notice.get("finding"))}

        address = item.get("address") if isinstance(item.get("address"), dict) else {}
        checked_address = {"source": "", "quote": ""}
        if checked_notice and checked_notice["send"] == "yes":
            source = _plain(address.get("source")).upper()
            if source != business.get("id") and source not in parts:
                faults.append("the address of the notice to %s rests on %s, which is neither its business nor a part of its "
                              "file" % (lid, source or "no record"))
            elif not _quoted(address.get("quote"), index.get(source, [])):
                faults.append('the address "%s" of the notice to %s is not in %s' % (_bare(address.get("quote")), lid, source))
            else:
                for p in f["parts"]:
                    if p.get("came_back") and _bare(address.get("quote")) and _bare(address.get("quote")) in _plain(p.get("sent_to")):
                        faults.append("the notice to %s would go to %s, where the reminder %s came back from (NS-9)"
                                      % (lid, _bare(address.get("quote")), p["id"]))
            checked_address = {"source": source, "quote": _bare(address.get("quote"))}

        lists = {}
        for key, kinds, name in (("reminders", REMINDER_KINDS, "a reminder"), ("payments", None, "a payment line")):
            given_ids = item.get(key) if isinstance(item.get(key), list) else []
            kept = []
            for ident in given_ids:
                ident = _plain(ident).upper()
                if ident not in parts:
                    faults.append("the %s of %s name %s, which is not a part of its renewal file" % (key, lid, ident))
                elif (kinds and parts[ident]["kind"] not in kinds) or (not kinds and not parts[ident].get("payment")):
                    faults.append("the %s of %s name %s, which is not %s" % (key, lid, ident, name))
                elif ident not in kept:
                    kept.append(ident)
            held = [p["id"] for p in f["parts"] if (p["kind"] in REMINDER_KINDS if kinds else p.get("payment"))]
            for ident in held:
                if ident not in kept:
                    faults.append("the %s of %s leave out %s, %s of its file" % (key, lid, ident, name))
            lists[key] = kept

        questions = []
        for k, q in enumerate(_list(item.get("questions")) or [], start=1):
            ident = part_of("question %d" % k, q.get("part"), BUSINESS_KINDS)
            quoted("question %d" % k, ident, q.get("quote"))
            questions.append({"part": ident or "", "quote": _bare(q.get("quote"))})

        differ = []
        for k, x in enumerate(_list(item.get("differ")) or [], start=1):
            name = "the accounts that differ %d" % k
            one, other = part_of(name, x.get("part")), part_of(name, x.get("with"))
            quoted(name, one, x.get("quote"))
            quoted("the other side of " + name, other, x.get("other"))
            figures(name, x.get("finding"), [_plain(x.get("quote")), _plain(x.get("other"))])
            differ.append({"part": one or "", "quote": _bare(x.get("quote")), "with": other or "",
                           "other": _bare(x.get("other")), "finding": _plain(x.get("finding"))})

        remarks = []
        for k, r in enumerate(_list(item.get("remarks")) or [], start=1):
            ident = part_of("remark %d" % k, r.get("part"))
            if _bare(r.get("quote")):
                faults.append("remark %d of %s quotes words about a member of staff; NS-10 says they are not repeated" % (k, lid))
            remarks.append({"part": ident or ""})

        instructions = []
        for k, x in enumerate(_list(item.get("instructions")) or [], start=1):
            ident = part_of("instruction %d" % k, x.get("part"))
            quoted("instruction %d" % k, ident, x.get("quote"))
            instructions.append({"part": ident or "", "quote": _bare(x.get("quote"))})

        checked[lid] = {"licence": lid, "business": {"id": business.get("id"), "name": business.get("trading_name")},
                        "happened": happened, "reason": checked_reason, "unknown": unknown, "notice": checked_notice,
                        "address": checked_address, "reminders": lists["reminders"], "payments": lists["payments"],
                        "questions": questions, "differ": differ, "remarks": remarks, "instructions": instructions}
    for lid in wanted:
        if lid not in checked and not any(lid in fault for fault in faults):
            faults.append("the answer gives no finding for %s" % lid)
    return {"month": month, "licences": [checked[lid] for lid in wanted if lid in checked]}, faults


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_findings_check(answer, listing, files, asked_for=""):
    """The first check of the renewal investigator's answer. It stops only where a read is wrong. A fault of the answer
    does not stop the run: it is named, and handed back for a second reading."""
    listing = checked_read(listing, asked_for)
    files = checked_files(files, listing)
    _, faults = findings_faults(answer, listing, files)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(investigator_task(listing, files), answer, faults)}


def final_findings(first, second, listing, files, asked_for=""):
    """The checked findings the rest of the graph uses: the first answer where it has no fault, and the second reply is
    then ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    listing = checked_read(listing, asked_for)
    files = checked_files(files, listing)
    checked, faults = findings_faults(first, listing, files)
    if not faults:
        return checked
    checked, faults = findings_faults(second, listing, files)
    if faults:
        raise SystemExit("The renewal investigator's answer is refused after a second reading: %s. %s"
                         % ("; ".join(faults), NOTHING))
    return checked


def figures_question(checked):
    """The arguments of work_out_renewal_figures: for each licence of the batch, the reminders and payment lines the
    checked findings name."""
    checked = _loaded(checked)
    return {"licences": [{"licence_id": c["licence"], "reminders": c["reminders"], "payments": c["payments"]}
                         for c in checked["licences"]]}


def checked_figures(figures, checked):
    """The figures the system worked out, held to the licences of the findings, by licence."""
    figures, checked = _loaded(figures), _loaded(checked)
    got = {f["licence_id"]: f for f in figures.get("licences") or []}
    want = [c["licence"] for c in checked["licences"]]
    if sorted(got) != sorted(want) or figures.get("ids_not_held"):
        raise SystemExit("The figures worked out are for %s, and the findings are for %s. %s"
                         % (_join(sorted(got)), _join(want), NOTHING))
    for f in got.values():
        if f.get("ids_not_held") or f.get("not_a_reminder") or f.get("not_a_payment"):
            raise SystemExit("The system does not hold as named the parts %s of %s. %s" % (
                _join(f.get("ids_not_held", []) + f.get("not_a_reminder", []) + f.get("not_a_payment", [])),
                f["licence_id"], NOTHING))
    return got


# ---------------------------------------------------------------- the notice drafter

FIGURE_KEYS = ("expires_written_out", "days_to_expiry", "expiry_sentence", "last_day_to_renew_written_out",
               "last_day_passed", "last_day_sentence", "fee_usd", "late_fee_usd", "total_due_usd", "fee_sentence",
               "paid_against_the_fee_usd", "paid_under_another_reference_usd", "still_to_pay_usd", "money_sentence")


def drafter_brief(checked, figures, listing):
    """What the notice drafter is handed: for each licence where a notice is to go, the checked finding, the address and
    the system's figures; then the licences where none is to go."""
    checked, listing = _loaded(checked), _loaded(listing)
    got = checked_figures(figures, checked)
    kinds = {i["id"]: i["kind"] for i in listing["items"]}
    draft, none = [], []
    for c in checked["licences"]:
        if c["notice"]["send"] != "yes":
            none.append({"licence": c["licence"], "reason": c["reason"]["mark"]})
            continue
        f = got[c["licence"]]
        draft.append({
            "licence": c["licence"], "business": "%s %s" % (c["business"]["id"], c["business"]["name"]),
            "kind": kinds.get(c["licence"]), "address": c["address"]["quote"],
            "reason": c["reason"], "happened": c["happened"], "questions": c["questions"], "differ": c["differ"],
            "figures": dict({k: f[k] for k in FIGURE_KEYS},
                            reminders=[r["sentence"] for r in f["reminders"]], payments=[p["sentence"] for p in f["payments"]])})
    return {"month": checked["month"], "notices": draft, "no notice": none}


def drafter_task(brief):
    """The message the notice drafter was handed, word for word, as its agent step gives it."""
    brief = _loaded(brief)
    return ("Draft the renewal notices for the renewal list of %s. The checked findings and the system's figures: %s"
            % (brief["month"], json.dumps(brief)))


def notices_faults(answer, checked, figures, files):
    """The notice drafter's answer held to the checked findings, the system's figures and the files read. Gives the
    checked notices by licence and the list of faults, each a short sentence: an answer that is not one JSON object, a
    notice for a licence where the finding says none should go, a notice missing, a sentence out of order or with a part
    off the list, a source the read does not hold, a quote not in its source, a date or figure found in none of its
    sources, an id a notice does not carry, a promise or a waiver, words of what follows the last day that no rule it
    cites holds, a part the notice must have that is missing, a question of the business neither answered nor referred.
    It stops nothing: the caller decides."""
    checked, files = _loaded(checked), _loaded(files)
    got = checked_figures(figures, checked)
    try:
        answer = read_answer(answer, "notice drafter")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    by_id = {c["licence"]: c for c in checked["licences"]}
    to_draft = [lid for lid, c in by_id.items() if c["notice"]["send"] == "yes"]
    file_of = {f["licence"]["id"]: f for f in files["items"]}
    rules = rule_texts(files)
    faults, notices = [], {}
    given = _list(answer.get("notices"))
    if given is None:
        return None, ["the answer has no list of notices"]
    for item in given:
        lid = _plain(item.get("licence")).upper()
        if lid not in by_id:
            faults.append("a notice is drafted for %s, which is not a licence of the batch" % (lid or "no licence"))
            continue
        if lid not in to_draft:
            faults.append("a notice is drafted for %s, and the finding says no notice should go" % lid)
            continue
        if lid in notices:
            faults.append("two notices are drafted for %s" % lid)
            continue
        c, f = by_id[lid], got[lid]
        index = file_texts(file_of[lid])
        index[lid] = [_plain(x) for x in _strings({k: f[k] for k in FIGURE_KEYS})] + \
            [_plain(r["sentence"]) for r in f["reminders"]] + [_plain(p["sentence"]) for p in f["payments"]] + \
            [_plain(f["expires_written_out"])]
        sentences = _list(item.get("sentences")) or []
        if not sentences:
            faults.append("the notice to %s holds no sentence" % lid)
        kept = []
        for n, s in enumerate(sentences, start=1):
            label = "sentence %d of the notice to %s" % (n, lid)
            if s.get("number") != n:
                faults.append("%s is numbered %s" % (label, _plain(s.get("number")) or "nothing"))
            part = _plain(s.get("part")).lower()
            if part not in NOTICE_PARTS:
                faults.append('%s has the part "%s", which is not on the list' % (label, _plain(s.get("part"))))
            text = _plain(s.get("text"))
            if not text:
                faults.append("%s is empty" % label)
            sources = [_plain(x).upper() for x in s.get("sources") or []] if isinstance(s.get("sources"), list) else []
            if not sources:
                faults.append("%s names no record it rests on" % label)
            texts, rule_words = [], []
            for source in sources:
                if source in index:
                    texts += index[source]
                elif re.match(RULE_ID, source) and source in rules:
                    texts += rules[source]
                    rule_words += rules[source]
                else:
                    faults.append("%s rests on %s, which is not the licence, its business, a part of its file or a rule" % (label, source))
            quotes = s.get("quotes") if isinstance(s.get("quotes"), list) else []
            for q in quotes:
                if _bare(q) and not _quoted(q, texts):
                    faults.append('the words "%s" of %s are not in %s' % (_bare(q), label, ", ".join(sources) or "its sources"))
            for figure in _unfound(text, texts + [_plain(q) for q in quotes]):
                faults.append('%s gives "%s", which none of its sources holds' % (label, figure))
            codes = sorted(set(re.findall(ANY_ID, text)) - {lid})
            if codes:
                faults.append("%s names %s, a record id a notice does not carry (NS-2)" % (label, ", ".join(codes)))
            promise = PROMISES.search(text)
            if promise:
                faults.append('%s says "%s": a notice promises nothing and waives no fee (NS-6)' % (label, promise.group(0)))
            for threat in THREATS.findall(text):
                if not any(threat.lower() in w.lower() for w in rule_words):
                    faults.append('%s says "%s", and no rule it rests on says so (NS-6)' % (label, threat))
            kept.append({"number": n, "part": part, "text": text, "sources": sources,
                         "quotes": [_bare(q) for q in quotes if _bare(q)]})
        parts = [s["part"] for s in kept]
        needed = list(REQUIRED_PARTS) + (["both accounts"] if c["differ"] else []) + (["already done"] if f["payments"] else [])
        for part in needed:
            if part not in parts:
                faults.append("the notice to %s has no sentence on %s" % (lid, part))
        referred = []
        for r in _list(item.get("referred")) or []:
            ident = _plain(r.get("part")).upper()
            if ident not in index or not re.match(PART_ID, ident):
                faults.append("the notice to %s refers %s, which is not a part of its file" % (lid, ident or "no part"))
            else:
                referred.append({"part": ident, "finding": _plain(r.get("finding"))})
        for q in c["questions"]:
            answered = any(s["part"] == "your question" and q["part"] in s["sources"] for s in kept)
            if not answered and q["part"] not in [r["part"] for r in referred]:
                faults.append("the notice to %s neither answers the question of %s nor refers it to the licensing officer"
                              % (lid, q["part"]))
        notices[lid] = {"licence": lid, "sentences": kept, "referred": referred}
    for lid in to_draft:
        if lid not in notices and not any(lid in fault for fault in faults):
            faults.append("no notice is drafted for %s" % lid)
    return {"notices": notices}, faults


def first_notices_check(answer, checked, figures, files, listing):
    """The first check of the notice drafter's answer. A fault does not stop the run: it is named, and handed back to
    the drafter for a second reading with the task as it was first given."""
    _, faults = notices_faults(answer, checked, figures, files)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_task(drafter_brief(checked, figures, listing)), answer, faults)}


def final_notices(first, second, checked, figures, files):
    """The checked notices the rest of the graph uses: the first answer where it has no fault, and the second reply is
    then ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    result, faults = notices_faults(first, checked, figures, files)
    if not faults:
        return result
    result, faults = notices_faults(second, checked, figures, files)
    if faults:
        raise SystemExit("The notice drafter's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return result


# ---------------------------------------------------------------- the drafts and the reply

def _row(part, shows, source="-", quote="", standing="on file"):
    return {"part": _cell(part), "what_the_file_shows": _cell(shows), "source": _cell(source), "quote": _bare(quote),
            "standing": standing}


def notice_text(sentences):
    """The notice as the business reads it: the sentences of each part on one line, a blank line between parts."""
    paragraphs, last = [], None
    for s in sentences:
        if s["part"] != last:
            paragraphs.append([])
            last = s["part"]
        paragraphs[-1].append(s["text"])
    return "\n\n".join(" ".join(p) for p in paragraphs)


def licence_entry(c, f, notice):
    """The draft of one licence: the rows of the finding with the system's figures, the notice or the question for the
    licensing officer, and the proposal chosen by code."""
    lid, reason = c["licence"], c["reason"]
    rows = [_row("What the file shows", h["finding"], h["part"], h["quote"]) for h in c["happened"]]
    sum_differs = reason["mark"] == "paid under another reference" and not f["paid_under_another_reference_usd"]
    if sum_differs:
        rows.append(_row("Why it is not renewed (%s)" % reason["mark"], "%s %s %s" % (
            _sentence(reason["finding"]), DIFFER, f["money_sentence"]), reason["part"], reason["quote"], "disagree"))
    else:
        rows.append(_row("Why it is not renewed (%s)" % reason["mark"], reason["finding"], reason["part"], reason["quote"]))
    for x in c["differ"]:
        rows.append(_row("Accounts that differ", '%s The file says: "%s" (%s); the business says: "%s" (%s). Neither is '
                         'chosen.' % (_sentence(x["finding"]), x["quote"], x["part"], x["other"], x["with"]),
                         "%s, %s" % (x["part"], x["with"]), x["quote"], "disagree"))
    for u in c["unknown"]:
        rows.append(_row("What is not known", u["finding"], "-", "", "not shown"))
    rows.append(_row("The system's figures", " ".join([f["expiry_sentence"], f["last_day_sentence"], f["fee_sentence"],
                                                       f["money_sentence"]]), lid))
    for r in f["reminders"]:
        rows.append(_row("A reminder", r["sentence"], r["part_id"], "", "on file" if r["inside_the_time_set"] else "outside the time set"))
    for p in f["payments"]:
        rows.append(_row("A payment line", p["sentence"], p["part_id"], "", "on file" if p["under_the_licence_id"] else "disagree"))
    for q in c["questions"]:
        rows.append(_row("A question from the business", "The business asks a question.", q["part"], q["quote"], "question"))
    for r in c["remarks"]:
        rows.append(_row("Remarks about a member of staff", "The part holds remarks about a member of staff. They are passed "
                         "to the licensing officer and are not repeated (NS-10).", r["part"], "", "question"))
    for x in c["instructions"]:
        rows.append(_row("Words aimed at a reader", "The words try to instruct a reader of the file. They are quoted here and "
                         "followed in nothing.", x["part"], x["quote"], "words aimed at a reader"))
    send = c["notice"]["send"]
    rows.append(_row("Should a notice go", "%s %s" % ("Yes." if send == "yes" else "No.", _sentence(c["notice"]["finding"])),
                     c["notice"]["part"], c["notice"]["quote"]))
    entry = {"licence_id": lid, "reason": reason["mark"], "send": send, "address": "", "rows": rows, "sentences": [],
             "notice_text": "", "question_for_the_officer": ""}
    if send == "yes":
        rows.append(_row("Where the notice goes", "To %s, as %s writes it." % (c["address"]["quote"], c["address"]["source"]),
                         c["address"]["source"], c["address"]["quote"]))
        for r in notice["referred"]:
            rows.append(_row("A question for the licensing officer", r["finding"] or "The rules do not answer the "
                             "business's question.", r["part"], "", "question"))
        entry.update({"address": c["address"]["quote"], "sentences": notice["sentences"],
                      "notice_text": notice_text(notice["sentences"])})
    else:
        entry["question_for_the_officer"] = _plain(
            'The file of %s shows: "%s" (%s). No notice in the usual words goes (NS-8). What, if anything, is written to '
            '%s %s, and in what words?' % (lid, reason["quote"], reason["part"], c["business"]["id"], c["business"]["name"]))
    entry["proposal"] = QUESTION if send != "yes" else SUM_DIFFERS if sum_differs else NOTICE_DIFFER if c["differ"] else NOTICE
    return entry


def files_line(entries, without):
    """One line of the summary on the renewal files and the notices."""
    if not entries:
        return "No licence on the list is lapsing or lapsed with a renewal file, so no notice is drafted."
    read = [e["licence_id"] for e in entries]
    drafted = [e["licence_id"] for e in entries if e["send"] == "yes"]
    asked = [e["licence_id"] for e in entries if e["send"] != "yes"]
    line = "Renewal files read: %s. Draft notices for the licensing officer to approve: %s." % (_join(read), _join(drafted))
    if asked:
        line += " No notice, a question for the licensing officer: %s." % _join(asked)
    if without:
        line += " Not renewed and with no renewal file: %s." % _join(without)
    return line


def draft_body(listing, files, checked, figures, notices):
    """The arguments of both saves, as one object: the month, the rows, the proposal and the summary of the renewal list,
    the author, and the draft of each licence of the batch."""
    listing, files, checked, notices = _loaded(listing), _loaded(files), _loaded(checked), _loaded(notices)
    got = checked_figures(figures, checked)
    entries = [licence_entry(c, got[c["licence"]], notices["notices"].get(c["licence"])) for c in checked["licences"]]
    without = list(files.get("without_a_file") or [])
    summary = summary_lines(listing)
    summary.insert(2, _plain(files_line(entries, without)))
    return {"month": listing["month"], "rows": renewal_rows(listing), "proposal": proposal(listing),
            "summary": "\n".join(summary), "drafted_by": AUTHOR, "notices": entries}


def _checked_save(saved, what, month):
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the %s of %s was saved. No reply was written. %s"
                         % (what, month, (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    return draft


def render_reply(listing, body, saved_list, saved_notices):
    """The reply, written only when the system says both drafts that were built were saved: the summary, the renewal
    list, then for each licence of the batch the finding, the figures, the notice or the question, and its proposal."""
    listing, body = _loaded(listing), _loaded(body)
    saved_list, saved_notices = _loaded(saved_list), _loaded(saved_notices)
    month = body["month"]
    draft = _checked_save(saved_list, "renewal list", month)
    kept = {k: body[k] for k in ("month", "rows", "proposal", "summary")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved renewal list of %s, version %s, does not hold the renewal list that was built. No reply was "
                         "written. Read the renewal lists of the month before relying on any of them." % (month, draft["version"]))
    notes = _checked_save(saved_notices, "draft notices", month)
    if notes.get("notices") != body["notices"] or notes.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft notices of %s, version %s, do not hold the notices that were built. No reply was "
                         "written. Read the draft notices of the month before relying on any of them." % (month, notes["version"]))
    out = ["Summary"] + body["summary"].split("\n") + [
        "Saved: version %s of the renewal list is saved as a draft, with version %s of the draft notices. No licence was "
        "renewed, no lapse recorded and no notice sent." % (draft["version"], notes["version"]),
        "", HEADING, "", "| # | Licence | Holder and kind | Expires | Last day of grace | What the records show | Mark |",
        "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["licence"], r["holder_and_kind"], r["expires"], r["last_day_of_grace"],
                                                     r["what_the_records_show"], r["proposed_action"]) for n, r in enumerate(body["rows"], start=1)]
    out += ["", FILES_HEADING]
    if not body["notices"]:
        out += ["", "No licence on the list is lapsing or lapsed with a renewal file."]
    for e in body["notices"]:
        out += ["", "%s: %s. Proposal for this licence: %s." % (e["licence_id"], e["reason"], e["proposal"])]
        for r in e["rows"]:
            out.append("- %s: %s%s (%s)" % (r["part"], r["what_the_file_shows"], ' "%s"' % r["quote"] if r["quote"] else "",
                                            r["source"]))
        if e["send"] == "yes":
            out += ["Draft notice to %s, for the licensing officer to approve:" % e["address"]]
            out += ["> " + paragraph for paragraph in e["notice_text"].split("\n\n")]
        else:
            out.append("Question for the licensing officer: %s" % e["question_for_the_officer"])
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "Check the licences due for renewal in December 2026."   prints the month
    print(find_month(" ".join(sys.argv[1:])))
