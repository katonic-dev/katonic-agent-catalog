"""Prior Authorisation Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's revenue system already does the whole of this job's judging. One read of a prior authorisation
request measures each payer rule PR-1 to PR-9, one or more times, and gives each measure a standing (met, not met,
needed, not needed, satisfied, complete, incomplete, missing, pended, disagree, rules silent, recorded, does not apply)
with the system's own sentence, its source and its facts, each document the payer asks for with its kind and state, a
measure of its own for a patient the register flags, and the patient, the payer, the procedure and the clinic by name.
So code writes every row of the check, every line of the summary and the proposal from those fields, and there is no
model step: nothing is left for a reader to judge.

find_request_id(message)           the one prior authorisation request id in the message
checked_read(read, asked_for)      the read as a Python value, or a stop: the request asked for, with every part
save_body(read, asked_for)         the arguments of save_authorisation_check: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_authorisation_check returns and saved what save_authorisation_check returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

REQUEST_ID = r"\bPA-\d{4}\b"
AUTHOR = "Prior Authorisation Check (workflow form)"
NOTHING = "Nothing was checked or saved."
RULES = ("PR-1", "PR-2", "PR-3", "PR-4", "PR-5", "PR-6", "PR-7", "PR-8", "PR-9")
FLAG_RULE = "register flag"
CHECKS = {"PR-1": "Coverage on the planned date", "PR-2": "Whether authorisation is needed",
          "PR-3": "An earlier authorisation", "PR-4": "The documents the payer asks for",
          "PR-5": "The referral's procedure", "PR-6": "The authorised window", "PR-7": "The units against the limit",
          "PR-8": "A patient who pays for themselves", "PR-9": "A reply from the payer", FLAG_RULE: "Vulnerable patient"}
MARKS = ("met", "not met", "needed", "not needed", "satisfied", "complete", "incomplete", "missing", "pended", "disagree",
         "rules silent", "recorded", "does not apply")
SHOWN = ("not met", "incomplete", "missing", "pended", "disagree", "rules silent")
SILENT = "for the authorisation officer, the rules are silent"
DISAGREE = "for the authorisation officer, the records disagree"
NOT_NEEDED = "for the authorisation officer, not needed"
BACK = "back to the clinic for documents"
READY = "for the authorisation officer, ready to send"
FIRST = {SILENT: "the authorisation officer first decides how a request the payer's rules do not cover is dealt with",
         DISAGREE: "the authorisation officer first settles with the clinic which procedure the request is for",
         NOT_NEEDED: "",
         BACK: "the clinic first sends what is missing or what the payer asked for",
         READY: ""}
HEADING = "Draft prior authorisation check. For the authorisation officer. Not issued."
TABLE_HEAD = "| # | Check | What the records show | Rule | Source | Mark |"
READ_KEYS = ("id", "patient_id", "payer_id", "procedure_code", "units", "status", "added_by_the_organisation")
ADDED_KEYS = ("planned_on_written_out", "patient", "payer", "procedure", "clinic", "rule_measures")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_request_id(message):
    """The one prior authorisation request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one prior authorisation request by its id, for example PA-8101. It names "
                         "%s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read of the request as a Python value, or a stop: it must be the request asked for, hold every part the
    check is written from, measure each of PR-1 to PR-9 at least once with a standing of the closed list and a
    sentence, and give a measure of its own for the register's flag exactly when the patient carries one."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The prior authorisation request was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing or not added.get("patient") or not added.get("procedure") or not added.get("clinic"):
        raise SystemExit("The read of %s does not hold %s, so the check cannot be written from it. %s"
                         % (read["id"], ", ".join(missing) or "the patient, the procedure or the clinic", NOTHING))
    measures = added["rule_measures"] or []
    rules = [m.get("rule") for m in measures]
    if set(rules) - set(RULES) - {FLAG_RULE} or set(RULES) - set(rules):
        raise SystemExit("The read of %s does not measure each of PR-1 to PR-9. %s" % (read["id"], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")):
            raise SystemExit("The measure of %s on %s has no sentence or a standing outside the list. %s"
                             % (m.get("rule"), read["id"], NOTHING))
    flags = [m for m in measures if m["rule"] == FLAG_RULE]
    flagged = bool(added["patient"].get("flag_kind"))
    if len(flags) != (1 if flagged else 0) or any(m["standing"] != "recorded" for m in flags):
        raise SystemExit("The flag of %s in the register and the measure of the flag do not agree. %s" % (read["id"], NOTHING))
    if flags and rules.index(FLAG_RULE) != len(rules) - 1:
        raise SystemExit("The read of %s gives the measure of the flag before a payer rule. %s" % (read["id"], NOTHING))
    given = added.get("proposal_the_rules_give")
    if given and given != proposal_for(measures):
        raise SystemExit("The proposal the system gives for %s does not follow the standings it gives. %s" % (read["id"], NOTHING))
    return read


def proposal_for(measures):
    """The first proposal of the instructions' list that holds, from the standing of each measure. The flag's measure
    and a measure that does not apply change nothing."""
    by = {}
    for m in measures:
        if m["rule"] != FLAG_RULE:
            by.setdefault(m["rule"], set()).add(m["standing"])
    every = set().union(*by.values()) if by else set()
    if "rules silent" in every:
        return SILENT
    if "disagree" in every:
        return DISAGREE
    if "recorded" in by.get("PR-8", ()) or "not needed" in by.get("PR-2", ()) or "satisfied" in by.get("PR-3", ()):
        return NOT_NEEDED
    if ("not met" in by.get("PR-1", ()) or by.get("PR-4", set()) & {"incomplete", "missing"}
            or "not met" in by.get("PR-7", ()) or "pended" in by.get("PR-9", ())):
        return BACK
    return READY


def documents_words(measure):
    """Each document the payer asks for, as the system lists it: its name, its kind and its state."""
    docs = (measure.get("facts") or {}).get("documents") or []
    return "; ".join("%s, %s, %s" % (_plain(x.get("document")), _plain(x.get("kind")), _plain(x.get("state"))) for x in docs)


def row_of(m):
    """The row of one measure: the check in plain words, the system's sentence in full, the rule, the source and the
    system's standing. The documents row adds each document; the flag's row has no rule."""
    shown = _plain(m["sentence"])
    if m["rule"] == "PR-4" and documents_words(m):
        shown += " The documents asked: %s." % documents_words(m)
    return {"check": CHECKS[m["rule"]], "what_the_records_show": shown,
            "rule": "-" if m["rule"] == FLAG_RULE else m["rule"], "source": _plain(m.get("source")) or "-",
            "mark": m["standing"]}


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the request, what the records show, the flag where there is
    one, and what a person decides. No count of marks."""
    added = read["added_by_the_organisation"]
    patient, payer = added["patient"], added["payer"]
    lines = ["%s: %s %s; %s; %s, units asked: %s, planned %s; %s; status %s." % (
        read["id"], patient["id"], _plain(patient.get("name")),
        "%s %s" % (payer["id"], _plain(payer.get("name"))) if payer else "no coverage, the patient pays for themselves",
        _plain(added["procedure"].get("name") or read["procedure_code"]), read["units"], _plain(added["planned_on_written_out"]),
        _plain(added["clinic"].get("name") or added["clinic"].get("id")), _plain(read["status"]))]
    measures = [m for m in added["rule_measures"] if m["rule"] != FLAG_RULE]
    shown = [m for m in measures if m["standing"] in SHOWN]
    shown += [m for m in measures if (m["rule"], m["standing"]) in (("PR-8", "recorded"), ("PR-2", "not needed"),
                                                                    ("PR-3", "satisfied"))]
    lines.append(" ".join("%s %s: %s" % (m["rule"], m["standing"], _plain(m["sentence"])) for m in shown) if shown else
                 "Every rule is met by the system's measure where it applies, and every document asked for is complete.")
    if patient.get("flag_kind"):
        lines.append("%s %s carries the register's %s flag: \"%s\". The flag changes no mark and no proposal."
                     % (patient["id"], _plain(patient.get("name")), _plain(patient["flag_kind"]), _plain(patient.get("flag_reason"))))
    decide = "The authorisation officer decides whether a request goes to the payer"
    lines.append(decide + ("; %s." % FIRST[proposal] if FIRST[proposal] else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_authorisation_check: one row for each measure in the system's order, the flag's row last,
    the proposal, the summary and the author."""
    read = checked_read(read, asked_for)
    measures = read["added_by_the_organisation"]["rule_measures"]
    proposal = proposal_for(measures)
    return {"request_id": read["id"], "rows": [row_of(m) for m in measures], "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The revenue system did not say the check of %s was applied: %s. Read the checks saved on %s "
                         "before starting again." % (body["request_id"], said, body["request_id"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
        raise SystemExit("The draft the revenue system saved on %s is not the check that was built. Read the checks saved "
                         "on %s." % (body["request_id"], body["request_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the check is saved as a draft. The request is unchanged and nothing was sent."
                 % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s | %s |" % (n, row["check"], row["what_the_records_show"], row["rule"],
                                                         row["source"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
