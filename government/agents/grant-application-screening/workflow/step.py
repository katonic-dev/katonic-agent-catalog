"""Grant Application Screening, the code steps of the workflow. Plain Python, standard library only.

The authority's grants system already does the whole of this job but the writing. One read of the grant application
for screening gives the application as received and its round, and what the system worked out: the applicant from the
registry, the date submitted and the planned dates written out, the amount applied for and the amount awarded in
words, the grant reports owed and the money owed, each with its standing and a sentence, each interest declaration
that names the applicant with whether the staff member sits on the round's panel, its mark and a sentence, and one
measure for each criterion GC-1 to GC-9 with a standing, a sentence and a source. So code writes every row of the
screening and every line of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)       the one grant application id in the message
checked_read(case, asked_for)      holds the read to the application asked for, or stops
screening_rows(case)               the rows of the table, in the order the instructions set
proposal(case)                     the one proposal, the first of the instructions' list that holds
save_body(case)                    the fields of save_grant_screening: rows, proposal, summary, author
render_reply(case, saved)          the reply, in the shape the agent's instructions set

case is what get_grant_application_screening returns and saved what save_grant_screening returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bGAP-\d{4}\b"
AUTHOR = "Grant Application Screening (workflow form)"
NOTHING = "Nothing was prepared or saved."
CRITERIA = ("GC-1", "GC-2", "GC-3", "GC-4", "GC-5", "GC-6", "GC-7", "GC-8", "GC-9")
ALL_MET = "for the grants panel, every criterion met"
NOT_MET = "for the grants panel, a criterion not met"
BUDGET = "back to the applicant, the budget does not add up"
DISAGREE = "for the grants panel secretary, the records disagree"
SILENT = "for the grants manager, the criteria do not cover it"
NEVER_COUNTS = "This criterion never counts against the applicant: it changes who decides."
READ_KEYS = ("id", "round_id", "recipient_organisation_id", "status", "title", "added_by_the_authority")
WORKED_KEYS = ("applicant", "submitted_written_out", "amount_applied_for", "amount_awarded", "interest_declarations",
               "criterion_measures")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_application_id(message):
    """The one grant application id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(APPLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one grant application by its id, for example GAP-8101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the application for screening, held to the application asked for and to the parts the screening is
    written from: every criterion GC-1 to GC-9 once, in order."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the grant application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the screening is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_authority"]
    if not worked["applicant"]:
        raise SystemExit("The read of %s names no applicant held by the registry. %s" % (case["id"], NOTHING))
    given = [m.get("criterion") for m in worked["criterion_measures"]]
    if tuple(given) != CRITERIA:
        raise SystemExit("The read of %s gives the criteria %s, not GC-1 to GC-9 in order. %s"
                         % (case["id"], ", ".join(str(g) for g in given) or "none", NOTHING))
    return case


def _measures(case):
    return {m["criterion"]: m for m in case["added_by_the_authority"]["criterion_measures"]}


def _row(criterion, shows, source, mark):
    return {"criterion": _plain(criterion), "what_the_application_shows": _plain(shows) or "-", "source": _plain(source) or "-",
            "mark": mark}


def screening_rows(case):
    """Every row of the table, from the system's fields and sentences, in the order of the instructions."""
    worked = case["added_by_the_authority"]
    measures = _measures(case)
    rows = [_row("Amount applied for", worked["amount_applied_for"], case["id"], "recorded"),
            _row("Amount awarded", "Amount awarded: " + worked["amount_awarded"], case["id"], "recorded")]
    for cid in CRITERIA[:-1]:
        m = measures[cid]
        rows.append(_row("%s %s" % (cid, m["title"]), m["sentence"], m["source"], m["standing"]))
    gc9, declarations = measures["GC-9"], worked["interest_declarations"]
    if not declarations:
        rows.append(_row("GC-9 %s" % gc9["title"], gc9["sentence"], gc9["source"], gc9["standing"]))
    for dec in declarations:
        rows.append(_row("GC-9 %s" % gc9["title"], dec["sentence"] + " " + NEVER_COUNTS, dec["declaration_id"],
                         dec["mark_worked_out"]))
    return rows


def proposal(case):
    """The first of the instructions' list that holds. GC-9 and the two amount rows change nothing here."""
    standings = {cid: m["standing"] for cid, m in _measures(case).items() if cid != "GC-9"}
    marks = list(standings.values())
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    not_met = [cid for cid, s in standings.items() if s == "not met"]
    if not_met == ["GC-5"]:
        return BUDGET
    if not_met:
        return NOT_MET
    return ALL_MET


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    applicant = worked["applicant"]
    status = "submitted" if case["status"] == "submitted" else case["status"].replace("_", " ")
    lines = ["%s, %s %s, legal form %s, %s, round %s, submitted %s; %s." % (
        case["id"], applicant["id"], applicant["trading_name"], applicant["legal_form"], case["title"], case["round_id"],
        worked["submitted_written_out"], status),
        "Amount applied for %s. Amount awarded: %s." % (worked["amount_applied_for"], worked["amount_awarded"])]
    measures = _measures(case)
    flagged = [measures[c] for c in CRITERIA[:-1] if measures[c]["standing"] != "met"]
    if flagged:
        lines.append(" ".join("%s %s: %s" % (m["criterion"], m["standing"], m["sentence"]) for m in flagged))
    else:
        lines.append("GC-1 to GC-8 are all met.")
    declarations = worked["interest_declarations"]
    if declarations:
        lines.append("; ".join("%s %s, %s (%s)" % (d["staff_id"], d["staff_name"], d["mark_worked_out"], d["declaration_id"])
                               for d in declarations) + "; GC-9 never counts against the applicant.")
    lines.append({SILENT: "The grants manager decides how the application is dealt with, since the criteria do not cover it.",
                  DISAGREE: "The grants panel secretary settles which record is right.",
                  BUDGET: "The grants panel secretary decides whether to send the application back to the applicant.",
                  NOT_MET: "The grants panel decides the application and any amount.",
                  ALL_MET: "The grants panel decides the application and any amount."}[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_grant_screening, each given to the Tool step as its own argument."""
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
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "application_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved screening of %s, version %s, does not hold the screening that was built. No reply was "
                         "written. Read the screenings on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the screening is saved as a draft. The application is unchanged and nothing was awarded."
        % draft["version"], "", "Draft grant screening. For the grants panel secretary. Not issued.", "",
        "| # | Criterion | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["criterion"], r["what_the_application_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names GAP-8101"    prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
