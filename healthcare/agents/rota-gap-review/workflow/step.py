"""Rota Gap Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system already does the whole of this job but the writing. One read of a rota week gives the
week as received (the wards whose rota is published and the shifts not staffed exactly as the establishment asks) and what
the system worked out: a heading sentence, and one row for each ward and grade with a standing (filled, unfilled, cannot
tell), a sentence that gives the establishment and each shift left short, a source and the facts. So code writes every row
of the review and every line of its Summary from those fields and sentences, and the workflow has no model step.

find_week(message)              the first day of the one week the message names, such as 2026-12-14
checked_read(case, asked)       holds the read to the week asked for and to itself, or stops
review_rows(case)               the rows of the table: one for each ward and grade
save_body(case)                 the body of save_rota_gap_review
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_rota_gap_review returns and saved what save_rota_gap_review returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, timedelta

ISO_DAY = r"\b(\d{4})-(\d{2})-(\d{2})\b"
LONG_DAY = r"(?i)\b(\d{1,2}) (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* (\d{4})\b"
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
AUTHOR = "Rota Gap Review (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("filled", "unfilled", "cannot tell")
GRADES = ("registered nurse", "healthcare assistant")
UNFILLED = "for the staffing manager, unfilled shifts to cover"
SETTLE_FIRST = "for the staffing manager, a rota to settle first"
ALL_FILLED = "for the staffing manager, every shift filled"
READ_KEYS = ("id", "week_starts", "week_ends", "published_ward_ids", "shifts_not_as_establishment", "added_by_the_organisation")
WORKED_KEYS = ("heading", "week_written_out", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
ALL_FILLED_LINE = "Every shift of the week is filled at every ward and grade, by the system's measure."
DECIDES = {"unfilled": "The staffing manager decides how each unfilled shift is covered.",
           "cannot tell": "The ward manager publishes the rota before its shifts can be checked."}
DECIDES_NONE = "The staffing manager signs off the rota."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _days(message):
    """Every date the message holds, written 2026-12-14 or 14 Dec 2026, as dates."""
    found = []
    for y, m, d in re.findall(ISO_DAY, message):
        try:
            found.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass
    for d, m, y in re.findall(LONG_DAY, message):
        try:
            found.append(date(int(y), MONTHS.index(m[:3].lower()) + 1, int(d)))
        except ValueError:
            pass
    return found


def find_week(message):
    """The first day of the one week the message names, wherever its day stands: alone (2026-12-14 or 14 Dec 2026), in a
    sentence, after the form's field id (week: 2026-12-14 or week 14 Dec 2026), in the form as JSON ({"week":
    "2026-12-14"}), or with the field again after it. Any day of a week names that week, and two days of one week count
    once. No date, or days of two weeks, stop the run before any read."""
    weeks = []
    for day in _days(str(message or "")):
        first = (day - timedelta(days=day.weekday())).isoformat()
        if first not in weeks:
            weeks.append(first)
    if not weeks:
        raise SystemExit("The message names no week. Give the week by any of its days, for example 14 Dec 2026. %s" % NOTHING)
    if len(weeks) > 1:
        raise SystemExit("The message must name one week, and it names the weeks of %s. %s" % (_and(weeks), NOTHING))
    return weeks[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _rows(case):
    return _worked(case)["rows"]


def _row_faults(case):
    """The rows are each ward at each grade, and each standing is the one its facts give."""
    faults = []
    wards = []
    for r in _rows(case):
        if r["facts"].get("ward_id") not in wards:
            wards.append(r["facts"].get("ward_id"))
    want = [(w, g) for w in wards for g in GRADES]
    if [(r["facts"].get("ward_id"), r["facts"].get("grade")) for r in _rows(case)] != want:
        return ["the rows are not each ward at each grade, registered nurses first"]
    for r in _rows(case):
        f = r["facts"]
        published = f.get("ward_id") in case["published_ward_ids"]
        if bool(f.get("published")) is not published:
            faults.append("%s says published %s and the week says %s" % (r["item"], f.get("published"), published))
            continue
        for gap in f.get("gaps") or []:
            if gap["short"] != gap["required"] - gap["counted"] or gap["short"] <= 0:
                faults.append("%s gives %s short on the %s of %s" % (r["item"], gap["short"], gap["shift"], gap["date"]))
        wanted = "cannot tell" if not published else "unfilled" if f.get("gaps") else "filled"
        if r["standing"] != wanted:
            faults.append("%s is %s and its facts give %s" % (r["item"], r["standing"], wanted))
    return faults


def checked_read(case, asked=""):
    """The read of the rota week, held to the week asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the rota week did not come back as one review read. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names the week of %s and the week that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["rows"]:
        raise SystemExit("The inpatient system gives no ward for the week of %s, so there is nothing to review. %s"
                         % (worked["week_written_out"], NOTHING))
    faults = []
    for row in worked["rows"]:
        lacks = [k for k in ROW_KEYS if k not in row] if isinstance(row, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("a row lacks %s" % ", ".join(lacks))
        elif row["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (row["item"], row["standing"], ", ".join(MARKS)))
        elif not _plain(row["item"]) or not _plain(row["sentence"]) or not _plain(row["source"]):
            faults.append("a row has no item, sentence or source")
    if not faults and worked["standing_by_item"] != {r["item"]: r["standing"] for r in worked["rows"]}:
        faults.append("the standing of each ward and grade is not the standing of its row")
    if not faults:
        faults += _row_faults(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """The proposal of the instructions: the first of the three that holds."""
    marks = [r["standing"] for r in _rows(case)]
    if "unfilled" in marks:
        return UNFILLED
    if "cannot tell" in marks:
        return SETTLE_FIRST
    return ALL_FILLED


def review_rows(case):
    """One row for each ward and grade: the ward and grade, the system's sentence whole, its source and its standing."""
    return [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "source": _plain(r["source"]) or "-",
             "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """At most three lines; the Saved line follows once the system has said the draft was saved."""
    points = ["%s, %s: %s" % (r["item"], r["standing"], r["sentence"]) for r in _rows(case) if r["standing"] != "filled"]
    marks = [r["standing"] for r in _rows(case)]
    decides = " ".join(DECIDES[m] for m in ("unfilled", "cannot tell") if m in marks) or DECIDES_NONE
    lines = [_worked(case)["heading"], " ".join(points) if points else ALL_FILLED_LINE, decides]
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_rota_gap_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"week": case["id"], "rows": review_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The inpatient system did not say that the rota gap review of the week of %s was saved. No reply was "
                         "written. %s" % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "week")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("week", case["id"]) != case["id"]:
        raise SystemExit("The saved rota gap review of the week of %s, version %s, does not hold the review that was built. No "
                         "reply was written. Read the reviews saved on the week before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the rota gap review is saved as a draft. The rota is unchanged." % draft["version"],
        "", "Draft rota gap review. For the staffing manager. Not issued.", "",
        "| # | Ward and grade | What the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py review.json                                         prints the body of the save
    # python step.py "Review the rota for the week of 14 Dec 2026."   prints the week's first day
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_week(" ".join(sys.argv[1:])))
