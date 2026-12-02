"""Journal Entry Review, the code steps of the workflow. Plain Python, standard library only.

The company's ledger already does the whole of this job but the writing. One read of a manual journal gives the journal
with its lines and documents, and under added_by_the_company the entity, the preparer and the approver, the times
written out, the totals, the approver's limit on the day approved, the lock dates, and one measure for each of the nine
checks, each with its rule, its standing and a sentence, then the proposal the rules give. So code writes every row of
the review and every line of the summary from those fields and sentences, and the workflow has no model step.

find_journal_id(message)       the one journal id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the journal asked for and to the parts the review is written from
review_rows(case)              the nine rows of the table, in the system's order
save_body(case)                the fields of save_journal_review: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_journal_review returns and saved what save_journal_review returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

JOURNAL_ID = r"\bJE-\d{4}\b"
AUTHOR = "Journal Entry Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
ITEMS = ("Balance", "Preparer and approver", "Approver's limit", "Period", "Restricted accounts", "Supporting document",
         "Reversal", "Round amounts", "Working hours")
MARKS = ("met", "error", "control point", "flag", "not flagged", "disagree", "rules silent", "does not apply")
PROPOSALS = (("rules silent", "for the finance controller, the rules do not cover it"),
             ("disagree", "for the finance controller, the records disagree"),
             ("control point", "for the finance controller, a control point first"),
             ("error", "back to the preparer, corrections first"),
             ("flag", "for the finance controller, flags to weigh"),
             (None, "for the finance controller, ready to post"))
SHOWN = ("error", "flag", "disagree", "rules silent")
READ_KEYS = ("id", "entity_id", "type", "description", "lines", "added_by_the_company")
WORKED_KEYS = ("entity", "posting_date_written_out", "total_debits", "rule_measures", "proposal_the_rules_give")
DECIDES = "The finance controller posts the journal or sends it back."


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


def money(amount):
    """1250.5 as USD 1,250.50, the way the system's sentences write money."""
    return "USD " + format(float(amount), ",.2f")


def find_journal_id(message):
    """The one journal id the message names. The id is taken by one pattern from anywhere in the message, so the bare
    id, a sentence that holds it, "journal_id: JE-8101", "journal_id JE-8101" and the form as JSON text all give it.
    No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(JOURNAL_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one journal by its id, for example JE-8101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the journal, held to the journal asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the journal did not come back as one journal. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the journal that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if [m.get("item") for m in measures] != list(ITEMS):
        raise SystemExit("The read of %s gives the checks %s, not the nine checks in the system's order. %s"
                         % (case["id"], ", ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("rule")):
            raise SystemExit("The read of %s gives the check %s without a standing in the system's words, a rule and a "
                             "sentence. %s" % (case["id"], m["item"], NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def review_rows(case):
    """One row for each check, in the system's order: the check, the system's sentence whole, the rule and the standing."""
    return [{"check": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    lines = ['%s, %s, a %s journal, "%s", posting date %s, total debits %s.' % (
        case["id"], worked["entity"], case["type"], _plain(case["description"]), worked["posting_date_written_out"],
        money(worked["total_debits"]))]
    shown = [m for m in measures if m["standing"] in SHOWN]
    points = [m for m in measures if m["standing"] == "control point"]
    if shown:
        lines.append(" ".join("%s %s (%s): %s" % (m["item"], m["standing"], m["rule"], m["sentence"]) for m in shown))
    else:
        lines.append("Every %scheck is met, not flagged or does not apply." % ("other " if points else ""))
    if points:
        lines.append("Control point: " + " ".join("%s (%s) on %s: %s" % (m["item"], m["rule"], case["id"], m["sentence"]) for m in points))
    settle = ["%s (%s), %s" % (m["item"], m["rule"], "where the records disagree and neither is chosen" if m["standing"] == "disagree"
                                else "which the rules do not cover") for m in measures if m["standing"] in ("disagree", "rules silent")]
    lines.append(DECIDES + (" To settle first, for the finance controller: " + "; ".join(settle) + "." if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_journal_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"journal_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The ledger did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("journal_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the journal before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the journal entry review is saved as a draft. Nothing was posted or changed." % draft["version"],
        "", "Draft journal entry review. For the finance controller. Not issued.", "",
        "| # | Check | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names JE-8101"     prints the journal id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_journal_id(" ".join(sys.argv[1:])))
