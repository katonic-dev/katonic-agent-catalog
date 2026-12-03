"""Information Request Review, the code steps of the workflow. Plain Python, standard library only.

The authority's case system already does the whole of this job but the writing. One read of an information request for
review gives the day the clock counts from and the statutory due date with the system's sentence, the extension the
information officer may choose, each record held with every exemption the records point to (its standing and the
system's fact) and the mark worked out, the hours by record against the cost limit, the sentence where nothing is held,
and each resident named in the records with the registry's vulnerability flag. So code writes every row and every line
of the summary from those fields and sentences, and the workflow has no model step. The request's own words are not
restated: the summary names what was found by the records' titles.

find_request_id(message)            the one information request id in the message
checked_read(case, asked_for)       holds the read to the request asked for, or stops
review_rows(case)                   the rows of the table, in the order the instructions set
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_information_request_review
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_information_request_review returns and saved what save_information_request_review returns. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bFOI-\d{4}\b"
AUTHOR = "Information Request Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft information request review. For the information officer. Not issued."
RELEASE = "for the information officer, release"
PARTIAL = "for the information officer, partial release"
REFUSE = "for the information officer, refuse"
NOT_HELD = "for the information officer, not held"
DISAGREE = "for the information officer, the records disagree"
SILENT = "for the information governance manager, the exemptions do not cover it"
MARKS = ("release", "may be exempt", "disagree", "rules silent")
READ_KEYS = ("id", "requester", "channel", "status", "records_found", "added_by_the_authority")
WORKED_KEYS = ("received_written_out", "due_written_out", "working_days_left", "deadline_sentence", "extended_due_written_out",
               "extension_sentence", "hours_sentence", "cost_limit", "records_measured", "not_held_sentence",
               "vulnerable_residents", "vulnerability_sentence")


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
    """The one information request id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REQUEST_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one information request by its id, for example FOI-6301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the information request for review, held to the request asked for and to the parts the review is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the information request did not come back as one request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    odd = [r.get("record_id") for r in worked["records_measured"] if r.get("mark_worked_out") not in MARKS]
    if odd or (not worked["records_measured"] and not worked["not_held_sentence"]):
        raise SystemExit("The read of %s gives a record with a mark the review does not know, or no record and no sentence "
                         "that none is held: %s. %s" % (case["id"], ", ".join(map(str, odd)) or "none", NOTHING))
    return case


def _row(point, shows, rule, source, mark):
    return {"record_or_point": _plain(point), "what_the_records_show": _cell(shows), "exemption_or_rule": _cell(rule),
            "source": _cell(source), "mark": mark}


def _turns_on(record):
    return [e for e in record["exemptions_pointed_to"] if e["standing"] != "does not apply"]


def review_rows(case):
    """The deadline, the hours, a row for each vulnerable resident, then each record held (or one row that none is held)."""
    worked = case["added_by_the_authority"]
    extended = bool(worked.get("extended_due_written_out"))
    rows = [_row("Deadline", " ".join(_sentence(x) for x in [worked["deadline_sentence"]] + ([worked["extension_sentence"]] if extended else [])),
                 "IR-1 to IR-3" + ("; IR-2" if extended else ""), case["id"], "recorded"),
            _row("Hours", _sentence(worked["hours_sentence"]), "EX-6", case["id"], worked["cost_limit"])]
    for person in worked["vulnerable_residents"]:
        rows.append(_row("Vulnerable resident", "The registry flags %s %s as vulnerable: %s." % (
            person["resident_id"], person["name"], person["reason"]), "-", person["resident_id"], "vulnerable resident"))
    for record in worked["records_measured"]:
        rows.append(_row("%s, %s" % (record["title"], record["dated_written_out"]),
                         "; ".join("%s %s: %s" % (e["exemption"], e["standing"], _plain(e["fact"]).rstrip("."))
                                   for e in record["exemptions_pointed_to"]) + ".",
                         "; ".join(e["exemption"] for e in record["exemptions_pointed_to"]), record["record_id"], record["mark_worked_out"]))
    if not worked["records_measured"]:
        rows.append(_row("Records held", _sentence(worked["not_held_sentence"]), "IR-4", case["id"], "not held"))
    return rows


def proposal(case):
    """The first of the instructions' six proposals that holds. A vulnerable resident's row and the deadline change none."""
    worked = case["added_by_the_authority"]
    marks = [r["mark_worked_out"] for r in worked["records_measured"]]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if not marks:
        return NOT_HELD
    if worked["cost_limit"] == "may be exempt" or all(m == "may be exempt" for m in marks):
        return REFUSE
    return PARTIAL if "may be exempt" in marks else RELEASE


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved. The
    requester is named by resident id or the system's description, and the request's own words are not restated."""
    worked = case["added_by_the_authority"]
    requester = case["requester"].get("resident_id") or case["requester"].get("description") or "a requester"
    lines = ["%s from %s, by %s, received %s; %s." % (case["id"], requester, case["channel"], worked["received_written_out"], case["status"])]
    due = "Due %s, %s working day%s left." % (worked["due_written_out"], worked["working_days_left"], "" if worked["working_days_left"] == 1 else "s")
    if worked.get("extended_due_written_out"):
        due += " The information officer may extend it once, to %s." % worked["extended_due_written_out"]
    lines.append(due)
    records = worked["records_measured"]
    if records:
        lines.append("Records held: %s." % "; ".join("%s %s, %s%s" % (
            r["record_id"], _plain(r["title"]), r["mark_worked_out"],
            " (%s)" % ", ".join(e["exemption"] for e in _turns_on(r)) if _turns_on(r) else "") for r in records))
    else:
        lines.append(_sentence(worked["not_held_sentence"]))
    if worked["vulnerable_residents"]:
        lines.append(_sentence(worked["vulnerability_sentence"]))
    decides = {RELEASE: "The information officer decides what is released.",
               PARTIAL: "The information officer decides which records are released and whether an exemption applies.",
               REFUSE: "The information officer decides whether the exemptions apply and the request is refused.",
               NOT_HELD: "The information officer answers that the information is not held; not held is not a refusal.",
               DISAGREE: "The information officer settles which record is right; neither is chosen.",
               SILENT: "The information governance manager decides how records the exemptions do not cover are handled."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_information_request_review: the request's id, which the tool puts in the path, then each
    field of the body by itself."""
    case = _loaded(case)
    return {"information_request_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("information_request_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The request is unchanged and nothing was released or refused." % draft["version"],
        "", HEADING, "", "| # | Record or point | What the records show | Exemption or rule | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["record_or_point"], r["what_the_records_show"], r["exemption_or_rule"], r["source"],
                                                r["mark"]) for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names FOI-6301"        prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
