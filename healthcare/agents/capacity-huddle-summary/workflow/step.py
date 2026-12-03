"""Capacity Huddle Summary, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system already does the whole of this job but the writing. One read of the day's capacity
snapshot gives each ward with its beds, the beds closed by the bed board, the occupied beds, the expected discharges and
admissions and every closure record, and what the system worked out: the open beds, the occupancy, the beds free by
evening, the standing in the words of the marks with its sentence, the delayed patients and the encounters not counted
as delayed, each with a sentence, the register's flags, the site totals and the proposal the rules give. So code writes
every row of the summary and every line of it from those fields and sentences, and the workflow has no model step.

find_day(message)              the day the message names, as 2026-11-29, or today where it names none
checked_read(snapshot, asked)  holds the read to the day asked for and to the parts the summary is written from, or stops
summary_rows(snapshot)         the rows of the table: one for each ward, and one of its own for each flagged delayed patient
save_body(snapshot)            the body of save_capacity_huddle_summary: the day, rows, proposal, summary, author
render_reply(snapshot, saved)  the reply, in the shape the agent's instructions set

snapshot is what get_capacity_snapshot returns and saved what save_capacity_huddle_summary returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

DAY = r"\b(?:CAP-)?(\d{4})-(\d{2})-(\d{2})\b|\b(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
ASKED = r"(?i)^\s*(?:please\s+)?prepare\s+the\s+capacity\s+huddle\s+summary(?:\s+for)?"
TODAY = "today"
AUTHOR = "Capacity Huddle Summary (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MARKS = ("level 1", "level 2", "level 3", "level 4", "rules silent", "disagree")
FLAG = "flag on record"
SETTLE = "for the site manager, a record to settle first"
HIGH = "for the site manager, a ward at level 3 or 4"
CALM = "for the site manager, no ward above level 2"
READ_KEYS = ("id", "date", "taken_at", "wards", "added_by_the_organisation")
SITE_KEYS = ("day_read_sentence", "site_sentence", "proposal_the_rules_give")
WARD_KEYS = ("ward_id", "ward_name", "beds", "beds_closed_by_the_bed_board", "occupied", "discharges_expected",
             "held_encounters_expected_to_leave", "admissions_planned", "admissions_emergency_expected", "admissions_expected",
             "closure_records", "added_by_the_organisation")
WORKED_KEYS = ("open_beds", "occupancy_percent", "beds_free_by_evening", "standing", "sentence", "delayed_patients",
               "not_counted_as_delayed", "flags")
BED_BOARD = "the bed board"
DECIDES = "The site manager decides on beds, moves and escalation."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _count(n, word, many=None):
    return "%s %s" % (n, word if n == 1 else (many or word + "s"))


def _iso(found):
    """One match of DAY as 2026-11-29, or None where the month is not a month."""
    if found.group(1):
        return "%s-%s-%s" % (found.group(1), found.group(2), found.group(3))
    month = [i + 1 for i, m in enumerate(MONTHS) if found.group(5)[:3].lower() == m.lower()]
    if not month:
        return None
    return "%s-%02d-%02d" % (found.group(6), month[0], int(found.group(4)))


def form_words(message):
    """The words of the form's field where the run was started from the form and not from a typed message. The step is
    given the message with the form's field after it. The published form gives its fields as JSON text, such as
    {"day": "29 Nov 2026"} 29 Nov 2026; the builder's test gives one line a field, such as day: 29 Nov 2026 29 Nov 2026.
    Words given twice count once. None for a typed message."""
    text = " ".join(str(message or "").split())
    values = None
    if text.startswith("{"):
        try:
            form, end = json.JSONDecoder().raw_decode(text)
        except ValueError:
            form = None
        if isinstance(form, dict):
            values = list(form.values()) + [text[end:]]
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


def find_day(message):
    """The day the message names, as 2026-11-29: in a sentence, alone, after the form's field id, or in the form as JSON.
    A message that names no day, or names it as today, asks for the organisation's day, and the step gives the word
    today, which the inpatient system reads as that day. Two different days, or words in the place of the day that are
    not a day, stop the run before any read."""
    words = form_words(message)
    text = " ".join(str(words if words is not None else message or "").split())
    days = []
    for found in re.finditer(DAY, text):
        day = _iso(found)
        if day is None:
            raise SystemExit("The inpatient system reads a day written as day, short month and year, for example 3 Feb 2027, "
                             "and the message gives %s. %s" % (_plain(found.group(0)), NOTHING))
        if day not in days:
            days.append(day)
    if len(days) > 1:
        raise SystemExit("The message must name one day, and it names %s. %s" % (_and(days), NOTHING))
    if days:
        return days[0]
    rest = re.sub(ASKED, "", text)
    rest = re.sub(r"(?i)^\s*day\b:?", "", rest).strip(" .?!")
    if rest.lower() in ("", TODAY, "for today"):
        return TODAY
    raise SystemExit("The inpatient system reads a day written as day, short month and year, for example 3 Feb 2027, "
                     "and the message gives %s. %s" % (_plain(rest), NOTHING))


def checked_read(snapshot, asked=""):
    """The read of the day's snapshot, held to the day asked for and to the parts the summary is written from."""
    snapshot = _loaded(snapshot)
    if not isinstance(snapshot, dict) or not snapshot.get("id") or not isinstance(snapshot.get("wards"), list):
        raise SystemExit("The read of the capacity snapshot did not come back as one snapshot. %s" % NOTHING)
    if asked and asked != TODAY and snapshot.get("date") != asked:
        raise SystemExit("The message names %s and the snapshot that was read is %s. %s" % (asked, snapshot["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in snapshot]
    missing += [k for k in SITE_KEYS if k not in (snapshot.get("added_by_the_organisation") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the summary is written from. %s" % (snapshot["id"], ", ".join(missing), NOTHING))
    if not snapshot["wards"]:
        raise SystemExit("The read of %s holds no ward. %s" % (snapshot["id"], NOTHING))
    faults, seen = [], []
    for ward in snapshot["wards"]:
        lacks = [k for k in WARD_KEYS if k not in ward] if isinstance(ward, dict) else list(WARD_KEYS)
        lacks += [k for k in WORKED_KEYS if k not in ((ward.get("added_by_the_organisation") or {}) if isinstance(ward, dict) else {})]
        name = ward.get("ward_id", "a ward") if isinstance(ward, dict) else "a ward"
        if lacks:
            faults.append("%s lacks %s" % (name, ", ".join(lacks)))
            continue
        if name in seen:
            faults.append("%s is given twice" % name)
        seen.append(name)
        worked = ward["added_by_the_organisation"]
        if worked["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (name, worked["standing"], ", ".join(MARKS)))
        delayed = [p.get("patient_id") for p in worked["delayed_patients"]]
        for flag in worked["flags"]:
            if flag.get("patient_id") not in delayed or not flag.get("sentence") or not flag.get("name"):
                faults.append("a flag on %s is not of a delayed patient of the ward, or lacks its name or sentence" % name)
    if not faults and _proposal(snapshot) != snapshot["added_by_the_organisation"]["proposal_the_rules_give"]:
        faults.append("the standings of the wards give the proposal %s and the read gives %s"
                      % (_proposal(snapshot), snapshot["added_by_the_organisation"]["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (snapshot["id"], "; ".join(faults), NOTHING))
    return snapshot


def _proposal(snapshot):
    """Rule 7 of the instructions: the first of the three that holds."""
    standings = [w["added_by_the_organisation"]["standing"] for w in snapshot["wards"]]
    if "disagree" in standings:
        return SETTLE
    if "level 3" in standings or "level 4" in standings:
        return HIGH
    return CALM


def _beds(ward):
    """The Beds and occupancy cell: the beds, the beds closed by the bed board with the reason its record gives, the
    open beds, the occupied beds and the occupancy, then the system's sentence for the ward, whole."""
    worked = ward["added_by_the_organisation"]
    closed = ward["beds_closed_by_the_bed_board"]
    if closed:
        reasons = []
        for record in ward["closure_records"]:
            if record.get("record") == BED_BOARD and record.get("closed_at_the_snapshot") and record.get("reason") not in reasons:
                reasons.append(record.get("reason"))
        shut = "%s closed by the bed board" % _and(closed) + (" for %s" % _and(reasons) if reasons else "")
    else:
        shut = "none closed"
    occupancy = worked["occupancy_percent"]
    figures = "%s, %s, %s open, %s occupied, %s" % (_count(ward["beds"], "bed"), shut, worked["open_beds"], ward["occupied"],
                                                   "%.1f%%" % occupancy if occupancy is not None else "no occupancy")
    return figures + "; " + worked["sentence"]


def _today(ward):
    """The Today cell: the expected discharges with any held encounter expected to leave, the admissions expected with
    the planned and the emergency figures, and the beds free by evening, as the system gives them."""
    held = ward["held_encounters_expected_to_leave"]
    leaving = _count(ward["discharges_expected"], "discharge") + " expected" + (" (%s)" % ", ".join(held) if held else "")
    coming = "%s expected (%s planned, %s emergency)" % (_count(ward["admissions_expected"], "admission"),
                                                         ward["admissions_planned"], ward["admissions_emergency_expected"])
    free = ward["added_by_the_organisation"]["beds_free_by_evening"]
    return "%s; %s; %s free by evening" % (leaving, coming, _count(free, "bed"))


def _delayed(ward):
    worked = ward["added_by_the_organisation"]
    said = [p["sentence"] for p in worked["delayed_patients"]] + [e["sentence"] for e in worked["not_counted_as_delayed"]]
    return " ".join(_plain(s) for s in said) or "-"


def _row(ward, beds, today, delayed, mark):
    return {"ward": _plain(ward), "beds_and_occupancy": _plain(beds) or "-", "today": _plain(today) or "-",
            "delayed_medically_optimised": _plain(delayed) or "-", "mark": mark}


def summary_rows(snapshot):
    """One row for each ward in the system's order, and right after a ward with a flagged delayed patient, a row of its
    own for that patient, from the system's fields and sentences."""
    rows = []
    for ward in snapshot["wards"]:
        worked = ward["added_by_the_organisation"]
        rows.append(_row("%s %s" % (ward["ward_id"], ward["ward_name"]), _beds(ward), _today(ward), _delayed(ward), worked["standing"]))
        for flag in worked["flags"]:
            encounter = [p["encounter_id"] for p in worked["delayed_patients"] if p.get("patient_id") == flag["patient_id"]][0]
            rows.append(_row("%s %s flag (%s, %s)" % (flag["patient_id"], flag["name"], encounter, ward["ward_id"]), "-", "-",
                             flag["sentence"], FLAG))
    return rows


def summary_lines(snapshot):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    site = snapshot["added_by_the_organisation"]
    lines = [site["day_read_sentence"], site["site_sentence"]]
    wards = snapshot["wards"]
    shown = []
    for ward in wards:
        worked = ward["added_by_the_organisation"]
        name = "%s %s" % (ward["ward_id"], ward["ward_name"])
        if worked["standing"] == "disagree":
            records = [r["record"] for r in worked.get("figures_by_record") or []]
            shown.append("%s is marked disagree: %s differ" % (name, _and(records) if records else "two records of a closure"))
        elif worked["standing"] in ("level 3", "level 4"):
            shown.append("%s is at %s with %.1f%%" % (name, worked["standing"], worked["occupancy_percent"]))
    said = ("; ".join(shown) + ".") if shown else "No ward is above level 2."
    silent = ["%s %s" % (w["ward_id"], w["ward_name"]) for w in wards if w["added_by_the_organisation"]["standing"] == "rules silent"]
    if silent:
        said += " %s, the children's ward, follows its own plan, which the levels do not cover." % _and(silent)
    lines.append(said[0].upper() + said[1:])
    flags = [f for w in wards for f in w["added_by_the_organisation"]["flags"]]
    if flags:
        lines.append("Flagged delayed patient%s: %s." % ("" if len(flags) == 1 else "s", "; ".join(
            "%s %s, %s: %s" % (f["patient_id"], f["name"], f.get("kind") or "flag", _plain(f.get("reason"))) for f in flags)))
    settle = ["%s %s, %s" % (w["ward_id"], w["ward_name"], " against ".join(r["record"] for r in w["added_by_the_organisation"].get("figures_by_record") or []))
              for w in wards if w["added_by_the_organisation"]["standing"] == "disagree"]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(snapshot):
    """The fields of save_capacity_huddle_summary, each given to the Tool step as its own argument."""
    snapshot = _loaded(snapshot)
    return {"snapshot_date": snapshot["date"], "rows": summary_rows(snapshot), "proposal": _proposal(snapshot),
            "summary": "\n".join(summary_lines(snapshot)), "drafted_by": AUTHOR}


def render_reply(snapshot, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    snapshot, saved = _loaded(snapshot), _loaded(saved)
    body = save_body(snapshot)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The inpatient system did not say that the huddle summary of %s was saved. No reply was written. %s"
                         % (snapshot["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "snapshot_date")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("snapshot_id") != snapshot["id"]:
        raise SystemExit("The saved huddle summary of %s, version %s, does not hold the summary that was built. No reply was "
                         "written. Read the huddle summaries saved for the day before relying on any of them."
                         % (snapshot["id"], draft["version"]))
    out = ["Summary"] + summary_lines(snapshot) + [
        "Saved: version %s of the huddle summary is saved as a draft. No bed, patient or level was changed." % draft["version"],
        "", "Draft capacity huddle summary. For the site manager. Not issued.", "",
        "| # | Ward | Beds and occupancy | Today | Delayed, medically optimised | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["ward"], r["beds_and_occupancy"], r["today"], r["delayed_medically_optimised"],
                                                r["mark"]) for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py snapshot.json                       prints the body of the save
    # python step.py "Prepare the capacity huddle summary for 29 Nov 2026."   prints the day
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_day(" ".join(sys.argv[1:])))
