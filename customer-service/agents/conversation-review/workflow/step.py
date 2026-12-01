"""Conversation Review, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The support system's read gives every row of the review: for one call or chat, each step
of the quality checklist QR-1 to QR-9 with its rule, its standing in the words of the marks and the system's sentence,
then the proposal its rules give; for a week's sample, the gaps counted by step (QR-1 to QR-7) with their conversations
and topics, a row of its own for each conversation at a control point, with records that disagree or one the rules do
not cover, the gaps by topic, then the proposal. The read gives a conversation without its adviser. The chat form's
instructions tell the model to judge no row again, to give each sentence as the system gives it and to give the system's
proposal. So nothing is left for a model to judge. The code here does the rest:

find_conversation(message)    the one call or chat id in the message (the run for one conversation)
find_week(message)            the one week in the message, or "-" for the week just ended (the run for a week's sample)
checked_rows(read, asked_for) holds the system's rows to the conversation or the sample that was read, or stops
save_body(read, asked_for)    the body of save_conversation_review or of save_review_sample
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_conversation_review or get_review_sample returns and saved what the save returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CONVERSATION_ID = r"\b(?:CHT|CALL)-\d{4}\b"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WEEK_DAY = r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{4})\b|\b(\d{4})-(\d{2})-(\d{2})\b"
LAST_WEEK = r"\blast week\b"
AUTHOR = "Conversation Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("met", "not met", "does not apply", "gaps found", "no gap", "control point", "disagree", "rules silent")
ONE_MARKS = ("met", "not met", "does not apply", "control point", "disagree", "rules silent")
STEP_MARKS = ("gaps found", "no gap")
OWN_ROW_MARKS = ("control point", "disagree", "rules silent")   # a conversation's own row in a week's sample
STEPS = ("QR-1", "QR-2", "QR-3", "QR-4", "QR-5", "QR-6", "QR-7")
ONE_ORDER = ((("rules silent",), "for the quality lead, the rules do not cover it"),
             (("disagree",), "for the quality lead, the records disagree"),
             (("control point",), "for the quality lead, a control point first"),
             (("not met",), "for the quality lead: process gaps to note"))
WEEK_ORDER = ((("control point",), "for the quality lead, a control point first"),
              (("gaps found",), "for the quality lead: process gaps to note"))
OTHERWISE = "for the quality lead: no gap found"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
ADVISER = re.compile(r"\bEMP-\d{4}\b")
HEADING = "Draft conversation review. For the quality and training lead. Not shared."
COLUMNS = "| # | Step | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. On a cluster an MCP tool's output
    comes as {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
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


def _day(iso):
    """A date the system holds as 2026-11-26 or 2026-11-26T14:00, written as 26 Nov 2026."""
    d = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def find_conversation(message):
    """The one call or chat id the message names. None, or two different ids, stops the run."""
    found = sorted(set(re.findall(CONVERSATION_ID, message or "")))
    if len(found) == 1:
        return found[0]
    raise SystemExit("The message must name one call or chat by its id, for example CHT-0000. It names %s. %s"
                     % (", ".join(found) or "none", NOTHING))


def find_week(message):
    """The one week the message names, as the date of its first day (2026-11-23), or "-" for the words last week, which
    the system reads as the week just ended. None, or two different weeks, stops the run."""
    found = set()
    for hit in re.finditer(WEEK_DAY, message or ""):
        if hit.group(1):
            found.add("%s-%02d-%02d" % (hit.group(3), MONTHS.index(hit.group(2)) + 1, int(hit.group(1))))
        else:
            found.add("%s-%s-%s" % (hit.group(4), hit.group(5), hit.group(6)))
    if re.search(LAST_WEEK, message or "", re.I):
        found.add("-")
    if len(found) == 1:
        return found.pop()
    raise SystemExit("The message must name one week by the date of its first day, for example 23 Nov 2026, or say last "
                     "week. It names %s. %s" % (", ".join(sorted(found)) or "none", NOTHING))


def proposal_of(marks, order):
    """The proposal the rules give for these marks: the first group in the order that is among them."""
    for group, proposal in order:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def _is_week(read):
    return str(read.get("id", "")).startswith("SMP-")


def _common_faults(rows, allowed):
    """The faults every row can have: a mark outside the kind's marks, no sentence, no rule or no name, and a control
    point, a disagreement or a silence whose sentence does not say so."""
    faults = []
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        standing = row.get("standing")
        if standing not in allowed:
            faults.append('the row %s has the standing "%s", which is not a mark of this review' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or name.startswith("-"):
            faults.append("the row %s has no sentence, no rule or no name" % name)
        if standing == "control point" and "names the records only" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if standing == "disagree" and "Neither is chosen" not in str(row.get("sentence")):
            faults.append("the row %s is marked disagree and does not say that neither is chosen" % name)
        if standing == "rules silent" and "hold nothing" not in str(row.get("sentence")):
            faults.append("the row %s is marked rules silent and does not say that the rules hold nothing on it" % name)
    return faults


def _one_faults(read, rows):
    """A conversation's rows are the checklist's steps in order: QR-1 to QR-7 each at least once (a commitment row for
    each commitment), then the outcome (QR-8) where a ticket is linked and the request not to keep it (QR-9)."""
    rules = [r.get("rule") for r in rows]
    known = STEPS + ("QR-8", "QR-9")
    faults = []
    if [r for r in rules if r not in known] or rules != sorted(rules, key=lambda r: known.index(r) if r in known else 99) \
            or not set(STEPS) <= set(rules) or any(rules.count(r) > 1 for r in known if r != "QR-4"):
        faults.append("the rows are not the steps of the quality checklist, each once and in order")
    return faults + _common_faults(rows, ONE_MARKS)


def _week_faults(read, rows):
    """A week's rows are QR-1 to QR-7 once each, in order, marked gaps found or no gap, then a row of its own for each
    conversation of the sample at a control point, with records that disagree or one the rules do not cover."""
    added = read["added_by_the_company"]
    sample = added.get("conversations") or []
    faults = []
    steps = [r for r in rows if r.get("rule") in STEPS and r.get("standing") in STEP_MARKS]
    own = rows[len(steps):]
    if [r.get("rule") for r in steps] != list(STEPS) or rows[:len(steps)] != steps:
        faults.append("the rows are not the steps QR-1 to QR-7, each once and in order, before the conversations' own rows")
    for row in steps:
        named = re.findall(CONVERSATION_ID, str(row.get("sentence")))
        if row.get("standing") == "gaps found" and not named:
            faults.append("the row %s is marked gaps found and names no conversation" % _plain(row.get("item")))
        if row.get("standing") == "no gap" and named:
            faults.append("the row %s is marked no gap and names a conversation" % _plain(row.get("item")))
        if [c for c in named if c not in sample]:
            faults.append("the row %s names a conversation that is not in the sample" % _plain(row.get("item")))
    marks = [r.get("standing") for r in own]
    if [m for m in marks if m not in OWN_ROW_MARKS] or marks != sorted(marks, key=lambda m: OWN_ROW_MARKS.index(m) if m in OWN_ROW_MARKS else 9):
        faults.append("a conversation's own row is not a control point, a disagreement or a silence, in that order")
    for row in own:
        if _plain(row.get("item")) not in sample:
            faults.append("the row %s is not a conversation of the sample" % (_plain(row.get("item")) or "(no name)"))
    return faults + _common_faults(rows, MARKS)


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the conversation or the sample that was read. Returns the rows. A set reply (a week that
    has not ended) or any fault stops the run before anything is saved. No date, count or hold is worked out here and no
    row is judged again: the code only checks that the read hangs together and that it names no adviser."""
    read = _loaded(read)
    if isinstance(read, dict) and read.get("set_reply"):
        raise SystemExit("%s %s" % (_plain(read.get("sentence")), NOTHING))
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The conversation review was not read. %s" % NOTHING)
    added = read["added_by_the_company"]
    week = _is_week(read)
    if asked_for and asked_for != "-" and read["id"] != (("SMP-" + asked_for) if week else asked_for):
        raise SystemExit("The message asks for the review of %s and what was read is %s. %s" % (asked_for, read["id"], NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for %s. %s" % (read["id"], NOTHING))
    faults = []
    named = sorted({k for k in list(read) + list(added) if "adviser" in str(k).lower()} |
                   set(ADVISER.findall(json.dumps(read, ensure_ascii=False))))
    if named:
        faults.append("the read names an adviser (%s), and no review names one" % ", ".join(named))
    faults += _week_faults(read, rows) if week else _one_faults(read, rows)
    marks = [r.get("standing") for r in rows]
    proposal = proposal_of(marks, WEEK_ORDER if week else ONE_ORDER)
    if added.get("proposal_the_rules_give") != proposal:
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal))
    if faults:
        raise SystemExit("The system's review of %s does not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: what was reviewed, the gaps by topic for a week, the rows by mark,
    the control points, who decides."""
    added = read["added_by_the_company"]
    if _is_week(read):
        out = ["Review of the sample %s, %s: %s, each step of the quality checklist."
               % (read["id"], _plain(read.get("read")), ", ".join(added.get("conversations") or [])),
               "Gaps by topic: %s." % ("; ".join("%s %s" % (_plain(t), n) for t, n in (added.get("gaps_by_topic") or {}).items()) or "none")]
    else:
        out = ["Conversation review of %s, a %s with %s on %s, on the topic %s: each step of the quality checklist."
               % (read["id"], _plain(read.get("channel")), _plain(read.get("customer_id")), _day(read.get("started_at")),
                  _plain(added.get("topic")))]
    out.append("The rows by mark: %s" % _plain(added.get("standings_sentence")))
    control = [_plain(r["item"]) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [_plain(r["item"]) for r in rows if r["standing"] in SETTLE]
    out.append("No adviser is named and no one is scored. The quality and training lead decides what to teach%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of the save: the conversation (save_conversation_review) or the week (save_review_sample), one row for
    each row the system gives, with its name, sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    body = {"week": read["id"]} if _is_week(read) else {"conversation_id": read["id"]}
    body.update({"rows": [{"step": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                           "mark": r["standing"]} for r in rows],
                 "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
                 "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR})
    return body


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    what = ("the review of the sample %s" if _is_week(read) else "the conversation review of %s") % read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft of %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved before relying on any of them." % (read["id"], draft["version"]))
        return "Saved: version %s of %s is saved as a draft. Nothing was shared and no adviser is named." % (draft["version"], what)
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The support system did not say that %s was saved. No reply was written." % what)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every date, figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                          prints the body of the save
    # python step.py "a message that names CHT-0000"    prints the conversation id (or the week, for a message with a week)
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        text = " ".join(sys.argv[1:])
        print(find_conversation(text) if re.search(CONVERSATION_ID, text) else find_week(text))
