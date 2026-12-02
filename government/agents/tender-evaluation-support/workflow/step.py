"""Tender Evaluation Support, the code steps of the workflow. Plain Python, standard library only.

The authority's procurement system already does the whole of this job but the writing. One read of a tender for
evaluation gives, lot by lot, every finding of the evaluation rules TE-1 to TE-8 (and a variant bid where there is one),
each with its standing, the figure worked out where there is one and the system's sentence with its prices, marks,
spreads, percentages, minutes, dates and ids, a ranking sentence for each lot and a sentence on the status of the bids.
So code writes every row and every line of the summary from those fields and sentences, and the workflow has no model
step. No row and no line names a winner.

find_tender_id(message)             the one tender id in the message
checked_read(case, asked_for)       holds the read to the tender asked for, or stops
summary_rows(case)                  the rows of the table, lot by lot, each lot's findings in the system's order
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_evaluation_summary
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_tender_evaluation returns and saved what save_evaluation_summary returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

TENDER_ID = r"\bTND-\d{4}\b"
AUTHOR = "Tender Evaluation Support (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft evaluation summary. For the evaluation committee chair. Not issued."
NO_FLAG = "for the evaluation committee, the ranking as worked out, no flag"
FLAGS = "for the evaluation committee, flags to settle in moderation"
MISSING = "back to the evaluators, marks missing"
DISAGREE = "for the evaluation committee chair, the records disagree"
SILENT = "for the procurement manager, the rules do not cover it"
SUBJECTS = {"TE-1": "documents", "TE-2": "bid validity", "TE-3": "time of receipt", "TE-4": "weighted score and rank",
            "TE-5": "spread of marks", "TE-6": "abnormally low price", "TE-7": "identical prices", "TE-8": "price fixed by the buyer"}
STANDINGS = ("met", "not met", "flag", "worked out", "does not apply", "missing", "disagree", "rules silent")
OPEN = ("flag", "not met", "missing", "disagree", "rules silent")
READ_KEYS = ("id", "title", "procurementMethodDetails", "added_by_the_authority")
WORKED_KEYS = ("tender_period_end_written_out", "evaluation_committee_named", "lots", "status_of_the_bids")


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


def find_tender_id(message):
    """The one tender id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(TENDER_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one tender by its id, for example TND-9101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the tender for evaluation, held to the tender asked for and to the parts the summary is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the tender did not come back as one tender. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the tender that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the summary is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    findings = [f for lot in worked["lots"] for f in lot.get("findings") or []]
    odd = [f.get("check") for f in findings if f.get("standing") not in STANDINGS]
    if not findings or odd:
        raise SystemExit("The read of %s gives no finding, or a finding with a standing the summary does not know: %s. %s"
                         % (case["id"], ", ".join(map(str, odd)) or "none", NOTHING))
    return case


def _findings(case):
    return [f for lot in case["added_by_the_authority"]["lots"] for f in lot.get("findings") or []]


def _check_words(check):
    return "%s %s" % (check, SUBJECTS[check]) if check in SUBJECTS else check


def summary_rows(case):
    """One row for each finding, lot by lot, in the system's order."""
    return [{"lot_and_bid": _plain(" ".join(x for x in (f["lot_id"], f.get("bid_id")) if x)), "check": _check_words(f["check"]),
             "what_the_records_show": _cell(_sentence(f["sentence"])), "worked_out": _cell(f.get("worked_out")),
             "mark": f["standing"]} for f in _findings(case)]


def proposal(case):
    """The first of the instructions' five proposals that holds."""
    marks = {f["standing"] for f in _findings(case)}
    for mark, said in (("rules silent", SILENT), ("disagree", DISAGREE), ("missing", MISSING)):
        if mark in marks:
            return said
    return FLAGS if marks & {"flag", "not met"} else NO_FLAG


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    chair = next((p for p in worked["evaluation_committee_named"] if p.get("role") == "chair"), {})
    lines = ["%s, %s: %s, the tender period ended %s; committee chair %s %s." % (
        case["id"], _plain(case["title"]), case["procurementMethodDetails"], worked["tender_period_end_written_out"],
        chair.get("staff_id", ""), chair.get("name", "")),
        ". ".join("%s: %s" % (lot["lot_id"], _plain(lot["ranking_sentence"]).rstrip(".")) for lot in worked["lots"]) + "."]
    open_rows = [f for f in _findings(case) if f["standing"] in OPEN]
    lines.append(" ".join("%s %s %s: %s" % (f["check"], f.get("bid_id") or f["lot_id"], f["standing"], _sentence(f["sentence"]))
                          for f in open_rows) or "No rule is flagged or not met.")
    lines.append("%s No winner is named." % _sentence(worked["status_of_the_bids"]))
    decides = {NO_FLAG: "The evaluation committee moderates the marks and the authority decides the award.",
               FLAGS: "The evaluation committee settles the flags in moderation; the authority decides the award.",
               MISSING: "The evaluators give the marks that are missing before the lot can be ranked.",
               DISAGREE: "The evaluation committee chair settles which record is right; neither is chosen.",
               SILENT: "The procurement manager decides how a bid the rules do not cover is handled."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_evaluation_summary: the tender's id, which the tool puts in the path, then each field of the
    body by itself."""
    case = _loaded(case)
    return {"tender_id": case["id"], "rows": summary_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the evaluation summary of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("tender_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved evaluation summary of %s, version %s, does not hold the evaluation summary that was built. No "
                         "reply was written. Read the evaluation summaries on the tender before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the evaluation summary is saved as a draft. The tender and its bids are unchanged and nothing "
        "was awarded." % draft["version"],
        "", HEADING, "", "| # | Lot and bid | Check | What the records show | Worked out | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["lot_and_bid"], r["check"], r["what_the_records_show"], r["worked_out"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names TND-9101"        prints the tender id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_tender_id(" ".join(sys.argv[1:])))
