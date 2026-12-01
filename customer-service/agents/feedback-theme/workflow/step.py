"""Feedback Theme, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The support system's read gives every row of the month's feedback themes: each theme FT-1
to FT-6 with its count, its share of the month's comments in English, its average score and the month before's, then
the comments in no theme, the comments a name, an email address or a phone number was removed from, each comment for the
complaints handler and the comments not in English, each with the rule, the standing in the words of the marks and the
system's sentence; then the proposal its rules give. Every comment is given with every name, email address and phone
number removed. The chat form's instructions tell the model to judge no row again, to give each sentence as the system
gives it and to give the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_month(message)           the one month in the message, or "-" for the words last month (the month just ended)
checked_rows(read, asked_for) holds the system's rows to the themes and to the rules' order, or stops
save_body(read, asked_for)    the body of save_feedback_themes
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_feedback_themes returns and saved what save_feedback_themes returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
MONTH = (r"\b(January|February|March|April|May|June|July|August|September|October|November|December|"
         r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec) (\d{4})\b|\b(\d{4})-(\d{2})\b(?!-)")
LAST_MONTH = r"\blast month\b"
AUTHOR = "Feedback Theme (workflow form)"
NOTHING = "Nothing was grouped or saved."
MARKS = ("reported", "moved", "below the threshold", "listed", "for complaints", "rules silent")
THEMES = ("FT-1", "FT-2", "FT-3", "FT-4", "FT-5", "FT-6")
THEME_MARKS = ("reported", "moved", "below the threshold")
REPORTED = 5   # FB-2: a theme with 5 or more comments in the month (5 included) is reported
AFTER = (("No theme", "listed"), ("Names removed", "listed"), ("For complaints", "for complaints"),
         ("Not in English", "rules silent"))   # FB-9: the rows after the themes, in this order
ORDER = ((("rules silent",), "for the customer service lead, the rules do not cover it"),
         (("for complaints",), "for the customer service lead: a comment for the complaints handler first"))
OTHERWISE = "for the customer service lead: themes ready"
SETTLE = ("rules silent",)   # marks a person settles before deciding
LEFT_IN = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b|\+?\b\d[\d ]{7,}\d\b")   # an email address or a phone number
HEADING = "Draft feedback themes. For the customer service lead. Not shared."
COLUMNS = "| # | Theme | What the records show | Rule | Mark |"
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


def find_month(message):
    """The one month the message names, as 2026-10, or "-" for the words last month, which the system reads as the month
    just ended. None, or two different months, stops the run."""
    found = set()
    for hit in re.finditer(MONTH, message or ""):
        if hit.group(1):
            number = [m[:3] for m in MONTH_NAMES].index(hit.group(1)[:3]) + 1
            found.add("%s-%02d" % (hit.group(2), number))
        else:
            found.add("%s-%s" % (hit.group(3), hit.group(4)))
    if re.search(LAST_MONTH, message or "", re.I):
        found.add("-")
    if len(found) == 1:
        return found.pop()
    raise SystemExit("The message must name one month, for example October 2026, or say last month. It names %s. %s"
                     % (", ".join(sorted(found)) or "none", NOTHING))


def month_label(period):
    """2026-10 written as October 2026, the way the system names a month."""
    year, number = period.split("-")
    return "%s %s" % (MONTH_NAMES[int(number) - 1], year)


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def _kind(row):
    """What a row is: a theme id (FT-1), or the name of a row after the themes (No theme, For complaints, ...)."""
    name = _plain(row.get("item"))
    hit = re.match(r"(FT-\d+)\b", name)
    if hit:
        return hit.group(1)
    return next((n for n, _ in AFTER if name == n or name.startswith(n + ", ")), name)


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the themes and the rules' order. Returns the rows: FT-1 to FT-6, then the rows after
    them in the order of FB-9. A set reply (a month that has not ended) or any fault stops the run before anything is
    saved. No count, share or average is worked out here and no row is judged again: the code only checks that the read
    hangs together and that no email address or phone number is left in it."""
    read = _loaded(read)
    if isinstance(read, dict) and read.get("set_reply"):
        raise SystemExit("%s %s" % (_plain(read.get("sentence")), NOTHING))
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The feedback themes were not read. %s" % NOTHING)
    added = read["added_by_the_company"]
    if asked_for and asked_for != "-" and read.get("read") != month_label(asked_for):
        raise SystemExit("The message asks for the feedback themes of %s and what was read is of %s. %s"
                         % (month_label(asked_for), read.get("read"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for %s. %s" % (read["id"], NOTHING))
    faults = []
    kinds = [_kind(r) for r in rows]
    after = [n for n, _ in AFTER]
    if kinds[:len(THEMES)] != list(THEMES) or [k for k in kinds[len(THEMES):] if k not in after] \
            or kinds[len(THEMES):] != sorted(kinds[len(THEMES):], key=lambda k: after.index(k) if k in after else 9):
        faults.append("the rows are not the themes FT-1 to FT-6 in order, then the other rows in the order of the rules")
    shown = {c.get("id"): c for c in added.get("comments_shown") or [] if isinstance(c, dict)}
    for row, kind in zip(rows, kinds):
        name = _plain(row.get("item")) or "(no name)"
        standing = row.get("standing")
        want = THEME_MARKS if kind in THEMES else tuple(m for n, m in AFTER if n == kind)
        if standing not in MARKS or standing not in want:
            faults.append('the row %s has the standing "%s", which is not a mark for it' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or name.startswith("-"):
            faults.append("the row %s has no sentence, no rule or no name" % name)
        count = (row.get("facts") or {}).get("count")
        if kind in THEMES and isinstance(count, int) and (standing in ("reported", "moved")) != (count >= REPORTED):
            faults.append("the row %s is marked %s with %d comments, against %d" % (name, standing, count, REPORTED))
        if standing == "moved" and "1.00 or more" not in str(row.get("sentence")):
            faults.append("the row %s is marked moved and does not say the average moved by 1.00 or more" % name)
        if kind == "For complaints" and (name.split(", ")[-1] not in shown or "complaints handler" not in str(row.get("sentence"))):
            faults.append("the row %s is not a comment read in the month named for the complaints handler" % name)
        if standing == "rules silent" and "hold nothing" not in str(row.get("sentence")):
            faults.append("the row %s is marked rules silent and does not say that the rules hold nothing on it" % name)
    left = sorted(set(LEFT_IN.findall(" ".join([str(r.get("sentence")) for r in rows] +
                                                [str(c.get("text_without_names")) for c in shown.values()]))))
    if left:
        faults.append("an email address or a phone number is left in the comments (%d found), and every one is removed" % len(left))
    marks = [r.get("standing") for r in rows]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's feedback themes %s do not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the list, the rows by mark, the comments for the complaints handler,
    the names removed, who decides."""
    added = read["added_by_the_company"]
    out = ["Feedback themes %s for %s: %s survey comments, %s of them in English, grouped by the company's themes."
           % (read["id"], _plain(read.get("read")), added.get("comments"), added.get("comments_in_english")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    complaints = [_plain(r["item"]).split(", ")[-1] for r in rows if r["standing"] == "for complaints"]
    if complaints:
        out.append("For the complaints handler: %s. Each still counts in its themes, and no complaint was logged." % "; ".join(complaints))
    out.append("Every name, email address and phone number is removed from the comments.")
    settle = [_plain(r["item"]) for r in rows if r["standing"] in SETTLE]
    out.append("The customer service lead decides what is shared with the team%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_feedback_themes: the month, one row for each row the system gives, with its name, sentence, rule
    and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"month": read["read"],
            "rows": [{"theme": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    lid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the feedback theme lists saved before relying on any of them." % (lid, draft["version"]))
        return "Saved: version %s of the feedback themes %s is saved as a draft. No customer was contacted and no complaint was logged." % (draft["version"], lid)
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The support system did not say that the feedback themes %s were saved. No reply was written." % lid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every count, share, average and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names a month"    prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
