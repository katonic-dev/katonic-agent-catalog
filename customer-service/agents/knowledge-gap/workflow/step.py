"""Knowledge Gap, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The support system's read gives every row of the month's knowledge gaps: first the topics
answered by a current article, then each topic coded on the month's contacts that is not, by its number, with the rule,
the standing in the words of the marks and the system's sentence (the count, the covering articles with their review
dates and published state, the figures two articles state differently, up to three example contacts); then the
proposal its rules give. The chat form's instructions tell the model to judge no row again, to give each sentence as the
system gives it and to give the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_month(message)           the one month in the message, or "-" for the words last month (the month just ended)
checked_rows(read, asked_for) holds the system's rows to the topics that were counted and to the rules' order, or stops
save_body(read, asked_for)    the body of save_knowledge_gaps
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_knowledge_gaps returns and saved what save_knowledge_gaps returns. A function that cannot go on stops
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
AUTHOR = "Knowledge Gap (workflow form)"
NOTHING = "Nothing was listed or saved."
MARKS = ("listed", "gap", "below the threshold", "review due", "draft held", "disagree", "rules silent")
ANSWERED = "Topics answered"   # the first row: the topics answered by a current article, in one row (KG-7)
THRESHOLD = 3                  # KG-1: a topic asked 3 or more times (3 included) with no published article is a gap
ORDER = ((("rules silent",), "for the knowledge base owner, the rules do not cover it"),
         (("disagree",), "for the knowledge base owner, the records disagree"),
         (("gap",), "for the knowledge base owner: gaps to write"),
         (("review due", "draft held"), "for the knowledge base owner: articles to review"))
OTHERWISE = "no gap found"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft knowledge gaps. For the knowledge base owner. Not published."
COLUMNS = "| # | Topic | What the records show | Rule | Mark |"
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


def _topic(row):
    hit = re.match(r"TP-(\d+)\b", _plain(row.get("item")))
    return int(hit.group(1)) if hit else None


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the topics that were counted. Returns the rows: the topics answered, then one row for
    each other topic counted, by its number. A set reply (a month that has not ended) or any fault stops the run before
    anything is saved. No count, date or figure is worked out here and no row is judged again: the code only checks that
    the read hangs together."""
    read = _loaded(read)
    if isinstance(read, dict) and read.get("set_reply"):
        raise SystemExit("%s %s" % (_plain(read.get("sentence")), NOTHING))
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The knowledge gaps were not read. %s" % NOTHING)
    added = read["added_by_the_company"]
    if asked_for and asked_for != "-" and read.get("read") != month_label(asked_for):
        raise SystemExit("The message asks for the knowledge gaps of %s and what was read is of %s. %s"
                         % (month_label(asked_for), read.get("read"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for %s. %s" % (read["id"], NOTHING))
    faults = []
    counted = {int(t.split("-")[1]): n for t, n in (added.get("by_topic") or {}).items()}
    if _plain(rows[0].get("item")) != ANSWERED or rows[0].get("standing") != "listed":
        faults.append('the first row is not "%s", listed' % ANSWERED)
    numbers = [_topic(r) for r in rows[1:]]
    answered = [int(t) for t in re.findall(r"\bTP-(\d+)\b", str(rows[0].get("sentence")))]
    if None in numbers or numbers != sorted(set(numbers)) or sorted(numbers + answered) != sorted(counted):
        faults.append("the rows are not one for each topic counted in the month, by its number, after the topics answered")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        standing = row.get("standing")
        number = _topic(row)
        if standing not in MARKS or (standing == "listed") != (row is rows[0]):
            faults.append('the row %s has the standing "%s", which is not a mark for it' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or name.startswith("-"):
            faults.append("the row %s has no sentence, no rule or no name" % name)
        if standing == "gap" and counted.get(number, 0) < THRESHOLD:
            faults.append("the row %s is marked gap with %s contacts, below %d" % (name, counted.get(number, 0), THRESHOLD))
        if standing == "below the threshold" and counted.get(number, 0) >= THRESHOLD:
            faults.append("the row %s is marked below the threshold with %s contacts" % (name, counted.get(number, 0)))
        if standing == "gap" and "Examples:" not in str(row.get("sentence")):
            faults.append("the gap row %s names no example contact" % name)
        if standing == "disagree" and "Neither is chosen" not in str(row.get("sentence")):
            faults.append("the row %s is marked disagree and does not say that neither is chosen" % name)
        if standing == "rules silent" and "hold nothing" not in str(row.get("sentence")):
            faults.append("the row %s is marked rules silent and does not say that the rules hold nothing on it" % name)
    marks = [r.get("standing") for r in rows]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's knowledge gaps %s do not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the list, the contacts coded, the rows by mark, who decides."""
    added = read["added_by_the_company"]
    out = ["Knowledge gaps %s for %s: each topic coded on the month's emails, chats, calls and tickets."
           % (read["id"], _plain(read.get("read"))),
           "Contacts coded in the month: %s, by topic: %s." % (added.get("contacts_coded"), "; ".join(
               "%s %s" % (t, n) for t, n in sorted((added.get("by_topic") or {}).items(), key=lambda x: int(x[0].split("-")[1])))),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    settle = [_plain(r["item"]) for r in rows if r["standing"] in SETTLE]
    out.append("The knowledge base owner decides which articles to write or review%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_knowledge_gaps: the month, one row for each row the system gives, with its name, sentence, rule
    and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"month": read["read"],
            "rows": [{"topic": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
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
                             "No reply was written. Read the knowledge gap lists saved before relying on any of them." % (lid, draft["version"]))
        return "Saved: version %s of the knowledge gap list %s is saved as a draft. No article was written or published." % (draft["version"], lid)
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The support system did not say that the knowledge gap list %s was saved. No reply was written." % lid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every count, date and sentence is the system's, from the read."""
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
