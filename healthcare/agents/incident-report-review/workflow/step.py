"""Incident Report Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's quality system already does the whole of this job's judging. One read of the incident report gives
one row for each point of the review (actuality, the two harm levels, the timeline, the contributing factors and the
mitigating actions, the earlier incidents, the candour clock, the serious incident clock, and a row of its own for a
flagged patient), each with the rule, a standing of the closed list, the system's own sentence and its source. Where
the review rests on what staff wrote, the reporter's level, the reviewer's level and note, each factor and each action,
the system quotes it in that sentence with who recorded it. It also gives the patient from the register with any flag,
the place, the reporter and the reviewer, the sentence where the two harm levels differ, the sentence where the
framework is silent and the proposal the rules give. So code writes every row of the review, every line of the summary
and the proposal from those fields, and there is no model step: nothing is left for a reader to judge.

find_incident_id(message)          the one incident report id in the message
checked_read(read, asked_for)      the read as a Python value, or a stop: the report asked for, with every part
save_body(read, asked_for)         the arguments of save_incident_review: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_incident_review_case returns and saved what save_incident_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

INCIDENT_ID = r"\bINC-\d{4}\b"
AUTHOR = "Incident Report Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
POINTS = ("actuality", "harm by the reporter", "harm by the reviewer", "timeline", "contributing factors",
          "mitigating actions", "earlier incidents", "candour", "serious incident report")
CLOCKS = ("due", "overdue", "met", "does not apply", "rules silent")
STANDINGS = {"actuality": ("actual", "near miss"),
             "harm by the reporter": ("recorded", "disagree"),
             "harm by the reviewer": ("recorded", "disagree", "not yet"),
             "timeline": ("recorded",),
             "contributing factors": ("recorded",),
             "mitigating actions": ("recorded",),
             "earlier incidents": ("counted", "not counted"),
             "candour": CLOCKS,
             "serious incident report": CLOCKS}
FLAG = "safeguarding flag"
SILENT = "for the patient safety manager, the framework is silent"
DISAGREE = "for the patient safety manager, the records disagree"
SERIOUS = "for the patient safety manager, a serious incident to report"
CANDOUR = "for the patient safety manager, a candour conversation due"
CLOSE = "for the patient safety manager, review and close"
FIRST = {SILENT: "first decides how an incident the framework does not cover is dealt with",
         DISAGREE: "first sets the harm level of record, as the two recorded levels differ",
         SERIOUS: "first sees to the serious incident report and sends any report to the Meridia Patient Safety Board",
         CANDOUR: "first holds or arranges the candour conversation",
         CLOSE: ""}
HEADING = "Draft incident review. For the patient safety manager. Not issued."
TABLE_HEAD = "| # | Point | What the records show | Rule | Source | Mark |"
READ_KEYS = ("id", "person", "category", "actuality", "status", "harm_by_reporter", "harm_by_reviewer",
             "candour_conversation", "board_report", "added_by_the_organisation")
ADDED_KEYS = ("patient", "person", "place", "reporter", "reviewer", "review_rows", "harm_differ_sentence",
              "framework_silent_sentence", "proposal_the_rules_give")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def find_incident_id(message):
    """The one incident report id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(INCIDENT_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one incident report by its id, for example INC-9101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read of the incident report as a Python value, or a stop: it must be the report asked for, hold every part the
    review is written from, give the nine points in order, each once, each with a standing of that point's closed list,
    and then a row of its own for a flagged patient exactly when the register holds a flag. The standings, the sentence
    where the harm levels differ, the sentence where the framework is silent and the proposal the rules give must agree."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The incident report was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the incident report that was read is %s. %s"
                         % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    rows = added["review_rows"] or []
    patient = added["patient"] or {}
    flagged = bool(patient.get("flag_kind"))
    if [r.get("item") for r in rows[:len(POINTS)]] != list(POINTS) or len(rows) != len(POINTS) + flagged:
        raise SystemExit("The read of %s does not give the nine points of the review in order, each once, and a row of its "
                         "own only for a flagged patient. %s" % (read["id"], NOTHING))
    for r in rows:
        allowed = STANDINGS.get(r.get("item"), (FLAG,))
        if r.get("standing") not in allowed or not _plain(r.get("sentence")) or not _plain(r.get("item")):
            raise SystemExit("The row %s of %s has no sentence or a standing outside the list. %s"
                             % (r.get("item"), read["id"], NOTHING))
    if flagged:
        flag = rows[-1]
        if not _plain(flag.get("item")).startswith(patient.get("id") or "-") or flag.get("source") != patient.get("id") \
                or _plain(patient.get("flag_reason")) not in _plain(flag.get("sentence")):
            raise SystemExit("The flag row of %s does not name %s with the register's reason. %s"
                             % (read["id"], patient.get("id"), NOTHING))
    standing = {r["item"]: r["standing"] for r in rows[:len(POINTS)]}
    harm = [standing["harm by the reporter"], standing["harm by the reviewer"]]
    if ("disagree" in harm) != (harm == ["disagree", "disagree"]) or (harm[0] == "disagree") != bool(added["harm_differ_sentence"]):
        raise SystemExit("The harm rows of %s and the system's sentence on the two levels do not agree. %s"
                         % (read["id"], NOTHING))
    if ("rules silent" in standing.values()) != bool(added["framework_silent_sentence"]):
        raise SystemExit("The rows of %s and the system's sentence where the framework is silent do not agree. %s"
                         % (read["id"], NOTHING))
    if proposal_for(standing, read) != added["proposal_the_rules_give"]:
        raise SystemExit("The proposal the rules give on %s is not the one its rows give. %s" % (read["id"], NOTHING))
    return read


def proposal_for(standing, read):
    """The first proposal of the instructions' list that holds, from the standing of each point and what is recorded."""
    if "rules silent" in standing.values():
        return SILENT
    if "disagree" in (standing.get("harm by the reporter"), standing.get("harm by the reviewer")):
        return DISAGREE
    if standing.get("serious incident report") in ("due", "overdue") and not read.get("board_report"):
        return SERIOUS
    if standing.get("candour") in ("due", "overdue") and not read.get("candour_conversation"):
        return CANDOUR
    return CLOSE


def person_words(read):
    """The patient by id and name, or the system's words for a person who is not a patient."""
    patient = read["added_by_the_organisation"]["patient"] or {}
    if patient.get("id"):
        return "%s %s" % (patient["id"], _plain(patient.get("name")))
    return _plain(read["added_by_the_organisation"]["person"] or read["person"])


def harm_words(read):
    """The harm level by the reporter and by the reviewer, each after the person who recorded it, or the system's
    sentence where the two differ."""
    added = read["added_by_the_organisation"]
    if added["harm_differ_sentence"]:
        return _sentence(added["harm_differ_sentence"])
    by_reporter = "%s by the reporter %s" % (_plain((read["harm_by_reporter"] or {}).get("level")), _plain(added["reporter"]))
    if not (read["harm_by_reviewer"] or {}).get("level"):
        return "Harm %s; the reviewer's level is not yet recorded." % by_reporter
    return "Harm %s and %s by the reviewer %s." % (by_reporter, _plain(read["harm_by_reviewer"]["level"]),
                                                   _plain(added["reviewer"]))


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the incident, what the records show, the flag where there is one,
    and what a person decides. No count of marks."""
    added = read["added_by_the_organisation"]
    place = added["place"] or {}
    lines = ["%s: %s, %s %s, %s, %s, reported by %s; status %s." % (
        read["id"], person_words(read), _plain(place.get("id")), _plain(place.get("name")), _plain(read["category"]),
        _plain(read["actuality"]), _plain(added["reporter"]), _plain(read["status"]))]
    shown = [harm_words(read)]
    groups = []
    for r in added["review_rows"]:
        if r["item"] in ("candour", "serious incident report") and r["standing"] in ("due", "overdue", "rules silent"):
            if groups and groups[-1][1:] == [r["standing"], _plain(r["sentence"])]:
                groups[-1][0].append("%s %s" % (r["item"], r["rule"]))
            else:
                groups.append([["%s %s" % (r["item"], r["rule"])], r["standing"], _plain(r["sentence"])])
    for points, mark, sentence in groups:
        points = " and ".join(points)
        shown.append("%s%s, %s: %s" % (points[:1].upper(), points[1:], mark, _sentence(sentence)))
    lines.append(" ".join(shown))
    patient = added["patient"] or {}
    if patient.get("flag_kind"):
        lines.append("%s %s carries the register's %s flag: \"%s\". The flag changes no mark and no proposal."
                     % (patient["id"], _plain(patient.get("name")), _plain(patient["flag_kind"]),
                        _plain(patient.get("flag_reason"))))
    decide = "The patient safety manager decides on the review"
    lines.append(decide + (" and %s." % FIRST[proposal] if FIRST[proposal] else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_incident_review: one row for each row the system gives, the proposal, the summary and the
    author."""
    read = checked_read(read, asked_for)
    given = read["added_by_the_organisation"]["review_rows"]
    rows = [{"point": _plain(r["item"]),
             "what_the_records_show": _plain(r["sentence"]),
             "rule": _plain(r.get("rule")) or "-",
             "source": _plain(r.get("source")) or "-",
             "mark": r["standing"]} for r in given]
    proposal = proposal_for({r["item"]: r["standing"] for r in given[:len(POINTS)]}, read)
    return {"incident_id": read["id"], "rows": rows, "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows, the proposal and the summary that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The quality system did not say the review of %s was applied: %s. Read the reviews saved on %s "
                         "before starting again." % (body["incident_id"], said, body["incident_id"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"]:
        raise SystemExit("The draft the quality system saved on %s is not the review that was built. Read the reviews saved "
                         "on %s." % (body["incident_id"], body["incident_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the review is saved as a draft. The report is unchanged, no harm level was set and "
                 "nothing was sent." % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s | %s |" % (n, row["point"], row["what_the_records_show"], row["rule"],
                                                         row["source"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
