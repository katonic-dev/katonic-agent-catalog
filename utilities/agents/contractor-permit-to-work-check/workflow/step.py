"""Contractor Permit to Work Check, the code steps of the workflow. Plain Python, standard library only.

The utility's assets system already does the whole of this job but the writing. One read of a contractor's permit
request gives the request as received and what the system worked out: one check for each point of isolation against its
isolation record, one of the permit holder's authorised person card, one for each worker's cards against the
competencies the work needs, and one of the method statement, each with its rule, a standing, a sentence and a source.
Then a sentence that lists the checks by standing. So code writes every row of the check and every line of the
summary from those fields and sentences, and the workflow has no model step.

find_request_id(message)      the one permit request id in the message
checked_read(case, asked_for) holds the read to the request asked for, or stops
check_rows(case)              the rows of the check, in the order the system gives them
proposal(case)                the proposal, from the standings of the checks
save_body(case)               the body of save_permit_check: rows, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_permit_request returns and saved what save_permit_check returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bPRQ-\d{4}\b"
AUTHOR = "Contractor Permit to Work Check (workflow form)"
NOTHING = "Nothing was checked or saved."
NO_GAP = "for the permit issuer, no gap found"
GAP = "for the permit issuer, a gap to close before issue"
SETTLE = "for the permit issuer, a record to settle first"
MARKS = ("in place", "gap", "cannot be told")
READ_KEYS = ("id", "status", "contractor", "work", "place", "voltage", "points_of_isolation", "worker_ids", "added_by_the_utility")
WORKED_KEYS = ("received_written_out", "planned_start_written_out", "check_measures", "standings_sentence")
MEASURE_KEYS = ("rule", "check", "standing", "sentence", "source")
DECIDES = "The permit issuer decides whether the permit is issued; this check issues no permit and applies no isolation."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_request_id(message):
    """The one permit request the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one permit request by its id, for example PRQ-5101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the request, held to the request asked for and to the checks the system must give."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the permit request did not come back as one request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_utility"]["check_measures"]
    rules = [m.get("rule") for m in measures]
    wanted = ["PW-1"] * len(case["points_of_isolation"]) + ["PW-2"] + ["PW-3"] * len(case["worker_ids"]) + ["PW-4"]
    if rules != wanted:
        raise SystemExit("The read of %s does not give one check for each point of isolation, the permit holder, each worker "
                         "and the method statement, in that order. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read gives a check of %s that the check cannot use. %s" % (case["id"], NOTHING))
    return case


def check_rows(case):
    return [{"check": _plain(m["check"]), "what_the_records_show": _plain(m["sentence"]), "rule": m["rule"],
             "source": _plain(m["source"]), "mark": m["standing"]} for m in case["added_by_the_utility"]["check_measures"]]


def proposal(case):
    standings = [m["standing"] for m in case["added_by_the_utility"]["check_measures"]]
    if "gap" in standings:
        return GAP
    if "cannot be told" in standings:
        return SETTLE
    return NO_GAP


def summary_lines(case):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    gaps = [m for m in worked["check_measures"] if m["standing"] == "gap"]
    unknown = [m for m in worked["check_measures"] if m["standing"] == "cannot be told"]
    lines = ["%s, %s: %s, %s, %s, received %s, planned start %s. Status: %s." % (
        case["id"], case["contractor"], case["work"], case["place"], case["voltage"], worked["received_written_out"],
        worked["planned_start_written_out"], str(case["status"]).replace("_", " "))]
    lines.append(worked["standings_sentence"])
    lines.append(" ".join("%s: %s" % (m["check"], m["sentence"]) for m in gaps) if gaps else "No check has a gap.")
    lines.append(" ".join("%s: %s" % (m["check"], m["sentence"]) for m in unknown) if unknown else "Every check can be told from the records.")
    tail = {GAP: " The gaps to close before issue: %s." % _join([m["check"] for m in gaps]) if gaps else "",
            SETTLE: " The record to settle first: %s." % _join([m["check"] for m in unknown]) if unknown else "",
            NO_GAP: ""}[proposal(case)]
    lines.append(DECIDES + tail)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_permit_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assets system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks on the request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. No permit was issued." % draft["version"],
        "", "Draft permit check. For the permit issuer. Not issued.", "",
        "| # | Check | What the records show | Rule | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names PRQ-5101"    prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
