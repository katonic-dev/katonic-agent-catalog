"""Business Licence Application Check, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of a licence application
for checking gives every licence rule LR-1 to LR-9 measured, each with its standing (met, not met, disagree, rules
silent), its source and the system's sentence with its figures, dates and ids, and the premises with the system's
sentence. So code writes every row and every line of the summary from those fields and sentences, and the workflow has
no model step.

find_application_id(message)        the one licence application id in the message
checked_read(case, asked_for)       holds the read to the application asked for, or stops
check_rows(case)                    the rows of the table, one for each rule in the system's order
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_licence_application_check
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
HEADING = "Draft licence application check. For the licensing officer. Not issued."
ALL_MET = "for the licensing officer to decide, every rule met"
NOT_MET = "for the licensing officer to decide, a rule not met"
DOCUMENTS = "back to the applicant for documents"
DISAGREE = "for the licensing officer, the records disagree"
SILENT = "for the licensing manager, the rules do not cover it"
STANDINGS = ("met", "not met", "disagree", "rules silent")
READ_KEYS = ("id", "status", "business_id", "applicant_resident_id", "licence_kind", "activity", "premises_described",
             "floor_area_sqm", "fee_paid_usd", "added_by_the_authority")
WORKED_KEYS = ("submitted_written_out", "business", "owner", "premises_sentence", "rule_measures")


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
        raise SystemExit("The message must name one licence application by its id, for example LAP-5101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the licence application for checking, held to the application asked for and to the parts the check
    is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the licence application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    odd = [r.get("rule") for r in worked["rule_measures"] if r.get("standing") not in STANDINGS]
    if not worked["rule_measures"] or odd:
        raise SystemExit("The read of %s gives no rule, or a rule with a standing the check does not know: %s. %s"
                         % (case["id"], ", ".join(map(str, odd)) or "none", NOTHING))
    return case


def _row(rule, shows, source, mark):
    return {"rule": _plain(rule), "what_the_application_shows": _cell(shows), "source": _cell(source), "mark": mark}


def check_rows(case):
    """One row for each rule, in the system's order, from the system's standing, source and sentence."""
    return [_row("%s %s" % (m["rule"], m["title"]), _sentence(m["sentence"]), m.get("source"), m["standing"])
            for m in case["added_by_the_authority"]["rule_measures"]]


def proposal(case):
    """The first of the instructions' five proposals that holds."""
    measures = case["added_by_the_authority"]["rule_measures"]
    marks = [m["standing"] for m in measures]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    not_met = [m["rule"] for m in measures if m["standing"] == "not met"]
    if not_met == ["LR-1"]:
        return DOCUMENTS
    return NOT_MET if not_met else ALL_MET


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    business, owner = worked["business"], worked["owner"] or {}
    lines = ["%s: %s %s, applicant %s %s, %s for %s, submitted %s; %s." % (
        case["id"], business["id"], business["trading_name"], case["applicant_resident_id"], owner.get("name", ""),
        case["licence_kind"], case["activity"], worked["submitted_written_out"], case["status"])]
    premises = _sentence(worked["premises_sentence"])
    if not case.get("premises_id") and case.get("premises_described"):
        premises += " The applicant means to trade at %s." % _plain(case["premises_described"])
    if case["floor_area_sqm"]:
        area = "The application form gives %s square metres" % case["floor_area_sqm"]
    else:
        area = "The application form gives no floor area"
    lines.append("%s %s; the fee paid is USD %s." % (premises, area, case["fee_paid_usd"]))
    open_rules = [m for m in worked["rule_measures"] if m["standing"] != "met"]
    lines.append(" ".join("%s %s: %s" % (m["rule"], m["standing"], _sentence(m["sentence"])) for m in open_rules)
                 or "Every rule is met by the system's measure.")
    decides = {ALL_MET: "The licensing officer decides on the application.",
               NOT_MET: "The licensing officer decides on the application with the rules that are not met.",
               DOCUMENTS: "The applicant is asked for the documents; the licensing officer decides once they are in.",
               DISAGREE: "The licensing officer settles which record is right; neither is chosen.",
               SILENT: "The licensing manager decides how an application the rules do not cover is handled."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_licence_application_check: the application's id, which the tool puts in the path, then each
    field of the body by itself."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. The application is unchanged." % draft["version"],
        "", HEADING, "", "| # | Rule | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_application_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names LAP-5101"        prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
