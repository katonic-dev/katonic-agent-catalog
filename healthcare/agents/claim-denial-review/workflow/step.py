"""Claim Denial Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's revenue system already does the whole of this job but the writing. One read of a claim's denial
review case gives the claim as sent and what the system worked out: the patient with any flag, the payer, the latest
claim response with each line's amounts and reason code, the coverage with any eligibility reply, the approvals on file,
the other claims for the same patient, date and code, the filing limit, one measure for each claim line, the filing limit
and a flagged patient, each with a standing in the words of the marks and a sentence, and the proposal the rules give.
So code writes every row of the review and every line of its Summary from those fields and sentences, and the workflow
has no model step: the payer's words are the payer's table entry and the reason code as sent, not free text to judge.

find_claim(message)             the one claim id the message names, such as CLM-8201
checked_read(case, asked)       holds the read to the claim asked for and to the parts the review is written from, or stops
review_rows(case)               the rows of the table: one for each claim line, the filing limit, and a flagged patient
save_body(case)                 the body of save_denial_review: the claim id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_denial_review_case returns and saved what save_denial_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CLAIM = r"(?i)\bCLM-\d+\b"
AUTHOR = "Claim Denial Review (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("paid", "records contradict", "records support", "disagree", "rules silent", "in time", "limit passed", "recorded")
LIMIT_MARKS = ("in time", "limit passed", "recorded")
SILENT = "for the billing officer, the rules are silent"
DISAGREE = "for the billing officer, the records disagree"
APPEAL = "for the billing officer, appeal"
CORRECT = "for the billing officer, correct and resubmit"
ACCEPT = "for the billing officer, accept the adjustment"
READ_KEYS = ("id", "patient_id", "payer_id", "service_on", "lines", "added_by_the_organisation")
WORKED_KEYS = ("service_on_written_out", "patient", "payer", "latest_claim_response", "filing_limit", "line_measures",
               "proposal_the_rules_give")
MEASURE_KEYS = ("item", "standing", "sentence", "facts")
LIMIT_ITEM = "filing limit"
LIMIT_CELL = "Filing limit"
NO_WORDS = "no words sent"
DECIDES = "The billing officer decides the next step for the claim."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _usd(amount):
    """An amount the system holds as a number, written the way the system's own sentences write it: USD 1,850.00."""
    return "USD {:,.2f}".format(float(amount))


def find_claim(message):
    """The one claim id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (claim_id: CLM-8201 or claim_id CLM-8201), in the form as JSON ({"claim_id": "CLM-8201"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for claim in re.findall(CLAIM, str(message or "")):
        claim = claim.upper()
        if claim not in found:
            found.append(claim)
    if not found:
        raise SystemExit("The message names no claim. Give the claim's id, for example CLM-8201. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one claim, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _items(case):
    return [m["item"] for m in case["added_by_the_organisation"]["line_measures"]]


def _lines(case):
    return [m for m in case["added_by_the_organisation"]["line_measures"] if m["item"].startswith("line ")]


def checked_read(case, asked=""):
    """The read of the claim's denial review case, held to the claim asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the claim did not come back as one denial review case. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_organisation"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["latest_claim_response"]:
        raise SystemExit("The revenue system holds no claim response for %s yet, so there is no denial to review. %s"
                         % (case["id"], NOTHING))
    if case.get("denial_decision"):
        raise SystemExit("%s %s" % (_plain(worked.get("decision_sentence") or "The denial of %s is decided." % case["id"]), NOTHING))
    faults = []
    measures = worked["line_measures"]
    for m in measures:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["item"], m["standing"], ", ".join(MARKS)))
        elif not _plain(m["sentence"]):
            faults.append("%s has no sentence" % m["item"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    want = ["line %s %s" % (ln["line"], ln["procedure_code"]) for ln in case["lines"]] + [LIMIT_ITEM]
    patient = worked["patient"] or {}
    if patient.get("flag_kind"):
        want.append("%s flag" % patient.get("id"))
    if _items(case) != want:
        faults.append("the measures are %s and the claim's lines, the filing limit and the register give %s"
                      % ("; ".join(_items(case)), "; ".join(want)))
    limit = [m for m in measures if m["item"] == LIMIT_ITEM]
    if limit and limit[0]["standing"] not in LIMIT_MARKS:
        faults.append('the filing limit has the standing "%s"' % limit[0]["standing"])
    for m in _lines(case):
        if m["standing"] == "paid" and _usd(m["facts"].get("paid") or 0) not in m["sentence"]:
            faults.append("%s is paid and its sentence does not give %s" % (m["item"], _usd(m["facts"].get("paid") or 0)))
        elif m["standing"] != "paid" and m["facts"].get("amount_written_out") and m["facts"]["amount_written_out"] not in m["sentence"]:
            faults.append("%s gives the amount %s and its sentence does not" % (m["item"], m["facts"]["amount_written_out"]))
    if not faults and _proposal(case) is None:
        faults.append("no proposal of the five follows from the marks of the lines")
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks of the lines give the proposal %s and the read gives %s"
                      % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """Rule 7 of the instructions: the first of the five that holds. None where none holds."""
    lines = _lines(case)
    standings = [m["standing"] for m in lines]
    steps = [m["facts"].get("step") for m in lines if m["standing"] == "records contradict"]
    if "rules silent" in standings:
        return SILENT
    if "disagree" in standings:
        return DISAGREE
    if "appeal" in steps:
        return APPEAL
    if "correct and resubmit" in steps:
        return CORRECT
    denials = [s for s in standings if s != "paid"]
    if denials and all(s == "records support" for s in denials):
        return ACCEPT
    return None


def _row(line, shows, reason, amount, track, mark):
    return {"claim_line": _plain(line), "payers_reason": _plain(reason) or "-", "amount": _plain(amount) or "-",
            "track": _plain(track) or "-", "what_the_records_show": _plain(shows), "mark": mark}


def review_rows(case):
    """One row for each measure the system gives, in its order: each claim line, the filing limit, a flagged patient.
    What the records show is the system's sentence whole, and the mark is the system's standing."""
    rows = []
    for m in case["added_by_the_organisation"]["line_measures"]:
        facts = m["facts"]
        if m["item"] == LIMIT_ITEM:
            rows.append(_row(LIMIT_CELL, m["sentence"], "-", "-", "-", m["standing"]))
        elif not m["item"].startswith("line "):
            rows.append(_row(case["added_by_the_organisation"]["patient"]["id"], m["sentence"], "-", "-", "-", m["standing"]))
        elif m["standing"] == "paid":
            rows.append(_row(m["item"], m["sentence"], "-", _usd(facts.get("paid") or 0), "-", m["standing"]))
        else:
            code = facts.get("reason_code")
            reason = "%s %s" % (code, facts.get("payer_words") or NO_WORDS) if code else "-"
            rows.append(_row(m["item"], m["sentence"], reason, facts.get("amount_written_out") or "-", facts.get("track") or "-",
                             m["standing"]))
    return rows


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_organisation"]
    patient, payer, response = worked["patient"], worked["payer"], worked["latest_claim_response"]
    lines = ["%s: %s %s, %s %s, date of service %s; latest claim response %s of %s, %s." % (
        case["id"], patient["id"], patient["name"], payer["id"], payer["name"], worked["service_on_written_out"],
        response["id"], response["received_on_written_out"], response["outcome"])]
    said = []
    for m in _lines(case):
        code = m["facts"].get("reason_code")
        said.append("%s%s: %s" % (m["item"], ", " + code if code and m["standing"] != "paid" else "", m["standing"]))
    limit = [m for m in worked["line_measures"] if m["item"] == LIMIT_ITEM][0]
    last = (worked["filing_limit"] or {}).get("last_date_written_out")
    if limit["standing"] == "in time":
        said_limit = "The filing limit is in time, last date %s." % last
    elif limit["standing"] == "limit passed":
        said_limit = "The filing limit passed on %s." % last
    else:
        said_limit = "No filing limit runs."
    text = "; ".join(said) + ". " + said_limit
    lines.append(text[0].upper() + text[1:])
    if patient.get("flag_kind"):
        lines.append("Flagged patient: %s %s, %s: %s. The flag changes no proposal." % (
            patient["id"], patient["name"], patient["flag_kind"], patient.get("flag_reason")))
    settle = ["%s, where the records disagree" % m["item"] for m in _lines(case) if m["standing"] == "disagree"]
    settle += ["%s, where the rules are silent on %s" % (m["item"], m["facts"].get("reason_code") or "the reason")
               for m in _lines(case) if m["standing"] == "rules silent"]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_denial_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"claim_id": case["id"], "rows": review_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The revenue system did not say that the denial review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved denial review of %s, version %s, does not hold the review that was built. No reply was "
                         "written. Read the denial reviews saved on the claim before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. Nothing was appealed, resubmitted or written off." % draft["version"],
        "", "Draft denial review. For the billing officer. Not issued.", "",
        "| # | Claim line | What the records show | Payer's reason | Amount | Track | Mark |",
        "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["claim_line"], r["what_the_records_show"], r["payers_reason"],
                                                     r["amount"], r["track"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "Review the denial on claim CLM-8201."   prints the claim id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_claim(" ".join(sys.argv[1:])))
