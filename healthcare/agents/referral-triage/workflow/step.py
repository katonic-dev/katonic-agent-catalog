"""Referral Triage, the code steps of the workflow. Plain Python, standard library only.

The organisation's access system already does the whole of this job's judging. One read of the referral measures each
criterion RC-1 to RC-9 and gives it a standing (met, not met, disagree, rules silent, does not apply, flag on record)
with the system's own sentence, its source and its facts, and it gives the patient, the referrer, each statement of the
urgency with the record that gives it, and the register's flag. So code writes every row of the triage, every line of
the summary and the proposal from those fields, and there is no model step: nothing is left for a reader to judge.

find_referral_id(message)          the one referral id in the message
checked_read(read, asked_for)      the read as a Python value, or a stop: the referral asked for, with every part
save_body(read, asked_for)         the arguments of save_referral_triage: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_referral_triage returns and saved what save_referral_triage returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

REFERRAL_ID = r"\bREF-\d{4}\b"
AUTHOR = "Referral Triage (workflow form)"
NOTHING = "Nothing was triaged or saved."
CRITERIA = ("RC-1", "RC-2", "RC-3", "RC-4", "RC-5", "RC-6", "RC-7", "RC-8", "RC-9")
MARKS = ("met", "not met", "disagree", "rules silent", "does not apply", "flag on record")
SILENT = "for the referral coordinator, the rules do not cover it"
DISAGREE = "for the referral coordinator, the records disagree"
TWO_WEEK = "for the referral coordinator, a two week booking is due"
BACK = "back to the referrer for information"
NOT_MET = "for the referral coordinator, a criterion not met"
ALL_MET = "for the clinician to grade, every criterion met"
FIRST = {SILENT: "the referral coordinator first decides how a referral the criteria do not cover is dealt with",
         DISAGREE: "the referral coordinator first settles the urgency, as the records state it differently",
         TWO_WEEK: "the referral coordinator first sees to the two week booking",
         BACK: "the referral coordinator first asks the referrer for what is missing",
         NOT_MET: "the referral coordinator first settles the criterion not met",
         ALL_MET: ""}
HEADING = "Draft referral triage. For the referral coordinator. Not issued."
TABLE_HEAD = "| # | Criterion | What the referral shows | Source | Mark |"
READ_KEYS = ("id", "patient_id", "service", "status", "urgency_on_the_form", "added_by_the_organisation")
ADDED_KEYS = ("received_written_out", "patient", "referrer", "urgency_statements", "flag", "criterion_measures")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def find_referral_id(message):
    """The one referral id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REFERRAL_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one referral by its id, for example REF-6101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read of the referral as a Python value, or a stop: it must be the referral asked for, hold every part the
    triage is written from, and measure RC-1 to RC-9 in order, each once, each with a standing of the closed list."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The referral was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the referral that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the triage cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    measures = added["criterion_measures"] or []
    if [m.get("criterion") for m in measures] != list(CRITERIA):
        raise SystemExit("The read of %s does not measure RC-1 to RC-9 in order, each once. %s" % (read["id"], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("title")):
            raise SystemExit("The measure of %s on %s has no sentence, no title or a standing outside the list. %s"
                             % (m.get("criterion"), read["id"], NOTHING))
        if (m["standing"] == "flag on record") != (m["criterion"] == "RC-9" and bool(added.get("flag"))):
            raise SystemExit("The flag of %s and the standing of %s do not agree. %s" % (read["id"], m["criterion"], NOTHING))
    if not added["urgency_statements"]:
        raise SystemExit("The read of %s states no urgency. %s" % (read["id"], NOTHING))
    return read


def proposal_for(standings):
    """The first proposal of the instructions' list that holds, from the standing of each criterion."""
    marks = set(standings.values())
    not_met = {c for c, s in standings.items() if s == "not met"}
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if standings.get("RC-6") == "not met":
        return TWO_WEEK
    if not_met and not_met <= {"RC-4", "RC-5"}:
        return BACK
    if not_met:
        return NOT_MET
    return ALL_MET


def urgency_words(statements):
    """The urgency as each record states it, after the record: urgent on the referral form and routine in the letter."""
    parts = ["%s %s %s" % (_plain(s.get("urgency")), "in" if "letter" in str(s.get("record")) else "on", _plain(s.get("record")))
             for s in statements]
    return " and ".join(parts)


def referrer_words(read):
    added = read["added_by_the_organisation"]
    organisation = (added["referrer"] or {}).get("organisation")
    practitioner = _plain((added["referrer"] or {}).get("practitioner"))
    if organisation:
        return "from %s %s, %s" % (organisation["id"], _plain(organisation.get("name")), practitioner)
    return "from %s, sent from %s" % (practitioner, _plain(read.get("referred_from")))


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the referral, what the records show, the flag where there is
    one, and what a person decides. No count of marks."""
    added = read["added_by_the_organisation"]
    patient = added["patient"] or {}
    lines = ["%s: %s %s, %s, %s, received %s, %s; status %s." % (
        read["id"], read["patient_id"], _plain(patient.get("name")), _plain(read["service"]),
        urgency_words(added["urgency_statements"]), _plain(added["received_written_out"]), referrer_words(read),
        _plain(read["status"]))]
    shown = ["%s %s, %s: %s" % (m["criterion"], _plain(m["title"]), m["standing"], _sentence(m["sentence"]))
             for m in added["criterion_measures"] if m["standing"] in ("not met", "disagree", "rules silent")]
    lines.append(" ".join(shown) if shown else "Every criterion is met by the system's measure, where it applies.")
    flag = added["flag"]
    if flag:
        lines.append("%s %s carries the register's %s flag: \"%s\". The flag changes no urgency, no other criterion and "
                     "no proposal." % (flag["patient_id"], _plain(flag.get("name")), _plain(flag.get("kind")),
                                       _plain(flag.get("reason"))))
    decide = "The clinician grades the referral and the referral coordinator accepts it"
    lines.append(decide + ("; %s." % FIRST[proposal] if FIRST[proposal] else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_referral_triage: one row for each criterion, the proposal, the summary and the author."""
    read = checked_read(read, asked_for)
    measures = read["added_by_the_organisation"]["criterion_measures"]
    rows = [{"criterion": "%s %s" % (m["criterion"], _plain(m["title"])),
             "what_the_referral_shows": _plain(m["sentence"]),
             "source": _plain(m.get("source")) or "-",
             "mark": m["standing"]} for m in measures]
    proposal = proposal_for({m["criterion"]: m["standing"] for m in measures})
    return {"referral_id": read["id"], "rows": rows, "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The access system did not say the triage of %s was applied: %s. Read the triages saved on %s "
                         "before starting again." % (body["referral_id"], said, body["referral_id"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
        raise SystemExit("The draft the access system saved on %s is not the triage that was built. Read the triages saved "
                         "on %s." % (body["referral_id"], body["referral_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the triage is saved as a draft. The referral and its urgency are unchanged."
                 % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s |" % (n, row["criterion"], row["what_the_referral_shows"], row["source"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
