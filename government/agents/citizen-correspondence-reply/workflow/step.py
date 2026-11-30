"""Citizen Correspondence Reply, the code steps of the workflow. Plain Python, standard library only.

The authority's case system already does the whole of this job but the writing. One read of the case for a reply
gives the request and the resident, the history with the replies sent and the resident's messages, the team's work
records, the resident's contact preference and, for a complaint, its stage; and what the system worked out: the guide
sections that apply with their text, a sentence on the work done, the records that give no reason, the next step with
its date and sentence, the reply's due date, the complaint stage with the last date to ask for stage 2, whether the
case is closed, the sentence where the team's record and the resident's account differ, the recorded format with its
line, and the resident's vulnerability flag. So code writes every row, every line of the summary and the reply to the
resident from those fields and sentences, and the workflow has no model step. The reply to the resident is a fixed
pattern over the same fields: it gives no reason the record does not hold and says nothing the record does not show.

find_request_id(message)       the one service request id in the message
checked_read(case, asked_for)  holds the read to the request asked for, or stops
reply_rows(case)               the rows of the table, in the order the instructions set
reply_text(case)               the reply to the resident, as it would go
proposal(case)                 the one proposal, the first of the instructions' list that holds
save_body(case)                the fields of save_case_reply: rows, reply text, format, proposal, summary, author
render_reply(case, saved)      the reply for the team leader, in the shape the agent's instructions set
version_to_send(case, saved)   the request, the version the save gave and its reply id, for the send after approval

case is what get_reply_case returns and saved what save_case_reply returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bREQ-\d{4}\b"
AUTHOR = "Citizen Correspondence Reply (workflow form)"
NOTHING = "Nothing was prepared, saved or sent."
DIFFER = "for the team leader, the accounts differ"
HOLDING = "for the team leader, a holding reply; the full reply waits"
SEND = "for the team leader to approve and send"
NO_NEXT_STEP = "No next step is booked"
COMPLAIN_SECTION = {None: "SG-21", 1: "SG-22", 2: "SG-23"}
ACCOUNTS_SECTION = "SG-35"
READ_KEYS = ("id", "request", "resident", "history", "work_records", "added_by_the_authority")
WORKED_KEYS = ("guide_sections_that_apply", "what_was_done", "nothing_done_recorded", "work_sentence", "records_without_reason",
               "next_step", "next_step_sentence", "reply_due_written_out", "complaint_stage", "complaint_stage_sentence",
               "case_closed", "case_sentence", "accounts_differ", "accounts_sentence", "format_recorded", "format_line",
               "format_sentence", "vulnerability", "vulnerability_sentence", "received_written_out")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _lower_first(text):
    return text[:1].lower() + text[1:]


def find_request_id(message):
    """The one service request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one service request by its id, for example REQ-6121. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _section(case, section_id):
    for s in case["added_by_the_authority"]["guide_sections_that_apply"]:
        if s.get("id") == section_id:
            return s
    return None


def _stage(case):
    stage = case["added_by_the_authority"]["complaint_stage"]
    return stage["stage"] if stage else None


def checked_read(case, asked_for=""):
    """The read of the case for a reply, held to the request asked for, to the parts the reply is written from, and to
    the guide section on how to complain or on the next stage that the reply must give."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the case for a reply did not come back as one request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the reply is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    stage = _stage(case)
    if stage not in COMPLAIN_SECTION or _section(case, COMPLAIN_SECTION[stage]) is None:
        raise SystemExit("The read of %s does not give the guide section the reply needs on how to complain or on the next "
                         "stage. %s" % (case["id"], NOTHING))
    return case


def _booked(case):
    """Whether the system gives a next step that is booked. Its own sentence says when none is."""
    worked = case["added_by_the_authority"]
    return bool(worked["next_step"]) and not worked["next_step_sentence"].startswith(NO_NEXT_STEP)


def proposal(case):
    """The first of the instructions' list that holds."""
    worked = case["added_by_the_authority"]
    if worked["accounts_differ"]:
        return DIFFER
    if worked["nothing_done_recorded"] and not _booked(case):
        return HOLDING
    return SEND


def _row(holds, shows, source, mark):
    return {"what_the_reply_must_hold": _plain(holds), "what_the_record_shows": _plain(shows) or "-",
            "source": _plain(source) or "-", "mark": mark}


def _open_records(case):
    """Each work record that is not done or is booked, as the system writes it."""
    out = []
    for w in case["work_records"]:
        if w.get("outcome") in ("not done", "booked"):
            visit = ", for %s" % w["booked_written_out"] if w.get("booked_written_out") else ""
            out.append("Recorded %s (%s): %s, by %s%s" % (w["recorded_written_out"], w["request_id"], w["what_was_done"], w["by"], visit))
    return out


def reply_rows(case):
    """Every row of the table, from the system's fields and sentences, in the order of the instructions' steps."""
    worked = case["added_by_the_authority"]
    request = case["request"]
    stage = _stage(case)
    rows = [_row("The reference", "%s, %s, received %s" % (case["id"], request["service_name"], worked["received_written_out"]),
                 case["id"], "in the reply")]
    on = sorted({w["request_id"] for w in case["work_records"]}) or [case["id"]]
    rows.append(_row("What was done", "; ".join([worked["work_sentence"].rstrip(".")] + _open_records(case)) + ".",
                     "; ".join(on), "not yet" if worked["nothing_done_recorded"] and not _booked(case) else "in the reply"))
    for r in worked["records_without_reason"]:
        rows.append(_row("A reason the record does not give", r["sentence"], r["request_id"], "not in the record"))
    step = worked["next_step"]
    rows.append(_row("What happens next", worked["next_step_sentence"], (step or {}).get("request_id") or case["id"], "in the reply"))
    section = _section(case, COMPLAIN_SECTION[stage])
    rows.append(_row("How to complain" if stage is None else "How to ask for the next stage", section["text"], section["id"], "in the reply"))
    named = re.findall(r"\bSG-\d+\b", worked["complaint_stage_sentence"]) if stage else []
    rows.append(_row("The complaint stage", worked["complaint_stage_sentence"], "; ".join([case["id"]] + named),
                     "in the reply" if stage else "does not apply"))
    rows.append(_row("Whether the case is finished", worked["case_sentence"], case["id"], "in the reply"))
    if worked["accounts_differ"]:
        rows.append(_row("Where the accounts differ", worked["accounts_sentence"], "%s; %s" % (case["id"], ACCOUNTS_SECTION), "disagree"))
    preference = case.get("contact_preference") or {}
    rows.append(_row("The recorded format", worked["format_sentence"] + (" " + worked["format_line"] if worked["format_line"] else ""),
                     preference.get("id") or case["id"], "followed" if worked["format_recorded"] else "does not apply"))
    if worked["vulnerability"]:
        rows.append(_row("Vulnerable resident", worked["vulnerability_sentence"], worked["vulnerability"]["resident_id"], "recorded"))
    return rows


def _how_to_complain(case):
    """For a request that is not a complaint, the first sentence of the guide's section on the first stage of a
    complaint, with its id. For a complaint, its stage and what the guide says of the next one."""
    worked = case["added_by_the_authority"]
    stage = _stage(case)
    section = _section(case, COMPLAIN_SECTION[stage])
    if stage is None:
        return "%s (%s)." % (section["text"].split(". ")[0].rstrip("."), section["id"])
    if stage == 1:
        return ("Your complaint is at stage 1. If you are not satisfied with this reply, you can ask for stage 2 by %s (%s)."
                % (worked["complaint_stage"]["last_date_written_out"], section["id"]))
    return "Your complaint is at stage 2. %s (%s)" % (section["text"], section["id"])


def _what_we_did(case):
    """What we did, as our record shows it: each work done in the system's words, and each booked visit that did not
    take place, with an apology and no reason."""
    worked = case["added_by_the_authority"]
    out = ["Our record shows: %s" % _lower_first(s) for s in worked["what_was_done"]]
    for w in case["work_records"]:
        if w.get("outcome") == "not done":
            if w.get("booked_written_out"):
                out.append("The visit booked for %s did not take place. We are sorry." % w["booked_written_out"])
            else:
                out.append("Our record of %s says: %s. We are sorry." % (w["recorded_written_out"], w["what_was_done"]))
    if worked["accounts_differ"]:
        done = [w for w in case["work_records"] if w.get("outcome") == "done"]
        if any(w.get("photo_held") for w in done):
            out.append("Our record holds a photo of the work.")
        said = [h for h in case["history"] if h.get("kind") == "resident's message"]
        if said:
            last = said[-1]
            out.append('You told us on %s: "%s"%s.' % (last["at_written_out"], last["text"],
                                                       ", and you sent a photo" if last.get("media_url") else ""))
        out.append("We have set out both accounts here, and we will check, as set out below.")
    return out


def _what_happens_next(case):
    worked = case["added_by_the_authority"]
    step = worked["next_step"]
    if _booked(case):
        what = step["what"]
        if what.endswith(" booked"):
            return "Next, we have booked %s for %s." % (what[:-len(" booked")], step["written_out"])
        return "Next: %s, %s." % (what, step["written_out"])
    if worked["case_closed"]:
        return "Nothing further is to be done."
    return "The work is due by %s." % (step["written_out"] if step else worked["reply_due_written_out"])


def reply_text(case):
    """The reply to the resident, as it would go: the format line first where one is recorded, then the reference, what
    we did, what happens next, whether the work is finished, and how to complain or the complaint's stage."""
    worked = case["added_by_the_authority"]
    request = case["request"]
    kind = "complaint" if _stage(case) else "request"
    lines = [worked["format_line"]] if worked["format_line"] else []
    lines.append("Reference %s, %s, received %s. This is our reply to your %s."
                 % (case["id"], _lower_first(request["service_name"]), worked["received_written_out"], kind))
    if proposal(case) == HOLDING:
        lines.append("Your request is with %s. %s" % (request["agency_responsible"], _what_happens_next(case)))
    else:
        lines += _what_we_did(case)
        lines.append(_what_happens_next(case))
    if not worked["case_closed"]:
        lines.append("The work on your request is not finished.")
    lines.append(_how_to_complain(case))
    return "\n".join(lines[:1] + [" ".join(lines[1:])]) if worked["format_line"] else " ".join(lines)


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    request, resident = case["request"], case["resident"] or {}
    first = "%s, %s, %s, %s %s, %s, received %s, %s." % (
        case["id"], request["service_name"], request["service_code"], resident.get("id", request.get("resident_id")),
        resident.get("name", ""), request["address"], worked["received_written_out"], request["status"])
    if _stage(case):
        first += " Stage %s complaint about %s." % (_stage(case), (case.get("complaint") or {}).get("request_complained_of"))
    lines = [first, " ".join([worked["work_sentence"], worked["next_step_sentence"], worked["reply_due_sentence"]] +
                             (["The team's record and the resident's account differ."] if worked["accounts_differ"] else []))]
    marks = ([worked["vulnerability_sentence"]] if worked["vulnerability"] else []) + \
            ([worked["format_sentence"]] if worked["format_recorded"] else [])
    if marks:
        lines.append(" ".join(marks))
    decide = "The team leader approves the reply and sends it after approving."
    if proposal(case) == DIFFER:
        decide += " The accounts differ: the team leader decides what is said and what is checked."
    if proposal(case) == HOLDING:
        decide += " This is a holding reply: the full reply waits for the work."
    lines.append(decide)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_case_reply, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": reply_rows(case), "reply_text": reply_text(case),
            "reply_format": case["added_by_the_authority"]["format_recorded"] or "", "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def _saved_draft(case, saved):
    """The draft the system says it saved, held to the body that was built. Anything else stops."""
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the draft reply of %s was saved. No reply was written and "
                         "nothing will be sent. %s" % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "request_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft reply of %s, version %s, does not hold the reply that was built. No reply was "
                         "written and nothing will be sent. Read the draft replies on the request before relying on any of "
                         "them." % (case["id"], draft["version"]))
    return body, draft


def render_reply(case, saved):
    """The reply for the team leader in the shape the instructions set, written only when the system says the draft
    that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body, draft = _saved_draft(case, saved)
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the reply is saved as a draft. Nothing was sent." % draft["version"],
        "", "Draft case reply. For the team leader. Not issued.", "",
        "| # | What the reply must hold | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["what_the_reply_must_hold"], r["what_the_record_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "The reply", body["reply_text"], "", "Proposal: " + body["proposal"]])


def version_to_send(case, saved):
    """For the send after the team leader's approval: the request, the version the save gave and its reply id, after
    the same checks of the save as the reply."""
    case, saved = _loaded(case), _loaded(saved)
    body, draft = _saved_draft(case, saved)
    return {"request_id": case["id"], "draft_version": draft["version"], "reply_id": draft.get("reply_id")}


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names REQ-6121"    prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
