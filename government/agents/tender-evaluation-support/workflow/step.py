"""Tender Evaluation Support, the code steps of the workflow. Plain Python, standard library only.

The authority's procurement system already does the whole of this job but the writing. One read of the tender for
evaluation gives the tender as published with its lots and bids, and what the system worked out: the end of the tender
period written out, the evaluation committee by name, and for each lot its bids measured, its ranking sentence and its
findings, each with the lot, the bid, the rule, a standing, a sentence and the figure worked out; then the system's
sentence on the status of the bids. So code writes every row of the summary and every line of its heading from those
fields and sentences, and the workflow has no model step.

find_tender_id(message)            the one tender id in the message
checked_read(case, asked_for)      holds the read to the tender asked for, or stops
summary_rows(case)                 the rows of the table, lot by lot, finding by finding, in the system's order
proposal(case)                     the one proposal, the first of the instructions' list that holds
save_body(case)                    the fields of save_evaluation_summary: rows, proposal, summary, author
render_reply(case, saved)          the reply, in the shape the agent's instructions set

case is what get_tender_evaluation returns and saved what save_evaluation_summary returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

TENDER_ID = r"\bTND-\d{4}\b"
AUTHOR = "Tender Evaluation Support (workflow form)"
NOTHING = "Nothing was prepared or saved."
NO_FLAG = "for the evaluation committee, the ranking as worked out, no flag"
FLAGS = "for the evaluation committee, flags to settle in moderation"
MISSING = "back to the evaluators, marks missing"
DISAGREE = "for the evaluation committee chair, the records disagree"
SILENT = "for the procurement manager, the rules do not cover it"
MARKS = ("met", "not met", "flag", "worked out", "does not apply", "missing", "disagree", "rules silent")
SUBJECTS = {"TE-1": "documents", "TE-2": "bid validity", "TE-3": "time of receipt", "TE-4": "weighted score and rank",
            "TE-5": "spread of marks", "TE-6": "abnormally low price", "TE-7": "identical prices",
            "TE-8": "price fixed by the buyer"}
READ_KEYS = ("id", "title", "procurementMethodDetails", "added_by_the_authority")
WORKED_KEYS = ("tender_period_end_written_out", "evaluation_committee_named", "lots", "status_of_the_bids")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_tender_id(message):
    """The one tender id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(TENDER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one tender by its id, for example TND-9101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the tender for evaluation, held to the tender asked for and to the parts the summary is written from:
    every lot with its ranking sentence and its findings, each finding with a standing the instructions know."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the tender did not come back as one tender. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the tender that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the summary is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    lots = case["added_by_the_authority"]["lots"]
    if not lots:
        raise SystemExit("The read of %s holds no lot. %s" % (case["id"], NOTHING))
    for lot in lots:
        if not lot.get("lot_id") or not lot.get("ranking_sentence") or not lot.get("findings"):
            raise SystemExit("The read of %s gives a lot without its ranking sentence or its findings. %s" % (case["id"], NOTHING))
        strange = [f.get("standing") for f in lot["findings"] if f.get("standing") not in MARKS]
        if strange:
            raise SystemExit("The read of %s gives a finding of %s the standing %s, which is not one of the marks. %s"
                             % (case["id"], lot["lot_id"], ", ".join(str(s) for s in strange), NOTHING))
    return case


def _findings(case):
    return [f for lot in case["added_by_the_authority"]["lots"] for f in lot["findings"]]


def _check_words(check):
    """The rule's id and its subject in a few words; a check the system names in words is written as it names it."""
    return "%s %s" % (check, SUBJECTS[check]) if check in SUBJECTS else check


def summary_rows(case):
    """Every row of the table, lot by lot in the system's order and within each lot each finding in the system's order."""
    rows = []
    for f in _findings(case):
        rows.append({"lot_and_bid": _plain(f["lot_id"] + (" " + f["bid_id"] if f.get("bid_id") else "")),
                     "check": _plain(_check_words(f["check"])),
                     "what_the_records_show": _plain(f["sentence"]) or "-",
                     "worked_out": _plain(f.get("worked_out")) or "-",
                     "mark": f["standing"]})
    return rows


def proposal(case):
    """The first of the instructions' list that holds. A row marked met, worked out or does not apply changes nothing."""
    marks = [f["standing"] for f in _findings(case)]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if "missing" in marks:
        return MISSING
    if "flag" in marks or "not met" in marks:
        return FLAGS
    return NO_FLAG


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    chair = next((p for p in worked["evaluation_committee_named"] if p.get("role") == "chair"), None)
    lines = ["%s, %s, %s, the tender period ended %s; committee chair %s." % (
        case["id"], case["title"], case["procurementMethodDetails"], worked["tender_period_end_written_out"],
        "%s %s" % (chair["staff_id"], chair["name"]) if chair else "not named by the system")]
    lines.append(" ".join("%s: %s" % (lot["lot_id"], lot["ranking_sentence"]) for lot in worked["lots"]))
    flagged = [f for f in _findings(case) if f["standing"] in ("flag", "not met", "missing", "disagree", "rules silent")]
    if flagged:
        lines.append(" ".join("%s %s, %s: %s" % (f["check"], f.get("bid_id") or f["lot_id"], f["standing"], f["sentence"])
                              for f in flagged))
    else:
        lines.append("No rule is flagged or not met.")
    lines.append(worked["status_of_the_bids"] + " No winner is named.")
    lines.append({SILENT: "The procurement manager decides how the bid the rules do not cover is dealt with.",
                  DISAGREE: "The evaluation committee chair settles which record gives the price.",
                  MISSING: "The evaluators complete the missing marks before the lot can be ranked.",
                  FLAGS: "The evaluation committee settles the flags in moderation; the authority decides the award.",
                  NO_FLAG: "The evaluation committee moderates the marks; the authority decides the award."}[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_evaluation_summary, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"tender_id": case["id"], "rows": summary_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the evaluation summary of %s was saved. No reply was "
                         "written. %s" % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "tender_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved evaluation summary of %s, version %s, does not hold the summary that was built. No reply "
                         "was written. Read the evaluation summaries on the tender before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the evaluation summary is saved as a draft. The tender and its bids are unchanged and nothing "
        "was awarded." % draft["version"], "", "Draft evaluation summary. For the evaluation committee chair. Not issued.", "",
        "| # | Lot and bid | Check | What the records show | Worked out | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["lot_and_bid"], r["check"], r["what_the_records_show"], r["worked_out"],
                                                r["mark"]) for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names TND-9101"    prints the tender id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_tender_id(" ".join(sys.argv[1:])))
