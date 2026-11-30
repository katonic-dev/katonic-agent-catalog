"""Waiting List Validation, the code steps of the workflow. Plain Python, standard library only.

The organisation's access system already does the whole of this job's judging. One read of a service's waiting list
measures every open entry: the figures (the calendar days, the days paused, the days counted, the weeks waited, the
weeks to breach, the breach date), a sentence on the breach, on the clock start and on the last activity, the figures by
each record where the entry and the referral differ, the figures with and without a pause the patient did not ask for,
the figures a restart would give after a missed appointment, a sentence on a cancellation by the hospital, the
register's flag with its own sentence, and the one action the waiting list rules give. So code writes every row of the
validation, every line of the summary and the proposal from those fields, and there is no model step: nothing is left
for a reader to judge.

find_service(message)              the one service the message names, in words
checked_read(read, asked_for)      the read as a Python value, or a stop: the service asked for, every entry whole
save_body(read, asked_for)         the arguments of save_waiting_list_validation: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what list_waiting_list_validation returns and saved what save_waiting_list_validation returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

ENTRY_ID = r"\bWLE-\d{4}\b"
SERVICE_IN_A_SENTENCE = r"\bwaiting list (?:for|of) (?:the )?([a-z][a-z ]*?)(?: service)?\s*$"
SERVICE_ALONE = r"(?:the )?([a-z]+(?: [a-z]+){0,2}?)(?: service)?"
AUTHOR = "Waiting List Validation (workflow form)"
NOTHING = "Nothing was validated or saved."
ACTIONS = ("records disagree", "rules silent", "for the clinician to decide on a restart", "breached, for the service manager",
           "paused, no breach while paused", "send a validation letter", "book before the breach date", "no action")
SETTLE = ("records disagree", "rules silent")
FLAG_MARK = "flag on record"
SETTLE_FIRST = "for the waiting list coordinator, a record to settle first"
EVERY_ENTRY = "for the waiting list coordinator, every entry has an action"
HEADING = "Draft waiting list validation. For the waiting list coordinator. Not issued."
TABLE_HEAD = "| # | Entry and patient | Clock start | Weeks waited | Weeks to breach | What the records show | Mark |"
READ_KEYS = ("service", "day_of_the_read", "sentence", "items")
ENTRY_KEYS = ("id", "patient_id", "patient_name", "referral_id", "pauses", "added_by_the_organisation")
ADDED_KEYS = ("figures", "clock_start_sentence", "last_activity_sentence", "action_the_rules_give", "flag")
FIGURE_KEYS = ("clock_start_written_out", "calendar_days", "days_paused", "days_counted", "weeks_waited", "weeks_to_breach",
               "paused_now", "breach_date_written_out", "breach_sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_service(message):
    """The one service the message names, in words, as "the waiting list for the orthopaedics service" names it or as
    the form's field gives it alone. No service, an entry's id, or two different services stops the run."""
    text = (message or "").lower()
    entries = sorted(set(re.findall(ENTRY_ID, text.upper())))
    if entries:
        raise SystemExit("The message names the waiting list entry %s and not a service. This workflow validates one "
                         "service's whole waiting list. %s" % (", ".join(entries), NOTHING))
    found = set()
    for piece in re.split(r"[.!?\n]+", text):
        piece = " ".join(piece.split())
        sentence = re.search(SERVICE_IN_A_SENTENCE, piece)
        alone = re.fullmatch(SERVICE_ALONE, piece)
        if sentence:
            found.add(sentence.group(1).strip())
        elif alone:
            found.add(alone.group(1))
    found = sorted(found)
    if len(found) != 1:
        raise SystemExit("The message must name one service in words, for example: Validate the waiting list for the "
                         "orthopaedics service. It names %s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read of the waiting list as a Python value, or a stop: it must be the service asked for, give at least one
    open entry, hold every part the validation is written from, give each entry once, each with an action of the
    closed list, and give a flag only with the register's sentence."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("service"):
        raise SystemExit("The waiting list was not read. %s" % NOTHING)
    if asked_for and read["service"] != asked_for:
        raise SystemExit("The message names the %s service and the waiting list that was read is the %s service. %s"
                         % (asked_for, read["service"], NOTHING))
    missing = [k for k in READ_KEYS if k not in read]
    if missing:
        raise SystemExit("The read of the %s waiting list does not hold %s, so the validation cannot be written from it. %s"
                         % (read["service"], ", ".join(missing), NOTHING))
    if not read["items"]:
        raise SystemExit("%s %s" % (_plain(read["sentence"]), NOTHING))
    ids = [e.get("id") for e in read["items"]]
    if len(set(ids)) != len(ids):
        raise SystemExit("The read of the %s waiting list gives an entry twice. %s" % (read["service"], NOTHING))
    for e in read["items"]:
        added = e.get("added_by_the_organisation") or {}
        figures = added.get("figures") or {}
        missing = ([k for k in ENTRY_KEYS if k not in e] + [k for k in ADDED_KEYS if k not in added]
                   + [k for k in FIGURE_KEYS if k not in figures])
        if missing:
            raise SystemExit("The read of %s does not hold %s, so its row cannot be written. %s"
                             % (e.get("id"), ", ".join(missing), NOTHING))
        if e.get("service", read["service"]) != read["service"]:
            raise SystemExit("%s is on the %s waiting list, not the %s one. %s" % (e["id"], e["service"], read["service"], NOTHING))
        if added["action_the_rules_give"] not in ACTIONS:
            raise SystemExit("The action of %s is not one of the waiting list rules' actions. %s" % (e["id"], NOTHING))
        if added["action_the_rules_give"] == "records disagree" and len(added.get("figures_by_record") or []) != 2:
            raise SystemExit("The records of %s disagree and the read does not give the figures by each. %s" % (e["id"], NOTHING))
        if added["action_the_rules_give"] == "rules silent" and not (added.get("figures_if_the_pause_counts")
                                                                     and added.get("figures_if_the_pause_does_not_count")
                                                                     and added.get("pause_sentence")):
            raise SystemExit("The rules are silent on %s and the read does not give both sets of figures. %s" % (e["id"], NOTHING))
        flag = added["flag"]
        if flag and (flag.get("patient_id") != e["patient_id"] or not _plain(flag.get("sentence")) or not _plain(flag.get("reason"))):
            raise SystemExit("The flag on %s does not name its patient with the register's sentence and reason. %s"
                             % (e["id"], NOTHING))
    rules = read.get("proposal_the_rules_give")
    if rules and rules != proposal_for([e["added_by_the_organisation"]["action_the_rules_give"] for e in read["items"]]):
        raise SystemExit("The proposal the system gives for the %s waiting list does not follow the actions it gives. %s"
                         % (read["service"], NOTHING))
    return read


def proposal_for(actions):
    """The proposal of the instructions, from the action of each entry. A flag changes nothing."""
    return SETTLE_FIRST if any(a in SETTLE for a in actions) else EVERY_ENTRY


def weeks_to_breach(figures):
    """The weeks to breach as the system gives them, after the word breached where they are below zero and no pause of
    the patient's is open."""
    n = figures["weeks_to_breach"]
    return "breached, %s" % n if n < 0 and not figures["paused_now"] else str(n)


def days_words(figures):
    """The days counted, with the calendar days and the days paused where any day is paused."""
    if figures["days_paused"]:
        return "%s calendar days, %s days paused, %s days counted" % (
            figures["calendar_days"], figures["days_paused"], figures["days_counted"])
    return "%s days counted" % figures["days_counted"]


def figures_words(figures):
    """One set of figures in words: the days counted, the weeks waited, the weeks to breach and the breach date."""
    breach = ("breach date %s" % figures["breach_date_written_out"] if figures.get("breach_date_written_out")
              else "no breach date while the pause is open")
    return "%s, %s weeks waited, %s weeks to breach, %s" % (
        days_words(figures), figures["weeks_waited"], weeks_to_breach(figures), breach)


def entry_row(e):
    """The row of one entry: the system's figures and its sentences in full, in the order the instructions set, and
    the system's action as the mark."""
    added = e["added_by_the_organisation"]
    main = added["figures"]
    later = [added.get(k) for k in ("hospital_cancellation_sentence", "restart_sentence", "pause_sentence") if added.get(k)]
    if added.get("figures_by_record"):
        by = added["figures_by_record"]
        clock = "; ".join("%s by %s" % (f["clock_start_written_out"], f["record"]) for f in by)
        waited = "; ".join("%s by %s" % (f["weeks_waited"], f["record"]) for f in by)
        to_breach = "; ".join("%s by %s" % (weeks_to_breach(f), f["record"]) for f in by)
        shown = ["%s: %s." % (f["record"], figures_words(f)) for f in by] + [added["clock_start_sentence"]]
    elif added.get("figures_if_the_pause_counts"):
        counts, not_counts = added["figures_if_the_pause_counts"], added["figures_if_the_pause_does_not_count"]
        clock = main["clock_start_written_out"]
        waited = "%s if the pause counts; %s if not" % (counts["weeks_waited"], not_counts["weeks_waited"])
        to_breach = "%s if the pause counts; %s if not" % (weeks_to_breach(counts), weeks_to_breach(not_counts))
        shown = ["If the pause counts: %s." % figures_words(counts), "If not: %s." % figures_words(not_counts),
                 added["clock_start_sentence"]]
    else:
        clock, waited, to_breach = main["clock_start_written_out"], str(main["weeks_waited"]), weeks_to_breach(main)
        shown = ["%s." % days_words(main).capitalize(), main["breach_sentence"], added["clock_start_sentence"]]
    shown += later + [added["last_activity_sentence"]]
    return {"entry_and_patient": "%s %s %s" % (e["id"], e["patient_id"], _plain(e["patient_name"])),
            "clock_start": _plain(clock), "weeks_waited": _plain(waited), "weeks_to_breach": _plain(to_breach),
            "what_the_records_show": " ".join(_plain(s) for s in shown), "mark": added["action_the_rules_give"]}


def flag_row(e):
    """The row of its own for a flagged patient: the register's sentence, which names the patient and the reason."""
    flag = e["added_by_the_organisation"]["flag"]
    return {"entry_and_patient": "%s %s (%s)" % (flag["patient_id"], _plain(flag.get("name") or e["patient_name"]), e["id"]),
            "clock_start": "-", "weeks_waited": "-", "weeks_to_breach": "-",
            "what_the_records_show": _plain(flag["sentence"]), "mark": FLAG_MARK}


def settle_words(e):
    """What is to be settled first on an entry, in a few words."""
    added = e["added_by_the_organisation"]
    if added["action_the_rules_give"] == "records disagree":
        return "%s, the clock start: %s" % (e["id"], " and ".join(
            "%s by %s" % (f["clock_start_written_out"], f["record"]) for f in added["figures_by_record"]))
    pause = ([p for p in e["pauses"] if _plain(p.get("asked_by")).lower() not in ("the patient", "patient")] or [{}])[0]
    return "%s, a pause recorded by %s that the waiting list rules do not cover" % (e["id"], _plain(pause.get("asked_by") or "the hospital"))


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the service, the day of the read and the system's sentence;
    what the records show; the flagged patients where there are any; and what a person decides. No count of actions."""
    entries = read["items"]
    lines = ["%s, %s: %s" % (_plain(read["service"]).capitalize(), _plain(read["day_of_the_read"]), _plain(read["sentence"]))]
    settle = [e for e in entries if e["added_by_the_organisation"]["action_the_rules_give"] in SETTLE]
    breached = [e for e in entries if e["added_by_the_organisation"]["action_the_rules_give"] == "breached, for the service manager"]
    shown = []
    if settle:
        shown.append("To settle first: %s." % "; ".join(settle_words(e) for e in settle))
    if breached:
        shown.append("Breached: %s." % "; ".join("%s, breach date %s" % (
            e["id"], e["added_by_the_organisation"]["figures"]["breach_date_written_out"]) for e in breached))
    lines.append(" ".join(shown) if shown else "Every entry has an action, as the system gives it.")
    flagged = [e for e in entries if e["added_by_the_organisation"]["flag"]]
    if flagged:
        lines.append(" ".join("%s %s (%s) carries the register's %s flag: \"%s\"." % (
            f["patient_id"], _plain(f.get("name") or e["patient_name"]), e["id"], _plain(f.get("kind")), _plain(f["reason"]))
            for e, f in ((e, e["added_by_the_organisation"]["flag"]) for e in flagged))
            + " The flag changes no action and no proposal.")
    decide = "The waiting list coordinator decides each action and the clinician decides on any restart"
    lines.append(decide + ("; the record to settle first: %s." % ", ".join(e["id"] for e in settle) if settle else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_waiting_list_validation: one row for each entry in the system's order with a row of its
    own after a flagged patient's entry, the proposal, the summary and the author. A whole list sends no entry."""
    read = checked_read(read, asked_for)
    rows = []
    for e in read["items"]:
        rows.append(entry_row(e))
        if e["added_by_the_organisation"]["flag"]:
            rows.append(flag_row(e))
    proposal = proposal_for([e["added_by_the_organisation"]["action_the_rules_give"] for e in read["items"]])
    return {"service": read["service"], "rows": rows, "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The access system did not say the validation of the %s waiting list was applied: %s. Read the "
                         "validations saved for the %s waiting list before starting again." % (body["service"], said, body["service"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or draft.get("entry_id"):
        raise SystemExit("The draft the access system saved for the %s waiting list is not the validation that was built. "
                         "Read the validations saved for the %s waiting list." % (body["service"], body["service"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the validation is saved as a draft. No entry was changed." % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s |" % (n, row["entry_and_patient"], row["clock_start"], row["weeks_waited"],
                                                              row["weeks_to_breach"], row["what_the_records_show"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
