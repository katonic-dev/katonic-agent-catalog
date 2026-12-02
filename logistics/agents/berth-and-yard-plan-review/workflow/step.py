"""Berth and Yard Plan Review, the code steps of the workflow. Plain Python, standard library only.

The operator's terminal system already does the whole of this job but the writing. One read of a day's berth and yard
plan gives the plan as built (its calls with their berths, windows and cranes, the TEU in each yard block, the reefers,
the dangerous goods in the yard) and what the system worked out: each berth with any overlap, the crane periods and the
peak, each block's occupancy, the reefer plugs needed and in service by each record, every dangerous goods pair with
its distance against the table's, and one measure for each row of the review, each with a rule, a standing in the
words of the marks and a sentence. So code writes every row of the review and every line of the summary from those
fields and sentences, and the workflow has no model step.

find_plan_date(message)         the one plan date in the message, in any shape the platform sends it, or today
checked_read(plan, asked_for)   holds the read to the date asked for and to the parts the review is written from
review_rows(plan)               the rows of the table, one for each measure, in the system's order
save_body(plan)                 the fields of save_berth_and_yard_plan_review: rows, proposal, summary, author
render_reply(plan, saved)       the reply, in the shape the agent's instructions set

plan is what get_berth_and_yard_plan returns and saved what save_berth_and_yard_plan_review returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

AUTHOR = "Berth and Yard Plan Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
TODAY = "today"
HEADING = "Draft berth and yard plan review. For the terminal planning manager. Not issued."
MARKS = ("clear", "conflict", "at or above threshold", "short", "safety point", "disagree", "rules silent")
NOTHING_TO_ACT = "for the terminal planning manager, nothing to act on"
YARD = "for the terminal planning manager, yard findings to act on"
CONFLICT = "for the terminal planning manager, a berth or crane conflict"
DG_FIRST = "for the terminal planning manager, a dangerous goods point first"
SETTLE = "for the terminal planning manager, a record to settle first"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ISO_DATE = r"\b(\d{4})-(\d{2})-(\d{2})\b"
WORDS_DATE = r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
NOT_A_DATE = r"\b(?:tomorrow|yesterday|next|last|week|month)\b"
READ_KEYS = ("id", "plan_date", "added_by_the_operator")
WORKED_KEYS = ("plan_read_sentence", "built_at_written_out", "covers_written_out", "blocks_sentence",
               "dangerous_goods_pairs_sentence", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TOLD = ("conflict", "short", "disagree", "rules silent")
TO_SETTLE = ("disagree", "rules silent")
ALL_CLEAR = "Every berth and the crane split are clear."
DECIDES = "The terminal planning manager changes the berth plan, the crane split and the yard."
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value, key):
    """A step's output as a Python value. Some steps hand it on as JSON text, and some wrap it in an envelope whose text
    holds the JSON: that is unwrapped until a dict that has key is found."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    if isinstance(value, dict) and key not in value:
        for name in TEXT_KEYS:
            if isinstance(value.get(name), str):
                inner = _loaded(value[name], key)
                if isinstance(inner, dict) and key in inner:
                    return inner
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one line, never empty and never starting with a dash unless it is the dash of an empty cell."""
    text = _plain(value).lstrip("-").strip()
    return text or "-"


def _a_day(year, month, day):
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def find_plan_date(message):
    """The one plan date the message names, as 2026-11-30, or today where it names none. A date is read from anywhere in
    the message, written as 30 Nov 2026, 30 November 2026, 2026-11-30 or PLAN-2026-11-30, so a bare date, a sentence,
    "plan_date: 30 Nov 2026", "plan_date 30 Nov 2026" and the form as JSON all give it, and the same date given twice
    is one date. A message with no date, an empty field, "plan for ." or the word today asks for the plan of the
    operator's day. Two different dates, a date that is no day of the calendar, or words such as tomorrow stop the
    run."""
    text = " ".join(str(message or "").replace('\\"', '"').split())
    found, rest = [], text
    for match in re.finditer(ISO_DATE, text):
        found.append(_a_day(*match.groups()))
        rest = rest.replace(match.group(0), " ")
    for match in re.finditer(WORDS_DATE, rest):
        name = match.group(2)[:3].title()
        if name in MONTHS:
            found.append(_a_day(match.group(3), MONTHS.index(name) + 1, match.group(1)))
            rest = rest.replace(match.group(0), " ")
    days = []
    for day in found:
        if day not in days:
            days.append(day)
    if None in days:
        raise SystemExit("The message names a date that is no day of the calendar. Name the plan's date as day, short month "
                         "and year, for example 30 Nov 2026, or leave it empty for today's plan. %s" % NOTHING)
    if len(days) > 1:
        raise SystemExit("The message must name one plan date, and it names %s. %s" % (" and ".join(days), NOTHING))
    if days:
        return days[0]
    if re.search(r"\d", re.sub(r"\bPLAN-\b", " ", rest, flags=re.I)) or re.search(NOT_A_DATE, rest, re.I):
        raise SystemExit("The date in the message cannot be read. Name the plan's date as day, short month and year, for "
                         "example 30 Nov 2026, or leave it empty for today's plan. %s" % NOTHING)
    return TODAY


def _measures(plan):
    return plan["added_by_the_operator"]["rule_measures"]


def proposal_of(plan):
    """The first that holds: disagree or rules silent; a dangerous goods pair marked safety point; a berth or the crane
    split marked conflict; a block at or above the threshold or the reefer plugs short; otherwise nothing to act on."""
    marks = [m["standing"] for m in _measures(plan)]
    if "disagree" in marks or "rules silent" in marks:
        return SETTLE
    if "safety point" in marks:
        return DG_FIRST
    if "conflict" in marks:
        return CONFLICT
    if "at or above threshold" in marks or "short" in marks:
        return YARD
    return NOTHING_TO_ACT


def checked_read(plan, asked_for=""):
    """The read of the plan, held to the date asked for (any date, for today) and to the parts the review is written from."""
    plan = _loaded(plan, "id")
    if isinstance(plan, dict) and not plan.get("id") and plan.get("detail"):
        raise SystemExit(_plain(plan["detail"]))
    if not isinstance(plan, dict) or not plan.get("id"):
        raise SystemExit("The read of the plan did not come back as one plan. %s" % NOTHING)
    if asked_for and asked_for != TODAY and plan.get("plan_date") != asked_for:
        raise SystemExit("The message names the plan of %s and the plan that was read is %s. %s" % (asked_for, plan["id"], NOTHING))
    worked = plan.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in plan] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (plan["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no row measured. %s" % (plan["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the review cannot be written from: %s. %s"
                             % (plan["id"], _plain(json.dumps(m)), NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(plan) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (plan["id"], given, proposal_of(plan), NOTHING))
    return plan


def review_rows(plan):
    """One row for each measure the system gives, in its order: the item, the system's sentence, the rule, the mark."""
    return [{"item": _cell(m["item"]), "what_the_plan_shows": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(plan)]


def summary_lines(plan):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = plan["added_by_the_operator"]
    lines = ["%s Built %s, covering %s." % (worked["plan_read_sentence"], worked["built_at_written_out"], worked["covers_written_out"]),
             worked["blocks_sentence"]]
    shown = [m for m in _measures(plan) if m["standing"] in TOLD and m["rule"] != "PL-5"]
    lines.append(" ".join("%s, %s (%s): %s" % (m["item"][:1].upper() + m["item"][1:], m["standing"], m["rule"], m["sentence"])
                          for m in shown)
                 if shown else ALL_CLEAR)
    pairs = [m for m in _measures(plan) if m["rule"] == "PL-5"]
    lines.append("Dangerous goods: %s" % " ".join(["%s, %s: %s" % (m["item"], m["standing"], m["sentence"]) for m in pairs]
                                                  + [worked["dangerous_goods_pairs_sentence"]]))
    settle = [m for m in _measures(plan) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(plan):
    """The fields of save_berth_and_yard_plan_review, each given to the Tool step as its own argument. The plan's date is
    the date of the plan that was read, so a run for today saves on the plan it read."""
    plan = _loaded(plan, "id")
    return {"plan_date": plan["plan_date"], "rows": review_rows(plan), "proposal": proposal_of(plan),
            "summary": "\n".join(summary_lines(plan)), "drafted_by": AUTHOR}


def render_reply(plan, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    plan, saved = _loaded(plan, "id"), _loaded(saved, "applied")
    body = save_body(plan)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The terminal system did not say that the review of %s was saved: %s. No reply was written."
                         % (plan["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("plan_date", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("plan_id") != plan["id"]:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the plan before relying on any of them." % (plan["id"], draft["version"]))
    out = ["Summary"] + summary_lines(plan) + [
        "Saved: version %s of the plan review is saved as a draft. The plan is unchanged." % draft["version"],
        "", HEADING, "", "| # | Item | What the plan shows | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_plan_shows"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py plan.json                                  prints the body of the save
    # python step.py "Review the berth and yard plan for 30 Nov 2026."   prints the plan date
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_plan_date(" ".join(sys.argv[1:])))
