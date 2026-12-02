"""Benefit Eligibility Assessment, the code steps of the workflow. Plain Python, standard library only.

The authority's benefits system already does the whole of this job but the writing. One read of an application for
assessment gives every eligibility rule EL-1 to EL-9 measured, each with its standing, its source and the system's
sentence with the amounts, months, days and dates, the household members with the registry's vulnerability flag, the
evidence still needed, the amount applied for and the decision date. So code writes every row, every question for the
applicant and every line of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)        the one assistance application id in the message
checked_read(case, asked_for)       holds the read to the application asked for, or stops
assessment_rows(case)               the rows of the table, in the order the instructions set
questions(case)                     the numbered questions for the applicant, from the system's list of evidence needed
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_eligibility_assessment
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_assistance_assessment returns and saved what save_eligibility_assessment returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bHAA-\d{4}\b"
PREMISES_ID = r"\s*\(PRM-\d+\)"
AUTHOR = "Benefit Eligibility Assessment (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft eligibility assessment. For the benefits officer. Not issued."
MET = "for the benefits officer, the rules are met"
EVIDENCE = "back to the applicant for evidence"
NOT_MET = "for the benefits officer, a rule is not met"
DISAGREE = "for the benefits officer, the records disagree"
SILENT = "for the team leader, the rules do not cover it"
STANDINGS = ("met", "not met", "missing", "disagree", "rules silent", "does not apply")
READ_KEYS = ("id", "status", "applicant_resident_id", "household", "reason", "added_by_the_authority")
WORKED_KEYS = ("applied_written_out", "kind_in_words", "household_members", "vulnerable_members", "amount_applied_for", "amount_awarded",
               "rule_measures", "evidence_needed", "evidence_needed_sentence", "decision_due_written_out")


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
        raise SystemExit("The message must name one assistance application by its id, for example HAA-7101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the application for assessment, held to the application asked for and to the parts the assessment
    is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the assistance application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the assessment is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    odd = [r.get("rule") for r in worked["rule_measures"] if r.get("standing") not in STANDINGS]
    if not worked["rule_measures"] or odd:
        raise SystemExit("The read of %s gives no rule, or a rule with a standing the assessment does not know: %s. %s"
                         % (case["id"], ", ".join(map(str, odd)) or "none", NOTHING))
    return case


def _flagged(case):
    """Each household member the registry flags as vulnerable, with the system's sentence for that member."""
    worked = case["added_by_the_authority"]
    flagged = {m["resident_id"] for m in worked["vulnerable_members"]}
    return [m for m in worked.get("household_members") or [] if m.get("resident_id") in flagged and m.get("vulnerability")]


def _row(rule, shows, source, mark):
    return {"rule": _plain(rule), "what_the_application_shows": _cell(shows), "source": _cell(source), "mark": mark}


def assessment_rows(case):
    """Every row of the table, from the system's fields and sentences, in the order of the instructions."""
    worked = case["added_by_the_authority"]
    rows = [_row("Amount applied for", "%s, %s, %s. Amount awarded: %s." % (
        worked["amount_applied_for"], worked["kind_in_words"], case["reason"], worked["amount_awarded"]), case["id"], "recorded")]
    for member in _flagged(case):
        rows.append(_row("Vulnerable household member", member["vulnerability_sentence"], member["resident_id"], "recorded"))
    for measure in worked["rule_measures"]:
        rows.append(_row("%s %s" % (measure["rule"], measure["title"]), _sentence(measure["sentence"]), measure.get("source"),
                         measure["standing"]))
    return rows


def questions(case):
    """One numbered question for each item of evidence the system lists, in the system's words with the address in
    words and no premises id; and one for each rule marked missing where the system lists no evidence."""
    worked = case["added_by_the_authority"]
    asks = ["Please send %s." % re.sub(PREMISES_ID, "", _plain(item)).rstrip(".") for item in worked["evidence_needed"]]
    if not asks:
        asks = ["Please send what %s needs: %s" % (m["rule"], re.sub(PREMISES_ID, "", _sentence(m["sentence"])))
                for m in worked["rule_measures"] if m["standing"] == "missing"]
    return ["%d. %s" % (n, ask) for n, ask in enumerate(asks, start=1)]


def proposal(case):
    """The first of the instructions' five proposals that holds. A row marked does not apply or recorded changes none."""
    marks = {m["standing"] for m in case["added_by_the_authority"]["rule_measures"]}
    for mark, said in (("rules silent", SILENT), ("disagree", DISAGREE), ("missing", EVIDENCE), ("not met", NOT_MET)):
        if mark in marks:
            return said
    return MET


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved.
    The applicant is named by the resident's id only."""
    worked = case["added_by_the_authority"]
    size = case["household"].get("size") or len(case["household"].get("members") or [])
    lines = ["%s from %s: %s, %s, applied %s, a household of %s; %s." % (
        case["id"], case["applicant_resident_id"], worked["kind_in_words"], case["reason"], worked["applied_written_out"],
        size, case["status"]),
        "Amount applied for: %s. Amount awarded: %s." % (worked["amount_applied_for"], worked["amount_awarded"])]
    open_rules = [m for m in worked["rule_measures"] if m["standing"] not in ("met", "does not apply")]
    shows = ["%s %s: %s" % (m["rule"], m["standing"], _sentence(m["sentence"])) for m in open_rules] or [
        "Every rule is met by the system's measure."]
    lines.append(" ".join(shows + ["The decision is due by %s." % worked["decision_due_written_out"]]))
    if worked["vulnerable_members"]:
        lines.append(" ".join(_sentence(m["vulnerability_sentence"]) for m in _flagged(case)))
    decides = {MET: "The benefits officer decides the application and any amount.",
               EVIDENCE: "The applicant is asked for the evidence; the benefits officer decides once it is in.",
               NOT_MET: "The benefits officer decides the application with the rule that is not met.",
               DISAGREE: "The benefits officer settles which record is right; neither is chosen.",
               SILENT: "The team leader decides how a case the rules do not cover is handled."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_eligibility_assessment: the application's id, which the tool puts in the path, then each
    field of the body by itself."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": assessment_rows(case), "questions_for_the_applicant": questions(case),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The benefits system did not say that the assessment of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved assessment of %s, version %s, does not hold the assessment that was built. No reply was "
                         "written. Read the assessments on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the assessment is saved as a draft. The application is unchanged and nothing was awarded." % draft["version"],
        "", HEADING, "", "| # | Rule | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_application_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    if body["questions_for_the_applicant"]:
        out += ["", "Questions for the applicant"] + body["questions_for_the_applicant"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names HAA-7101"        prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
