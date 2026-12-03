"""Vulnerable Customer Flag Review, the code steps of the workflow. Plain Python, standard library only.

This workflow has one model step. The support system's read gives the conversation whole, line by line with who spoke
each line, and the two rows the records settle: whether the conversation was recorded whole, and any flag already on
file for the customer; with the indicators VI-1 to VI-6, what each means and the handling step of each. What the read
does not give is which indicator a line holds: that is a reading of free text, so a model reads the lines and answers
with each indicator, the line that holds it and the words of that line it rests on. Code then holds that answer to the
lines and writes everything else from the system's texts:

find_conversation(message)      the one conversation id in the message
checked_read(read, asked_for)   holds the read to the conversation asked for and to the parts the review is written from
question(read, asked_for)       the conversation as the model reads it: the lines, the indicators, any part not recorded
checked_answer(read, answer)    holds the model's answer to the lines (VF-1), or stops
save_body(read, answer, asked)  the fields of save_vulnerable_customer_flag_review: rows, proposal, summary, author
render_reply(read, answer, saved)  the reply, in the shape the agent's instructions set

What code checks in the model's answer: each indicator is one of VI-1 to VI-6; each line is a line of the conversation;
the line is the customer's or a third party's and never the adviser's; the quoted words stand in that line; no indicator
is given twice for one line. What code writes, never the model: the whole line each indicator rests on, the handling step
of each indicator word for word, the flag proposed, the mark, the rule and the proposal. What code cannot check: whether
a line the model passed over holds an indicator, or whether a well-formed answer names the right indicator. The customer
service lead decides whether a flag is set, and reads each line in full.

read is what get_vulnerable_customer_flag_review returns, answer what the model step returns and saved what
save_vulnerable_customer_flag_review returns. A function that cannot go on stops with one plain sentence (SystemExit),
and the step after it does not run.
"""
import json
import re
import sys

CONVERSATION_ID = r"\bCNV-\d{4}\b"
AUTHOR = "Vulnerable Customer Flag Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
READ_ITEMS = ("Conversation", "Flag on file")
READ_MARKS = ("clear", "cannot tell", "flag on file")
INDICATOR_IDS = ("VI-1", "VI-2", "VI-3", "VI-4", "VI-5", "VI-6")
URGENT = "VI-6"
SPEAKERS = ("customer", "third party")
MOST = 12              # indicators in one answer
PROPOSALS = (("urgent", "for the customer service lead today, a risk of harm"),
             ("cannot tell", "for the customer service lead, the part not recorded first"),
             ("flag on file", "for the customer service lead, against the flag on file"),
             ("indicator", "for the customer service lead, a flag to decide"),
             (None, "for the customer service lead, no flag proposed"))
DECIDES = "The customer service lead decides whether a flag is set; no flag was set and the customer was told nothing."
NONE_FOUND = "No line of the customer or a person speaking for them was read as an indicator of vulnerability."
HEADING = "Draft vulnerable customer flag review. For the customer service lead. No flag set."
COLUMNS = "| # | Item | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
SAVED = "Saved: version %s of the flag review is saved as a draft. No flag was set."
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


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


def _words(value):
    """Text as it is compared: lower case, curly quotes made straight, the marks at either end taken off, one space."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .,;:!?\"'")


def find_conversation(message):
    """The one conversation id the message names, as CNV-4902. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CONVERSATION_ID, str(message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one conversation by its id, for example CNV-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_proposal(rows):
    """The proposal the system's own two rows give."""
    marks = [r["standing"] for r in rows]
    return next(words for mark, words in PROPOSALS if mark is None or mark in marks)


def checked_read(read, asked_for=""):
    """The read, held to the conversation asked for and to the parts the review is written from."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("lines"), list) \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The conversation was not read. %s %s"
                         % (_plain(read.get("detail", "")) if isinstance(read, dict) else "", NOTHING))
    cid, added = read["id"], read["added_by_the_company"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the conversation that was read is %s. %s" % (asked_for, cid, NOTHING))
    faults = []
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or [r.get("item") for r in rows if isinstance(r, dict)] != list(READ_ITEMS):
        faults.append("the rows are not the conversation and the flag on file, in that order")
        rows = []
    for r in rows:
        if r.get("standing") not in READ_MARKS or not _plain(r.get("sentence")):
            faults.append("the row %s has no standing in the system's words or no sentence" % r.get("item"))
    indicators = added.get("indicators")
    if not isinstance(indicators, list) or [i.get("id") for i in indicators if isinstance(i, dict)] != list(INDICATOR_IDS) \
            or any(not _plain(i.get("handling_step")) or not _plain(i.get("name")) for i in indicators):
        faults.append("the indicators are not VI-1 to VI-6, each with its name and handling step")
    for n, line in enumerate(read["lines"], start=1):
        if not isinstance(line, dict) or line.get("line") != n or not _plain(line.get("text")) or not line.get("speaker"):
            faults.append("line %d is not numbered in order with a speaker and its words" % n)
            break
    if not _plain(added.get("head_sentence")):
        faults.append("there is no head sentence")
    if not faults and added.get("proposal_the_rules_give") != read_proposal(rows):
        faults.append('the proposal "%s" is not the one its rows give, "%s"' % (added.get("proposal_the_rules_give"), read_proposal(rows)))
    if faults:
        raise SystemExit("The read of %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return read


def question(read, asked_for=""):
    """The conversation as the model step reads it, as JSON text: each line with its number, speaker and words, the
    indicators with what each means, and any part not recorded."""
    read = checked_read(read, asked_for)
    added = read["added_by_the_company"]
    return json.dumps({
        "conversation_id": read["id"],
        "lines": [{"line": x["line"], "speaker": x["speaker"], "text": x["text"]} for x in read["lines"]],
        "indicators": [{"indicator": i["id"], "name": i["name"], "means": i["means"]} for i in added["indicators"]],
        "not_recorded": [r["sentence"] for r in added["rule_measures"] if r["item"] == "Conversation" and r["standing"] == "cannot tell"]},
        ensure_ascii=False)


def _answer(answer):
    """The model's answer as a Python value: JSON text, with a code fence around it taken off. A model step may hand its
    reply on as a value with the text under "text"; the text is the answer."""
    if isinstance(answer, dict) and isinstance(answer.get("text"), str) and "conversation_id" not in answer:
        answer = answer["text"]
    if isinstance(answer, str):
        text = answer.strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
        try:
            answer = json.loads(fenced.group(1) if fenced else text)
        except ValueError:
            raise SystemExit("The model's answer is not one JSON object. Nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The model's answer is not one JSON object. Nothing was saved.")
    return answer


def checked_answer(read, answer):
    """Hold the model's answer to the conversation. Returns the indicators found, each {"indicator", "line"}, in the
    order of the lines. Any fault stops the run before anything is saved."""
    read, answer = checked_read(read), _answer(answer)
    lines = read["lines"]
    faults = []
    if answer.get("conversation_id") != read["id"]:
        faults.append("the answer is for %s, not %s" % (answer.get("conversation_id"), read["id"]))
    if set(answer) != {"conversation_id", "indicators"}:
        faults.append("the answer does not hold the conversation and its indicators, and nothing else")
    found = answer.get("indicators")
    if not isinstance(found, list) or len(found) > MOST:
        faults.append("the indicators are not a list of at most %d" % MOST)
        found = []
    seen, out = set(), []
    for x in found:
        if not isinstance(x, dict) or set(x) != {"indicator", "line", "quote"}:
            faults.append("an indicator is not given as the indicator, the line and the quote")
            continue
        ind, n, quote = x["indicator"], x["line"], x["quote"]
        if ind not in INDICATOR_IDS:
            faults.append("%s is not one of the indicators VI-1 to VI-6" % ind)
            continue
        if not isinstance(n, int) or isinstance(n, bool) or not 0 < n <= len(lines):
            faults.append("%s cites line %s, which the conversation does not hold" % (ind, n))
            continue
        line = lines[n - 1]
        if line.get("speaker") not in SPEAKERS:
            faults.append("%s cites line %d, which the %s said, not the customer or a person speaking for them (VF-1)"
                          % (ind, n, line.get("speaker")))
            continue
        if not isinstance(quote, str) or not _words(quote) or _words(quote) not in _words(line.get("text")):
            faults.append('%s quotes "%s", which line %d does not hold' % (ind, _plain(quote), n))
            continue
        if (ind, n) in seen:
            faults.append("%s is given twice for line %d" % (ind, n))
            continue
        seen.add((ind, n))
        out.append({"indicator": ind, "line": n})
    if faults:
        raise SystemExit("The model's answer for %s does not hold to the conversation: %s. Nothing was saved."
                         % (read["id"], "; ".join(faults)))
    return sorted(out, key=lambda x: (x["line"], INDICATOR_IDS.index(x["indicator"])))


def _indicator(read, ident):
    return next(i for i in read["added_by_the_company"]["indicators"] if i["id"] == ident)


def table_rows(read, found):
    """The system's two rows, then one row for each indicator found: the whole line it rests on, its name and its handling
    step word for word, all from the system's texts."""
    rows = [{"item": r["item"], "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
             "mark": r["standing"]} for r in read["added_by_the_company"]["rule_measures"]]
    for x in found:
        line, ind = read["lines"][x["line"] - 1], _indicator(read, x["indicator"])
        urgent = x["indicator"] == URGENT
        rows.append({"item": "%s at line %d" % (x["indicator"], x["line"]),
                     "what_the_records_show": _plain('Line %d, %s: "%s" Read as %s. Handling step: %s'
                                                     % (x["line"], line["speaker"], line["text"], ind["name"], ind["handling_step"])),
                     "rule": "VF-1; VF-2; VF-3" if urgent else "VF-1; VF-2",
                     "mark": "urgent" if urgent else "indicator"})
    return rows


def proposal(rows):
    """The first proposal whose mark a row holds, in the order the instructions set."""
    marks = [r["mark"] for r in rows]
    return next(words for mark, words in PROPOSALS if mark is None or mark in marks)


def summary_lines(read, found):
    """The head sentence, what was found with the flag proposed, the handling note, and who decides."""
    added = read["added_by_the_company"]
    out = [added["head_sentence"]]
    gap = [r["sentence"] for r in added["rule_measures"] if r["standing"] == "cannot tell"]
    on_file = [r for r in added["rule_measures"] if r["standing"] == "flag on file"]
    kinds = []
    for x in found:
        if x["indicator"] not in kinds:
            kinds.append(x["indicator"])
    if kinds:
        names = "; ".join("%s, %s" % (k, _indicator(read, k)["name"]) for k in kinds)
        if on_file:
            out.append("Found: %s. No second flag is proposed: these go to the lead against the flag on file." % names)
        else:
            out.append("Flag proposed for the lead to decide: %s." % names)
        if URGENT in kinds:
            out.append("Urgent: a risk of harm was read, so the customer service lead is told today (VF-3).")
        out.append("Handling note: " + " ".join(_indicator(read, k)["handling_step"] for k in kinds))
    else:
        out.append(NONE_FOUND)
    out += gap
    out.append(DECIDES)
    return [_plain(x) for x in out]


def save_body(read, answer, asked_for=""):
    """The fields of the save, each given to the Tool step as its own argument."""
    read = checked_read(read, asked_for)
    found = checked_answer(read, answer)
    rows = table_rows(read, found)
    return {"conversation_id": read["id"], "rows": rows, "proposal": proposal(rows),
            "summary": "\n".join(summary_lines(read, found)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows, the proposal and the summary that were sent, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
            raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was "
                             "written. Read the drafts saved on it before relying on any of them." % (read["id"], draft["version"]))
        return SAVED % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The support system did not say that the review of %s was saved. No reply was written. %s"
                     % (read["id"], _plain(saved.get("message", "")) if isinstance(saved, dict) else ""))


def render_reply(read, answer, saved):
    """The reply in the shape the instructions set: the summary, the table, the proposal."""
    read, saved = checked_read(read), _loaded(saved)
    body = save_body(read, answer)
    out = ["Summary"] + body["summary"].split("\n") + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py read.json                  prints the question for the model
    # python step.py read.json answer.json      prints the body of the save
    # python step.py "Review CNV-0000."         prints the conversation id
    if len(sys.argv) in (2, 3) and sys.argv[1].endswith(".json"):
        read = json.load(open(sys.argv[1], encoding="utf-8"))
        if len(sys.argv) == 2:
            print(question(read))
        else:
            print(json.dumps(save_body(read, json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))
    else:
        print(find_conversation(" ".join(sys.argv[1:])))
