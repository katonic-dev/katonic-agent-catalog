"""Credentialing and Privileges Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's quality system already does the whole of this job's judging. One read of the credentialing file
gives one measure for each requirement, in order, the first giving the privileges asked and the request, each with the
requirement, the rule, a standing (met, not met, missing, within 90 days, recorded, not a privilege, does not apply,
disagree, rules silent), the system's own sentence and its source, and it gives the practitioner from the register,
the items within 90 days and the proposal the rules give. So code writes every row of the check, every line of the
summary and the proposal from those fields, and there is no model step: nothing is left for a reader to judge.

find_file_id(message)              the one credentialing file id in the message
checked_read(read, asked_for)      the read as a Python value, or a stop: the file asked for, with every part
save_body(read, asked_for)         the arguments of save_credentialing_check: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_credentialing_check returns and saved what save_credentialing_check returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

FILE_ID = r"\bCRD-\d{4}\b"
AUTHOR = "Credentialing and Privileges Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("met", "not met", "missing", "within 90 days", "recorded", "not a privilege", "does not apply", "disagree",
         "rules silent")
RULES = ("-", "CP-1", "CP-2", "CP-3", "CP-5", "CP-6", "CP-7", "CP-8")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SILENT = "for the medical staffing officer, the rules are silent"
DISAGREE = "for the medical staffing officer, the records disagree"
NOT_MET = "for the credentials committee, a requirement not met"
SEND = "back to the practitioner, documents to send"
MET_ALL = "for the credentials committee, every requirement met"
FIRST = {SILENT: "the medical staffing officer first decides how a case the rules do not cover goes on",
         DISAGREE: "the medical staffing officer first settles the records that disagree",
         NOT_MET: "",
         SEND: "the medical staffing officer first asks the practitioner for the documents to send",
         MET_ALL: ""}
HEADING = "Draft credentialing check. For the medical staffing officer. Not issued."
TABLE_HEAD = "| # | Requirement | What the file shows | Rule | Source | Mark |"
READ_KEYS = ("id", "practitioner_id", "request", "privileges_asked", "received_on", "state", "added_by_the_organisation")
ADDED_KEYS = ("practitioner", "window_of_90_days_ends", "requirement_measures", "within_90_days", "proposal_the_rules_give")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_file_id(message):
    """The one credentialing file id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(FILE_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one credentialing file by its id, for example CRD-9301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def written(iso):
    """A date the system gives as 2026-11-22 written as the system's sentences write a date: 22 Nov 2026. Only the
    received day comes as such a date; the read gives every other date written out."""
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    if not found or not 1 <= int(found.group(2)) <= 12:
        return _plain(iso) or "not recorded"
    return "%d %s %s" % (int(found.group(3)), MONTHS[int(found.group(2)) - 1], found.group(1))


def proposal_for(measures):
    """The first proposal of the instructions' list that holds, from the rule and the standing of each row. A row
    within 90 days changes nothing."""
    marks = {m["standing"] for m in measures}
    against = {m["rule"] for m in measures if m["standing"] in ("not met", "missing")}
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if against & {"CP-1", "CP-5", "CP-7"}:
        return NOT_MET
    if against & {"CP-2", "CP-3", "CP-8"}:
        return SEND
    return MET_ALL


def checked_read(read, asked_for=""):
    """The read of the credentialing file as a Python value, or a stop: it must be the file asked for, hold every part
    the check is written from, and give its measures in the rules' order, the first the privileges asked marked
    recorded, the three training certificates and one case-number row for each privilege asked, each measure with a
    standing of the closed list and a sentence."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The credentialing file was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the credentialing file that was read is %s. %s"
                         % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the check cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    if (added["practitioner"] or {}).get("id") != read["practitioner_id"]:
        raise SystemExit("The practitioner of %s is not the one the register gives. %s" % (read["id"], NOTHING))
    measures = added["requirement_measures"] or []
    rules = [m.get("rule") for m in measures]
    if (not measures or measures[0].get("item") != "the privileges asked" or measures[0].get("standing") != "recorded"
            or [r for r in rules if r not in RULES] or rules != sorted(rules, key=RULES.index)
            or set(rules) != set(RULES) or rules.count("CP-3") != 3 or rules.count("-") != 1):
        raise SystemExit("The read of %s does not give the requirements in the rules' order, the privileges asked first. %s"
                         % (read["id"], NOTHING))
    for code in read["privileges_asked"] or []:
        if len([m for m in measures if m["rule"] == "CP-5" and "(%s)" % code in str(m.get("item"))]) != 1:
            raise SystemExit("The read of %s does not give one row of case numbers for %s. %s" % (read["id"], code, NOTHING))
    for m in measures:
        if (m.get("standing") not in MARKS or (m["standing"] == "recorded") != (m is measures[0])
                or not _plain(m.get("sentence")) or not _plain(m.get("item"))):
            raise SystemExit("The measure of %s on %s has no sentence, no requirement or a standing outside the list. %s"
                             % (m.get("rule"), read["id"], NOTHING))
    within = [m for m in measures if m["standing"] == "within 90 days"]
    if [m["item"] for m in within] != [w.get("item") for w in added["within_90_days"] or []]:
        raise SystemExit("The items of %s within 90 days and the rows marked so do not agree. %s" % (read["id"], NOTHING))
    if proposal_for(measures) != added["proposal_the_rules_give"]:
        raise SystemExit("The standings of %s do not give the proposal the system gives. %s" % (read["id"], NOTHING))
    return read


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the file, what the records show, the items within 90 days where
    there are any, and what a person decides. No count of marks."""
    added = read["added_by_the_organisation"]
    who = added["practitioner"] or {}
    measures = added["requirement_measures"]
    lines = ["%s: %s %s, %s, %s; received %s; state %s. %s" % (
        read["id"], read["practitioner_id"], _plain(who.get("name")), _plain(who.get("role")), _plain(who.get("specialty")),
        written(read["received_on"]), _plain(read["state"]), _plain(measures[0]["sentence"]))]
    shown = ["%s %s, %s: %s" % (m["rule"], m["standing"], _plain(m["item"]), _plain(m["sentence"]))
             for m in measures if m["standing"] in ("not met", "missing", "disagree", "rules silent")]
    lines.append(" ".join(shown) if shown else "Every requirement is met by the system's measure, where it applies.")
    within = added["within_90_days"] or []
    if within:
        lines.append("Within the 90 days to %s: %s. The mark does not count against the request." % (
            _plain(added["window_of_90_days_ends"]),
            "; ".join("%s, expiring %s" % (_plain(w.get("item")), _plain(w.get("expires_on_written_out"))) for w in within)))
    decide = "The credentials committee decides privileges and the medical staffing officer prepares the file"
    lines.append(decide + ("; %s." % FIRST[proposal] if FIRST[proposal] else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_credentialing_check: one row for each measure, the proposal, the summary and the author."""
    read = checked_read(read, asked_for)
    measures = read["added_by_the_organisation"]["requirement_measures"]
    rows = [{"requirement": _plain(m["item"]),
             "what_the_file_shows": _plain(m["sentence"]),
             "rule": _plain(m.get("rule")) or "-",
             "source": _plain(m.get("source")) or "-",
             "mark": m["standing"]} for m in measures]
    proposal = proposal_for(measures)
    return {"file_id": read["id"], "rows": rows, "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The quality system did not say the check of %s was applied: %s. Read the checks saved on %s "
                         "before starting again." % (body["file_id"], said, body["file_id"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
        raise SystemExit("The draft the quality system saved on %s is not the check that was built. Read the checks saved "
                         "on %s." % (body["file_id"], body["file_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the check is saved as a draft. The file is unchanged and nothing was granted or "
                 "refused." % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s | %s |" % (n, row["requirement"], row["what_the_file_shows"], row["rule"],
                                                         row["source"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
