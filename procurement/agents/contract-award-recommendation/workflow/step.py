"""Contract Award Recommendation, the code steps of the workflow. Plain Python, standard library only.

The company's procurement system already does the whole of this job but the writing. One read of a tender evaluation
gives the bidders with their scores, bid totals and due-diligence checks, any interest an evaluator declared, and under
added_by_the_company each bidder's weighted score and rank, the bidder recommended or none, the approver by the
contract's value, and one measure for each bidder in rank order and for each control point, each with its rule, its
standing and a sentence, then the proposal the rules give. So code writes every row of the award paper and every line of
the summary from those fields and sentences, and the workflow has no model step.

find_evaluation_id(message)    the one tender evaluation id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the evaluation asked for, to the bidders in rank order and to the rules
paper_rows(case)               the rows of the table, in the system's order
save_body(case)                the fields of save_award_paper: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_award_recommendation returns and saved what save_award_paper returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

EVALUATION_ID = r"\bTEV-\d{4}\b"
AUTHOR = "Contract Award Recommendation (workflow form)"
NOTHING = "Nothing was drafted or saved."
BIDDER_MARKS = ("recommended", "ranked", "failed check", "cannot tell")
PROPOSALS = (("cannot tell", "for the approver, the records cannot tell"),
             ("control point", "for the approver, a control point first"),
             ("failed check", "for the approver, award to the next-ranked bidder that passed"),
             (None, "for the approver, award to the highest-ranked bidder"))
READ_KEYS = ("id", "title", "category_manager_name", "evaluated_on_written_out", "contract_value_written_out", "bidders",
             "added_by_the_company")
WORKED_KEYS = ("ranked", "recommended_vendor_id", "approver", "approver_sentence", "rule_measures", "standings_sentence",
               "proposal_the_rules_give")
VENDOR_IN_ITEM = r"\((VEN-\d{3})\)$"
HEADING = "Draft award paper. For the approver. Not approved and not sent to any bidder."
COLUMNS = "| # | Bidder | Score and due diligence | Rule | Mark |"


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


def find_evaluation_id(message):
    """The one tender evaluation id the message names. The id is taken by one pattern from anywhere in the message, so
    the bare id, a sentence that holds it, "evaluation_id: TEV-9201", "evaluation_id TEV-9201" and the form as JSON text
    all give it. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(EVALUATION_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one tender evaluation by its id, for example TEV-9201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the tender evaluation, held to the evaluation asked for, to one row for each bidder in the rank the
    system gives followed by the control points, to one recommendation at most, and to the parts the paper is written
    from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the tender evaluation did not come back as one evaluation. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the evaluation that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the paper is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    ranked = [b.get("vendor_id") for b in worked["ranked"]]
    bidders = [m for m in measures if m.get("standing") in BIDDER_MARKS]
    named = [re.search(VENDOR_IN_ITEM, str(m.get("item"))) for m in bidders]
    if sorted(ranked) != sorted(b.get("vendor_id") for b in case["bidders"]) or \
            [n.group(1) if n else None for n in named] != ranked or measures[:len(bidders)] != bidders:
        raise SystemExit("The read of %s gives the rows %s, which are not one for each bidder in rank order and then the "
                         "control points. %s" % (case["id"], "; ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures[len(bidders):]:
        if m.get("standing") != "control point":
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words. %s"
                             % (case["id"], m.get("item"), NOTHING))
    for m in measures:
        if not _plain(m.get("sentence")) or not _plain(m.get("rule")):
            raise SystemExit("The read of %s gives the row %s without a rule and a sentence. %s" % (case["id"], m.get("item"), NOTHING))
    chosen = [n.group(1) for n, m in zip(named, bidders) if m["standing"] == "recommended"]
    if chosen != ([worked["recommended_vendor_id"]] if worked["recommended_vendor_id"] else []):
        raise SystemExit("The read of %s recommends %s, and its rows mark %s recommended. %s"
                         % (case["id"], worked["recommended_vendor_id"] or "no bidder", ", ".join(chosen) or "none", NOTHING))
    if worked["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], worked["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def paper_rows(case):
    """One row for each measure, in the system's order: the bidder or the control point, the system's sentence whole, the
    rule and the standing."""
    return [{"bidder": _cell(m["item"]), "score_and_due_diligence": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    lines = ["%s, %s: %d bidders, the contract's value %s, evaluated on %s for %s." % (
        case["id"], case["title"], len(case["bidders"]), case["contract_value_written_out"], case["evaluated_on_written_out"],
        case["category_manager_name"]),
        "The rows by mark: %s" % worked["standings_sentence"]]
    chosen = [m["item"] for m in measures if m["standing"] == "recommended"]
    unsure = [m["item"] for m in measures if m["standing"] == "cannot tell"]
    if chosen:
        lines.append("Recommended by the rules: %s (AW-3)." % chosen[0])
    else:
        lines.append("No bidder can be recommended until this is settled: %s (AW-5)." % "; ".join(unsure))
    points = [m["item"] for m in measures if m["standing"] == "control point"]
    if points:
        lines.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(points))
    lines.append("The approver decides the award. %s" % worked["approver_sentence"])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_award_paper, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"evaluation_id": case["id"], "rows": paper_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the paper that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the award paper of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("evaluation_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved award paper of %s, version %s, does not hold the paper that was built. No reply was "
                         "written. Read the papers saved on the evaluation before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the award paper is saved as a draft. Nothing was awarded and no bidder was written to."
        % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["bidder"], r["score_and_due_diligence"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names TEV-9201"    prints the evaluation id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_evaluation_id(" ".join(sys.argv[1:])))
