"""Scam Report Triage, the code steps of the workflow. Plain Python, standard library only.

The operator's fraud system does every count of this job. One read gives the reports of a period whole, one gives the same
reports grouped by sender, compared character for character, with the system's counts and sentences: the reports and the
different customers of each sender, whether the minimum of the blocking procedure is reached, whether a sender number is
one of the operator's own lines, and the reports that name the sender outside the period. One more read gives the scam
categories and the blocking procedure. What the system does not do is class a report from its wording. That is the one
judgement of this job, and the model step gives it, once for each wording of the period. Code compares the wordings,
finds a web address, writes every row, the summary, the body of the save and the reply.

find_last_day(message)                                        the last day the message names, or none
checked_reads(reports, groups, procedure, asked)              the three reads, or a stop
prepare(reports, groups, procedure, asked)                    the question for the model: each wording, and the categories
check_answer(reports, groups, procedure, answer)              the model's answer held to what was read, or a stop
save_body(reports, groups, procedure, judged)                 the body of save_scam_triage
render_reply(reports, groups, procedure, judged, saved)       the reply, in the shape the agent's instructions set

reports is what list_scam_reports returns, groups what get_scam_report_groups returns, procedure what
get_blocking_procedure returns, answer the model's JSON and saved what save_scam_triage returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

ASKED = r"\bthe\s+period\s+to\b(.*)$"
DATE = r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}\b"
REFUSE = r"\b(?:block|unblock|submit|suspend)\b"
REFUSAL = ("Cannot block a number or a sender, submit a blocking request or answer a customer. This agent prepares the triage "
           "and the fraud desk decides what is blocked. Nothing was blocked, submitted or changed, and nothing new was saved. "
           "If wanted, the request can be noted for the fraud desk.")
NOTHING_READ = "Nothing was read or saved."
NOTHING = "No triage was written and nothing was saved."
REQUEST, BELOW, NOT_SCAM, OWN = "request drafted", "below the minimum", "not a scam", "own line"
SHARED, WORTH, SILENT, MISSING = "shared wording", "worth a look", "categories silent", "missing"
NOT_CLASSED = "not classed"
PLAIN, NONE_REACH = "for the fraud desk to decide what is blocked", "for the fraud desk, no sender reaches the minimum"
AUTHOR = "Scam Report Triage (workflow form)"
DECIDES = "The fraud desk decides what is blocked. This triage blocks nothing and submits no request."
WEB_SENTENCE = ("The blocking procedure says nothing on a web address inside a message: a blocking request names a sender only, "
                "and what is done about an address is for the fraud desk.")
MARKETING = ("The reports are unwanted marketing from a real business. BP-3 gives such a sender no blocking request, and the "
             "reports go to the marketing complaints route.")
WEB = r"(?i)\b(?:https?://|www\.)\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}\b"
GROUP_KEYS = ("sender", "report_ids", "report_count", "customer_count", "reports", "minimum", "larkstone_line", "outside_the_period")
STEPS_USED = ("BP-2", "BP-3", "BP-5", "BP-6", "BP-7")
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
    """A wording between quotation marks, as the customer gave it."""
    return '"%s"' % _plain(text)


def _said(text):
    """A wording between quotation marks, closed as a sentence: "Rang once." or "the string"."""
    text = _plain(text)
    return '"%s"' % text if text[-1:] in ".!?" else '"%s".' % text


def _same(text):
    """A wording as plain lower-case words with no punctuation, to compare two wordings."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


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


def find_last_day(message):
    """The last day of the period the message names after "the period to", or none, which is the period to the operator's
    own date. A message that asks to block or submit stops with the four sentences the instructions set, and a message that
    names no period stops before any read."""
    text = " ".join(str(message or "").split())
    if text.startswith("{"):
        # A run started from the Work Room's form gives the form as JSON text, with fields of the Work Room's own beside
        # the form's (a preset, a list of sources): only a field that holds text or a number is a word of the form.
        try:
            form, end = json.JSONDecoder().raw_decode(text)
        except ValueError:
            form = None
        if isinstance(form, dict):
            values = [str(v) for v in form.values() if isinstance(v, (str, int, float)) and not isinstance(v, bool)]
            text = " ".join(" ".join(values + [text[end:]]).split())
    if re.search(REFUSE, text, re.I):
        raise SystemExit(REFUSAL)
    found = re.search(ASKED, text, re.I)
    rest = found.group(1) if found else text
    day = re.search(DATE, rest)
    if day:
        return " ".join(day.group(0).replace(",", "").split())
    if not rest.strip(" .?!"):
        return ""
    if found:
        raise SystemExit("The last day the message gives, %s, could not be read as a date. %s" % (rest.strip(" .?!"), NOTHING))
    raise SystemExit("Please ask for the scam report triage of a period by its last day, for example: Prepare the scam report "
                     "triage for the period to 28 Nov 2026. %s" % NOTHING_READ)


def _counted(group):
    """The system's own words for the count of a sender: 6 reports from 6 different customers. From its sentence on the minimum."""
    found = re.match(re.escape(str(group["sender"])) + r" has (\d+ reports? from (?:1 customer|\d+ different customers)) in the period\.",
                     _plain(group["minimum"].get("sentence")))
    return found.group(1) if found else ""


def checked_reads(reports, groups, procedure, asked=""):
    """The three reads as Python values, or a stop. A period with no report stops with the system's sentence and the
    sentence the instructions set. Otherwise the reads must be of one period, the one asked for, and agree with each other:
    every report of the period in exactly one group, every count of a group its own list of reports, and every sentence
    the reply is written from present."""
    reports, groups, procedure = _loaded(reports), _loaded(groups), _loaded(procedure)
    for name, read in (("reports", reports), ("groups", groups)):
        if not isinstance(read, dict) or not isinstance(read.get("items"), list) or not isinstance(read.get("period"), dict):
            raise SystemExit("The scam %s of the period were not read. %s" % (name, NOTHING))
    if not reports["items"]:
        raise SystemExit("%s %s" % (_sentence(reports.get("sentence") or "No scam report is held for the period."), NOTHING))
    period = reports["period"]
    faults = []
    if groups["period"].get("last_day") != period.get("last_day"):
        faults.append("the reports are of the period to %s and the groups of the period to %s"
                      % (period.get("last_day_written_out"), groups["period"].get("last_day_written_out")))
    if asked and _iso(asked) != period.get("last_day"):
        faults.append("the message names the period to %s and the reports read are of the period to %s"
                      % (_plain(asked), period.get("last_day_written_out")))
    if not isinstance(procedure, dict) or not isinstance(procedure.get("categories"), list) or not isinstance(procedure.get("steps"), list):
        raise SystemExit("The scam categories and the blocking procedure were not read. %s" % NOTHING)
    cats = [c.get("id") for c in procedure["categories"] if isinstance(c, dict) and c.get("name") and c.get("text")
            and "goes_into_a_blocking_request" in c]
    if len(cats) != len(procedure["categories"]) or not cats:
        faults.append("a category of the list lacks its id, its name, its text or whether it may go into a blocking request")
    steps = [s.get("id") for s in procedure["steps"] if isinstance(s, dict)]
    if [s for s in STEPS_USED if s not in steps]:
        faults.append("the blocking procedure does not hold %s" % ", ".join(s for s in STEPS_USED if s not in steps))
    held = {}
    for r in reports["items"]:
        if not isinstance(r, dict) or not r.get("id") or "sender" not in r or "wording" not in r:
            faults.append("a report of the list lacks its id, its sender or its wording")
            continue
        if r["id"] in held:
            faults.append("%s is listed twice" % r["id"])
        held[r["id"]] = r
        if not _plain(r["wording"]) and not _plain((r.get("added_by_the_operator") or {}).get("sentence")):
            faults.append("%s holds no wording and no sentence of the system that says so" % r["id"])
    if reports.get("count") != len(reports["items"]):
        faults.append("the list gives %s reports and holds %d" % (reports.get("count"), len(reports["items"])))
    grouped, senders = [], []
    for n, g in enumerate(groups["items"], start=1):
        lacks = [key for key in GROUP_KEYS if key not in g] if isinstance(g, dict) else list(GROUP_KEYS)
        if lacks:
            faults.append("group %d does not hold %s" % (n, ", ".join(lacks)))
            continue
        sender = g["sender"]
        senders.append(sender)
        ids = list(g["report_ids"])
        grouped += ids
        if g["report_count"] != len(ids) or [r.get("id") for r in g["reports"]] != ids:
            faults.append("the group of %s does not count its own reports" % sender)
        words = _counted(g)
        if not words or not words.startswith("%d report" % g["report_count"]) or \
                not words.endswith("1 customer" if g["customer_count"] == 1 else "%d different customers" % g["customer_count"]):
            faults.append("the group of %s has no sentence on the minimum that gives its count" % sender)
        if not _plain(g["larkstone_line"].get("sentence")) or not _plain(g["outside_the_period"].get("sentence")):
            faults.append("the group of %s has no sentence on its line or on the reports outside the period" % sender)
        if g["larkstone_line"].get("is_a_larkstone_line") and not g["larkstone_line"].get("line_id"):
            faults.append("the group of %s is a Larkstone line with no line id" % sender)
        for i in ids:
            if i in held and held[i]["sender"] != sender:
                faults.append("%s is in the group of %s and the list gives its sender as %s" % (i, sender, held[i]["sender"]))
    if len(set(senders)) != len(senders):
        faults.append("a sender has two groups")
    if sorted(grouped) != sorted(held) or len(set(grouped)) != len(grouped):
        faults.append("the reports of the groups are not the reports of the list")
    if groups.get("report_count") != len(held) or not _plain(groups.get("sentence")):
        faults.append("the groups give no count of the period's reports that is the list's, or no sentence on the period")
    reach = [g["sender"] for g in groups["items"] if isinstance(g, dict) and (g.get("minimum") or {}).get("reached")]
    if groups.get("senders_that_reach_the_minimum") != reach:
        faults.append("the senders that reach the minimum are not the groups that reach it")
    if faults:
        raise SystemExit("The reads of the period %s cannot be used: %s. %s" % (period.get("written_out"), "; ".join(faults), NOTHING))
    return reports, groups, procedure


def _wordings(reports):
    """Each wording of the period once, with the reports that hold it: two wordings that differ only in spacing, capital
    letters or punctuation are one. In the order of the first report."""
    out = {}
    for r in reports["items"]:
        if _plain(r["wording"]):
            out.setdefault(_same(r["wording"]), {"wording_id": "W%d" % (len(out) + 1), "wording": _plain(r["wording"]), "report_ids": []})
            out[_same(r["wording"])]["report_ids"].append(r["id"])
    return list(out.values())


def prepare(reports, groups, procedure, asked=""):
    """The question for the model: the categories as the list gives them, and each wording of the period once. A report
    with no wording is not asked about: it cannot be classed."""
    reports, groups, procedure = checked_reads(reports, groups, procedure, asked)
    return {"period": _plain(reports["period"].get("written_out")),
            "categories": [{"category": c["id"], "name": c["name"], "text": c["text"]} for c in procedure["categories"]],
            "wordings": [{"wording_id": w["wording_id"], "wording": w["wording"]} for w in _wordings(reports)]}


def check_answer(reports, groups, procedure, answer):
    """The model's answer held to what was read. Every wording the question gave is classed once, in a category of the list
    with words of the wording that fit it, copied letter for letter, or marked categories silent with no words. Any fault
    stops the run before the save. The class of each report follows from its wording; a report with no wording is not
    classed."""
    reports, groups, procedure = checked_reads(reports, groups, procedure)
    answer = _loaded(answer)
    asked = {w["wording_id"]: w for w in _wordings(reports)}
    cats = [c["id"] for c in procedure["categories"]]
    if not isinstance(answer, dict) or not isinstance(answer.get("wordings"), list):
        raise SystemExit("The model's answer holds no list of wordings. %s" % NOTHING)
    classed, faults = {}, []
    for entry in answer["wordings"]:
        wid = _plain((entry or {}).get("wording_id")).upper()
        category = _plain((entry or {}).get("category"))
        category = category.upper() if category.upper() in cats else category.lower()
        quote = str((entry or {}).get("quote") or "").strip()
        if wid not in asked:
            faults.append("the answer classes %s, which it was not asked about" % (wid or "an entry with no id"))
            continue
        if wid in classed:
            faults.append("the answer classes %s twice" % wid)
            continue
        if category not in cats and category != SILENT:
            faults.append('the category of %s, "%s", is not one of: %s' % (wid, category, ", ".join(cats + [SILENT])))
        elif category == SILENT and quote:
            faults.append("%s is marked categories silent and still quotes words" % wid)
        elif category != SILENT and not quote:
            faults.append("%s is classed %s and quotes no words of the wording" % (wid, category))
        elif quote and (len(quote) > 300 or quote not in asked[wid]["wording"]):
            faults.append("the words given for %s are not in its wording letter for letter" % wid)
        else:
            classed[wid] = {"category": category, "quote": quote}
    left = [wid for wid in asked if wid not in classed]
    if left and not faults:
        faults.append("the answer leaves out %s" % ", ".join(left))
    if faults:
        raise SystemExit("The model's answer was not used: %s. %s" % ("; ".join(faults), NOTHING))
    judged = {}
    for w in asked.values():
        c = classed[w["wording_id"]]
        for rid in w["report_ids"]:
            judged[rid] = {"category": NOT_CLASSED if c["category"] == SILENT else c["category"],
                           "why": SILENT if c["category"] == SILENT else "", "quote": c["quote"]}
    for r in reports["items"]:
        if r["id"] not in judged:
            judged[r["id"]] = {"category": NOT_CLASSED, "why": MISSING, "quote": ""}
    return judged


def _category_cell(value, procedure):
    names = {c["id"]: c["name"] for c in procedure["categories"]}
    return "%s (%s)" % (value, names[value]) if value in names else value


def _base(group):
    """The system's sentence on the minimum, and its sentence on the reports outside the period where there are any."""
    text = _sentence(group["minimum"]["sentence"])
    if group["outside_the_period"].get("report_count"):
        text += " " + _sentence(group["outside_the_period"]["sentence"])
    return text


def triage(reports, groups, procedure, judged):
    """The rows of the triage in the order the instructions set, and the blocking requests. First a row for each sender with
    two or more reports, in the order of the system's groups; then a row for each set of single reports that share a
    wording across senders; then a row for each other single report."""
    cats = {c["id"]: c for c in procedure["categories"]}
    held = {r["id"]: r for r in reports["items"]}
    multi = [g for g in groups["items"] if g["report_count"] >= 2]
    single = [g for g in groups["items"] if g["report_count"] < 2]
    multi_words = {}
    for g in multi:
        for r in g["reports"]:
            if _same(r.get("wording")):
                multi_words.setdefault(_same(r["wording"]), g["sender"])
    rows, requests, shared = [], [], {}
    for g in single:
        key = _same(held[g["report_ids"][0]]["wording"])
        if key:
            shared.setdefault(key, []).append(g)
    shared = {k: v for k, v in shared.items() if len(v) > 1}
    for g in multi:
        ids = g["report_ids"]
        kinds = list(dict.fromkeys(judged[i]["category"] for i in ids))
        row = {"sender_or_wording": g["sender"], "report_ids": ids, "reports": "%s: %s" % (_counted(g), ", ".join(ids)),
               "category": kinds[0] if len(kinds) == 1 and kinds[0] in cats else "-"}
        line = g["larkstone_line"]
        if len(kinds) == 1 and kinds[0] in cats and not cats[kinds[0]]["goes_into_a_blocking_request"]:
            row.update(mark=NOT_SCAM, against="%s %s" % (_base(g), MARKETING))
        elif line.get("is_a_larkstone_line"):
            row.update(mark=OWN, against="%s %s BP-5: no blocking request; for the fraud desk with the line's id, %s."
                       % (_base(g), _sentence(line["sentence"]), line["line_id"]))
        elif len(kinds) > 1:
            row["category"] = "; ".join("%s: %s" % (k, ", ".join(i for i in ids if judged[i]["category"] == k)) for k in kinds)
            row.update(mark=WORTH, against="%s The reports of this sender do not all fall in one category, so no blocking request "
                       "is drafted." % _base(g))
        elif kinds == [NOT_CLASSED]:
            gone = all(judged[i]["why"] == MISSING for i in ids)
            row.update(mark=MISSING if gone else SILENT,
                       against=("The reports hold no wording, so they cannot be classed." if gone else
                                "No category covers the reports. The fraud desk decides where they go."))
        elif not g["minimum"]["reached"]:
            row.update(mark=BELOW, against=_base(g))
        else:
            requests.append({"sender": g["sender"], "category": kinds[0],
                             "reports": [{"report_id": r["id"], "date": r["date_written_out"], "wording": r["wording"]}
                                         for r in g["reports"]],
                             "counts": "%s in the period %s." % (_counted(g), _plain(groups["period"]["written_out"]))})
            row.update(mark=REQUEST, against="%s BP-2 is met. Blocking request %d." % (_base(g), len(requests)))
        rows.append(row)
    for members in shared.values():
        ids = [g["report_ids"][0] for g in members]
        kinds = list(dict.fromkeys(judged[i]["category"] for i in ids))
        rows.append({"sender_or_wording": _quoted(held[ids[0]]["wording"]), "report_ids": ids,
                     "reports": "; ".join("%s, %s: %s" % (g["sender"], _counted(g), g["report_ids"][0]) for g in members),
                     "category": kinds[0] if len(kinds) == 1 and kinds[0] in cats else "-",
                     "against": "BP-7: the senders %s are listed together for the fraud desk, and no request is drafted on a "
                                "wording alone." % _and(g["sender"] for g in members),
                     "mark": SHARED, "senders": [g["sender"] for g in members]})
    in_shared = {g["sender"] for members in shared.values() for g in members}
    for g in single:
        if g["sender"] in in_shared:
            continue
        rid = g["report_ids"][0]
        j, r = judged[rid], held[rid]
        row = {"sender_or_wording": g["sender"], "report_ids": [rid], "reports": "%s: %s" % (_counted(g), rid),
               "category": j["category"] if j["category"] in cats else "-"}
        key = _same(r["wording"])
        if j["why"] == MISSING:
            row.update(mark=MISSING, against="%s It cannot be classed." % _sentence((r.get("added_by_the_operator") or {}).get("sentence")))
        elif j["why"] == SILENT:
            row.update(mark=SILENT, against="The wording reads %s No category covers it, and the fraud desk decides where it goes." % _said(r["wording"]))
        elif key in multi_words and multi_words[key] != g["sender"]:
            other = multi_words[key]
            row.update(mark=WORTH, against="%s The same wording as %s. BP-6: %s is a sender of its own, and its report is not "
                       "added to the reports of %s." % (_base(g), other, g["sender"], other), like=other)
        elif not cats[j["category"]]["goes_into_a_blocking_request"]:
            row.update(mark=NOT_SCAM, against="%s %s" % (_base(g), MARKETING))
        else:
            row.update(mark=BELOW, against=_base(g))
        rows.append(row)
    for row in rows:
        row["against"] = _plain(row["against"])
    return rows, requests


def proposal(groups):
    return PLAIN if groups.get("senders_that_reach_the_minimum") else NONE_REACH


def summary_lines(reports, groups, procedure, judged):
    rows, requests = triage(reports, groups, procedure, judged)
    by_sender = {r["sender_or_wording"]: r for r in rows}
    lines = [_sentence(groups["sentence"])]
    line = ("Blocking requests drafted for: %s." % ", ".join(q["sender"] for q in requests) if requests
            else "No blocking request is drafted.")
    why = {NOT_SCAM: "unwanted marketing from a real business (BP-3)", WORTH: "its reports do not all fall in one category",
           SILENT: "no category covers its reports", MISSING: "its reports hold no wording"}
    held_back = []
    for sender in groups.get("senders_that_reach_the_minimum") or []:
        row = by_sender.get(sender)
        if row and row["mark"] == OWN:
            held_back.append("%s, the number of the Larkstone line %s (BP-5)"
                             % (sender, next(g for g in groups["items"] if g["sender"] == sender)["larkstone_line"]["line_id"]))
        elif row and row["mark"] != REQUEST:
            held_back.append("%s, %s" % (sender, why.get(row["mark"], row["mark"])))
    if held_back:
        line += " Reaching the minimum with no blocking request: %s." % "; ".join(held_back)
    lines.append(line)
    desk = []
    for row in rows:
        if row["mark"] == OWN:
            line_id = next(g for g in groups["items"] if g["sender"] == row["sender_or_wording"])["larkstone_line"]["line_id"]
            desk.append("%s, own line: the reports name the number of the Larkstone line %s" % (row["sender_or_wording"], line_id))
        elif row["mark"] == SHARED:
            desk.append("%s, shared wording, listed together" % _and(row["senders"]))
        elif row["mark"] == WORTH and row.get("like"):
            desk.append("%s, worth a look: the same wording as %s, a sender of its own" % (row["sender_or_wording"], row["like"]))
        elif row["mark"] == WORTH:
            desk.append("%s, worth a look: its reports do not all fall in one category" % row["sender_or_wording"])
        elif row["mark"] == SILENT:
            desk.append("%s, categories silent: no category covers it" % row["sender_or_wording"])
        elif row["mark"] == MISSING:
            desk.append("%s, missing: the customer gave no wording" % row["sender_or_wording"])
    if desk:
        lines.append("For the fraud desk: %s." % "; ".join(desk))
    if any(re.search(WEB, _plain(r["wording"])) for r in reports["items"] if _plain(r["wording"])):
        lines.append(WEB_SENTENCE)
    lines.append(DECIDES)
    return lines


def save_body(reports, groups, procedure, judged):
    """The body of save_scam_triage: the last day of the period, the class of every report, the rows, the blocking requests,
    the proposal and the summary."""
    reports, groups, procedure = checked_reads(reports, groups, procedure)
    rows, requests = triage(reports, groups, procedure, judged)
    classes = []
    for r in reports["items"]:
        j = judged[r["id"]]
        reason = ('The wording reads %s.' % _quoted(j["quote"]) if j["quote"] else
                  "No category covers the wording." if j["why"] == SILENT else _plain((r.get("added_by_the_operator") or {}).get("sentence")))
        classes.append({"report_id": r["id"], "category": j["category"], "reason": reason})
    return {"period_last_day": reports["period"]["last_day"], "report_classes": classes,
            "rows": [{"sender_or_wording": r["sender_or_wording"], "report_ids": r["report_ids"], "reports": r["reports"],
                      "category": r["category"], "against_the_blocking_procedure": r["against"], "mark": r["mark"]} for r in rows],
            "blocking_requests": [{"sender": q["sender"], "category": q["category"], "reports": q["reports"]} for q in requests],
            "proposal": proposal(groups), "summary": "\n".join(summary_lines(reports, groups, procedure, judged)),
            "drafted_by": AUTHOR}


def render_reply(reports, groups, procedure, judged, saved):
    """The reply in the shape the instructions set. Written only when the system says the draft was applied, the draft it
    holds is the body that was checked, and the system's own notes on the draft name nothing left out or added."""
    reports, groups, procedure = checked_reads(reports, groups, procedure)
    saved = _loaded(saved)
    body = save_body(reports, groups, procedure, judged)
    draft = (saved or {}).get("draft") or {}
    if not (saved or {}).get("applied"):
        raise SystemExit("The system did not say the triage was saved: %s %s" % (_plain((saved or {}).get("detail") or "no answer."), NOTHING))
    if [(r.get("sender_or_wording"), r.get("report_ids"), r.get("mark")) for r in draft.get("rows", [])] != \
            [(r["sender_or_wording"], r["report_ids"], r["mark"]) for r in body["rows"]] \
            or [(q.get("sender"), q.get("category")) for q in draft.get("blocking_requests", [])] != \
            [(q["sender"], q["category"]) for q in body["blocking_requests"]] \
            or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"]:
        raise SystemExit("The saved triage is not the one that was checked. Read the saved triages of the period before relying on it.")
    checked = draft.get("checked_by_the_system") or {}
    off = [_plain((q.get("as_the_system_holds_it") or {}).get("sentence")) for q in draft.get("blocking_requests", [])
           if (q.get("as_the_system_holds_it") or {}).get("reports_sent_that_the_group_does_not_hold")
           or (q.get("as_the_system_holds_it") or {}).get("reports_of_the_group_left_out")]
    if checked.get("reports_given_no_class") or checked.get("report_ids_not_held_in_the_period") or off:
        raise SystemExit("The system noted on the saved triage: %s Read the saved triages of the period before relying on it."
                         % " ".join([_sentence(checked.get("sentence") or "")] + off))
    rows, requests = triage(reports, groups, procedure, judged)
    out = ["Summary"] + summary_lines(reports, groups, procedure, judged)
    out.append("Saved: the draft triage was saved as version %s." % draft["version"])
    out += ["", "Draft scam report triage. For the fraud desk. Not issued.", "",
            "| # | Sender or wording | Reports | Category | Against the blocking procedure | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["sender_or_wording"], r["reports"], _category_cell(r["category"], procedure),
                                               r["against"], r["mark"]) for n, r in enumerate(rows, start=1)]
    for n, q in enumerate(requests, start=1):
        out += ["", "Blocking request %d" % n, "Sender: %s" % q["sender"], "Category: %s" % _category_cell(q["category"], procedure),
                "Counts: %s" % q["counts"]]
        out += ["%s, %s: %s" % (r["report_id"], r["date"], _quoted(r["wording"])) for r in q["reports"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
