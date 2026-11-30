"""Discharge Readiness Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system already does the whole of this job's judging. One read of the admission measures
each criterion DC-1 to DC-9 and gives it a standing (met, not met, not needed, disagree, rules silent) with the
system's own sentence and its source, and it gives the patient with any flag of the register, the ward, the consultant
responsible, the length of stay, the system's sentence on the expected date of discharge, each delay record with its
source and the system's delay sentence. So code writes every row of the review, every line of the summary and the
proposal from those fields, and there is no model step: nothing is left for a reader to judge.

find_encounter_id(message)         the one admission (encounter) id in the message
checked_read(read, asked_for)      the read as a Python value, or a stop: the admission asked for, with every part
save_body(read, asked_for)         the arguments of save_discharge_readiness: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_discharge_readiness returns and saved what save_discharge_readiness returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

ENCOUNTER_ID = r"\bENC-\d{4}\b"
AUTHOR = "Discharge Readiness Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
CRITERIA = ("DC-1", "DC-2", "DC-3", "DC-4", "DC-5", "DC-6", "DC-7", "DC-8", "DC-9")
STANDINGS = ("met", "not met", "not needed", "disagree", "rules silent")
DELAY = "delay on record"
FLAG = "flag on record"
SILENT = "for the ward manager, the rules do not cover it"
DISAGREE = "for the ward manager, the records disagree"
OPEN = "for the ward manager, criteria still open"
ALL_MET = "for the consultant, every criterion met"
DECIDE = {SILENT: "The consultant decides discharge, and the ward manager first decides how a case the criteria do not "
                  "cover is dealt with.",
          DISAGREE: "The consultant decides discharge, and the ward manager first settles the records that disagree.",
          OPEN: "The consultant decides discharge, and the ward manager settles the criteria still open.",
          ALL_MET: "The consultant decides discharge."}
HEADING = "Draft discharge readiness review. For the ward manager. Not issued."
TABLE_HEAD = "| # | Criterion | What the records show | Source | Mark |"
READ_KEYS = ("id", "patient_id", "bed_id", "reason_for_admission", "added_by_the_organisation")
ADDED_KEYS = ("patient", "ward", "consultant_responsible", "admitted_written_out", "length_of_stay_days",
              "expected_discharge_sentence", "delay_records", "delay_sentence", "flag", "criterion_measures")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" or text[-2:] in (".\"", "?\"", "!\"") else text + "."


def find_encounter_id(message):
    """The one admission (encounter) id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(ENCOUNTER_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one admission by its id, for example ENC-7101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read of the admission as a Python value, or a stop: it must be the admission asked for, hold every part the
    review is written from, and measure DC-1 to DC-9 in order, each once, each with a standing of the closed list."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The admission was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the admission that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    measures = added["criterion_measures"] or []
    if [m.get("criterion") for m in measures] != list(CRITERIA):
        raise SystemExit("The read of %s does not measure DC-1 to DC-9 in order, each once. %s" % (read["id"], NOTHING))
    for m in measures:
        if m.get("standing") not in STANDINGS or not _plain(m.get("sentence")) or not _plain(m.get("title")):
            raise SystemExit("The measure of %s on %s has no sentence, no title or a standing outside the list. %s"
                             % (m.get("criterion"), read["id"], NOTHING))
    flag = added["flag"]
    if flag and (flag.get("patient_id") != read["patient_id"] or not _plain(flag.get("sentence"))):
        raise SystemExit("The flag in the read of %s is not for its patient, %s, or has no sentence. %s"
                         % (read["id"], read["patient_id"], NOTHING))
    if added["delay_records"] and not _plain(added["delay_sentence"]):
        raise SystemExit("The read of %s gives a delay record and no delay sentence. %s" % (read["id"], NOTHING))
    return read


def proposal_for(standings):
    """The first proposal of the instructions' list that holds, from the standing of each criterion."""
    marks = set(standings.values())
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if "not met" in marks:
        return OPEN
    return ALL_MET


def _days(n):
    return "%s day%s" % (n, "" if n == 1 else "s")


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the admission, the stay, what the records show, the flag where
    there is one, and what a person decides. No count of marks."""
    added = read["added_by_the_organisation"]
    patient, ward = added["patient"] or {}, added["ward"] or {}
    destination = ("destination: %s" % _plain(read.get("destination")) if read.get("destination")
                   else "destination in words: %s" % _plain(read.get("destination_in_words")))
    lines = ["%s: %s %s, %s %s, %s, consultant responsible %s, admitted %s, reason for admission: %s; %s." % (
        read["id"], read["patient_id"], _plain(patient.get("name")), _plain(ward.get("id")), _plain(ward.get("name")),
        _plain(read["bed_id"]), _plain(added["consultant_responsible"]), _plain(added["admitted_written_out"]),
        _plain(read["reason_for_admission"]), destination)]
    edd, delay = _sentence(added["expected_discharge_sentence"]), _sentence(added["delay_sentence"])
    stay = "Length of stay %s." % _days(added["length_of_stay_days"])
    lines.append(" ".join([stay, delay] if delay.startswith(edd[:-1]) else [stay, edd, delay]))
    shown = ["%s %s, %s: %s" % (m["criterion"], _plain(m["title"]), m["standing"], _sentence(m["sentence"]))
             for m in added["criterion_measures"] if m["standing"] in ("not met", "disagree", "rules silent")]
    lines.append(" ".join(shown) if shown else "Every criterion is met or not needed, by the system's measure.")
    flag = added["flag"]
    if flag:
        lines.append("%s %s carries the register's %s flag: \"%s\". The flag changes no mark and no proposal."
                     % (flag["patient_id"], _plain(flag.get("name")), _plain(flag.get("kind")), _plain(flag.get("reason"))))
    lines.append(DECIDE[proposal])
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_discharge_readiness: one row for each criterion, a delay row where a record gives a
    reason, a flag row for a flagged patient, the proposal, the summary and the author."""
    read = checked_read(read, asked_for)
    added = read["added_by_the_organisation"]
    measures = added["criterion_measures"]
    rows = [{"criterion": "%s %s" % (m["criterion"], _plain(m["title"])),
             "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m.get("source")) or "-",
             "mark": m["standing"]} for m in measures]
    if added["delay_records"]:
        rows.append({"criterion": "Delay", "what_the_records_show": _plain(added["delay_sentence"]),
                     "source": "; ".join(_plain(x.get("source")) for x in added["delay_records"] if x.get("source")) or "-",
                     "mark": DELAY})
    flag = added["flag"]
    if flag:
        rows.append({"criterion": "%s %s flag" % (flag["patient_id"], _plain(flag.get("name"))),
                     "what_the_records_show": _plain(flag["sentence"]), "source": flag["patient_id"], "mark": FLAG})
    proposal = proposal_for({m["criterion"]: m["standing"] for m in measures})
    return {"encounter_id": read["id"], "rows": rows, "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The inpatient system did not say the review of %s was applied: %s. Read the reviews saved on %s "
                         "before starting again." % (body["encounter_id"], said, body["encounter_id"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
        raise SystemExit("The draft the inpatient system saved on %s is not the review that was built. Read the reviews "
                         "saved on %s." % (body["encounter_id"], body["encounter_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the review is saved as a draft. The admission is unchanged." % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s |" % (n, row["criterion"], row["what_the_records_show"], row["source"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
