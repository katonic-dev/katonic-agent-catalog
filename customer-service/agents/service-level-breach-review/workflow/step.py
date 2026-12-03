"""Service Level Breach Review, the code steps of the workflow. Plain Python, standard library only.

The company's support system already does the whole of this job but the writing. One read of a day gives the open queue
the ticketing system recorded at the close of that day, and under added_by_the_company a head sentence and one measure for
each ticket: its first response and its resolution against their targets, with its rule, its standing (within, about to
breach, breached, cannot tell) and a sentence that gives the reason, then the proposal the rules give. So code writes
every row of the review and every line of the summary from those fields and sentences, and the workflow has no model
step.

find_day(message)              the one day in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the day asked for and to the parts the review is written from
table_rows(case)               the rows of the table, in the system's order
save_body(case)                the fields of save_service_level_breach_review: day, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_service_level_breach_review returns and saved what save_service_level_breach_review returns. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

AUTHOR = "Service Level Breach Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
ISO_DAY = r"\b(\d{4})-(\d{2})-(\d{2})\b"
LONG_DAY = r"\b(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*,?\s+(\d{4})\b"
MARKS = ("within", "about to breach", "breached", "cannot tell")
PROPOSALS = (("cannot tell", "for the team leader, the tickets with no priority first"),
             ("breached", "for the team leader, the breached tickets first"),
             ("about to breach", "for the team leader, the tickets about to breach first"),
             (None, "for the team leader, every ticket within its targets"))
SHOWN = ("breached", "about to breach", "cannot tell")
ALL_CLEAR = "Every ticket of the queue is within its first response and resolution targets."
ASKED_KEY = "id"
SAVE_KEY = "day"
READ_KEYS = ("id", "read", "added_by_the_company")
WORKED_KEYS = ("head_sentence", "rule_measures", "proposal_the_rules_give")
ROW_KEY = "ticket"
DECIDES = "The team leader decides what to do about each ticket; nothing was assigned or escalated."
HEADING = "Draft service level review. For the team leader. Nothing assigned or escalated."
COLUMNS = "| # | Ticket | What the records show | Rule | Mark |"
SAVED = "Saved: version %s of the service level review is saved as a draft. Nothing was assigned or escalated."


def find_day(message):
    """The one day the message names, as 2026-11-25. The day is taken from anywhere in the message, written as 2026-11-25
    or as 25 Nov 2026 (or 25 November 2026), so the bare day, a sentence that holds it, "day: 25 Nov 2026",
    "day 2026-11-25" and the form as JSON text all give it. No day, or two different days, stops the run."""
    text = str(message or "")
    found = set("%s-%s-%s" % m for m in re.findall(ISO_DAY, text))
    for d, mon, y in re.findall(LONG_DAY, text, flags=re.I):
        found.add("%s-%02d-%02d" % (y, MONTHS.index(mon[:3].lower()) + 1, int(d)))
    if len(found) != 1:
        raise SystemExit("The message must name one day, for example 25 Nov 2026. It names %s. %s"
                         % (", ".join(sorted(found)) if found else "none", NOTHING))
    return found.pop()


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one plain line, "-" where it is empty, and never starting with a dash otherwise."""
    text = _plain(value)
    return text if text and not text.startswith("-") else (text.lstrip("- ") or "-")


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read, held to the one asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get(ASKED_KEY):
        raise SystemExit("The read did not come back as one record. %s %s" % (_plain((case or {}).get("detail", "")) if isinstance(case, dict) else "", NOTHING))
    if asked_for and case.get(ASKED_KEY) != asked_for:
        raise SystemExit("The message names %s and the record that was read is %s. %s" % (asked_for, case.get(ASKED_KEY), NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case[ASKED_KEY], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no row. %s" % (case[ASKED_KEY], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case[ASKED_KEY], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case[ASKED_KEY], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def table_rows(case):
    """One row for each measure, in the system's order: the item, the system's sentence whole, the rule and the standing."""
    return [{ROW_KEY: _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """The head sentence, the rows to look at (or the sentence that there is none) and who decides. The Saved line follows
    once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    shown = [m for m in worked["rule_measures"] if m["standing"] in SHOWN]
    lines = [worked["head_sentence"]]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["item"], m["standing"], m["sentence"]) for m in shown))
    else:
        lines.append(ALL_CLEAR)
    lines.append(DECIDES)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of the save, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {SAVE_KEY: case[ASKED_KEY], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The support system did not say that the review of %s was saved. No reply was written. %s"
                         % (case[ASKED_KEY], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k in ("rows", "proposal", "summary")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was "
                         "written. Read the drafts saved on it before relying on any of them." % (case[ASKED_KEY], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r[ROW_KEY], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names 25 Nov 2026"   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_day(" ".join(sys.argv[1:])))
