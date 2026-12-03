"""Budget Bid Review, the code steps of the workflow. Plain Python, standard library only.

The authority's finance system already does the whole of this job but the writing. One read of a budget bid gives each
line measured (evidence for a line of USD 10,000.00 or more, the pay scale for a staff line) and the rules BB-1, BB-4, BB-5
and BB-6 measured, each with its standing, its source and the system's sentence, and the evidence still needed. So code
writes every row, every request to the department and every line of the summary from those fields and sentences, and
the workflow has no model step.

find_bid_id(message)                the one budget bid id in the message
checked_read(case, asked_for)       holds the read to the bid asked for, or stops
review_rows(case)                   the rows of the table: each line, then each rule
questions(case)                     the numbered requests for evidence, from the system's list
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_budget_bid_review
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_budget_bid_review returns and saved what save_budget_bid_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

BID_ID = r"\bBBD-\d{4}\b"
AUTHOR = "Budget Bid Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft budget bid review. For the budget panel. Not decided."
COMPLETE = "for the budget panel, the bid is complete"
EVIDENCE = "back to the department for evidence"
NOT_MET = "for the budget panel, a bid rule is not met"
CANNOT = "for the budget panel, the papers cannot settle a figure"
LINE_STANDINGS = ("supported", "unsupported", "under the limit", "cannot tell")
RULE_STANDINGS = ("met", "not met", "cannot tell", "does not apply")
RULES = ("BB-1", "BB-4", "BB-5", "BB-6")
READ_KEYS = ("id", "status", "department", "title", "lines", "added_by_the_authority")
WORKED_KEYS = ("submitted_written_out", "amount_asked", "lines_total", "line_measures", "rule_measures", "evidence_needed")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def find_bid_id(message):
    """The one bid id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the builder's
    test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(BID_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one budget bid by its id, for example BBD-4501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the bid for its review, held to the bid asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the budget bid did not come back as one bid. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the bid that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    rules = tuple(r.get("rule") for r in worked["rule_measures"])
    odd = [r.get("rule") for r in worked["rule_measures"] if r.get("standing") not in RULE_STANDINGS]
    odd += ["line %s" % m.get("line") for m in worked["line_measures"] if m.get("standing") not in LINE_STANDINGS]
    if rules != RULES or odd or len(worked["line_measures"]) != len(case["lines"]):
        raise SystemExit("The read of %s does not give each line and the rules BB-1, BB-4, BB-5 and BB-6, each with a standing "
                         "the review knows. %s" % (case["id"], NOTHING))
    return case


def _row(item, shows, source, mark):
    return {"item": _plain(item), "what_the_bid_shows": _cell(shows), "source": _cell(source), "mark": mark}


def review_rows(case):
    """Every row of the table, from the system's fields and sentences: each line of the bid in its order, then each rule
    in the system's order."""
    worked = case["added_by_the_authority"]
    rows = [_row("Line %s, %s (%s)" % (m["line"], m["description"], m["rule"]), _sentence(m["sentence"]), m.get("source"),
                 m["standing"]) for m in worked["line_measures"]]
    rows += [_row("%s %s" % (m["rule"], m["title"]), _sentence(m["sentence"]), m.get("source"), m["standing"])
             for m in worked["rule_measures"]]
    return rows


def questions(case):
    """One numbered request for each item of evidence the system lists as needed, in the system's words."""
    asks = ["Please send %s." % _plain(item).rstrip(".") for item in case["added_by_the_authority"]["evidence_needed"]]
    return ["%d. %s" % (n, ask) for n, ask in enumerate(asks, start=1)]


def proposal(case):
    """The first of the instructions' four proposals that holds."""
    worked = case["added_by_the_authority"]
    marks = {m["standing"] for m in worked["rule_measures"]} | {m["standing"] for m in worked["line_measures"]}
    for mark, said in (("cannot tell", CANNOT), ("not met", NOT_MET), ("unsupported", EVIDENCE)):
        if mark in marks:
            return said
    return COMPLETE


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    lines = ["%s from %s: %s, submitted %s; %s." % (case["id"], case["department"], _plain(case["title"]).rstrip("."),
                                                    worked["submitted_written_out"], case["status"]),
             "Amount asked for: %s. The lines add up to %s." % (worked["amount_asked"], worked["lines_total"])]
    flagged = [m for m in worked["line_measures"] if m["standing"] in ("unsupported", "cannot tell")]
    flagged += [m for m in worked["rule_measures"] if m["standing"] in ("not met", "cannot tell")]
    lines.append(" ".join("%s %s: %s" % (("Line %s" % m["line"]) if "line" in m else m["rule"], m["standing"],
                                         _sentence(m["sentence"])) for m in flagged)
                 or "Every line is supported or under the limit, and every rule is met or does not apply.")
    decides = {COMPLETE: "The budget panel decides the bid.",
               EVIDENCE: "The department is asked for the evidence; the budget panel decides once it is in.",
               NOT_MET: "The budget panel decides how the bid goes forward with the rule that is not met.",
               CANNOT: "The budget panel settles the figure the papers cannot."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_budget_bid_review: the bid's id, which the tool puts in the path, then each field of the
    body by itself."""
    case = _loaded(case)
    return {"bid_id": case["id"], "rows": review_rows(case), "questions_for_the_department": questions(case),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The finance system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("bid_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the bid before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The bid is unchanged and nothing was approved or cut."
        % draft["version"], "", HEADING, "", "| # | Item | What the bid shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_bid_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    if body["questions_for_the_department"]:
        out += ["", "Evidence to ask the department for"] + body["questions_for_the_department"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names BBD-4501"        prints the bid id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_bid_id(" ".join(sys.argv[1:])))
