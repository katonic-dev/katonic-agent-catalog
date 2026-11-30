"""Benefit Eligibility Assessment, the code steps of the workflow. Plain Python, standard library only.

The authority's benefits system already does the whole of this job but the writing. One read of the application for
assessment gives the application as received and what the system worked out: the applicant from the registry, each
household member with any vulnerability flag and the registry's sentence, the assistance already paid, each evidence's
age, the amount applied for and the amount awarded, one measure for each rule EL-1 to EL-9 with a standing, a sentence
and a source, the evidence needed and the decision due date. So code writes every row, every question for the
applicant and every line of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)   the one assistance application id in the message
checked_read(case, asked_for)  holds the read to the application asked for, or stops
assessment_rows(case)          the rows of the table, in the order the instructions set
questions(case)                the numbered questions for the applicant, or none
proposal(case)                 the one proposal, the first of the instructions' list that holds
save_body(case)                the fields of save_eligibility_assessment: rows, questions, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_assistance_assessment returns and saved what save_eligibility_assessment returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bHAA-\d{4}\b"
AUTHOR = "Benefit Eligibility Assessment (workflow form)"
NOTHING = "Nothing was prepared or saved."
RULES = ("EL-1", "EL-2", "EL-3", "EL-4", "EL-5", "EL-6", "EL-7", "EL-8", "EL-9")
STANDINGS = ("met", "not met", "missing", "disagree", "rules silent", "does not apply")
SILENT = "for the team leader, the rules do not cover it"
DISAGREE = "for the benefits officer, the records disagree"
MISSING = "back to the applicant for evidence"
NOT_MET = "for the benefits officer, a rule is not met"
MET = "for the benefits officer, the rules are met"
READ_KEYS = ("id", "status", "applicant_resident_id", "household", "kind", "reason", "added_by_the_authority")
WORKED_KEYS = ("applied_written_out", "kind_in_words", "household_members", "vulnerable_members", "amount_applied_for",
               "amount_awarded", "rule_measures", "evidence_needed", "decision_due_written_out")
PREMISES_ID = r"\s*\(PRM-\d{4}\)"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_application_id(message):
    """The one assistance application id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(APPLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one assistance application by its id, for example HAA-7101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the application for assessment, held to the application asked for, to the parts the assessment is
    written from, and to one measure for each rule EL-1 to EL-9 in order, each with a standing the marks allow."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the assistance application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the assessment is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_authority"]["rule_measures"]
    if tuple(m.get("rule") for m in measures) != RULES:
        raise SystemExit("The read of %s does not measure the rules EL-1 to EL-9 in order. %s" % (case["id"], NOTHING))
    odd = [m["rule"] for m in measures if m.get("standing") not in STANDINGS or not m.get("sentence")]
    if odd:
        raise SystemExit("The read of %s gives no standing of the six, or no sentence, for %s. %s" % (case["id"], ", ".join(odd), NOTHING))
    return case


def _measures(case):
    return case["added_by_the_authority"]["rule_measures"]


def _flagged(case):
    """Each household member the registry flags as vulnerable, with the system's sentence for that member."""
    return [m for m in case["added_by_the_authority"]["household_members"] if m.get("vulnerability")]


def _row(rule, shows, source, mark):
    return {"rule": _plain(rule), "what_the_application_shows": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def proposal(case):
    """The first of the instructions' list that holds. A row marked does not apply or recorded changes nothing here."""
    standings = [m["standing"] for m in _measures(case)]
    for standing, words in (("rules silent", SILENT), ("disagree", DISAGREE), ("missing", MISSING), ("not met", NOT_MET)):
        if standing in standings:
            return words
    return MET


def assessment_rows(case):
    """Every row of the table, from the system's fields and sentences: the amount, each vulnerable member, each rule."""
    worked = case["added_by_the_authority"]
    rows = [_row("Amount applied for", "%s applied for %s, %s; Amount awarded: %s" % (
        worked["amount_applied_for"], worked["kind_in_words"], case["reason"], worked["amount_awarded"]), case["id"], "recorded")]
    for member in _flagged(case):
        rows.append(_row("Vulnerable household member", member["vulnerability_sentence"], member["resident_id"], "recorded"))
    for m in _measures(case):
        rows.append(_row("%s %s" % (m["rule"], m.get("title") or ""), m["sentence"], m.get("source") or "-", m["standing"]))
    return rows


def questions(case):
    """One numbered question for each item of evidence the system lists as needed, then one for each other rule marked
    missing. A question carries the address in words and no premises id."""
    out = ["Please send %s." % re.sub(PREMISES_ID, "", item) for item in case["added_by_the_authority"]["evidence_needed"]]
    covered = {"EL-6", "EL-7"} if out else set()
    for m in _measures(case):
        if m["standing"] == "missing" and m["rule"] not in covered:
            out.append("Please send what this says is not held: %s" % re.sub(PREMISES_ID, "", m["sentence"]))
    return ["%d. %s" % (n, _plain(q)) for n, q in enumerate(out, start=1)]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    lines = ["%s, %s, %s, %s, applied %s, a household of %s, %s." % (
        case["id"], case["applicant_resident_id"], worked["kind_in_words"], case["reason"], worked["applied_written_out"],
        case["household"]["size"], case["status"]),
        "Amount applied for %s. Amount awarded: %s." % (worked["amount_applied_for"], worked["amount_awarded"])]
    open_points = [m for m in _measures(case) if m["standing"] not in ("met", "does not apply")]
    found = "; ".join("%s %s: %s" % (m["rule"], m["standing"], m["sentence"].rstrip(".")) for m in open_points)
    lines.append((found + "." if found else "Every rule that applies is met.") +
                 " The decision is due by %s." % worked["decision_due_written_out"])
    flagged = _flagged(case)
    if flagged:
        lines.append(" ".join(m["vulnerability_sentence"] for m in flagged))
    lines.append({SILENT: "The team leader decides how the application is dealt with, as the rules give no cap for the kind of help.",
                  DISAGREE: "The benefits officer settles which record holds and decides the application and any amount.",
                  MISSING: "The benefits officer decides whether to ask the applicant for the evidence, and later the application and any amount.",
                  NOT_MET: "The benefits officer decides the application and any amount.",
                  MET: "The benefits officer decides the application and any amount."}[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_eligibility_assessment, each given to the Tool step as its own argument."""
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
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "application_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved assessment of %s, version %s, does not hold the assessment that was built. No reply was "
                         "written. Read the assessments on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the assessment is saved as a draft. The application is unchanged and nothing was awarded."
        % draft["version"], "", "Draft eligibility assessment. For the benefits officer. Not issued.", "",
        "| # | Rule | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_application_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    if body["questions_for_the_applicant"]:
        out += ["", "Questions for the applicant"] + body["questions_for_the_applicant"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names HAA-7101"    prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
