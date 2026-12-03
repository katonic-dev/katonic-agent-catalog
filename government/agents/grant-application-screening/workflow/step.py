"""Grant Application Screening, the code steps of the workflow. Plain Python, standard library only.

The authority's grants system already does the whole of this job but the writing. One read of a grant application for
screening gives every fund criterion GC-1 to GC-9 measured, each with its standing, its source and the system's
sentence with its amounts, percentages, days, dates and ids, the amount applied for and the words on the amount
awarded, and each staff member's declared interest with the system's mark and sentence. So code writes every row and
every line of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)        the one grant application id in the message
checked_read(case, asked_for)       holds the read to the application asked for, or stops
screening_rows(case)                the rows of the table, in the order the instructions set
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_grant_screening
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_grant_application_screening returns and saved what save_grant_screening returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bGAP-\d{4}\b"
AUTHOR = "Grant Application Screening (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft grant screening. For the grants panel secretary. Not issued."
ALL_MET = "for the grants panel, every criterion met"
NOT_MET = "for the grants panel, a criterion not met"
BUDGET = "back to the applicant, the budget does not add up"
DISAGREE = "for the grants panel secretary, the records disagree"
SILENT = "for the grants manager, the criteria do not cover it"
NEVER_COUNTS = "This criterion never counts against the applicant: it changes who decides."
STANDINGS = ("met", "not met", "disagree", "rules silent", "keep off the panel", "recorded")
READ_KEYS = ("id", "status", "round_id", "title", "recipient_organisation_id", "added_by_the_authority")
WORKED_KEYS = ("applicant", "submitted_written_out", "amount_applied_for", "amount_awarded", "interest_declarations",
               "criterion_measures")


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
        raise SystemExit("The message must name one grant application by its id, for example GAP-8101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the grant application for screening, held to the application asked for and to the parts the
    screening is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the grant application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the screening is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    odd = [r.get("criterion") for r in worked["criterion_measures"] if r.get("standing") not in STANDINGS]
    if not worked["criterion_measures"] or odd:
        raise SystemExit("The read of %s gives no criterion, or a criterion with a standing the screening does not know: %s. %s"
                         % (case["id"], ", ".join(map(str, odd)) or "none", NOTHING))
    return case


def _row(criterion, shows, source, mark):
    return {"criterion": _plain(criterion), "what_the_application_shows": _cell(shows), "source": _cell(source), "mark": mark}


def screening_rows(case):
    """The two amount rows, GC-1 to GC-8 in the system's order, then GC-9: one row, or one row for each declaration."""
    worked = case["added_by_the_authority"]
    rows = [_row("Amount applied for", worked["amount_applied_for"], case["id"], "recorded"),
            _row("Amount awarded", "Amount awarded: %s." % worked["amount_awarded"], case["id"], "recorded")]
    for m in worked["criterion_measures"]:
        if m["criterion"] != "GC-9":
            rows.append(_row("%s %s" % (m["criterion"], m["title"]), _sentence(m["sentence"]), m.get("source"), m["standing"]))
            continue
        declarations = worked["interest_declarations"]
        if not declarations:
            rows.append(_row("%s %s" % (m["criterion"], m["title"]), _sentence(m["sentence"]), m.get("source"), "met"))
        for d in declarations:
            rows.append(_row("GC-9 Declared interests", "%s %s" % (_sentence(d["sentence"]), NEVER_COUNTS), d["declaration_id"],
                             d["mark_worked_out"]))
    return rows


def proposal(case):
    """The first of the instructions' five proposals that holds. GC-9 and the two amount rows change none."""
    measures = [m for m in case["added_by_the_authority"]["criterion_measures"] if m["criterion"] != "GC-9"]
    marks = [m["standing"] for m in measures]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    not_met = [m["criterion"] for m in measures if m["standing"] == "not met"]
    if not_met == ["GC-5"]:
        return BUDGET
    return NOT_MET if not_met else ALL_MET


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved.
    The applicant is named by its business id and trading name, and no owner of it by name."""
    worked = case["added_by_the_authority"]
    applicant = worked["applicant"]
    lines = ["%s from %s %s, %s: %s, round %s, submitted %s; %s." % (
        case["id"], applicant["id"], applicant["trading_name"], applicant.get("legal_form", ""), _plain(case["title"]),
        case["round_id"], worked["submitted_written_out"], case["status"]),
        "Amount applied for: %s. Amount awarded: %s." % (worked["amount_applied_for"], worked["amount_awarded"])]
    open_rows = [m for m in worked["criterion_measures"] if m["criterion"] != "GC-9" and m["standing"] != "met"]
    lines.append(" ".join("%s %s: %s" % (m["criterion"], m["standing"], _sentence(m["sentence"])) for m in open_rows)
                 or "GC-1 to GC-8 are all met by the system's measure.")
    if worked["interest_declarations"]:
        lines.append("Declared interests: %s. GC-9 never counts against the applicant." % "; ".join(
            "%s %s, %s" % (d["staff_id"], d["staff_name"], d["mark_worked_out"]) for d in worked["interest_declarations"]))
    decides = {ALL_MET: "The grants panel decides the application and any amount.",
               NOT_MET: "The grants panel decides the application with the criteria that are not met.",
               BUDGET: "The applicant is asked for a budget that adds up; the grants panel decides once it is in.",
               DISAGREE: "The grants panel secretary settles which record is right; neither is chosen.",
               SILENT: "The grants manager decides how an application the criteria do not cover is handled."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_grant_screening: the application's id, which the tool puts in the path, then each field of
    the body by itself."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": screening_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The grants system did not say that the screening of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved screening of %s, version %s, does not hold the screening that was built. No reply was "
                         "written. Read the screenings on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the screening is saved as a draft. The application is unchanged and nothing was awarded." % draft["version"],
        "", HEADING, "", "| # | Criterion | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["criterion"], r["what_the_application_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names GAP-8101"        prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
