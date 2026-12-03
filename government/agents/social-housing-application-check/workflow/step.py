"""Social Housing Application Check, the code steps of the workflow. Plain Python, standard library only.

The authority's housing system already does the whole of this job but the writing. One read of an application gives
every eligibility and priority rule HR-1 to HR-6 measured, each with its standing, its source and the system's sentence,
the priority band with a sentence, and the proof still needed. So code writes every row, every request for proof and
every line of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)        the one housing application id in the message
checked_read(case, asked_for)       holds the read to the application asked for, or stops
check_rows(case)                    the rows of the table, in the order the instructions set
questions(case)                     the numbered requests for proof, from the system's list of proof needed
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_housing_application_check
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_housing_application_check returns and saved what save_housing_application_check returns. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bHRA-\d{4}\b"
AUTHOR = "Social Housing Application Check (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft housing register check. For the housing officer. Not decided."
MET = "for the housing officer, the rules are met"
PROOF = "back to the applicant for proof"
NOT_MET = "for the housing officer, a rule is not met"
CANNOT = "for the housing officer, the records cannot settle a rule"
STANDINGS = ("met", "not met", "missing", "cannot tell", "does not apply")
RULES = ("HR-1", "HR-2", "HR-3", "HR-4", "HR-5", "HR-6")
READ_KEYS = ("id", "status", "applicant_resident_id", "household", "priority_claimed", "added_by_the_authority")
WORKED_KEYS = ("applied_written_out", "priority_band", "band_sentence", "rule_measures", "proof_needed")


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


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one housing application by its id, for example HRA-4301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the application for its check, held to the application asked for and to the parts the check is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the housing application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    rules = [r.get("rule") for r in worked["rule_measures"]]
    odd = [r.get("rule") for r in worked["rule_measures"] if r.get("standing") not in STANDINGS]
    if tuple(rules) != RULES or odd:
        raise SystemExit("The read of %s does not give the rules HR-1 to HR-6 in order, each with a standing the check "
                         "knows. %s" % (case["id"], NOTHING))
    return case


def _row(rule, shows, source, mark):
    return {"rule": _plain(rule), "what_the_application_shows": _cell(shows), "source": _cell(source), "mark": mark}


def check_rows(case):
    """Every row of the table, from the system's fields and sentences: the priority band first, then each rule in the
    system's order."""
    worked = case["added_by_the_authority"]
    rows = [_row("Priority claimed and band", "Priority claimed: %s. %s" % (case["priority_claimed"],
                                                                           _sentence(worked["band_sentence"])),
                 case["id"], "recorded")]
    for m in worked["rule_measures"]:
        rows.append(_row("%s %s" % (m["rule"], m["title"]), _sentence(m["sentence"]), m.get("source"), m["standing"]))
    return rows


def questions(case):
    """One numbered request for each item of proof the system lists as needed, in the system's words."""
    asks = ["Please send %s." % _plain(item).rstrip(".") for item in case["added_by_the_authority"]["proof_needed"]]
    return ["%d. %s" % (n, ask) for n, ask in enumerate(asks, start=1)]


def proposal(case):
    """The first of the instructions' four proposals that holds. A rule that does not apply changes none."""
    marks = {m["standing"] for m in case["added_by_the_authority"]["rule_measures"]}
    for mark, said in (("cannot tell", CANNOT), ("not met", NOT_MET), ("missing", PROOF)):
        if mark in marks:
            return said
    return MET


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved. The
    applicant is named by the resident's id only."""
    worked = case["added_by_the_authority"]
    lines = ["%s from %s: a household of %s, applied %s, priority claimed %s; %s." % (
        case["id"], case["applicant_resident_id"], case["household"]["size"], worked["applied_written_out"],
        case["priority_claimed"], case["status"]), _sentence(worked["band_sentence"])]
    open_rules = [m for m in worked["rule_measures"] if m["standing"] not in ("met", "does not apply")]
    lines.append(" ".join("%s %s: %s" % (m["rule"], m["standing"], _sentence(m["sentence"])) for m in open_rules)
                 or "Every rule is met by the system's measure, or does not apply.")
    decides = {MET: "The housing officer decides whether the household joins the register, and in which band.",
               PROOF: "The applicant is asked for the proof; the housing officer decides once it is in.",
               NOT_MET: "The housing officer decides the application with the rule that is not met.",
               CANNOT: "The housing officer settles what the records cannot."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_housing_application_check: the application's id, which the tool puts in the path, then each
    field of the body by itself."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": check_rows(case), "questions_for_the_applicant": questions(case),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The housing system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. The application is unchanged and no one was accepted or "
        "refused." % draft["version"], "", HEADING, "", "| # | Rule | What the application shows | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_application_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    if body["questions_for_the_applicant"]:
        out += ["", "Proof to ask the applicant for"] + body["questions_for_the_applicant"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names HRA-4301"        prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
