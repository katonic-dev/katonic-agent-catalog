"""Prior Authorisation Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's revenue system already does the whole of this job but the writing. One read of a prior authorisation
request's check gives the request as held and what the system worked out: the patient with any flag, the payer, the
procedure and the clinic by name, the coverage with whether it is active on the planned date, the referral with its
procedure code, the payer's replies, one or more measures for each payer rule PR-1 to PR-9 and a measure of its own for
a flagged patient, each with a standing in the words of the marks, a sentence, a source and the facts (each document
asked with its kind and state), and the proposal the rules give. So code writes every row of the check and every line
of its Summary from those fields and sentences, and the workflow has no model step: the payer's words in a pended reply
are quoted inside the system's sentence and judged by no step, and every standing is the system's.

find_request(message)           the one request id the message names, such as PA-8101
checked_read(case, asked)       holds the read to the request asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each measure, in the system's order, and a flagged patient
save_body(case)                 the body of save_authorisation_check: the request id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_authorisation_check returns and saved what save_authorisation_check returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST = r"(?i)\bPA-\d+\b"
AUTHOR = "Prior Authorisation Check (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("met", "not met", "needed", "not needed", "satisfied", "complete", "incomplete", "missing", "pended", "disagree", "rules silent", "recorded", "does not apply")
RULES = ("PR-1", "PR-2", "PR-3", "PR-4", "PR-5", "PR-6", "PR-7", "PR-8", "PR-9")
REPEATED = ("PR-3", "PR-6")
FLAG_RULE = "register flag"
ALLOWED = {"PR-1": ("met", "not met", "does not apply"), "PR-2": ("needed", "not needed", "rules silent", "does not apply"), "PR-3": ("satisfied", "not met", "does not apply"), "PR-4": ("complete", "incomplete", "missing", "rules silent", "does not apply"), "PR-5": ("met", "not met", "disagree"), "PR-6": ("met", "not met", "does not apply"), "PR-7": ("met", "not met", "does not apply"), "PR-8": ("recorded", "does not apply"), "PR-9": ("pended", "does not apply"), FLAG_RULE: ("recorded",)}
CHECKS = {"PR-1": "Coverage on the planned date", "PR-2": "Whether authorisation is needed", "PR-3": "An earlier authorisation", "PR-4": "Documents the payer asks for", "PR-5": "The referral's procedure", "PR-6": "The authorised window", "PR-7": "Units against the limit", "PR-8": "A patient who pays for themselves", "PR-9": "A reply from the payer", FLAG_RULE: "Vulnerable patient"}
OPEN_MARKS = ("not met", "incomplete", "missing", "pended", "disagree", "rules silent")
SILENT = "for the authorisation officer, the rules are silent"
DISAGREE = "for the authorisation officer, the records disagree"
NOT_NEEDED = "for the authorisation officer, not needed"
BACK = "back to the clinic for documents"
READY = "for the authorisation officer, ready to send"
READ_KEYS = ("id", "patient_id", "payer_id", "procedure_code", "units", "status", "added_by_the_organisation")
WORKED_KEYS = ("planned_on_written_out", "patient", "payer", "procedure", "clinic", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("rule", "standing", "sentence", "source", "facts")
ALL_MET = "Every rule that applies is met and every document asked for is complete."
DECIDES = "The authorisation officer decides whether a request goes to the payer."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_request(message):
    """The one request id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (request_id: PA-8101 or request_id PA-8101), in the form as JSON ({"request_id": "PA-8101"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for request in re.findall(REQUEST, str(message or "")):
        request = request.upper()
        if request not in found:
            found.append(request)
    if not found:
        raise SystemExit("The message names no prior authorisation request. Give the request's id, for example PA-8101. %s"
                         % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one prior authorisation request, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_organisation"]["rule_measures"]


def _documents(measure):
    docs = (measure.get("facts") or {}).get("documents") or []
    return docs if measure["rule"] == "PR-4" else []


def checked_read(case, asked=""):
    """The read of the request's check, held to the request asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the request did not come back as one prior authorisation check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_organisation"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    for m in _measures(case):
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["rule"] not in ALLOWED:
            faults.append('a measure has the rule "%s", which is not one of PR-1 to PR-9 or the register flag' % m["rule"])
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["rule"], m["standing"], ", ".join(MARKS)))
        elif case["status"] != "sent" and m["standing"] not in ALLOWED[m["rule"]]:
            faults.append('%s has the standing "%s", which that rule does not give' % (m["rule"], m["standing"]))
        elif not _plain(m["sentence"]):
            faults.append("%s has no sentence" % m["rule"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    if case["status"] == "sent":
        waits = " ".join(_plain(m["sentence"]) for m in _measures(case) if m["rule"] == "PR-9")
        raise SystemExit("%s There is nothing to check before sending. %s" % (waits, NOTHING))
    rules = [m["rule"] for m in _measures(case)]
    patient = worked["patient"] or {}
    once = [r for r in RULES if r not in REPEATED]
    if [r for r in rules if r in once] != once or [r for r in RULES if r not in rules]:
        faults.append("the measures are %s and the rules are PR-1 to PR-9, each once but PR-3 and PR-6" % "; ".join(rules))
    flags = [i for i, r in enumerate(rules) if r == FLAG_RULE]
    if patient.get("flag_kind") and flags != [len(rules) - 1]:
        faults.append("the register flags %s and the measures do not end with one row for the flag" % patient.get("id"))
    if not patient.get("flag_kind") and flags:
        faults.append("a measure for a register flag is given and the register flags no one")
    for m in _measures(case):
        docs = _documents(m)
        if docs:
            states = [d.get("state") for d in docs]
            overall = "missing" if "missing" in states else ("incomplete" if "incomplete" in states else "complete")
            if overall != m["standing"]:
                faults.append("PR-4 is %s and its documents give %s" % (m["standing"], overall))
    if case["payer_id"] is None and not [m for m in _measures(case) if m["rule"] == "PR-8" and m["standing"] == "recorded"]:
        faults.append("the request has no payer and PR-8 is not recorded")
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _has(case, rule, standings):
    return any(m["rule"] == rule and m["standing"] in standings for m in _measures(case))


def _proposal(case):
    """Step 10 of the instructions: the first of the five that holds. The flag's row and does not apply change nothing."""
    standings = [m["standing"] for m in _measures(case) if m["rule"] != FLAG_RULE]
    if "rules silent" in standings:
        return SILENT
    if "disagree" in standings:
        return DISAGREE
    if _has(case, "PR-8", ("recorded",)) or _has(case, "PR-2", ("not needed",)) or _has(case, "PR-3", ("satisfied",)):
        return NOT_NEEDED
    if (_has(case, "PR-1", ("not met",)) or _has(case, "PR-4", ("incomplete", "missing")) or _has(case, "PR-7", ("not met",))
            or _has(case, "PR-9", ("pended",))):
        return BACK
    return READY


def _shows(m):
    """The system's sentence whole, and in the PR-4 row each document asked with its kind and state after it."""
    docs = _documents(m)
    if not docs:
        return _plain(m["sentence"])
    listed = "; ".join("%s, %s, %s" % (d.get("document"), d.get("kind"), d.get("state")) for d in docs)
    return _plain("%s Documents asked: %s." % (m["sentence"], listed))


def check_rows(case):
    """One row for each measure the system gives, in its order, then the row for a flagged patient. What the records
    show is the system's sentence whole, and the mark is the system's standing."""
    rows = []
    for m in _measures(case):
        flag = m["rule"] == FLAG_RULE
        rows.append({"check": CHECKS[m["rule"]], "what_the_records_show": _shows(m), "rule": "-" if flag else m["rule"],
                     "source": _plain(m["source"]) or "-", "mark": m["standing"]})
    return rows


def _units(case):
    name = case["added_by_the_organisation"]["procedure"]["name"] or ""
    word = "session" if name.endswith("session") else "unit"
    return "%s %s%s" % (case["units"], word, "" if case["units"] == 1 else "s")


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_organisation"]
    patient, payer = worked["patient"] or {}, worked["payer"]
    who = "%s %s" % (payer["id"], payer["name"]) if payer else "who has no coverage and pays for themselves"
    lines = ["%s: %s %s, %s; %s, %s, planned %s, %s; status: %s." % (
        case["id"], patient.get("id"), patient.get("name"), who, worked["procedure"]["name"], _units(case),
        worked["planned_on_written_out"], worked["clinic"]["name"], case["status"])]
    said = ["%s %s: %s" % (m["rule"], m["standing"], _plain(m["sentence"])) for m in _measures(case)
            if m["rule"] != FLAG_RULE and m["standing"] in OPEN_MARKS]
    said += ["%s %s: %s" % (m["rule"], m["standing"], _plain(m["sentence"])) for m in _measures(case)
             if (m["rule"], m["standing"]) in (("PR-8", "recorded"), ("PR-2", "not needed"), ("PR-3", "satisfied"))]
    lines.append(" ".join(said) if said else ALL_MET)
    if patient.get("flag_kind"):
        lines.append("Flagged patient: %s %s, %s: %s. The flag changes no proposal." % (
            patient["id"], patient["name"], patient["flag_kind"], patient.get("flag_reason")))
    settle = ["%s, where the referral and the request name different procedures" % m["rule"]
              for m in _measures(case) if m["standing"] == "disagree"]
    settle += ["%s, where the payer's rules are silent" % m["rule"] for m in _measures(case) if m["standing"] == "rules silent"]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_authorisation_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The revenue system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on the request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. The request is unchanged and nothing was sent." % draft["version"],
        "", "Draft prior authorisation check. For the authorisation officer. Not issued.", "",
        "| # | Check | What the records show | Rule | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "Check prior authorisation PA-8101."   prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request(" ".join(sys.argv[1:])))
