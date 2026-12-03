"""Citizen Correspondence Reply, the code steps of the workflow. Plain Python, standard library only.

The authority's case system already does the whole of this job but the writing. One read of a case for a reply gives
the request and its resident, the work done as sentences, each record that gives no reason, the next step, the
complaint stage with the last date to ask for the next one, whether the case is closed, where the team's record and the
resident's account differ, the recorded format with the line the reply carries, the resident's vulnerability flag, and
the guide sections that apply. So code writes every row of the table, the whole text of the reply to the resident and
every line of the summary from those fields, sentences and sections by fixed patterns, and the workflow has no model
step. The reply quotes the resident only where the system's sentence does, and gives no reason the record does not hold.

find_request_id(message)            the one service request id in the message
checked_read(case, asked_for)       holds the read to the case asked for, or stops
reply_rows(case)                    the rows of the table, in the order the instructions set
reply_text(case)                    the text the resident would receive
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_case_reply
render_reply(case, saved)           the reply for the team leader, in the shape the agent's instructions set
send_arguments(case, saved)         the request and the version of the saved draft, for the send after an approval

case is what get_reply_case returns and saved what save_case_reply returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bREQ-\d{4}\b"
SECTION_ID = r"\bSG-\d+\b"
PREFERENCE_ID = r"\bCPF-\d+\b"
AUTHOR = "Citizen Correspondence Reply (workflow form)"
NOTHING = "No reply was drafted and nothing was saved."
HEADING = "Draft case reply. For the team leader. Not issued."
SEND = "for the team leader to approve and send"
DIFFER = "for the team leader, the accounts differ"
HOLDING = "for the team leader, a holding reply; the full reply waits"
HOW_TO_COMPLAIN = {None: "SG-21", 1: "SG-22", 2: "SG-23"}
READ_KEYS = ("id", "request", "resident", "work_records", "added_by_the_authority")
WORKED_KEYS = ("received_written_out", "guide_sections_that_apply", "what_was_done", "nothing_done_recorded", "work_sentence",
               "records_without_reason", "next_step", "next_step_sentence", "reply_due_sentence", "complaint_stage",
               "complaint_stage_sentence", "case_closed", "case_sentence", "accounts_differ", "accounts_sentence",
               "format_recorded", "format_line", "format_sentence", "vulnerability", "vulnerability_sentence")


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


def find_request_id(message):
    """The one service request id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REQUEST_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one service request by its id, for example REQ-6121. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the case for a reply, held to the request asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the case did not come back as one service request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the case that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the reply is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    stage = (worked["complaint_stage"] or {}).get("stage")
    if stage not in HOW_TO_COMPLAIN or HOW_TO_COMPLAIN[stage] not in _sections(case):
        raise SystemExit("The read of %s does not give the guide section on how to complain at its stage. %s" % (case["id"], NOTHING))
    return case


def _sections(case):
    return {s["id"]: s for s in case["added_by_the_authority"]["guide_sections_that_apply"]}


def _stage(case):
    return (case["added_by_the_authority"]["complaint_stage"] or {}).get("stage")


def _next_booked(case):
    step = case["added_by_the_authority"]["next_step"]
    return bool(step) and _plain(step.get("sentence")).startswith("Next step:")


def _holding(case):
    return case["added_by_the_authority"]["nothing_done_recorded"] and not _next_booked(case)


def _not_done(case):
    """The work records that are not done or are booked, with what they say, when, and the window of the visit."""
    return [r for r in case["work_records"] if r.get("outcome") in ("not done", "booked")]


def reply_rows(case):
    """Every row of the table, from the system's fields, sentences and guide sections, in the order of the instructions."""
    worked, request = case["added_by_the_authority"], case["request"]
    rows = [{"what_the_reply_must_hold": "The reference",
             "what_the_record_shows": "%s, %s, received %s." % (case["id"], request["service_name"], worked["received_written_out"]),
             "source": case["id"], "mark": "in the reply"}]
    records = ["%s, recorded %s%s" % (r["what_was_done"], r["recorded_written_out"],
                                      ", for the visit of %s" % r["booked_written_out"] if r.get("booked_written_out") else "")
               for r in _not_done(case)]
    sources = sorted({r.get("request_id") or case["id"] for r in _not_done(case)} | {case["id"]})
    rows.append({"what_the_reply_must_hold": "What was done",
                 "what_the_record_shows": "; ".join([_plain(worked["work_sentence"]).rstrip(".")] + records) + ".",
                 "source": ", ".join(sources), "mark": "not yet" if _holding(case) else "in the reply"})
    for record in worked["records_without_reason"]:
        rows.append({"what_the_reply_must_hold": "A reason the record does not give", "what_the_record_shows": _sentence(record["sentence"]),
                     "source": record.get("request_id") or case["id"], "mark": "not in the record"})
    step = worked["next_step"] or {}
    rows.append({"what_the_reply_must_hold": "What happens next", "what_the_record_shows": _sentence(worked["next_step_sentence"]),
                 "source": step.get("request_id") or case["id"], "mark": "in the reply"})
    section = HOW_TO_COMPLAIN[_stage(case)]
    rows.append({"what_the_reply_must_hold": "How to complain", "what_the_record_shows": _sentence(_sections(case)[section]["text"]),
                 "source": section, "mark": "in the reply"})
    named = re.findall(SECTION_ID, worked["complaint_stage_sentence"])
    rows.append({"what_the_reply_must_hold": "The complaint stage", "what_the_record_shows": _sentence(worked["complaint_stage_sentence"]),
                 "source": ", ".join([case["id"]] + (named if _stage(case) else [])),
                 "mark": "in the reply" if _stage(case) else "does not apply"})
    rows.append({"what_the_reply_must_hold": "Whether the case is finished", "what_the_record_shows": _sentence(worked["case_sentence"]),
                 "source": case["id"], "mark": "in the reply"})
    if worked["accounts_differ"]:
        rows.append({"what_the_reply_must_hold": "Where the accounts differ", "what_the_record_shows": _sentence(worked["accounts_sentence"]),
                     "source": "%s, SG-35" % case["id"], "mark": "disagree"})
    preference = re.findall(PREFERENCE_ID, worked["format_sentence"])
    shows = _sentence(worked["format_sentence"]) + (" The reply carries the line: %s." % worked["format_line"] if worked["format_line"] else "")
    rows.append({"what_the_reply_must_hold": "The recorded format", "what_the_record_shows": shows,
                 "source": preference[0] if preference else case["id"], "mark": "followed" if worked["format_recorded"] else "does not apply"})
    if worked["vulnerability"]:
        rows.append({"what_the_reply_must_hold": "Vulnerable resident", "what_the_record_shows": _sentence(worked["vulnerability_sentence"]),
                     "source": worked["vulnerability"]["resident_id"], "mark": "recorded"})
    return [{k: (_cell(v) if k != "mark" else v) for k, v in row.items()} for row in rows]


def _first_sentence(text):
    found = re.match(r"(.+?[.!?])(\s|$)", _plain(text))
    return found.group(1) if found else _sentence(text)


def reply_text(case):
    """The text the resident would receive, by fixed patterns over the system's fields, sentences and guide sections. It
    names no member of staff, carries no internal code but the request's id and a guide section's id, does not mention
    the vulnerability flag, and gives no reason the record does not hold."""
    worked, request = case["added_by_the_authority"], case["request"]
    lines = [worked["format_line"]] if worked["format_line"] else []
    about = "your complaint" if _stage(case) else "your request about %s" % request["service_name"].lower()
    lines.append("Reference %s: %s, received %s." % (case["id"], about, worked["received_written_out"]))
    step = worked["next_step"] or {}
    if _holding(case):
        lines.append("Your request is with %s. The work is due by %s. The work on your request is not finished." % (
            request.get("agency_responsible") or "the team that runs the service", step.get("written_out") or worked["reply_due_sentence"]))
    else:
        for done in worked["what_was_done"]:
            lines.append("Our record shows: %s" % _sentence(done))
        for record in _not_done(case):
            if record.get("outcome") == "not done" and record.get("booked_written_out"):
                lines.append("The visit booked for %s did not take place. We are sorry. Our record gives no reason for this."
                             % record["booked_written_out"])
        for differ in worked["accounts_differ"]:
            said = _plain(differ).split(": ", 1)[-1].replace("the resident's message", "your message")
            lines.append("Our record and your account differ: %s We do not say that either account is wrong." % _sentence(said))
        if _next_booked(case):
            lines.append("What happens next: %s, %s." % (step["what"], step["written_out"]))
        if worked["case_closed"] and not _next_booked(case):
            lines.append("Nothing further is to be done.")
        if not worked["case_closed"]:
            lines.append("The work on your request is not finished.")
    stage = _stage(case)
    if stage == 1:
        lines.append("Your complaint is at stage 1. If you are not satisfied with this reply, you may ask for stage 2 by %s (SG-22)."
                     % worked["complaint_stage"]["last_date_written_out"])
    elif stage == 2:
        lines.append("Your complaint is at stage 2. %s (SG-23)." % _sentence(_sections(case)["SG-23"]["text"]).rstrip("."))
    else:
        lines.append("If you are not satisfied, you can complain. %s (SG-21)." % _first_sentence(_sections(case)["SG-21"]["text"]).rstrip("."))
    return "\n".join(lines)


def proposal(case):
    """The first of the instructions' three proposals that holds."""
    if case["added_by_the_authority"]["accounts_differ"]:
        return DIFFER
    return HOLDING if _holding(case) else SEND


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked, request, resident = case["added_by_the_authority"], case["request"], case["resident"]
    first = "%s, %s (%s), from %s %s at %s, received %s; %s" % (
        case["id"], request["service_name"], request["service_code"], resident["id"], resident["name"], resident.get("address", ""),
        worked["received_written_out"], request["status"])
    if _stage(case):
        first += "; a stage %s complaint about %s" % (_stage(case), (request.get("attributes") or {}).get("request_complained_of", "-"))
    lines = [first + "."]
    shows = [_sentence(worked["work_sentence"]), _sentence(worked["next_step_sentence"]), _sentence(worked["reply_due_sentence"])]
    if worked["accounts_differ"]:
        shows.append("The team's record and the resident's account differ.")
    lines.append(" ".join(shows))
    flags = ([_sentence(worked["vulnerability_sentence"])] if worked["vulnerability"] else []) + (
        ["The recorded format is %s." % worked["format_recorded"]] if worked["format_recorded"] else [])
    if flags:
        lines.append(" ".join(flags))
    lines.append("The team leader approves the reply and sends it after approving%s." % (
        "; the two accounts are both set out and neither is chosen" if worked["accounts_differ"] else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_case_reply: the request's id, which the tool puts in the path, then each field of the body
    by itself."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": reply_rows(case), "reply_text": reply_text(case),
            "reply_format": case["added_by_the_authority"]["format_recorded"] or "", "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def _checked_save(case, saved):
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the draft reply of %s was saved. No reply was written and nothing "
                         "was sent. %s" % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("request_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft reply to %s, version %s, does not hold the draft reply that was built. Nothing was sent. "
                         "Read the draft replies on the request before relying on any of them." % (case["id"], draft["version"]))
    return body, draft


def render_reply(case, saved):
    """The reply for the team leader in the shape the instructions set, written only when the system says the draft that
    was built was saved. It is what the approval step shows."""
    case, saved = _loaded(case), _loaded(saved)
    body, draft = _checked_save(case, saved)
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the reply is saved as a draft. Nothing was sent." % draft["version"],
        "", HEADING, "", "| # | What the reply must hold | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["what_the_reply_must_hold"], r["what_the_record_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", "The reply", body["reply_text"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


def send_arguments(case, saved):
    """The request's id and the version the save gave, for the send that runs after the team leader approves. It makes
    the same checks of the save as render_reply."""
    case, saved = _loaded(case), _loaded(saved)
    body, draft = _checked_save(case, saved)
    return {"request_id": case["id"], "draft_version": draft["version"]}


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names REQ-6121"        prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
