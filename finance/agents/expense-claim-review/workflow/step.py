"""Expense Claim Review, the code steps of the workflow. Plain Python, standard library only.

The company's payables system already does the whole of this job but the writing. One read of an expense claim gives
the claim with its lines and receipts, and under added_by_the_company the claimant from the register, the meals of
each day added up, the claim total, the approver's limit, the other claims of the same day, and one measure for each
line, each day with meals, the approver and the split check, each with its rule, its standing and a sentence, then the
proposal the rules give. So code writes every row of the review and every line of the summary from those fields and
sentences, and the workflow has no model step.

find_claim_id(message)         the one claim id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the claim asked for and to the parts the review is written from
review_rows(case)              the rows of the table, in the system's order
save_body(case)                the fields of save_expense_claim_review: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_expense_claim_review returns and saved what save_expense_claim_review returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CLAIM_ID = r"\bEXP-\d{4}\b"
AUTHOR = "Expense Claim Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("within policy", "over the limit", "receipt missing", "late", "met", "not met", "nothing found", "control point",
         "disagree", "rules silent")
PROPOSALS = ((("rules silent",), "for the expenses team lead, the policy does not cover it"),
             (("disagree",), "for the expenses team lead, the records disagree"),
             (("control point",), "for the expenses team lead, a control point first"),
             (("over the limit", "receipt missing", "late", "not met"), "back to the claimant for receipts or corrections"),
             ((), "for the expenses team lead, within policy"))
SHOWN = ("over the limit", "receipt missing", "late", "not met", "disagree", "rules silent")
LAST_ITEMS = ("Approver", "Split check")
READ_KEYS = ("id", "claimant_id", "lines", "added_by_the_company")
WORKED_KEYS = ("claimant", "approver", "submitted_at_written_out", "claim_total_written_out", "rule_measures",
               "proposal_the_rules_give")
DECIDES = "The claimant's manager approves a claim and the expenses team lead decides on the review."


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


def find_claim_id(message):
    """The one expense claim id the message names. The id is taken by one pattern from anywhere in the message, so the
    bare id, a sentence that holds it, "claim_id: EXP-7501", "claim_id EXP-7501" and the form as JSON text all give it.
    No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one expense claim by its id, for example EXP-7501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for marks, words in PROPOSALS if not marks or set(marks) & set(standings))


def checked_read(case, asked_for=""):
    """The read of the expense claim, held to the claim asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the expense claim did not come back as one claim. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if tuple(m.get("item") for m in measures[-2:]) != LAST_ITEMS or len(measures) < len(case["lines"]) + 2:
        raise SystemExit("The read of %s gives the rows %s, not a row for each line, then the approver and the split check. %s"
                         % (case["id"], ", ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def review_rows(case):
    """One row for each measure, in the system's order: the line or check, the system's sentence whole, the rule and the standing."""
    return [{"line_or_check": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    who = worked["claimant"]
    lines = ["%s by %s (%s), %s, grade %s, submitted %s; approver named %s; claim total %s." % (
        case["id"], who.get("name", ""), who.get("id", case["claimant_id"]), who.get("title", ""), who.get("grade", ""),
        worked["submitted_at_written_out"], worked["approver"], worked["claim_total_written_out"])]
    shown = [m for m in measures if m["standing"] in SHOWN]
    points = [m for m in measures if m["standing"] == "control point"]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["item"], m["standing"], m["sentence"]) for m in shown))
    else:
        lines.append("Every %srow is within policy, met or nothing found." % ("other " if points else ""))
    if points:
        lines.append("Control point: " + " ".join("%s: %s" % (m["item"], m["sentence"]) for m in points))
    settle = ["%s, %s" % (m["item"], "where the records disagree and neither is chosen" if m["standing"] == "disagree"
                          else "which the policy does not cover") for m in measures if m["standing"] in ("disagree", "rules silent")]
    lines.append(DECIDES + (" To settle first, for the expenses team lead: " + "; ".join(settle) + "." if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_expense_claim_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"claim_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payables system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("claim_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the claim before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the expense claim review is saved as a draft. Nothing was approved or paid." % draft["version"],
        "", "Draft expense claim review. For the expenses team lead. Not issued.", "",
        "| # | Line or check | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["line_or_check"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names EXP-7501"    prints the claim id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
