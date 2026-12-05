"""Predictive Maintenance, the code steps of the workflow. Plain Python, standard library only.

The operator's performance system does every figure of this job. One read of a region's equipment gives each piece that
has a reading in a fault range, readings missing or a history too thin to tell, as a whole record and in the system's
order: each reading with its latest figure, the trend with its sentence and the comparison with the fault history with
its sentence, the count and the fault ids. What the system does not do is read the site notes and set the planned work at
the site against the readings. That is the one judgement of this job, and the model step gives it, only for the equipment
that has a site note or planned work beside a reading in a range. Code writes every row, the summary, the body of the
save and the reply.

find_region(message)                       the region the message names, or all regions
find_day(message)                          the day of the list the message gives, or none for the operator's own date
find_the_list(message)                     the region and the day, as the arguments of the read
checked_read(listing, asked)               the read of the equipment, or a stop
prepare(listing, asked)                    the question for the model: the equipment it reads, with its notes and work
check_answer(listing, answer)              the model's answer held to what was read, or a stop
save_body(listing, judged)                 the body of save_maintenance_proposal
render_reply(listing, judged, saved)       the reply, in the shape the agent's instructions set

listing is what list_equipment_with_fault_signs returns, answer the model's JSON and saved what save_maintenance_proposal
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

ASKED_FOR = r"\bmaintenance\s+proposal\s+for\s+(?:the\s+)?(.+?)(?:\s+region)?\s*[.?!]?\s*$"
ALL_REGIONS = "all regions"
NO_REGION = "Larkstone has no region named"
SIGNS, EXPLAINED, DISAGREE, UNTOLD = "fault signs", "explained by the records", "disagree", "cannot be told"
JUDGED_MARKS = (SIGNS, EXPLAINED, DISAGREE)
STANDINGS = ("fault signs", "cannot be told", "history too thin to tell")
# The proposal names the next step for the maintenance planners: the first of these that holds, by the marks of the findings.
PROPOSALS = ((DISAGREE, "settle the records that disagree before raising any work order"),
             (SIGNS, "decide on a work order for the equipment with fault signs"),
             (UNTOLD, "get the missing readings before judging that equipment"))
NOTHING_TO_ACT = "nothing to act on: the signs are explained by the records"
DATE = r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}\b"
DAY_AFTER = r"\s+for\s*(?:%s)?\s*(?=[.?!]|$)"
ASKED = r"\bmaintenance\s+proposal\s+for\b"
NO_LIST = "No maintenance proposal was written and nothing was saved."
AUTHOR = "Predictive Maintenance (workflow form)"
DECIDES = "The maintenance planners decide what is serviced and when."
NO_DATE = "The records give no date for any fault."
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was saved."
MONTH = r"\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}"
READ_KEYS = ("region", "count", "items", "sentence", "in_order", "without_a_place", "left_out", "day", "list_held_for_the_day")
ITEM_KEYS = ("resource_id", "name", "role", "model", "model_code", "site_ids", "region", "place", "readings", "standing_worked_out",
             "standing_sentence", "record", "site_notes", "planned_work_at_the_site_in_the_last_14_days")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(name):
    """A name as plain lower-case words, to compare two names."""
    return " ".join(str(name or "").lower().split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _quoted(text):
    """Words of a record between quotation marks, closed as a sentence: "The string was replaced." or "the string"."""
    text = _plain(text)
    return '"%s"' % text if text[-1:] in ".!?" else '"%s".' % text


def _date(iso):
    """2026-11-05 as 5 Nov 2026."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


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
    """The words of the form's field where the run was started from the form and not from a typed message. The step is
    given the message with the form's field after it. The published form gives its fields as JSON text, such as
    {"region": "Tallowby"} Tallowby; the builder's test gives one line a field, such as region: Tallowby Tallowby.
    Words given twice count once. None for a typed message."""
    text = " ".join(str(message or "").split())
    values = None
    if text.startswith("{"):
        try:
            form, end = json.JSONDecoder().raw_decode(text)
        except ValueError:
            form = None
        if isinstance(form, dict):
            # The Work Room's form adds fields of its own beside the form's (a preset, a list of sources):
            # only a field that holds text or a number is a word of the form.
            values = [v for v in form.values() if isinstance(v, (str, int, float)) and not isinstance(v, bool)] + [text[end:]]
    else:
        line = re.fullmatch(r"[a-z][a-z0-9_]*:(.*)", text)
        if line:
            said = line.group(1).split()
            half = len(said) // 2
            values = [" ".join(said[:half] if half and said[:half] == said[half:] else said)]
    if values is None:
        return None
    words = []
    for value in values:
        value = " ".join(str("" if value is None else value).split())
        if value and value not in words:
            words.append(value)
    return " ".join(words)


def find_region(message):
    """The region the message names after "maintenance proposal for", or all regions. No region stops the run with the two
    sentences the instructions set. The system says whether it holds the name. A day after the region, or the empty place
    the form leaves for one, is not part of its name."""
    words = form_words(message)
    if words is not None:
        # The form's field holds the region alone: it is read as "maintenance proposal for <the field>".
        words = " ".join(re.sub(DATE, " ", words).split())
        message = words if re.search(ASKED_FOR, words, re.I) or not words else "maintenance proposal for %s" % words
    text = re.sub(DAY_AFTER % DATE, "", " ".join(str(message or "").split()), flags=re.I)
    # The sentence that asks ends at its full stop. The canvas may put the form's region after that stop.
    start = re.search(ASKED, text, re.I)
    end = re.search(r"[.?!](?:\s|$)", text[start.end():]) if start else None
    text = text[:start.end() + end.end()].strip() if end else text
    found = re.search(ASKED_FOR, text, re.I)
    if not found or not found.group(1).strip():
        raise SystemExit("Please name the region the maintenance proposal is for, or all regions. %s" % NOTHING_READ)
    name = found.group(1).strip().rstrip(".")
    if _words(name) in ("all", "every region", "all the regions", "all regions"):
        return ALL_REGIONS
    if re.search(r"\bRES-\d+", name, re.I) or " and " in name:
        raise SystemExit("The message must name one region, or all regions, and it names %s. %s" % (name, NOTHING_READ))
    return name


def find_day(message):
    """The day of the list, as 2026-11-28, or "" for the operator's own date: the first day written as 28 Nov 2026 or as
    2026-11-28, in the form's fields or after the region in the message. Words after the region and "for" that are not a
    day stop the run before any read."""
    words = form_words(message)
    text = words if words is not None else " ".join(str(message or "").split())
    day = re.search(DATE, text)
    if day:
        return _iso(day.group(0))
    # The words after the region and "for", up to the full stop. The canvas may put the form's region after that stop.
    rest = re.search(r"\bmaintenance\s+proposal\s+for\s+[^.?!]+?\s+for\s+([^.?!]*)", text, re.I)
    if words is None and rest and rest.group(1).strip(" .?!"):
        raise SystemExit("The day the message gives, %s, could not be read as a date. %s" % (rest.group(1).strip(" .?!"), NOTHING_READ))
    return ""


def find_the_list(message):
    """The arguments of the read: the region the message names, or all regions, and the day of the list ("" for the
    operator's own date)."""
    day = find_day(message)
    return {"region": find_region(message), "day": day}


def _asked(asked):
    """What step 2 found, as the region and the day. It arrives as the JSON text step 2 printed, or as a region alone."""
    if isinstance(asked, dict):
        return _plain(asked.get("region")), _plain(asked.get("day"))
    text = _plain(asked)
    if text.startswith("{"):
        found = json.loads(text)
        return _plain(found.get("region")), _plain(found.get("day"))
    return text, ""


def checked_read(listing, asked=""):
    """The read of the equipment as a Python value, or a stop. A region the system does not hold stops with the three
    sentences the instructions set. Otherwise the read must be the region asked for, hold every part the proposal is
    written from, keep the system's order and agree with itself."""
    listing = _loaded(listing)
    asked, day = _asked(asked)
    if not isinstance(listing, dict) or not isinstance(listing.get("items"), list):
        raise SystemExit("The equipment of the region was not read. %s" % NOTHING)
    sentence = _plain(listing.get("sentence"))
    if not listing["items"] and sentence.startswith(NO_REGION):
        regions = re.search(r"Its regions are (.+?)\. No equipment was listed\.", sentence)
        if not regions:
            raise SystemExit("The performance system holds no region named %s, and its answer does not list its regions. %s"
                             % (_plain(asked or listing.get("region")), NOTHING))
        raise SystemExit("The performance system holds no region named %s. The operator's regions are %s. %s"
                         % (_plain(asked or listing.get("region")), regions.group(1), NOTHING))
    if listing.get("list_held_for_the_day") is False:
        raise SystemExit("%s %s" % (_sentence(sentence), NO_LIST))
    if day and _plain(listing.get("day")) != day:
        raise SystemExit("The message asks for the list of %s and the equipment read is of %s. %s"
                         % (day, _plain(listing.get("day")) or "no day", NOTHING))
    missing = [key for key in READ_KEYS if key not in listing]
    if missing:
        raise SystemExit("The read of the equipment does not hold %s, so the proposal cannot be written from it. %s"
                         % (", ".join(missing), NOTHING))
    region = _plain(listing["region"])
    if asked and _words(region) != _words(asked):
        raise SystemExit("The message names %s and the equipment read is of %s. %s" % (_plain(asked), region or "no region", NOTHING))
    items = listing["items"]
    if listing["count"] != len(items):
        raise SystemExit("The read of %s gives %s pieces of equipment and lists %d. %s" % (region, listing["count"], len(items), NOTHING))
    faults, ids = [], []
    for n, item in enumerate(items, start=1):
        lacks = [key for key in ITEM_KEYS if key not in item] if isinstance(item, dict) else list(ITEM_KEYS)
        if lacks:
            faults.append("item %d of the list does not hold %s" % (n, ", ".join(lacks)))
            continue
        rid = item["resource_id"]
        ids.append(rid)
        if not re.fullmatch(r"RES-\d{4}", str(rid)):
            faults.append("%s is not an id of equipment" % rid)
        if region != ALL_REGIONS and _words(item["region"]) != _words(region):
            faults.append("%s is equipment of %s" % (rid, item["region"]))
        if item["standing_worked_out"] not in STANDINGS:
            faults.append('%s has the standing "%s", which the list does not give' % (rid, item["standing_worked_out"]))
        elif (item["standing_worked_out"] == SIGNS) != (item["place"] is not None):
            faults.append("%s has the standing %s and %s place in the order" % (rid, item["standing_worked_out"],
                                                                              "no" if item["standing_worked_out"] == SIGNS else "a"))
        for r in item["readings"]:
            c = r.get("comparison") or {}
            if not _plain(c.get("sentence")) or not _plain((r.get("trend") or {}).get("sentence")):
                faults.append("a reading of %s has no sentence on its trend or its comparison" % rid)
    if len(set(ids)) != len(ids):
        faults.append("a piece of equipment is listed twice")
    placed = [i["resource_id"] for i in items if isinstance(i, dict) and i.get("place") is not None]
    if not faults and (placed != listing["in_order"] or [i["place"] for i in items if i.get("place") is not None] != list(range(1, len(placed) + 1))):
        faults.append("the places of the list are not the system's order")
    if not faults and [i["resource_id"] for i in items if i.get("place") is None] != listing["without_a_place"]:
        faults.append("the equipment with no place is not the list's")
    if faults:
        raise SystemExit("The read of %s cannot be used: %s. %s" % (region, "; ".join(faults), NOTHING))
    return listing


def _to_read(item):
    """True when a reader has something to set beside the readings: a site note, or planned work at the site."""
    return item["standing_worked_out"] == SIGNS and bool(item["site_notes"] or item["planned_work_at_the_site_in_the_last_14_days"])


def prepare(listing, asked=""):
    """The question for the model: each piece of equipment with fault signs that has a site note or planned work beside it,
    with the readings in a range in the system's words, the record, the notes and the planned work. Equipment with
    neither is marked fault signs by code, and equipment that cannot be told is marked so by code."""
    listing = checked_read(listing, asked)
    out = []
    for item in listing["items"]:
        if not _to_read(item):
            continue
        out.append({"equipment": item["resource_id"],
                    "what_it_is": "%s %s, %s" % (item["role"], item["model_code"], ", ".join(item["site_ids"])),
                    "readings_in_a_fault_range": [_sentence(r["latest_weekly_figure_words"]) + " " + _plain(r["comparison"]["sentence"])
                                                  for r in item["readings"] if r["comparison"]["status"] == "in the range"],
                    "record": (item["record"] or {}).get("sentence"),
                    "site_notes": [{"date": _date(n["date"]), "written_by": n["written_by"], "text": n["text"]}
                                   for n in item["site_notes"]],
                    "planned_work": [{"change_id": w["change_id"], "text": w["sentence"]}
                                     for w in item["planned_work_at_the_site_in_the_last_14_days"]]})
    return {"region": _plain(listing["region"]), "equipment": out}


def check_answer(listing, answer):
    """The model's answer held to what was read. Every piece of equipment the question gave is judged once, with one of the
    three marks. explained by the records names a change of its planned work, or quotes its site note word for word.
    disagree quotes its site note word for word, and gives the date from which the note says the readings no longer
    describe the equipment, a date the quote holds. Any fault stops the run before the save."""
    listing = checked_read(listing)
    answer = _loaded(answer)
    asked = {item["resource_id"]: item for item in listing["items"] if _to_read(item)}
    if not isinstance(answer, dict) or not isinstance(answer.get("equipment"), list):
        raise SystemExit("The model's answer holds no list of equipment. %s" % NOTHING)
    judged, faults = {}, []
    for entry in answer["equipment"]:
        rid = _plain((entry or {}).get("equipment")).upper()
        mark = _plain((entry or {}).get("mark")).lower()
        quote = str((entry or {}).get("quote") or "").strip()
        change = _plain((entry or {}).get("change_id")).upper()
        since = _plain((entry or {}).get("readings_before"))
        if rid not in asked:
            faults.append("the answer judges %s, which it was not asked about" % (rid or "an entry with no id"))
            continue
        if rid in judged:
            faults.append("the answer judges %s twice" % rid)
            continue
        item = asked[rid]
        notes = [n["text"] for n in item["site_notes"]]
        works = [w["change_id"] for w in item["planned_work_at_the_site_in_the_last_14_days"]]
        if mark not in JUDGED_MARKS:
            faults.append('the mark of %s, "%s", is not one of: %s' % (rid, mark, ", ".join(JUDGED_MARKS)))
            continue
        if quote and (len(quote) > 300 or not any(quote in n for n in notes)):
            faults.append("the quote given for %s is not in its site notes letter for letter" % rid)
            continue
        if change and change not in works:
            faults.append("%s is not planned work at the site of %s" % (change, rid))
            continue
        if mark == EXPLAINED and not (change or quote):
            faults.append("%s is marked explained by the records and names no planned work and quotes no note" % rid)
        elif mark == DISAGREE and not quote:
            faults.append("%s is marked disagree and quotes no site note" % rid)
        elif mark == DISAGREE and not (re.fullmatch(MONTH, since) and since in quote):
            faults.append("%s is marked disagree and gives no date the quote holds from which the readings no longer apply" % rid)
        elif mark == SIGNS and (quote or change):
            faults.append("%s is marked fault signs and still quotes a record" % rid)
        else:
            judged[rid] = {"mark": mark, "quote": quote, "change_id": change, "readings_before": since}
    left = [rid for rid in asked if rid not in judged]
    if left and not faults:
        faults.append("the answer leaves out %s" % ", ".join(left))
    if faults:
        raise SystemExit("The model's answer was not used: %s. %s" % ("; ".join(faults), NOTHING))
    for item in listing["items"]:
        rid = item["resource_id"]
        if rid not in judged:
            judged[rid] = {"mark": SIGNS if item["standing_worked_out"] == SIGNS else UNTOLD, "quote": "", "change_id": "",
                           "readings_before": ""}
    return judged


def _what_it_is(item):
    return "%s %s, %s %s, %s" % (item["resource_id"], item["name"], item["role"], item["model_code"], ", ".join(item["site_ids"]))


def _reading_cell(item):
    parts = []
    for r in item["readings"]:
        text = "%s: %s. %s" % (r["label"], _plain(r["latest_weekly_figure_words"]), _sentence(r["trend"]["sentence"]))
        day = r.get("latest_daily_reading")
        if day:
            text += " Latest daily reading: %s." % _plain(day["words"])
        parts.append(text[0].upper() + text[1:])
    return " ".join(parts)


def _history_cell(item):
    return " ".join(_sentence(r["comparison"]["sentence"]) for r in item["readings"])


def _proposed_cell(item, judged):
    j = judged[item["resource_id"]]
    rid = item["resource_id"]
    if j["mark"] == SIGNS:
        ids = sorted({f for r in item["readings"] if r["comparison"]["status"] == "in the range" for f in r["comparison"]["matched_fault_ids"]})
        return ("An inspection of %s, %s %s, with the readings and the past faults %s. %s %s"
                % (rid, item["role"], item["model_code"], ", ".join(ids), NO_DATE, DECIDES))
    if j["mark"] == EXPLAINED:
        works = {w["change_id"]: w for w in item["planned_work_at_the_site_in_the_last_14_days"]}
        if j["change_id"]:
            w = works[j["change_id"]]
            return ("Nothing proposed. Planned work at the site: %s The reading in the range is set beside it, as the records give "
                    "it." % _sentence(w["sentence"]))
        return "Nothing proposed. The site note reads %s The reading in the range is set beside it, as the records give it." % _quoted(j["quote"])
    if j["mark"] == DISAGREE:
        note = next(n for n in item["site_notes"] if j["quote"] in n["text"])
        record = _sentence((item["record"] or {}).get("sentence") or "The record of the system gives the figure compared.")
        return ("Nothing proposed until the record is corrected. %s The site note of %s, by the %s, reads %s The readings before %s "
                "do not describe the equipment now in place. A person corrects the record."
                % (record, _date(note["date"]), note["written_by"], _quoted(j["quote"]), j["readings_before"]))
    statuses = {r["comparison"]["status"] for r in item["readings"]}
    if "cannot be told" in statuses:
        return "Nothing proposed. The comparison cannot be told, and nothing is estimated."
    return "Nothing proposed. The fault history holds too few faults of the model to tell."


def table_rows(listing, judged):
    return [{"equipment": item["resource_id"], "what": _what_it_is(item), "reading": _reading_cell(item),
             "history": _history_cell(item), "proposed": _proposed_cell(item, judged), "mark": judged[item["resource_id"]]["mark"]}
            for item in listing["items"]]


def proposal(judged):
    """The next step the proposal names: the first of PROPOSALS whose mark a finding holds, or nothing to act on."""
    marks = [j["mark"] for j in judged.values()]
    return next((words for mark, words in PROPOSALS if mark in marks), NOTHING_TO_ACT)


def summary_lines(listing, judged):
    region = _plain(listing["region"])
    where = "all regions" if region == ALL_REGIONS else "the %s region" % region
    rows = [item["resource_id"] for item in listing["items"]]
    by = {}
    for item in listing["items"]:
        by.setdefault(judged[item["resource_id"]]["mark"], []).append(item["resource_id"])
    lines = ["Maintenance proposal for %s: %d pieces of equipment, as the performance system lists them, in its order: %s."
             % (where, len(rows), ", ".join(rows)) if rows else
             "Maintenance proposal for %s: the performance system lists no equipment with fault signs, readings missing or a "
             "history too thin to tell." % where]
    if rows:
        explained = ["%s (%s)" % (rid, judged[rid]["change_id"] or "a site note") for rid in by.get(EXPLAINED, [])]
        lines.append("Fault signs: %s. Explained by the records: %s. A record and a site note disagree: %s. Cannot be told: %s."
                     % (", ".join(by.get(SIGNS, [])) or "none", ", ".join(explained) or "none",
                        ", ".join(by.get(DISAGREE, [])) or "none", ", ".join(by.get(UNTOLD, [])) or "none"))
    if listing["left_out"]:
        lines.append("Left out by the system, with every reading outside every range: %s." % ", ".join(listing["left_out"]))
    lines.append("%s %s" % (NO_DATE, DECIDES))
    if by.get(DISAGREE):
        lines.append("To settle first: the record of %s is to be corrected before its readings are relied on." % ", ".join(by[DISAGREE]))
    return lines


def save_body(listing, judged):
    """The body of save_maintenance_proposal: the region, the summary, one finding for each piece of equipment in the
    system's order, and the proposal."""
    listing = checked_read(listing)
    region = _plain(listing["region"])
    findings = [{"equipment": r["equipment"], "reading_and_trend": r["reading"], "fault_history": r["history"],
                 "proposed": r["proposed"], "mark": r["mark"]} for r in table_rows(listing, judged)]
    return {"region": "" if region == ALL_REGIONS else region, "summary": "\n".join(summary_lines(listing, judged)),
            "findings": findings, "proposal": proposal(judged), "drafted_by": AUTHOR}


def render_reply(listing, judged, saved):
    """The reply in the shape the instructions set. Written only when the system says the draft was applied and the draft it
    holds is the body that was checked."""
    listing = checked_read(listing)
    saved = _loaded(saved)
    body = save_body(listing, judged)
    draft = (saved or {}).get("draft") or {}
    if not (saved or {}).get("applied"):
        raise SystemExit("The system did not say the maintenance proposal was saved: %s %s"
                         % (_plain((saved or {}).get("detail") or "no answer."), NOTHING))
    if [(f["equipment"], f["mark"]) for f in draft.get("findings", [])] != [(f["equipment"], f["mark"]) for f in body["findings"]] \
            or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"]:
        raise SystemExit("The saved maintenance proposal is not the one that was checked. Read the saved maintenance proposals before "
                         "relying on it.")
    noted = _plain((draft.get("added_by_the_operator") or {}).get("sentence"))
    if noted and not noted.startswith("Every finding names equipment of the list"):
        raise SystemExit("The system noted on the saved proposal: %s Read the saved maintenance proposals before relying on it." % noted)
    out = ["Summary"] + summary_lines(listing, judged)
    out.append("Saved: the draft maintenance proposal was saved as version %s." % draft["version"])
    out += ["", "Draft maintenance proposal. For the maintenance planners. Not issued.", "",
            "| # | Equipment | Reading and trend | What the fault history shows | Proposed | Mark |", "|---|---|---|---|---|---|"]
    rows = table_rows(listing, judged)
    if not rows:
        out.append("| 1 | - | - | - | Nothing proposed: the system lists no equipment for %s. | - |" % _plain(listing["region"]))
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["what"], r["reading"], r["history"], r["proposed"], r["mark"])
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
