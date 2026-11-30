"""Business Licence Application Check, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of the licence
application with every rule measured gives the application as received, with its documents, floor area and fee, and
what the system worked out: the business, its owner and its premises from the registry with a sentence on the premises,
each document in date or not, the money owed, the owner's licences, the inspections of the premises, and one measure for
each rule LR-1 to LR-9 with its title, standing, sentence and source. So code writes every row of the check and every
line of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)        the one licence application id in the message
checked_read(case, asked_for)       holds the read to the application asked for, or stops
check_rows(case)                    the rows of the table, LR-1 to LR-9 in order
proposal(case)                      the one proposal, the first of the instructions' list that holds
save_body(case)                     the fields of save_licence_application_check: rows, proposal, summary, author
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_licence_application_check returns and saved what save_licence_application_check returns. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bLAP-\d{4}\b"
AUTHOR = "Business Licence Application Check (workflow form)"
NOTHING = "Nothing was prepared or saved."
SILENT = "for the licensing manager, the rules do not cover it"
DISAGREE = "for the licensing officer, the records disagree"
DOCUMENTS = "back to the applicant for documents"
NOT_MET = "for the licensing officer to decide, a rule not met"
ALL_MET = "for the licensing officer to decide, every rule met"
MARKS = ("met", "not met", "disagree", "rules silent")
RULES = ("LR-1", "LR-2", "LR-3", "LR-4", "LR-5", "LR-6", "LR-7", "LR-8", "LR-9")
READ_KEYS = ("id", "status", "business_id", "applicant_resident_id", "licence_kind", "activity", "premises_id",
             "premises_described", "floor_area_sqm", "fee_paid_usd", "added_by_the_authority")
WORKED_KEYS = ("submitted_written_out", "business", "owner", "premises_sentence", "rule_measures")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_application_id(message):
    """The one licence application id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(APPLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one licence application by its id, for example LAP-5101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the application, held to the application asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the licence application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_authority"]["rule_measures"]
    if tuple(m.get("rule") for m in measures) != RULES:
        raise SystemExit("The read of %s does not measure the rules LR-1 to LR-9 once each, in order. %s" % (case["id"], NOTHING))
    if any(m.get("standing") not in MARKS for m in measures):
        raise SystemExit("The read of %s gives a rule without one of the standings %s. %s" % (case["id"], ", ".join(MARKS), NOTHING))
    return case


def check_rows(case):
    """One row for each rule, LR-1 to LR-9 in order: the rule's id and title, the system's sentence, source and standing."""
    return [{"rule": _plain("%s %s" % (m["rule"], m["title"])), "what_the_application_shows": _plain(m["sentence"]) or "-",
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in case["added_by_the_authority"]["rule_measures"]]


def proposal(case):
    """The first of the instructions' list that holds."""
    standing = {m["rule"]: m["standing"] for m in case["added_by_the_authority"]["rule_measures"]}
    marks = list(standing.values())
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    not_met = [rule for rule, mark in standing.items() if mark == "not met"]
    if not_met == ["LR-1"]:
        return DOCUMENTS
    if not_met:
        return NOT_MET
    return ALL_MET


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    applicant = case["applicant_resident_id"]
    owner = worked["owner"] or {}
    named = "%s %s" % (applicant, owner["name"]) if owner.get("id") == applicant else applicant
    lines = ["%s, %s %s, applicant %s, a %s for a %s, submitted %s, %s." % (
        case["id"], worked["business"]["id"], worked["business"]["trading_name"], named, case["licence_kind"],
        case["activity"], worked["submitted_written_out"], case["status"])]
    if case["premises_id"]:
        premises = worked["premises_sentence"]
    else:
        premises = "The registry holds no premises; the applicant means to trade at %s." % (case["premises_described"] or "no place given")
    area = ("The application form gives %s square metres" % case["floor_area_sqm"] if case["floor_area_sqm"] is not None
            else "The application form gives no floor area")
    lines.append("%s %s; fee paid USD %s." % (premises, area, "{:,}".format(case["fee_paid_usd"]) if case["fee_paid_usd"] is not None else "none"))
    open_rules = [m for m in worked["rule_measures"] if m["standing"] != "met"]
    lines.append(" ".join("%s %s: %s" % (m["rule"], m["standing"], m["sentence"]) for m in open_rules) or "Every rule is met.")
    lines.append({SILENT: "The licensing manager decides how the application is dealt with, where the rules do not cover it.",
                  DISAGREE: "The licensing officer settles with the applicant which record holds, and decides on the application.",
                  DOCUMENTS: "The licensing officer decides whether to ask the applicant for the documents.",
                  NOT_MET: "The licensing officer decides on the application.",
                  ALL_MET: "The licensing officer decides on the application."}[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_licence_application_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "application_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. The application is unchanged." % draft["version"],
        "", "Draft licence application check. For the licensing officer. Not issued.", "",
        "| # | Rule | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_application_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names LAP-5101"    prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
