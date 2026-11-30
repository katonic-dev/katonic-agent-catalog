"""Capacity Huddle Summary, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system already does the whole of this job's judging. One read of a day's capacity
snapshot sets out every ward, a quiet ward included, with its beds, the beds closed by the bed board and every closure
record, the occupied beds, the day's expected discharges and admissions, and worked out: the open beds, the occupancy,
the beds free by evening, a standing (level 1 to level 4, rules silent, disagree) with the system's own sentence, the
figures by each record where two records of a closure differ, the delayed patients each with the system's sentence,
the encounters not counted as delayed, the register's flags of delayed patients, the site totals and the proposal the
rules give. So code writes every row of the summary, every line of the summary and the proposal from those fields, and
there is no model step: nothing is left for a reader to judge.

find_day(message)                  the day the message or the form asks for, as 2026-11-30, or the word today
checked_read(read, asked_for)      the read as a Python value, or a stop: the day asked for, with every part
save_body(read, asked_for)         the arguments of save_capacity_huddle_summary: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_capacity_snapshot returns and saved what save_capacity_huddle_summary returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import datetime
import json
import re

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DAY_WRITTEN = r"\b(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+(\d{4})\b"
DAY_ISO = r"\b(?:cap-)?(\d{4})-(\d{2})-(\d{2})\b"
LEAD = r"\bprepare\s+the\s+capacity\s+huddle\s+summary(?:\s+for)?\b"
TODAY = "today"
EMPTY = ("", "today", "null", "none", "undefined")
AUTHOR = "Capacity Huddle Summary (workflow form)"
NOTHING = "Nothing was summarised or saved."
WARD_MARKS = ("level 1", "level 2", "level 3", "level 4", "rules silent", "disagree")
FLAG = "flag on record"
SETTLE = "for the site manager, a record to settle first"
HIGH = "for the site manager, a ward at level 3 or 4"
NONE_ABOVE = "for the site manager, no ward above level 2"
BED_BOARD = "the bed board"
HEADING = "Draft capacity huddle summary. For the site manager. Not issued."
TABLE_HEAD = "| # | Ward | Beds and occupancy | Today | Delayed, medically optimised | Mark |"
READ_KEYS = ("id", "date", "taken_written_out", "wards", "added_by_the_organisation")
ADDED_KEYS = ("day_read_sentence", "site_sentence", "standing_by_ward", "proposal_the_rules_give")
WARD_KEYS = ("ward_id", "ward_name", "adult_ward", "beds", "beds_closed_by_the_bed_board", "occupied",
             "discharges_expected", "held_encounters_expected_to_leave", "admissions_planned",
             "admissions_emergency_expected", "admissions_expected", "closure_records", "added_by_the_organisation")
WARD_ADDED_KEYS = ("open_beds", "occupancy_percent", "beds_free_by_evening", "standing", "sentence", "figures_by_record",
                   "delayed_patients", "not_counted_as_delayed", "flags")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" or text[-2:] in (".\"", "?\"", "!\"") else text + "."


def _written(iso):
    """2026-11-30 as the system writes a day: 30 Nov 2026."""
    day = datetime.date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _iso(year, month, day, as_given):
    try:
        return datetime.date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        raise SystemExit("The inpatient system reads a day written as day, short month and year, for example 3 Feb 2027, "
                         "and \"%s\" is not a day of the calendar. %s" % (_plain(as_given), NOTHING))


def find_day(message):
    """The day the message (or the form's field) asks for, as 2026-11-30, or the word today where it names no day, so
    that the inpatient system reads the organisation's day and names the day it read. A message that names two
    different days, or words in the place of the day that are not a day, such as next week, stops the run."""
    text = message or ""
    found = set()
    for day, month, year in re.findall(DAY_WRITTEN, text, re.I):
        found.add(_iso(year, MONTHS.index(month[:3].capitalize()) + 1, day, "%s %s %s" % (day, month, year)))
    for year, month, day in re.findall(DAY_ISO, text, re.I):
        found.add(_iso(year, month, day, "%s-%s-%s" % (year, month, day)))
    if len(found) > 1:
        raise SystemExit("The message must name one day. It names %s. %s"
                         % (", ".join(_written(d) for d in sorted(found)), NOTHING))
    if found:
        return found.pop()
    rest = " ".join(re.sub(LEAD, " ", text, flags=re.I).replace(".", " ").replace(",", " ").split())
    if rest.lower() in EMPTY:
        return TODAY
    raise SystemExit("The inpatient system reads a day written as day, short month and year, for example 3 Feb 2027, or "
                     "the word today, and the message gives \"%s\". %s" % (rest, NOTHING))


def checked_read(read, asked_for=""):
    """The read of the day as a Python value, or a stop: it must be the snapshot of the day asked for (any day the
    system names, where the message asked for today), hold every part the summary is written from, give each ward once
    with a standing of the closed list, and give the proposal its standings give."""
    read = _loaded(read)
    if not isinstance(read, dict) or not str(read.get("id") or "").startswith("CAP-") or not read.get("wards"):
        raise SystemExit("The capacity snapshot was not read. %s" % NOTHING)
    if asked_for and asked_for != TODAY and read.get("date") != asked_for:
        raise SystemExit("The message asks for %s and the snapshot that was read is %s. %s"
                         % (_written(asked_for), read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    for w in read["wards"]:
        missing += ["%s of %s" % (k, w.get("ward_id")) for k in WARD_KEYS if k not in w]
        missing += ["%s of %s" % (k, w.get("ward_id")) for k in WARD_ADDED_KEYS
                    if k not in (w.get("added_by_the_organisation") or {})]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the summary cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    ids = [w["ward_id"] for w in read["wards"]]
    if len(set(ids)) != len(ids) or not all(ids):
        raise SystemExit("The read of %s does not give each ward once. %s" % (read["id"], NOTHING))
    for w in read["wards"]:
        a = w["added_by_the_organisation"]
        if a["standing"] not in WARD_MARKS or not _plain(a["sentence"]):
            raise SystemExit("The measure of %s on %s has no sentence or a standing outside the list. %s"
                             % (w["ward_id"], read["id"], NOTHING))
        if (a["standing"] == "rules silent") == bool(w["adult_ward"]) or (a["standing"] == "disagree") != bool(a["figures_by_record"]):
            raise SystemExit("The standing of %s on %s does not agree with the ward and its closure records. %s"
                             % (w["ward_id"], read["id"], NOTHING))
        delayed = {p.get("patient_id") for p in a["delayed_patients"]}
        if any(not _plain(p.get("sentence")) for p in a["delayed_patients"] + a["not_counted_as_delayed"]):
            raise SystemExit("A patient of %s on %s has no sentence. %s" % (w["ward_id"], read["id"], NOTHING))
        if any(f.get("patient_id") not in delayed or not _plain(f.get("sentence")) for f in a["flags"]):
            raise SystemExit("A flag on %s in %s is not for a delayed patient of the ward, or has no sentence. %s"
                             % (w["ward_id"], read["id"], NOTHING))
    standings = [w["added_by_the_organisation"]["standing"] for w in read["wards"]]
    if added["standing_by_ward"] != dict(zip(ids, standings)) or added["proposal_the_rules_give"] != proposal_for(standings):
        raise SystemExit("The standings or the proposal in the read of %s do not agree with its wards. %s"
                         % (read["id"], NOTHING))
    return read


def proposal_for(standings):
    """The first proposal of the instructions' list that holds, from the standing of each ward."""
    if "disagree" in standings:
        return SETTLE
    if "level 3" in standings or "level 4" in standings:
        return HIGH
    return NONE_ABOVE


def _count(n, word):
    return "%s %s%s" % (n, word, "" if abs(n) == 1 else "s")


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _occupancy(value):
    return "%.1f%%" % value if value is not None else "no occupancy given"


def beds_cell(w):
    """The beds, the beds closed by the bed board with the reason its record gives, the open and occupied beds and the
    occupancy, as the system gives them, then the system's sentence for the ward, word for word."""
    a, board = w["added_by_the_organisation"], w["beds_closed_by_the_bed_board"]
    if board:
        reasons = sorted({_plain(c.get("reason")) for c in w["closure_records"] if c.get("record") == BED_BOARD
                          and c.get("closed_at_the_snapshot") and set(c.get("bed_ids") or []) & set(board) and c.get("reason")})
        closed = "%s closed by the bed board%s" % (_and(board), " for " + _and(reasons) if reasons else "")
    else:
        closed = "none closed"
    return "%s, %s, %s open, %s occupied, %s; %s" % (_count(w["beds"], "bed"), closed, a["open_beds"], w["occupied"],
                                                    _occupancy(a["occupancy_percent"]), _sentence(a["sentence"]))


def today_cell(w):
    """The expected discharges with any encounter held that is expected to leave, the admissions expected with the
    planned and the emergency figures, and the beds free by evening, as the system gives them."""
    leaving = " (%s)" % ", ".join(w["held_encounters_expected_to_leave"]) if w["held_encounters_expected_to_leave"] else ""
    return "%s expected%s; %s expected (%s planned, %s emergency); %s free by evening" % (
        _count(w["discharges_expected"], "discharge"), leaving, _count(w["admissions_expected"], "admission"),
        w["admissions_planned"], w["admissions_emergency_expected"],
        _count(w["added_by_the_organisation"]["beds_free_by_evening"], "bed"))


def delayed_cell(w):
    """The system's sentence for each delayed patient, then for each encounter not counted as delayed, or "-"."""
    a = w["added_by_the_organisation"]
    said = [_sentence(p["sentence"]) for p in a["delayed_patients"] + a["not_counted_as_delayed"]]
    return " ".join(said) if said else "-"


def rows_of(read):
    """One row for each ward in the system's order, and right after a ward with a flagged delayed patient a row of its
    own for that patient, marked flag on record."""
    rows = []
    for w in read["wards"]:
        a = w["added_by_the_organisation"]
        rows.append({"ward": "%s %s" % (w["ward_id"], _plain(w["ward_name"])), "beds_and_occupancy": beds_cell(w),
                     "today": today_cell(w), "delayed_medically_optimised": delayed_cell(w), "mark": a["standing"]})
        encounter = {p["patient_id"]: p.get("encounter_id") for p in a["delayed_patients"]}
        for f in a["flags"]:
            rows.append({"ward": "%s %s flag (%s, %s)" % (f["patient_id"], _plain(f.get("name")), encounter[f["patient_id"]],
                                                          w["ward_id"]),
                         "beds_and_occupancy": "-", "today": "-", "delayed_medically_optimised": _plain(f["sentence"]),
                         "mark": FLAG})
    return rows


def snapshot_words(read, asked_for=""):
    """The day read: the system's sentence that names the snapshot and the day it read, word for word, whether the
    message named a day or asked for today."""
    return _sentence(read["added_by_the_organisation"]["day_read_sentence"])


def summary_lines(read, asked_for=""):
    """The lines of the summary before the Saved line: the snapshot, what the records show, the flags where there are
    any, and what a person decides. No count of marks."""
    added = read["added_by_the_organisation"]
    lines = ["%s %s" % (snapshot_words(read, asked_for), _sentence(added["site_sentence"]))]
    shown, settle = [], []
    for w in read["wards"]:
        a, name = w["added_by_the_organisation"], "%s %s" % (w["ward_id"], _plain(w["ward_name"]))
        if a["standing"] == "disagree":
            records = _plain(" against ".join(r.get("record") for r in a["figures_by_record"]))
            shown.append("%s: the records of a closure differ, %s." % (name, records))
            settle.append("%s, %s" % (name, records))
        elif a["standing"] in ("level 3", "level 4"):
            shown.append("%s is at %s with %s." % (name, a["standing"], _occupancy(a["occupancy_percent"])))
        elif a["standing"] == "rules silent":
            shown.append("%s is the children's ward, which the levels do not cover." % name)
    standings = [w["added_by_the_organisation"]["standing"] for w in read["wards"]]
    if proposal_for(standings) == NONE_ABOVE:
        shown.insert(0, "No ward is above level 2.")
    lines.append(" ".join(shown))
    flags = ["%s %s, delayed on %s %s, carries the register's %s flag: \"%s\"." % (
        f["patient_id"], _plain(f.get("name")), w["ward_id"], _plain(w["ward_name"]), _plain(f.get("kind")),
        _plain(f.get("reason"))) for w in read["wards"] for f in w["added_by_the_organisation"]["flags"]]
    if flags:
        lines.append(" ".join(flags) + " A flag changes no level and no proposal.")
    decide = "The site manager decides on beds, moves and escalation"
    lines.append(decide + ("; the record to settle first: %s." % "; ".join(settle) if settle else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_capacity_huddle_summary: the day of the snapshot as the system gave it, one row for each
    ward and each flagged delayed patient, the proposal, the summary and the author."""
    read = checked_read(read, asked_for)
    return {"snapshot_date": read["date"], "rows": rows_of(read), "proposal": read["added_by_the_organisation"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, asked_for)), "drafted_by": AUTHOR}


def render_reply(read, saved, asked_for=""):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read and the same day asked for."""
    body = save_body(read, asked_for)
    snapshot = _loaded(read)["id"]
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The inpatient system did not say the huddle summary of %s was applied: %s. Read the huddle "
                         "summaries saved for %s before starting again." % (snapshot, said, _written(body["snapshot_date"])))
    draft = saved.get("draft") or {}
    if saved.get("snapshot_id", snapshot) != snapshot or [draft.get(k) for k in ("rows", "proposal", "summary")] != \
            [body["rows"], body["proposal"], body["summary"]]:
        raise SystemExit("The draft the inpatient system saved is not the huddle summary of %s that was built. Read the "
                         "huddle summaries saved for %s." % (snapshot, _written(body["snapshot_date"])))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the huddle summary is saved as a draft. No bed, patient or level was changed."
                 % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s | %s |" % (n, row["ward"], row["beds_and_occupancy"], row["today"],
                                                         row["delayed_medically_optimised"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
